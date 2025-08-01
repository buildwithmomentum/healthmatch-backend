
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from datetime import datetime
import uuid
from decimal import Decimal


class MatchRequest(BaseModel):
    """Request schema for triggering manual matching"""
    patient_id: uuid.UUID = Field(..., description="Patient ID to match against trials")
    trial_ids: Optional[List[uuid.UUID]] = Field(None, description="Specific trial IDs to match against (if not provided, matches against all active trials)")
    
    class Config:
        json_schema_extra = {
            "example": {
                "patient_id": "123e4567-e89b-12d3-a456-426614174000",
                "trial_ids": ["456e7890-e89b-12d3-a456-426614174001"]
            }
        }


class MatchResponse(BaseModel):
    """Response schema for matching operations"""
    patient_id: uuid.UUID
    matches_created: int
    matches_updated: int
    total_trials_evaluated: int
    message: str
    
    class Config:
        json_schema_extra = {
            "example": {
                "patient_id": "123e4567-e89b-12d3-a456-426614174000",
                "matches_created": 2,
                "matches_updated": 0,
                "total_trials_evaluated": 5,
                "message": "Matching completed successfully"
            }
        }


# New schemas for de-identified patient data
class DeidentifiedPatient(BaseModel):
    """De-identified patient data for sponsor access"""
    patient_hash: str = Field(..., description="Anonymized patient identifier")
    age_range: str = Field(..., description="Age range (e.g., '25-35', '36-45')")
    gender: Optional[str] = Field(None, description="Gender (if provided)")
    location_region: Optional[str] = Field(None, description="General location region (city/state only)")
    submission_date: datetime = Field(..., description="When patient submitted intake form")
    consent_status: str = Field(..., description="Status of consent form")
    
    class Config:
        json_schema_extra = {
            "example": {
                "patient_hash": "a1b2c3d4e5f6",
                "age_range": "25-35",
                "gender": "Female",
                "location_region": "Boston, MA",
                "submission_date": "2025-01-15T10:30:00Z",
                "consent_status": "signed"
            }
        }


class DeidentifiedMatchDetails(BaseModel):
    """De-identified match information for sponsors"""
    match_id: uuid.UUID = Field(..., description="Match identifier")
    patient: DeidentifiedPatient = Field(..., description="De-identified patient information")
    trial_id: uuid.UUID = Field(..., description="Trial identifier")
    trial_name: str = Field(..., description="Trial name")
    match_score: Optional[Decimal] = Field(None, description="Overall match score (0-100)")
    inclusion_score: Optional[Decimal] = Field(None, description="Inclusion criteria score")
    exclusion_score: Optional[Decimal] = Field(None, description="Exclusion criteria score") 
    confidence_score: Optional[Decimal] = Field(None, description="AI confidence score (0-1)")
    matched_rules_count: int = Field(..., description="Number of rules that matched")
    total_rules_count: int = Field(..., description="Total number of rules evaluated")
    status: str = Field(..., description="Match status (pending, approved, rejected, contacted)")
    evaluated_at: Optional[datetime] = Field(None, description="When match was evaluated")
    created_at: datetime = Field(..., description="When match was created")
    
    class Config:
        json_schema_extra = {
            "example": {
                "match_id": "789e1234-e89b-12d3-a456-426614174002",
                "patient": {
                    "patient_hash": "a1b2c3d4e5f6",
                    "age_range": "25-35",
                    "gender": "Female",
                    "location_region": "Boston, MA",
                    "submission_date": "2025-01-15T10:30:00Z",
                    "consent_status": "signed"
                },
                "trial_id": "456e7890-e89b-12d3-a456-426614174001",
                "trial_name": "COVID-19 Vaccine Trial Phase 3",
                "match_score": 85.5,
                "inclusion_score": 100.0,
                "exclusion_score": 0.0,
                "confidence_score": 0.92,
                "matched_rules_count": 4,
                "total_rules_count": 5,
                "status": "pending",
                "evaluated_at": "2025-01-15T10:30:00Z",
                "created_at": "2025-01-15T10:30:00Z"
            }
        }


