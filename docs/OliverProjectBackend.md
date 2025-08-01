**Project plan for the Sylva Health backend system**

### **Workflow Overview**

This workflow outlines the end-to-end process, from a potential patient's first interaction to a trial sponsor receiving a matched candidate.

1. **Patient Intake:** A user visits the Sylva Health page on the Webflow site and fills out the multi-section HIPAA-compliant intake form. Upon submission, the form data is securely sent via a webhook to the backend API.  
2. **Data Processing & Storage:** The NestJS backend API receives the data. It validates the data format, sanitizes inputs to prevent security risks, and encrypts all Protected Health Information (PHI) before storing it in the Supabase PostgreSQL database.  
3. **Automated Consent:** Immediately after successfully storing the data, the system triggers the Dropbox Sign API. A pre-configured consent form is automatically sent to the patient's provided email address.  
4. **Consent Tracking:** The backend listens for status updates from Dropbox Sign (e.g., "sent," "viewed," "signed"). This status is updated in the database and is visible to the Internal Admin.  
5. **Trial Management (Admin):** The Internal Admin logs into a secure portal. Here, they can create and manage clinical trials, defining the specific inclusion/exclusion criteria for each trial by mapping rules to the questions on the intake form. They have full, un-anonymized access to all patient data and can monitor system activity through an audit log.  
6. **Patient Matching:** The system's matching engine continuously compares new and existing patient data against the rules defined for active clinical trials.  
7. **Sponsor Review:** A Trial Sponsor logs into their secure portal. They see a dashboard listing only the trials they are sponsoring. For each trial, they can view a list of matched patient candidates. This data is **de-identified** (e.g., showing age range, diagnosis, but not name or contact info) until full consent is verified.  
8. **Data Export & Action:** The sponsor can export the de-identified match list to a CSV for review. Once a candidate is fully authorized, the sponsor can securely download the corresponding signed consent form to begin the official outreach process.

---

### **Core Backend Modules**

These are the high-level components that will make up the backend system.

1. **Authentication & Authorization (RBAC):** Manages secure login for Admins and Sponsors using JWTs. Enforces strict permissions based on user roles (e.g., an Admin can see all data, a Sponsor can only see matched data for their trials).  
2. **Patient Data Management:** Handles the secure intake, validation, encryption, storage, and retrieval of all patient data and form responses. This is the core HIPAA-compliant data store.  
3. **Clinical Trial Management:** Provides CRUD (Create, Read, Update, Delete) API endpoints for managing trials and their associated inclusion/exclusion rules.  
4. **Matching Engine:** A rule-based service that processes patient responses against the criteria set for each clinical trial to generate a list of potential matches.  
5. **Consent Integration Service:** A dedicated module to communicate with the Dropbox Sign API for sending forms and receiving status updates via webhooks.  
6. **Data Export & Reporting:** Contains the logic for generating de-identified CSV exports for Sponsors and aggregating key metrics for the Admin dashboard.  
7. **Audit Logging Service:** A system-wide service that logs critical events (user logins, data exports, record modifications, consent changes) to a dedicated audit trail table for compliance and security monitoring.

---

### **User Stories**

These stories break down the requirements into actionable tasks from the perspective of each user.

#### **As an Internal Admin, I want to...**

* ...securely log in to the admin portal.  
* ...create a new clinical trial with a name and description.  
* ...define and update the inclusion/exclusion rules for a trial based on the intake form questions.  
* ...view a list of all patients who have submitted the form.  
* ...view the complete, un-anonymized details and form responses for a single patient.  
* ...see the current status (e.g., Sent, Viewed, Signed) of a patient's consent form.  
* ...view an audit log of key system events to ensure compliance.  
* ...view a dashboard with key metrics, such as total submissions and number of matches per trial.

#### **As a Trial Sponsor, I want to...**

