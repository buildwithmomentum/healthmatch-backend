from fastapi import APIRouter, Depends, HTTPException, status, Query, Request
from fastapi.responses import StreamingResponse, FileResponse, Response
from sqlalchemy.orm import Session
from sqlalchemy import and_, func, desc
import logging
import uuid
import os
import re
import tempfile
from pathlib import Path
from typing import List, Optional

from app.utils.database import DbSession
from app.utils.dependencies import AdminUser, AdminOrSponsorUser
from app.models.user import User
from app.features.auth.schema import UserRole
from app.models.match import Match
from app.models.trial import Trial
from app.models.patient import Patient
from app.utils.audit import AuditLogger, AuditEventType, AuditOutcome
from .service import MatchingService
from .schema import (
    MatchRequest, MatchResponse, MatchDetails, MatchSummary, 
    MatchStatusUpdate, MatchListResponse, MatchStatistics,
    SponsorMatchFilters, SponsorMatchListResponse, SponsorDashboardResponse,
    CandidateProfile, ExportFilters, ExportResponse
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/matching", tags=["matching"])

# Initialize matching service
matching_service = MatchingService()


def _validate_and_secure_export_path(export_id: str) -> str:
    """
    Securely validate export_id and construct safe file path.
    
    Prevents path traversal attacks by:
    - Validating export_id format (UUID-like)
    - Sanitizing against directory traversal characters
    - Ensuring resolved path stays within temp directory
    """
    # Validate export_id format - should be UUID-like (alphanumeric + hyphens only)
    if not re.match(r'^[a-f0-9\-]{36}$', export_id.lower()):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid export ID format"
        )
    
    # Additional sanitization - remove any potential directory traversal sequences
    sanitized_id = re.sub(r'[^\w\-]', '', export_id)
    
    # Ensure the sanitized ID is not empty after cleaning
    if not sanitized_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid export ID"
        )
    
    # Get temp directory and construct path using pathlib for safety
    temp_dir = Path(tempfile.gettempdir())
    file_path = temp_dir / f"{sanitized_id}.csv"
    
    # Resolve the path and ensure it's within the temp directory (prevent path traversal)
    resolved_path = file_path.resolve()
    if not str(resolved_path).startswith(str(temp_dir.resolve())):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid file path"
        )
    
    return str(resolved_path)


@router.post("/trigger", response_model=MatchResponse, status_code=status.HTTP_201_CREATED)
async def trigger_matching(
    db: DbSession,
    request_data: MatchRequest,
    request: Request,
    current_user: AdminUser
):
    """Manually trigger matching for a patient against trials (all active or specific trials)."""
    try:
        matches = await matching_service.trigger_matching_for_patient(
            db=db,
            patient_id=request_data.patient_id,
            trial_ids=request_data.trial_ids
        )
        
        # Log the manual matching trigger
        AuditLogger.log_event(
            db=db,
            user_id=current_user.id,
            event_type=AuditEventType.MATCHING_TRIGGERED,
            action="Manual matching triggered",
            resource_type="patient",
            resource_id=request_data.patient_id,
            request=request,
            outcome=AuditOutcome.SUCCESS,
            event_data={
                "patient_id": str(request_data.patient_id),
                "matches_created": len(matches),
                "triggered_by": current_user.email,
                "trial_ids": [str(t) for t in request_data.trial_ids] if request_data.trial_ids else None,
                "matching_type": "specific_trials" if request_data.trial_ids else "all_active_trials"
            }
        )
        
        # Determine message based on matching type
        if request_data.trial_ids:
            trial_count = len(request_data.trial_ids)
            message = f"Matching completed against {trial_count} specific trials. {len(matches)} matches created."
        else:
            message = f"Matching completed against all active trials. {len(matches)} matches created."
        
        return MatchResponse(
            patient_id=request_data.patient_id,
            matches_created=len(matches),
            matches_updated=0,
            total_trials_evaluated=len(request_data.trial_ids) if request_data.trial_ids else len(matches),
            message=message
        )
        
    except Exception as e:
        # Log error
        AuditLogger.log_event(
            db=db,
            user_id=current_user.id,
            event_type=AuditEventType.SYSTEM_ERROR,
            action="Failed manual matching trigger",
            resource_type="patient",
            resource_id=request_data.patient_id,
            request=request,
            outcome=AuditOutcome.ERROR,
            error_message=str(e)
        )
        
        logger.error(f"Error triggering matching for patient {request_data.patient_id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error triggering matching process"
        )


