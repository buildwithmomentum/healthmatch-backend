import json
import logging
import hashlib
from typing import Dict, Any, Optional
from datetime import datetime, date
from sqlalchemy.orm import Session
from sqlalchemy import exists
import uuid

from app.models.consent import ConsentTemplate, ConsentRequest, ConsentStatus
from app.models.patient import Patient
from app.utils.helpers import parse_metadata
from .dropbox_client import DropboxSignClient

logger = logging.getLogger(__name__)

class ConsentService:
    def __init__(self):
        self.dropbox_client = DropboxSignClient()
    
    @staticmethod
    def get_default_template(db: Session) -> Optional[ConsentTemplate]:
        """Get the latest active consent template (most recently created)"""
        return db.query(ConsentTemplate).filter(
            ConsentTemplate.is_active == True
        ).order_by(ConsentTemplate.created_at.desc()).first()
    
    @staticmethod
    def create_consent_request(
        db: Session,
        patient_id: Optional[uuid.UUID],
        template_id: uuid.UUID
    ) -> ConsentRequest:
        """Create a new consent request record (patient_id can be None for consent-first flow)"""
        
        consent_request = ConsentRequest(
            patient_id=patient_id,  # Can be None initially in consent-first flow
            template_id=template_id,
            status=ConsentStatus.PREPARING
        )
        
        db.add(consent_request)
        db.flush()
        return consent_request
    
    @staticmethod
    def update_consent_status(
        db: Session,
        envelope_id: str,
        status: str,
        event_data: Optional[Dict[str, Any]] = None
    ) -> Optional[ConsentRequest]:
        """Update consent request status from webhook"""
        
        consent_request = db.query(ConsentRequest).filter(
            ConsentRequest.envelope_id == envelope_id
        ).first()
        
        if not consent_request:
            logger.warning(f"Consent request with envelope_id {envelope_id} not found")
            return None
        
        old_status = consent_request.status
        consent_request.status = status
        
        if status == ConsentStatus.SIGNED:
            consent_request.signed_at = datetime.utcnow()
        elif status == ConsentStatus.COMPLETED:
            consent_request.completed_at = datetime.utcnow()
            if event_data and 'final_copy_uri' in event_data:
                consent_request.final_document_url = event_data['final_copy_uri']
        
        if event_data:
            current_metadata = parse_metadata(consent_request.request_metadata)
            
            consent_request.request_metadata = {
                **current_metadata,
                'webhook_events': current_metadata.get('webhook_events', []) + [event_data]
            }
        
        db.commit()
        
        logger.info(f"Updated consent request {consent_request.id} status: {old_status} -> {status}")
        return consent_request
    
    @staticmethod
    def process_signed_consent(
        db: Session,
        signature_request: Dict[str, Any],
        patient_id: uuid.UUID
    ) -> Optional[ConsentRequest]:
        """
        Update ConsentRequest after patient creation from webhook data.
        Links the consent request to the newly created patient and updates relevant metadata.
        
        Args:
            db: Database session
            signature_request: Signature request data from Dropbox Sign webhook
            patient_id: UUID of the patient created from consent data
            
        Returns:
            Updated ConsentRequest or None if not found
        """
        signature_request_id = signature_request.get('signature_request_id')
        if not signature_request_id:
            logger.error("No signature_request_id in signature request data")
            return None
        
        # Find the consent request by envelope_id (which is the signature_request_id)
        consent_request = db.query(ConsentRequest).filter(
            ConsentRequest.envelope_id == signature_request_id
        ).first()
        
        if not consent_request:
            logger.warning(f"Consent request with envelope_id {signature_request_id} not found")
            return None
        
        # Update the consent request with patient information
        old_patient_id = consent_request.patient_id
        consent_request.patient_id = patient_id
        
        # Update document URL if available
        if signature_request.get('final_copy_uri'):
            consent_request.final_document_url = signature_request['final_copy_uri']
        elif signature_request.get('files_url'):
            consent_request.final_document_url = signature_request['files_url']
        
        # Update metadata with signature request details
        current_metadata = parse_metadata(consent_request.request_metadata)
        updated_metadata = {
            **current_metadata,
            'patient_linked_at': datetime.utcnow().isoformat(),
            'signature_request_final': signature_request,
            'response_data': signature_request.get('response_data', [])
        }
        consent_request.request_metadata = updated_metadata
        
        # Ensure completed timestamp is set if not already
        if consent_request.status == ConsentStatus.COMPLETED and not consent_request.completed_at:
            consent_request.completed_at = datetime.utcnow()
        
        try:
            db.commit()
            logger.info(f"Linked consent request {consent_request.id} to patient {patient_id} (was {old_patient_id})")
            return consent_request
        except Exception as e:
            db.rollback()
            logger.error(f"Failed to update consent request {consent_request.id}: {str(e)}")
            return None
    
    @staticmethod
    def extract_patient_data_from_consent(signature_request: Dict[str, Any]) -> Dict[str, Any]:
        """
        Extract patient data from Dropbox Sign response data for patient creation.
        
        Enhanced form field mapping with robust validation and data conversion.
        
        Supported API ID Mappings:
        - 'patient_full_name' → 'full_name' (required)
        - 'patient_email' → 'email' (required) 
        - 'patient_dob' → 'date_of_birth' (optional, with date validation)
        
        Args:
            signature_request: Complete signature request data from webhook
            
        Returns:
            Dictionary with validated patient data ready for PatientService.create_patient_from_consent()
            
        Raises:
            ValueError: If required fields are missing or invalid
        """
        response_data = signature_request.get('response_data', [])
        
        if not response_data:
            logger.warning("No response_data found in signature request")
            response_data = []
        
        # === ENHANCED FORM FIELD MAPPING ===
        
        # Primary mapping for Dropbox Sign form field API IDs
        field_mapping = {
            'patient_full_name': 'full_name',
            'patient_email': 'email',
            'patient_dob': 'date_of_birth'
        }
        
        # Alternative field names for flexibility (legacy support)
        alternative_mappings = {
            'full_name': 'full_name',
            'name': 'full_name',
            'patient_name': 'full_name',
            'email': 'email',
            'patient_email_address': 'email',
            'email_address': 'email',
            'dob': 'date_of_birth',
            'date_of_birth': 'date_of_birth',
            'birth_date': 'date_of_birth'
        }
        
        # Required fields for patient creation
        required_fields = {'full_name', 'email'}
        
        patient_data = {}
        processed_fields = []
        
        logger.info(f"Processing {len(response_data)} form fields from consent response")
        
        # === FIELD EXTRACTION AND VALIDATION ===
        
        for field in response_data:
            # Extract field identifier and value
            api_id = field.get('api_id') or field.get('name') or field.get('field_name')
            value = field.get('value', '').strip() if field.get('value') else ''
            field_type = field.get('type', 'unknown')
            
            if not api_id:
                logger.debug(f"Skipping field with no identifier: {field}")
                continue
                
            if not value:
                logger.debug(f"Skipping empty field: {api_id}")
                continue
                
            processed_fields.append(api_id)
            
            # Try primary mapping first, then alternatives
            patient_field = None
            if api_id in field_mapping:
                patient_field = field_mapping[api_id]
            elif api_id in alternative_mappings:
                patient_field = alternative_mappings[api_id]
                logger.info(f"Using alternative mapping for {api_id} -> {patient_field}")
            
            if patient_field:
                # Apply field-specific validation and conversion
                try:
                    converted_value = ConsentService._convert_field_value(
                        patient_field, value, field_type
                    )
                    patient_data[patient_field] = converted_value
                    logger.info(f"✅ Mapped: {api_id} -> {patient_field} = '{converted_value}'")
                    
                except ValueError as e:
                    logger.error(f"❌ Field conversion failed for {api_id}: {str(e)}")
                    # Continue processing other fields
                    
            else:
                logger.debug(f"Unmapped field ignored: {api_id} = '{value}'")
        
        # === VALIDATION OF REQUIRED FIELDS ===
        
        missing_required = required_fields - set(patient_data.keys())
        if missing_required:
            logger.error(f"Missing required patient fields: {missing_required}")
            logger.error(f"Available fields: {processed_fields}")
            raise ValueError(f"Missing required patient data fields: {missing_required}")
        
        # === CONSENT METADATA ENHANCEMENT ===
        
        # Add consent-specific metadata
        patient_data['consent_provided_at'] = datetime.utcnow().isoformat()
        patient_data['consent_signature_request_id'] = signature_request.get('signature_request_id')
        patient_data['consent_source'] = 'dropbox_sign_embedded'
        
        # Add signer metadata if available
        signatures = signature_request.get('signatures', [])
        if signatures:
            signer_info = signatures[0]  # First signer (patient)
            patient_data['consent_signer_email'] = signer_info.get('signer_email_address')
            patient_data['consent_signer_name'] = signer_info.get('signer_name')
            
        # Add template information
        template_ids = signature_request.get('template_ids', [])
        if template_ids:
            patient_data['consent_template_id'] = template_ids[0]
        
        logger.info(f"✅ Successfully extracted patient data: {list(patient_data.keys())}")
        logger.info(f"Required fields present: {required_fields & set(patient_data.keys())}")
        
        return patient_data
    
    @staticmethod
    def _convert_field_value(field_name: str, value: str, field_type: str) -> Any:
        """
        Convert and validate field values based on field type.
        
        Args:
            field_name: The patient data field name
            value: Raw value from form
            field_type: Type hint from Dropbox Sign (if available)
            
        Returns:
            Converted and validated value
            
        Raises:
            ValueError: If value is invalid for the field type
        """
        from datetime import datetime
        import re
        
        # Strip whitespace
        value = value.strip()
        
        if field_name == 'email':
            # Basic email validation
            email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
            if not re.match(email_pattern, value):
                raise ValueError(f"Invalid email format: {value}")
            return value.lower()
            
        elif field_name == 'full_name':
            # Name validation
            if len(value) < 2:
                raise ValueError(f"Name too short: {value}")
            if len(value) > 100:
                raise ValueError(f"Name too long: {value}")
            # Remove extra spaces and title case
            return ' '.join(value.split()).title()
            
        elif field_name == 'date_of_birth':
            # Date validation and conversion
            date_formats = [
                '%Y-%m-%d',    # 1990-01-15
                '%m/%d/%Y',    # 01/15/1990  
                '%d/%m/%Y',    # 15/01/1990
                '%m-%d-%Y',    # 01-15-1990
                '%d-%m-%Y',    # 15-01-1990
                '%Y/%m/%d',    # 1990/01/15
            ]
            
            for date_format in date_formats:
                try:
                    parsed_date = datetime.strptime(value, date_format)
                    
                    # Validate reasonable date range (18-120 years old)
                    current_year = datetime.utcnow().year
                    birth_year = parsed_date.year
                    
                    if birth_year < (current_year - 120):
                        raise ValueError(f"Birth year too old: {birth_year}")
                    if birth_year > (current_year - 13):  # Allow teens for some trials
                        raise ValueError(f"Birth year too recent: {birth_year}")
                    
                    # Return in standard ISO format
                    return parsed_date.strftime('%Y-%m-%d')
                    
                except ValueError:
                    continue
                    
            raise ValueError(f"Invalid date format for date_of_birth: {value}")
            
        else:
            # Default: return as string with basic sanitization
            return value
    
    @staticmethod
    def initiate_embedded_signing(
        db: Session,
        email: str,
        name: str,
        date_of_birth: date,
        patient_id: Optional[str] = None,
        template_id: Optional[uuid.UUID] = None
    ) -> Dict[str, Any]:
        """
        Initiate embedded signing for consent-first workflow.
        Creates a ConsentRequest without patient_id and returns embedded signing URL.
        
        Args:
            db: Database session
            email: Signer email address
            name: Signer full name
            date_of_birth: Signer date of birth
            template_id: Optional specific template ID, uses default if not provided
            
        Returns:
            Dict containing sign_url, expires_at, and consent_request_id
        """
        from app.utils.config import get_settings
        from .dropbox_client import DropboxSignClient
        
        settings = get_settings()
        
        # Get template (use provided or default)
        if template_id:
            template = db.query(ConsentTemplate).filter(
                ConsentTemplate.id == template_id,
                ConsentTemplate.is_active == True
            ).first()
        else:
            template = ConsentService.get_default_template(db)
        
        if not template:
            logger.error("No active consent template found")
            raise ValueError("No active consent template available")
        
        logger.info(f"Initiating embedded signing for {name} <{email}> using template {template.dropbox_template_id}")
        
        # Check for existing consent requests for this email
        existing_consent = db.query(ConsentRequest).filter(
            ConsentRequest.request_metadata.op('->>')('signer_email') == email
        ).order_by(ConsentRequest.created_at.desc()).first()
        
        if existing_consent:
            # Check if consent is already completed
            if existing_consent.status in [ConsentStatus.COMPLETED, ConsentStatus.SIGNED]:
                logger.info(f"Consent already signed for {email}")
                return {
                    "status": "already_signed",
                    "message": "Consent has already been signed for this email address",
                    "consent_request_id": str(existing_consent.id),
                    "signed_at": existing_consent.signed_at.isoformat() if existing_consent.signed_at else None,
                    "final_document_url": existing_consent.final_document_url
                }
            
            # Check if there's a pending consent that can be reused
            elif existing_consent.status in [ConsentStatus.PREPARING, ConsentStatus.SENT, ConsentStatus.VIEWED]:
                logger.info(f"Updating existing consent request for {email}")
                
                # Update metadata with new information
                current_metadata = parse_metadata(existing_consent.request_metadata)
                updated_metadata = {
                    **current_metadata,
                    'signer_email': email,
                    'signer_name': name,
                    'signer_dob': date_of_birth.isoformat(),
                    'updated_at': datetime.utcnow().isoformat(),
                    'patient_id_updated': patient_id  # Track if patient_id was provided
                }
                
                # Link to patient if patient_id is provided
                if patient_id:
                    existing_consent.patient_id = uuid.UUID(patient_id)
                
                existing_consent.request_metadata = updated_metadata
                db.commit()
                db.refresh(existing_consent)
                
                # Get fresh embedded signing URL for existing consent
                try:
                    # Initialize Dropbox Sign client  
                    dropbox_client = DropboxSignClient()
                    
                    # Get signature ID from existing envelope
                    signature_response = dropbox_client.get_signature_request(existing_consent.envelope_id)
                    signatures = signature_response.get('signature_request', {}).get('signatures', [])
                    
                    if signatures:
                        signature_id = signatures[0].get('signature_id')
                        url_response = dropbox_client.get_embedded_sign_url(signature_id)
                        embedded_data = url_response.get('embedded', {})
                        sign_url = embedded_data.get('sign_url')
                        expires_at = embedded_data.get('expires_at')
                        
                        if sign_url:
                            logger.info(f"✅ Reusing existing consent request {existing_consent.id} for {email}")
                            return {
                                "sign_url": sign_url,
                                "expires_at": expires_at,
                                "consent_request_id": str(existing_consent.id),
                                "message": "Updated existing consent request",
                                "status": "reused"
                            }
                        
                except Exception as e:
                    logger.warning(f"Failed to reuse existing consent, creating new one: {str(e)}")
                    # Continue to create new consent if reuse fails
        
        # Initialize Dropbox Sign client
        dropbox_client = DropboxSignClient()
        
        try:
            # Create embedded signature request with patient data as custom fields
            signature_response = dropbox_client.create_embedded_with_template(
                template_id=template.dropbox_template_id,
                client_id=settings.DROPBOX_SIGN_CLIENT_ID,
                signer_email=email,
                signer_name=name,
                subject="Consent for Sylva Health Services",
                message="Please review and sign this consent form to continue with your application.",
                custom_fields={
                    "patient_email": email  # Only email for verification display
                },
                test_mode=settings.DROPBOX_SIGN_TEST_MODE
            )
            
            # Extract signature request details
            signature_request = signature_response.get('signature_request', {})
            signature_request_id = signature_request.get('signature_request_id')
            signatures = signature_request.get('signatures', [])
            
            if not signature_request_id:
                raise ValueError("No signature_request_id returned from Dropbox Sign")
            
            if not signatures:
                raise ValueError("No signatures found in signature request")
            
            # Get the signature ID for embedded URL
            signature_id = signatures[0].get('signature_id')
            if not signature_id:
                raise ValueError("No signature_id found in first signature")
            
            # Get embedded signing URL
            url_response = dropbox_client.get_embedded_sign_url(signature_id)
            embedded_data = url_response.get('embedded', {})
            sign_url = embedded_data.get('sign_url')
            expires_at = embedded_data.get('expires_at')
            
            if not sign_url:
                raise ValueError("No sign_url returned from Dropbox Sign")
            
            # Create ConsentRequest record
            consent_request = ConsentRequest(
                patient_id=uuid.UUID(patient_id) if patient_id else None,  # Link to patient if provided
                template_id=template.id,
                envelope_id=signature_request_id,
                status=ConsentStatus.PREPARING,
                request_metadata={
                    'signer_email': email,
                    'signer_name': name,
                    'signer_dob': date_of_birth.isoformat(),
                    'signature_id': signature_id,
                    'created_via': 'embedded_signing',
                    'test_mode': settings.DROPBOX_SIGN_TEST_MODE,
                    'signature_request': signature_request
                }
            )
            
            db.add(consent_request)
            db.commit()
            
            logger.info(f"Created consent request {consent_request.id} for embedded signing")
            logger.info(f"Signature request ID: {signature_request_id}")
            logger.info(f"Sign URL expires at: {expires_at}")
            
            return {
                'sign_url': sign_url,
                'expires_at': expires_at,
                'consent_request_id': str(consent_request.id),
                'signature_request_id': signature_request_id
            }
            
        except Exception as e:
            db.rollback()
            logger.error(f"Failed to initiate embedded signing for {email}: {str(e)}")
            raise
    
    @staticmethod
    def get_consent_status_by_email(db: Session, email: str) -> Dict[str, Any]:
        """
        Get consent status for a given email address using efficient email hash lookup.
        Used by the consent status endpoint.
        
        Args:
            db: Database session
            email: Email address to check
            
        Returns:
            Dict containing consent status information
        """
        logger.info(f"Checking consent status for email: {email}")
        
        # 1. Normalize and hash the email for efficient lookup
        normalized_email = email.lower().strip()
        email_hash = hashlib.sha256(f"sylva_health_email_salt_2025{normalized_email}".encode()).hexdigest()
        
        # 2. Find patient by email hash
        patient = db.query(Patient).filter(Patient.email_hash == email_hash).first()
        
        if not patient:
            logger.info(f"No patient found for email hash: {email}")
            return {
                'email': email,
                'has_active_consent': False,
                'consent_status': None,
                'consent_request_id': None,
                'signed_at': None,
                'patient_id': None,
                'message': 'No consent records found for this email'
            }
        
        # 3. Get the most recent consent request for this patient
        latest_consent = db.query(ConsentRequest).filter(
            ConsentRequest.patient_id == patient.id
        ).order_by(ConsentRequest.created_at.desc()).first()
        
        if not latest_consent:
            logger.info(f"No consent requests found for patient {patient.id}")
            return {
                'email': email,
                'has_active_consent': False,
                'consent_status': None,
                'consent_request_id': None,
                'signed_at': None,
                'patient_id': str(patient.id),
                'message': 'Patient found but no consent records'
            }
        
        # 4. Check if consent is completed and active
        has_active_consent = (
            latest_consent.status in [ConsentStatus.SIGNED, ConsentStatus.COMPLETED] and
            latest_consent.patient_id is not None
        )
        
        logger.info(f"Found consent request {latest_consent.id} with status {latest_consent.status} for patient {patient.id}")
        
        return {
            'email': email,
            'has_active_consent': has_active_consent,
            'consent_status': latest_consent.status if latest_consent.status else None,
            'consent_request_id': str(latest_consent.id),
            'signed_at': latest_consent.signed_at,
            'patient_id': str(latest_consent.patient_id) if latest_consent.patient_id else None,
            'message': 'Active consent found' if has_active_consent else f'Consent status: {latest_consent.status if latest_consent.status else "unknown"}'
        }
    
    @staticmethod
    def patient_exists(db: Session, patient_id: uuid.UUID) -> bool:
        """Check if a patient exists in the database"""
        try:
            return db.query(exists().where(Patient.id == patient_id)).scalar()
        except Exception as e:
            logger.error(f"Error checking if patient exists {patient_id}: {str(e)}")
            return False
    
    @staticmethod
    def get_patient_consent_status(db: Session, patient_id: str) -> Optional[ConsentRequest]:
        """Get current consent request for a patient"""
        try:
            patient_uuid = uuid.UUID(patient_id)
            
            consent_request = db.query(ConsentRequest).filter(
                ConsentRequest.patient_id == patient_uuid
            ).order_by(ConsentRequest.created_at.desc()).first()
            
            return consent_request
            
        except ValueError:
            # Invalid UUID format
            logger.warning(f"Invalid patient_id format: {patient_id}")
            return None
        except Exception as e:
            logger.error(f"Error getting consent status for patient {patient_id}: {str(e)}")
            return None
    
    @staticmethod
    def get_consent_status(db: Session, patient_id: uuid.UUID) -> Optional[str]:
        """Get current consent status for a patient"""
        
        consent_request = db.query(ConsentRequest).filter(
            ConsentRequest.patient_id == patient_id
        ).order_by(ConsentRequest.created_at.desc()).first()
        
        return consent_request.status if consent_request else None 