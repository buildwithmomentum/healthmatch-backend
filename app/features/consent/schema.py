from pydantic import BaseModel, field_validator, EmailStr
from typing import Optional, Dict, Any, List
from datetime import datetime, date
import uuid

# === CONSENT INITIATION SCHEMAS ===

class InitiateConsentRequest(BaseModel):
    """Request schema for initiating consent via embedded signing"""
    email: EmailStr
    full_name: str
    date_of_birth: date
    patient_id: Optional[str] = None  # Optional patient ID if patient created first
    
    @field_validator('full_name')
    @classmethod
    def validate_full_name(cls, v):
        if not v or not v.strip():
            raise ValueError('Full name cannot be empty')
        if len(v.strip()) < 2:
            raise ValueError('Full name must be at least 2 characters')
        return v.strip()
    
    @field_validator('date_of_birth')
    @classmethod
    def validate_date_of_birth(cls, v):
        from datetime import date, timedelta
        
        if not v:
            raise ValueError('Date of birth is required')
        
        today = date.today()
        age = today - v
        min_age = timedelta(days=13*365.25)  # 13 years
        max_age = timedelta(days=120*365.25)  # 120 years
        
        if age < min_age:
            raise ValueError('Age must be at least 13 years')
        if age > max_age:
            raise ValueError('Age cannot exceed 120 years')
        
        return v
    
    class Config:
        json_schema_extra = {
            "example": {
                "email": "john.doe@example.com",
                "full_name": "John Doe",
                "date_of_birth": "1990-01-15",
                "patient_id": "550e8400-e29b-41d4-a716-446655440000"
            }
        }

class InitiateConsentResponse(BaseModel):
    """Response schema for consent initiation with embedded signing URL"""
    sign_url: str
    expires_at: Optional[int] = None
    consent_request_id: str
    message: str = "Embedded signing URL generated successfully"
    
    class Config:
        json_schema_extra = {
            "example": {
                "sign_url": "https://app.hellosign.com/editor/embeddedSign?signature_id=...",
                "expires_at": 1640995200,
                "consent_request_id": "550e8400-e29b-41d4-a716-446655440000",
                "message": "Embedded signing URL generated successfully"
            }
        }

class ConsentStatusRequest(BaseModel):
    """Request schema for checking consent status by email"""
    email: EmailStr
    
    class Config:
        json_schema_extra = {
            "example": {
                "email": "john.doe@example.com"
            }
        }

class ConsentStatusResponse(BaseModel):
    """Response schema for consent status check"""
    email: str
    has_active_consent: bool
    consent_status: Optional[str] = None
    consent_request_id: Optional[str] = None
    signed_at: Optional[datetime] = None
    patient_id: Optional[str] = None
    message: str
    
    class Config:
        json_schema_extra = {
            "example": {
                "email": "john.doe@example.com",
                "has_active_consent": True,
                "consent_status": "completed",
                "consent_request_id": "550e8400-e29b-41d4-a716-446655440000",
                "signed_at": "2024-01-15T10:30:00Z",
                "patient_id": "660e8400-e29b-41d4-a716-446655440000",
                "message": "Active consent found for user"
            }
        }

# === EXISTING SCHEMAS ===

class ConsentWebhookPayload(BaseModel):
    event: Dict[str, Any]
    signature_request: Dict[str, Any]

class ConsentResponse(BaseModel):
    status: str
    message: str
    consent_request_id: Optional[str] = None

class ConsentRequestResponse(BaseModel):
    id: uuid.UUID
    patient_id: uuid.UUID
    template_id: uuid.UUID
    envelope_id: Optional[str] = None
    status: str
    sent_at: Optional[datetime] = None
    signed_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    dropbox_sign_url: Optional[str] = None
    final_document_url: Optional[str] = None
    error_message: Optional[str] = None
    request_metadata: Optional[Dict[str, Any]] = None
    created_at: datetime
    
    class Config:
        from_attributes = True 

# === TEMPLATE MANAGEMENT SCHEMAS ===

class TemplateSignerRole(BaseModel):
    """Signer role in a template"""
    name: Optional[str] = None
    order: Optional[int] = None
    
    class Config:
        extra = "allow"  # Allow extra fields from API response

class TemplateDetails(BaseModel):
    """Individual template details"""
    template_id: str
    title: Optional[str] = None
    message: Optional[str] = None
    signer_roles: List[TemplateSignerRole] = []
    cc_roles: List[str] = []
    documents: List[Dict[str, Any]] = []
    custom_fields: List[Dict[str, Any]] = []
    named_form_fields: List[Dict[str, Any]] = []
    metadata: Dict[str, Any] = {}
    created_at: Optional[datetime] = None
    is_embedded: Optional[bool] = False
    is_creator: Optional[bool] = False
    
    class Config:
        extra = "allow"  # Allow extra fields from API response

class TemplateListResponse(BaseModel):
    """Response for listing templates"""
    templates: List[TemplateDetails] = []
    list_info: Optional[Dict[str, Any]] = {}
    warnings: List[Dict[str, Any]] = []
    
    class Config:
        extra = "allow"  # Allow extra fields from API response

class TemplateResponse(BaseModel):
    """Response for single template details"""
    template: TemplateDetails
    warnings: List[Dict[str, Any]] = []
    
    class Config:
        extra = "allow"  # Allow extra fields from API response

class TemplateDeleteResponse(BaseModel):
    """Response for template deletion"""
    message: str = "Template deleted successfully"

class TemplateFileResponse(BaseModel):
    """Response for template file as data URI"""
    data_uri: str
    expires_at: Optional[datetime] = None

class TemplateFileUrlResponse(BaseModel):
    """Response for template file as URL"""
    file_url: str
    expires_at: Optional[datetime] = None 