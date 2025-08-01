from fastapi import APIRouter, Request, HTTPException, Depends, Query, Response, Form
from sqlalchemy.orm import Session
from pydantic import EmailStr
import logging
import uuid
from typing import Optional

from app.utils.database import DbSession
from app.utils.dependencies import AdminUser
from app.utils.helpers import parse_metadata
from .webhook_handler import ConsentWebhookHandler
from .consent_service import ConsentService
from .dropbox_client import DropboxSignClient
from app.models.consent import ConsentRequest
from app.models.user import User
from .schema import (
    ConsentResponse, 
    ConsentRequestResponse,
    InitiateConsentRequest,
    InitiateConsentResponse,
    ConsentStatusRequest,
    ConsentStatusResponse,
    TemplateListResponse,
    TemplateResponse,
    TemplateDeleteResponse,
    TemplateFileResponse,
    TemplateFileUrlResponse
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/consent", tags=["consent"])

# === WEBHOOK ENDPOINTS ===

@router.post("/webhooks/consent", response_model=ConsentResponse)
async def consent_webhook(
    db: DbSession,
    request: Request,
    json_payload: Optional[str] = Form(None, alias="json")
):
    """
    Webhook endpoint for Dropbox Sign events.
    Processes signature request status updates.
    Handles both test events and real signing events.
    """
    try:
        webhook_handler = ConsentWebhookHandler()
        # Pass the parsed json_payload to the handler
        result = await webhook_handler.process_webhook(
            db=db,
            request=request,
            json_payload=json_payload
        )
        
        if result.get("status") == "error":
            logger.error(f"Webhook processing error: {result.get('message')}")
            raise HTTPException(status_code=400, detail=result.get("message"))
        
        # For the successful test webhook, we need to return a simple success message
        if result.get("message") == "Test webhook received successfully":
             return Response(content="Hello API Event Received", status_code=200, media_type="text/plain")

        # For events without signature requests, return simple success
        if result.get("status") == "success" and "acknowledged" in result.get("message", ""):
             return Response(content="Hello API Event Received", status_code=200, media_type="text/plain")
        
        return ConsentResponse(**result)
        
    except HTTPException as e:
        # Re-raise HTTP exceptions to be handled by FastAPI's handler
        raise e
    except Exception as e:
        logger.error(f"Error in consent webhook: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail="Internal server error")

# === CONSENT-FIRST WORKFLOW ENDPOINTS ===

@router.post("/initiate", response_model=InitiateConsentResponse)
async def initiate_consent(
    db: DbSession,
    request: InitiateConsentRequest,
):
    """
    🎯 **Primary Consent Endpoint**: Initiate embedded signing for consent-first workflow.
    
    This endpoint starts the consent process by:
    1. Creating a ConsentRequest without patient_id (consent-first flow)
    2. Generating an embedded Dropbox Sign signing URL
    3. Returning the URL for frontend iframe integration
    
    **Authentication**: None required (public endpoint)
    **Usage**: Call before allowing access to intake forms
    **Integration**: Use sign_url in iframe for seamless UX
    """
    try:
        logger.info(f"Initiating consent for {request.full_name} <{request.email}>")
        
        # Use ConsentService to initiate embedded signing
        result = ConsentService.initiate_embedded_signing(
            db=db,
            email=request.email,
            name=request.full_name,
            date_of_birth=request.date_of_birth,
            patient_id=request.patient_id
        )
        
        # Handle different result types
        if result.get('status') == 'already_signed':
            # Return special response for already signed consent
            logger.info(f"Consent already signed for {request.email}")
            raise HTTPException(
                status_code=409,  # Conflict status
                detail={
                    "type": "consent_already_signed",
                    "message": result['message'],
                    "consent_request_id": result['consent_request_id'],
                    "signed_at": result.get('signed_at'),
                    "final_document_url": result.get('final_document_url')
                }
            )
        
        # Handle successful initiation (new or reused)
        logger.info(f"Successfully initiated consent for {request.email}: {result['consent_request_id']}")
        
        return InitiateConsentResponse(
            sign_url=result['sign_url'],
            expires_at=result.get('expires_at'),
            consent_request_id=result['consent_request_id'],
            message=result.get('message', "Embedded signing URL generated successfully")
        )
        
    except ValueError as e:
        logger.error(f"Validation error initiating consent for {request.email}: {e}")
        raise HTTPException(status_code=400, detail=str(e))

    # NEW – let FastAPI propagate our 409 (or any) HTTPException untouched
    except HTTPException as e:
        raise e

    except Exception as e:
        logger.error(
            f"Unexpected error initiating consent for {request.email}: {e}",
            exc_info=True
        )
        raise HTTPException(
            status_code=500,
            detail="Failed to initiate consent process"
        )

@router.get("/status/{email}", response_model=ConsentStatusResponse)
async def check_consent_status(
    db: DbSession,
    email: EmailStr,
):
    """
    **Consent Status Endpoint**: Check if a user has completed consent by email address.
    
    This endpoint allows frontend applications to:
    1. Check if a user has signed consent before showing intake forms
    2. Poll consent completion status for UX updates
    3. Validate consent exists before proceeding with workflows
    
    **Authentication**: None required (public endpoint)
    **Usage**: Call before allowing access to intake forms
    **Integration**: Poll this endpoint after consent initiation
    """
    try:
        logger.info(f"Checking consent status for email: {email}")
        
        # EmailStr is already validated by FastAPI; convert to string for service
        status_data = ConsentService.get_consent_status_by_email(db=db, email=str(email))
        
        logger.info(f"Consent status for {email}: {status_data['has_active_consent']}")
        
        return ConsentStatusResponse(**status_data)
        
    except HTTPException as e:
        # Re-raise HTTP exceptions (like 400 for invalid email)
        raise e
    except Exception as e:
        logger.error(f"Error checking consent status for {email}: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to check consent status")

# === CONSENT STATUS ENDPOINTS ===

@router.get("/consent/patient/{patient_id}", response_model=ConsentRequestResponse)
async def get_patient_consent_status(
    db: DbSession,
    patient_id: str,
    current_user: AdminUser
):
    """
    Get consent status for a specific patient
    Requires admin access
    """
    try:
        try:
            patient_uuid = uuid.UUID(patient_id)
        except ValueError:
            raise HTTPException(
                status_code=400, 
                detail=f"Invalid patient ID format: {patient_id}. Must be a valid UUID."
            )
        
        consent_service = ConsentService()
        
        if not consent_service.patient_exists(db, patient_uuid):
            raise HTTPException(
                status_code=404, 
                detail=f"Patient with ID {patient_id} does not exist"
            )
        
        consent_request = consent_service.get_patient_consent_status(db, patient_id)
        
        if not consent_request:
            raise HTTPException(
                status_code=404, 
                detail=f"No consent request found for patient ID: {patient_id}. Patient exists but has not been sent a consent form yet."
            )
        
        request_metadata = parse_metadata(consent_request.request_metadata)
        
        return ConsentRequestResponse(
            id=consent_request.id,
            patient_id=consent_request.patient_id,
            template_id=consent_request.template_id,
            envelope_id=consent_request.envelope_id,
            status=consent_request.status,
            sent_at=consent_request.sent_at,
            signed_at=consent_request.signed_at,
            completed_at=consent_request.completed_at,
            dropbox_sign_url=consent_request.dropbox_sign_url,
            final_document_url=consent_request.final_document_url,
            error_message=consent_request.error_message,
            request_metadata=request_metadata,
            created_at=consent_request.created_at
        )
        
    except HTTPException:
        # Re-raise HTTP exceptions (400, 404) as-is
        raise
    except Exception as e:
        logger.error(f"Unexpected error getting patient consent status for {patient_id}: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=500, 
            detail="An unexpected error occurred while retrieving consent status"
        )

# === TEMPLATE MANAGEMENT ENDPOINTS ===

@router.get("/templates", response_model=TemplateListResponse)
async def list_templates(
    current_user: AdminUser,
    page: int = Query(1, ge=1, description="Page number (1-based)"),
    page_size: int = Query(20, ge=1, le=100, description="Number of templates per page"),
    account_id: str = Query(None, description="Optional account ID filter")
):
    """
    List all accessible Dropbox Sign templates
    Requires admin access
    """
    try:
        client = DropboxSignClient()
        result = client.list_templates(
            account_id=account_id,
            page=page,
            page_size=page_size
        )
        
        # Log the raw response for debugging
        logger.info(f"Raw Dropbox Sign response: {result}")
        
        return TemplateListResponse(**result)
        
    except Exception as e:
        logger.error(f"Error listing templates: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to list templates: {str(e)}")

@router.get("/templates/{template_id}", response_model=TemplateResponse)
async def get_template(
    template_id: str,
    current_user: AdminUser
):
    """
    Get specific template details by ID
    Requires admin access
    """
    try:
        client = DropboxSignClient()
        result = client.get_template(template_id)
        
        return TemplateResponse(**result)
        
    except Exception as e:
        logger.error(f"Error getting template {template_id}: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to get template: {str(e)}")

@router.delete("/templates/{template_id}", response_model=TemplateDeleteResponse)
async def delete_template(
    template_id: str,
    current_user: AdminUser
):
    """
    Delete a template permanently
    Requires admin access
    """
    try:
        client = DropboxSignClient()
        client.delete_template(template_id)
        
        return TemplateDeleteResponse(message=f"Template {template_id} deleted successfully")
        
    except Exception as e:
        logger.error(f"Error deleting template {template_id}: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to delete template: {str(e)}")

@router.get("/templates/{template_id}/files")
async def get_template_files(
    template_id: str,
    current_user: AdminUser,
    file_type: str = Query("pdf", pattern="^(pdf|zip)$", description="File type: pdf or zip")
):
    """
    Download template files as binary data
    Requires admin access
    """
    try:
        client = DropboxSignClient()
        file_content = client.get_template_files(template_id, file_type)
        
        # Set appropriate content type and filename
        media_type = "application/pdf" if file_type == "pdf" else "application/zip"
        filename = f"template_{template_id}.{file_type}"
        
        return Response(
            content=file_content,
            media_type=media_type,
            headers={"Content-Disposition": f"attachment; filename={filename}"}
        )
        
    except Exception as e:
        logger.error(f"Error downloading template files {template_id}: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to download template files: {str(e)}")

@router.get("/templates/{template_id}/files/data-uri", response_model=TemplateFileResponse)
async def get_template_files_as_data_uri(
    template_id: str,
    current_user: AdminUser
):
    """
    Get template files as base64 encoded data URI (PDFs only)
    Requires admin access
    """
    try:
        client = DropboxSignClient()
        result = client.get_template_files_as_data_uri(template_id)
        
        return TemplateFileResponse(**result)
        
    except Exception as e:
        logger.error(f"Error getting template data URI {template_id}: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to get template data URI: {str(e)}")

@router.get("/templates/{template_id}/files/url", response_model=TemplateFileUrlResponse)
async def get_template_files_as_file_url(
    template_id: str,
    current_user: AdminUser
):
    """
    Get template files as downloadable URL (PDFs only)
    Requires admin access
    """
    try:
        client = DropboxSignClient()
        result = client.get_template_files_as_file_url(template_id)
        
        return TemplateFileUrlResponse(**result)
            
    except Exception as e:
        logger.error(f"Error getting template file URL {template_id}: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to get template file URL: {str(e)}") 