class SponsorMatchFilters(BaseModel):
    """Filters for sponsor match queries"""
    trial_id: Optional[uuid.UUID] = Field(None, description="Filter by specific trial")
    age_min: Optional[int] = Field(None, description="Minimum age", ge=0, le=120)
    age_max: Optional[int] = Field(None, description="Maximum age", ge=0, le=120)
    gender: Optional[str] = Field(None, description="Filter by gender")
    status: Optional[str] = Field(None, description="Filter by match status")
    consent_status: Optional[str] = Field(None, description="Filter by consent status")
    min_match_score: Optional[Decimal] = Field(None, description="Minimum match score", ge=0, le=100)
    submission_date_from: Optional[datetime] = Field(None, description="Filter submissions from date")
    submission_date_to: Optional[datetime] = Field(None, description="Filter submissions to date")
    
    class Config:
        json_schema_extra = {
            "example": {
                "trial_id": "456e7890-e89b-12d3-a456-426614174001",
                "age_min": 25,
                "age_max": 65,
                "gender": "Female",
                "status": "pending",
                "consent_status": "signed",
                "min_match_score": 70.0,
                "submission_date_from": "2025-01-01T00:00:00Z",
                "submission_date_to": "2025-01-31T23:59:59Z"
            }
        }


class SponsorMatchListResponse(BaseModel):
    """Response schema for sponsor match list endpoint"""
    matches: List[DeidentifiedMatchDetails] = Field(..., description="List of de-identified matches")
    total_count: int = Field(..., description="Total number of matches (across all pages)")
    page: int = Field(..., description="Current page number")
    page_size: int = Field(..., description="Number of items per page")
    total_pages: int = Field(..., description="Total number of pages")
    filters_applied: Dict[str, Any] = Field(..., description="Summary of applied filters")
    
    class Config:
        json_schema_extra = {
            "example": {
                "matches": [
                    {
                        "match_id": "789e1234-e89b-12d3-a456-426614174002",
                        "patient": {
                            "patient_hash": "a1b2c3d4e5f6",
                            "age_range": "25-35",
                            "gender": "Female",
                            "location_region": "Boston, MA",
                            "submission_date": "2025-01-15T10:30:00Z",
                            "consent_status": "signed"
                        },
                        "trial_id": "456e7890-e89b-12d3-a456-426614174001",
                        "trial_name": "COVID-19 Vaccine Trial Phase 3",
                        "match_score": 85.5,
                        "inclusion_score": 100.0,
                        "exclusion_score": 0.0,
                        "confidence_score": 0.92,
                        "matched_rules_count": 4,
                        "total_rules_count": 5,
                        "status": "pending",
                        "evaluated_at": "2025-01-15T10:30:00Z",
                        "created_at": "2025-01-15T10:30:00Z"
                    }
                ],
                "total_count": 25,
                "page": 1,
                "page_size": 10,
                "total_pages": 3,
                "filters_applied": {
                    "trial_id": "456e7890-e89b-12d3-a456-426614174001",
                    "age_min": 25,
                    "age_max": 65,
                    "status": "pending"
                }
            }
        }


class MatchDetails(BaseModel):
    """Detailed match information"""
    id: uuid.UUID
    patient_id: uuid.UUID
    trial_id: uuid.UUID
    match_score: Optional[Decimal]
    inclusion_score: Optional[Decimal]
    exclusion_score: Optional[Decimal]
    status: str
    matched_rules_count: int
    total_rules_count: int
    matching_details: Dict[str, Any]
    ai_evaluation: Optional[Dict[str, Any]]
    confidence_score: Optional[Decimal]
    evaluated_at: Optional[datetime]
    reviewed_at: Optional[datetime]
    reviewed_by: Optional[uuid.UUID]
    review_notes: Optional[str]
    created_at: datetime
    updated_at: datetime
    
    class Config:
        json_schema_extra = {
            "example": {
                "id": "789e1234-e89b-12d3-a456-426614174002",
                "patient_id": "123e4567-e89b-12d3-a456-426614174000",
                "trial_id": "456e7890-e89b-12d3-a456-426614174001",
                "match_score": 85.5,
                "inclusion_score": 100.0,
                "exclusion_score": 0.0,
                "status": "pending",
                "matched_rules_count": 4,
                "total_rules_count": 5,
                "matching_details": {
                    "inclusion_rules": {"total": 4, "matched": 4, "failed": []},
                    "exclusion_rules": {"total": 1, "matched": 0, "passed": 1}
                },
                "ai_evaluation": None,
                "confidence_score": None,
                "evaluated_at": "2025-01-15T10:30:00Z",
                "reviewed_at": None,
                "reviewed_by": None,
                "review_notes": None,
                "created_at": "2025-01-15T10:30:00Z",
                "updated_at": "2025-01-15T10:30:00Z"
            }
        }


class MatchSummary(BaseModel):
    """Summary match information for list views"""
    id: uuid.UUID
    patient_id: uuid.UUID
    trial_id: uuid.UUID
    trial_name: Optional[str]
    match_score: Optional[Decimal]
    status: str
    evaluated_at: Optional[datetime]
    created_at: datetime
    
    class Config:
        json_schema_extra = {
            "example": {
                "id": "789e1234-e89b-12d3-a456-426614174002",
                "patient_id": "123e4567-e89b-12d3-a456-426614174000",
                "trial_id": "456e7890-e89b-12d3-a456-426614174001",
                "trial_name": "COVID-19 Vaccine Trial Phase 3",
                "match_score": 85.5,
                "status": "pending",
                "evaluated_at": "2025-01-15T10:30:00Z",
                "created_at": "2025-01-15T10:30:00Z"
            }
        }


