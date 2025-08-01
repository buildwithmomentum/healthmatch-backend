from pydantic import BaseModel, Field, ConfigDict, field_validator
from typing import List, Optional
from datetime import datetime
import uuid
from app.features.trials.constants import TRIAL_RULE_OPERATORS, TRIAL_RULE_TYPES

# Trial Rule Schemas
class TrialRuleBase(BaseModel):
    question_id: uuid.UUID = Field(..., description="ID of the question this rule applies to")
    operator: str = Field(..., description=f"Comparison operator. Valid values: {', '.join(TRIAL_RULE_OPERATORS)}")
    value: str = Field(..., description="Value to compare against")
    rule_type: str = Field("inclusion", description=f"Rule type. Valid values: {', '.join(TRIAL_RULE_TYPES)}")

    @field_validator('operator')
    @classmethod
    def validate_operator(cls, v):
        if v not in TRIAL_RULE_OPERATORS:
            raise ValueError(f'Invalid operator. Must be one of: {", ".join(TRIAL_RULE_OPERATORS)}')
        return v

    @field_validator('rule_type')
    @classmethod
    def validate_rule_type(cls, v):
        if v not in TRIAL_RULE_TYPES:
            raise ValueError(f'Invalid rule type. Must be one of: {", ".join(TRIAL_RULE_TYPES)}')
        return v

class TrialRuleCreate(TrialRuleBase):
    pass

class TrialRuleUpdate(BaseModel):
    operator: Optional[str] = None
    value: Optional[str] = None
    rule_type: Optional[str] = None

    @field_validator('operator')
    @classmethod
    def validate_operator(cls, v):
        if v is not None and v not in TRIAL_RULE_OPERATORS:
            raise ValueError(f'Invalid operator. Must be one of: {", ".join(TRIAL_RULE_OPERATORS)}')
        return v

    @field_validator('rule_type')
    @classmethod
    def validate_rule_type(cls, v):
        if v is not None and v not in TRIAL_RULE_TYPES:
            raise ValueError(f'Invalid rule type. Must be one of: {", ".join(TRIAL_RULE_TYPES)}')
        return v

class TrialRuleResponse(TrialRuleBase):
    id: uuid.UUID
    trial_id: uuid.UUID
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

# Trial Schemas
class TrialBase(BaseModel):
    name: str = Field(..., description="Trial name")
    description: Optional[str] = Field(None, description="Trial description")
    status: str = Field("active", description="Trial status (active, paused, completed, cancelled)")

class TrialCreate(TrialBase):
    """Schema for creating a trial. sponsor_id behavior depends on user role."""
    sponsor_id: Optional[uuid.UUID] = Field(None, description="Sponsor user ID (Admin only - ignored for Sponsors who are auto-assigned to themselves)")

class TrialUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    status: Optional[str] = None
    sponsor_id: Optional[uuid.UUID] = Field(None, description="Sponsor user ID (Admin only - to assign/reassign trial to sponsor)")

class TrialResponse(TrialBase):
    id: uuid.UUID
    sponsor_id: Optional[uuid.UUID] = None
    trial_rules: List[TrialRuleResponse] = []
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)

class TrialSummaryResponse(TrialBase):
    id: uuid.UUID
    sponsor_id: Optional[uuid.UUID] = None
    rule_count: int = 0
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)

# Trial Rule Management Schemas
class TrialRuleCreateRequest(TrialRuleBase):
    """Schema for creating trial rules via the dedicated endpoint"""
    pass

class TrialRuleListResponse(BaseModel):
    """Schema for listing trial rules with question details"""
    id: uuid.UUID
    trial_id: uuid.UUID
    question_id: uuid.UUID
    operator: str
    value: str
    rule_type: str
    created_at: datetime
    question_text: Optional[str] = Field(None, description="Question text for display")
    question_type: Optional[str] = Field(None, description="Question type for display")

    model_config = ConfigDict(from_attributes=True)

# Bulk Rule Creation Schemas
class TrialRuleBulkCreateRequest(BaseModel):
    """Schema for creating multiple trial rules at once"""
    rules: List[TrialRuleCreateRequest] = Field(..., description="List of rules to create", min_length=1, max_length=50)

class TrialRuleBulkCreateResponse(BaseModel):
    """Response for bulk rule creation"""
    created_rules: List[TrialRuleResponse] = Field(..., description="List of successfully created rules")
    success_count: int = Field(..., description="Number of rules successfully created")
    total_count: int = Field(..., description="Total number of rules requested") 