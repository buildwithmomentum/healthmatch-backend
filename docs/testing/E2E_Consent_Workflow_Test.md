# End-to-End Testing Guide: Consent-First Workflow

This guide provides step-by-step instructions to test the complete consent-first patient onboarding workflow. This process simulates the entire user journey, from initial consent to final intake submission.

**Testing requires two main tools:**
- **Postman**: For making organized API requests.
- **cURL**: For command-line based testing.

---

## The 4-Step Testing Flow

The end-to-end test consists of four main steps that must be performed in order:

1.  **Create Patient**: Create a patient record first with basic information.
2.  **Initiate Consent**: Use the patient_id to request a signing URL from the backend.
3.  **Simulate Webhook**: Manually trigger the webhook that Dropbox Sign would send after a successful signature.
4.  **Submit Intake Form**: Use the `patient_id` from step 1 to submit the detailed intake form.

---

### **Step 1: Create Patient Record**

First, create a patient record with basic information. This matches the actual frontend workflow.

#### **Postman Setup**

1.  **Method**: `POST`
2.  **URL**: `http://localhost:8000/api/patient/create`
3.  **Body**:
    -   Select `raw` and `JSON`.
    -   Enter the following JSON payload:
        ```json
        {
          "email": "test.patient.123@example.com",
          "full_name": "Test Patient",
          "date_of_birth": "1990-01-15"
        }
        ```
4.  **Action**: Click "Send".

#### **cURL Command**

```bash
curl --location --request POST 'http://localhost:8000/api/patient/create' \
--header 'Content-Type: application/json' \
--data-raw '{
    "email": "test.patient.123@example.com",
    "full_name": "Test Patient",
    "date_of_birth": "1990-01-15"
}'
```

#### **Expected Response (Success)**

You will receive a response containing the patient_id:

```json
{
    "patient_id": "a7b8c9d0-e1f2-a3b4-c5d6-e7f8a9b0c1d2",
    "email": "test.patient.123@example.com",
    "full_name": "Test Patient",
    "date_of_birth": "1990-01-15",
    "created_at": "2024-07-31T12:00:00.000Z"
}
```

**➡️ Key Action**: **Copy the `patient_id`** from the response. This will be used in the next step.

---

### **Step 2: Initiate Consent & Get Signing URL**

Now use the patient_id to initiate the consent process and get a signing URL.

#### **Postman Setup**

1.  **Method**: `POST`
2.  **URL**: `http://localhost:8000/api/consent/initiate`
3.  **Body**:
    -   Select `raw` and `JSON`.
    -   **Important**: Paste the `patient_id` you copied from Step 1.
    -   Enter the following JSON payload:
        ```json
        {
          "email": "test.patient.123@example.com",
          "full_name": "Test Patient",
          "date_of_birth": "1990-01-15",
          "patient_id": "PASTE_YOUR_PATIENT_ID_HERE"
        }
        ```
4.  **Action**: Click "Send".

#### **cURL Command**

**Important**: Replace `PASTE_YOUR_PATIENT_ID_HERE` with the actual `patient_id` from Step 1.

```bash
curl --location --request POST 'http://localhost:8000/api/consent/initiate' \
--header 'Content-Type: application/json' \
--data-raw '{
    "email": "test.patient.123@example.com",
    "full_name": "Test Patient",
    "date_of_birth": "1990-01-15",
    "patient_id": "PASTE_YOUR_PATIENT_ID_HERE"
}'
```

#### **Expected Response (Success)**

You will receive a response containing the signing URL and its expiration.

```json
{
    "sign_url": "https://app.hellosign.com/editor/embeddedSign?signature_id=a1b2c3d4e5f6...",
    "expires_at": 1678886400,
    "consent_request_id": "238548f5-fb4f-4ecf-aa17-dc63e7a03b4e",
    "message": "Embedded signing URL generated successfully"
}
```

**➡️ Key Action**: **Copy the `signature_id`** from the `sign_url` (in the example above, it is `a1b2c3d4e5f6...`). This ID is the `envelope_id` and will be used in the next step.

**⚠️ IMPORTANT NOTE**: Do **NOT** click the `sign_url` directly in your browser! The URL is designed for use with the HelloSign Embedded JavaScript library, not direct browser navigation. For testing purposes, we simulate the webhook instead of actual signing.

---

### **Step 3: Simulate the "Signature Signed" Webhook**

This is the most critical step. Instead of actually signing, you will manually POST a simulated payload to the webhook endpoint. This mimics Dropbox Sign notifying our backend that the consent form was signed, which in turn triggers patient creation.

