import logging
from fastapi import APIRouter, Depends, Query, Request, HTTPException
from sqlalchemy.orm import Session
from typing import List

from app.utils.database import DbSession
from app.utils.dependencies import AdminUser
from app.models.user import User
from app.utils.audit import AuditLogger, AuditEventType, AuditOutcome
from .service import PatientService
from .schema import PatientListResponse, CreatePatientRequest, CreatePatientResponse

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/patient", tags=["patients"])


@router.post("/create", response_model=CreatePatientResponse)
def create_patient(
    db: DbSession,
    request: CreatePatientRequest,
):
    """
    Create a new patient record.
    
    **Public Access** - No authentication required
    
    This endpoint creates a new patient record with the provided information.
    Used in the consent-first workflow where patients are created before consent initiation.
    
    **Security & Compliance:**
    - All patient data is encrypted before storage
    - HIPAA compliant data handling
    - Returns existing patient if email already exists
    - Age validation (13-120 years)
    
    **Use Cases:**
    - Frontend patient registration
    - Consent-first workflow initialization
    - Patient onboarding
    """
    try:
        patient = PatientService.create_patient(db, request)
        
        logger.info(f"Patient {patient.id} ready for consent workflow")
        
        return CreatePatientResponse(
            patient_id=str(patient.id),
            message="Patient ready for consent workflow"
        )
        
    except Exception as e:
        logger.error(f"Error creating patient: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to create patient")


@router.get("/list", response_model=PatientListResponse)
def get_all_patients(
    db: DbSession,
    request: Request,
    current_user: AdminUser,
    skip: int = Query(0, ge=0, description="Number of records to skip for pagination"),
    limit: int = Query(50, ge=1, le=100, description="Maximum number of records to return")
):
    """
    Get all patients who have submitted forms (Admin only).
    
    **Admin Access Required**
    
    This endpoint provides access to all patient data including encrypted PHI
    for administrative purposes. Only users with admin role can access this data.
    
    **Security & Compliance:**
    - Requires valid admin authentication
    - All patient data is decrypted for admin review
    - Access is logged for audit purposes
    - HIPAA compliant data handling
    
    **Features:**
    - Paginated results for performance
    - Includes patient PHI (contact information)
    - Shows response counts per patient
    - Form version identification
    - Creation and update timestamps
    
    **Use Cases:**
    - Patient data management
    - Compliance reviews
    - System administration
    - Data quality assurance
    """
    try:
        result = PatientService.get_all_patients_for_admin(db, skip, limit)
        
        # Log PHI access for HIPAA compliance
        AuditLogger.log_phi_access(
            db=db,
            user=current_user,
            access_type="BULK_VIEW",
            request=request,
            additional_data={
                "patient_count": len(result.patients),
                "page": result.page,
                "total_count": result.total_count,
                "endpoint": "/admin/patients"
            }
        )
        
        logger.info(f"Admin {current_user.email} retrieved {len(result.patients)} patients (page {result.page})")
        return result
        
    except Exception as e:
        AuditLogger.log_event(
            db=db,
            event_type=AuditEventType.SYSTEM_ERROR,
            action="Failed to retrieve patient list",
            user=current_user,
            resource_type="patient_phi",
            request=request,
            outcome=AuditOutcome.ERROR,
            additional_data={
                "error": str(e),
                "endpoint": "/admin/patients"
            }
        )
        
        logger.error(f"Failed to retrieve patient list for admin {current_user.email}: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail="Failed to retrieve patient list. Please try again or contact support."
        ) 