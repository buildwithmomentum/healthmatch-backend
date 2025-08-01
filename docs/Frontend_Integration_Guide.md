# Frontend Integration Guide: Consent-First Workflow

This document provides comprehensive guidance for frontend developers implementing the consent-first patient onboarding workflow with the Sylva Health backend.

## Overview

The consent-first workflow ensures that patient consent is obtained **before** any detailed health information is collected. This approach provides better compliance, user experience, and data protection.

### Workflow Summary
1. **Patient Creation**: Collect email, name, and date of birth → Create patient record
2. **Consent Initiation**: Use patient data → Request embedded signing URL from backend
3. **Consent Phase**: Use HelloSign Embedded library → Display signing interface → Handle completion events
4. **Post-Consent**: Patient ID available for intake forms → Submit with patient ID from consent

---

## Frontend Responsibilities

### Step 1: Patient Creation Phase

**Frontend must collect:**
- User email address (required)
- User full name (required) 
- Date of birth (required)

**Frontend must call:**
- `POST /api/patient/create` with collected data first

**Frontend must receive:**
- Patient ID from successful patient creation
- Store this patient_id for the consent step

### Step 2: Consent Initiation Phase

**Frontend must call:**
- `POST /api/consent/initiate` with patient data + patient_id

**Frontend must receive:**
- Embedded signing URL from backend
- This sign_url is for use with HelloSign Embedded library (not direct iframe)

**⚠️ IMPORTANT**: The `sign_url` must be used with the **HelloSign Embedded JavaScript library**, not a direct iframe. Direct iframe embedding will not work properly.

### Step 3: HelloSign Embedded Integration

**Frontend must include HelloSign Embedded library:**
```html
<script src="https://app.hellosign.com/js/embedded.js"></script>
```

**Frontend must initialize HelloSign client:**
```javascript
const client = new HelloSign();
```

**Frontend must open signing interface:**
```javascript
client.open(signUrl, {
    clientId: 'YOUR_HELLOSIGN_CLIENT_ID',
    skipDomainVerification: true, // Important for localhost/ngrok testing
    testMode: true // Set to false in production
});
```

**Frontend must handle HelloSign events:**
- `client.on('finish', callback)` - Signing completed successfully
- `client.on('cancel', callback)` - User cancelled signing
- `client.on('error', callback)` - Error occurred during signing

**Frontend must handle backend error responses:**
- Status 409 with `consent_already_signed` type - Show friendly message with signed document link
- Other errors - Display error message to user

**Frontend must store:**
- Patient ID from Step 1 (already available)
- Consent completion status from events

### Post-Consent Phase

**Frontend must unlock:**
- Access to the full intake form
- Prevent access without valid consent

**Frontend must include:**
- Patient ID in all intake form submissions
- Form version identifier

**Frontend must submit:**
- `POST /api/intake` with patient_id and responses

**Frontend must display:**
- Success/error messages from intake submission
- Progress confirmation to user

---

## Backend API Contracts

### 1. Consent Initiation Endpoint

**Endpoint:** `POST /api/consent/initiate`

**Purpose:** Initialize embedded signing process for patient consent

**Request Schema:**
```json
{
  "email": "user@example.com",
  "full_name": "John Doe",
  "date_of_birth": "1990-01-15",
  "patient_id": "550e8400-e29b-41d4-a716-446655440000"
}
```

**Request Validation:**
- `email`: Valid email format (RFC 5322 compliant)
- `full_name`: Non-empty string, minimum 2 characters
- `date_of_birth`: Valid date in YYYY-MM-DD format
- `patient_id`: UUID from patient creation step

**Response Schema (Success - 200):**
```json
{
  "sign_url": "https://app.hellosign.com/editor/embeddedSign?signature_id=abc123...",
  "expires_at": 1640995200,
  "consent_request_id": "550e8400-e29b-41d4-a716-446655440000",
  "message": "Embedded signing URL generated successfully"
}
```

**Response Fields:**
- `sign_url`: **IFRAME-ONLY** URL for embedded signing (string) - ⚠️ **DO NOT** open directly in browser
- `expires_at`: Unix timestamp when URL expires (integer, optional)

**⚠️ CRITICAL**: The `sign_url` must be used in an iframe element. Opening it directly in a browser will fail with "Missing parameter: client_id" error.

