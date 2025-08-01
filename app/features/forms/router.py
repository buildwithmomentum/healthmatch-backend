from fastapi import APIRouter, Depends, HTTPException, status, Query, Request
from sqlalchemy.orm import Session
from typing import List, Optional
import uuid

from app.utils.database import DbSession
from app.utils.dependencies import AdminUser, AdminOrSponsorUser, get_current_user_optional
from app.utils.audit import AuditLogger, AuditEventType, AuditOutcome
from app.utils.rate_limiter import limiter
from app.models.user import User
from app.features.forms.service import FormService, FormVersionService, QuestionService
from app.features.forms.schema import (
    FormCreate, FormUpdate, FormResponse, FormSummaryResponse,
    FormVersionCreate, FormVersionUpdate, FormVersionResponse, FormDefinitionResponse,
    QuestionCreate, QuestionUpdate, QuestionResponse
)

router = APIRouter(prefix="/forms", tags=["forms"])

@router.post("", response_model=FormResponse, status_code=status.HTTP_201_CREATED)
def create_form(
    db: DbSession,
    form_data: FormCreate,
    current_user: AdminUser
):
    return FormService.create_form(db, form_data)

@router.get("", response_model=List[FormSummaryResponse])
def get_forms(
    db: DbSession,
    current_user: AdminOrSponsorUser,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000)
):
    forms_with_counts = FormService.get_forms_with_counts(db, skip, limit)
    return [
        FormSummaryResponse(
            id=form_data['id'],
            name=form_data['name'],
            description=form_data['description'],
            active_version_count=form_data['active_version_count'],
            total_versions=form_data['total_versions'],
            created_at=form_data['created_at'],
            updated_at=form_data['updated_at']
        )
        for form_data in forms_with_counts
    ]

# Question routes - placed before parameterized routes to prevent conflicts
@router.post("/questions", response_model=QuestionResponse, status_code=status.HTTP_201_CREATED)
def create_question(
    db: DbSession,
    current_user: AdminUser,
    question_data: QuestionCreate,
    
):
    return QuestionService.create_question(db, question_data)

@router.get("/questions", response_model=List[QuestionResponse])
def get_questions(
    db: DbSession,
    current_user: AdminOrSponsorUser,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000)
):
    return QuestionService.get_questions(db, skip, limit)

@router.get("/questions/{question_id}", response_model=QuestionResponse)
def get_question(
    db: DbSession,
    question_id: uuid.UUID,
    current_user: AdminOrSponsorUser
):
    question = QuestionService.get_question(db, question_id)
    if not question:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Question not found")
    return question

@router.put("/questions/{question_id}", response_model=QuestionResponse)
def update_question(
    db: DbSession,
    question_id: uuid.UUID,
    question_data: QuestionUpdate,
    current_user: AdminUser
):
    question = QuestionService.update_question(db, question_id, question_data)
    if not question:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Question not found")
    return question

@router.delete("/questions/{question_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_question(
    db: DbSession,
    question_id: uuid.UUID,
    current_user: AdminUser
):
    if not QuestionService.delete_question(db, question_id):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot delete question: it may be referenced by existing forms"
        )

# Form version routes with specific paths - also before parameterized routes
@router.get("/form-versions/{version_id}", 
           response_model=FormDefinitionResponse,
           summary="Get public form definition for rendering",
           description="""
           **PUBLIC ENDPOINT**: Get form version definition for dynamic form rendering.
           
           This endpoint is intentionally public to enable dynamic form rendering on the frontend.
           Security measures implemented:
           - Rate limiting to prevent abuse
           - Audit logging for security monitoring  
           - Only exposes form structure, no sensitive data
           - Input validation and sanitization
           """)