@router.get("/matches", response_model=MatchListResponse)
def list_matches(
    db: DbSession,
    current_user: AdminUser,
    skip: int = Query(0, ge=0, description="Number of records to skip"),
    limit: int = Query(50, ge=1, le=100, description="Maximum number of records to return"),
    status: Optional[str] = Query(None, description="Filter by match status"),
    trial_id: Optional[uuid.UUID] = Query(None, description="Filter by trial ID"),
    patient_id: Optional[uuid.UUID] = Query(None, description="Filter by patient ID")
):
    """List matches with filtering and pagination."""
    try:
        # Build query with filters
        query = db.query(Match).join(Trial, Match.trial_id == Trial.id)
        
        if status:
            query = query.filter(Match.status == status)
        if trial_id:
            query = query.filter(Match.trial_id == trial_id)
        if patient_id:
            query = query.filter(Match.patient_id == patient_id)
        
        # Get total count
        total_count = query.count()
        
        # Get paginated results
        matches = query.order_by(desc(Match.created_at)).offset(skip).limit(limit).all()
        
        # Convert to response format
        match_summaries = []
        for match in matches:
            match_summary = MatchSummary(
                id=match.id,
                patient_id=match.patient_id,
                trial_id=match.trial_id,
                trial_name=match.trial.name if match.trial else None,
                match_score=match.match_score,
                status=match.status,
                evaluated_at=match.evaluated_at,
                created_at=match.created_at
            )
            match_summaries.append(match_summary)
        
        page = (skip // limit) + 1
        
        return MatchListResponse(
            matches=match_summaries,
            total_count=total_count,
            page=page,
            page_size=limit,
            message=f"Retrieved {len(match_summaries)} matches (page {page})"
        )
        
    except Exception as e:
        logger.error(f"Error listing matches: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error retrieving matches"
        )


@router.get("/matches/{match_id}", response_model=MatchDetails)
def get_match_details(
    db: DbSession,
    match_id: uuid.UUID,
    current_user: AdminUser
):
    """Get detailed information about a specific match."""
    try:
        match = db.query(Match).filter(Match.id == match_id).first()
        
        if not match:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Match not found"
            )
        
        return MatchDetails(
            id=match.id,
            patient_id=match.patient_id,
            trial_id=match.trial_id,
            match_score=match.match_score,
            inclusion_score=match.inclusion_score,
            exclusion_score=match.exclusion_score,
            status=match.status,
            matched_rules_count=match.matched_rules_count or 0,
            total_rules_count=match.total_rules_count or 0,
            matching_details=match.matching_details or {},
            ai_evaluation=match.ai_evaluation,
            confidence_score=match.confidence_score,
            evaluated_at=match.evaluated_at,
            reviewed_at=match.reviewed_at,
            reviewed_by=match.reviewed_by,
            review_notes=match.review_notes,
            created_at=match.created_at,
            updated_at=match.updated_at
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting match details for {match_id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error retrieving match details"
        )


@router.put("/matches/{match_id}/status", response_model=MatchDetails)
def update_match_status(
    db: DbSession,
    match_id: uuid.UUID,
    status_update: MatchStatusUpdate,
    request: Request,
    current_user: AdminUser
):
    """Update match status (pending, approved, rejected, contacted) with optional notes."""
    try:
        # Validate status
        valid_statuses = ['pending', 'approved', 'rejected', 'contacted']
        if status_update.status not in valid_statuses:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid status. Must be one of: {', '.join(valid_statuses)}"
            )
        
        match = db.query(Match).filter(Match.id == match_id).first()
        
        if not match:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Match not found"
            )
        
        old_status = match.status
        
        # Update match
        match.status = status_update.status
        match.reviewed_by = current_user.id
        match.reviewed_at = func.now()
        if status_update.review_notes:
            match.review_notes = status_update.review_notes
        
        db.commit()
        db.refresh(match)
        
        # Log the status update
        AuditLogger.log_event(
            db=db,
            user_id=current_user.id,
            event_type=AuditEventType.MATCH_STATUS_CHANGED,
            action=f"Match status updated: {old_status} → {status_update.status}",
            resource_type="match",
            resource_id=match.id,
            request=request,
            outcome=AuditOutcome.SUCCESS,
            event_data={
                "match_id": str(match.id),
                "old_status": old_status,
                "new_status": status_update.status,
                "review_notes": status_update.review_notes,
                "reviewed_by": current_user.email
            }
        )
        
        return MatchDetails(
            id=match.id,
            patient_id=match.patient_id,
            trial_id=match.trial_id,
            match_score=match.match_score,
            inclusion_score=match.inclusion_score,
            exclusion_score=match.exclusion_score,
            status=match.status,
            matched_rules_count=match.matched_rules_count or 0,
            total_rules_count=match.total_rules_count or 0,
            matching_details=match.matching_details or {},
            ai_evaluation=match.ai_evaluation,
            confidence_score=match.confidence_score,
            evaluated_at=match.evaluated_at,
            reviewed_at=match.reviewed_at,
            reviewed_by=match.reviewed_by,
            review_notes=match.review_notes,
            created_at=match.created_at,
            updated_at=match.updated_at
        )
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error(f"Error updating match status for {match_id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error updating match status"
        )


