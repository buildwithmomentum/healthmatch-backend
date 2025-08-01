# Consent Management API

This document outlines the Consent Management API endpoints for the Sylva Health backend system. The consent system integrates with Dropbox Sign to provide **consent-first patient onboarding** with embedded electronic signatures, ensuring HIPAA compliance and improved user experience.

## Table of Contents

- [Overview](#overview)
- [Authentication](#authentication)
- [Endpoints](#endpoints)
  - [Consent-First Workflow](#consent-first-workflow)
    - [Initiate Embedded Consent](#initiate-embedded-consent)
    - [Check Consent Status](#check-consent-status)
  - [Admin Consent Management](#admin-consent-management)
    - [Get Patient Consent Status](#get-patient-consent-status)
  - [Dropbox Sign Webhook](#dropbox-sign-webhook)
  - [Template Management](#template-management)
    - [List Templates](#list-templates)
    - [Get Template Details](#get-template-details)
    - [Delete Template](#delete-template)
    - [Download Template Files](#download-template-files)
    - [Get Template as Data URI](#get-template-as-data-uri)
    - [Get Template File URL](#get-template-file-url)
- [Workflow](#workflow)
- [Data Models](#data-models)
- [Error Responses](#error-responses)

## Overview

The Consent Management API provides a **consent-first patient onboarding experience** with:

### 🎯 **Consent-First Architecture**
- **Consent Before Data Collection**: Users must provide consent before accessing detailed intake forms
- **Embedded Signing Experience**: Seamless in-app signing via Dropbox Sign embedded interface
- **Patient Creation from Consent**: Patient records are created from consent form data after signature
- **HIPAA Compliance**: No PHI collection until explicit consent is provided

### 🔧 **Core Capabilities**
- **Embedded consent initiation** for seamless user experience
- **Real-time consent status checking** via email lookup
- **Automatic patient creation** from signed consent forms via webhooks
- **Comprehensive template management** with Dropbox Sign integration
- **Admin monitoring and oversight** of the consent process

### 🚀 **Key Benefits**
- **Improved UX**: No email interruption - signing happens in-app
- **Better Compliance**: Consent captured before any data collection
- **Reduced Drop-off**: Seamless workflow keeps users engaged
- **Audit Trail**: Complete consent tracking and logging

## Authentication

### API Endpoints
- **Public Endpoints**: Consent initiation and status checking (no auth required)
- **Admin Endpoints**: Patient consent management (requires `ADMIN` role)

### Required Headers (Admin endpoints)
```
Authorization: Bearer <jwt_token>
Content-Type: application/json
```

### Webhook Authentication
Webhook endpoints use HMAC-SHA256 signature verification:
- `X-HelloSign-Signature` or `X-Dropbox-Sign-Signature` header required
- No bearer token required for webhook endpoints

## Endpoints

### Consent-First Workflow

#### Initiate Embedded Consent

**🎯 Primary Endpoint**: Start the consent-first workflow with embedded signing.

**Endpoint:** `POST /api/consent/initiate`

**Authentication:** None required (public endpoint)

**Updated Workflow**: In the new consent-first architecture, patients are created first via the Patient API, then consent is initiated with the `patient_id` to link them together.

**Request Body:**
```json
{
  "email": "john.doe@example.com",
  "full_name": "John Doe",
  "date_of_birth": "1990-01-15",
  "patient_id": "550e8400-e29b-41d4-a716-446655440000"
}
```

**Validation:**
- `email`: Must be valid email format
- `full_name`: Required, minimum 2 characters, automatically trimmed
- `date_of_birth`: Required, YYYY-MM-DD format, age must be 13-120 years
- `patient_id`: Optional UUID, links consent to existing patient record (recommended for new workflow)

**Curl Example:**
```bash
# New recommended workflow - with patient_id
curl -X POST "http://localhost:8000/api/consent/initiate" \
  -H "Content-Type: application/json" \
  -d '{
    "email": "john.doe@example.com",
    "full_name": "John Doe",
    "date_of_birth": "1990-01-15",
    "patient_id": "550e8400-e29b-41d4-a716-446655440000"
  }'

# Legacy workflow - without patient_id (still supported)
curl -X POST "http://localhost:8000/api/consent/initiate" \
  -H "Content-Type: application/json" \
  -d '{
    "email": "john.doe@example.com",
    "full_name": "John Doe",
    "date_of_birth": "1990-01-15"
  }'
```

**Success Response:**
```json
{
  "sign_url": "https://app.hellosign.com/editor/embeddedSign?signature_id=abc123def456",
  "expires_at": 1640995200,
  "consent_request_id": "550e8400-e29b-41d4-a716-446655440000",
  "message": "Embedded signing URL generated successfully"
}
```

**Frontend Integration:**
```javascript
// New recommended workflow pattern
async function initiateConsentWorkflow(email, fullName, dateOfBirth) {
  // Step 1: Create patient first
  const patientResponse = await fetch('/api/patient/create', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ email, full_name: fullName, date_of_birth: dateOfBirth })
  });
  const { patient_id } = await patientResponse.json();

  // Step 2: Initiate consent with patient_id
  const consentResponse = await fetch('/api/consent/initiate', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ email, full_name: fullName, date_of_birth: dateOfBirth, patient_id })
  });
  const { sign_url } = await consentResponse.json();

  // Step 3: Use the sign_url in an iframe for embedded signing
  const iframe = document.createElement('iframe');
  iframe.src = sign_url;
  iframe.style.width = '100%';
  iframe.style.height = '600px';
  document.getElementById('consent-container').appendChild(iframe);
}
```

**Error Responses:**

**422 Validation Error:**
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

**500 Server Error:**
```json
{
  "detail": "No active consent template available"
}
```

#### Check Consent Status

Check if a user has completed consent by email address.

**Endpoint:** `GET /api/consent/status/{email}`

**Authentication:** None required (public endpoint)

**Path Parameters:**
- `email` (string): Email address to check

**Curl Example:**
```bash
curl -X GET "http://localhost:8000/api/consent/status/john.doe@example.com"
```

**Response with Active Consent:**
```json
{
  "email": "john.doe@example.com",
  "has_active_consent": true,
  "consent_status": "completed",
  "consent_request_id": "550e8400-e29b-41d4-a716-446655440000",
  "signed_at": "2024-01-15T10:30:00Z",
  "patient_id": "660e8400-e29b-41d4-a716-446655440000",
  "message": "Active consent found"
}
```

**Response without Consent:**
```json
{
  "email": "john.doe@example.com",
  "has_active_consent": false,
  "consent_status": null,
  "consent_request_id": null,
  "signed_at": null,
  "patient_id": null,
  "message": "No consent records found for this email"
}
```

### Admin Consent Management

#### Get Patient Consent Status

Retrieve detailed consent information for a specific patient (admin only).

**Endpoint:** `GET /api/consent/consent/patient/{patient_id}`

**Authentication:** Required (ADMIN role)

**Path Parameters:**
- `patient_id` (string): UUID of the patient

**Curl Example:**
```bash
curl -X GET "http://localhost:8000/api/consent/consent/patient/3fc6a596-6dd0-4931-a0f5-e9762e10419e" \
  -H "Authorization: Bearer {admin_token}"
```

**Response:**
```json
{
  "id": "123e4567-e89b-12d3-a456-426614174000",
  "patient_id": "456e7890-e89b-12d3-a456-426614174001",
  "template_id": "789e0123-e89b-12d3-a456-426614174002",
  "envelope_id": "abc123def456",
  "status": "completed",
  "sent_at": null,
  "signed_at": "2025-01-15T11:45:00Z",
  "completed_at": "2025-01-15T11:45:00Z",
  "dropbox_sign_url": null,
  "final_document_url": "https://app.hellosign.com/document/download/xyz789",
  "error_message": null,
  "request_metadata": {
    "signer_email": "john.doe@example.com",
    "signer_name": "John Doe",
    "signature_id": "signature_123",
    "created_via": "embedded_signing",
    "test_mode": true,
    "patient_linked_at": "2025-01-15T11:45:10Z",
    "response_data": [
      {
        "api_id": "patient_full_name",
        "value": "John Doe"
      },
      {
        "api_id": "patient_email",
        "value": "john.doe@example.com"
      }
    ]
  },
  "created_at": "2025-01-15T10:25:00Z"
}
```

#### Dropbox Sign Webhook

🔧 **Enhanced Webhook Processing**: Handles consent-first workflow with automatic patient creation.

**Endpoint:** `POST /api/consent/webhooks/consent`

**Authentication:** Signature verification (no bearer token)

**Headers:**
- `X-HelloSign-Signature` or `X-Dropbox-Sign-Signature`: HMAC signature

**Request Body:** Form data with JSON payload from Dropbox Sign

**Enhanced Consent-First Features:**
- ✅ **Automatic Patient Creation**: Creates patient from consent form data after signing
- ✅ **Patient Linking**: Links ConsentRequest to newly created patient
- ✅ **Form Field Extraction**: Maps Dropbox Sign form fields to patient data
- ✅ **Comprehensive Event Tracking**: All webhook events logged for audit trails
- ✅ **Robust JSON Parsing**: Handles both string and pre-parsed JSON payloads

**Webhook Event Types Supported:**
- `signature_request_sent` → Updates status to `SENT`
- `signature_request_viewed` → Updates status to `VIEWED`  
- `signature_request_signed` → Updates status to `SIGNED` + **creates patient from consent data**
- `signature_request_all_signed` → Updates status to `COMPLETED`
- `signature_request_declined` → Updates status to `DECLINED`
- `signature_request_error` → Updates status to `ERROR`

**Form Field Mapping:**
```json
{
  "patient_full_name": "maps to patient.full_name",
  "patient_email": "maps to patient.email", 
  "patient_dob": "maps to patient.date_of_birth"
}
```

**Consent Signed Webhook Response:**
```json
{
  "status": "success",
  "message": "Consent signed successfully",
  "consent_request_id": "123e4567-e89b-12d3-a456-426614174000",
  "signer_email": "patient@example.com"
}
```

## **🔗 Form Field Mapping and Data Extraction**

The consent-first workflow relies on robust form field mapping to extract patient data from signed Dropbox Sign consent forms.

### **📋 Supported Field Mappings**

#### **Primary API ID Mappings**
```javascript
{
  'patient_full_name': 'full_name',      // Required
  'patient_email': 'email',              // Required  
  'patient_dob': 'date_of_birth'         // Optional
}
```

#### **Alternative Field Names (Legacy Support)**
```javascript
{
  // Name variations
  'full_name': 'full_name',
  'name': 'full_name', 
  'patient_name': 'full_name',
  
  // Email variations  
  'email': 'email',
  'patient_email_address': 'email',
  'email_address': 'email',
  
  // Date of birth variations
  'dob': 'date_of_birth',
  'date_of_birth': 'date_of_birth',
  'birth_date': 'date_of_birth'
}
```

### **✅ Field Validation and Conversion**

#### **Email Field (`patient_email`)**
- **Validation**: RFC 5322 email format
- **Conversion**: Normalized to lowercase
- **Example**: `John.Doe@Example.COM` → `john.doe@example.com`

#### **Full Name Field (`patient_full_name`)**
- **Validation**: 2-100 characters
- **Conversion**: Title case with normalized spacing
- **Example**: `  john   doe  ` → `John Doe`

#### **Date of Birth Field (`patient_dob`)**
- **Supported Formats**:
  - `YYYY-MM-DD` (ISO format)
  - `MM/DD/YYYY` (US format)
  - `DD/MM/YYYY` (European format)
  - `MM-DD-YYYY` 
  - `DD-MM-YYYY`
  - `YYYY/MM/DD`
- **Validation**: Age 13-120 years
- **Conversion**: Always returned as `YYYY-MM-DD`
- **Example**: `01/15/1990` → `1990-01-15`

### **🔄 Processing Flow**

#### **1. Field Extraction**
```python
# Example Dropbox Sign response_data
response_data = [
  {
    "api_id": "patient_full_name",
    "value": "John Doe",
    "type": "text"
  },
  {
    "api_id": "patient_email", 
    "value": "john@example.com",
    "type": "text"
  }
]
```

#### **2. Mapping and Validation**
```python
# Field processing with validation
for field in response_data:
    api_id = field.get('api_id')
    value = field.get('value', '').strip()
    
    # Map to patient field
    patient_field = field_mapping.get(api_id)
    
    # Validate and convert
    converted_value = _convert_field_value(patient_field, value)
    patient_data[patient_field] = converted_value
```

#### **3. Enhanced Metadata**
```python
# Automatically added metadata
patient_data.update({
    'consent_provided_at': '2024-01-15T10:30:00Z',
    'consent_signature_request_id': 'abc123',
    'consent_source': 'dropbox_sign_embedded',
    'consent_signer_email': 'john@example.com',
    'consent_signer_name': 'John Doe',
    'consent_template_id': 'template_abc123'
})
```

### **⚠️ Error Handling**

#### **Missing Required Fields**
```json
{
  "status": "error",
  "message": "Patient creation failed: Missing required patient data fields: {'email'}",
  "error_type": "validation_error"
}
```

#### **Invalid Field Values**
```json
{
  "status": "error", 
  "message": "Patient creation failed: Invalid email format: invalid-email",
  "error_type": "validation_error"
}
```

#### **Graceful Degradation**
- Invalid optional fields are logged but don't stop processing
- Alternative field names are automatically detected
- Empty fields are safely ignored
- Processing continues with available valid data

### **📊 Webhook Response Example**

#### **Successful Processing**
```json
{
  "status": "success",
  "message": "Consent signed successfully",
  "consent_request_id": "550e8400-e29b-41d4-a716-446655440000",
  "signer_email": "patient@example.com"
}
```

---

### Template Management

#### List Templates

Retrieve a paginated list of all accessible Dropbox Sign templates.

**Endpoint:** `GET /api/consent/templates`

**Authentication:** Required (ADMIN role)

**Query Parameters:**
- `page` (integer, optional): Page number (1-based, default: 1)
- `page_size` (integer, optional): Items per page (1-100, default: 20)
- `account_id` (string, optional): Filter by account ID

**Curl Example:**
```bash
# Basic list
curl -X GET "http://localhost:8000/api/consent/templates" \
  -H "Authorization: Bearer {admin_token}"

# With pagination
curl -X GET "http://localhost:8000/api/consent/templates?page=1&page_size=10" \
  -H "Authorization: Bearer {admin_token}"

# Filter by account
curl -X GET "http://localhost:8000/api/consent/templates?account_id=abc123" \
  -H "Authorization: Bearer {admin_token}"
```

**Response:**
```json
{
  "templates": [
    {
      "template_id": "c940d0b3352d8ac8b8e544680cbe0aec8ed79808",
      "title": "Sylva Health Consent Form",
      "message": "Please review and sign this consent form",
      "signer_roles": [
        {
          "name": "Patient",
          "order": 0
        }
      ],
      "cc_roles": [],
      "documents": [
        {
          "name": "consent_form.pdf",
          "index": 0
        }
      ],
      "custom_fields": [
        {
          "name": "patient_name",
          "type": "text"
        },
        {
          "name": "patient_email", 
          "type": "text"
        }
      ],
      "created_at": "2025-01-15T09:00:00Z",
      "is_embedded": true,
      "is_creator": true
    }
  ],
  "list_info": {
    "num_pages": 5,
    "num_results": 48,
    "page": 1,
    "page_size": 20
  },
  "warnings": []
}
```

#### Get Template Details

Retrieve detailed information about a specific template.

**Endpoint:** `GET /api/consent/templates/{template_id}`

**Authentication:** Required (ADMIN role)

**Path Parameters:**
- `template_id` (string): Dropbox Sign template ID

**Curl Example:**
```bash
curl -X GET "http://localhost:8000/api/consent/templates/c940d0b3352d8ac8b8e544680cbe0aec8ed79808" \
  -H "Authorization: Bearer {admin_token}"
```

**Response:**
```json
{
  "template": {
    "template_id": "c940d0b3352d8ac8b8e544680cbe0aec8ed79808",
    "title": "Sylva Health Consent Form",
    "message": "Please review and sign this consent form",
    "signer_roles": [
      {
        "name": "Patient",
        "order": 0
      }
    ],
    "cc_roles": [],
    "documents": [
      {
        "name": "consent_form.pdf",
        "index": 0,
        "form_fields": [
          {
            "name": "patient_name",
            "type": "text",
            "x": 100,
            "y": 200,
            "width": 200,
            "height": 20
          }
        ]
      }
    ],
    "custom_fields": [
      {
        "name": "patient_name",
        "type": "text"
      },
      {
        "name": "patient_email",
        "type": "text"
      },
      {
        "name": "age",
        "type": "text"
      },
      {
        "name": "submission_date",
        "type": "text"
      }
    ],
    "named_form_fields": [],
    "metadata": {},
    "created_at": "2025-01-15T09:00:00Z",
    "is_embedded": true,
    "is_creator": true
  },
  "warnings": []
}
```

#### Delete Template

Permanently delete a template from Dropbox Sign.

**Endpoint:** `DELETE /api/consent/templates/{template_id}`

**Authentication:** Required (ADMIN role)

**Path Parameters:**
- `template_id` (string): Dropbox Sign template ID

**Curl Example:**
```bash
curl -X DELETE "http://localhost:8000/api/consent/templates/c940d0b3352d8ac8b8e544680cbe0aec8ed79808" \
  -H "Authorization: Bearer {admin_token}"
```

**Response:**
```json
{
  "message": "Template c940d0b3352d8ac8b8e544680cbe0aec8ed79808 deleted successfully"
}
```

**⚠️ Warning:** This action is permanent and cannot be undone. The template will be completely removed from your Dropbox Sign account.

#### Download Template Files

Download template files as binary data (PDF or ZIP format).

**Endpoint:** `GET /api/consent/templates/{template_id}/files`

**Authentication:** Required (ADMIN role)

**Path Parameters:**
- `template_id` (string): Dropbox Sign template ID

**Query Parameters:**
- `file_type` (string, optional): File format - "pdf" or "zip" (default: "pdf")

**Curl Examples:**
```bash
# Download as PDF
curl -X GET "http://localhost:8000/api/consent/templates/c940d0b3352d8ac8b8e544680cbe0aec8ed79808/files?file_type=pdf" \
  -H "Authorization: Bearer {admin_token}" \
  --output template.pdf

# Download as ZIP (contains all documents)
curl -X GET "http://localhost:8000/api/consent/templates/c940d0b3352d8ac8b8e544680cbe0aec8ed79808/files?file_type=zip" \
  -H "Authorization: Bearer {admin_token}" \
  --output template.zip
```

**Response:** Binary file content with appropriate headers:
- **Content-Type:** `application/pdf` or `application/zip`
- **Content-Disposition:** `attachment; filename=template_{template_id}.{file_type}`

#### Get Template as Data URI

Get template files as base64 encoded data URI (PDFs only).

**Endpoint:** `GET /api/consent/templates/{template_id}/files/data-uri`

**Authentication:** Required (ADMIN role)

**Path Parameters:**
- `template_id` (string): Dropbox Sign template ID

**Curl Example:**
```bash
curl -X GET "http://localhost:8000/api/consent/templates/c940d0b3352d8ac8b8e544680cbe0aec8ed79808/files/data-uri" \
  -H "Authorization: Bearer {admin_token}"
```

**Response:**
```json
{
  "data_uri": "data:application/pdf;base64,JVBERi0xLjQKJdPr6eEKMSAwIG9iago8PAovVHlwZSAvQ2F0YWxvZwovUGFnZXMgMiAwIFIKPj4KZW5kb2JqCjIgMCBvYmoKPDwKL1R5cGUgL1BhZ2VzCi9LaWRzIFszIDAgUl0KL0NvdW50IDEKPD4KZW5kb2JqCjMgMCBvYmoKPDwKL1R5cGUgL1BhZ2UK...",
  "expires_at": "2025-01-15T15:00:00Z"
}
```

**Use Cases:**
- Embedding PDFs in web applications
- Preview functionality without downloading
- Client-side PDF processing

#### Get Template File URL

Get a temporary download URL for template files (PDFs only).

**Endpoint:** `GET /api/consent/templates/{template_id}/files/url`

**Authentication:** Required (ADMIN role)

**Path Parameters:**
- `template_id` (string): Dropbox Sign template ID

**Curl Example:**
```bash
curl -X GET "http://localhost:8000/api/consent/templates/c940d0b3352d8ac8b8e544680cbe0aec8ed79808/files/url" \
  -H "Authorization: Bearer {admin_token}"
```

**Response:**
```json
{
  "file_url": "https://api.hellosign.com/v3/template/files/c940d0b3352d8ac8b8e544680cbe0aec8ed79808?expires=1642252800&signature=abc123def456",
  "expires_at": "2025-01-15T15:00:00Z"
}
```

**Use Cases:**
- Direct download links for frontend applications
- Temporary access without server-side proxying
- Sharing template files with external systems

## Workflow

### 🎯 **Updated Consent-First Patient Onboarding (2025)**

#### **Primary User Journey**
1. **Patient Creation** → Frontend creates patient record first with basic information
2. **Consent Initiation** → System initiates consent with link to existing patient
3. **Embedded Signing** → User signs consent form in embedded Dropbox Sign interface (shows email verification only)
4. **Consent Status Update** → Webhook updates consent status to signed
5. **Intake Unlocked** → User can now access and complete detailed intake form
6. **Trial Matching** → Patient-trial matching happens separately (after intake completion)
7. **Seamless Experience** → No email interruption, single continuous workflow

#### **Technical Flow Diagram**
```
[User Input] → [POST /api/patient/create] → [Patient Record Created]
     ↓
[POST /api/consent/initiate] → [Embedded Signing URL with patient_id]
     ↓
[User Signs] → [Dropbox Sign Webhook] → [Consent Status Updated]
     ↓
[GET /api/consent/status] → [Frontend Unlocks Intake] → [POST /api/intake]
```

#### **Key Advantages**
- ✅ **HIPAA Compliant**: Explicit consent before detailed data collection
- ✅ **Improved UX**: No email interruption or external navigation
- ✅ **Higher Conversion**: Seamless in-app experience reduces drop-off
- ✅ **Real-time**: Instant status updates and workflow progression
- ✅ **Data Integrity**: Patient record exists before consent, ensuring data consistency

### 🔧 **Backend Processing Flow**

#### **Consent Webhook Processing**
1. **Webhook Received** → Dropbox Sign sends `signature_request_signed` event
2. **Form Data Extraction** → Extract patient data from consent form fields:
   ```json
   {
     "patient_full_name": "John Doe",
     "patient_email": "john@example.com", 
     "patient_dob": "1985-06-15"
   }
   ```
3. **Consent Status Update** → `ConsentService.process_signed_consent()` marks consent as signed
4. **Frontend Patient Creation** → Frontend creates patient using intake form data
5. **Patient-Consent Linking** → Frontend links patient to consent request after creation

#### **Frontend Integration Points**
1. **Consent Check** → `GET /api/consent/status/{email}` before showing intake
2. **Embedded Signing** → Use `sign_url` from initiate response in iframe
3. **Status Polling** → Check consent completion status for UX updates
4. **Intake Validation** → Backend validates consent exists before accepting intake

### 👥 **Admin Monitoring Flow**
1. **Patient Validation** → Check if patient exists in system
2. **Consent Status Check** → Get detailed consent information via patient ID
3. **Audit Trail Review** → Monitor complete consent and patient creation process
4. **Error Investigation** → Review webhook events and metadata for troubleshooting
5. **Template Management** → Configure and maintain consent form templates

### 📋 **Template Management Flow**
1. **Admin Access** → Admin authentication with appropriate credentials
2. **Template Discovery** → Use list endpoint to browse available Dropbox Sign templates
3. **Template Configuration** → Set up form fields for patient data collection:
   - `patient_full_name` (text field)
   - `patient_email` (text field)
   - `patient_dob` (date field)
4. **Template Operations** → Download, preview, or delete templates as needed
5. **Integration** → Use template IDs in consent workflows

### 🔄 **Error Handling & Recovery**
1. **Consent Failures** → Graceful handling of Dropbox Sign API errors
2. **Webhook Retries** → Automatic retry logic for failed webhook processing
3. **Patient Creation Errors** → Rollback mechanisms for failed patient creation
4. **Status Consistency** → Ensure consent and patient states remain synchronized
5. **Audit Logging** → Complete tracking for compliance and debugging

## Data Models

### ConsentRequest (Consent-First Architecture)
```json
{
  "id": "string (UUID)",
  "patient_id": "string (UUID) | null",  // ← Nullable for consent-first flow
  "template_id": "string (UUID)",
  "envelope_id": "string",
  "status": "preparing|sent|viewed|signed|completed|declined|error",
  "sent_at": "datetime | null",
  "signed_at": "datetime | null", 
  "completed_at": "datetime | null",
  "dropbox_sign_url": "string | null",
  "final_document_url": "string | null",
  "error_message": "string | null",
  "request_metadata": {
    // Consent-First Metadata
    "signer_email": "string",
    "signer_name": "string", 
    "signature_id": "string",
    "created_via": "embedded_signing",
    "test_mode": "boolean",
    "patient_linked_at": "datetime",  // When patient was created and linked
    
    // Form Field Data from Consent
    "response_data": [
      {
        "api_id": "patient_full_name",
        "value": "John Doe"
      },
      {
        "api_id": "patient_email", 
        "value": "john@example.com"
      },
      {
        "api_id": "patient_dob",
        "value": "1985-06-15"
      }
    ],
    
    // Complete Signature Request Data
    "signature_request_final": {
      "signature_request_id": "string",
      "signatures": "array",
      "final_copy_uri": "string"
    },
    
    // Webhook Event History
    "webhook_events": [
      {
        "event_type": "signature_request_signed",
        "timestamp": "datetime",
        "signature_request": "object"
      }
    ]
  },
  "created_at": "datetime"
}
```

### InitiateConsentRequest
```json
{
  "email": "string (valid email)",
  "full_name": "string (min 2 chars, trimmed)",
  "date_of_birth": "string (YYYY-MM-DD format, age 13-120 years)",
  "patient_id": "string (UUID, optional - links consent to existing patient)"
}
```

### InitiateConsentResponse
```json
{
  "sign_url": "string (Dropbox Sign embedded URL)",
  "expires_at": "integer (Unix timestamp) | null",
  "consent_request_id": "string (UUID)",
  "message": "string"
}
```

### ConsentStatusResponse
```json
{
  "email": "string",
  "has_active_consent": "boolean",
  "consent_status": "string | null",
  "consent_request_id": "string | null", 
  "signed_at": "datetime | null",
  "patient_id": "string | null",
  "message": "string"
}
```

**Key Model Changes for Consent-First:**
- ✅ **Nullable patient_id**: ConsentRequest can exist without patient initially
- ✅ **Embedded Metadata**: Tracks signer info, signature ID, and creation method
- ✅ **Form Field Mapping**: Stores consent form responses for patient creation
- ✅ **Patient Linking Timestamp**: Records when patient was created and linked
- ✅ **Enhanced Audit Trail**: Complete webhook and signature request history

### TemplateDetails
```json
{
  "template_id": "string",
  "title": "string",
  "message": "string",
  "signer_roles": [
    {
      "name": "string",
      "order": "integer"
    }
  ],
  "cc_roles": ["string"],
  "documents": [
    {
      "name": "string",
      "index": "integer",
      "form_fields": [
        {
          "name": "string",
          "type": "string",
          "x": "integer",
          "y": "integer", 
          "width": "integer",
          "height": "integer"
        }
      ]
    }
  ],
  "custom_fields": [
    {
  "name": "string",
      "type": "text|checkbox|dropdown"
    }
  ],
  "named_form_fields": ["object"],
  "metadata": "object",
  "created_at": "datetime",
  "is_embedded": "boolean",
  "is_creator": "boolean"
}
```

## Error Responses

### Standard HTTP Error Codes

| Status Code | Description | Example Response |
|-------------|-------------|------------------|
| `400` | Bad Request - Invalid UUID | `{"detail": "Invalid patient ID format: invalid-uuid-123. Must be a valid UUID."}` |
| `401` | Unauthorized | `{"detail": "Not authenticated"}` |
| `403` | Forbidden | `{"detail": "Admin access required"}` |
| `404` | Patient Not Found | `{"detail": "Patient with ID 77192029-4c20-49e6-a4b3-39aa62fda8e3 does not exist"}` |
| `404` | No Consent Request | `{"detail": "No consent request found for patient ID: 3fc6a596-6dd0-4931-a0f5-e9762e10419e. Patient exists but has not been sent a consent form yet."}` |
| `404` | Template Not Found | `{"detail": "Template not found"}` |
| `500` | Internal Server Error | `{"detail": "An unexpected error occurred while retrieving consent status"}` |

### Consent-Specific Error Handling

**Enhanced Error Messages:**
- ✅ **UUID Validation**: Clear error messages for invalid patient ID formats
- ✅ **Patient Existence Check**: Distinguishes between non-existent patients and missing consent requests  
- ✅ **Specific Context**: Error messages include the actual patient ID for easier debugging
- ✅ **Graceful Degradation**: Robust error handling prevents 500 errors for common scenarios

### Dropbox Sign API Errors

| Error Type | Description | Resolution |
|------------|-------------|------------|
| **Invalid API Key** | Authentication failed with Dropbox Sign | Check `DROPBOX_SIGN_API_KEY` environment variable |
| **Template Not Found** | Template ID doesn't exist or no access | Verify template ID and permissions |
| **Rate Limit Exceeded** | Too many API requests | Implement exponential backoff |
| **Account Limit Reached** | Template limit reached | Delete unused templates or upgrade plan |

### Common Error Scenarios

**Template Access Errors:**
```json
{
  "detail": "Failed to get template: Template not found or access denied"
}
```

**API Connection Errors:**
```json
{
  "detail": "Failed to list templates: Connection timeout to Dropbox Sign API"
}
```

**Authentication Errors:**
```json
{
  "detail": "Admin access required"
}
```

## Environment Configuration

### Required Environment Variables
```bash
# Dropbox Sign API Configuration
DROPBOX_SIGN_API_KEY=your_api_key_here
DROPBOX_SIGN_CLIENT_ID=your_client_id_here
DROPBOX_SIGN_CONSENT_TEMPLATE_ID=your_template_id_here

# Optional (defaults provided)
DROPBOX_SIGN_BASE_URL=https://api.hellosign.com/v3
```

### API Rate Limits
- **Dropbox Sign API:** 5000 requests per hour
- **Template Operations:** No specific limits beyond general API limits
- **File Downloads:** Large files may have timeout considerations

## Best Practices

### Consent Status Checking
1. **UUID Validation** - Always validate patient ID format before API calls
2. **Error Handling** - Handle specific error codes (400, 404) appropriately in your frontend
3. **Patient Existence** - Use the detailed error messages to distinguish between different failure scenarios
4. **Response Parsing** - Handle both successful responses and comprehensive error messages

### Template Management
1. **Regular Cleanup** - Delete unused templates to stay within account limits
2. **Backup Important Templates** - Download template files before deletion
3. **Naming Conventions** - Use clear, descriptive template names
4. **Version Control** - Track template changes in external documentation

### Webhook Integration
1. **Signature Verification** - Always verify webhook signatures for security
2. **Idempotency** - Handle duplicate webhook events gracefully
3. **Error Recovery** - Implement retry logic for failed webhook processing
4. **Event Logging** - Log all webhook events for audit and debugging purposes

### Security
1. **Admin Access Only** - Template management is restricted to admin users
2. **API Key Security** - Store Dropbox Sign API key securely
3. **Webhook Verification** - Always verify webhook signatures
4. **File Download Limits** - Implement rate limiting for file downloads

### Performance
1. **Pagination** - Use appropriate page sizes for template lists
2. **Caching** - Consider caching template lists for frequently accessed data
3. **Async Operations** - Large file downloads should be handled asynchronously
4. **Robust Error Handling** - Implement comprehensive error handling with specific status code responses

### Client-Side Implementation
1. **Frontend Error Display** - Show user-friendly messages based on specific error codes
2. **UUID Validation** - Validate UUIDs on the client side before API calls
3. **Loading States** - Handle loading states for consent status checks
4. **Retry Logic** - Implement appropriate retry mechanisms for transient failures 