* ...securely log in to the sponsor portal.  
* ...view a list of only the clinical trials I am associated with.  
* ...view a list of de-identified patient candidates who have been matched to my trial.  
* ...view the limited, de-identified profile of a matched candidate to assess preliminary fit.  
* ...export the list of my matched candidates to a CSV file for offline review.  
* ...securely download the signed consent form for a fully authorized candidate.

#### **As the System (Backend), I want to...**

* ...receive patient data securely from the intake form's webhook.  
* ...validate that incoming data is in the correct format and sanitize it.  
* ...encrypt all PHI (name, contact info, specific diagnoses) before storing it in the database.  
* ...automatically trigger the Dropbox Sign API to send a consent form upon successful data intake.  
* ...listen for and process webhooks from Dropbox Sign to update a consent form's status.  
* ...run the matching engine to compare patient data against trial rules.  
* ...log all user logins, data modifications, and data exports to the audit trail.

---

### **2-Week Milestones Plan (Backend Only)**

This plan focuses on delivering backend functionality in weekly sprints, providing demonstrable progress and allowing for continuous collaboration with the front-end developer.

#### **Milestone 1: Foundation & Patient Intake**

* **Goal:** Establish the core infrastructure and successfully ingest, encrypt, and store data from the intake form.  
* **User Stories:**  
  * Setup Supabase project: Database, Auth, and Storage.  
  * Design and implement the database schema: `users`, `patients`, `patient_responses`, `trials`, `trial_rules`, `audit_log`.  
  * (System) ...receive patient data securely from the intake form's webhook.  
  * (System) ...validate that incoming data is in the correct format and sanitize it.  
  * (System) ...encrypt all PHI before storing it in the database.  
* **Demo:** Show a successful form submission via a tool like Postman, and verify in the Supabase dashboard that the data is stored correctly and PHI is encrypted.

#### **Milestone 2: Authentication & Admin Core**

* **Goal:** Enable secure access for internal admins and give them the tools to manage trials.  
* **User Stories:**  
  * (Admin) ...securely log in to the admin portal (implement JWT authentication).  
  * Implement Role-Based Access Control (RBAC) middleware to protect endpoints.  
  * (Admin) ...create a new clinical trial with a name and description.  
  * (Admin) ...define and update the inclusion/exclusion rules for a trial.  
  * (Admin) ...view a list of all patients who have submitted the form.  
  * (System) ...log all user logins and data modifications to the audit trail.  
* **Demo:** Log in as an Admin, create a new trial with a few rules, and retrieve the list of all patients via API calls.

#### **Milestone 3: Consent Integration & Matching Engine**

* **Goal:** Automate the consent process and implement the core matching logic.  
* **User Stories:**  
  * (System) ...automatically trigger the Dropbox Sign API to send a consent form upon successful data intake.  
  * (System) ...listen for and process webhooks from Dropbox Sign to update a consent form's status.  
  * (Admin) ...see the current status of a patient's consent form.  
  * (System) ...run the matching engine to compare patient data against trial rules.  
  * (Sponsor) ...securely log in to the sponsor portal.  
  * (Sponsor) ...view a list of de-identified patient candidates who have been matched to my trial.  
* **Demo:** Show that a new patient submission automatically triggers a consent email. Log in as a Sponsor and see a list of de-identified matches for a pre-configured trial.

#### **Milestone 4: Sponsor Features & Finalization**

* **Goal:** Complete all remaining API endpoints, finalize documentation, and prepare for front-end integration.  
* **User Stories:**  
  * (Sponsor) ...export the list of my matched candidates to a CSV file.  
  * (Sponsor) ...securely download the signed consent form for a fully authorized candidate.  
  * (Admin) ...view a dashboard with key metrics.  
  * (Admin) ...view an audit log of key system events.  
  * Finalize comprehensive API documentation for the front-end developer.  
  * Conduct a final security and performance review of all endpoints.  
* **Demo:** A full walkthrough of the API: log in as a sponsor, view matches, export a CSV, and download a (sample) signed document. Show the admin dashboard metrics and the populated audit log.

