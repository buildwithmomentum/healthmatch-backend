# Comprehensive Backend Implementation Plan: Consent-First Workflow

This document provides a detailed, task-based technical plan for transforming the backend from an intake-first to a consent-first architecture. Each task includes subtasks, clear goals, and integration points between frontend and backend.

---

## **Current vs. Proposed Architecture Analysis**

### **Current Flow Problems**
1. **Patient Creation**: Happens in `IntakeService.submit_intake_form()` - creates patient from intake form data
2. **Consent Trigger**: After patient creation, `ConsentService.trigger_consent_for_patient()` sends email-based signature request
3. **Data Collection**: All patient data comes from intake form before consent
4. **Tight Coupling**: Intake service directly calls consent service after patient creation
5. **UX Issues**: User receives consent via email, must leave the application

### **Proposed Flow Benefits**
1. **Consent First**: Patient data creation only after consent signature
2. **Embedded Signing**: Seamless in-app signing experience
3. **Service Decoupling**: Clear separation of concerns
4. **Improved UX**: No email interruption, single workflow
5. **Better Compliance**: Data collection only after explicit consent

---

## **System Flow Diagrams**

### **Current System Flow**
```mermaid
sequenceDiagram
    participant U as User
    participant FE as Frontend
    participant BE as Backend
    participant DB as Database
    participant DS as Dropbox Sign

    U->>FE: Fills intake form
    FE->>BE: POST /api/intake (with all patient data)
    BE->>DB: Create Patient record
    BE->>DB: Create PatientResponse records
    BE->>DS: Send consent email
    DS->>U: Email with consent link
    U->>DS: Signs consent (external)
    DS->>BE: Webhook notification
    BE->>DB: Update consent status
    BE->>BE: Trigger matching
```

### **Proposed New Flow**
```mermaid
sequenceDiagram
    participant U as User
    participant FE as Frontend
    participant BE as Backend
    participant DB as Database
    participant DS as Dropbox Sign

    U->>FE: Provides email & name
    FE->>BE: POST /api/consent/initiate
    BE->>DS: Create embedded signing URL
    DS->>BE: Return signing URL
    BE->>FE: Return signing URL
    FE->>U: Display embedded consent form
    U->>DS: Signs consent (embedded)
    DS->>BE: Webhook with form data
    BE->>DB: Create Patient record (from consent data)
    BE->>DB: Create ConsentRequest record
    FE->>U: Unlock intake form
    U->>FE: Fills detailed intake form
    FE->>BE: POST /api/intake (with patient_id)
    BE->>DB: Create PatientResponse records only
    BE->>BE: Trigger matching
```

---

## **Task 1: Database Schema and Environment Setup**

**Goal**: Prepare the database and environment for the new consent-first workflow.

### **Subtask 1.1: Update Database Schema**
- **File**: `app/models/consent.py`
- **Change**: Make `patient_id` nullable in `ConsentRequest` model
- **Reason**: Consent requests will be created before patients exist
- **Migration Command**: 
  ```bash
  alembic revision --autogenerate -m "Make patient_id nullable in consent_requests"
  alembic upgrade head
  ```

### **Subtask 1.2: Install Dependencies**
- **Action**: Install Dropbox Sign SDK
  ```bash
  pip install dropbox-sign
  ```
- **Update**: `requirements.txt`

### **Subtask 1.3: Environment Configuration**
- **File**: `app/utils/config.py`
- **Add Variables**:
  ```python
  DROPBOX_SIGN_API_KEY: str
  DROPBOX_SIGN_CLIENT_ID: str
  DROPBOX_SIGN_CONSENT_TEMPLATE_ID: str
  ```
- **File**: `.env`
  ```env
  DROPBOX_SIGN_API_KEY="your_api_key"
  DROPBOX_SIGN_CLIENT_ID="your_client_id"
  DROPBOX_SIGN_CONSENT_TEMPLATE_ID="your_template_id"
  ```

### **Subtask 1.4: Manual Dropbox Sign Template Configuration**
- **Platform**: Dropbox Sign Dashboard
- **Actions**:
  1. Create template with consent document
  2. Add signer role named "Patient"
  3. Configure form fields with API IDs:
     - `patient_full_name` (text field)
     - `patient_email` (text field) 
     - `patient_dob` (date field)
  4. Save template and note Template ID

---

## **Task 2: Create Patient Service (New Service)**

**Goal**: Abstract patient creation logic into a dedicated, reusable service.

### **Subtask 2.1: Create Patient Service File**
- **File**: `app/features/patient/service.py` (new file)
- **Purpose**: Centralize patient creation logic
- **Key Method**: `create_patient_from_consent(db, consent_data)`