**Error Responses:**
```json
// 400 Bad Request - Validation Error
{
  "detail": [
    {
      "type": "value_error",
      "loc": ["body", "email"],
      "msg": "field required",
      "input": null
    }
  ]
}

// 422 Unprocessable Entity - Invalid Data
{
  "detail": "Invalid email format"
}

// 500 Internal Server Error - Dropbox Sign API Error
{
  "detail": "Failed to create embedded signing session"
}
```

### 2. Consent Status Check Endpoint (Optional)

**Endpoint:** `GET /api/consent/status/{email}`

**Purpose:** Check current consent status for an email address

**Parameters:**
- `email`: Email address (path parameter)

**Response Schema (Success - 200):**
```json
{
  "email": "user@example.com",
  "status": "signed",
  "patient_id": "550e8400-e29b-41d4-a716-446655440000",
  "signed_at": "2025-01-15T10:30:00Z",
  "expires_at": 1640995200
}
```

**Status Values:**
- `"pending"`: Consent requested but not yet signed
- `"signed"`: Consent successfully signed and completed
- `"expired"`: Consent request expired
- `"not_found"`: No consent request exists for this email

### 3. Intake Submission Endpoint

**Endpoint:** `POST /api/intake`

**Purpose:** Submit intake form responses for existing consented patient

The intake endpoint supports **two submission approaches**: static (hardcoded) and dynamic (question ID-based) form submissions.

#### Option A: Static Form Submission (Legacy)

For hardcoded forms with predefined field names:

**Request Schema:**
```json
{
  "patient_id": "550e8400-e29b-41d4-a716-446655440000",
  "form_version_id": "f47ac10b-58cc-4372-a567-0e02b2c3d479",
  "submitted_at": "2025-01-15T14:12:00Z",
  "user_id": "user_abc123",
  "responses": {
    "age": 27,
    "zip_code": "90001",
    "diagnosed_conditions": ["Major Depressive Disorder", "Generalized Anxiety Disorder"],
    "psychiatric_medications": ["SSRI (e.g., Prozac, Zoloft)"],
    "treatment_goals": "I hope to find relief from my depression symptoms"
  }
}
```

#### Option B: Dynamic Form Submission (Recommended)

For dynamically rendered forms using question IDs:

**Request Schema:**
```json
{
  "patient_id": "550e8400-e29b-41d4-a716-446655440000",
  "form_version_id": "f47ac10b-58cc-4372-a567-0e02b2c3d479",
  "submitted_at": "2025-01-15T14:12:00Z",
  "user_id": "user_abc123",
  "responses": {
    "a1b2c3d4-e5f6-7890-abcd-ef1234567890": 27,
    "b2c3d4e5-f6g7-8901-bcde-f23456789012": "90001",
    "c3d4e5f6-g7h8-9012-cdef-345678901234": ["Major Depressive Disorder", "Generalized Anxiety Disorder"],
    "d4e5f6g7-h8i9-0123-defg-456789012345": ["SSRI (e.g., Prozac, Zoloft)"],
    "e5f6g7h8-i9j0-1234-efgh-567890123456": "I hope to find relief from my depression symptoms"
  }
}
```

**Key Differences:**
- **Static**: Uses predefined field names as response keys
- **Dynamic**: Uses question IDs as response keys
- **Both**: Use `form_version_id` (UUID) to identify the form version

**Required Fields:**
- `patient_id`: UUID from consent process (required)
- `form_version_id`: UUID of the form version (required)
- `responses`: Dynamic object with intake data (required)

**Optional Fields:**
- `submitted_at`: Timestamp (auto-generated if not provided)
- `user_id`: User identifier for tracking

**Response Schema (Success - 200):**
```json
{
  "patient_id": "550e8400-e29b-41d4-a716-446655440000",
  "responses_stored": 25,
  "form_version": "sylva_intake_v1", 
  "submitted_at": "2025-01-15T14:12:00Z",
  "message": "Form submitted successfully"
}
```

**Error Responses:**
```json
// 400 Bad Request - Missing patient_id
{
  "detail": "patient_id is required for intake submission"
}

// 403 Forbidden - No valid consent
{
  "detail": "Patient has not completed required consent process"
}

// 404 Not Found - Patient not found  
{
  "detail": "Patient not found"
}

// 422 Unprocessable Entity - Invalid data
{
  "detail": [
    {
      "type": "uuid_parsing",
      "loc": ["body", "patient_id"],
      "msg": "Input should be a valid UUID"
    }
  ]
}
```

