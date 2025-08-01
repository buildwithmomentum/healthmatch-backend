# Demo Script: Milestone 3 - Consent-First Onboarding & Matching

**Objective:** To demonstrate the complete patient journey from initial contact to becoming eligible for trial matching, following the new consent-first workflow.

**Actors:**
- **Patient:** Interacts with the public-facing frontend.
- **System/Admin:** Actions shown via Postman to illustrate backend processes.

**Tools:**
- **Frontend:** `consent_test.html`
- **Backend:** Postman

---

## Part 1: Patient Creates an Account and Initiates Consent

**Narration:**
"We'll start with the patient's experience. A potential participant, Jane Doe, has landed on our page and wants to join a trial. The first step is to create a basic profile and provide consent. We've designed this to be a single, seamless action to improve user experience and ensure compliance from the very beginning."

**Action:**
1.  Open `consent_test.html` in a browser.
2.  Fill in the patient details:
    -   **First Name:** `Jane`
    -   **Last Name:** `Doe`
    -   **Email:** `jane.doe@example.com`
3.  Click the **"Create Patient and Get Consent"** button.

**Narration:**
"When Jane clicks the button, two things happen in the backend. First, a shell patient record is created using our public `/api/patient/create` endpoint. Second, we immediately call the `/api/consent/initiate` endpoint. This generates a unique, embedded signing URL from Dropbox Sign and loads it directly on the page. This is not a popup, but a secure iframe, which keeps the user experience contained within our platform."

**What to Show:**
- The embedded Dropbox Sign consent form should load directly on the page.
- Point out the patient's name and email are pre-filled on the consent form, reducing friction.

---

## Part 2: Patient Signs Consent & Backend Processing

**Narration:**
"Jane now reviews the consent form and provides her electronic signature. Once she clicks 'I Agree', Dropbox Sign finalizes the document and notifies our backend using a secure webhook. We don't have to poll for status; our system is event-driven."

**Action (Simulated):**
1.  The presenter signs the document within the embedded Dropbox Sign view.
2.  Click "I Agree" to complete the signing ceremony.

**Narration:**
"That signature event is critical. Our `/api/consent/webhook` endpoint just received a notification from Dropbox Sign. The first thing we do is verify the HMAC-SHA256 signature to ensure the request is authentic. Then, we parse the payload, extract the patient's information, and update the patient record with a 'consent_completed' status and the signed document ID. The patient is now officially consented."

**Action (Postman - to verify):**
1.  **Endpoint:** `GET /api/admin/patient/list?email=jane.doe@example.com`
2.  **Auth:** Admin JWT Token.
3.  **What to Show:**
    -   Run the request to fetch the patient record for Jane Doe.
    -   Show that the `consent_status` is now `"completed"`.
    -   Point out the `dropbox_signature_id` is now populated.

---

## Part 3: Patient Completes the Intake Form

**Narration:**
"Now that Jane has consented, she is eligible to fill out our detailed medical intake form. Access to this form is restricted until consent is confirmed. This is a core part of our consent-first model. We'll submit her intake data using our secure `/api/intake` endpoint."

**Action (Postman):**
1.  **Endpoint:** `POST /api/intake`
2.  **Auth:** Admin JWT Token (or could be a patient-specific token in a real app).
3.  **Body (JSON):**
    ```json
    {
      "patient_id": "<jane_doe_patient_id_from_previous_step>",
      "form_version_id": "d7a7a3a7-1d1a-4c2a-9d1a-1d1a1d1a1d1a", // Example static form version ID
      "responses": {
        "age": 34,
        "zip_code": "94105",
        "conditions": ["Asthma", "Hypertension"],
        "medications": ["Albuterol"]
      }
    }
    ```

**Narration:**
"We've just submitted Jane's intake data. The backend validates this against the patient's consent status before accepting it. Because her consent is complete, the data is accepted and securely stored. If we had tried this before she signed, the API would have returned an error."

**What to Show:**
- The successful `201 Created` response from the API.

---

## Part 4: Patient is Now Eligible for Matching

**Narration:**
"With both consent and intake data complete, Jane is now fully onboarded and eligible to be matched with clinical trials. Our matching engine can now run against her profile. Let's confirm her status in the system."

**Action (Postman):**
1.  **Endpoint:** `GET /api/admin/patient/list?email=jane.doe@example.com`
2.  **Auth:** Admin JWT Token.
3.  **What to Show:**
    -   Run the request again.
    -   Show that the `intake_completed` flag is now `true`.
    -   Explain that the combination of `consent_status: "completed"` and `intake_completed: true` makes this patient available to the matching engine.

**Narration:**
"As you can see, Jane's profile is now complete. This concludes the patient onboarding and intake part of the demo. We have successfully guided a patient from initial contact to being trial-ready in a compliant, user-friendly, and secure manner. Next, we'll show how sponsors and admins interact with this data in the Milestone 4 demo."
