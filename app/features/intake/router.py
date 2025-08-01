from fastapi import APIRouter, Depends, HTTPException, status, Query, Request
from sqlalchemy.orm import Session
import logging
import uuid

from app.utils.dependencies import AdminUser
from app.models.user import User
from app.utils.audit import AuditLogger, AuditEventType, AuditOutcome
from .service import IntakeService
from .schema import IntakeSubmission, IntakeResponse, PatientResponsesRead
from app.utils.database import DbSession

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api", tags=["intake"])

@router.post("/intake", response_model=IntakeResponse, status_code=status.HTTP_201_CREATED)
async def submit_intake_form(
    db: DbSession,
    submission: IntakeSubmission,
    request: Request
):
    try:
        result = await IntakeService.submit_intake_form(db, submission)
        
        AuditLogger.log_event(
            db=db,
            event_type=AuditEventType.INTAKE_SUBMIT,
            action="Patient intake form submitted for existing patient",
            resource_type="patient",
            resource_id=result.patient_id,
            request=request,
            outcome=AuditOutcome.SUCCESS,
            event_data={
                "form_version": result.form_version_id,
                "responses_stored": result.responses_stored,
                "submitted_at": result.submitted_at.isoformat(),
                "user_id": submission.user_id,
                "patient_id": str(submission.patient_id)
            }
        )
        
        logger.info(f"Intake form submitted successfully for existing patient {result.patient_id}")
        return result
        
    except ValueError as e:
        error_message = str(e)
        
        # Determine appropriate HTTP status code based on error type
        if "patient_id is required" in error_message or "Invalid patient_id format" in error_message:
            status_code = status.HTTP_400_BAD_REQUEST
            audit_error_type = "validation"
        elif "not found" in error_message:
            status_code = status.HTTP_404_NOT_FOUND  
            audit_error_type = "patient_not_found"
        elif "consent" in error_message.lower():
            status_code = status.HTTP_403_FORBIDDEN
            audit_error_type = "consent_verification_failed"
        else:
            status_code = status.HTTP_400_BAD_REQUEST
            audit_error_type = "validation"
        
        AuditLogger.log_event(
            db=db,
            event_type=AuditEventType.INTAKE_SUBMIT,
            action="Failed intake form submission - validation error",
            resource_type="patient",
            resource_id=submission.patient_id if hasattr(submission, 'patient_id') else None,
            request=request,
            outcome=AuditOutcome.FAILURE,
            error_message=error_message,
            event_data={
                "form_version": submission.form_version_id,
                "user_id": submission.user_id,
                "patient_id": str(submission.patient_id) if hasattr(submission, 'patient_id') else None,
                "error_type": audit_error_type
            }
        )
        
        logger.warning(f"Invalid intake submission: {error_message}")
        raise HTTPException(
            status_code=status_code,
            detail=error_message
        )
        
    except Exception as e:
        # Activate database fallback on system errors
        db.fallback()
        
        # Try to log the error, but don't fail if database is unavailable
        try:
            AuditLogger.log_event(
                db=db,
                event_type=AuditEventType.SYSTEM_ERROR,
                action="Failed intake form submission - system error",
                resource_type="patient",
                resource_id=submission.patient_id if hasattr(submission, 'patient_id') else None,
                request=request,
                outcome=AuditOutcome.ERROR,
                error_message=str(e),
                event_data={
                    "form_version": submission.form_version_id,
                    "user_id": submission.user_id,
                    "patient_id": str(submission.patient_id) if hasattr(submission, 'patient_id') else None,
                    "error_type": "system"
                }
            )
        except Exception as audit_error:
            logger.error(f"Failed to log audit event during fallback: {audit_error}")
        
        logger.error(f"Error processing intake submission: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error processing form submission"
        )



@router.get("/admin/patient/{patient_id}/responses", response_model=PatientResponsesRead)
def get_patient_responses(
    db: DbSession,
    patient_id: str,
    request: Request,
    current_user: AdminUser
):
    """
    Get complete patient responses including PHI data (Admin only).
    
    **Admin Access Required**
    
    This endpoint provides complete access to patient data including decrypted PHI
    and all form responses. Only users with admin role can access this sensitive data.
    
    **Security & Compliance:**
    - Requires valid admin authentication
    - All patient data access is logged for audit purposes
    - HIPAA compliant data handling
    
    **Use Cases:**
    - Patient data review and verification
    - System administration and debugging
    - Data quality assurance
    - Integration testing and development
    """
    try:
        try:
            uuid.UUID(patient_id)
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid patient ID format"
            )
        
        result = IntakeService.get_patient_responses(db, patient_id)
        
        if not result:
            AuditLogger.log_phi_access(
                db=db,
                user=current_user,
                patient_id=uuid.UUID(patient_id),
                access_type="VIEW",
                request=request,
                additional_data={
                    "outcome": "NOT_FOUND",
                    "endpoint": f"/admin/patient/{patient_id}/responses"
                }
            )
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Patient not found or no responses available"
            )
        
        AuditLogger.log_phi_access(
            db=db,
            user=current_user,
            patient_id=uuid.UUID(patient_id),
            access_type="VIEW",
            request=request,
            additional_data={
                "response_count": result.total_responses,
                "form_version": result.form_version_id,
                "endpoint": f"/admin/patient/{patient_id}/responses"
            }
        )
        
        logger.info(f"Admin {current_user.email} retrieved responses for patient {patient_id}")
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving patient responses for admin {current_user.email}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error retrieving patient data"
        ) 