@router.get("/statistics", response_model=MatchStatistics)
def get_matching_statistics(
    db: DbSession,
    current_user: AdminUser
):
    """Get matching system statistics."""
    try:
        # Get match counts by status
        status_counts = db.query(
            Match.status,
            func.count(Match.id).label('count')
        ).group_by(Match.status).all()
        
        status_dict = {status: count for status, count in status_counts}
        
        # Get overall statistics
        total_matches = db.query(Match).count()
        
        avg_score = db.query(func.avg(Match.match_score)).scalar()
        average_match_score = float(avg_score) if avg_score else None
        
        # Get unique patient and trial counts
        total_patients_matched = db.query(func.count(func.distinct(Match.patient_id))).scalar()
        total_active_trials = db.query(Trial).filter(Trial.status == 'active').count()
        
        return MatchStatistics(
            total_matches=total_matches,
            pending_matches=status_dict.get('pending', 0),
            approved_matches=status_dict.get('approved', 0),
            rejected_matches=status_dict.get('rejected', 0),
            contacted_matches=status_dict.get('contacted', 0),
            average_match_score=average_match_score,
            total_patients_matched=total_patients_matched,
            total_active_trials=total_active_trials
        )
        
    except Exception as e:
        logger.error(f"Error getting matching statistics: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error retrieving matching statistics"
        )


