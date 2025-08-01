from sqlalchemy.orm import Session
from fastapi import Request
from typing import Optional, Dict, Any, Union
import uuid
import logging
from datetime import datetime
import json

from app.models.audit_log import AuditLog
from app.models.user import User

logger = logging.getLogger(__name__)

class AuditEventType:
    """Standardized audit event types"""
    # Authentication events
    LOGIN = "LOGIN"
    LOGOUT = "LOGOUT"
    LOGIN_FAILED = "LOGIN_FAILED"
    TOKEN_REFRESH = "TOKEN_REFRESH"
    PASSWORD_RESET = "PASSWORD_RESET"
    TWO_FA_SETUP = "TWO_FA_SETUP"
    TWO_FA_VERIFY = "TWO_FA_VERIFY"
    
    # User management events
    USER_CREATE = "USER_CREATE"
    USER_UPDATE = "USER_UPDATE"
    USER_DELETE = "USER_DELETE"
    USER_ACTIVATE = "USER_ACTIVATE"
    USER_DEACTIVATE = "USER_DEACTIVATE"
    
    # Form management events
    FORM_CREATE = "FORM_CREATE"
    FORM_UPDATE = "FORM_UPDATE"
    FORM_DELETE = "FORM_DELETE"
    FORM_ACCESS = "FORM_ACCESS"  # Public form definition access
    FORM_VERSION_CREATE = "FORM_VERSION_CREATE"
    FORM_VERSION_UPDATE = "FORM_VERSION_UPDATE"
    FORM_VERSION_DELETE = "FORM_VERSION_DELETE"
    QUESTION_CREATE = "QUESTION_CREATE"
    QUESTION_UPDATE = "QUESTION_UPDATE"
    QUESTION_DELETE = "QUESTION_DELETE"
    FORM_QUESTION_ADD = "FORM_QUESTION_ADD"
    FORM_QUESTION_UPDATE = "FORM_QUESTION_UPDATE"
    FORM_QUESTION_REMOVE = "FORM_QUESTION_REMOVE"
    
    # Patient data events
    PATIENT_CREATE = "PATIENT_CREATE"
    PATIENT_ACCESS = "PATIENT_ACCESS"
    PATIENT_DATA_EXPORT = "PATIENT_DATA_EXPORT"
    INTAKE_SUBMIT = "INTAKE_SUBMIT"
    PHI_ACCESS = "PHI_ACCESS"
    
    # Trial management events
    TRIAL_CREATE = "TRIAL_CREATE"
    TRIAL_UPDATE = "TRIAL_UPDATE"
    TRIAL_DELETE = "TRIAL_DELETE"
    TRIAL_ACCESS = "TRIAL_ACCESS"
    TRIAL_RULE_CREATE = "TRIAL_RULE_CREATE"
    TRIAL_RULE_UPDATE = "TRIAL_RULE_UPDATE"
    TRIAL_RULE_DELETE = "TRIAL_RULE_DELETE"
    TRIAL_RULE_ACCESS = "TRIAL_RULE_ACCESS"
    TRIAL_RULE_BULK_CREATE = "TRIAL_RULE_BULK_CREATE"
    
    # Matching engine events
    MATCHING_TRIGGERED = "MATCHING_TRIGGERED"
    MATCH_CREATED = "MATCH_CREATED"
    MATCH_UPDATED = "MATCH_UPDATED"
    MATCH_STATUS_CHANGED = "MATCH_STATUS_CHANGED"
    
    # Sponsor data access events
    SPONSOR_MATCH_ACCESS = "SPONSOR_MATCH_ACCESS"
    SPONSOR_PATIENT_DATA_ACCESS = "SPONSOR_PATIENT_DATA_ACCESS"
    SPONSOR_DATA_EXPORT = "SPONSOR_DATA_EXPORT"
    DEIDENTIFIED_DATA_ACCESS = "DEIDENTIFIED_DATA_ACCESS"
    SPONSOR_DASHBOARD_ACCESS = "SPONSOR_DASHBOARD_ACCESS"
    SPONSOR_CANDIDATE_PROFILE_ACCESS = "SPONSOR_CANDIDATE_PROFILE_ACCESS"
    SPONSOR_CSV_EXPORT = "SPONSOR_CSV_EXPORT"
    SPONSOR_CSV_DOWNLOAD = "SPONSOR_CSV_DOWNLOAD"
    SPONSOR_CONSENT_DOWNLOAD = "SPONSOR_CONSENT_DOWNLOAD"
    
    # Administrative events
    ADMIN_ACTION = "ADMIN_ACTION"
    
    # System events
    SYSTEM_ERROR = "SYSTEM_ERROR"
    SECURITY_VIOLATION = "SECURITY_VIOLATION"
    DATA_BREACH_ATTEMPT = "DATA_BREACH_ATTEMPT"

