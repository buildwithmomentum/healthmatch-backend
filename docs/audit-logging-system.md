# Audit Logging System Documentation

**Sylva Health Backend - Audit Logging System**  
**Version:** 1.0  
**Status:** ✅ Implemented and Active  
**HIPAA Compliance:** ✅ Full Compliance Ready

## Table of Contents

1. [Overview](#overview)
2. [Database Schema](#database-schema)
3. [Audit Service Architecture](#audit-service-architecture)
4. [Event Types and Categories](#event-types-and-categories)
5. [Integration Points](#integration-points)
6. [HIPAA Compliance Features](#hipaa-compliance-features)
7. [Querying and Monitoring](#querying-and-monitoring)
8. [Security and Privacy](#security-and-privacy)
9. [Implementation Examples](#implementation-examples)
10. [Best Practices](#best-practices)

---

## Overview

The Sylva Health Audit Logging System provides **enterprise-grade audit capabilities** designed for HIPAA compliance and comprehensive security monitoring. The system automatically tracks all significant user actions, system events, and data access operations with detailed context and outcome tracking.

### Key Features

- **🔒 HIPAA Compliant**: Comprehensive PHI access logging and audit trails
- **🎯 Event-Driven**: Automatic tracking of all system interactions
- **📊 Structured Data**: JSONB storage for flexible event data with sanitization
- **🌐 Network Context**: IP address, user agent, and session tracking
- **⚡ Performance Optimized**: Async logging with minimal performance impact
- **🛡️ Security-First**: Data sanitization and secure error handling

### System Integration

The audit logging system is **automatically integrated** into:
- **Authentication**: Login/logout attempts, password changes, 2FA events
- **Patient Data**: PHI access, form submissions, data creation
- **Administrative Actions**: User management, system configuration changes
- **Trial Management**: Trial operations and rule modifications
- **Error Tracking**: System errors, security violations, unauthorized access

---

## Database Schema

### AuditLog Table Structure

```sql
CREATE TABLE audit_log (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID REFERENCES users(id),                    -- User performing action
    event_type VARCHAR NOT NULL,                          -- LOGIN, LOGOUT, PHI_ACCESS, etc.
    resource_type VARCHAR,                                -- patient, trial, form, user
    resource_id UUID,                                     -- ID of affected resource
    action VARCHAR NOT NULL,                              -- create, read, update, delete, access
    event_data JSONB,                                     -- Structured event context (sanitized)
    ip_address INET,                                      -- Client IP address
    user_agent TEXT,                                      -- Client user agent
    request_id VARCHAR,                                   -- Request correlation ID
    session_id VARCHAR,                                   -- Session identifier
    outcome VARCHAR NOT NULL,                             -- SUCCESS, FAILURE, ERROR, UNAUTHORIZED
    error_message TEXT,                                   -- Error details for failed operations
    created_at TIMESTAMPTZ DEFAULT NOW() NOT NULL        -- Event timestamp
);
```

### Field Descriptions

| Field | Type | Description | Example |
|-------|------|-------------|---------|
| `id` | UUID | Unique audit log entry identifier | `550e8400-e29b-41d4-a716-446655440000` |
| `user_id` | UUID | User performing the action (null for anonymous) | `123e4567-e89b-12d3-a456-426614174000` |
| `event_type` | VARCHAR | Standardized event category | `LOGIN`, `PHI_ACCESS`, `TRIAL_CREATE` |
| `resource_type` | VARCHAR | Type of resource affected | `patient`, `trial`, `form`, `user` |
| `resource_id` | UUID | ID of the affected resource | `789e0123-e45b-67c8-d901-234567890123` |
| `action` | VARCHAR | Action performed | `create`, `read`, `update`, `delete`, `access` |
| `event_data` | JSONB | Structured context data (sanitized) | `{"form_version": "sylva_intake_v1", "question_count": 24}` |
| `ip_address` | INET | Client IP address | `192.168.1.100`, `2001:db8::1` |
| `user_agent` | TEXT | Client browser/application | `Mozilla/5.0 (Windows NT 10.0; Win64; x64)...` |
| `request_id` | VARCHAR | Request correlation ID | `req_abc123def456` |
| `session_id` | VARCHAR | Session identifier | `sess_xyz789abc123` |
| `outcome` | VARCHAR | Operation result | `SUCCESS`, `FAILURE`, `ERROR`, `UNAUTHORIZED` |
| `error_message` | TEXT | Error details for failures | `Invalid credentials provided` |
| `created_at` | TIMESTAMPTZ | Event timestamp | `2024-01-15 14:30:22.123456+00` |

---

## Audit Service Architecture

### Core Components

#### 1. AuditEventType Class
Defines standardized event types for consistent logging:

```python
class AuditEventType:
    # Authentication Events
    LOGIN = "LOGIN"
    LOGOUT = "LOGOUT"
    LOGIN_FAILED = "LOGIN_FAILED"
    PASSWORD_RESET = "PASSWORD_RESET"
    TWO_FA_ENABLED = "TWO_FA_ENABLED"
    
    # Patient Data Events
    PATIENT_CREATE = "PATIENT_CREATE"
    PATIENT_PHI_ACCESS = "PATIENT_PHI_ACCESS"
    FORM_SUBMIT = "FORM_SUBMIT"
    
    # Trial Management Events
    TRIAL_CREATE = "TRIAL_CREATE"
    TRIAL_UPDATE = "TRIAL_UPDATE"
    TRIAL_DELETE = "TRIAL_DELETE"
    TRIAL_RULE_CREATE = "TRIAL_RULE_CREATE"
    
    # Administrative Events
    USER_CREATE = "USER_CREATE"
    USER_UPDATE = "USER_UPDATE"
    ADMIN_ACTION = "ADMIN_ACTION"
    
    # System Events
    SYSTEM_ERROR = "SYSTEM_ERROR"
    SECURITY_VIOLATION = "SECURITY_VIOLATION"
```

#### 2. AuditOutcome Enum
Standardized outcome tracking:

```python
class AuditOutcome(str, Enum):
    SUCCESS = "SUCCESS"           # Operation completed successfully
    FAILURE = "FAILURE"           # Operation failed (user error)
    ERROR = "ERROR"               # System error occurred
    UNAUTHORIZED = "UNAUTHORIZED" # Access denied
```

#### 3. AuditLogger Class
Central logging service with specialized methods:

```python
class AuditLogger:
    async def log_event(...)           # Generic event logging
    async def log_authentication(...)  # Authentication events
    async def log_phi_access(...)      # PHI access events
    async def log_admin_action(...)    # Administrative actions
    async def log_error(...)           # Error events
```

### Data Sanitization

The audit system **automatically sanitizes** sensitive data:

- **Passwords**: Completely removed from logs
- **Tokens**: Masked with `***REDACTED***`
- **PHI**: Patient identifiers replaced with anonymized references
- **Sensitive Fields**: Configurable list of fields to exclude/mask

---

## Event Types and Categories

### Authentication Events

| Event Type | Description | Triggers |
|------------|-------------|----------|
| `LOGIN` | Successful user authentication | `/auth/token`, `/auth/login` |
| `LOGOUT` | User session termination | `/auth/logout` |
| `LOGIN_FAILED` | Failed authentication attempt | Invalid credentials |
| `PASSWORD_RESET` | Password change operation | `/auth/reset-password` |
| `TWO_FA_ENABLED` | 2FA activation/deactivation | `/auth/2fa` endpoints |

### Patient Data Events

| Event Type | Description | Triggers | HIPAA Relevance |
|------------|-------------|----------|-----------------|
| `PATIENT_CREATE` | New patient record creation | `/api/intake` | ✅ PHI Creation |
| `PATIENT_PHI_ACCESS` | PHI data access | Admin patient views | ✅ PHI Access |
| `FORM_SUBMIT` | Form submission | Patient intake | ✅ PHI Collection |

### Trial Management Events

| Event Type | Description | Triggers |
|------------|-------------|----------|
| `TRIAL_CREATE` | New trial creation | `/api/trials` |
| `TRIAL_UPDATE` | Trial modification | `PUT /api/trials/{id}` |
| `TRIAL_RULE_CREATE` | Trial rule creation | `/api/trials/{id}/rules` |

### Administrative Events

| Event Type | Description | Triggers |
|------------|-------------|----------|
| `USER_CREATE` | New user creation | `/auth/register` |
| `ADMIN_ACTION` | Administrative operation | Admin-only endpoints |
| `SYSTEM_ERROR` | System-level errors | Exception handlers |

---

## Integration Points

### Automatic Integration

The audit logging is **automatically integrated** into these system components:

#### 1. Authentication Router (`app/features/auth/router.py`)
```python
# Login Success
await audit_logger.log_authentication(
    user_id=user.id,
    event_type=AuditEventType.LOGIN,
    outcome=AuditOutcome.SUCCESS,
    ip_address=request.client.host,
    user_agent=request.headers.get("user-agent"),
    event_data={"email": user.email, "role": user.role}
)

# Login Failure
await audit_logger.log_authentication(
    event_type=AuditEventType.LOGIN_FAILED,
    outcome=AuditOutcome.FAILURE,
    error_message="Invalid credentials",
    event_data={"attempted_email": form_data.username}
)
```

#### 2. Intake Router (`app/features/intake/router.py`)
```python
# Patient Creation
await audit_logger.log_event(
    event_type=AuditEventType.PATIENT_CREATE,
    resource_type="patient",
    resource_id=patient.id,
    action="create",
    outcome=AuditOutcome.SUCCESS,
    event_data={
        "form_version_id": str(request.form_version_id),
        "question_count": len(request.responses)
    }
)

# PHI Access
await audit_logger.log_phi_access(
    user_id=current_user.id,
    patient_id=patient_id,
    access_type="admin_view",
    outcome=AuditOutcome.SUCCESS
)
```


## Conclusion

The Sylva Health Audit Logging System provides **comprehensive, HIPAA-compliant audit capabilities** that automatically track all system interactions with detailed context and security monitoring. The system is designed for:

- **Zero-configuration**: Automatic integration with existing endpoints
- **High performance**: Async logging with minimal overhead
- **Maximum security**: Data sanitization and secure error handling
- **Full compliance**: HIPAA audit trail requirements
- **Operational visibility**: Rich querying and monitoring capabilities

The audit system is now **fully operational** and will provide the audit trail necessary for HIPAA compliance, security monitoring, and operational excellence in the Sylva Health platform. 