@router.get("/trials/{trial_id}/matches", response_model=MatchListResponse)
def get_trial_matches(
    db: DbSession,
    trial_id: uuid.UUID,
    current_user: AdminOrSponsorUser,  # Sponsors and admins can view trial matches
    skip: int = Query(0, ge=0, description="Number of records to skip"),
    limit: int = Query(50, ge=1, le=100, description="Maximum number of records to return"),
    status: Optional[str] = Query(None, description="Filter by match status")
):
    """Get matches for a specific trial (sponsors can only access their own trials)."""
    try:
        # Check if trial exists and user has access
        trial = db.query(Trial).filter(Trial.id == trial_id).first()
        if not trial:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Trial not found"
            )
        
        # Role-based access control
        if (current_user.role == UserRole.SPONSOR and 
            trial.sponsor_id != current_user.id):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Trial not found or access denied"
            )
        
        # Build query
        query = db.query(Match).filter(Match.trial_id == trial_id)
        
        if status:
            query = query.filter(Match.status == status)
        
        # Get total count
        total_count = query.count()
        
        # Get paginated results
        matches = query.order_by(desc(Match.created_at)).offset(skip).limit(limit).all()
        
        # Convert to response format
        match_summaries = []
        for match in matches:
            match_summary = MatchSummary(
                id=match.id,
                patient_id=match.patient_id,
                trial_id=match.trial_id,
                trial_name=trial.name,
                match_score=match.match_score,
                status=match.status,
                evaluated_at=match.evaluated_at,
                created_at=match.created_at
            )
            match_summaries.append(match_summary)
        
        page = (skip // limit) + 1
        
        return MatchListResponse(
            matches=match_summaries,
            total_count=total_count,
            page=page,
            page_size=limit,
            message=f"Retrieved {len(match_summaries)} matches for trial (page {page})"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting trial matches for {trial_id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error retrieving trial matches"
        ) 

@router.get("/sponsor/matches", 
           response_model=SponsorMatchListResponse, 
           status_code=status.HTTP_200_OK,
           summary="Get de-identified matched patient data for sponsor",
           description="""
           Get de-identified matched patient data with pagination and filtering for sponsors.
           
           **Security Features:**
           - Patient identifiers are anonymized using secure hashing
           - Only de-identified data is returned (age ranges, general location)
           - Sponsors can only access matches for their own trials
           - All access is logged for HIPAA compliance
           
           **Filtering Options:**
           - Filter by trial, age range, gender, match status
           - Filter by consent status and submission dates
           - Minimum match score threshold
           
           **Pagination:**
           - Configurable page size (max 100 items per page)
           - Total count and page information included
           """)
async def get_sponsor_matches(
    db: DbSession,
    request: Request,
    current_user: AdminOrSponsorUser,
    trial_id: Optional[uuid.UUID] = Query(None, description="Filter by specific trial ID"),
    age_min: Optional[int] = Query(None, description="Minimum age filter", ge=0, le=120),
    age_max: Optional[int] = Query(None, description="Maximum age filter", ge=0, le=120),
    gender: Optional[str] = Query(None, description="Gender filter"),
    status: Optional[str] = Query(None, description="Match status filter (pending, approved, rejected, contacted)"),
    consent_status: Optional[str] = Query(None, description="Consent status filter"),
    min_match_score: Optional[float] = Query(None, description="Minimum match score", ge=0, le=100),
    page: int = Query(1, description="Page number", ge=1),
    page_size: int = Query(10, description="Items per page", ge=1, le=100)
):
    """
    Get de-identified matched patient data for sponsors with comprehensive filtering and pagination.
    
    This endpoint provides sponsors with access to matched patient candidates while maintaining
    strict HIPAA compliance through de-identification and access controls.
    """
    try:
        # Validate sponsor access - only sponsors can use this endpoint
        if current_user.role != UserRole.SPONSOR:
            # Log unauthorized access attempt
            AuditLogger.log_event(
                db=db,
                user_id=current_user.id,
                event_type=AuditEventType.SECURITY_VIOLATION,
                action="Attempted access to sponsor-only endpoint",
                resource_type="sponsor_matches",
                request=request,
                outcome=AuditOutcome.FORBIDDEN,
                error_message=f"User role {current_user.role.value} attempted to access sponsor endpoint"
            )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only sponsors can access this endpoint"
            )
        
        # Create filters object
        filters = SponsorMatchFilters(
            trial_id=trial_id,
            age_min=age_min,
            age_max=age_max,
            gender=gender,
            status=status,
            consent_status=consent_status,
            min_match_score=min_match_score
        )
        
        # Get de-identified matches
        response = matching_service.get_sponsor_matches(
            db=db,
            sponsor_id=current_user.id,
            filters=filters,
            page=page,
            page_size=page_size
        )
        
        # Log successful access for compliance
        AuditLogger.log_event(
            db=db,
            user_id=current_user.id,
            event_type=AuditEventType.SPONSOR_MATCH_ACCESS,
            action=f"Sponsor accessed de-identified match data",
            resource_type="deidentified_matches",
            event_data={
                "filters_applied": response.filters_applied,
                "total_matches_accessed": len(response.matches),
                "page": page,
                "page_size": page_size,
                "total_count": response.total_count
            },
            request=request,
            outcome=AuditOutcome.SUCCESS
        )
        
        # Log specific patient data access for each match viewed
        for match in response.matches:
            AuditLogger.log_event(
                db=db,
                user_id=current_user.id,
                event_type=AuditEventType.DEIDENTIFIED_DATA_ACCESS,
                action=f"Viewed de-identified patient data",
                resource_type="patient",
                resource_id=None,  # Don't log actual patient ID for privacy
                event_data={
                    "patient_hash": match.patient.patient_hash,
                    "match_id": str(match.match_id),
                    "trial_id": str(match.trial_id),
                    "trial_name": match.trial_name,
                    "access_type": "sponsor_view"
                },
                request=request,
                outcome=AuditOutcome.SUCCESS
            )
        
        logger.info(f"Sponsor {current_user.id} accessed {len(response.matches)} de-identified matches")
        
        return response
        
    except HTTPException:
        raise
    except ValueError as e:
        # Log business logic errors
        AuditLogger.log_event(
            db=db,
            user_id=current_user.id,
            event_type=AuditEventType.SPONSOR_MATCH_ACCESS,
            action="Failed to access sponsor matches",
            resource_type="sponsor_matches",
            request=request,
            outcome=AuditOutcome.FAILURE,
            error_message=str(e)
        )
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        # Log system errors
        logger.error(f"Error retrieving sponsor matches: {str(e)}")
        AuditLogger.log_event(
            db=db,
            user_id=current_user.id,
            event_type=AuditEventType.SPONSOR_MATCH_ACCESS,
            action="System error during sponsor match access",
            resource_type="sponsor_matches",
            request=request,
            outcome=AuditOutcome.ERROR,
            error_message=str(e)
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An error occurred while retrieving match data"
        ) 

@router.get("/sponsor/dashboard",
           response_model=SponsorDashboardResponse,
           status_code=status.HTTP_200_OK,
           summary="Get sponsor dashboard with trial summaries",
           description="""
           Get sponsor dashboard showing all trials associated with the sponsor
           and comprehensive statistics about matches and consent status.
           
           **Features:**
           - Lists only trials belonging to the authenticated sponsor
           - Shows match statistics for each trial (total, pending, approved)
           - Displays signed consent counts
           - Provides dashboard summary with key metrics
           - All access is logged for compliance
           """)
async def get_sponsor_dashboard(
    db: DbSession,
    request: Request,
    current_user: AdminOrSponsorUser
):
    """Get sponsor dashboard with trial summaries and statistics."""
    try:
        # Validate sponsor access
        if current_user.role != UserRole.SPONSOR:
            AuditLogger.log_event(
                db=db,
                user_id=current_user.id,
                event_type=AuditEventType.SECURITY_VIOLATION,
                action="Non-sponsor attempted dashboard access",
                resource_type="sponsor_dashboard",
                request=request,
                outcome=AuditOutcome.FORBIDDEN
            )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only sponsors can access the dashboard"
            )
        
        # Get dashboard data
        dashboard_data = matching_service.get_sponsor_dashboard(
            db=db,
            sponsor_id=current_user.id
        )
        
        # Log successful dashboard access
        AuditLogger.log_event(
            db=db,
            user_id=current_user.id,
            event_type=AuditEventType.SPONSOR_DASHBOARD_ACCESS,
            action="Sponsor accessed dashboard",
            resource_type="sponsor_dashboard",
            event_data={
                "total_trials": dashboard_data.total_trials,
                "total_matches": dashboard_data.total_matches_across_trials,
                "dashboard_summary": dashboard_data.dashboard_summary
            },
            request=request,
            outcome=AuditOutcome.SUCCESS
        )
        
        logger.info(f"Sponsor {current_user.id} accessed dashboard with {dashboard_data.total_trials} trials")
        
        return dashboard_data
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting sponsor dashboard: {str(e)}")
        AuditLogger.log_event(
            db=db,
            user_id=current_user.id,
            event_type=AuditEventType.SPONSOR_DASHBOARD_ACCESS,
            action="Dashboard access failed",
            resource_type="sponsor_dashboard",
            request=request,
            outcome=AuditOutcome.ERROR,
            error_message=str(e)
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error retrieving dashboard data"
        )


