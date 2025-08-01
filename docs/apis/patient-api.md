# Patient API Documentation

## Table of Contents

1. [Overview](#overview)
2. [Authentication](#authentication)
3. [Patient Endpoints](#patient-endpoints)
   - [Create Patient](#create-patient)
   - [Get All Patients (Admin)](#get-all-patients-admin)
4. [Admin Dashboard Patient Data](#admin-dashboard-patient-data)
   - [Admin Dashboard](#admin-dashboard)
   - [Audit Logs for Patient Access](#audit-logs-for-patient-access)
5. [Related Endpoints](#related-endpoints)
   - [Get Patient Responses (Intake API)](#get-patient-responses-intake-api)
6. [Error Responses](#error-responses)
7. [Data Models](#data-models)
8. [Security & Privacy](#security--privacy)

---

## Overview

The Patient API provides endpoints for managing patient data with a focus on admin-level operations and secure PHI (Protected Health Information) access. This service was designed following the consent-first workflow architecture, where patients are created from signed consent forms before intake data collection.

**Base URL**: `/api/patient`

**Key Features**:
- Consent-first patient creation workflow
- Secure PHI encryption and decryption
- Admin-level patient data management
- HIPAA-compliant data handling with audit logging
- Integration with Dropbox Sign consent workflow

---

## Authentication

All Patient API endpoints require admin-level authentication:

**Required Authentication**: 
- **Header**: `Authorization: Bearer {your_jwt_token}`
- **Required Role**: Admin role in JWT token
- **Access Level**: Admin-only access for PHI data protection

**Security Features**:
- Automatic audit logging for all PHI access
- IP address and user agent tracking
- Session correlation for security monitoring
- HIPAA-compliant access controls

---

## Patient Endpoints

### Create Patient

Create a new patient record from frontend form data. This endpoint is used in the consent-first workflow where patients are created before consent initiation.

**Endpoint**: `POST /api/patient/create`

**Authentication**: None required (public endpoint)

**Request Body**: `CreatePatientRequest`

```json
{
  "email": "john.doe@example.com",
  "full_name": "John Doe",
  "date_of_birth": "1990-01-15",
  "phone_number": "+1234567890"
}
```

**Validation**:
- `email`: Must be valid email format, unique across patients
- `full_name`: Required, minimum 2 characters, automatically trimmed
- `date_of_birth`: Required, YYYY-MM-DD format, age must be 13-120 years
- `phone_number`: Optional phone number

**Response Model**: `CreatePatientResponse`

#### Example Request

**cURL**:
```bash
curl -X POST "http://localhost:8000/api/patient/create" \
  -H "Content-Type: application/json" \
  -d '{
    "email": "john.doe@example.com",
    "full_name": "John Doe",
    "date_of_birth": "1990-01-15",
    "phone_number": "+1234567890"
  }'
```

**JavaScript (Frontend)**:
```javascript
const response = await fetch('/api/patient/create', {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({
    email: 'john.doe@example.com',
    full_name: 'John Doe',
    date_of_birth: '1990-01-15',
    phone_number: '+1234567890'
  })
});

const patientData = await response.json();
console.log('Patient created:', patientData.patient_id);
```

#### Example Response

**Status**: `201 Created`

```json
{
  "patient_id": "550e8400-e29b-41d4-a716-446655440000",
  "message": "Patient created successfully"
}
```

#### Error Responses

**400 Bad Request** - Validation errors:
```json
{
  "detail": [
    {
      "type": "value_error",
      "loc": ["body", "email"],
      "msg": "Patient with email john.doe@example.com already exists",
      "input": "john.doe@example.com"
    }
  ]
}
```

**422 Unprocessable Entity** - Field validation errors:
```json
{
  "detail": [
    {
      "type": "value_error",
      "loc": ["body", "full_name"],
      "msg": "Full name must be at least 2 characters",
      "input": "J"
    },
    {
      "type": "value_error",
      "loc": ["body", "date_of_birth"],
      "msg": "Age must be at least 13 years",
      "input": "2020-01-01"
    }
  ]
}
```

**500 Internal Server Error** - Server processing error:
```json
{
  "detail": "Failed to create patient"
}
```

### Get All Patients (Admin)

Retrieve a paginated list of all patients with decrypted PHI data for administrative purposes.

**Endpoint**: `GET /api/patient/list`

**Authentication**: Admin required

**Query Parameters**:
- `skip` (integer, optional): Number of records to skip for pagination (default: 0, min: 0)
- `limit` (integer, optional): Maximum number of records to return (default: 50, max: 100)

**Response Model**: `PatientListResponse`

**Audit Logging**: All requests are automatically logged for HIPAA compliance with:
- User identification and role
- Access timestamp and IP address
- Number of patient records accessed
- Request correlation ID for tracking

#### Example Request

**cURL**:
```bash
curl -X GET "http://localhost:8000/api/patient/list" \
  -H "Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
```

**With Pagination**:
```bash
curl -X GET "http://localhost:8000/api/patient/list?skip=20&limit=10" \
  -H "Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
```

**Maximum Page Size**:
```bash
curl -X GET "http://localhost:8000/api/patient/list?skip=0&limit=100" \
  -H "Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
```

#### Example Response

**Status**: `200 OK`

```json
{
  "patients": [
    {
      "id": "123e4567-e89b-12d3-a456-426614174000",
      "phi_data": {
        "email": "jane.doe@example.com",
        "full_name": "Jane Doe",
        "phone_number": "+1234567890",
        "age": 27,
        "date_of_birth": "1997-01-15",
        "consent_provided_at": "2025-01-24T10:30:00Z"
      },
      "response_count": 24,
      "form_version": "sylva_intake_v1",
      "created_at": "2025-01-24T10:30:15.123Z",
      "updated_at": "2025-01-24T10:35:22.456Z"
    },
    {
      "id": "456e7890-e89b-12d3-a456-426614174001",
      "phi_data": {
        "email": "john.smith@example.com",
        "full_name": "John Smith",
        "phone_number": "+1987654321",
        "age": 34,
        "date_of_birth": "1989-12-03",
        "consent_provided_at": "2025-01-24T11:15:00Z"
      },
      "response_count": 22,
      "form_version": "sylva_intake_v1",
      "created_at": "2025-01-24T11:15:30.789Z",
      "updated_at": "2025-01-24T11:20:45.012Z"
    }
  ],
  "total_count": 147,
  "page": 1,
  "page_size": 50,
  "message": "Retrieved 2 patients (page 1)"
}
```

**Empty Response** (No patients found):
```json
{
  "patients": [],
  "total_count": 0,
  "page": 1,
  "page_size": 50,
  "message": "No patients found"
}
```

---

## Admin Dashboard Patient Data

The admin system provides additional endpoints that include patient data aggregation and monitoring capabilities.

### Admin Dashboard

Get consolidated system metrics including patient statistics for administrative oversight.

**Endpoint**: `GET /api/admin/dashboard`

**Authentication**: Admin required

**Patient Data Included**:
- Total patient count across the system
- Total patients matched to clinical trials
- Patient submission statistics
- Recent patient activity metrics

#### Example Request

**cURL**:
```bash
curl -X GET "http://localhost:8000/api/admin/dashboard" \
  -H "Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
```

#### Example Response

**Status**: `200 OK`

```json
{
  "total_patients": 147,
  "total_patients_matched": 23,
  "total_active_trials": 8,
  "total_matches": 45,
  "matches_per_trial": [
    {
      "trial_id": "trial-001",
      "trial_title": "Cardiovascular Study",
      "match_count": 12,
      "last_match_date": "2025-01-24T15:30:00Z"
    }
  ],
  "audit_stats": {
    "total_events": 1250,
    "phi_access_events": 89,
    "failed_logins": 3,
    "unique_users": 5
  },
  "message": "Dashboard data retrieved successfully"
}
```

**Use Cases**:
- Executive dashboard and reporting
- System health monitoring
- Patient enrollment tracking
- Compliance oversight

### Audit Logs for Patient Access

Retrieve audit logs with filtering capabilities, including patient PHI access tracking.

**Endpoint**: `GET /api/admin/audit-logs`

**Authentication**: Admin required

**Query Parameters**:
- `skip` (integer, optional): Number of records to skip for pagination (default: 0)
- `limit` (integer, optional): Maximum number of records to return (default: 50, max: 100)
- `event_type` (string, optional): Filter by event type (e.g., "PATIENT_PHI_ACCESS")
- `resource_type` (string, optional): Filter by resource type (e.g., "patient_phi")
- `user_email` (string, optional): Filter by user email
- `start_date` (string, optional): Start date (ISO format)
- `end_date` (string, optional): End date (ISO format)
- `ip_address` (string, optional): Filter by IP address

**Patient-Related Event Types**:
- `PATIENT_CREATE`: Patient record creation
- `PATIENT_PHI_ACCESS`: PHI data access events
- `PATIENT_LIST_VIEW`: Patient list viewing
- `PATIENT_UPDATE`: Patient data modifications

#### Example Request for Patient PHI Access

**cURL**:
```bash
curl -X GET "http://localhost:8000/api/admin/audit-logs?event_type=PATIENT_PHI_ACCESS&limit=20" \
  -H "Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
```

#### Example Response

**Status**: `200 OK`

```json
{
  "logs": [
    {
      "id": "log-001",
      "event_type": "PATIENT_PHI_ACCESS",
      "action": "Viewed patient list",
      "resource_type": "patient_phi",
      "outcome": "SUCCESS",
      "timestamp": "2025-01-24T15:30:00Z",
      "user": {
        "id": "user-001",
        "email": "admin@sylvahealth.com",
        "role": "admin"
      },
      "ip_address": "192.168.1.100",
      "user_agent": "Mozilla/5.0...",
      "additional_data": {
        "patient_count": 50,
        "page": 1,
        "endpoint": "/api/patient/list"
      }
    }
  ],
  "total_count": 89,
  "page": 1,
  "page_size": 20,
  "message": "Retrieved 1 audit logs (page 1)"
}
```

**Security Features**:
- All patient PHI access is automatically logged
- Meta-auditing: Access to audit logs is also logged
- IP address and user agent tracking
- Session correlation for security monitoring
- HIPAA-compliant audit trail

---

## Related Endpoints

### Get Patient Responses (Intake API)

**Note**: This endpoint remains in the Intake API (`/api/admin/patient/{patient_id}/responses`) for historical compatibility. It provides detailed patient response data with decrypted PHI and all intake form responses.

**Reference**: See [Intake API Documentation](intake-api.md#get-patient-responses) for complete details.

---

## Error Responses

### Authentication Errors

**401 Unauthorized** - Missing or invalid authentication token:
```json
{
  "detail": "Not authenticated"
}
```

**403 Forbidden** - Valid token but insufficient permissions (non-admin role):
```json
{
  "detail": "Admin access required"
}
```

### Validation Errors

**400 Bad Request** - Invalid query parameters:
```json
{
  "detail": "Validation error",
  "errors": [
    {
      "field": "skip",
      "message": "must be greater than or equal to 0"
    }
  ]
}
```

### System Errors

**500 Internal Server Error** - Server processing error:
```json
{
  "detail": "Failed to retrieve patient list. Please try again or contact support."
}
```

---

## Data Models

### CreatePatientRequest

Request model for creating a new patient:

```json
{
  "email": "string (valid email, unique)",
  "full_name": "string (min 2 chars, trimmed)",
  "date_of_birth": "string (YYYY-MM-DD format, age 13-120 years)",
  "phone_number": "string (optional)"
}
```

### CreatePatientResponse

Response model for patient creation:

```json
{
  "patient_id": "string (UUID)",
  "message": "string"
}
```

### PatientListResponse

Complete response model for patient listing with pagination:

```json
{
  "patients": "List[PatientSummary]",
  "total_count": "integer",
  "page": "integer", 
  "page_size": "integer",
  "message": "string"
}
```

### PatientSummary

Individual patient record with decrypted PHI data:

```json
{
  "id": "UUID - Patient unique identifier",
  "phi_data": "PatientPHI - Decrypted personal health information",
  "response_count": "integer - Number of intake responses", 
  "form_version": "string - Form version used (e.g., 'sylva_intake_v1')",
  "created_at": "datetime - Patient creation timestamp",
  "updated_at": "datetime - Last update timestamp"
}
```

### PatientPHI

Protected Health Information model (decrypted for admin access):

```json
{
  "email": "string - Patient email address",
  "full_name": "string - Patient full name",
  "phone_number": "string - Patient phone number (optional)",
  "age": "integer - Patient age (optional)", 
  "date_of_birth": "string - Date of birth from consent (optional)",
  "consent_provided_at": "string - Timestamp when consent was signed (optional)"
}
```

### Enhanced PHI Features

The Patient PHI model includes enhanced fields for the consent-first workflow:

- **`date_of_birth`**: Captured directly from Dropbox Sign consent form
- **`consent_provided_at`**: Timestamp tracking when consent was electronically signed
- **Backward Compatibility**: Existing patients may not have these new fields populated

---

## Security & Privacy

### HIPAA Compliance

**Data Encryption**: 
- All PHI data encrypted at rest using AES-256 encryption
- Fernet symmetric encryption with environment-based keys
- Base64 encoding for secure database storage

**Access Controls**:
- Admin-only access to decrypted PHI data
- Role-based authentication with JWT token validation
- Session-based access tracking and correlation

**Audit Logging**:
- **Automatic Logging**: All PHI access automatically logged
- **User Tracking**: Complete user identification and role verification
- **Network Context**: IP address, user agent, and request headers
- **Event Details**: Specific actions, resource access, and outcomes
- **Timestamp Precision**: Timezone-aware timestamps for compliance reporting

### Data Protection Features

**Consent-First Architecture**:
- Patients created only after explicit consent via Dropbox Sign
- PHI collection follows signed consent workflow
- Consent metadata tracked with patient records

**Secure Data Handling**:
- Encrypted storage for all sensitive patient information
- Secure decryption only for authorized admin access
- Error handling prevents data leakage in failure scenarios

**Performance & Security Balance**:
- Optimized queries with pagination to prevent data overload
- Rate limiting and access controls prevent abuse
- Efficient encryption/decryption for real-time admin operations

---

## Integration Notes

### Consent Workflow Integration

The Patient API is designed to integrate seamlessly with the updated consent-first workflow:

1. **Frontend Patient Creation**: Patients are created first via `POST /api/patient/create` with frontend form data
2. **Consent Initiation**: Consent is initiated with `patient_id` to link the consent request to existing patient
3. **Consent Signing**: Patient signs consent form (shows only email verification)
4. **Workflow Complete**: Patient record exists with consent status for further processing
5. **Admin Access**: This API provides secure access to the complete patient dataset

### Updated Workflow Pattern

```javascript
// Step 1: Create patient first
const patientResponse = await fetch('/api/patient/create', {
  method: 'POST',
  body: JSON.stringify({ email, full_name, date_of_birth })
});
const { patient_id } = await patientResponse.json();

// Step 2: Initiate consent with patient_id
const consentResponse = await fetch('/api/consent/initiate', {
  method: 'POST', 
  body: JSON.stringify({ email, full_name, date_of_birth, patient_id })
});
const { sign_url } = await consentResponse.json();

// Step 3: Patient signs in iframe
// Webhook updates consent status automatically
```

### Service Architecture

**Patient Service**: 
- **Core Service**: `app.features.patient.service.PatientService`
- **Router**: `app.features.patient.router`
- **Schemas**: `app.features.patient.schema`

**Key Methods**:
- `create_patient()`: Creates patients from frontend form data (new workflow)
- `create_patient_from_consent()`: Creates patients from Dropbox Sign data (legacy)
- `get_all_patients_for_admin()`: Retrieves paginated patient list with PHI
- `find_patient_by_email()`: Secure patient lookup for duplicate prevention

### API Evolution

This Patient API represents a refactoring from the previous Intake API structure:

- **Previous**: Patient admin functionality was housed in `/api/intake/admin/patients`
- **Current**: Dedicated patient service at `/api/patient/` with multiple endpoints
- **New Workflow**: Added `/api/patient/create` for frontend patient creation
- **Benefits**: Better separation of concerns, cleaner API organization, consent-first architecture support

---

## Usage Scenarios

### Administrative Patient Management

**Use Cases**:
- **Patient Data Review**: Admins reviewing patient records for compliance or support
- **Data Quality Assurance**: Checking patient data integrity and completeness
- **System Administration**: Managing patient accounts and resolving data issues
- **Compliance Auditing**: Reviewing patient data access for HIPAA compliance

### Integration Patterns

**Common Workflows**:
1. **Patient Creation**: `POST /api/patient/create` → Frontend creates patient first
2. **Consent Workflow**: `POST /api/consent/initiate` → Link consent to patient_id
3. **Patient Review**: `GET /api/patient/list` → Review list → `GET /api/admin/patient/{id}/responses` → Detailed view
4. **Consent Verification**: Patient list → Check consent status via Consent API
5. **Data Export**: Paginated retrieval for administrative reporting and analytics
6. **Audit Trail**: Automatic logging provides complete access history for compliance

**Frontend Integration**:
- Paginated patient tables with search and filtering
- Secure PHI display with proper access controls  
- Real-time patient status and response count updates
- Integration with consent management and matching systems

---

## Performance Considerations

### Pagination & Limits

- **Default Page Size**: 50 patients per request
- **Maximum Page Size**: 100 patients per request (performance limit)
- **Recommended**: Use pagination for large datasets to maintain performance

### Query Optimization

- **Database Optimization**: Efficient joins for patient and response count data
- **Form Version Tracking**: Optimized subqueries for latest form version identification
- **Response Counting**: Aggregated counts for display without loading full response data

### Security Performance

- **Encryption Overhead**: Minimal impact due to optimized Fernet implementation
- **Audit Logging**: Asynchronous logging prevents request performance impact
- **Caching Strategy**: No caching of PHI data for security compliance

---

## Error Handling & Debugging

### Common Issues

**Authentication Problems**:
- Verify JWT token is valid and not expired
- Ensure user has admin role in token claims
- Check Authorization header format: `Bearer {token}`

**Permission Issues**:
- Confirm user has admin privileges in the system
- Verify token was issued with correct role claims
- Check token expiration and refresh if needed

**Pagination Issues**:
- Ensure `skip` and `limit` parameters are within valid ranges
- Use appropriate page sizes for performance
- Handle empty result sets gracefully

### Debugging Support

**Request Correlation**:
- Each request includes correlation ID for tracking
- Audit logs include full request context for debugging
- Error responses include detailed validation information

**Monitoring Integration**:
- All requests logged for performance monitoring
- Error tracking with detailed context information
- Security event logging for access pattern analysis

---

## API Versioning & Compatibility

### Current Version
- **API Version**: v1 (current)
- **Patient Schema**: Enhanced with consent workflow fields
- **Backward Compatibility**: Full support for existing patient records

### Future Considerations
- **Schema Evolution**: New consent workflow fields added incrementally
- **Endpoint Stability**: Admin endpoints maintained for administrative continuity
- **Migration Support**: Seamless transition from intake-based patient management

---

## Related Documentation

- **[Intake API Documentation](intake-api.md)**: Patient response management and form submission
- **[Consent API Documentation](consent-api.md)**: Dropbox Sign integration and consent workflow
- **[Admin API Documentation](admin-api.md)**: Administrative dashboard and audit logging
- **[All Endpoints Documentation](../All-endpoints.md)**: Complete API overview 