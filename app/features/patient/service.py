import json
import logging
import hashlib
from typing import Dict, Any, Optional
from sqlalchemy.orm import Session
from sqlalchemy import func
import os
from datetime import datetime, date

from app.models.patient import Patient, PatientResponse
from app.models.form import FormVersion
from app.utils.encryption import EncryptionService
from .schema import PatientListResponse, PatientSummary, PatientPHI, CreatePatientRequest

logger = logging.getLogger(__name__)


class PatientService:
    """
    Service for patient creation and management.
    
    This service abstracts patient creation logic, particularly for the 
    consent-first workflow where patients are created from Dropbox Sign
    consent form data.
    """



    @staticmethod
    def _hash_email(email: str) -> str:
        """Generate a secure hash of the email address for efficient lookups."""
        salt = os.environ.get('EMAIL_SALT', 'sylva_health_email_salt_2025')
        return hashlib.sha256(f"{salt}{email.lower()}".encode()).hexdigest()

    @staticmethod
    def _extract_patient_data_from_consent(consent_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Extract patient data from Dropbox Sign consent form fields.
        
        Args:
            consent_data: Dictionary containing form field data from Dropbox Sign
            
        Returns:
            Dictionary with extracted patient information
        """
        # Map Dropbox Sign form field API IDs to patient data
        field_mapping = {
            'patient_full_name': 'full_name',
            'patient_email': 'email',
            'patient_dob': 'date_of_birth'
        }
        
        patient_data = {}
        
        for api_id, patient_field in field_mapping.items():
            if api_id in consent_data:
                patient_data[patient_field] = consent_data[api_id]
        
        # Add timestamp for when consent was provided
        patient_data['consent_provided_at'] = datetime.utcnow().isoformat()
        
        logger.info(f"Extracted patient data fields: {list(patient_data.keys())}")
        return patient_data

    @staticmethod
    def create_patient(db: Session, patient_request: CreatePatientRequest) -> Patient:
        """
        Create a new patient record from frontend form data or return existing patient.
        
        Args:
            db: SQLAlchemy database session
            patient_request: Patient creation request data
            
        Returns:
            Patient object (newly created or existing)
            
        Raises:
            Exception: If patient creation fails
        """
        logger.info(f"Creating patient for {patient_request.email}")
        
        # Check for existing patient with same email
        existing_patient = PatientService.find_patient_by_email(db, patient_request.email)
        
        if existing_patient:
            logger.info(f"Patient with email {patient_request.email} already exists, returning existing patient")
            return existing_patient
        
        # Prepare patient data
        patient_data = {
            'email': str(patient_request.email),
            'full_name': patient_request.full_name,
            'date_of_birth': patient_request.date_of_birth.isoformat(),
            'phone_number': patient_request.phone_number,
            'consent_provided_at': datetime.utcnow().isoformat()
        }
        
        try:
            # Encrypt PHI data
            encrypted_phi = EncryptionService.encrypt_data(json.dumps(patient_data))
            
            # Generate email hash for efficient lookups
            email_hash = PatientService._hash_email(patient_request.email)
            
            # Create patient record
            patient = Patient(
                encrypted_phi=encrypted_phi,
                email_hash=email_hash
            )
            
            db.add(patient)
            db.commit()
            db.refresh(patient)
            
            logger.info(f"✅ Patient {patient.id} created successfully for {patient_request.email}")
            return patient
            
        except Exception as e:
            db.rollback()
            logger.error(f"Failed to create patient for {patient_request.email}: {str(e)}")
            raise

    @staticmethod
    def create_patient_from_consent(db: Session, consent_data: Dict[str, Any]) -> Patient:
        """
        Create a new patient record from Dropbox Sign consent form data.
        
        This method extracts patient information from the signed consent form,
        encrypts the PHI data, and creates a new patient record in the database.
        
        Args:
            db: SQLAlchemy database session
            consent_data: Dictionary containing form field data from Dropbox Sign
            
        Returns:
            Created Patient object
            
        Raises:
            ValueError: If required patient data is missing
            Exception: If patient creation fails
        """
        logger.info("Creating patient from consent data")
        
        # Extract patient data from consent form fields
        patient_data = PatientService._extract_patient_data_from_consent(consent_data)
        
        # Validate required fields
        required_fields = ['full_name', 'email']
        missing_fields = [field for field in required_fields if field not in patient_data]
        
        if missing_fields:
            raise ValueError(f"Missing required patient data fields: {missing_fields}")
        
        # Check for existing patient with same email
        email = patient_data['email']
        existing_patient = PatientService.find_patient_by_email(db, email)
        
        if existing_patient:
            logger.warning(f"Patient with email {email} already exists")
            raise ValueError(f"Patient with email {email} already exists")
        
        try:
            # Encrypt the PHI data
            encrypted_phi = EncryptionService.encrypt_data(json.dumps(patient_data))
            
            # Generate email hash for efficient lookups
            email_hash = PatientService._hash_email(email)
            
            # Create the patient record
            patient = Patient(
                encrypted_phi=encrypted_phi,
                email_hash=email_hash
            )
            db.add(patient)
            db.flush()  # Get the ID without committing
            
            logger.info(f"Successfully created patient with ID: {patient.id}")
            return patient
            
        except Exception as e:
            logger.error(f"Failed to create patient: {str(e)}")
            db.rollback()
            raise

    @staticmethod
    def find_patient_by_email(db: Session, email: str) -> Optional[Patient]:
        """
        Find a patient by email address using secure hash lookup.
        
        This method uses an indexed email hash for O(1) lookup performance
        without decrypting PHI data, improving both security and efficiency.
        
        Args:
            db: SQLAlchemy database session
            email: Email address to search for
            
        Returns:
            Patient object if found, None otherwise
        """
        logger.debug(f"Searching for patient with email: {email}")
        
        # Generate hash of the email for secure, efficient lookup
        email_hash = PatientService._hash_email(email)
        
        # Use indexed lookup - O(1) performance
        patient = db.query(Patient).filter(Patient.email_hash == email_hash).first()
        
        if patient:
            logger.debug(f"Found patient with email {email}: {patient.id}")
        else:
            logger.debug(f"No patient found with email: {email}")
            
        return patient

    @staticmethod
    def get_patient_phi_data(db: Session, patient: Patient) -> Dict[str, Any]:
        """
        Decrypt and return patient PHI data.
        
        Args:
            db: SQLAlchemy database session
            patient: Patient object
            
        Returns:
            Dictionary containing decrypted PHI data
            
        Raises:
            Exception: If decryption fails
        """
        try:
            phi_data = json.loads(EncryptionService.decrypt_data(patient.encrypted_phi))
            logger.debug(f"Successfully decrypted PHI for patient {patient.id}")
            return phi_data
        except Exception as e:
            logger.error(f"Failed to decrypt PHI for patient {patient.id}: {str(e)}")
            raise

    @staticmethod
    def update_patient_phi(db: Session, patient: Patient, phi_updates: Dict[str, Any]) -> Patient:
        """
        Update patient PHI data.
        
        Args:
            db: SQLAlchemy database session
            patient: Patient object to update
            phi_updates: Dictionary of PHI data to update
            
        Returns:
            Updated Patient object
        """
        try:
            # Decrypt current PHI data
            current_phi = PatientService.get_patient_phi_data(db, patient)
            
            # Merge with updates
            current_phi.update(phi_updates)
            current_phi['updated_at'] = datetime.utcnow().isoformat()
            
            # Re-encrypt and save
            patient.encrypted_phi = EncryptionService.encrypt_data(json.dumps(current_phi))
            db.flush()
            
            logger.info(f"Successfully updated PHI for patient {patient.id}")
            return patient
            
        except Exception as e:
            logger.error(f"Failed to update PHI for patient {patient.id}: {str(e)}")
            db.rollback()
            raise

    @staticmethod
    def get_all_patients_for_admin(
        db: Session, 
        skip: int = 0, 
        limit: int = 50
    ) -> PatientListResponse:
        """
        Retrieve all patients with decrypted PHI data for admin access.
        
        This method is only for admin use and provides full access to patient data
        including encrypted PHI for compliance and management purposes.
        
        Args:
            db: Database session
            skip: Number of records to skip for pagination
            limit: Maximum number of records to return (max 100)
            
        Returns:
            PatientListResponse containing patients list, total count, and pagination info
        """
        logger.info(f"Admin retrieving patients list (skip: {skip}, limit: {limit})")
        
        # Limit the maximum page size for performance
        limit = min(limit, 100)
        
        total_count = db.query(Patient).count()
        
        if total_count == 0:
            return PatientListResponse(
                patients=[],
                total_count=0,
                page=1,
                page_size=limit,
                message="No patients found"
            )
        
        # Get patients with response counts and most recent form version
        # Use a subquery to get the latest form version for each patient based on their most recent response
        latest_response_subquery = db.query(
            PatientResponse.patient_id,
            PatientResponse.form_version_id,
            func.row_number().over(
                partition_by=PatientResponse.patient_id,
                order_by=PatientResponse.created_at.desc()
            ).label('rn')
        ).subquery()
        
        latest_form_cte = db.query(
            latest_response_subquery.c.patient_id,
            FormVersion.form_version
        ).join(
            FormVersion, latest_response_subquery.c.form_version_id == FormVersion.id
        ).filter(
            latest_response_subquery.c.rn == 1
        ).subquery()
        
        patients_query = db.query(
            Patient,
            func.count(PatientResponse.id).label('response_count'),
            func.coalesce(func.max(latest_form_cte.c.form_version), 'unknown').label('form_version')
        ).outerjoin(
            PatientResponse, Patient.id == PatientResponse.patient_id
        ).outerjoin(
            latest_form_cte, Patient.id == latest_form_cte.c.patient_id
        ).group_by(
            Patient.id
        ).order_by(
            Patient.created_at.desc()
        ).offset(skip).limit(limit)
        
        patients_data = patients_query.all()
        
        patient_summaries = []
        
        for patient_data in patients_data:
            patient = patient_data[0]
            response_count = patient_data[1]
            form_version = patient_data[2] or "unknown"
            
            try:
                decrypted_phi = EncryptionService.decrypt_data(patient.encrypted_phi)
                phi_data_dict = json.loads(decrypted_phi)
                phi_data = PatientPHI(**phi_data_dict)
                
                patient_summary = PatientSummary(
                    id=patient.id,
                    phi_data=phi_data,
                    response_count=response_count,
                    form_version=form_version,
                    created_at=patient.created_at,
                    updated_at=patient.updated_at
                )
                
                patient_summaries.append(patient_summary)
                
            except Exception as e:
                logger.error(f"Error decrypting PHI for patient {patient.id}: {str(e)}")
                continue
        
        page = (skip // limit) + 1
        
        logger.info(f"Successfully retrieved {len(patient_summaries)} patients for admin")
        
        return PatientListResponse(
            patients=patient_summaries,
            total_count=total_count,
            page=page,
            page_size=limit,
            message=f"Retrieved {len(patient_summaries)} patients (page {page})"
        ) 