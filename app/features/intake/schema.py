from pydantic import BaseModel, Field, validator
from typing import Any, Dict, Optional, Union, List
from datetime import datetime, timezone
import uuid

class ContactInfo(BaseModel):
    full_name: str
    email: str
    phone: str

class IntakeSubmission(BaseModel):
    patient_id: uuid.UUID = Field(..., description="Required: UUID of patient from consent workflow")
    form_version_id: uuid.UUID = Field(..., description="Required: UUID of the form version")
    submitted_at: Optional[datetime] = Field(default=None, description="Submission timestamp")
    user_id: Optional[str] = Field(default=None, description="Optional user identifier")
    responses: Dict[str, Any] = Field(..., description="Dynamic responses object with question keys and answers")

    @validator('submitted_at', pre=True, always=True)
    def set_submitted_at(cls, v):
        return v or datetime.now(timezone.utc)

    class Config:
        json_schema_extra = {
            "example": {
                "patient_id": "550e8400-e29b-41d4-a716-446655440000",
                "form_version_id": "c5f4e2a1-1234-4cde-8abc-3e2b1a9f8d7c",
                "submitted_at": "2025-01-15T14:12:00Z",
                "user_id": "user_abc123",
                "responses": {
                    "age": 27,
                    "zip_code": "90001",
                    "diagnosed_conditions": ["Major Depressive Disorder", "Generalized Anxiety Disorder"],
                    "contact_info": {
                        "full_name": "Jane Doe",
                        "email": "janedoe@example.com",
                        "phone": "+1234567890"
                    }
                }
            }
        }

class IntakeResponse(BaseModel):
    patient_id: uuid.UUID = Field(..., description="Created patient ID")
    responses_stored: int = Field(..., description="Number of responses stored")
    form_version_id: uuid.UUID = Field(..., description="Form version UUID used")
    submitted_at: datetime = Field(..., description="Submission timestamp")
    message: str = Field(default="Form submitted successfully", description="Success message")

    class Config:
        json_schema_extra = {
            "example": {
                "patient_id": "123e4567-e89b-12d3-a456-426614174000",
                "responses_stored": 24,
                "form_version_id": "c5f4e2a1-1234-4cde-8abc-3e2b1a9f8d7c",
                "submitted_at": "2025-07-08T14:12:00Z",
                "message": "Form submitted successfully"
            }
        }

class PatientCreate(BaseModel):
    encrypted_phi: str = Field(..., description="Encrypted JSON containing patient identity data")

class PatientResponseCreate(BaseModel):
    patient_id: uuid.UUID
    question_id: uuid.UUID
    form_version_id: uuid.UUID
    encrypted_answer: bytes

class PatientRead(BaseModel):
    id: uuid.UUID
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

class QuestionResponse(BaseModel):
    question_id: uuid.UUID
    question_text: str
    question_type: str
    answer: Any
    created_at: datetime

    class Config:
        json_schema_extra = {
            "example": {
                "question_id": "123e4567-e89b-12d3-a456-426614174001",
                "question_text": "What is your age?",
                "question_type": "number",
                "answer": 27,
                "created_at": "2025-07-08T14:12:00Z"
            }
        }

class PatientPHI(BaseModel):
    email: str
    full_name: str
    phone_number: str
    age: Optional[int] = None

    class Config:
        json_schema_extra = {
            "example": {
                "email": "jane.doe@example.com",
                "full_name": "Jane Doe",
                "phone_number": "+1234567890",
                "age": 27
            }
        }

class PatientResponsesRead(BaseModel):
    patient_id: uuid.UUID
    form_version_id: uuid.UUID
    phi_data: PatientPHI
    responses: List[QuestionResponse]
    total_responses: int
    created_at: datetime
    message: str = "Patient responses retrieved successfully"

    class Config:
        json_schema_extra = {
            "example": {
                "patient_id": "123e4567-e89b-12d3-a456-426614174000",
                "form_version_id": "c5f4e2a1-1234-4cde-8abc-3e2b1a9f8d7c",
                "phi_data": {
                    "email": "jane.doe@example.com",
                    "full_name": "Jane Doe",
                    "phone_number": "+1234567890",
                    "age": 27
                },
                "responses": [
                    {
                        "question_id": "123e4567-e89b-12d3-a456-426614174001",
                        "question_text": "What is your age?",
                        "question_type": "number",
                        "answer": 27,
                        "created_at": "2025-07-08T14:12:00Z"
                    }
                ],
                "total_responses": 22,
                "created_at": "2025-07-08T14:12:00Z",
                "message": "Patient responses retrieved successfully"
            }
        }

 