class MatchStatusUpdate(BaseModel):
    """Request schema for updating match status"""
    status: str = Field(..., description="New status for the match")
    review_notes: Optional[str] = Field(None, description="Optional review notes")
    
    class Config:
        json_schema_extra = {
            "example": {
                "status": "approved",
                "review_notes": "Patient meets all criteria and is a good candidate for this trial"
            }
        }


class MatchListResponse(BaseModel):
    """Response schema for match list endpoints"""
    matches: List[MatchSummary]
    total_count: int
    page: int
    page_size: int
    message: str
    
    class Config:
        json_schema_extra = {
            "example": {
                "matches": [
                    {
                        "id": "789e1234-e89b-12d3-a456-426614174002",
                        "patient_id": "123e4567-e89b-12d3-a456-426614174000",
                        "trial_id": "456e7890-e89b-12d3-a456-426614174001",
                        "trial_name": "COVID-19 Vaccine Trial Phase 3",
                        "match_score": 85.5,
                        "status": "pending",
                        "evaluated_at": "2025-01-15T10:30:00Z",
                        "created_at": "2025-01-15T10:30:00Z"
                    }
                ],
                "total_count": 15,
                "page": 1,
                "page_size": 10,
                "message": "Retrieved 10 matches (page 1)"
            }
        }


class MatchStatistics(BaseModel):
    """Statistics about matching system"""
    total_matches: int
    pending_matches: int
    approved_matches: int
    rejected_matches: int
    contacted_matches: int
    average_match_score: Optional[Decimal]
    total_patients_matched: int
    total_active_trials: int
    
    class Config:
        json_schema_extra = {
            "example": {
                "total_matches": 150,
                "pending_matches": 45,
                "approved_matches": 75,
                "rejected_matches": 25,
                "contacted_matches": 5,
                "average_match_score": 78.5,
                "total_patients_matched": 50,
                "total_active_trials": 12
            }
        } 

# New schemas for sponsor portal functionality
class SponsorTrial(BaseModel):
    """Trial information for sponsor dashboard"""
    trial_id: uuid.UUID = Field(..., description="Trial identifier")
    trial_name: str = Field(..., description="Trial name")
    description: Optional[str] = Field(None, description="Trial description")
    status: str = Field(..., description="Trial status")
    total_matches: int = Field(..., description="Total number of matches")
    pending_matches: int = Field(..., description="Number of pending matches")
    approved_matches: int = Field(..., description="Number of approved matches")
    signed_consents: int = Field(..., description="Number of signed consent forms")
    created_at: datetime = Field(..., description="Trial creation date")
    last_match_date: Optional[datetime] = Field(None, description="Date of most recent match")
    
    class Config:
        json_schema_extra = {
            "example": {
                "trial_id": "456e7890-e89b-12d3-a456-426614174001",
                "trial_name": "COVID-19 Vaccine Trial Phase 3",
                "description": "Evaluating efficacy and safety of COVID-19 vaccine",
                "status": "active",
                "total_matches": 45,
                "pending_matches": 20,
                "approved_matches": 15,
                "signed_consents": 10,
                "created_at": "2024-12-01T10:00:00Z",
                "last_match_date": "2025-01-15T14:30:00Z"
            }
        }


class SponsorDashboardResponse(BaseModel):
    """Response schema for sponsor dashboard"""
    trials: List[SponsorTrial] = Field(..., description="List of sponsor's trials")
    total_trials: int = Field(..., description="Total number of trials")
    total_matches_across_trials: int = Field(..., description="Total matches across all trials")
    dashboard_summary: Dict[str, Any] = Field(..., description="Dashboard summary statistics")
    
    class Config:
        json_schema_extra = {
            "example": {
                "trials": [
                    {
                        "trial_id": "456e7890-e89b-12d3-a456-426614174001",
                        "trial_name": "COVID-19 Vaccine Trial Phase 3",
                        "description": "Evaluating efficacy and safety",
                        "status": "active",
                        "total_matches": 45,
                        "pending_matches": 20,
                        "approved_matches": 15,
                        "signed_consents": 10,
                        "created_at": "2024-12-01T10:00:00Z",
                        "last_match_date": "2025-01-15T14:30:00Z"
                    }
                ],
                "total_trials": 3,
                "total_matches_across_trials": 120,
                "dashboard_summary": {
                    "active_trials": 2,
                    "inactive_trials": 1,
                    "total_pending_matches": 45,
                    "total_signed_consents": 30
                }
            }
        }