**Why simulate instead of actual signing?**
- The `sign_url` from Step 2 requires HelloSign Embedded JavaScript library (frontend implementation)
- Opening it directly in browser fails with "Missing parameter: client_id" error
- For backend testing, we simulate the webhook that Dropbox Sign would send after successful signing
- This allows us to test the complete workflow without frontend integration

#### **Postman Setup**

1.  **Method**: `POST`
2.  **URL**: `http://localhost:8000/api/consent/webhooks/consent`
3.  **Body**:
    -   Select `raw` and `JSON`.
    -   **Important**: Paste the `signature_id` you copied from Step 2 into the `signature_request_id` field in the JSON below.
    -   Enter the following JSON payload:
        ```json
        {
            "event": {
                "event_type": "signature_request_signed",
                "event_time": "1678886000"
            },
            "signature_request": {
                "signature_request_id": "PASTE_YOUR_SIGNATURE_ID_HERE",
                "response_data": [
                    {
                        "api_id": "patient_full_name",
                        "value": "Test Patient"
                    },
                    {
                        "api_id": "patient_email",
                        "value": "test.patient.123@example.com"
                    },
                    {
                        "api_id": "patient_dob",
                        "value": "1990-05-15"
                    }
                ]
            }
        }
        ```
4.  **Action**: Click "Send".

#### **cURL Command**

**Important**: Replace `PASTE_YOUR_SIGNATURE_ID_HERE` with the actual `signature_id` from Step 2.

```bash
curl --location --request POST 'http://localhost:8000/api/consent/webhooks/consent' \
--header 'Content-Type: application/json' \
--data-raw '{
    "event": {
        "event_type": "signature_request_signed",
        "event_time": "1678886000"
    },
    "signature_request": {
        "signature_request_id": "PASTE_YOUR_SIGNATURE_ID_HERE",
        "response_data": [
            { "api_id": "patient_full_name", "value": "Test Patient" },
            { "api_id": "patient_email", "value": "test.patient.123@example.com" },
            { "api_id": "patient_dob", "value": "1990-05-15" }
        ]
    }
}'
```

#### **Expected Response (Success)**

The response will confirm that the consent was signed successfully. The patient already exists from Step 1.

```json
{
    "status": "success",
    "message": "Consent signed successfully", 
    "consent_request_id": "238548f5-fb4f-4ecf-aa17-dc63e7a03b4e",
    "signer_email": "test.patient.123@example.com",
    "patient_id": "a7b8c9d0-e1f2-a3b4-c5d6-e7f8a9b0c1d2"
}
```

**➡️ Key Action**: The `patient_id` is the same one from Step 1. You can use either one for the final step.

---

### **Step 4: Submit the Intake Form**

Now that the patient exists and has a valid consent record, you can submit their detailed intake responses.

#### **Postman Setup**

1.  **Method**: `POST`
2.  **URL**: `http://localhost:8000/api/intake`
3.  **Body**:
    -   Select `raw` and `JSON`.
    -   **Important**: Paste the `patient_id` you copied from Step 1 (or Step 3) into the `patient_id` field in the JSON below.
    -   Enter the following JSON payload:
        ```json
        {
          "patient_id": "PASTE_YOUR_PATIENT_ID_HERE",
          "form_version": "sylva_intake_v1",
          "responses": {
            "age": 32,
            "zip_code": "90210",
            "diagnosed_conditions": ["Major Depressive Disorder"],
            "treatment_goals": "Find relief from symptoms."
          }
        }
        ```
4.  **Action**: Click "Send".

#### **cURL Command**

**Important**: Replace `PASTE_YOUR_PATIENT_ID_HERE` with the actual `patient_id` from Step 1 (or Step 3).

```bash
curl --location --request POST 'http://localhost:8000/api/intake' \
--header 'Content-Type: application/json' \
--data-raw '{
    "patient_id": "PASTE_YOUR_PATIENT_ID_HERE",
    "form_version": "sylva_intake_v1",
    "responses": {
        "age": 32,
        "zip_code": "90210",
        "diagnosed_conditions": ["Major Depressive Disorder"],
        "treatment_goals": "Find relief from symptoms."
    }
}'
```

#### **Expected Response (Success)**

The response confirms that the intake data was successfully stored.

```json
{
    "patient_id": "a7b8c9d0-e1f2-a3b4-c5d6-e7f8a9b0c1d2",
    "responses_stored": 4,
    "form_version": "sylva_intake_v1",
    "submitted_at": "2024-07-31T12:00:00.000Z",
    "message": "Form submitted successfully"
}
```

---

### **Test Complete!**

If you have successfully completed all three steps, you have verified that the entire consent-first workflow is functioning correctly from end to end. 