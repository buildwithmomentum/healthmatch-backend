<style>
    /* General Body & Typography - Ultra-Compact Version for PDF */
    body {
        font-family: "Times New Roman", Times, serif; /* A very common and compact serif font */
        font-size: 11pt; /* Smaller base font size for print */
        line-height: 1.4; /* Tighter line spacing */
        color: #222;
        background-color: #ffffff;
        max-width: 900px;
        margin: 1rem auto;
        padding: 2rem;
    }

    /* Headings - Ultra-Compact */
    h1, h2, h3, h4, h5, h6 {
        font-family: Arial, "Helvetica Neue", Helvetica, sans-serif; /* Standard compact sans-serif */
        margin-top: 1.2rem;
        margin-bottom: 0.8rem;
        font-weight: 700;
        line-height: 1.1;
        color: #000;
    }
    h1 {
        font-size: 20pt;
        padding-bottom: 0.4rem;
        border-bottom: 1px solid #ccc;
        text-align: center;
        margin-bottom: 1.5rem;
    }
    h2 {
        font-size: 16pt;
        padding-bottom: 0.3rem;
        border-bottom: 1px solid #eee;
    }
    h3 { font-size: 14pt; }
    h4 { font-size: 12pt; color: #444; }

    /* Paragraphs and Lists - Ultra-Compact */
    p { margin-bottom: 0.6rem; }
    ul, ol {
        margin-bottom: 0.6rem;
        padding-left: 1.2rem;
    }
    li { margin-bottom: 0.2rem; }

    /* Code Blocks */
    code {
        font-family: "Courier New", Courier, monospace;
        background-color: #f4f4f4;
        padding: 0.1em 0.3em;
        margin: 0;
        font-size: 9pt;
        border-radius: 3px;
    }
    pre {
        background-color: #f4f4f4;
        border: 1px solid #ddd;
        border-radius: 4px;
        padding: 0.8rem;
        overflow-x: auto;
    }
    pre code {
        background-color: transparent; padding: 0; margin: 0; border: none;
    }

    /* Tables - Ultra-Compact */
    table {
        width: 100%;
        border-collapse: collapse;
        margin: 1rem 0;
        font-size: 9pt;
    }
    th, td {
        border: 1px solid #ccc;
        padding: 0.4rem 0.6rem;
        text-align: left;
    }
    th {
        background-color: #f2f2f2;
        font-weight: 700;
    }

    /* Process Flow Diagram - Ultra-Compact */
    .process-flow {
        margin-top: 1.5rem;
        border: 1px solid #ccc;
        border-radius: 6px;
        padding: 1rem 1.5rem;
        background-color: #fafafa;
    }
    .process-flow h3 {
        margin-top: 0;
        border-bottom: none;
        text-align: center;
        margin-bottom: 1rem;
        font-size: 14pt;
    }
    .process-flow ol {
        padding-left: 0;
        list-style: none;
        counter-reset: step-counter;
    }
    .process-flow li {
        position: relative;
        padding-left: 2.5rem;
        padding-bottom: 1rem;
        margin-bottom: 0;
        counter-increment: step-counter;
        font-size: 10pt;
    }
    .process-flow li:not(:last-child)::after {
        content: '';
        position: absolute;
        left: 0.9rem;
        top: 2rem;
        bottom: 0.2rem;
        width: 2px;
        background-color: #ccc;
    }
    .process-flow li::before {
        content: counter(step-counter);
        position: absolute;
        left: 0;
        top: 0;
        width: 1.8rem;
        height: 1.8rem;
        background-color: #333;
        color: white;
        font-weight: bold;
        border-radius: 50%;
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 10pt;
        z-index: 1;
    }
    .process-flow li strong {
        font-weight: bold;
        color: #000;
    }
</style>

# Proposal for an Enhanced Patient Intake and Consent Workflow

## 1. Executive Summary

This document outlines a strategic plan to re-architect the patient onboarding process, placing consent at the forefront of the user journey. The goal is to ensure a patient provides their signed consent *before* accessing the detailed intake form.

The proposed solution leverages Dropbox Sign to create a seamless, consent-driven workflow. We will use Dropbox Sign templates to capture initial patient details, create a patient record upon signature, and then unlock the full intake form. This approach not only meets the new requirements but also strengthens the compliance framework and provides a more intuitive and secure experience for your users.

## 2. Current Workflow

For context, the existing system follows these steps:

1.  A prospective patient fills out a detailed intake form on the frontend.
2.  This submission creates a new patient record.
3.  The system then sends a pre-defined consent document to the patient's email address.
4.  After the patient signs, a notification is received, and the matching process can begin.

This flow is problematic because it collects detailed patient information *before* obtaining explicit consent.

## 3. Project Goals

Based on our discussion, the key objectives for the new workflow are:

-   **Consent First**: Access to the intake form will be conditional upon the patient successfully signing the consent document via Dropbox Sign.
-   **Validation**: All intake form submissions will be validated to ensure a signed consent document already exists for that patient.
-   **Logging**: The metadata from the signed consent (timestamp, user details, IP address) will be logged for audit purposes.
-   **Dropbox Sign as the Source**: Dropbox Sign will serve as the initial mechanism for collecting consent and basic patient data.

## 4. Key Differences: Current vs. Proposed Workflow

To provide a clear overview of the changes, the following table directly compares the current process with the newly proposed, consent-first workflow.

| Aspect                   | Current Workflow                                                                                      | Proposed New Workflow                                                                                                                     |
| :----------------------- | :---------------------------------------------------------------------------------------------------- | :---------------------------------------------------------------------------------------------------------------------------------------- |
| **Patient Creation**     | A patient record is created **upon submission of the intake form**.                                   | A patient record is created only **after a consent form is successfully signed** via Dropbox Sign.                                      |
| **Consent Timing**       | Consent is requested **after** the system has already collected detailed personal health information. | Consent is the **very first step**. No sensitive data is collected before the patient agrees.                                           |
| **Intake Form Access**   | The intake form is the entry point and is immediately accessible.                                     | The intake form is **locked** and becomes accessible only **after** consent has been provided.                                          |
| **Initial Data Source**  | The detailed intake form is the initial source of all patient data.                                   | The **Dropbox Sign form fields** (e.g., name, email) serve as the initial source of basic data. The intake form later enriches this record. |
| **User Experience**      | The user first provides extensive data and is then asked for consent via a separate email.            | The user follows a logical sequence: provide consent, then provide details, all within a single, seamless environment.                  |
| **Compliance Posture**   | Collects data before consent, presenting a significant compliance risk.                               | Ensures consent is explicitly captured before any data collection, aligning with best practices for HIPAA and data privacy.             |

This table highlights the fundamental shift from a data-first to a consent-first model.

## 5. Technical Feasibility with Dropbox Sign

The proposed consent-first workflow is fully supported by the robust capabilities of the Dropbox Sign API. Key features we will leverage include:

-   **Templates with Form Fields**: We can create a Dropbox Sign template that includes interactive form fields. The patient will be required to fill these out before signing. We can define fields for `Full Name`, `Email Address`, `Date of Birth`, and any other essential data needed to create a preliminary patient profile.
-   **Webhook Data Payload**: When a user signs the document, Dropbox Sign sends a comprehensive webhook payload to our server. This payload includes the data entered by the user into the form fields.
-   **API-driven Signing**: We can initiate the signing process for a specific user directly from our backend, generating a one-time signing link that can be embedded directly into the application.

## 6. Consent Delivery and User Experience

A critical decision point for this new flow is how the consent document is presented to the user. There are two primary technical options, and we have a strong recommendation.

**Option 1: Email-Based Signature Request (Lower Effort, Higher Friction)**

1.  **Process**: The backend takes the user's email and instructs Dropbox Sign to send the consent document directly to their inbox.
2.  **User Journey**: The user must leave your website, open their email client, find the email, click the link, sign the document on the Dropbox Sign domain, and then manually navigate back to the application to continue.
3.  **Pros**: This is the simplest method to implement on the backend.
4.  **Cons**: This creates a disjointed user experience with high friction. It introduces multiple points where the user could get distracted or fail to complete the process, leading to significant user drop-off.

**Option 2: Embedded Signing (Recommended for Better UX)**

1.  **Process**: The backend takes the user's email and requests a unique, single-use signing URL from the Dropbox Sign API.
2.  **User Journey**: The frontend receives this URL and uses it to render the signing process directly within your application's user interface (typically inside an `<iframe>`). The user never has to leave your website.
3.  **Pros**: Provides a seamless, professional, and modern user experience. It keeps the user engaged and significantly reduces the risk of drop-off.
4.  **Cons**: Requires slightly more development work for both frontend (to handle the `<iframe>` and its events) and backend (to make the API call for the embedded URL).

**Recommendation:** We strongly recommend **Option 2: Embedded Signing**. The improvement in user experience and the likely increase in conversion rates for the consent process justify the modest additional development effort. The rest of this proposal will assume we are proceeding with this recommended approach.

## 7. Proposed New Workflow (with Embedded Signing)

The new, recommended workflow will be orchestrated as follows:

1.  **Consent Initiation**: A user arrives at the platform and provides their email address to begin.
2.  **Generate Embedded Signing URL**: The backend generates a unique, embedded signing URL from Dropbox Sign and sends it to the frontend.
3.  **User Fills & Signs (Embedded)**: The frontend displays the consent document in an embedded view. The user fills in the required form fields and signs—all without leaving your application.
4.  **Webhook Processing & Patient Creation**: Dropbox Sign sends a confirmation event to our backend via the `POST /consent/webhooks/consent` endpoint. Our system then parses the data from the form fields to create new records in the `patients` and `consent` tables.
5.  **Unlocking the Intake Form**: Once the signature is complete, the frontend unlocks the full, detailed intake form for the user.
6.  **Intake Form Submission**: The user proceeds to fill out the detailed clinical intake form.
7.  **Storing Intake Responses**: The intake form submission is sent to the `POST /api/intake` endpoint. The service verifies the patient's consent and creates multiple entries in the `patient_responses` table, each corresponding to a specific intake question and its answer.
8.  **Trial Matching**: With the patient record and intake responses now complete, the trial matching process is triggered.

## 8. Required System Changes

To implement this new flow, changes will be needed across the stack.

#### Frontend
-   Develop a new pre-intake UI to capture the user's email.
-   Implement the embedded signing flow, including rendering the document and handling success/error events.
-   Modify the intake form submission logic.

#### Backend
-   **Consent Feature**:
    -   Create a new API endpoint, `POST /api/consent/initiate`, to initiate the embedded signing session.
    -   Create a new status-checking endpoint, `GET /api/consent/status/{email}`, for the frontend to poll if needed.
    -   Rewrite the webhook handler at `POST /consent/webhooks/consent` to process form field data and create new patient records.
-   **Intake Feature**:
    -   Modify the intake submission service at `POST /api/intake` to find an existing patient and store their answers in the `patient_responses` table.
-   **Database Models**:
    -   Review the `Patient` model to ensure fields populated later are optional upon initial creation. This will require a new database migration.
-   **Dropbox Sign Account**:
    -   A new template must be created and configured in the Dropbox Sign dashboard with specific, machine-readable names for the form fields.

## 9. New Flow Diagram (Embedded Signing)
<div class="process-flow">
    <h3>Workflow Steps</h3>
    <ol>
        <li>
            <strong>User ➔ Frontend:</strong> Provides email to start.
        </li>
        <li>
            <strong>Frontend ➔ Backend:</strong> Initiates consent process (<code>POST /api/consent/initiate</code>).
        </li>
        <li>
            <strong>Backend ➔ Dropbox Sign:</strong> Requests an embedded signing URL.
        </li>
        <li>
            <strong>Dropbox Sign ➔ Backend:</strong> Returns a unique signing URL.
        </li>
        <li>
            <strong>Backend ➔ Frontend:</strong> Sends the signing URL to the frontend.
        </li>
        <li>
            <strong>Frontend ➔ User:</strong> Displays the consent form in an embedded view within the application.
        </li>
        <li>
            <strong>User ➔ Frontend:</strong> Fills form fields and signs the document.
        </li>
        <li>
            <strong>Dropbox Sign ➔ Backend:</strong> Sends a webhook notification (<code>POST /consent/webhooks/consent</code>) upon completion.
        </li>
        <li>
            <strong>Backend:</strong> Parses webhook data, creates the <code>Patient</code> and <code>Consent</code> records in the database.
        </li>
        <li>
            <strong>Frontend ➔ User:</strong> Unlocks the full intake form after receiving confirmation of the signature.
        </li>
        <li>
            <strong>User ➔ Frontend:</strong> Fills and submits the detailed intake form.
        </li>
        <li>
            <strong>Frontend ➔ Backend:</strong> Submits intake data (<code>POST /api/intake</code>).
        </li>
        <li>
            <strong>Backend:</strong> Validates consent and creates new <code>patient_responses</code> records.
        </li>
        <li>
            <strong>Backend:</strong> Triggers the trial matching process.
        </li>
    </ol>
</div>


This revised flow ensures that the application operates on a consent-first basis, strengthening compliance and providing a more transparent and professional experience for the user. 