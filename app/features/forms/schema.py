from pydantic import BaseModel, Field, ConfigDict
from typing import List, Optional, Dict, Any
from datetime import datetime
import uuid

class QuestionBase(BaseModel):
    question_type: str = Field(..., description="Type of question (text, single-choice, multi-choice, number, date)")
    text: str = Field(..., description="Question text")
    options: Optional[Dict[str, Any]] = Field(None, description="Options for choice-based questions")
    hints: Optional[str] = Field(None, description="Section headers, validation messages, help text")

class QuestionCreate(QuestionBase):
    pass

class QuestionUpdate(BaseModel):
    question_type: Optional[str] = None
    text: Optional[str] = None
    options: Optional[Dict[str, Any]] = None
    hints: Optional[str] = None

class QuestionResponse(QuestionBase):
    id: uuid.UUID
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)

class FormQuestionBase(BaseModel):
    question_id: uuid.UUID
    display_order: Optional[int] = Field(None, description="Display order (auto-assigned if not provided)")
    is_required: bool = Field(True, description="Whether question is required")
    conditional_logic: Optional[Dict[str, Any]] = Field(None, description="Conditional display logic")

class FormQuestionCreate(FormQuestionBase):
    pass

class FormQuestionUpdate(BaseModel):
    display_order: Optional[int] = None
    is_required: Optional[bool] = None
    conditional_logic: Optional[Dict[str, Any]] = None

class FormQuestionResponse(BaseModel):
    id: uuid.UUID
    form_version_id: uuid.UUID
    question_id: uuid.UUID
    display_order: int  # Always required in response
    is_required: bool
    conditional_logic: Optional[Dict[str, Any]] = None
    question: QuestionResponse
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

class FormVersionBase(BaseModel):
    version_number: int
    form_version: Optional[str] = Field(None, description="Form version identifier (e.g., sylva_intake_v1)")
    status: str = Field("draft", description="Version status (draft, active, archived)")

class FormVersionCreate(FormVersionBase):
    questions: List[FormQuestionCreate] = Field([], description="Questions for this form version")

class FormVersionUpdate(BaseModel):
    form_version: Optional[str] = None
    status: Optional[str] = None
    questions: Optional[List[FormQuestionCreate]] = None

class FormVersionResponse(FormVersionBase):
    id: uuid.UUID
    form_id: uuid.UUID
    form_questions: List[FormQuestionResponse] = []
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)

class FormBase(BaseModel):
    name: str = Field(..., description="Form name")
    description: Optional[str] = Field(None, description="Form description")

class FormCreate(FormBase):
    pass

class FormUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None

class FormResponse(FormBase):
    id: uuid.UUID
    versions: List[FormVersionResponse] = []
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)

class FormSummaryResponse(FormBase):
    id: uuid.UUID
    active_version_count: int = 0
    total_versions: int = 0
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)

class FormDefinitionResponse(BaseModel):
    id: uuid.UUID
    form_id: uuid.UUID
    version_number: int
    form_version: Optional[str] = None
    status: str
    questions: List[FormQuestionResponse]

    model_config = ConfigDict(from_attributes=True) 