@router.get("/sponsor/candidate/{match_id}",
           response_model=CandidateProfile,
           status_code=status.HTTP_200_OK,
           summary="Get detailed candidate profile",
           description="""
           Get detailed de-identified profile for a specific matched candidate.
           
           **Features:**
           - Detailed eligibility analysis and match breakdown
           - De-identified patient information only
           - Sponsors can only access candidates from their trials
           - Shows whether consent form is available for download
           - Comprehensive audit logging of profile access
           """)
async def get_candidate_profile(
    db: DbSession,
    match_id: uuid.UUID,
    request: Request,
    current_user: AdminOrSponsorUser
):
    """Get detailed de-identified candidate profile for sponsor review."""
    try:
        # Validate sponsor access
        if current_user.role != UserRole.SPONSOR:
            AuditLogger.log_event(
                db=db,
                user_id=current_user.id,
                event_type=AuditEventType.SECURITY_VIOLATION,
                action="Non-sponsor attempted candidate profile access",
                resource_type="candidate_profile",
                resource_id=match_id,
                request=request,
                outcome=AuditOutcome.FORBIDDEN
            )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only sponsors can access candidate profiles"
            )
        
        # Get candidate profile
        candidate_profile = matching_service.get_candidate_profile(
            db=db,
            sponsor_id=current_user.id,
            match_id=match_id
        )
        
        # Log successful profile access
        AuditLogger.log_event(
            db=db,
            user_id=current_user.id,
            event_type=AuditEventType.SPONSOR_CANDIDATE_PROFILE_ACCESS,
            action="Sponsor viewed candidate profile",
            resource_type="candidate_profile",
            resource_id=match_id,
            event_data={
                "patient_hash": candidate_profile.patient.patient_hash,
                "trial_id": str(candidate_profile.trial_id),
                "trial_name": candidate_profile.trial_name,
                "match_score": float(candidate_profile.match_score) if candidate_profile.match_score else None,
                "status": candidate_profile.status,
                "can_download_consent": candidate_profile.can_download_consent
            },
            request=request,
            outcome=AuditOutcome.SUCCESS
        )
        
        logger.info(f"Sponsor {current_user.id} viewed candidate profile for match {match_id}")
        
        return candidate_profile
        
    except HTTPException:
        raise
    except ValueError as e:
        AuditLogger.log_event(
            db=db,
            user_id=current_user.id,
            event_type=AuditEventType.SPONSOR_CANDIDATE_PROFILE_ACCESS,
            action="Candidate profile access denied",
            resource_type="candidate_profile",
            resource_id=match_id,
            request=request,
            outcome=AuditOutcome.FORBIDDEN,
            error_message=str(e)
        )
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Error getting candidate profile: {str(e)}")
        AuditLogger.log_event(
            db=db,
            user_id=current_user.id,
            event_type=AuditEventType.SPONSOR_CANDIDATE_PROFILE_ACCESS,
            action="Candidate profile access error",
            resource_type="candidate_profile",
            resource_id=match_id,
            request=request,
            outcome=AuditOutcome.ERROR,
            error_message=str(e)
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error retrieving candidate profile"
        )


