# All Endpoints - Sylva Health Oliver Backend

> **Complete API Reference** - This document provides a comprehensive overview of all 50+ endpoints across 7 feature modules in the Sylva Health backend system, including authentication, form management, patient intake, trial management, matching engine, consent management, and administrative functions.

## Table of Contents

- [Base URL](#base-url)
- [Interactive API Documentation](#interactive-api-documentation)
- [Authentication Module](#authentication-module)
- [Form Management Module](#form-management-module)
- [Intake Module](#intake-module)
- [Trial Management Module](#trial-management-module)
- [Admin Module](#admin-module)
- [Matching Module](#matching-module)
- [Consent Management Module](#consent-management-module)
- [System Module](#system-module)
- [Detailed Documentation](#detailed-documentation)

## Base URL

All API endpoints are prefixed with `/api`

**Base URL:** `http://localhost:8000/api`

## Interactive API Documentation

**Swagger UI:** `http://localhost:8000/docs`

Access the interactive Swagger UI documentation for real-time API testing and exploration. The Swagger interface provides:
- Complete endpoint documentation with request/response examples
- Interactive testing directly from the browser
- Authentication token management
- Request/response schema visualization
- Direct API calls with live responses

---

## Authentication Module

| Method | Endpoint | Description | Access |
|--------|----------|-------------|--------|
| POST | `/api/auth/register` | Register a new user | Public |
| POST | `/api/auth/token` | Login (OAuth2 form data) | Public |
| POST | `/api/auth/token-query` | Login (query parameters) | Public |
| POST | `/api/auth/login` | Login with HTTP-only cookies | Public |
| POST | `/api/auth/logout` | Logout and clear cookies | Public |
| POST | `/api/auth/refresh` | Refresh access token | Public |
| GET | `/api/auth/me` | Get current user profile | User |
| GET | `/api/auth/verification-status` | Check user verification status | User |
| GET | `/api/auth/verify-email` | Verify email with token | Public |
| POST | `/api/auth/reset-password/request` | Request password reset | Public |
| POST | `/api/auth/reset-password` | Reset password with token | Public |
| GET | `/api/auth/test/reset-password-email` | Test password reset email | Public |
| POST | `/api/auth/2fa/setup` | Setup 2FA for user | User |
| POST | `/api/auth/2fa/verify` | Verify 2FA token | User |

---

## Form Management Module

| Method | Endpoint | Description | Access |
|--------|----------|-------------|--------|
| POST | `/api/forms` | Create a new form | Admin |
| GET | `/api/forms` | Get all forms (paginated) | Admin |
| GET | `/api/forms/{form_id}` | Get specific form by ID | Admin |
| PUT | `/api/forms/{form_id}` | Update form | Admin |
| DELETE | `/api/forms/{form_id}` | Delete form | Admin |
| POST | `/api/forms/{form_id}/versions` | Create new form version | Admin |
| GET | `/api/forms/{form_id}/versions` | Get all versions for a form | Admin |
| GET | `/api/forms/form-versions/{version_id}` | Get specific form version | Public |
| GET | `/api/forms/{form_id}/active-version` | Get active version of form | Public |
| PUT | `/api/forms/form-versions/{version_id}` | Update form version | Admin |
| POST | `/api/forms/questions` | Create new question | Admin |
| GET | `/api/forms/questions` | Get all questions (paginated) | Admin |
| GET | `/api/forms/questions/{question_id}` | Get specific question | Admin |
| PUT | `/api/forms/questions/{question_id}` | Update question | Admin |
| DELETE | `/api/forms/questions/{question_id}` | Delete question | Admin |

---

## Intake Module

| Method | Endpoint | Description | Access |
|--------|----------|-------------|--------|
| POST | `/api/intake` | Submit patient intake form | Public |
| GET | `/api/admin/patient/{patient_id}/responses` | Get patient responses with PHI data | Admin |

---

## Patient Module

| Method | Endpoint | Description | Access |
|--------|----------|-------------|--------|
| GET | `/api/patients/admin` | Get all patients (with PHI data) | Admin |

---

## Trial Management Module

| Method | Endpoint | Description | Access |
|--------|----------|-------------|--------|
| POST | `/api/trials` | Create a new clinical trial | Sponsor/Admin |
| GET | `/api/trials` | Get all trials (role-filtered) | Sponsor/Admin |
| GET | `/api/trials/{trial_id}` | Get specific trial with rules | Sponsor/Admin |
| PUT | `/api/trials/{trial_id}` | Update trial information | Sponsor/Admin |
| DELETE | `/api/trials/{trial_id}` | Delete trial and all rules | Sponsor/Admin |
| POST | `/api/trials/{trial_id}/rules` | Create new trial rule | Sponsor/Admin |
| POST | `/api/trials/{trial_id}/rules/bulk` | Create multiple rules (max 50) | Sponsor/Admin |
| GET | `/api/trials/{trial_id}/rules` | Get all rules for trial | Sponsor/Admin |
| GET | `/api/trials/rules/{rule_id}` | Get specific rule details | Sponsor/Admin |
| PUT | `/api/trials/rules/{rule_id}` | Update trial rule | Sponsor/Admin |
| DELETE | `/api/trials/rules/{rule_id}` | Delete trial rule | Sponsor/Admin |
| GET | `/api/trials/meta/operators` | Get available rule operators | Sponsor/Admin |
| GET | `/api/trials/meta/rule-types` | Get available rule types | Sponsor/Admin |

---

## Admin Module

| Method | Endpoint | Description | Access |
|--------|----------|-------------|--------|
| GET | `/api/admin/audit-logs` | Get audit logs with pagination and filtering | Admin |
| GET | `/api/admin/audit-logs/{log_id}` | Get specific audit log by ID | Admin |
| GET | `/api/admin/audit-logs/stats` | Get audit log statistics for dashboard | Admin |
| GET | `/api/admin/dashboard` | Get consolidated admin dashboard with key metrics | Admin |

---

## Matching Module

| Method | Endpoint | Description | Access |
|--------|----------|-------------|--------|
| POST | `/api/matching/trigger` | Manually trigger matching for a patient | Admin |
| GET | `/api/matching/matches` | List matches with filtering and pagination | Admin |
| GET | `/api/matching/matches/{match_id}` | Get detailed match information | Admin |
| PUT | `/api/matching/matches/{match_id}/status` | Update match status with review notes | Admin |
| GET | `/api/matching/statistics` | Get matching system statistics | Admin |
| GET | `/api/matching/trials/{trial_id}/matches` | Get matches for specific trial | Sponsor/Admin |
| GET | `/api/matching/sponsor/matches` | Get de-identified matched candidates for sponsor | Sponsor |
| GET | `/api/matching/sponsor/dashboard` | Get sponsor dashboard with trial summaries | Sponsor |
| GET | `/api/matching/sponsor/candidate/{match_id}` | Get detailed candidate profile | Sponsor |
| POST | `/api/matching/sponsor/export` | Export matched candidates to CSV | Sponsor |
| GET | `/api/matching/sponsor/download/{export_id}` | Download exported CSV file | Sponsor |
| GET | `/api/matching/sponsor/consent/{match_id}` | Download signed consent form | Sponsor |

---

## Consent Management Module

| Method | Endpoint | Description | Access |
|--------|----------|-------------|--------|
| POST | `/consent/webhooks/consent` | Enhanced webhook for Dropbox Sign events with robust JSON handling | Public |
| GET | `/consent/consent/patient/{patient_id}` | Get patient consent status with enhanced error handling (400/404 codes) | Admin |
| GET | `/consent/templates` | List all Dropbox Sign templates | Admin |
| GET | `/consent/templates/{template_id}` | Get specific template details | Admin |
| DELETE | `/consent/templates/{template_id}` | Delete template permanently | Admin |
| GET | `/consent/templates/{template_id}/files` | Download template files (PDF/ZIP) | Admin |
| GET | `/consent/templates/{template_id}/files/data-uri` | Get template as base64 data URI | Admin |
| GET | `/consent/templates/{template_id}/files/url` | Get template as downloadable URL | Admin |



---

## System Module

| Method | Endpoint | Description | Access |
|--------|----------|-------------|--------|
| GET | `/api/health` | API health check | Public |

---

## Audit Logging System

### Overview
🔒 **HIPAA-Compliant Audit Logging** - All endpoints automatically log user actions and system events

### Automatic Audit Tracking
The system automatically logs the following events across all endpoints:

#### Authentication Events
- ✅ **Login/Logout**: All authentication attempts with success/failure tracking
- ✅ **Password Reset**: Password change operations and security events  
- ✅ **2FA Events**: Two-factor authentication setup and verification
- ✅ **Session Management**: Session creation, renewal, and termination

#### Patient Data Events (HIPAA Critical)
- ✅ **PHI Access**: All Protected Health Information access with user tracking
- ✅ **Patient Creation**: New patient record creation from signed consent forms via Dropbox Sign
- ✅ **Form Submissions**: Complete intake form submission tracking with metadata  
- ✅ **Admin Data Access**: Administrative access to patient lists and responses

#### Trial Management Events
- ✅ **Trial Operations**: Creation, updates, deletion of clinical trials
- ✅ **Rule Management**: Trial rule creation and modification tracking
- ✅ **Bulk Operations**: Bulk rule creation with detailed event logging

#### System Events
- ✅ **Error Tracking**: System errors, validation failures, and exceptions
- ✅ **Security Events**: Unauthorized access attempts and security violations
- ✅ **Administrative Actions**: All admin-level operations across the system

### Audit Data Captured
Each audit log entry includes:
- **User Context**: User ID, role, session information
- **Network Context**: IP address, user agent, request correlation ID
- **Event Details**: Event type, resource affected, action performed
- **Outcome Tracking**: Success, failure, error with detailed error messages
- **Event Data**: Structured JSONB data with sanitized context information
- **Timestamp**: Precise timestamp with timezone for compliance reporting

### Security Features
- **Data Sanitization**: Automatic removal of passwords, tokens, and sensitive PHI
- **Immutable Logs**: Audit entries cannot be modified after creation
- **Compliance Ready**: Meets HIPAA audit trail requirements
- **Performance Optimized**: Async logging with minimal performance impact

### Audit Documentation
For complete audit logging documentation, see: **[Audit Logging System Documentation](./audit-logging-system.md)**

---

## Access Types

### 🔓 Public
- No authentication required
- Can be accessed by anyone

### 🔒 User
- Requires valid JWT token or authenticated session
- Available to any registered user

### 👑 Admin
- Requires admin role and valid JWT token
- Only available to users with admin privileges

### 🏢 Sponsor
- Requires sponsor role and valid JWT token
- Access to sponsor-specific features (matching data, trial management)

### 🏢 Sponsor/Admin
- Requires sponsor or admin role and valid JWT token
- Available to sponsors (for their own trials) and admins (for all trials)

---

## Rate Limiting

Most endpoints have rate limiting applied:

- **Authentication endpoints**: 5-10 requests per minute
- **Form management**: No specific rate limit (protected by admin auth)
- **Trial management**: No specific rate limit (protected by sponsor/admin auth)
- **Matching endpoints**: Rate limited for performance (admin/sponsor access only)
- **Admin endpoints**: Rate limited to prevent abuse (admin access only)
- **Consent webhooks**: Special handling for Dropbox Sign integration
- **Public endpoints**: Generous limits for accessibility

---

## Request/Response Formats

### Content Types
- **Request**: `application/json` (JSON), `application/x-www-form-urlencoded` (forms)
- **Response**: `application/json`

### Authentication
- **Bearer Token**: `Authorization: Bearer {{access_token}}`
- **HTTP-only Cookies**: Automatic for cookie-based auth

---

## Detailed Documentation

For complete endpoint documentation with request/response examples:

- **[Authentication API Documentation](./apis/auth-api.md)** - Complete auth system documentation
- **[Form Management API Documentation](./apis/form-management-api.md)** - Complete forms system documentation
- **[Intake API Documentation](./apis/intake-api.md)** - Patient intake system and form submission
- **[Patient API Documentation](./apis/patient-api.md)** - Patient data management and admin operations
- **[Trial Management API Documentation](./apis/trial-management-api.md)** - Complete trial and rule management system documentation
- **[Admin API Documentation](./apis/admin-api.md)** - Administrative endpoints including audit log management and dashboard
- **[Matching API Documentation](./apis/matching-api.md)** - Patient-trial matching engine and sponsor portal
- **[Consent Management API Documentation](./apis/consent-api.md)** - Dropbox Sign integration and consent workflow
- **[Audit Logging System Documentation](./audit-logging-system.md)** - Enterprise-grade audit logging and HIPAA compliance documentation

---

## Quick Start Examples

### 1. User Registration
```bash
curl -X POST "http://localhost:8000/api/auth/register" \
  -H "Content-Type: application/json" \
  -d '{
    "first_name": "John",
    "last_name": "Doe", 
    "email": "john@example.com",
    "password": "securepassword123"
  }'
```

### 2. Login
```bash
curl -X POST "http://localhost:8000/api/auth/token" \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "username=john@example.com&password=securepassword123"
```

### 3. Get Active Form Version (Public)
```bash
curl -X GET "http://localhost:8000/api/forms/{form_id}/active-version"
```

### 4. Submit Intake Form (Public)
```bash
curl -X POST "http://localhost:8000/api/intake" \
  -H "Content-Type: application/json" \
  -d '{
    "form_version": "sylva_intake_v1",
    "responses": {
      "age": 27,
      "zip_code": "90001",
      "diagnosed_conditions": ["Major Depressive Disorder"],
      "contact_info": {
        "full_name": "Jane Doe",
        "email": "jane@example.com",
        "phone": "+1234567890"
      }
    }
  }'
```

### 5. Create Form (Admin)
```bash
curl -X POST "http://localhost:8000/api/forms" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <your_token>" \
  -d '{
    "name": "Patient Intake Form",
    "description": "Initial patient information collection"
  }'
```

### 6. Create Trial (Sponsor/Admin)
```bash
curl -X POST "http://localhost:8000/api/trials" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <your_token>" \
  -d '{
    "name": "COVID-19 Vaccine Trial Phase 3",
    "description": "Long-term efficacy study for COVID-19 vaccine candidates",
    "status": "active"
  }'
```

### 7. Create Trial Rules (Bulk)
```bash
curl -X POST "http://localhost:8000/api/trials/{trial_id}/rules/bulk" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <your_token>" \
  -d '{
    "rules": [
      {
        "question_id": "age-question-uuid",
        "operator": "greater_equal",
        "value": "18",
        "rule_type": "inclusion"
      },
      {
        "question_id": "pregnancy-question-uuid",
        "operator": "equals",
        "value": "false",
        "rule_type": "inclusion"
      }
    ]
  }'
```

### 8. Trigger Manual Matching (Admin)
```bash
curl -X POST "http://localhost:8000/api/matching/trigger" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <admin_token>" \
  -d '{
    "patient_id": "123e4567-e89b-12d3-a456-426614174000",
    "trial_ids": ["456e7890-e89b-12d3-a456-426614174001"]
  }'
```

### 9. Get Sponsor Dashboard
```bash
curl -X GET "http://localhost:8000/api/matching/sponsor/dashboard" \
  -H "Authorization: Bearer <sponsor_token>"
```

### 10. Get Admin Dashboard
```bash
curl -X GET "http://localhost:8000/api/admin/dashboard" \
  -H "Authorization: Bearer <admin_token>"
```

### 11. Export Matches to CSV (Sponsor)
```bash
curl -X POST "http://localhost:8000/api/matching/sponsor/export" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <sponsor_token>" \
  -d '{
    "trial_id": "456e7890-e89b-12d3-a456-426614174001",
    "status": "approved",
    "min_match_score": 80.0
  }'
```

### 12. Get Patient Consent Status (Admin)
```bash
# Valid patient - returns full consent details
curl -X GET "http://localhost:8000/api/consent/consent/patient/3fc6a596-6dd0-4931-a0f5-e9762e10419e" \
  -H "Authorization: Bearer <admin_token>"

# Invalid UUID format - returns 400 with clear error
curl -X GET "http://localhost:8000/api/consent/consent/patient/invalid-uuid" \
  -H "Authorization: Bearer <admin_token>"

# Non-existent patient - returns 404 with specific message
curl -X GET "http://localhost:8000/api/consent/consent/patient/77192029-4c20-49e6-a4b3-39aa62fda8e3" \
  -H "Authorization: Bearer <admin_token>"
```

### 13. List Consent Templates (Admin)
```bash
curl -X GET "http://localhost:8000/api/consent/templates?page=1&page_size=10" \
  -H "Authorization: Bearer <admin_token>"
```

---

## Error Handling

All endpoints return consistent error responses:

```json
{
  "detail": "Error message",
  "status_code": 400
}
```

Common HTTP status codes:
- `200` - Success
- `201` - Created
- `204` - No Content
- `400` - Bad Request
- `401` - Unauthorized
- `403` - Forbidden
- `404` - Not Found
- `422` - Validation Error
- `500` - Internal Server Error

---

## Support

For questions or issues:
- Check detailed documentation linked above
- Review request/response examples
- Verify authentication requirements
- Ensure proper content-type headers 