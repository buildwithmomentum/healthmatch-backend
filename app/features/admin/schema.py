from pydantic import BaseModel, Field, ConfigDict
from typing import Optional, Dict, Any, List
from datetime import datetime
from uuid import UUID

# Import MatchStatistics for reuse
from app.features.matching.schema import MatchStatistics

class AuditLogResponse(BaseModel):
    """Response model for a single audit log entry"""
    model_config = ConfigDict(from_attributes=True)
    
    id: UUID
    user_id: Optional[UUID] = None
    event_type: str
    resource_type: Optional[str] = None
    resource_id: Optional[UUID] = None
    action: str
    event_data: Optional[Dict[str, Any]] = None
    ip_address: Optional[str] = None
    user_agent: Optional[str] = None
    request_id: Optional[str] = None
    session_id: Optional[str] = None
    outcome: str
    error_message: Optional[str] = None
    created_at: datetime
    
    # Additional computed fields
    user_email: Optional[str] = None
    user_role: Optional[str] = None

class AuditLogListResponse(BaseModel):
    """Response model for paginated audit log list"""
    logs: List[AuditLogResponse]
    total_count: int
    page: int
    per_page: int
    total_pages: int
    has_next: bool
    has_prev: bool

class AuditLogFilters(BaseModel):
    """Request model for filtering audit logs"""
    event_type: Optional[str] = Field(None, description="Filter by event type (e.g., LOGIN, PATIENT_CREATE)")
    outcome: Optional[str] = Field(None, description="Filter by outcome (SUCCESS, FAILURE, ERROR, UNAUTHORIZED)")
    user_id: Optional[UUID] = Field(None, description="Filter by user ID")
    user_email: Optional[str] = Field(None, description="Filter by user email")
    resource_type: Optional[str] = Field(None, description="Filter by resource type (patient, trial, form)")
    resource_id: Optional[UUID] = Field(None, description="Filter by resource ID")
    start_date: Optional[datetime] = Field(None, description="Start date for filtering (ISO format)")
    end_date: Optional[datetime] = Field(None, description="End date for filtering (ISO format)")
    ip_address: Optional[str] = Field(None, description="Filter by IP address")
    
class AuditLogStatsResponse(BaseModel):
    """Response model for audit log statistics"""
    total_events: int
    events_by_type: Dict[str, int]
    events_by_outcome: Dict[str, int]
    recent_activity_count: int  # Last 24 hours
    unique_users_count: int
    phi_access_count: int
    failed_login_attempts: int

class TrialMatchStats(BaseModel):
    """Trial-specific match statistics for dashboard"""
    trial_id: UUID
    trial_name: str
    match_count: int
    
    class Config:
        from_attributes = True

class AdminDashboardResponse(BaseModel):
    """Response model for admin dashboard aggregated metrics"""
    total_patients: int
    total_active_trials: int
    total_inactive_trials: int
    matches_per_trial: List[TrialMatchStats]
    matching_stats: MatchStatistics
    audit_stats: AuditLogStatsResponse
    generated_at: datetime
    
    class Config:
        from_attributes = True