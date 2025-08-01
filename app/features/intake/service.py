import json
import logging
from typing import Dict, Any, Optional
from sqlalchemy.orm import Session
from sqlalchemy import text
import uuid
from sqlalchemy import func

from app.models.patient import Patient, PatientResponse
from app.models.form import FormVersion, Question
from app.models.consent import ConsentRequest, ConsentStatus
from app.features.forms.service import FormVersionService, QuestionService
from app.features.matching.service import MatchingService
from app.utils.encryption import EncryptionService
from .schema import IntakeSubmission, IntakeResponse

logger = logging.getLogger(__name__)

class IntakeService:

    @staticmethod
    def _get_form_questions_map(db: Session, form_version_id: str) -> Dict[str, Question]:
        from app.models.form import FormQuestion
        
        form_questions = db.query(FormQuestion).join(Question).filter(
            FormQuestion.form_version_id == form_version_id
        ).order_by(FormQuestion.display_order).all()
        
        question_map = {}
        
        for fq in form_questions:
            question_text = fq.question.text.lower()
            
            if "age" in question_text:
                question_map["age"] = fq.question
            elif "zip" in question_text:
                question_map["zip_code"] = fq.question
            elif "diagnosed with any of the following conditions" in question_text:
                question_map["diagnosed_conditions"] = fq.question
            elif "disqualify" in question_text:
                question_map["disqualifying_conditions"] = fq.question
            elif "pregnant" in question_text:
                question_map["pregnant_or_breastfeeding"] = fq.question
            elif "psychiatric medications" in question_text:
                question_map["psychiatric_medications"] = fq.question
            elif "tapering" in question_text:
                question_map["open_to_tapering"] = fq.question
            elif "how many different treatments" in question_text:
                question_map["past_treatments_count"] = fq.question
            elif "undergone any of the following" in question_text:
                question_map["treatment_history"] = fq.question
            elif "in-person sessions" in question_text:
                question_map["in_person_availability"] = fq.question
            elif "reliable transportation" in question_text:
                question_map["transportation_access"] = fq.question
            elif "major life changes" in question_text:
                question_map["major_life_changes"] = fq.question
            elif "disability benefits" in question_text:
                question_map["legal_or_disability_status"] = fq.question
            elif "interest in psychedelic treatment" in question_text:
                question_map["psychedelic_interest"] = fq.question
            elif "emotional state" in question_text:
                question_map["emotional_state"] = fq.question
            elif "support you through this process" in question_text:
                question_map["has_support_system"] = fq.question
            elif "hopes or goals" in question_text:
                question_map["treatment_goals"] = fq.question
            elif "used psychedelics before" in question_text:
                question_map["past_psychedelic_use"] = fq.question
            elif "hear about sylva health" in question_text:
                question_map["referral_source"] = fq.question
            elif "screening purposes only" in question_text:
                question_map["consent_acknowledged"] = fq.question
            elif "may we contact you" in question_text:
                question_map["preferred_contact_methods"] = fq.question
            # Note: Contact info fields (full_name, email, phone) are handled by consent workflow
            # and stored in patient PHI, so they are not mapped here for intake responses
        
        return question_map

    @staticmethod
    def _get_form_version_by_identifier(db: Session, form_version_identifier: str) -> Optional[FormVersion]:
        return db.query(FormVersion).filter(
            FormVersion.form_version == form_version_identifier
        ).first()

    @staticmethod
    def _verify_patient_consent(db: Session, patient_id: uuid.UUID) -> bool:
        """
        Verify that the patient exists and has completed the consent process.
        
        Args:
            db: Database session
            patient_id: UUID of the patient
            
        Returns:
            bool: True if patient has valid consent, False otherwise
            
        Raises:
            ValueError: If patient not found or consent verification fails
        """
        # Check if patient exists
        patient = db.query(Patient).filter(Patient.id == patient_id).first()
        if not patient:
            logger.warning(f"Patient {patient_id} not found during consent verification")
            raise ValueError(f"Patient with ID {patient_id} not found")
        
        # Check consent status
        consent_request = db.query(ConsentRequest).filter(
            ConsentRequest.patient_id == patient_id
        ).order_by(ConsentRequest.created_at.desc()).first()
        
        if not consent_request:
            logger.warning(f"No consent request found for patient {patient_id}")
            raise ValueError("Patient has not completed required consent process")
        
        # Verify consent is in valid state (signed or completed)
        valid_statuses = [ConsentStatus.SIGNED, ConsentStatus.COMPLETED]
        if consent_request.status not in valid_statuses:
            logger.warning(f"Invalid consent status '{consent_request.status}' for patient {patient_id}")
            raise ValueError(f"Patient consent status is '{consent_request.status}' - signature required before intake submission")
        
        logger.info(f"Consent verification successful for patient {patient_id} with status '{consent_request.status}'")
        return True

    @staticmethod
    def _store_patient_responses(
        db: Session, 
        patient: Patient, 
        form_version: FormVersion,
        responses: Dict[str, Any]
    ) -> int:
        stored_count = 0
        
        question_map = IntakeService._get_form_questions_map(db, form_version.id)
        logger.info(f"Loaded {len(question_map)} questions from database for form version {form_version.form_version}")
        
        for question_key, answer in responses.items():
            # Skip contact_info since it's already stored in patient PHI from consent workflow
            if question_key == "contact_info":
                logger.debug("Skipping contact_info - already stored in patient PHI from consent workflow")
                continue
            
            # Skip individual contact fields as they're handled by consent workflow  
            if question_key.startswith("contact_info."):
                logger.debug(f"Skipping {question_key} - contact data handled by consent workflow")
                continue
                
            question = question_map.get(question_key)
            if not question:
                # Log unmapped question but continue processing
                logger.warning(f"Could not map question key '{question_key}' to database question for form version {form_version.form_version}")
                continue
            
            answer_json = json.dumps(answer) if not isinstance(answer, str) else answer
            encrypted_answer = EncryptionService.encrypt_data(answer_json)
            
            # Create patient response
            patient_response = PatientResponse(
                patient_id=patient.id,
                question_id=question.id,
                form_version_id=form_version.id,
                encrypted_answer=encrypted_answer.encode()  # Store as bytes
            )
            
            db.add(patient_response)
            stored_count += 1
            
            logger.debug(f"Stored response for question '{question.text[:50]}...' with key '{question_key}'")
        
        return stored_count

    @staticmethod
    async def submit_intake_form(db: Session, submission: IntakeSubmission) -> IntakeResponse:
        """
        Process intake form submission for existing patients with consent verification.
        
        Steps:
        1. Validate patient_id is provided and patient exists
        2. Verify patient has completed consent process
        3. Validate form version exists
        4. Store individual encrypted responses for existing patient (excluding contact info)
        5. Trigger trial matching process
        6. Return submission confirmation
        
        Note: Patient creation and contact info storage occurs through the consent-first workflow.
        """
        try:
            # Validate patient_id is provided
            if not submission.patient_id:
                raise ValueError("patient_id is required for intake submission")
            
            # Convert string UUID to UUID object if needed
            if isinstance(submission.patient_id, str):
                patient_id = uuid.UUID(submission.patient_id)
            else:
                patient_id = submission.patient_id
            
            # Verify patient exists and has valid consent
            IntakeService._verify_patient_consent(db, patient_id)
            
            # Get patient record (we know it exists from verification)
            patient = db.query(Patient).filter(Patient.id == patient_id).first()
            
            # Validate form version exists
            form_version = db.query(FormVersion).filter(FormVersion.id == submission.form_version_id).first()
            if not form_version:
                logger.error(f"Form version '{submission.form_version_id}' not found in database. Ensure populate_sylva_form.py has been run.")
                raise ValueError(f"Form version '{submission.form_version_id}' not found")
            
            # Store patient responses for existing patient (contact info handled by consent workflow)
            responses_stored = IntakeService._store_patient_responses(
                db, patient, form_version, submission.responses
            )
            
            # Commit transaction
            db.commit()
            
            # Trigger trial matching for the patient (after successful commit)
            try:
                matching_service = MatchingService()
                matches = await matching_service.trigger_matching_for_patient(
                    db=db,
                    patient_id=patient_id
                )
                logger.info(f"Triggered trial matching for patient {patient_id} - created {len(matches)} matches")
            except Exception as e:
                # Log matching error but don't fail the intake submission
                logger.error(f"Error triggering trial matching for patient {patient_id}: {str(e)}")
                # Note: We don't raise here because intake submission was successful
            
            logger.info(f"Successfully processed intake submission for existing patient {patient.id} - stored {responses_stored} responses")
            
            return IntakeResponse(
                patient_id=patient.id,
                responses_stored=responses_stored,
                form_version_id=submission.form_version_id,
                submitted_at=submission.submitted_at,
                message="Intake form submitted successfully for existing patient"
            )
            
        except ValueError as e:
            # These are validation errors that should be returned to the user
            db.rollback()
            logger.warning(f"Validation error in intake submission: {str(e)}")
            raise
            
        except Exception as e:
            # These are unexpected system errors
            db.rollback()
            logger.error(f"Unexpected error processing intake submission: {str(e)}")
            raise

    @staticmethod
    def get_patient_phi(db: Session, patient_id: str) -> Optional[Dict[str, Any]]:
        """
        Decrypt and return patient PHI data (admin only function).
        This should only be used by authorized admin users.
        """
        patient = db.query(Patient).filter(Patient.id == uuid.UUID(patient_id)).first()
        if not patient:
            return None
        
        try:
            decrypted_phi = EncryptionService.decrypt_data(patient.encrypted_phi)
            return json.loads(decrypted_phi)
        except Exception as e:
            logger.error(f"Error decrypting patient PHI: {str(e)}")
            return None

    @staticmethod
    def get_patient_responses(db: Session, patient_id: str) -> Optional['PatientResponsesRead']:
        """
        Retrieve and decrypt all patient responses with question details.
        
        For demonstration purposes only - shows how encrypted data can be 
        retrieved and decrypted for authorized access.
        
        Returns:
            PatientResponsesRead object containing patient PHI and form responses, or None if not found
        """
        from app.models.form import FormVersion
        from .schema import PatientResponsesRead, QuestionResponse, PatientPHI
        
        # Get patient record
        patient = db.query(Patient).filter(Patient.id == uuid.UUID(patient_id)).first()
        if not patient:
            logger.warning(f"Patient {patient_id} not found")
            return None
        
        try:
            decrypted_phi = EncryptionService.decrypt_data(patient.encrypted_phi)
            phi_data = json.loads(decrypted_phi)
        except Exception as e:
            logger.error(f"Error decrypting patient PHI for {patient_id}: {str(e)}")
            return None
        
        patient_responses = db.query(PatientResponse).join(Question).join(
            FormVersion, PatientResponse.form_version_id == FormVersion.id
        ).filter(PatientResponse.patient_id == patient_id).all()
        
        if not patient_responses:
            logger.warning(f"No responses found for patient {patient_id}")
            return None
        
        decrypted_responses = []
        form_version = None
        
        for response in patient_responses:
            try:
                decrypted_answer = EncryptionService.decrypt_data(response.encrypted_answer.decode())
                
                try:
                    answer_value = json.loads(decrypted_answer)
                except (json.JSONDecodeError, TypeError):
                    answer_value = decrypted_answer
                
                question_response = QuestionResponse(
                    question_id=response.question.id,
                    question_text=response.question.text,
                    question_type=response.question.question_type,
                    answer=answer_value,
                    created_at=response.created_at
                )
                
                decrypted_responses.append(question_response)
                
                # Set form version (should be same for all responses)
                if form_version is None:
                    form_version = response.form_version.form_version
                    
            except Exception as e:
                logger.error(f"Error decrypting response {response.id}: {str(e)}")
                continue
        
        if not decrypted_responses:
            logger.warning(f"No decryptable responses found for patient {patient_id}")
            return None
            
        patient_phi = PatientPHI(**phi_data)
        
        response_data = PatientResponsesRead(
            patient_id=patient.id,
            form_version=form_version or "unknown",
            phi_data=patient_phi,
            responses=decrypted_responses,
            total_responses=len(decrypted_responses),
            created_at=patient.created_at
        )
        
        return response_data

 