@router.post("/sponsor/export",
            response_model=ExportResponse,
            status_code=status.HTTP_201_CREATED,
            summary="Export matched candidates to CSV",
            description="""
            Generate and export matched candidates to CSV format for offline review.
            
            **Features:**
            - Applies all the same filters as the match list endpoint
            - Generates secure temporary download link
            - Exports all matching records (not paginated)
            - Download link expires after 1 hour
            - All exports are logged for compliance
            """)
async def export_matches_csv(
    db: DbSession,
    filters: ExportFilters,
    request: Request,
    current_user: AdminOrSponsorUser
):
    """Export sponsor matches to CSV file for offline review."""
    try:
        # Validate sponsor access
        if current_user.role != UserRole.SPONSOR:
            AuditLogger.log_event(
                db=db,
                user_id=current_user.id,
                event_type=AuditEventType.SECURITY_VIOLATION,
                action="Non-sponsor attempted CSV export",
                resource_type="csv_export",
                request=request,
                outcome=AuditOutcome.FORBIDDEN
            )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only sponsors can export data"
            )
        
        # Generate CSV export
        export_response = matching_service.export_matches_csv(
            db=db,
            sponsor_id=current_user.id,
            filters=filters
        )
        
        # Log successful export
        AuditLogger.log_event(
            db=db,
            user_id=current_user.id,
            event_type=AuditEventType.SPONSOR_CSV_EXPORT,
            action="Sponsor generated CSV export",
            resource_type="csv_export",
            event_data={
                "export_id": export_response.export_id,
                "record_count": export_response.record_count,
                "filters_applied": export_response.filters_applied,
                "filename": export_response.filename
            },
            request=request,
            outcome=AuditOutcome.SUCCESS
        )
        
        logger.info(f"Sponsor {current_user.id} exported {export_response.record_count} matches to CSV")
        
        return export_response
        
    except HTTPException:
        raise
    except ValueError as e:
        AuditLogger.log_event(
            db=db,
            user_id=current_user.id,
            event_type=AuditEventType.SPONSOR_CSV_EXPORT,
            action="CSV export failed",
            resource_type="csv_export",
            request=request,
            outcome=AuditOutcome.FAILURE,
            error_message=str(e)
        )
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Error exporting CSV: {str(e)}")
        AuditLogger.log_event(
            db=db,
            user_id=current_user.id,
            event_type=AuditEventType.SPONSOR_CSV_EXPORT,
            action="CSV export error",
            resource_type="csv_export",
            request=request,
            outcome=AuditOutcome.ERROR,
            error_message=str(e)
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error generating CSV export"
        )