@limiter.limit("100/minute")  # 100 requests per minute per IP
def get_form_version_definition(
    version_id: uuid.UUID,
    request: Request,
    db: DbSession
):
    """
    Get form version definition for dynamic form rendering.
    
    This is a PUBLIC endpoint that doesn't require authentication to support
    dynamic form rendering on the frontend. Security is maintained through:
    - Rate limiting, audit logging, and input validation
    - Only form structure data is exposed (no sensitive information)
    """
    try:
        # Validate UUID format (FastAPI does this automatically, but explicit is better)
        if not isinstance(version_id, uuid.UUID):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST, 
                detail="Invalid form version ID format"
            )
        
        # Get form version
        version = FormVersionService.get_version(db, version_id)
        if not version:
            # Log suspicious access attempts
            AuditLogger.log_event(
                db=db,
                user_id=None,  # Public endpoint - no user authentication
                event_type=AuditEventType.FORM_ACCESS,
                action="Form version not found",
                resource_type="form_version",
                resource_id=version_id,
                request=request,
                outcome=AuditOutcome.FAILURE,
                error_message=f"Form version {version_id} not found"
            )
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, 
                detail="Form version not found"
            )
        
        # Only expose active form versions to public (security measure)
        if version.status != 'active':
            # Log access attempts to non-active forms
            AuditLogger.log_event(
                db=db,
                user_id=None,  # Public endpoint - no user authentication
                event_type=AuditEventType.FORM_ACCESS,
                action="Access attempt to non-active form version",
                resource_type="form_version", 
                resource_id=version_id,
                request=request,
                outcome=AuditOutcome.FAILURE,
                error_message=f"Form version {version_id} has status: {version.status}"
            )
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Form version not available"
            )
        
        # Log successful access for security monitoring
        AuditLogger.log_event(
            db=db,
            user_id=None,  # Public endpoint - no user authentication
            event_type=AuditEventType.FORM_ACCESS,
            action="Public form definition accessed",
            resource_type="form_version",
            resource_id=version_id,
            request=request,
            outcome=AuditOutcome.SUCCESS,
            event_data={
                "form_id": str(version.form_id),
                "version_number": version.version_number,
                "access_type": "anonymous",  # Always anonymous for public endpoint
                "user_agent": request.headers.get("user-agent"),
                "questions_count": len(version.form_questions)
            }
        )
        
        # Return only safe, structure data (no sensitive metadata)
        return FormDefinitionResponse(
            id=version.id,
            form_id=version.form_id,
            version_number=version.version_number,
            status=version.status,
            questions=sorted(version.form_questions, key=lambda x: x.display_order)
        )
        
    except HTTPException:
        raise
    except Exception as e:
        # Activate database fallback on system errors
        db.fallback()
        
        # Try to log the error, but don't fail if database is unavailable
        try:
            AuditLogger.log_event(
                db=db,
                user_id=None,  # Public endpoint - no user authentication
                event_type=AuditEventType.SYSTEM_ERROR,
                action="Error accessing form definition",
                resource_type="form_version",
                resource_id=version_id,
                request=request,
                outcome=AuditOutcome.ERROR,
                error_message=str(e)
            )
        except Exception as audit_error:
            # Log to application logger if audit logging fails
            import logging
            logger = logging.getLogger(__name__)
            logger.error(f"Failed to log audit event during fallback: {audit_error}")
        
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )

@router.put("/form-versions/{version_id}", response_model=FormVersionResponse)
def update_form_version(
    db: DbSession,
    version_id: uuid.UUID,
    version_data: FormVersionUpdate,
    current_user: AdminUser
):
    version = FormVersionService.update_version(db, version_id, version_data)
    if not version:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Form version not found")
    return version

# Parameterized form routes - placed after literal paths
@router.get("/{form_id}", response_model=FormResponse)
def get_form(
    db: DbSession,
    form_id: uuid.UUID,
    current_user: AdminOrSponsorUser
):
    form = FormService.get_form(db, form_id)
    if not form:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Form not found")
    return form

@router.put("/{form_id}", response_model=FormResponse)
def update_form(
    db: DbSession,
    form_id: uuid.UUID,
    form_data: FormUpdate,
    current_user: AdminUser
):
    form = FormService.update_form(db, form_id, form_data)
    if not form:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Form not found")
    return form

@router.delete("/{form_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_form(
    db: DbSession,
    form_id: uuid.UUID,
    current_user: AdminUser
):
    if not FormService.delete_form(db, form_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Form not found")

@router.post("/{form_id}/versions", response_model=FormVersionResponse, status_code=status.HTTP_201_CREATED)
def create_form_version(
    db: DbSession,
    form_id: uuid.UUID,
    version_data: FormVersionCreate,
    current_user: AdminUser
):
    form = FormService.get_form(db, form_id)
    if not form:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Form not found")
    
    return FormVersionService.create_version(db, form_id, version_data)

@router.get("/{form_id}/versions", response_model=List[FormVersionResponse])
def get_form_versions(
    db: DbSession,
    form_id: uuid.UUID,
    current_user: AdminOrSponsorUser
):
    form = FormService.get_form(db, form_id)
    if not form:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Form not found")
    
    return FormVersionService.get_versions(db, form_id)

@router.get("/{form_id}/active-version", response_model=FormDefinitionResponse)
def get_active_form_version(
    db: DbSession,
    form_id: uuid.UUID
):
    version = FormVersionService.get_active_version(db, form_id)
    if not version:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No active version found")
    
    return FormDefinitionResponse(
        id=version.id,
        form_id=version.form_id,
        version_number=version.version_number,
        status=version.status,
        questions=sorted(version.form_questions, key=lambda x: x.display_order)
    ) 