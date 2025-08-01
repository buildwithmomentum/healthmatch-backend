# Admin API Documentation

**Sylva Health Oliver Backend - Admin API**  
**Version:** 1.0  
**Status:** ✅ Active  
**Admin Access Required:** All endpoints require admin authentication

## Table of Contents

1. [Overview](#overview)
2. [Authentication](#authentication)
3. [Endpoints](#endpoints)
   - [1. Get Audit Logs](#1-get-audit-logs)
   - [2. Get Specific Audit Log](#2-get-specific-audit-log)
   - [3. Get Audit Log Statistics](#3-get-audit-log-statistics)
   - [4. Get Admin Dashboard](#4-get-admin-dashboard)
4. [Related Admin Endpoints](#related-admin-endpoints)
5. [Data Models](#data-models)
6. [Error Handling](#error-handling)
7. [Usage Examples](#usage-examples)
8. [Security & Compliance](#security--compliance)

---

## Overview

The Admin API provides administrative access to system audit logs, compliance monitoring, dashboard metrics, and security analysis capabilities. These endpoints are designed for HIPAA compliance, security monitoring, and operational oversight.

### Key Features

- **🔒 Admin-Only Access**: All endpoints require valid admin authentication
- **📊 Comprehensive Audit Trail**: Access to complete system audit logs
- **🎛️ Unified Dashboard**: Single endpoint for all key system metrics
- **🔍 Advanced Filtering**: Multiple filter options for compliance reporting
- **📈 Statistical Analytics**: Dashboard metrics and activity insights
- **🛡️ Meta-Auditing**: All admin actions are automatically logged
- **⚡ Performance Optimized**: Paginated results with efficient database queries

### Base URL
```
http://localhost:8000/api/admin
```

---

## Authentication

All admin endpoints require admin-level authentication via JWT Bearer token.

### Headers Required
```http
Authorization: Bearer <your_jwt_token>
Content-Type: application/json
```

### Getting Admin Access Token
```bash
# Login with admin credentials
curl -X POST "http://localhost:8000/api/auth/token" \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "username=admin@example.com&password=your_password"
```

**Response:**
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer"
}
```

---

## Endpoints

### 1. Get Audit Logs

**Endpoint:** `GET /api/admin/audit-logs`  
**Description:** Get paginated audit logs with optional filtering  
**Admin Required:** ✅

#### Query Parameters

| Parameter | Type | Required | Default | Description |
|-----------|------|----------|---------|-------------|
| `skip` | integer | No | 0 | Number of records to skip for pagination |
| `limit` | integer | No | 50 | Maximum records to return (max 100) |
| `event_type` | string | No | - | Filter by event type |
| `outcome` | string | No | - | Filter by outcome (SUCCESS, FAILURE, ERROR, UNAUTHORIZED, FORBIDDEN) |
| `user_email` | string | No | - | Filter by user email (partial match) |
| `resource_type` | string | No | - | Filter by resource type |
| `start_date` | string | No | - | Start date filter (ISO format) |
| `end_date` | string | No | - | End date filter (ISO format) |
| `ip_address` | string | No | - | Filter by IP address |

#### Example Request
```bash
curl -X GET "http://localhost:8000/api/admin/audit-logs?limit=10&event_type=LOGIN&outcome=SUCCESS" \
  -H "Authorization: Bearer {{access_token}}"
```

#### Example Response
```json
{
  "logs": [
    {
      "id": "5186bdfa-7acd-4c5c-86b9-e3a414dbf995",
      "user_id": "9433a44e-1b4b-4881-828d-d50e15c8c7da",
      "event_type": "LOGIN",
      "resource_type": "authentication",
      "resource_id": null,
      "action": "User login",
      "event_data": {
        "user_role": "admin",
        "user_email": "admin@example.com",
        "login_method": "oauth2_token"
      },
      "ip_address": "127.0.0.1",
      "user_agent": "curl/8.10.1",
      "request_id": "ae302bab-5081-464d-a6c4-cfcf979ea6b5",
      "session_id": null,
      "outcome": "SUCCESS",
      "error_message": null,
      "created_at": "2025-07-11T12:47:34.025531+05:00",
      "user_email": "admin@example.com",
      "user_role": "admin"
    }
  ],
  "total_count": 145,
  "page": 1,
  "per_page": 10,
  "total_pages": 15,
  "has_next": true,
  "has_prev": false
}
```

---

### 2. Get Specific Audit Log

**Endpoint:** `GET /api/admin/audit-logs/{log_id}`  
**Description:** Get detailed information about a specific audit log entry  
**Admin Required:** ✅

#### Path Parameters

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `log_id` | UUID | Yes | Unique identifier of the audit log entry |

#### Example Request
```bash
curl -X GET "http://localhost:8000/api/admin/audit-logs/5186bdfa-7acd-4c5c-86b9-e3a414dbf995" \
  -H "Authorization: Bearer {{access_token}}"
```

#### Example Response
```json
{
  "id": "5186bdfa-7acd-4c5c-86b9-e3a414dbf995",
  "user_id": "9433a44e-1b4b-4881-828d-d50e15c8c7da",
  "event_type": "LOGIN",
  "resource_type": "authentication",
  "resource_id": null,
  "action": "User login",
  "event_data": {
    "user_role": "admin",
    "user_email": "admin@example.com",
    "login_method": "oauth2_token"
  },
  "ip_address": "127.0.0.1",
  "user_agent": "curl/8.10.1",
  "request_id": "ae302bab-5081-464d-a6c4-cfcf979ea6b5",
  "session_id": null,
  "outcome": "SUCCESS",
  "error_message": null,
  "created_at": "2025-07-11T12:47:34.025531+05:00",
  "user_email": "admin@example.com",
  "user_role": "admin"
}
```

---

### 3. Get Audit Log Statistics

**Endpoint:** `GET /api/admin/audit-logs/stats`  
**Description:** Get statistical overview of audit logs for monitoring dashboard  
**Admin Required:** ✅

#### Example Request
```bash
curl -X GET "http://localhost:8000/api/admin/audit-logs/stats" \
  -H "Authorization: Bearer {{access_token}}"
```

#### Example Response
```json
{
  "total_events": 247,
  "events_by_type": {
    "LOGIN": 45,
    "LOGIN_FAILED": 12,
    "LOGOUT": 38,
    "PATIENT_CREATE": 15,
    "PHI_ACCESS": 23,
    "ADMIN_ACTION": 8,
    "INTAKE_SUBMIT": 15,
    "SYSTEM_ERROR": 3
  },
  "events_by_outcome": {
    "SUCCESS": 210,
    "FAILURE": 15,
    "ERROR": 3,
    "UNAUTHORIZED": 8
  },
  "recent_activity_count": 45,
  "unique_users_count": 12,
  "phi_access_count": 23,
  "failed_login_attempts": 12
}
```

---

### 4. Get Admin Dashboard

**Endpoint:** `GET /api/admin/dashboard`  
**Description:** Get consolidated dashboard of key system metrics for administrators  
**Admin Required:** ✅

#### Example Request
```bash
curl -X GET "http://localhost:8000/api/admin/dashboard" \
  -H "Authorization: Bearer {{access_token}}"
```

#### Example Response
```json
{
  "total_patients": 156,
  "total_active_trials": 8,
  "total_inactive_trials": 3,
  "matches_per_trial": [
    {
      "trial_id": "a1b2c3d4-e5f6-7890-1234-567890abcdef",
      "trial_name": "Diabetes Study Phase 2",
      "match_count": 23
    },
    {
      "trial_id": "b2c3d4e5-f6g7-8901-2345-67890abcdef1",
      "trial_name": "Heart Disease Prevention",
      "match_count": 18
    }
  ],
  "matching_stats": {
    "total_matches": 89,
    "pending_matches": 45,
    "approved_matches": 25,
    "rejected_matches": 12,
    "contacted_matches": 7,
    "average_match_score": 78.5,
    "total_patients_matched": 67,
    "total_active_trials": 8
  },
  "audit_stats": {
    "total_events": 1247,
    "events_by_type": {
      "LOGIN": 245,
      "PHI_ACCESS": 123,
      "PATIENT_CREATE": 89,
      "TRIAL_CREATE": 15
    },
    "events_by_outcome": {
      "SUCCESS": 1150,
      "FAILURE": 67,
      "ERROR": 15,
      "UNAUTHORIZED": 15
    },
    "recent_activity_count": 87,
    "unique_users_count": 23,
    "phi_access_count": 123,
    "failed_login_attempts": 8
  }
}
```

---

## Related Admin Endpoints

The admin API (`/api/admin/*`) is part of a comprehensive admin system. Administrators also have access to endpoints across other API modules for complete system management. Below are all admin-accessible endpoints organized by functional area:

### 📋 Patient Data Management (Patient API)
**Base Path:** `/api/patients`

| Endpoint | Method | Description | Documentation |
|----------|--------|-------------|---------------|
| `/api/patients/admin` | GET | Get all patients with PHI data (paginated) | [Patient API Docs](patient-api.md#get-all-patients-admin) |
| `/api/admin/patient/{patient_id}/responses` | GET | Get complete patient responses including PHI | [Intake API Docs](intake-api.md#get-patient-responses) |

**Admin Features:**
- ✅ Access to complete un-anonymized patient data
- ✅ View all form responses and PHI information
- ✅ Pagination and filtering capabilities
- ✅ Full audit logging of all data access

### 🧪 Trial Management (Trial API)
**Base Path:** `/api/trials`

| Endpoint | Method | Description | Documentation |
|----------|--------|-------------|---------------|
| `/trials` | GET/POST | View all trials and create new trials | [Trial Management Docs](trial-management-api.md#trial-endpoints) |
| `/trials/{trial_id}` | GET/PUT/DELETE | Manage specific trial | [Trial Management Docs](trial-management-api.md#trial-details) |
| `/trials/{trial_id}/rules` | GET/POST | Manage trial rules | [Trial Management Docs](trial-management-api.md#trial-rules) |
| `/trials/{trial_id}/rules/bulk` | POST | Bulk create rules (up to 50) | [Trial Management Docs](trial-management-api.md#bulk-rules) |
| `/trials/rules/{rule_id}` | GET/PUT/DELETE | Manage specific rule | [Trial Management Docs](trial-management-api.md#rule-management) |
| `/trials/meta/operators` | GET | Get available operators | [Trial Management Docs](trial-management-api.md#metadata) |
| `/trials/meta/rule-types` | GET | Get available rule types | [Trial Management Docs](trial-management-api.md#metadata) |

**Admin Features:**
- ✅ Full access to all trials regardless of sponsor
- ✅ Create, read, update, delete operations
- ✅ Bulk operations for efficiency
- ✅ Complete rule management capabilities

### 🎯 Matching Engine (Matching API)
**Base Path:** `/api/matching`

| Endpoint | Method | Description | Documentation |
|----------|--------|-------------|---------------|
| `/matching/trigger` | POST | Manually trigger matching for patients | [Matching API Docs](matching-api.md#trigger-matching) |
| `/matching/matches` | GET | View all matches with filtering | [Matching API Docs](matching-api.md#list-matches) |
| `/matching/matches/{match_id}` | GET | Get detailed match information | [Matching API Docs](matching-api.md#match-details) |
| `/matching/matches/{match_id}/status` | PUT | Update match status and add notes | [Matching API Docs](matching-api.md#update-status) |
| `/matching/statistics` | GET | Get comprehensive matching statistics | [Matching API Docs](matching-api.md#statistics) |
| `/matching/trials/{trial_id}/matches` | GET | Get matches for specific trial | [Matching API Docs](matching-api.md#trial-matches) |

**Admin Features:**
- ✅ Manual matching triggers for testing and troubleshooting
- ✅ Complete match review and status management
- ✅ Access to detailed matching algorithms and scores
- ✅ System-wide matching statistics and performance metrics

### 📋 Form Management (Forms API)
**Base Path:** `/api/forms`

| Endpoint | Method | Description | Documentation |
|----------|--------|-------------|---------------|
| `/forms` | GET/POST | Manage forms library | [Form Management Docs](form-management-api.md#form-endpoints) |
| `/forms/{form_id}` | GET/PUT/DELETE | Manage specific form | [Form Management Docs](form-management-api.md#form-details) |
| `/forms/{form_id}/versions` | GET/POST | Manage form versions | [Form Management Docs](form-management-api.md#form-versions) |
| `/forms/questions` | GET/POST | Manage form questions library | [Form Management Docs](form-management-api.md#question-endpoints) |
| `/forms/questions/{question_id}` | GET/PUT/DELETE | Manage specific question | [Form Management Docs](form-management-api.md#question-details) |
| `/forms/form-versions/{version_id}` | GET/PUT | Manage form version details | [Form Management Docs](form-management-api.md#version-details) |

**Admin Features:**
- ✅ Complete form lifecycle management
- ✅ Question library management and reuse
- ✅ Form versioning and deployment control
- ✅ Dynamic form structure modification

#### 📋 Question Library Management

| Endpoint | Method | Description | Documentation |
|----------|--------|-------------|---------------|
| `/forms/questions` | GET | List all questions in library | [Form Management Docs](form-management-api.md#list-questions) |
| `/forms/questions` | POST | Create new reusable question | [Form Management Docs](form-management-api.md#create-question) |
| `/forms/questions/{question_id}` | GET | Get specific question details | [Form Management Docs](form-management-api.md#get-question-details) |
| `/forms/questions/{question_id}` | PUT | Update existing question | [Form Management Docs](form-management-api.md#update-question) |
| `/forms/questions/{question_id}` | DELETE | Delete question from library | [Form Management Docs](form-management-api.md#delete-question) |

**Question Library Features:**
- ✅ Centralized repository for reusable questions across multiple forms
- ✅ Multiple question types support (text, single-choice, multi-choice, number, date, email, phone, etc.)
- ✅ Question hints for section headers and validation messages
- ✅ PHI-compliant question management with automatic data classification
- ✅ Version control for question modifications with audit trails

### 📄 Consent Management (Consent API)
**Base Path:** `/consent`

| Endpoint | Method | Description | Documentation |
|----------|--------|-------------|---------------|
| `/consent/consent/patient/{patient_id}` | GET | Get patient consent status with enhanced error handling | [Consent API Docs](consent-api.md#consent-status) |
| `/consent/templates` | GET | List Dropbox Sign templates | [Consent API Docs](consent-api.md#template-management) |
| `/consent/templates/{template_id}` | GET/DELETE | Manage specific template | [Consent API Docs](consent-api.md#template-details) |
| `/consent/templates/{template_id}/files` | GET | Download template files | [Consent API Docs](consent-api.md#template-files) |

**Admin Features:**
- ✅ **Enhanced Consent Monitoring**: Complete status tracking with detailed metadata
- ✅ **Robust Error Handling**: Specific error codes (400/404) instead of generic 500 errors
- ✅ **Patient Validation**: Distinguishes between non-existent patients and missing consent requests
- ✅ **Comprehensive Response Data**: Full consent request details including template and webhook history
- ✅ **Dropbox Sign Integration**: Complete template management and document verification
- ✅ **Automatic Workflow Integration**: Seamless integration with patient-trial matching system

**Typical Admin Workflows:**
1. **Patient Management**: View patients (`/api/patients/admin`) → Review responses (`/api/admin/patient/{id}/responses`) → Check consent (`/consent/consent/patient/{id}`)

2. **Trial Setup**: Create trial (`/trials`) → Add rules (`/trials/{id}/rules/bulk`) → Trigger matching (`/api/matching/trigger`)

3. **System Monitoring**: Check dashboard (`/api/admin/dashboard`) → Review audit logs (`/api/admin/audit-logs`) → Monitor matching (`/api/matching/statistics`)

4. **Form Management**: Create questions (`/forms/questions`) → Build forms (`/forms`) → Deploy versions (`/forms/{id}/versions`) → Monitor submissions (`/api/patients/admin`)

5. **Compliance Auditing**: Review audit logs (`/api/admin/audit-logs`) → Check PHI access (`/api/admin/audit-logs?event_type=PHI_ACCESS`) → Generate reports (`/api/admin/audit-logs/stats`)

---

## Data Models

### AuditLogResponse

| Field | Type | Description |
|-------|------|-------------|
| `id` | UUID | Unique identifier for the audit log entry |
| `user_id` | UUID \| null | ID of the user who performed the action |
| `event_type` | string | Type of event (LOGIN, PATIENT_CREATE, etc.) |
| `resource_type` | string \| null | Type of resource affected |
| `resource_id` | UUID \| null | ID of the affected resource |
| `action` | string | Description of the action performed |
| `event_data` | object \| null | Additional context data (sanitized) |
| `ip_address` | string \| null | Client IP address |
| `user_agent` | string \| null | Client user agent string |
| `request_id` | string \| null | Unique request identifier |
| `session_id` | string \| null | Session identifier |
| `outcome` | string | Result of the action (SUCCESS, FAILURE, ERROR, UNAUTHORIZED, FORBIDDEN) |
| `error_message` | string \| null | Error details for failed operations |
| `created_at` | datetime | Timestamp when the event occurred |
| `user_email` | string \| null | Email of the user (computed field) |
| `user_role` | string \| null | Role of the user (computed field) |

### AuditLogListResponse

| Field | Type | Description |
|-------|------|-------------|
| `logs` | AuditLogResponse[] | Array of audit log entries |
| `total_count` | integer | Total number of matching records |
| `page` | integer | Current page number |
| `per_page` | integer | Number of records per page |
| `total_pages` | integer | Total number of pages |
| `has_next` | boolean | Whether there are more pages |
| `has_prev` | boolean | Whether there are previous pages |

### AuditLogStatsResponse

| Field | Type | Description |
|-------|------|-------------|
| `total_events` | integer | Total number of audit events |
| `events_by_type` | object | Count of events by type |
| `events_by_outcome` | object | Count of events by outcome |
| `recent_activity_count` | integer | Events in the last 24 hours |
| `unique_users_count` | integer | Number of unique users with audit entries |
| `phi_access_count` | integer | Number of PHI access events |
| `failed_login_attempts` | integer | Number of failed login attempts |

### TrialMatchStats

| Field | Type | Description |
|-------|------|-------------|
| `trial_id` | UUID | Unique identifier for the trial |
| `trial_name` | string | Name of the trial |
| `match_count` | integer | Number of matches for this trial |

### AdminDashboardResponse

| Field | Type | Description |
|-------|------|-------------|
| `total_patients` | integer | Total number of patients in system |
| `total_active_trials` | integer | Number of active clinical trials |
| `total_inactive_trials` | integer | Number of inactive trials |
| `matches_per_trial` | TrialMatchStats[] | Match counts for each trial |
| `matching_stats` | MatchStatistics | Overall matching system statistics |
| `audit_stats` | AuditLogStatsResponse | System audit and security statistics |

---

## Error Handling

### Common Error Responses

#### 401 Unauthorized
```json
{
  "detail": "Not authenticated"
}
```

#### 403 Forbidden
```json
{
  "detail": "Insufficient permissions. Admin access required."
}
```

#### 404 Not Found
```json
{
  "detail": "Audit log not found"
}
```

#### 400 Bad Request
```json
{
  "detail": "Invalid audit log ID format"
}
```

#### 422 Validation Error
```json
{
  "detail": [
    {
      "loc": ["query", "limit"],
      "msg": "ensure this value is less than or equal to 100",
      "type": "value_error.number.not_le"
    }
  ]
}
```

#### 500 Internal Server Error
```json
{
  "detail": "Internal server error retrieving audit logs"
}
```

---

## Usage Examples

### 1. JavaScript/TypeScript Integration

```typescript
class AdminAPI {
  private baseURL = 'http://localhost:8000/api/admin';
  private token: string;

  constructor(token: string) {
    this.token = token;
  }

  async getAuditLogs(params: {
    skip?: number;
    limit?: number;
    event_type?: string;
    outcome?: string;
    start_date?: string;
    end_date?: string;
  } = {}) {
    const queryParams = new URLSearchParams();
    Object.entries(params).forEach(([key, value]) => {
      if (value !== undefined) {
        queryParams.append(key, value.toString());
      }
    });

    const response = await fetch(`${this.baseURL}/audit-logs?${queryParams}`, {
      headers: {
        'Authorization': `Bearer ${this.token}`,
        'Content-Type': 'application/json'
      }
    });

    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`);
    }

    return await response.json();
  }

  async getAuditLogStats() {
    const response = await fetch(`${this.baseURL}/audit-logs/stats`, {
      headers: {
        'Authorization': `Bearer ${this.token}`,
        'Content-Type': 'application/json'
      }
    });

    return await response.json();
  }

  async getAdminDashboard() {
    const response = await fetch(`${this.baseURL}/dashboard`, {
      headers: {
        'Authorization': `Bearer ${this.token}`,
        'Content-Type': 'application/json'
      }
    });

    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`);
    }

    return await response.json();
  }
}

// Usage
const api = new AdminAPI('your_jwt_token');

// Get recent failed logins
const failedLogins = await api.getAuditLogs({
  event_type: 'LOGIN_FAILED',
  limit: 20
});

// Get comprehensive admin dashboard
const dashboard = await api.getAdminDashboard();
console.log(`Total patients: ${dashboard.total_patients}`);
console.log(`Active trials: ${dashboard.total_active_trials}`);
console.log(`Total matches: ${dashboard.matching_stats.total_matches}`);
```

### 2. Python Integration

```python
import requests
from typing import Optional, Dict, Any

class AdminAPI:
    def __init__(self, token: str, base_url: str = "http://localhost:8000/api/admin"):
        self.base_url = base_url
        self.headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json"
        }
    
    def get_audit_logs(self, skip: int = 0, limit: int = 50, **filters) -> Dict[str, Any]:
        """Get audit logs with optional filtering"""
        params = {"skip": skip, "limit": limit}
        params.update({k: v for k, v in filters.items() if v is not None})
        
        response = requests.get(
            f"{self.base_url}/audit-logs",
            params=params,
            headers=self.headers
        )
        response.raise_for_status()
        return response.json()
    
    def get_audit_log_stats(self) -> Dict[str, Any]:
        """Get audit log statistics"""
        response = requests.get(
            f"{self.base_url}/audit-logs/stats",
            headers=self.headers
        )
        response.raise_for_status()
        return response.json()
    
    def get_audit_log_by_id(self, log_id: str) -> Dict[str, Any]:
        """Get specific audit log by ID"""
        response = requests.get(
            f"{self.base_url}/audit-logs/{log_id}",
            headers=self.headers
        )
        response.raise_for_status()
        return response.json()
    
    def get_admin_dashboard(self) -> Dict[str, Any]:
        """Get comprehensive admin dashboard"""
        response = requests.get(
            f"{self.base_url}/dashboard",
            headers=self.headers
        )
        response.raise_for_status()
        return response.json()

# Usage
api = AdminAPI("your_jwt_token")

# Get PHI access events
phi_access = api.get_audit_logs(event_type="PHI_ACCESS", limit=50)

# Get system statistics
stats = api.get_audit_log_stats()
print(f"Total events: {stats['total_events']}")
print(f"Failed logins: {stats['failed_login_attempts']}")

# Get comprehensive admin dashboard
dashboard = api.get_admin_dashboard()
print(f"Total patients: {dashboard['total_patients']}")
print(f"Active trials: {dashboard['total_active_trials']}")
print(f"Total matches: {dashboard['matching_stats']['total_matches']}")
print(f"Pending matches: {dashboard['matching_stats']['pending_matches']}")
```

### 3. Bash/cURL Examples

```bash
# Get recent audit logs
curl -X GET "http://localhost:8000/api/admin/audit-logs?limit=10" \
  -H "Authorization: Bearer {{access_token}}"

# Get admin dashboard
curl -X GET "http://localhost:8000/api/admin/dashboard" \
  -H "Authorization: Bearer {{access_token}}"

# Get audit statistics
curl -X GET "http://localhost:8000/api/admin/audit-logs/stats" \
  -H "Authorization: Bearer {{access_token}}"

# Get PHI access events for compliance
curl -X GET "http://localhost:8000/api/admin/audit-logs?event_type=PHI_ACCESS&limit=100" \
  -H "Authorization: Bearer {{access_token}}"

# Get failed login attempts
curl -X GET "http://localhost:8000/api/admin/audit-logs?event_type=LOGIN_FAILED" \
  -H "Authorization: Bearer {{access_token}}"

# Get events within date range
curl -X GET "http://localhost:8000/api/admin/audit-logs?start_date=2025-01-01T00:00:00&end_date=2025-01-31T23:59:59" \
  -H "Authorization: Bearer {{access_token}}"
```

---

## Security & Compliance

### Admin Access Control

- **Role-Based Access**: Only users with `admin` role can access these endpoints
- **Token Validation**: All requests require valid JWT authentication
- **Meta-Auditing**: All admin actions are automatically logged for oversight
- **Rate Limiting**: Endpoints are protected against abuse

### HIPAA Compliance Features

- **PHI Access Logging**: All access to patient data is tracked
- **Audit Trail Integrity**: Immutable audit logs with unique identifiers
- **Data Sanitization**: Sensitive information is automatically masked
- **Retention Compliance**: Configurable retention policies for audit data

### Data Privacy

- **Sensitive Data Masking**: Passwords, tokens, and PII are automatically sanitized
- **Structured Logging**: Event data is stored in JSONB format for efficient querying
- **Access Tracking**: All audit log access is tracked for meta-auditing
- **Retention Policies**: Configurable data retention for compliance requirements

---

## Best Practices

### 1. Dashboard Usage
- Use the unified dashboard endpoint for overview metrics
- Cache dashboard data appropriately (recommended: 5-15 minutes)
- Implement real-time updates for critical metrics

### 2. Pagination
- Always use pagination for large datasets (limit <= 100)
- Implement proper pagination in your frontend applications
- Monitor page load times and adjust page sizes accordingly

### 3. Filtering
- Use specific filters to reduce database load
- Combine multiple filters for targeted searches
- Use date range filters for compliance reporting

### 4. Error Handling
- Implement proper error handling for all API calls
- Check response status codes before processing data
- Log client-side errors for debugging

### 5. Security
- Store JWT tokens securely (HTTPOnly cookies, secure storage)
- Implement token refresh logic for long-running sessions
- Validate admin permissions on the client side

---

## Conclusion

The Admin API provides comprehensive access to system oversight, audit logs, and dashboard metrics for compliance monitoring, security analysis, and operational management. The new unified dashboard endpoint consolidates key metrics from across the entire system, providing administrators with a single source of truth for system health and performance monitoring.

All admin actions are automatically logged, creating a complete audit trail for administrative oversight and compliance reporting. 