@router.get("/sponsor/download/{export_id}",
           summary="Download CSV export file",
           description="""
           Download previously generated CSV export file.
           
           **Security Features:**
           - Temporary download links (expire after 1 hour)
           - Export IDs are non-guessable and unique
           - Downloads are logged for compliance
           - Files are automatically cleaned up after expiration
           """)
async def download_csv_export(
    db: DbSession,
    export_id: str,
    request: Request,
    current_user: AdminOrSponsorUser
):
    """Download CSV export file."""
    try:
        # Validate sponsor access
        if current_user.role != UserRole.SPONSOR:
            AuditLogger.log_event(
                db=db,
                user_id=current_user.id,
                event_type=AuditEventType.SECURITY_VIOLATION,
                action="Non-sponsor attempted CSV download",
                resource_type="csv_download",
                event_data={"export_id": export_id},
                request=request,
                outcome=AuditOutcome.FORBIDDEN
            )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only sponsors can download exports"
            )
        
        # Check if export file exists and is valid (with path traversal protection)
        try:
            file_path = _validate_and_secure_export_path(export_id)
        except HTTPException as e:
            # Log potential security violation
            AuditLogger.log_event(
                db=db,
                user_id=current_user.id,
                event_type=AuditEventType.SECURITY_VIOLATION,
                action="Invalid export ID in download request",
                resource_type="csv_download",
                event_data={"provided_export_id": export_id},
                request=request,
                outcome=AuditOutcome.FAILURE,
                error_message=f"Path traversal attempt detected: {export_id}"
            )
            raise e
        
        if not os.path.exists(file_path):
            AuditLogger.log_event(
                db=db,
                user_id=current_user.id,
                event_type=AuditEventType.SPONSOR_CSV_DOWNLOAD,
                action="CSV download failed - file not found",
                resource_type="csv_download",
                event_data={"export_id": export_id},
                request=request,
                outcome=AuditOutcome.FAILURE,
                error_message="Export file not found or expired"
            )
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Export file not found or has expired"
            )
        
        # Log successful download
        AuditLogger.log_event(
            db=db,
            user_id=current_user.id,
            event_type=AuditEventType.SPONSOR_CSV_DOWNLOAD,
            action="Sponsor downloaded CSV export",
            resource_type="csv_download",
            event_data={"export_id": export_id},
            request=request,
            outcome=AuditOutcome.SUCCESS
        )
        
        logger.info(f"Sponsor {current_user.id} downloaded CSV export {export_id}")
        
        # Return file as download
        return FileResponse(
            path=file_path,
            filename=f"matched_candidates_{export_id}.csv",
            media_type="text/csv"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error downloading CSV: {str(e)}")
        AuditLogger.log_event(
            db=db,
            user_id=current_user.id,
            event_type=AuditEventType.SPONSOR_CSV_DOWNLOAD,
            action="CSV download error",
            resource_type="csv_download",
            event_data={"export_id": export_id},
            request=request,
            outcome=AuditOutcome.ERROR,
            error_message=str(e)
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error downloading file"
        )


@router.get("/sponsor/consent/{match_id}",
           summary="Download signed consent form",
           description="""
           Download signed consent form for a matched candidate.
           
           **Security Features:**
           - Only available for candidates with signed consent forms
           - Sponsors can only access consent forms for their trials
           - All downloads are logged for compliance
           - Requires full patient authorization
           """)
async def download_consent_form(
    db: DbSession,
    match_id: uuid.UUID,
    request: Request,
    current_user: AdminOrSponsorUser
):
    """Download signed consent form for a matched candidate."""
    try:
        # Validate sponsor access
        if current_user.role != UserRole.SPONSOR:
            AuditLogger.log_event(
                db=db,
                user_id=current_user.id,
                event_type=AuditEventType.SECURITY_VIOLATION,
                action="Non-sponsor attempted consent download",
                resource_type="consent_download",
                resource_id=match_id,
                request=request,
                outcome=AuditOutcome.FORBIDDEN
            )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only sponsors can download consent forms"
            )
        
        # Download the actual PDF file and get metadata (including consent info)
        pdf_content, filename, consent_info = matching_service.download_consent_pdf(
            db=db,
            sponsor_id=current_user.id,
            match_id=match_id
        )
        
        # Log successful consent download
        AuditLogger.log_event(
            db=db,
            user_id=current_user.id,
            event_type=AuditEventType.SPONSOR_CONSENT_DOWNLOAD,
            action="Sponsor downloaded consent PDF",
            resource_type="consent_download",
            resource_id=match_id,
            event_data={
                "patient_hash": consent_info["patient_hash"],
                "trial_name": consent_info["trial_name"],
                "envelope_id": consent_info["envelope_id"],
                "signed_at": consent_info["signed_at"].isoformat() if consent_info["signed_at"] else None,
                "filename": filename,
                "file_size_bytes": len(pdf_content)
            },
            request=request,
            outcome=AuditOutcome.SUCCESS
        )
        
        logger.info(f"Sponsor {current_user.id} downloaded consent PDF for match {match_id}: {filename}")
        
        
        # Return the PDF as a file download
        return Response(
            content=pdf_content,
            media_type="application/pdf",
            headers={
                "Content-Disposition": f"attachment; filename={filename}",
                "Content-Length": str(len(pdf_content))
            }
        )
        
    except HTTPException:
        raise
    except ValueError as e:
        # This handles cases where consent is not available for download
        AuditLogger.log_event(
            db=db,
            user_id=current_user.id,
            event_type=AuditEventType.SPONSOR_CONSENT_DOWNLOAD,
            action="Consent download failed - not available",
            resource_type="consent_download",
            resource_id=match_id,
            request=request,
            outcome=AuditOutcome.FAILURE,
            error_message=str(e)
        )
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Error downloading consent form: {str(e)}")
        AuditLogger.log_event(
            db=db,
            user_id=current_user.id,
            event_type=AuditEventType.SPONSOR_CONSENT_DOWNLOAD,
            action="Consent download error",
            resource_type="consent_download",
            resource_id=match_id,
            request=request,
            outcome=AuditOutcome.ERROR,
            error_message=str(e)
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error downloading consent form"
        ) 