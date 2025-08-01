from fastapi import APIRouter, Depends, HTTPException, status, Query, Request
from sqlalchemy.orm import Session
from typing import Optional
import uuid
import logging

from app.utils.dependencies import AdminUser
from app.utils.database import DbSession
from app.models.user import User
from app.utils.audit import AuditLogger, AuditEventType, AuditOutcome
from .service import AdminService
from .schema import (
    AuditLogResponse, 
    AuditLogListResponse, 
    AuditLogFilters,
    AuditLogStatsResponse,
    AdminDashboardResponse
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/admin", tags=["admin"])

@router.get("/audit-logs", response_model=AuditLogListResponse)
def get_audit_logs(
    db: DbSession,
    request: Request,
    current_user: AdminUser,
    skip: int = Query(0, ge=0, description="Number of records to skip for pagination"),
    limit: int = Query(50, ge=1, le=100, description="Maximum number of records to return"),
    event_type: Optional[str] = Query(None, description="Filter by event type"),
    outcome: Optional[str] = Query(None, description="Filter by outcome"),
    user_email: Optional[str] = Query(None, description="Filter by user email"),
    resource_type: Optional[str] = Query(None, description="Filter by resource type"),
    start_date: Optional[str] = Query(None, description="Start date (ISO format)"),
    end_date: Optional[str] = Query(None, description="End date (ISO format)"),
    ip_address: Optional[str] = Query(None, description="Filter by IP address")
):
    """
    Get audit logs with pagination and filtering (Admin only).
    
    **Admin Access Required**
    
    This endpoint provides access to system audit logs for compliance monitoring
    and security analysis. Only users with admin role can access this data.
    
    **Security & Compliance:**
    - Requires valid admin authentication
    - All access to audit logs is logged for meta-auditing
    - Supports comprehensive filtering for compliance reporting
    - HIPAA compliant audit trail access
    
    **Features:**
    - Paginated results for performance (max 100 per page)
    - Multiple filter options (event type, outcome, user, date range, etc.)
    - Includes user information with audit events
    - Sorted by most recent events first
    
    **Use Cases:**
    - Security monitoring and incident investigation
    - Compliance audits and reporting
    - User activity analysis
    - System troubleshooting and debugging
    """
    try:
        # Parse date filters if provided
        filters = None
        if any([event_type, outcome, user_email, resource_type, start_date, end_date, ip_address]):
            filters = AuditLogFilters(
                event_type=event_type,
                outcome=outcome,
                user_email=user_email,
                resource_type=resource_type,
                start_date=start_date,
                end_date=end_date,
                ip_address=ip_address
            )
        
        result = AdminService.get_audit_logs(db, skip, limit, filters)
        
        # Log admin access to audit logs (meta-auditing)
        AuditLogger.log_event(
            db=db,
            event_type=AuditEventType.ADMIN_ACTION,
            action="Viewed audit logs",
            user=current_user,
            resource_type="audit_log",
            request=request,
            outcome=AuditOutcome.SUCCESS,
            event_data={
                "endpoint": "/admin/audit-logs",
                "records_returned": len(result.logs),
                "total_count": result.total_count,
                "page": result.page,
                "filters_applied": filters.model_dump() if filters else None
            }
        )
        
        logger.info(f"Admin {current_user.email} retrieved {len(result.logs)} audit logs (page {result.page})")
        return result
        
    except Exception as e:
        # Log the error
        AuditLogger.log_event(
            db=db,
            event_type=AuditEventType.SYSTEM_ERROR,
            action="Failed to retrieve audit logs",
            user=current_user,
            resource_type="audit_log",
            request=request,
            outcome=AuditOutcome.ERROR,
            error_message=str(e)
        )
        
        logger.error(f"Error retrieving audit logs for admin {current_user.email}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error retrieving audit logs"
        )

@router.get("/audit-logs/stats", response_model=AuditLogStatsResponse)
def get_audit_log_statistics(
    db: DbSession,
    request: Request,
    current_user: AdminUser
):
    """
    Get audit log statistics for monitoring dashboard (Admin only).
    
    **Admin Access Required**
    
    This endpoint provides statistical overview of audit logs for
    monitoring, compliance reporting, and system health assessment.
    
    **Statistics Included:**
    - Total number of audit events
    - Events breakdown by type and outcome
    - Recent activity metrics (last 24 hours)
    - Unique users count
    - PHI access events count
    - Failed login attempts count
    
    **Use Cases:**
    - Security monitoring dashboard
    - Compliance reporting
    - System health assessment
    - Activity trend analysis
    """
    try:
        result = AdminService.get_audit_log_statistics(db)
        
        # Log admin access to audit statistics
        AuditLogger.log_event(
            db=db,
            event_type=AuditEventType.ADMIN_ACTION,
            action="Viewed audit log statistics",
            user=current_user,
            resource_type="audit_log",
            request=request,
            outcome=AuditOutcome.SUCCESS,
            event_data={
                "endpoint": "/admin/audit-logs/stats",
                "total_events": result.total_events,
                "recent_activity": result.recent_activity_count
            }
        )
        
        logger.info(f"Admin {current_user.email} retrieved audit log statistics")
        return result
        
    except Exception as e:
        # Log the error
        AuditLogger.log_event(
            db=db,
            event_type=AuditEventType.SYSTEM_ERROR,
            action="Failed to retrieve audit log statistics",
            user=current_user,
            resource_type="audit_log",
            request=request,
            outcome=AuditOutcome.ERROR,
            error_message=str(e)
        )
        
        logger.error(f"Error retrieving audit log statistics for admin {current_user.email}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error retrieving audit statistics"
        )

@router.get("/audit-logs/{log_id}", response_model=AuditLogResponse)
def get_audit_log_by_id(
    db: DbSession,
    log_id: str,
    request: Request,
    current_user: AdminUser
):
    """
    Get a specific audit log by ID (Admin only).
    
    **Admin Access Required**
    
    This endpoint provides detailed access to a specific audit log entry
    for detailed investigation and compliance verification.
    
    **Use Cases:**
    - Detailed investigation of specific events
    - Compliance verification and documentation
    - Incident response and forensics
    """
    try:
        # Validate UUID format
        try:
            uuid.UUID(log_id)
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid audit log ID format"
            )
        
        result = AdminService.get_audit_log_by_id(db, log_id)
        
        if not result:
            # Log failed access attempt
            AuditLogger.log_event(
                db=db,
                event_type=AuditEventType.ADMIN_ACTION,
                action="Attempted to view non-existent audit log",
                user=current_user,
                resource_type="audit_log",
                resource_id=uuid.UUID(log_id),
                request=request,
                outcome=AuditOutcome.FAILURE,
                event_data={"attempted_log_id": log_id}
            )
            
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Audit log not found"
            )
        
        # Log successful access
        AuditLogger.log_event(
            db=db,
            event_type=AuditEventType.ADMIN_ACTION,
            action="Viewed specific audit log",
            user=current_user,
            resource_type="audit_log",
            resource_id=uuid.UUID(log_id),
            request=request,
            outcome=AuditOutcome.SUCCESS,
            event_data={
                "viewed_log_id": log_id,
                "viewed_event_type": result.event_type,
                "viewed_outcome": result.outcome
            }
        )
        
        logger.info(f"Admin {current_user.email} viewed audit log {log_id}")
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving audit log {log_id} for admin {current_user.email}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error retrieving audit log"
        )