---

## Dynamic Form Management

For dynamic form rendering, the backend provides a comprehensive form management system that allows you to fetch form definitions and render forms dynamically.

### 4. Get Form Definition Endpoint

**Endpoint:** `GET /api/forms/form-versions/{version_id}`

**Purpose:** Fetch form structure for dynamic rendering (PUBLIC endpoint - no authentication required)

**Parameters:**
- `version_id`: UUID of the form version to retrieve

**Response Schema (Success - 200):**
```json
{
  "id": "f47ac10b-58cc-4372-a567-0e02b2c3d479",
  "form_id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
  "version_number": 1,
  "form_version": "sylva_intake_v1",
  "status": "active",
  "questions": [
    {
      "question_id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
      "text": "What is your age?",
      "question_type": "number",
      "required": true,
      "display_order": 1,
      "validation_rules": {
        "min_value": 18,
        "max_value": 120
      },
      "options": null
    },
    {
      "question_id": "b2c3d4e5-f6g7-8901-bcde-f23456789012",
      "text": "What is your zip code?",
      "question_type": "text",
      "required": true,
      "display_order": 2,
      "validation_rules": {
        "pattern": "^[0-9]{5}$"
      },
      "options": null
    },
    {
      "question_id": "c3d4e5f6-g7h8-9012-cdef-345678901234",
      "text": "Have you been diagnosed with any of the following conditions?",
      "question_type": "multiple_choice",
      "required": true,
      "display_order": 3,
      "validation_rules": null,
      "options": [
        "Major Depressive Disorder",
        "Generalized Anxiety Disorder",
        "Bipolar Disorder",
        "PTSD",
        "None of the above"
      ]
    }
  ]
}
```

**Question Types:**
- `text`: Single-line text input
- `textarea`: Multi-line text input
- `number`: Numeric input
- `single_choice`: Radio buttons (single selection)
- `multiple_choice`: Checkboxes (multiple selections)
- `boolean`: Yes/No checkbox
- `date`: Date picker

**Error Responses:**
```json
// 404 Not Found - Form version not found
{
  "detail": "Form version not found"
}

// 400 Bad Request - Invalid UUID
{
  "detail": "Invalid form version ID format"
}
```

**Frontend Implementation:**
1. Fetch form definition from the endpoint
2. Render form fields based on `question_type` and `options`
3. Use `question_id` as form field identifiers
4. Submit responses using question IDs as keys in the intake endpoint

**Backend Processing**: The intake service automatically maps question responses to standardized intake fields using intelligent text matching, so both static and dynamic submissions result in the same structured patient data.

---

## Integration Flow Diagram

```
┌─────────────────┐    ┌──────────────────┐    ┌─────────────────┐
│   Pre-Consent   │───▶│   Consent Phase   │───▶│  Post-Consent   │
│                 │    │                  │    │                 │
│ • Collect Email │    │ • Embedded Sign  │    │ • Unlock Form   │
│ • Collect Name  │    │ • Handle Events  │    │ • Submit Intake │
│ • Collect DOB   │    │ • Store Patient  │    │ • Show Results  │
│ • Call Initiate │    │                  │    │                 │
└─────────────────┘    └──────────────────┘    └─────────────────┘
```

## Technical Implementation Notes

### Iframe Implementation Requirements

**MANDATORY**: The `sign_url` must be embedded in an iframe. Here's the correct implementation:

```html
<!-- Correct Implementation -->
<iframe 
  id="dropbox-sign-iframe"
  src="{sign_url_from_backend_response}"
  width="100%" 
  height="600"
  frameborder="0">
</iframe>
```

**React Example:**
```jsx
const ConsentSigning = ({ signUrl }) => {
  return (
    <iframe
      src={signUrl}
      width="100%"
      height="600"
      frameBorder="0"
      title="Dropbox Sign Consent Form"
    />
  );
};
```

**❌ WRONG**: Do not open `sign_url` directly:
```javascript
// This WILL FAIL with "Missing parameter: client_id"
window.open(signUrl, '_blank');
window.location.href = signUrl;
```

### Iframe Security Considerations
- Verify message origins from Dropbox Sign domains (`hellosign.com`, `dropboxsign.com`)
- Implement proper CSP (Content Security Policy) headers
- Handle iframe loading states and errors gracefully