### **Subtask 2.2: Implement Patient Creation Logic**
- **Method**: Extract patient data from Dropbox Sign form fields
- **Security**: Use existing encryption for PHI data
- **Validation**: Check for duplicate patients by email
- **Return**: Created Patient object

### **Subtask 2.3: Update Patient Model (if needed)**
- **File**: `app/models/patient.py`
- **Review**: Ensure fields populated later (from intake) are nullable
- **Migration**: Generate if schema changes needed

---

## **Task 3: Refactor Consent Service**

**Goal**: Transform consent service from post-patient to pre-patient flow with embedded signing.

### **Subtask 3.1: Remove Old Flow Logic**
- **File**: `app/features/consent/consent_service.py`
- **Remove**: `trigger_consent_for_patient()` method
- **Remove**: Email-based signature request logic

### **Subtask 3.2: Implement Embedded Signing Logic**
- **Method**: `initiate_embedded_signing(db, email, name)`
- **API Calls**: 
  1. `create_embedded_with_template`
  2. `embedded_sign_url`
- **Database**: Create ConsentRequest without patient_id
- **Return**: Signing URL for frontend

### **Subtask 3.3: Add Webhook Processing Method**
- **Method**: `process_signed_consent(db, signature_request, patient_id)`
- **Purpose**: Update ConsentRequest after patient creation
- **Actions**: Set patient_id, status, timestamps, document URL

### **Subtask 3.4: Create API Schemas**
- **File**: `app/features/consent/schema.py`
- **Add**:
  ```python
  class InitiateConsentRequest(BaseModel):
      email: EmailStr
      full_name: str

  class InitiateConsentResponse(BaseModel):
      sign_url: str
      expires_at: Optional[int]
  ```

---

## **Task 4: Create New Consent Endpoint**

**Goal**: Provide frontend with embedded signing capability.

### **Subtask 4.1: Create Initiation Endpoint**
- **File**: `app/features/consent/router.py`
- **Endpoint**: `POST /api/consent/initiate`
- **Input**: Email and full name
- **Output**: Embedded signing URL
- **Frontend Integration**: Returns URL for iframe embedding

### **Subtask 4.2: Add Status Check Endpoint (Optional)**
- **Endpoint**: `GET /api/consent/status/{email}`
- **Purpose**: Allow frontend to poll consent status
- **Output**: Current consent status for email

### **Frontend Work for Task 4**:
- **Receives**: Signing URL from initiation endpoint
- **Displays**: Embedded iframe with Dropbox Sign form
- **Handles**: Signing completion events
- **Unlocks**: Intake form after successful signing

---

## **Task 5: Overhaul Webhook Handler**

**Goal**: Process signed consent forms and orchestrate patient creation.

### **Subtask 5.1: Update Webhook Security**
- **File**: `app/features/consent/webhook_handler.py`
- **Add**: HMAC signature verification (currently commented out)
- **Security**: Verify all webhooks are from Dropbox Sign

### **Subtask 5.2: Implement New Webhook Logic**
- **Event**: `signature_request_signed`
- **Process**:
  1. Extract form field data from `response_data`
  2. Call `PatientService.create_patient_from_consent()`
  3. Call `ConsentService.process_signed_consent()`
  4. Always return 200 OK to Dropbox Sign

### **Subtask 5.3: Handle Form Field Mapping**
- **Mapping**: API IDs to patient data
  ```python
  {
      'patient_full_name': full_name,
      'patient_email': email,
      'patient_dob': date_of_birth
  }
  ```

### **Frontend Work for Task 5**:
- **Receives**: Real-time updates when consent is signed
- **Updates**: UI to show consent completion
- **Enables**: Access to full intake form

---

## **Task 6: Refactor Intake Service (Major Changes)**

**Goal**: Remove patient creation logic and add consent verification.

### **Subtask 6.1: Remove Patient Creation Logic**
- **File**: `app/features/intake/service.py`
- **Remove**: `_create_patient_with_phi()` method
- **Remove**: All patient creation in `submit_intake_form()`
- **Remove**: PHI extraction logic (now comes from consent)

### **Subtask 6.2: Update Intake Schema**
- **File**: `app/features/intake/schema.py`
- **Modify**: `IntakeSubmission` to require `patient_id`
  ```python
  class IntakeSubmission(BaseModel):
      patient_id: UUID  # Required - from consent process
      form_version: str
      responses: Dict[str, Any]
  ```

