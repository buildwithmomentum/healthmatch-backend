# Intake API Documentation

## Table of Contents

1. [Overview](#overview)
2. [Authentication](#authentication)
3. [Endpoints](#endpoints)
   - [Submit Intake Form](#submit-intake-form)
   - [Get Patient Responses](#get-patient-responses)
4. [Consent-First Workflow Integration](#consent-first-workflow-integration)
5. [Error Responses](#error-responses)
6. [Data Models](#data-models)
7. [Security & Privacy](#security--privacy)


---

## Overview

The Intake API provides endpoints for submitting patient intake forms with encrypted data storage and retrieving detailed patient response data. This system operates within a **consent-first architecture** where patients must complete electronic consent via Dropbox Sign before accessing intake forms.

**Base URL**: `/api`

**🎯 Consent-First Architecture**:
- Patients **must** complete consent via [Consent API](consent-api.md) before intake submission
- Intake submissions require a valid `patient_id` from the consent workflow
- No patient creation occurs during intake - only response storage

**Current Support**: 
- Sylva Health Intake Form (`sylva_intake_v1`)
- Dynamic form management system integration
- Encrypted PHI (Personal Health Information) storage
- Consent verification and validation

**Key Features**:
- **Consent Verification**: Validates patient has completed consent before allowing intake submission
- **Response-Only Storage**: Stores detailed form responses for existing patients
- **Dynamic Question Mapping**: Maps form responses to database questions automatically
- **AES-256 Encryption**: All patient responses encrypted at rest
- **Flexible Response Handling**: Supports various question types and complex data structures
- **HIPAA Compliance**: Comprehensive data protection and access controls

**Important**: This API no longer handles patient creation. Patient records are created automatically through the consent-first workflow when users sign consent forms via Dropbox Sign. See the [Consent API Documentation](consent-api.md) for patient onboarding workflow.

---

## Authentication

The Intake API supports both public and admin-protected endpoints:

**Public Endpoints**:
- `POST /api/intake` - No authentication required

**Admin Endpoints**:
- `GET /api/admin/patient/{patient_id}/responses` - Requires admin-level authentication

**Admin Authentication**: 
- **Header**: `Authorization: Bearer {your_jwt_token}`
- **Required Role**: Admin role in JWT token
- **Access Control**: Only users with admin privileges can access patient data

---

## Endpoints

### Submit Intake Form

**Purpose**: Submit a completed intake form with patient responses for an existing patient who has completed the consent process.

**Endpoint**: `POST /api/intake`

**Authentication**: None required

**Description**: Processes intake form submissions for patients who have completed the consent-first workflow. Validates that the patient exists and has signed consent, then stores encrypted form responses mapped to database questions. This endpoint only handles response storage - patient creation occurs through the [Consent API](consent-api.md).

**🚨 Prerequisites**:
1. Patient must have completed consent via `POST /api/consent/initiate`
2. Patient must have signed the consent form via Dropbox Sign
3. Valid `patient_id` must be obtained from the consent workflow

#### Request Body

The intake endpoint supports **two submission approaches**: static (predefined field names) and dynamic (question ID-based) form submissions.

##### Option A: Static Form Submission (Legacy)

For hardcoded forms with predefined field names:

```json
{
  "patient_id": "550e8400-e29b-41d4-a716-446655440000",    // Required: UUID from consent workflow (must have signed consent)
  "form_version_id": "c5f4e2a1-1234-4cde-8abc-3e2b1a9f8d7c", // Required: Form version UUID
  "user_id": "user_abc123",                                // Optional: User identifier
  "responses": {                                           // Required: Form responses (excluding contact info)
    "age": 27,
    "zip_code": "90001",
    "diagnosed_conditions": ["Major Depressive Disorder"],
    "psychiatric_medications": ["SSRI (e.g., Prozac, Zoloft)"],
    "treatment_goals": "I hope to find relief from my depression symptoms"
    // Note: contact_info (name, email, phone) is handled by consent workflow
  }
}
```

##### Option B: Dynamic Form Submission (Recommended)

For dynamically rendered forms using question IDs from form definitions:

```json
{
  "patient_id": "550e8400-e29b-41d4-a716-446655440000",    // Required: UUID from consent workflow (must have signed consent)
  "form_version_id": "c5f4e2a1-1234-4cde-8abc-3e2b1a9f8d7c", // Required: Form version UUID
  "user_id": "user_abc123",                                // Optional: User identifier
  "responses": {                                           // Required: Form responses using question IDs as keys
    "a1b2c3d4-e5f6-7890-abcd-ef1234567890": 27,           // Age question
    "b2c3d4e5-f6g7-8901-bcde-f23456789012": "90001",      // Zip code question
    "c3d4e5f6-g7h8-9012-cdef-345678901234": ["Major Depressive Disorder", "Generalized Anxiety Disorder"], // Conditions question
    "d4e5f6g7-h8i9-0123-defg-456789012345": ["SSRI (e.g., Prozac, Zoloft)"], // Medications question
    "e5f6g7h8-i9j0-1234-efgh-567890123456": "I hope to find relief from my depression symptoms" // Goals question
  }
}
```

**Key Differences:**
- **Static**: Uses predefined field names as response keys (e.g., "age", "zip_code")
- **Dynamic**: Uses question IDs as response keys (e.g., "a1b2c3d4-e5f6-7890-abcd-ef1234567890")
- **Both**: Use `form_version_id` (UUID) to identify the form version

**Dynamic Form Workflow:**
1. Fetch form definition: `GET /api/forms/versions/{form_version_id}/definition`
2. Render form based on question types and options
3. Collect responses using question IDs as keys
4. Submit to intake endpoint with question ID-based responses

**Backend Processing**: The intake service automatically maps both submission types to standardized intake fields using intelligent question text matching.

#### Curl Examples

##### Static Form Submission

```bash
curl -X POST "http://localhost:8000/api/intake" \
  -H "Content-Type: application/json" \
  -d '{
    "patient_id": "550e8400-e29b-41d4-a716-446655440000",
    "form_version_id": "c5f4e2a1-1234-4cde-8abc-3e2b1a9f8d7c",
    "user_id": "user_abc123",
    "responses": {
      "age": 27,
      "zip_code": "90001",
      "diagnosed_conditions": ["Major Depressive Disorder"],
      "psychiatric_medications": ["SSRI (e.g., Prozac, Zoloft)"],
      "treatment_goals": "I hope to find relief from my depression symptoms"
    }
  }'
```

##### Dynamic Form Submission

```bash
curl -X POST "http://localhost:8000/api/intake" \
  -H "Content-Type: application/json" \
  -d '{
    "patient_id": "550e8400-e29b-41d4-a716-446655440000",
    "form_version_id": "c5f4e2a1-1234-4cde-8abc-3e2b1a9f8d7c",
    "user_id": "user_abc123",
    "responses": {
      "a1b2c3d4-e5f6-7890-abcd-ef1234567890": 27,
      "b2c3d4e5-f6g7-8901-bcde-f23456789012": "90001",
      "c3d4e5f6-g7h8-9012-cdef-345678901234": ["Major Depressive Disorder", "Generalized Anxiety Disorder"],
      "d4e5f6g7-h8i9-0123-defg-456789012345": ["SSRI (e.g., Prozac, Zoloft)"],
      "e5f6g7h8-i9j0-1234-efgh-567890123456": "I hope to find relief from my depression symptoms"
    }
  }'
```

**Note:**
- `submitted_at` is optional. If not provided, it will be automatically set to the current UTC time by the backend. You can optionally include it in the request payload to specify a custom submission timestamp.

**Note:**
- `form_version_id` is now **required** and must be the UUID of the form version you are submitting responses for.
- `form_version` (string identifier) is deprecated and no longer accepted in new requests.
- Intake submissions without a valid/signed consent or valid form_version_id will be rejected.

**Note:**
- `patient_id` is **required** and must reference a patient who has completed the consent process.
- Intake submissions without a valid/signed consent will be rejected.

#### Response

**Status**: `201 Created`

```json
{
  "patient_id": "550e8400-e29b-41d4-a716-446655440000",
  "responses_stored": 25,
  "form_version": "sylva_intake_v1",
  "submitted_at": "2025-01-15T14:12:00Z",
  "message": "Intake form submitted successfully for existing patient"
}
```

#### Error Responses

**Status**: `400 Bad Request` - Missing required fields
```json
{
  "detail": "patient_id is required for intake submission"
}
```

**Status**: `403 Forbidden` - Consent verification failed  
```json
{
  "detail": "Patient has not completed required consent process"
}
```

**Status**: `404 Not Found` - Patient not found
```json
{
  "detail": "Patient with ID 550e8400-e29b-41d4-a716-446655440000 not found"
}
```

#### Detailed Example

**Request:**
```json
{
   "patient_id": "550e8400-e29b-41d4-a716-446655440000",
    "form_version_id": "88d707d8-1064-4d0f-babd-7c73e7a1c7f0",
  "responses": {
    "age": 27,
    "zip_code": "90001",
    "diagnosed_conditions": ["Major Depressive Disorder", "Generalized Anxiety Disorder"],
    "disqualifying_conditions": ["None of the above"],
    "pregnant_or_breastfeeding": "No",
    "psychiatric_medications": ["SSRI (e.g., Prozac, Zoloft)"],
    "open_to_tapering": "Yes",
    "past_treatments_count": "2 or more",
    "treatment_history": ["Talk therapy", "Ketamine treatment"],
    "in_person_availability": "Yes",
    "transportation_access": "Yes",
    "major_life_changes": "No",
    "legal_or_disability_status": "No",
    "psychedelic_interest": "I believe it can help me heal",
    "emotional_state": "Frequently overwhelmed",
    "has_support_system": "Yes",
    "treatment_goals": "I hope to find relief from my depression and anxiety symptoms that haven't responded well to traditional treatments.",
    "past_psychedelic_use": "No",
    "referral_source": "Google",
    "consent_acknowledged": "I acknowledge and agree",
    "preferred_contact_methods": ["Email", "Phone"]
    // Note: contact_info is not included - it's handled by the consent workflow
  }
}
```

**Response:**
```json
{
  "patient_id": "550e8400-e29b-41d4-a716-446655440000",
  "responses_stored": 20,
  "form_version_id": "88d707d8-1064-4d0f-babd-7c73e7a1c7f0",
  "submitted_at": "2025-01-15T14:12:00Z",
  "message": "Intake form submitted successfully for existing patient"
}
```

#### Curl Example

```bash
curl -X POST "http://localhost:8000/api/intake" \
  -H "Content-Type: application/json" \
  -d '{
    "patient_id": "550e8400-e29b-41d4-a716-446655440000",
    "form_version_id": "88d707d8-1064-4d0f-babd-7c73e7a1c7f0",
    "responses": {
      "age": 27,
      "zip_code": "90001",
      "diagnosed_conditions": ["Major Depressive Disorder"],
      "psychiatric_medications": ["SSRI (e.g., Prozac, Zoloft)"],
      "treatment_goals": "I hope to find relief from my depression symptoms"
      "transportation_access": "Yes",
      "major_life_changes": "No",
      "legal_or_disability_status": "No",
      "psychedelic_interest": "I believe it can help me heal",
      "emotional_state": "Frequently overwhelmed",
      "has_support_system": "Yes",
      "treatment_goals": "I hope to find relief from my depression and anxiety symptoms that have not responded well to traditional treatments.",
      "past_psychedelic_use": "No",
      "referral_source": "Google",
      "consent_acknowledged": "I acknowledge and agree",
      "preferred_contact_methods": ["Email", "Phone"]
    }
  }'
```

#### Processing Flow

1. **Patient ID Validation**: Validates that `patient_id` is provided and is a valid UUID format
2. **Patient Lookup**: Verifies the patient exists in the database
3. **Consent Verification**: Checks that the patient has completed and signed the consent process via Dropbox Sign
4. **Form Version Lookup**: Validates that the specified form version exists in the database
5. **Response Storage**: Stores individual encrypted responses (excluding contact info which is handled by consent workflow)
6. **Trial Matching**: Triggers automatic trial matching for the patient
7. **Transaction Commit**: Commits all changes atomically or rolls back on error

**Note**: Contact information (name, email, phone) is stored during patient creation from the consent workflow and is not processed during intake submission.

---



### Get Patient Responses

**Purpose**: Retrieve complete patient data including decrypted PHI and all form responses for a specific patient.

**Endpoint**: `GET /api/admin/patient/{patient_id}/responses`

**Authentication**: Admin required

**Description**: This endpoint retrieves and decrypts all patient responses with question details for administrative purposes. It provides complete access to patient data including Personal Health Information (PHI) and all individual form responses. This endpoint is secured and requires admin-level authentication to protect sensitive patient data.

#### Path Parameters

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `patient_id` | UUID string | Yes | Unique identifier of the patient |

#### Response

**Status**: `200 OK`

```json
{
  "patient_id": "uuid",
  "form_version": "string",
  "phi_data": {
    "email": "string",
    "full_name": "string", 
    "phone_number": "string",
    "age": "integer"
  },
  "responses": [
    {
      "question_id": "uuid",
      "question_text": "string",
      "question_type": "string",
      "answer": "any",
      "created_at": "datetime"
    }
  ],
  "total_responses": "integer",
  "created_at": "datetime",
  "message": "string"
}
```

#### Detailed Example

**Request:**
```bash
GET /api/admin/patient/123e4567-e89b-12d3-a456-426614174000/responses
Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
```

**Response:**
```json
{
  "patient_id": "123e4567-e89b-12d3-a456-426614174000",
  "form_version": "sylva_intake_v1",
  "phi_data": {
    "email": "jane.doe@example.com",
    "full_name": "Jane Doe",
    "phone_number": "+1234567890",
    "age": 27
  },
  "responses": [
    {
      "question_id": "234e5678-e89b-12d3-a456-426614174001",
      "question_text": "What is your age?",
      "question_type": "number",
      "answer": 27,
      "created_at": "2025-01-08T14:12:00Z"
    },
    {
      "question_id": "345f6789-e89b-12d3-a456-426614174002",
      "question_text": "What is your ZIP code?",
      "question_type": "text",
      "answer": "90001",
      "created_at": "2025-01-08T14:12:00Z"
    },
    {
      "question_id": "456g7890-e89b-12d3-a456-426614174003",
      "question_text": "Have you ever been diagnosed with any of the following conditions?",
      "question_type": "multi-choice",
      "answer": ["Major Depressive Disorder", "Generalized Anxiety Disorder"],
      "created_at": "2025-01-08T14:12:00Z"
    },
    {
      "question_id": "567h8901-e89b-12d3-a456-426614174004",
      "question_text": "Full Name",
      "question_type": "text",
      "answer": "Jane Doe",
      "created_at": "2025-01-08T14:12:00Z"
    }
  ],
  "total_responses": 24,
  "created_at": "2025-01-08T14:12:00Z",
  "message": "Patient responses retrieved successfully"
}
```

#### Curl Examples

**Get patient responses:**
```bash
curl -X GET "http://localhost:8000/api/admin/patient/123e4567-e89b-12d3-a456-426614174000/responses" \
  -H "Authorization: Bearer {{access_token}}"
```

**With error handling:**
```bash
curl -X GET "http://localhost:8000/api/admin/patient/123e4567-e89b-12d3-a456-426614174000/responses" \
  -H "Authorization: Bearer {{access_token}}" \
  -w "HTTP Status: %{http_code}\n" \
  -s
```

#### Processing Flow

1. **Patient ID Validation**: Validates UUID format of the patient_id parameter
2. **Patient Lookup**: Searches for patient record in the database
3. **PHI Decryption**: Decrypts patient Personal Health Information
4. **Response Retrieval**: Fetches all patient responses with question details
5. **Answer Decryption**: Decrypts individual response answers
6. **Data Assembly**: Combines PHI and responses into structured response

#### Use Cases

**Patient Data Review**: View complete patient information for administrative oversight
**System Administration**: Debug patient data issues and verify system functionality
**Data Verification**: Confirm that form submissions are stored correctly
**Compliance Audits**: Review patient data for HIPAA compliance and data integrity
**Quality Assurance**: Verify form responses for accuracy and completeness
**Customer Support**: Investigate patient-reported issues with their submissions

#### Security Features

**Authentication & Authorization**:
- Requires valid JWT token with Admin role
- Non-admin users receive `403 Forbidden`
- Unauthenticated requests receive `401 Unauthorized`

**Data Protection**:
- PHI data is decrypted only for authorized admin access
- All patient data access is logged with admin user identification
- HIPAA-compliant data handling and access controls

**Audit & Compliance**:
- Comprehensive audit logging for all patient data access
- User identification recorded for compliance tracking
- Failed access attempts logged for security monitoring
- Proper error handling protects against information disclosure

#### Error Responses

**401 Unauthorized** (Not authenticated):
```json
{
  "detail": "Not authenticated"
}
```

**403 Forbidden** (Admin access required):
```json
{
  "detail": "Admin access required"
}
```

**400 Bad Request** (Invalid patient ID format):
```json
{
  "detail": "Invalid patient ID format"
}
```

**404 Not Found** (Patient not found):
```json
{
  "detail": "Patient not found or no responses available"
}
```

**500 Internal Server Error** (Decryption failure):
```json
{
  "detail": "Internal server error retrieving patient data"
}
```

---

## Consent-First Workflow Integration

### Complete Patient Onboarding Flow

The intake API operates as part of a larger consent-first patient onboarding workflow. Here's the complete sequence:

#### 1. **Consent Initiation** (via [Consent API](consent-api.md))
```bash
POST /api/consent/initiate
{
  "email": "jane@example.com",
  "full_name": "Jane Doe"
}
```

**Result**: Returns embedded signing URL for Dropbox Sign consent form

#### 2. **Consent Signing** (Dropbox Sign)
- User signs consent form in embedded interface
- Form includes fields: `patient_full_name`, `patient_email`, `patient_dob`
- Dropbox Sign webhook automatically creates patient record

#### 3. **Patient Creation** (Automatic)
- Webhook processes signed consent form
- Creates patient record with encrypted PHI
- Links consent request to patient
- Triggers trial matching

#### 4. **Consent Status Check** (Optional)
```bash
GET /api/consent/status/{email}
```

**Result**: Confirms patient has active consent and provides `patient_id`

#### 5. **Intake Form Submission** (This API)
```bash
POST /api/intake
{
  "patient_id": "550e8400-e29b-41d4-a716-446655440000",  // From consent workflow
  "form_version": "sylva_intake_v1",
  "responses": {
    "age": 27,
    "zip_code": "90001",
    // ... detailed intake responses
    "contact_info": {
      "full_name": "Jane Doe",    // Must match consent data
      "email": "jane@example.com", // Must match consent data
      "phone": "+1234567890"
    }
  }
}
```

**Result**: Stores detailed intake responses for existing patient

### Frontend Integration Example

```javascript
// Step 1: Initiate consent
const consentResponse = await fetch('/api/consent/initiate', {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({
    email: 'jane@example.com',
    full_name: 'Jane Doe'
  })
});

const { sign_url } = await consentResponse.json();

// Step 2: Display embedded consent form
// (User signs consent in embedded iframe)

// Step 3: Check consent status
const statusResponse = await fetch('/api/consent/status/jane@example.com');
const { has_active_consent, patient_id } = await statusResponse.json();

if (has_active_consent) {
  // Step 4: Submit intake form
  const intakeResponse = await fetch('/api/intake', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      patient_id: patient_id,
      form_version: 'sylva_intake_v1',
      responses: {
        // ... intake form data
      }
    })
  });
}
```

### Error Scenarios and Handling

#### Consent Not Completed
```javascript
// Attempt intake without consent
const response = await fetch('/api/intake', { /* ... */ });
// Returns: 403 Forbidden - "Patient has not completed required consent process"

// Solution: Direct user to complete consent first
```

#### Patient Not Found
```javascript
// Invalid or expired patient_id
const response = await fetch('/api/intake', { 
  body: JSON.stringify({ patient_id: 'invalid-id', /* ... */ })
});
// Returns: 404 Not Found - "Patient with ID invalid-id not found"

// Solution: Verify patient_id from consent workflow
```

#### Data Mismatch
```javascript
// Contact info doesn't match consent data
const response = await fetch('/api/intake', {
  body: JSON.stringify({
    patient_id: 'valid-id',
    responses: {
      contact_info: {
        email: 'different@email.com'  // Different from consent
      }
    }
  })
});
// May trigger validation warnings or errors

// Solution: Ensure contact info matches consent data
```

---

## Error Responses

### 400 Bad Request

**Causes:**
- Missing required `patient_id` field
- Invalid `patient_id` format (not a valid UUID)
- Missing required contact information
- Invalid form version
- Malformed request data

```json
{
  "detail": "patient_id is required for intake submission"
}
```

```json
{
  "detail": "Invalid patient_id format: must be a valid UUID"
}
```

```json
{
  "detail": "Contact information (full_name, email, phone) is required"
}
```

### 403 Forbidden

**Causes:**
- Patient has not completed the consent process
- Patient consent is not in 'signed' or 'completed' status
- Consent verification failed

```json
{
  "detail": "Patient has not completed required consent process"
}
```

```json
{
  "detail": "Patient consent status is 'pending' - signature required before intake submission"
}
```

### 404 Not Found

**Causes:**
- Patient with provided `patient_id` does not exist
- Form version not found in database

```json
{
  "detail": "Patient with ID 550e8400-e29b-41d4-a716-446655440000 not found"
}
```

```json
{
  "detail": "Form version 'sylva_intake_v1' not found"
}
```

### 500 Internal Server Error

**Causes:**
- Database connection issues
- Encryption/decryption failures
- Consent verification service unavailable

```json
{
  "detail": "Internal server error processing form submission"
}
```

```json
{
  "detail": "Consent verification service temporarily unavailable"
}
```

---

## Data Models

### IntakeSubmission

```typescript
interface IntakeSubmission {
  patient_id: string;            // Required: UUID of patient from consent workflow
  form_version: string;          // Required: Form version identifier (e.g., "sylva_intake_v1")
  submitted_at?: datetime;       // Optional: Auto-set if not provided
  user_id?: string;             // Optional: User identifier for tracking
  responses: {                  // Required: Dynamic responses object containing intake form data
    [key: string]: any;         // Dynamic form responses (age, conditions, treatments, etc.)
    // Note: contact_info is not included - handled by consent workflow
  };
}
```

**Important Notes:**
- `patient_id` **must** be obtained from a successful consent workflow via the [Consent API](consent-api.md)
- Patient must have completed consent signing before intake submission
- Contact information (name, email, phone) is automatically available from consent data
- Only additional intake responses (medical history, preferences, etc.) should be included
- All response data is encrypted before storage

### ContactInfo

```typescript
interface ContactInfo {
  full_name: string;             // Patient's full name
  email: string;                 // Valid email address
  phone: string;                 // Phone number
}
```

**Note**: Contact information is automatically collected and stored during the consent workflow via Dropbox Sign. It is not required in intake form submissions and is available from the patient's encrypted PHI data.

### IntakeResponse

```typescript
interface IntakeResponse {
  patient_id: string;            // UUID of created patient
  responses_stored: number;      // Count of responses stored
  form_version: string;          // Form version used
  submitted_at: datetime;        // Submission timestamp
  message: string;               // Success message
}
```

### PatientPHI

```typescript
interface PatientPHI {
  email: string;                 // Patient's email address
  full_name: string;             // Patient's full name
  phone_number: string;          // Patient's phone number
  age?: number;                  // Patient's age (optional)
}
```

### PatientSummary

```typescript
interface PatientSummary {
  id: string;                    // UUID of patient
  phi_data: PatientPHI;          // Decrypted patient PHI data
  response_count: number;        // Number of responses submitted
  form_version: string;          // Form version used
  created_at: datetime;          // Patient creation timestamp
  updated_at: datetime;          // Last update timestamp
}
```

### PatientListResponse

```typescript
interface PatientListResponse {
  patients: PatientSummary[];    // Array of patient summaries
  total_count: number;           // Total number of patients in system
  page: number;                  // Current page number
  page_size: number;             // Number of records per page
  message: string;               // Response message
}
```

### QuestionResponse

```typescript
interface QuestionResponse {
  question_id: string;           // UUID of the question
  question_text: string;        // The actual question text
  question_type: string;        // Type of question (text, number, multi-choice, etc.)
  answer: any;                  // The patient's answer (type varies by question type)
  created_at: datetime;         // When the response was created
}
```

### PatientResponsesRead

```typescript
interface PatientResponsesRead {
  patient_id: string;            // UUID of the patient
  form_version: string;          // Form version used
  phi_data: PatientPHI;          // Decrypted patient PHI data
  responses: QuestionResponse[]; // Array of individual question responses
  total_responses: number;       // Total number of responses
  created_at: datetime;          // Patient creation timestamp
  message: string;               // Response message
}
```

### Question Key Mapping

The system maps response keys to database questions using pattern matching:

| Response Key | Question Pattern | Example Question Text |
|--------------|------------------|----------------------|
| `age` | "age" | "What is your age?" |
| `zip_code` | "zip" | "What is your ZIP code?" |
| `diagnosed_conditions` | "diagnosed with any of the following conditions" | "Have you ever been diagnosed with any of the following conditions?" |
| `psychiatric_medications` | "psychiatric medications" | "Are you currently taking any psychiatric medications?" |
| `contact_info.full_name` | "full name" | "Full Name" |
| `contact_info.email` | "email address" | "Email Address" |
| `contact_info.phone` | "phone number" | "Phone Number" |

---

## Security & Privacy

### Data Encryption

**Patient Identity Data (PHI)**:
- Stored in `patients.encrypted_phi` field
- Contains: email, full_name, phone_number, age
- Encrypted using AES-256 with Fernet

**Individual Responses**:
- Stored in `patient_responses.encrypted_answer` field  
- Each response encrypted separately
- Linked to specific questions and form versions

### Encryption Key Management

**Development**: Uses `PHI_ENCRYPTION_KEY` environment variable
**Production**: Should integrate with secure key management service (AWS KMS, Azure Key Vault, etc.)

### HIPAA Compliance Features

- All patient data encrypted at rest
- No plaintext PHI in logs or responses
- Atomic transactions prevent partial data corruption
- Patient data isolation through unique patient IDs

### Access Patterns

**Write Access**: 
- Intake submission via `POST /api/intake` (requires existing patient from consent workflow)
- Patient must have completed consent verification before submission
- No patient creation occurs during intake - only response storage

**Read Access**: 
- Admin-only access to patient responses via `GET /api/admin/patient/{patient_id}/responses`
- Patient data retrieval via [Patient API](patient-api.md) admin endpoints

**Data Retention**: 
- No automatic deletion (manual admin process required)
- All patient responses linked to original consent request for audit trail

**Consent Integration**: 
- **Mandatory**: Patients must complete Dropbox Sign consent before intake submission
- **Verification**: System validates consent status before accepting intake data
- **Audit Trail**: All intake submissions linked to original consent for compliance

### Admin Access Security

**Role-Based Access Control**:
- Only users with `ADMIN` role can access patient data
- JWT token validation ensures user identity and role verification
- Non-admin users receive `403 Forbidden` responses

**Audit Logging**:
- All admin access to patient data is logged with user identification
- Timestamps and query parameters are recorded for compliance
- Failed access attempts are logged for security monitoring
- **Consent Verification**: All intake attempts (successful and failed) are logged with consent status

**Data Decryption**:
- Patient PHI is decrypted only during authorized admin requests
- Decryption keys are secured through environment variables
- Failed decryption attempts are logged and gracefully handled

### Consent-First Security Features

**Pre-Submission Validation**:
- Patient existence verification before intake processing
- Consent status validation (must be 'signed' or 'completed')
- Contact information cross-validation with consent data

**Data Integrity**:
- Patient data consistency between consent and intake systems
- Atomic transactions ensure data integrity across consent and intake workflows
- Rollback protection prevents partial data corruption

**Compliance Enhancement**:
- Complete audit trail from consent to intake completion
- HIPAA-compliant data handling with explicit consent validation
- Enhanced data provenance tracking through consent-first architecture

---