class CandidateProfile(BaseModel):
    """Detailed de-identified candidate profile for sponsor review"""
    match_id: uuid.UUID = Field(..., description="Match identifier")
    patient: DeidentifiedPatient = Field(..., description="De-identified patient information")
    trial_id: uuid.UUID = Field(..., description="Trial identifier")
    trial_name: str = Field(..., description="Trial name")
    match_details: Dict[str, Any] = Field(..., description="Detailed matching information")
    eligibility_summary: Dict[str, Any] = Field(..., description="Eligibility criteria summary")
    match_score: Optional[Decimal] = Field(None, description="Overall match score (0-100)")
    inclusion_score: Optional[Decimal] = Field(None, description="Inclusion criteria score")
    exclusion_score: Optional[Decimal] = Field(None, description="Exclusion criteria score")
    confidence_score: Optional[Decimal] = Field(None, description="AI confidence score (0-1)")
    matched_rules_count: int = Field(..., description="Number of rules that matched")
    total_rules_count: int = Field(..., description="Total number of rules evaluated")
    status: str = Field(..., description="Match status")
    can_download_consent: bool = Field(..., description="Whether consent form can be downloaded")
    evaluated_at: Optional[datetime] = Field(None, description="When match was evaluated")
    created_at: datetime = Field(..., description="When match was created")
    
    class Config:
        json_schema_extra = {
            "example": {
                "match_id": "789e1234-e89b-12d3-a456-426614174002",
                "patient": {
                    "patient_hash": "a1b2c3d4e5f6",
                    "age_range": "25-34",
                    "gender": "Female",
                    "location_region": "Boston, MA",
                    "submission_date": "2025-01-15T10:30:00Z",
                    "consent_status": "signed"
                },
                "trial_id": "456e7890-e89b-12d3-a456-426614174001",
                "trial_name": "COVID-19 Vaccine Trial Phase 3",
                "match_details": {
                    "inclusion_criteria": {
                        "age_requirement": "Met (25-34 range)",
                        "health_conditions": "Qualified",
                        "location_accessibility": "Within range"
                    },
                    "exclusion_criteria": {
                        "pregnancy": "Not applicable",
                        "medications": "No conflicts"
                    }
                },
                "eligibility_summary": {
                    "overall_fit": "Excellent",
                    "key_qualifications": ["Age appropriate", "Geographic accessibility", "Health profile match"],
                    "considerations": ["Monitor medication interactions"]
                },
                "match_score": 85.5,
                "inclusion_score": 100.0,
                "exclusion_score": 0.0,
                "confidence_score": 0.92,
                "matched_rules_count": 4,
                "total_rules_count": 5,
                "status": "pending",
                "can_download_consent": True,
                "evaluated_at": "2025-01-15T10:30:00Z",
                "created_at": "2025-01-15T10:30:00Z"
            }
        }


class ExportFilters(BaseModel):
    """Filters for data export"""
    trial_id: Optional[uuid.UUID] = Field(None, description="Filter by specific trial")
    status: Optional[str] = Field(None, description="Filter by match status")
    min_match_score: Optional[Decimal] = Field(None, description="Minimum match score")
    age_min: Optional[int] = Field(None, description="Minimum age")
    age_max: Optional[int] = Field(None, description="Maximum age")
    gender: Optional[str] = Field(None, description="Gender filter")
    consent_status: Optional[str] = Field(None, description="Consent status filter")
    date_from: Optional[datetime] = Field(None, description="Start date filter")
    date_to: Optional[datetime] = Field(None, description="End date filter")


class ExportResponse(BaseModel):
    """Response for data export operations"""
    export_id: str = Field(..., description="Unique export identifier")
    download_url: str = Field(..., description="Temporary download URL")
    filename: str = Field(..., description="Generated filename")
    record_count: int = Field(..., description="Number of records exported")
    filters_applied: Dict[str, Any] = Field(..., description="Filters used in export")
    expires_at: datetime = Field(..., description="URL expiration time")
    generated_at: datetime = Field(..., description="Export generation time")
    
    class Config:
        json_schema_extra = {
            "example": {
                "export_id": "exp_a1b2c3d4e5f6",
                "download_url": "/api/matching/sponsor/download/exp_a1b2c3d4e5f6",
                "filename": "matched_candidates_2025-01-15.csv",
                "record_count": 25,
                "filters_applied": {
                    "trial_id": "456e7890-e89b-12d3-a456-426614174001",
                    "status": "pending"
                },
                "expires_at": "2025-01-15T16:30:00Z",
                "generated_at": "2025-01-15T15:30:00Z"
            }
        } 