### Patient ID Management
- Store patient ID securely in browser session/state
- Include patient ID in all subsequent API calls
- Clear patient ID on session end or logout

### Error Handling Best Practices
- Implement retry logic for network failures
- Provide clear user feedback for all error states
- Log errors for debugging while protecting user privacy

### UI/UX Recommendations
- Show clear progress indicators through each phase
- Provide informative loading states during API calls
- Display helpful error messages with next steps
- Ensure mobile-responsive design for iframe content

---

## State Management Guidelines

### Frontend State Requirements

**Pre-Consent State:**
- User email and full name inputs
- Form validation status
- Loading/submission state
- Error messages

**Consent Phase State:**
- Embedded signing URL
- Iframe loading status
- Consent completion status
- Patient ID (once received)

**Post-Consent State:**
- Patient ID (required for intake)
- Form unlock status
- Intake form data
- Submission status

### Recommended State Flow

1. **Initial State**: Show email/name collection form
2. **Loading State**: "Preparing consent form..." during API call
3. **Signing State**: Display embedded iframe, show "Please sign to continue"
4. **Processing State**: "Processing your signature..." while webhook processes
5. **Complete State**: "Consent complete! You may now fill out the intake form"
6. **Intake State**: Unlocked form with patient ID ready for submission

---

## Security and Privacy Considerations

### Data Protection
- Never store patient data in browser localStorage permanently
- Clear sensitive data on page refresh or navigation
- Use secure session storage for temporary patient ID storage
- Implement proper HTTPS for all communications

### HIPAA Compliance Notes
- Patient data is only collected after explicit consent
- All data transmission uses encrypted HTTPS
- Patient ID serves as secure identifier linking consent to intake
- No PHI is stored client-side beyond session requirements

### Iframe Security
- Implement Content Security Policy (CSP) to restrict iframe sources
- Validate all message events from iframe origins
- Handle iframe sandboxing appropriately for Dropbox Sign domains

---

## Testing and Validation

### Pre-Production Testing
- Test with Dropbox Sign test mode enabled
- Verify all error scenarios and edge cases
- Test mobile responsiveness of iframe content
- Validate HIPAA compliance requirements

### Error Scenarios to Test
1. **Network failures** during consent initiation
2. **Invalid email/name** format validation
3. **Expired signing URLs** handling
4. **Iframe loading failures** graceful degradation
5. **Patient ID retrieval delays** via polling
6. **Intake submission without valid consent** prevention

### Integration Validation Checklist
- [ ] Email/name validation works correctly
- [ ] Consent initiation API call succeeds
- [ ] Embedded iframe loads and displays properly
- [ ] Signing completion events are handled
- [ ] Patient ID is received and stored
- [ ] Intake form unlocks only after consent
- [ ] Intake submission includes patient ID
- [ ] Error states display helpful messages
- [ ] Mobile responsiveness is maintained
- [ ] Security considerations are implemented

---

## Support and Troubleshooting

### Common Issues

**Issue: "Missing parameter: client_id" error when opening sign_url**
- **Cause**: Attempting to open `sign_url` directly in browser instead of iframe
- **Solution**: Use the URL only in an iframe element as shown in implementation examples
- **Remember**: The URL is designed for embedded signing, not direct navigation

**Issue: Iframe not loading**
- **Solution**: Check CSP headers and allowed iframe sources
- **Check**: Verify signing URL is valid and not expired

**Issue: Patient ID not received**
- **Solution**: Implement polling mechanism for status check endpoint
- **Check**: Verify webhook processing is working correctly

**Issue: Intake form shows "no consent" error**
- **Solution**: Ensure patient ID is properly stored and included in request
- **Check**: Verify consent status via status endpoint

**Issue: Mobile responsiveness problems**
- **Solution**: Implement responsive iframe sizing and viewport handling
- **Check**: Test on various mobile devices and screen sizes

### Backend Dependencies
- Ensure Dropbox Sign webhook endpoint is configured and accessible
- Verify environment variables are properly set for Dropbox Sign integration
- Confirm database migrations for nullable patient_id are applied
- Test webhook signature verification is working

### Monitoring and Logging
- Log all API calls for debugging (without sensitive data)
- Monitor iframe loading success rates
- Track consent completion rates and dropoff points
- Alert on error rate increases or webhook failures