class AuditOutcome:
    """Standardized audit outcome values"""
    SUCCESS = "SUCCESS"
    FAILURE = "FAILURE"
    ERROR = "ERROR"
    UNAUTHORIZED = "UNAUTHORIZED"
    FORBIDDEN = "FORBIDDEN"

class AuditLogger:
    """Centralized audit logging service for HIPAA compliance and security monitoring"""
    
    @staticmethod
    def log_event(
        db: Session,
        event_type: str,
        action: str,
        user_id: Optional[uuid.UUID] = None,
        user: Optional[User] = None,
        resource_type: Optional[str] = None,
        resource_id: Optional[uuid.UUID] = None,
        event_data: Optional[Dict[str, Any]] = None,
        request: Optional[Request] = None,
        outcome: str = AuditOutcome.SUCCESS,
        error_message: Optional[str] = None,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
        session_id: Optional[str] = None,
        request_id: Optional[str] = None
    ) -> AuditLog:
        """
        Log an audit event to the database.
        
        Args:
            db: Database session
            event_type: Type of event (use AuditEventType constants)
            action: Detailed description of the action
            user_id: ID of the user performing the action
            user: User object (alternative to user_id)
            resource_type: Type of resource affected (form, patient, trial, etc.)
            resource_id: ID of the affected resource
            event_data: Additional context data
            request: FastAPI request object for extracting client info
            outcome: Result of the action (SUCCESS, FAILURE, ERROR, etc.)
            error_message: Error details if outcome is not SUCCESS
            ip_address: Client IP address
            user_agent: Client user agent
            session_id: User session identifier
            request_id: Request tracking identifier
            
        Returns:
            Created AuditLog instance
        """
        try:
            # Extract user info
            if user and not user_id:
                user_id = user.id
            
            # Extract request info if available
            if request:
                if not ip_address:
                    ip_address = AuditLogger._get_client_ip(request)
                if not user_agent:
                    user_agent = request.headers.get("user-agent")
                if not request_id:
                    request_id = request.headers.get("x-request-id") or str(uuid.uuid4())
            
            # Sanitize event data (remove sensitive information)
            safe_event_data = AuditLogger._sanitize_event_data(event_data) if event_data else None
            
            # Create audit log entry
            audit_log = AuditLog(
                user_id=user_id,
                event_type=event_type,
                resource_type=resource_type,
                resource_id=resource_id,
                action=action,
                event_data=safe_event_data,
                ip_address=ip_address,
                user_agent=user_agent,
                request_id=request_id,
                session_id=session_id,
                outcome=outcome,
                error_message=error_message
            )
            
            db.add(audit_log)
            db.commit()
            
            # Log to application logger as well
            log_level = logging.WARNING if outcome != AuditOutcome.SUCCESS else logging.INFO
            logger.log(
                log_level,
                f"AUDIT: {event_type} - {action} - User: {user_id} - Outcome: {outcome} - Resource: {resource_type}:{resource_id}"
            )
            
            return audit_log
            
        except Exception as e:
            # Ensure audit logging failures don't break the main application
            logger.error(f"Failed to log audit event: {str(e)}")
            db.rollback()
            
            # Create a minimal audit log for the failure
            try:
                error_audit = AuditLog(
                    user_id=user_id,
                    event_type=AuditEventType.SYSTEM_ERROR,
                    action="Audit logging failure",
                    outcome=AuditOutcome.ERROR,
                    error_message=f"Failed to log event '{event_type}': {str(e)}"
                )
                db.add(error_audit)
                db.commit()
                return error_audit
            except:
                # If even the error logging fails, just log to application logger
                logger.critical(f"Critical: Unable to log audit events to database: {str(e)}")
                return None
    
    @staticmethod
    def log_authentication_event(
        db: Session,
        event_type: str,
        user: Optional[User] = None,
        user_email: Optional[str] = None,
        request: Optional[Request] = None,
        outcome: str = AuditOutcome.SUCCESS,
        error_message: Optional[str] = None,
        additional_data: Optional[Dict[str, Any]] = None
    ) -> AuditLog:
        """Log authentication-related events"""
        action_map = {
            AuditEventType.LOGIN: "User login",
            AuditEventType.LOGOUT: "User logout", 
            AuditEventType.LOGIN_FAILED: "Failed login attempt",
            AuditEventType.TOKEN_REFRESH: "Token refresh",
            AuditEventType.PASSWORD_RESET: "Password reset",
            AuditEventType.TWO_FA_SETUP: "Two-factor authentication setup",
            AuditEventType.TWO_FA_VERIFY: "Two-factor authentication verification"
        }
        
        event_data = {
            "user_email": user_email or (user.email if user else None),
            "user_role": user.role.value if user else None,
            **(additional_data or {})
        }
        
        return AuditLogger.log_event(
            db=db,
            event_type=event_type,
            action=action_map.get(event_type, event_type),
            user=user,
            resource_type="authentication",
            event_data=event_data,
            request=request,
            outcome=outcome,
            error_message=error_message
        )
    
    @staticmethod
    def log_resource_event(
        db: Session,
        event_type: str,
        resource_type: str,
        resource_id: Optional[uuid.UUID],
        user: User,
        request: Optional[Request] = None,
        outcome: str = AuditOutcome.SUCCESS,
        error_message: Optional[str] = None,
        additional_data: Optional[Dict[str, Any]] = None
    ) -> AuditLog:
        """Log resource management events (create, update, delete)"""
        action_map = {
            "CREATE": f"Created {resource_type}",
            "UPDATE": f"Updated {resource_type}",
            "DELETE": f"Deleted {resource_type}",
            "ACCESS": f"Accessed {resource_type}",
        }
        
        # Extract action from event_type (e.g., FORM_CREATE -> CREATE)
        action_type = event_type.split('_')[-1] if '_' in event_type else event_type
        action = action_map.get(action_type, f"{action_type} {resource_type}")
        
        event_data = {
            "user_role": user.role.value,
            "resource_name": additional_data.get("resource_name") if additional_data else None,
            **(additional_data or {})
        }
        
        return AuditLogger.log_event(
            db=db,
            event_type=event_type,
            action=action,
            user=user,
            resource_type=resource_type,
            resource_id=resource_id,
            event_data=event_data,
            request=request,
            outcome=outcome,
            error_message=error_message
        )
    
    @staticmethod
    def log_phi_access(
        db: Session,
        user: User,
        patient_id: Optional[uuid.UUID] = None,
        access_type: str = "VIEW",
        request: Optional[Request] = None,
        additional_data: Optional[Dict[str, Any]] = None
    ) -> AuditLog:
        """Log PHI (Personal Health Information) access for HIPAA compliance"""
        action = f"PHI {access_type.lower()}"
        if patient_id:
            action += f" for patient {patient_id}"
        
        event_data = {
            "access_type": access_type,
            "user_role": user.role.value,
            "hipaa_compliance": True,
            **(additional_data or {})
        }
        
        return AuditLogger.log_event(
            db=db,
            event_type=AuditEventType.PHI_ACCESS,
            action=action,
            user=user,
            resource_type="patient_phi",
            resource_id=patient_id,
            event_data=event_data,
            request=request
        )
    
    @staticmethod
    def _get_client_ip(request: Request) -> Optional[str]:
        """Extract client IP address from request"""
        # Check for forwarded headers first (for reverse proxy scenarios)
        forwarded_for = request.headers.get("x-forwarded-for")
        if forwarded_for:
            return forwarded_for.split(",")[0].strip()
        
        real_ip = request.headers.get("x-real-ip")
        if real_ip:
            return real_ip
        
        # Fallback to direct client IP
        if hasattr(request, "client") and request.client:
            return request.client.host
        
        return None
    
    @staticmethod
    def _sanitize_event_data(data: Dict[str, Any]) -> Dict[str, Any]:
      
        if not data:
            return data
        
        # List of sensitive keys to exclude (exact matches only)
        sensitive_keys = {
            # Authentication & Security
            "password", "password_hash", "hashed_password", 
            "secret", "secret_key", "private_key", "api_key",
            "token", "access_token", "refresh_token", "auth_token", 
            "session_token", "csrf_token", "jwt_token",
            # PHI & Encryption
            "encrypted_answer", "encrypted_phi", "encrypted_data",
            "encryption_key", "decryption_key",
            # Generic sensitive
            "key", "credential", "credentials"
        }
        
        sanitized = {}
        for key, value in data.items():
            if key.lower() in sensitive_keys:
                sanitized[key] = "[REDACTED]"
            elif isinstance(value, dict):
                sanitized[key] = AuditLogger._sanitize_event_data(value)
            elif isinstance(value, list) and value and isinstance(value[0], dict):
                sanitized[key] = [AuditLogger._sanitize_event_data(item) for item in value]
            else:
                # Convert to string and truncate if too long
                str_value = str(value)
                sanitized[key] = str_value[:1000] + "..." if len(str_value) > 1000 else str_value
        
        return sanitized 