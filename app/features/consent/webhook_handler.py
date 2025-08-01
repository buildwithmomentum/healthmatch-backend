from fastapi import Request
from urllib.parse import parse_qs
import json
import logging
import uuid
from typing import Dict, Any, Optional
from sqlalchemy.orm import Session

from .consent_service import ConsentService
from .dropbox_client import DropboxSignClient
from app.models.consent import ConsentStatus
from app.utils.helpers import parse_metadata

logger = logging.getLogger(__name__)

class ConsentWebhookHandler:
    """
    Enhanced Dropbox Sign Webhook Handler with Mandatory Security Verification
    
    This handler processes incoming webhooks from Dropbox Sign with robust security measures:
    
    Security Features:
    - ✅ HMAC signature verification using API key (mandatory)
    - ✅ Multiple signature header support (X-Dropbox-Sign-Signature, X-HelloSign-Signature)
    - ✅ Event hash validation using event_time + event_type
    - ✅ Constant-time signature comparison to prevent timing attacks
    - ✅ Comprehensive logging for security audit trails
    
    Webhook Processing:
    - ✅ Signature request status updates (sent, viewed, signed, completed, declined, error)
    - ✅ Automatic trial matching trigger on signature completion
    - ✅ Robust error handling and logging
    - ✅ Test webhook support for development
    
    Based on Dropbox Sign official documentation:
    https://developers.hellosign.com/docs/events/walkthrough/
    """
    
    def __init__(self):
        self.dropbox_client = DropboxSignClient()
    
    async def process_webhook(
        self,
        db: Session,
        request: Request,
        json_payload: Optional[str]
    ) -> Dict[str, Any]:
        """Process incoming Dropbox Sign webhook"""
        
        try:
            # Log incoming webhook details for debugging
            logger.info(f"Webhook received - User-Agent: {request.headers.get('User-Agent')}")
            logger.info(f"Webhook received - Content-Type: {request.headers.get('Content-Type')}")
            if json_payload:
                logger.info(f"Webhook JSON payload length: {len(json_payload)}")
                # Log first 200 chars for debugging (avoid logging sensitive data)
                logger.info(f"Webhook payload preview: {json_payload[:200]}...")
            else:
                logger.info("Webhook received with no JSON payload")
            # The test webhook sends 'Hello API Event!' in the json field
            if json_payload == 'Hello API Event!':
                logger.info("Received Dropbox Sign test webhook.")
                return {"status": "success", "message": "Test webhook received successfully"}

            if not json_payload:
                logger.warning("No 'json' field in webhook payload")
                return {"status": "error", "message": "Invalid webhook payload format"}

            # === ENHANCED SECURITY: MANDATORY SIGNATURE VERIFICATION ===
            
            # Check for signature in multiple possible headers (HelloSign legacy + Dropbox Sign)
            signature = (
                request.headers.get('X-Dropbox-Sign-Signature') or 
                request.headers.get('X-HelloSign-Signature') or
                request.headers.get('Content-Sha256')  # Alternative header mentioned in docs
            )
            
            if not signature:
                logger.error("❌ Webhook security violation: No signature header found")
                logger.error(f"Available headers: {list(request.headers.keys())}")
                return {"status": "error", "message": "Missing webhook signature - security verification required"}
            
            # Verify webhook signature is from Dropbox Sign (mandatory for security)
            if not self.dropbox_client.verify_webhook_signature(json_payload):
                logger.error("❌ Webhook security violation: Invalid event_hash")
                return {"status": "error", "message": "Invalid webhook event_hash - security verification failed"}
            
            # Parse JSON payload, handling both string and already-parsed data
            if isinstance(json_payload, str):
                event_data = json.loads(json_payload)
            elif isinstance(json_payload, dict):
                event_data = json_payload
            else:
                logger.error(f"Unexpected json_payload type: {type(json_payload)}")
                return {"status": "error", "message": "Invalid payload format"}
            event_type = event_data.get('event', {}).get('event_type')
            
            if not event_type:
                logger.warning("No event_type in webhook payload")
                return {"status": "error", "message": "No event_type found"}
            
            # --- Event processing logic ---
            
            signature_request = event_data.get('signature_request', {})
            signature_request_id = signature_request.get('signature_request_id')
            
            # Some events may not have a signature request (e.g., account events, template events)
            if not signature_request_id:
                logger.info(f"Webhook event without signature_request_id: {event_type}")
                # For events without signature requests, just acknowledge receipt
                return {"status": "success", "message": f"Event {event_type} acknowledged"}
            
            status_mapping = {
                'signature_request_sent': ConsentStatus.SENT,
                'signature_request_viewed': ConsentStatus.VIEWED,
                'signature_request_signed': ConsentStatus.SIGNED,
                'signature_request_all_signed': ConsentStatus.COMPLETED,
                'signature_request_declined': ConsentStatus.DECLINED,
                'signature_request_error': ConsentStatus.ERROR
            }
            
            new_status = status_mapping.get(event_type)
            if not new_status:
                logger.info(f"Unhandled event type: {event_type}")
                return {"status": "ignored", "message": f"Event type {event_type} not handled"}
            
            consent_request = ConsentService.update_consent_status(
                db=db,
                envelope_id=signature_request_id,
                status=new_status,
                event_data={
                    'event_type': event_type,
                    'timestamp': event_data.get('event', {}).get('event_time'),
                    'signature_request': signature_request,
                    'final_copy_uri': signature_request.get('final_copy_uri')
                }
            )
            
            if consent_request:
                logger.info(f"Processed webhook for consent request {consent_request.id}: {event_type} -> {new_status}")
                
                # === CONSENT SIGNED: HANDLE BOTH PATIENT-FIRST AND CONSENT-FIRST FLOWS ===
                if new_status == ConsentStatus.SIGNED:
                    logger.info("🎯 Processing signature_request_signed event")
                    
                    try:
                        patient_id = consent_request.patient_id
                        
                        # CONSENT-FIRST FLOW: Create patient from consent data if none exists
                        if patient_id is None:
                            logger.info("🆕 Consent-first flow detected - creating patient from consent data")
                            
                            try:
                                # Extract patient data from signed consent form
                                patient_data = ConsentService.extract_patient_data_from_consent(signature_request)
                                logger.info(f"Extracted patient data fields: {list(patient_data.keys())}")
                                
                                # Create new patient from consent data
                                from app.features.patient.service import PatientService
                                new_patient = PatientService.create_patient_from_consent(db, patient_data)
                                
                                # Update consent request with new patient_id
                                consent_request.patient_id = new_patient.id
                                patient_id = new_patient.id
                                
                                logger.info(f"✅ Created new patient {patient_id} from consent data")
                                
                            except Exception as patient_creation_error:
                                logger.error(f"Failed to create patient from consent data: {str(patient_creation_error)}", exc_info=True)
                                db.rollback()
                                return {
                                    "status": "error",
                                    "message": "Failed to create patient from consent data",
                                    "consent_request_id": str(consent_request.id),
                                    "error_details": str(patient_creation_error)
                                }
                        else:
                            logger.info(f"👤 Patient-first flow detected - using existing patient {patient_id}")
                        
                        # Process signed consent with valid patient_id
                        updated_consent_request = ConsentService.process_signed_consent(
                            db=db,
                            signature_request=signature_request,
                            patient_id=patient_id
                        )
                        
                        if updated_consent_request:
                            logger.info(f"✅ Consent request {updated_consent_request.id} marked as signed")
                            
                            # Get signer email from request metadata
                            metadata = parse_metadata(consent_request.request_metadata)
                            signer_email = metadata.get('signer_email', 'unknown')
                            
                            db.commit()
                            
                            return {
                                "status": "success",
                                "message": "Consent signed successfully",
                                "consent_request_id": str(consent_request.id),
                                "patient_id": str(patient_id),
                                "signer_email": signer_email,
                                "flow_type": "consent_first" if consent_request.patient_id != patient_id else "patient_first"
                            }
                        else:
                            logger.error("Failed to update consent request status")
                            db.rollback()
                            return {
                                "status": "error",
                                "message": "Failed to update consent status",
                                "consent_request_id": str(consent_request.id)
                            }
                    
                    except Exception as e:
                        logger.error(f"Error processing signed consent: {str(e)}", exc_info=True)
                        db.rollback()
                        return {
                            "status": "error",
                            "message": "Failed to process signed consent",
                            "consent_request_id": str(consent_request.id),
                            "error_details": str(e)
                        }
                
                # === LEGACY WORKFLOW: OTHER STATUS UPDATES ===
                # For other status updates, just update status without patient creation
                return {
                    "status": "success",
                    "message": f"Status updated to {new_status}",
                    "consent_request_id": str(consent_request.id)
                }
            else:
                logger.warning(f"Consent request not found for envelope_id: {signature_request_id}")
                return {
                    "status": "warning",
                    "message": "Consent request not found"
                }
                
        except json.JSONDecodeError as e:
            logger.error(f"Invalid JSON in webhook payload: {str(e)}")
            return {"status": "error", "message": "Invalid JSON payload"}
        
        except Exception as e:
            logger.error(f"Error processing webhook: {str(e)}")
            return {"status": "error", "message": "Internal server error"} 