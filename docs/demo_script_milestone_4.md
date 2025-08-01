# Technical Demo Script: Milestone 4 - Sponsor Portal & Admin Oversight

**Objective:** Demonstrate the sponsor-facing API functionalities and the admin's ability to audit all system actions for compliance.

**Presenter:** Developer
**Audience:** Client

**Components:**
- **Backend:** Postman (Shows all API interactions)

---

### Step 1: Sponsor Views De-Identified Matched Candidates

**Action (Postman):**
1.  Authenticate as a sponsor to obtain a role-specific JWT.
2.  Execute `GET /api/matching/sponsor/matches` with the sponsor JWT.

**Technical Explanation:**
-   This endpoint returns a list of candidates matched to trials owned by the authenticated sponsor.
-   **De-identification:** The response payload is specifically designed for sponsors. It replaces all patient PHI with non-identifiable data: `patient_id` becomes `patient_hash`, `date_of_birth` becomes `age_range`, and specific location data is generalized to `location_region`.
-   This ensures sponsors can evaluate candidates without accessing raw PHI, a key HIPAA requirement.

---

### Step 2: Sponsor Accesses Detailed Candidate Profile

**Action (Postman):**
-   Execute `GET /api/matching/sponsor/candidate/{match_id}` using a `match_id` from the previous step.

**Technical Explanation:**
-   This endpoint provides a detailed breakdown of a single candidate's match score.
-   The `match_details` object shows exactly which inclusion and exclusion criteria were met or missed.
-   The `can_download_consent` boolean flag is dynamically set to `true` only if the patient's `consent_status` is `'completed'`. This flag controls UI elements on the frontend.

---

### Step 3: Sponsor Downloads Signed Consent PDF

**Action (Postman):**
-   Execute `GET /api/matching/sponsor/consent/{match_id}`.
-   Use the "Send and Download" feature to save the resulting PDF.

**Technical Explanation:**
-   This endpoint acts as a secure proxy to Dropbox Sign.
-   **Backend Process:** The backend receives the request, validates the sponsor's authorization, and then uses its own secure API credentials to request the signed PDF from Dropbox Sign.
-   The file is streamed directly from Dropbox Sign through the backend to the client, without being saved on our server's filesystem. This is efficient and secure.
-   The sponsor never needs direct access or credentials for the signing service.

---

### Step 4: Sponsor Exports Filtered Data to CSV

**Action (Postman):**
1.  Execute `POST /api/matching/sponsor/export` with a JSON body specifying filters (e.g., `trial_id`, `min_match_score`).
2.  From the response, copy the `export_id`.
3.  Execute `GET /api/matching/sponsor/download/{export_id}` to download the CSV.

**Technical Explanation:**
-   This is an asynchronous two-step process.
-   The `POST` request initiates a background job to query the database and generate the CSV file with de-identified data. It returns an `export_id` and a temporary, expiring `download_url`.
-   The `GET` request retrieves the generated file. This separation prevents long-running requests from timing out and allows for better resource management.

---

### Step 5: Admin Audits Sponsor Activity

**Action (Postman):**
1.  Authenticate as an admin to obtain an admin-level JWT.
2.  Execute `GET /api/admin/audit-logs?limit=10`.

**Technical Explanation:**
-   This endpoint provides access to the immutable audit trail.
-   We will now see log entries for every action the sponsor just performed:
    -   `event: 'sponsor.matches.viewed'`
    -   `event: 'sponsor.candidate.viewed'`
    -   `event: 'sponsor.consent.downloaded'`
    -   `event: 'sponsor.export.created'`
-   Each log contains the `user_id` of the sponsor, the target resource, the IP address, and a timestamp. This level of detail is essential for HIPAA compliance and provides complete oversight of all data access.
