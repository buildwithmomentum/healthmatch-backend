from pydantic import BaseModel, Field, EmailStr, field_validator
from typing import List, Optional, Any
from datetime import datetime, date
import uuid


class CreatePatientRequest(BaseModel):
    """Schema for creating a new patient."""
    email: EmailStr
    full_name: str
    date_of_birth: date
    phone_number: Optional[str] = None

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
                "phone_number": "+1234567890"
            }
        }


class CreatePatientResponse(BaseModel):
    """Response for patient creation."""
    patient_id: str
    message: str = "Patient created successfully"

    class Config:
        json_schema_extra = {
            "example": {
                "patient_id": "550e8400-e29b-41d4-a716-446655440000",
                "message": "Patient created successfully"
            }
        }


class PatientPHI(BaseModel):
    """Patient Protected Health Information (PHI) data."""
    email: str
    full_name: str
    phone_number: Optional[str] = None
    age: Optional[int] = None
    date_of_birth: Optional[str] = None
    consent_provided_at: Optional[str] = None

    class Config:
        json_schema_extra = {
            "example": {
                "email": "jane.doe@example.com",
                "full_name": "Jane Doe",
                "phone_number": "+1234567890",
                "age": 27,
                "date_of_birth": "1997-01-15",
                "consent_provided_at": "2025-01-24T10:30:00Z"
            }
        }


class PatientSummary(BaseModel):
    """Patient summary for admin listing - includes basic PHI."""
    id: uuid.UUID
    phi_data: PatientPHI
    response_count: int
    form_version: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
        json_schema_extra = {
            "example": {
                "id": "123e4567-e89b-12d3-a456-426614174000",
                "phi_data": {
                    "email": "jane.doe@example.com",
                    "full_name": "Jane Doe",
                    "phone_number": "+1234567890",
                    "age": 27
                },
                "response_count": 24,
                "form_version": "sylva_intake_v1",
                "created_at": "2025-07-08T14:12:00Z",
                "updated_at": "2025-07-08T14:12:00Z"
            }
        }


class PatientListResponse(BaseModel):
    """Response for patient listing endpoint."""
    patients: List[PatientSummary]
    total_count: int
    page: int
    page_size: int
    message: str = "Patients retrieved successfully"

    class Config:
        json_schema_extra = {
            "example": {
                "patients": [
                    {
                        "id": "123e4567-e89b-12d3-a456-426614174000",
                        "phi_data": {
                            "email": "jane.doe@example.com",
                            "full_name": "Jane Doe",
                            "phone_number": "+1234567890",
                            "age": 27
                        },
                        "response_count": 24,
                        "form_version": "sylva_intake_v1",
                        "created_at": "2025-07-08T14:12:00Z",
                        "updated_at": "2025-07-08T14:12:00Z"
                    }
                ],
                "total_count": 1,
                "page": 1,
                "page_size": 50,
                "message": "Patients retrieved successfully"
            }
        }


class PatientCreate(BaseModel):
    """Schema for creating a new patient."""
    encrypted_phi: str = Field(..., description="Encrypted JSON containing patient identity data")


class PatientRead(BaseModel):
    """Basic patient data without PHI."""
    id: uuid.UUID
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True 