### **Subtask 6.3: Add Consent Verification**
- **Logic**: Check patient exists and has signed consent
- **Query**: Verify ConsentRequest status is 'signed' or 'completed'
- **Error**: HTTP 403 if no valid consent found

### **Subtask 6.4: Simplify Response Storage**
- **Keep**: `_store_patient_responses()` method
- **Change**: Remove patient creation, only store responses
- **Trigger**: Matching process after response storage

### **Frontend Work for Task 6**:
- **Sends**: `patient_id` obtained from consent process
- **Validates**: User has completed consent before form access
- **Submits**: Only detailed intake responses, not basic info

---

## **Task 7: Frontend Integration Points**

**Goal**: Define clear contracts between frontend and backend.

### **Frontend Responsibilities**:

#### **Pre-Consent Phase**:
- **Collects**: User email and full name
- **Calls**: `POST /api/consent/initiate`
- **Receives**: Embedded signing URL
- **Displays**: Dropbox Sign iframe

#### **Consent Phase**:
- **Embeds**: Signing interface in application
- **Handles**: Signing completion events
- **Stores**: Patient ID from successful consent
- **Updates**: UI to show consent status

#### **Post-Consent Phase**:
- **Unlocks**: Full intake form access
- **Includes**: Patient ID in intake submission
- **Submits**: `POST /api/intake` with patient_id
- **Displays**: Success/error messages

### **Backend API Contracts**:

#### **Consent Initiation**:
```json
POST /api/consent/initiate
Request: {
  "email": "user@example.com", 
  "full_name": "John Doe"
}
Response: {
  "sign_url": "https://app.hellosign.com/editor/embeddedSign?signature_id=...",
  "expires_at": 1640995200
}
```

#### **Intake Submission**:
```json
POST /api/intake
Request: {
  "patient_id": "uuid-from-consent",
  "form_version": "sylva_intake_v1",
  "responses": { ... }
}
Response: {
  "patient_id": "uuid",
  "responses_stored": 25,
  "message": "Form submitted successfully"
}
```

---

## **Task 8: Remove Old Consent Trigger**

**Goal**: Clean up legacy code that triggers consent after intake.

### **Subtask 8.1: Remove Consent Trigger from Intake**
- **File**: `app/features/intake/service.py`
- **Remove**: Import of ConsentService
- **Remove**: `trigger_consent_for_patient()` call
- **Remove**: Consent-related error handling

### **Subtask 8.2: Update Webhook Matching Trigger**
- **File**: `app/features/consent/webhook_handler.py`
- **Current**: Matching triggered on consent signing
- **Keep**: This logic (matching after consent is correct)
- **Update**: Use new patient ID from consent process

---

## **Task 9: Testing and Validation**

**Goal**: Ensure new flow works correctly in test mode.

### **Subtask 9.1: Configure Test Mode**
- **Setting**: `test_mode=True` in Dropbox Sign API calls
- **Environment**: Use test API keys
- **Templates**: Create test templates with form fields

### **Subtask 9.2: End-to-End Testing**
- **Flow**: Email → Consent → Patient Creation → Intake → Matching
- **Validation**: All database records created correctly
- **Security**: Webhook verification working

### **Subtask 9.3: Error Handling**
- **Consent Failures**: Handle Dropbox Sign API errors
- **Validation Errors**: Missing patient_id in intake
- **Duplicate Handling**: Same email multiple consent attempts

---

## **Implementation Order and Dependencies**

```mermaid
graph TD
    A[Task 1: Database & Environment] --> B[Task 2: Patient Service]
    A --> C[Task 3: Consent Service Refactor]
    B --> D[Task 4: New Consent Endpoint]
    C --> D
    D --> E[Task 5: Webhook Handler]
    B --> E
    E --> F[Task 6: Intake Service Refactor]
    F --> G[Task 7: Frontend Integration]
    G --> H[Task 8: Cleanup Old Code]
    H --> I[Task 9: Testing & Validation]
```

---

## **Success Criteria**

1. ✅ **Database Migration**: ConsentRequest.patient_id is nullable
2. ✅ **New Endpoint**: `POST /api/consent/initiate` returns signing URL
3. ✅ **Embedded Signing**: Frontend can display Dropbox Sign iframe
4. ✅ **Patient Creation**: Webhook creates patient from consent data
5. ✅ **Intake Validation**: Intake requires existing patient with consent
6. ✅ **Response Storage**: Patient responses stored correctly
7. ✅ **Matching Integration**: Trial matching triggered after intake
8. ✅ **Old Code Removed**: No patient creation in intake service

This plan transforms the system into a compliant, user-friendly, consent-first architecture while maintaining all existing functionality. 