@router.get("/dashboard", response_model=AdminDashboardResponse)
def get_admin_dashboard(
    db: DbSession,
    request: Request,
    current_user: AdminUser
):
    """
    Get a consolidated dashboard of key system metrics for administrators.
    
    **Admin Access Required**
    
    This endpoint provides a comprehensive overview of system metrics including:
    - Total patient submissions and trial counts
    - Matches per trial with detailed breakdown
    - Overall matching system statistics
    - Audit and security statistics
    
    **Features:**
    - Aggregates data from multiple system components
    - Provides real-time metrics for monitoring
    - Includes HIPAA compliance statistics
    - Comprehensive trial and matching overview
    
    **Use Cases:**
    - Executive dashboard and reporting
    - System health monitoring
    - Compliance oversight
    - Performance analysis
    """
    try:
        dashboard_data = AdminService.get_dashboard_data(db)

        # Log admin access to the dashboard for audit compliance
        AuditLogger.log_event(
            db=db,
            event_type=AuditEventType.ADMIN_ACTION,
            action="Viewed admin dashboard",
            user=current_user,
            resource_type="dashboard",
            request=request,
            outcome=AuditOutcome.SUCCESS,
            event_data={
                "total_patients": dashboard_data.total_patients,
                "total_trials": len(dashboard_data.matches_per_trial),
                "total_active_trials": dashboard_data.total_active_trials,
                "total_matches": dashboard_data.matching_stats.total_matches,
                "total_audit_events": dashboard_data.audit_stats.total_events,
                "generated_at": dashboard_data.generated_at.isoformat()
            }
        )
        
        logger.info(f"Admin {current_user.email} accessed dashboard with {dashboard_data.total_patients} patients and {dashboard_data.total_active_trials} active trials")
        
        return dashboard_data
        
    except Exception as e:
        # Log the error
        AuditLogger.log_event(
            db=db,
            event_type=AuditEventType.SYSTEM_ERROR,
            action="Failed to retrieve admin dashboard",
            user=current_user,
            resource_type="dashboard",
            request=request,
            outcome=AuditOutcome.ERROR,
            error_message=str(e)
        )
        
        logger.error(f"Error retrieving admin dashboard for {current_user.email}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error retrieving dashboard data"
        )