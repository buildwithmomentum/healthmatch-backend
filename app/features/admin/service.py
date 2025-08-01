from sqlalchemy.orm import Session, joinedload
from sqlalchemy import func, and_, or_, desc, text, case
from typing import Optional, Tuple, Dict, Any
from datetime import datetime, timedelta, timezone
import math
import uuid

from app.models.audit_log import AuditLog
from app.models.user import User
from app.models.patient import Patient
from app.models.trial import Trial
from app.models.match import Match
from .schema import AuditLogResponse, AuditLogListResponse, AuditLogFilters, AuditLogStatsResponse, AdminDashboardResponse, TrialMatchStats

class AdminService:
    
    @staticmethod
    def get_audit_logs(
        db: Session, 
        skip: int = 0, 
        limit: int = 50,
        filters: Optional[AuditLogFilters] = None
    ) -> AuditLogListResponse:
        """
        Get paginated audit logs with optional filtering
        
        Args:
            db: Database session
            skip: Number of records to skip for pagination
            limit: Maximum number of records to return (max 100)
            filters: Optional filters to apply
            
        Returns:
            AuditLogListResponse with paginated results
        """
        # Limit the maximum page size for performance
        limit = min(limit, 100)
        
        # Build the base query with eager-loaded user data
        query = db.query(AuditLog).options(joinedload(AuditLog.user))
        
        # Apply filters if provided
        if filters:
            if filters.event_type:
                query = query.filter(AuditLog.event_type == filters.event_type)
            
            if filters.outcome:
                query = query.filter(AuditLog.outcome == filters.outcome)
            
            if filters.user_id:
                query = query.filter(AuditLog.user_id == filters.user_id)
            
            if filters.user_email:
                query = query.join(User, AuditLog.user_id == User.id).filter(User.email.ilike(f"%{filters.user_email}%"))
            
            if filters.resource_type:
                query = query.filter(AuditLog.resource_type == filters.resource_type)
            
            if filters.resource_id:
                query = query.filter(AuditLog.resource_id == filters.resource_id)
            
            if filters.start_date:
                query = query.filter(AuditLog.created_at >= filters.start_date)
            
            if filters.end_date:
                query = query.filter(AuditLog.created_at <= filters.end_date)
            
            if filters.ip_address:
                query = query.filter(AuditLog.ip_address == filters.ip_address)
        
        # Get total count before applying pagination
        total_count = query.count()
        
        # Apply pagination and ordering
        audit_logs = query.order_by(desc(AuditLog.created_at)).offset(skip).limit(limit).all()
        
        # Convert to response objects with user information
        logs = []
        for log in audit_logs:
            log_dict = {
                "id": log.id,
                "user_id": log.user_id,
                "event_type": log.event_type,
                "resource_type": log.resource_type,
                "resource_id": log.resource_id,
                "action": log.action,
                "event_data": log.event_data,
                "ip_address": log.ip_address,
                "user_agent": log.user_agent,
                "request_id": log.request_id,
                "session_id": log.session_id,
                "outcome": log.outcome,
                "error_message": log.error_message,
                "created_at": log.created_at,
                "user_email": None,
                "user_role": None
            }
            
            # Add user information if available
            if log.user:
                log_dict["user_email"] = log.user.email
                log_dict["user_role"] = log.user.role.value
            
            logs.append(AuditLogResponse(**log_dict))
        
        # Calculate pagination info
        page = (skip // limit) + 1
        per_page = limit
        total_pages = math.ceil(total_count / limit) if limit > 0 else 1
        has_next = skip + limit < total_count
        has_prev = skip > 0
        
        return AuditLogListResponse(
            logs=logs,
            total_count=total_count,
            page=page,
            per_page=per_page,
            total_pages=total_pages,
            has_next=has_next,
            has_prev=has_prev
        )
    
    @staticmethod
    def get_audit_log_by_id(db: Session, log_id: str) -> Optional[AuditLogResponse]:
        """
        Get a specific audit log by ID
        
        Args:
            db: Database session
            log_id: UUID of the audit log
            
        Returns:
            AuditLogResponse if found, None otherwise
        """
        log = db.query(AuditLog).options(joinedload(AuditLog.user)).filter(AuditLog.id == uuid.UUID(log_id)).first()
        
        if not log:
            return None
        
        log_dict = {
            "id": log.id,
            "user_id": log.user_id,
            "event_type": log.event_type,
            "resource_type": log.resource_type,
            "resource_id": log.resource_id,
            "action": log.action,
            "event_data": log.event_data,
            "ip_address": log.ip_address,
            "user_agent": log.user_agent,
            "request_id": log.request_id,
            "session_id": log.session_id,
            "outcome": log.outcome,
            "error_message": log.error_message,
            "created_at": log.created_at,
            "user_email": log.user.email if log.user else None,
            "user_role": log.user.role.value if log.user else None
        }
        
        return AuditLogResponse(**log_dict)
    
    @staticmethod
    def get_audit_log_statistics(db: Session) -> AuditLogStatsResponse:
        """
        Get audit log statistics for monitoring dashboard
        
        Args:
            db: Database session
            
        Returns:
            AuditLogStatsResponse with various statistics
        """
        # Calculate time threshold for recent activity (last 24 hours)
        twenty_four_hours_ago = datetime.now(timezone.utc) - timedelta(hours=24)
        
        # OPTIMIZED: Combine multiple counts into a single query using conditional aggregation
        # This reduces database round-trips from 7 queries to 3 queries total
        stats_summary = db.query(
            func.count(AuditLog.id).label("total_events"),
            func.count(func.distinct(AuditLog.user_id)).filter(
                AuditLog.user_id.isnot(None)
            ).label("unique_users_count"),
            func.sum(case(
                (AuditLog.created_at >= twenty_four_hours_ago, 1), 
                else_=0
            )).label("recent_activity_count"),
            func.sum(case(
                (or_(
                    AuditLog.event_type == "PHI_ACCESS",
                    AuditLog.event_type == "PATIENT_PHI_ACCESS",
                    AuditLog.resource_type == "patient_phi"
                ), 1), 
                else_=0
            )).label("phi_access_count"),
            func.sum(case(
                (and_(
                    AuditLog.event_type == "LOGIN_FAILED",
                    AuditLog.outcome == "FAILURE"
                ), 1), 
                else_=0
            )).label("failed_login_attempts")
        ).one()
        
        # Extract results from the combined query
        total_events = stats_summary.total_events
        unique_users_count = stats_summary.unique_users_count or 0
        recent_activity_count = stats_summary.recent_activity_count or 0
        phi_access_count = stats_summary.phi_access_count or 0
        failed_login_attempts = stats_summary.failed_login_attempts or 0
        
        # Events by type (GROUP BY query - kept separate as it returns different structure)
        events_by_type = {}
        event_type_stats = db.query(
            AuditLog.event_type, 
            func.count(AuditLog.id)
        ).group_by(AuditLog.event_type).all()
        
        for event_type, count in event_type_stats:
            events_by_type[event_type] = count
        
        # Events by outcome (GROUP BY query - kept separate as it returns different structure)
        events_by_outcome = {}
        outcome_stats = db.query(
            AuditLog.outcome, 
            func.count(AuditLog.id)
        ).group_by(AuditLog.outcome).all()
        
        for outcome, count in outcome_stats:
            events_by_outcome[outcome] = count
        
        return AuditLogStatsResponse(
            total_events=total_events,
            events_by_type=events_by_type,
            events_by_outcome=events_by_outcome,
            recent_activity_count=recent_activity_count,
            unique_users_count=unique_users_count,
            phi_access_count=phi_access_count,
            failed_login_attempts=failed_login_attempts
        )
    
    @staticmethod
    def get_dashboard_data(db: Session) -> AdminDashboardResponse:
        """
        Get consolidated dashboard data for administrators.
        
        This method aggregates key metrics from across the system to provide
        a comprehensive admin dashboard view as described in the project plan.
        
        Args:
            db: Database session
            
        Returns:
            AdminDashboardResponse with aggregated metrics
        """
        # 1. Get total patient count
        total_patients = db.query(Patient).count()
        
        # 2. Get trial counts
        trial_counts = db.query(
            func.sum(case((Trial.status == 'active', 1), else_=0)).label('active'),
            func.sum(case((Trial.status != 'active', 1), else_=0)).label('inactive')
        ).one()
        
        total_active_trials = trial_counts.active or 0
        total_inactive_trials = trial_counts.inactive or 0
        
        # 3. Get matches per trial (including trials with zero matches)
        matches_per_trial_query = (
            db.query(
                Trial.id.label("trial_id"),
                Trial.name.label("trial_name"),
                func.coalesce(func.count(Match.id), 0).label("match_count"),
            )
            .outerjoin(Match, Trial.id == Match.trial_id)
            .group_by(Trial.id, Trial.name)
            .order_by(Trial.name)
            .all()
        )
        
        matches_per_trial = [
            TrialMatchStats(
                trial_id=row.trial_id,
                trial_name=row.trial_name,
                match_count=row.match_count
            )
            for row in matches_per_trial_query
        ]
        
        # 4. Get overall matching statistics (reuse existing logic from MatchingService)
        # Get match counts by status
        status_counts = db.query(
            Match.status,
            func.count(Match.id).label('count')
        ).group_by(Match.status).all()
        
        status_dict = {status: count for status, count in status_counts}
        
        # Get overall match statistics
        total_matches = db.query(Match).count()
        avg_score = db.query(func.avg(Match.match_score)).scalar()
        average_match_score = float(avg_score) if avg_score else None
        total_patients_matched = db.query(func.count(func.distinct(Match.patient_id))).scalar()
        
        # Import and create MatchStatistics object
        from app.features.matching.schema import MatchStatistics
        matching_stats = MatchStatistics(
            total_matches=total_matches,
            pending_matches=status_dict.get('pending', 0),
            approved_matches=status_dict.get('approved', 0),
            rejected_matches=status_dict.get('rejected', 0),
            contacted_matches=status_dict.get('contacted', 0),
            average_match_score=average_match_score,
            total_patients_matched=total_patients_matched or 0,
            total_active_trials=total_active_trials
        )
        
        # 5. Get audit log statistics (reuse existing method)
        audit_stats = AdminService.get_audit_log_statistics(db)
        
        # 6. Assemble the dashboard response
        dashboard_data = AdminDashboardResponse(
            total_patients=total_patients,
            total_active_trials=total_active_trials,
            total_inactive_trials=total_inactive_trials,
            matches_per_trial=matches_per_trial,
            matching_stats=matching_stats,
            audit_stats=audit_stats,
            generated_at=datetime.now(timezone.utc)
        )
        
        return dashboard_data