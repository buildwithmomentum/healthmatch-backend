## **🔧 Sylva Health Backend — Complete Technical Plan**

**Project:** Sylva Health Clinical Trial Matching Backend  
 **Duration:** 2 Weeks Sprint (detailed tasks in separate plan)  
 **Engineer:** 1 Backend Developer  
 **Stack:** FastAPI, Self-hosted Supabase (PostgreSQL \+ Auth \+ Storage), Dropbox Sign API

1. ![][image1]  
     
   ---

   ### **2\. Technology Stack**

* **Backend Framework:** FastAPI (Python 3.11)

* **ORM:** SQLAlchemy Core \+ SQLAlchemy ORM for model definitions and DB interactions

* **Database & Auth:** Self-hosted Supabase (PostgreSQL, GoTrue Auth, Storage)

* **Signature Service:** Dropbox Sign REST API & Webhooks

* **Monitoring & Logging:** Prometheus \+ Grafana \+ Loki (optional)

* **Secrets Management:** HashiCorp Vault or Kubernetes Secrets

* **CI Testing:** Pytest, HTTPX for endpoint tests

  ---

  ### **3\. Self-hosted Supabase Setup**

1. **Provision Infrastructure:**

   * VM or managed Kubernetes cluster

   * Persistent volumes for Postgres data and Storage

2. **Install Supabase:**

   * Clone `supabase/supabase` repo

   * Configure `docker-compose.yaml` with custom domains and SSL

   * Provision GoTrue, Postgres, Kong, Realtime, Storage, Studio

3. **Postgres Extensions:**

   * `pgcrypto` (encryption functions)

   * `uuid-ossp`

4. **Networking & Security:**

   * TLS via Let's Encrypt (Traefik/Kong)

   * IP allowlists for Admin interfaces

5. **Backups & Failover:**

   * pg\_dump schedule \+ offsite S3

   * Point-in-time recovery (PITR)

   ---

   ### **4\. Database Schema**

| Table | Key Columns |
| ----- | ----- |
| users | id (UUID), email, role, hashed\_password, created\_at |
| patients | id (UUID), intake\_data JSON, encrypted\_phi BYTEA |
| patient\_responses | id, patient\_id, question\_id, answer, created\_at |
| trials | id, name, description, created\_by, created\_at |
| trial\_rules | id, trial\_id, question\_id, operator, value |
| matches | id, patient\_id, trial\_id, matched\_on, score |
| consent\_requests | id, patient\_id, envelope\_id, status, updated\_at |
| audit\_log | id, user\_id, action, resource, timestamp, details |

*   
  **Encryption:** `encrypted_phi` uses AES-256 via `pgcrypto`

* **Indexes:** on foreign keys, `status`, and `created_at`

  ---

  ### **4.1 Data Access Control**

Defines which roles and services have permission to view, create, update, or delete specific data entities:

| Role / Service | Patients | Patient Responses | Trials | Trial Rules | Matches | Consent Requests | Audit Logs |
| :---- | :---- | :---- | :---- | :---- | :---- | :---- | :---- |
| Internal Admin | CRUD | Read | CRUD | CRUD | Read | Read/Download | Read |
| Trial Sponsor | None | None | None | None | Read (de-identified) | None | None |
| Patient Data Module | Create | Create | None | None | None | Create (trigger) | Log writes |
| Consent Service | Update (consent status) | None | None | None | None | CRUD (envelopes) | Log writes |
| Matching Engine | Read | Read | Read | Read | CRUD | None | Log writes |
| Audit Logging Service | None | None | None | None | None | None | CRUD |

*   
  **De-identified Views:** Sponsors see only aggregated or masked patient info (age range, diagnosis codes), no direct PHI.

* **Service Accounts:** Each backend module uses a dedicated service account with least-privilege DB roles.

  ---

---

  ### **5\. Backend Service Modules**

All modules use SQLAlchemy sessions obtained via FastAPI dependencies, with models defined in `models.py` and Pydantic schemas for validation.

#### **5.1 Auth Module**

* **ORM:** SQLAlchemy for user table interactions

* **Session:** Injected via `get_db()` dependency

* **Endpoints:** `/auth/signup`, `/auth/login`, `/auth/refresh`

* **Tech:** GoTrue via Supabase or custom JWT with PyJWT

* **Guards:** Role-based dependency injection (Admin/Sponsor)

  #### **5.2 Patient Data Module**

* **ORM:** SQLAlchemy models `Patient`, `PatientResponse`

* **Webhook Receiver:** `/api/intake`

* **Validation:** Pydantic models \+ JSON Schema

* **Encryption:** AES-256 encrypt PHI fields before commit via SQLAlchemy event hooks

* **Audit:** Log intake events to `audit_log` using ORM

  #### **5.3 Trial Management Module**

* **ORM:** SQLAlchemy models `Trial`, `TrialRule`

* **CRUD:** `/trials`, `/trials/{id}`, `/trials/{id}/rules`

* **Admin Only** via role guard

* **Payload:** Define inclusion/exclusion rules per question

  #### **5.4 Consent Service Module**

* **ORM:** Model `ConsentRequest` for envelope tracking

* **Trigger:** After patient commit, call Dropbox Sign to send envelope

* **Webhook:** `/webhooks/consent` to receive status updates

* **Update:** Write status to `consent_requests` via session merge

* **Retries:** Exponential backoff on API errors

  #### **5.5 Matching Engine**

* **Logic:** SQLAlchemy queries to join `PatientResponse` and `TrialRule`

* **Trigger:** On new patient or nightly cron (e.g., Celery)

* **Store:** Insert into `matches` model

* **Optimization:** Use SQLAlchemy Core for bulk evaluation or raw SQL/PL/pgSQL

  #### **5.6 Data Export & Reporting**

* **CSV Export:** Query `matches` model, stream to CSV via `csv` module

* **Storage:** Temporary files in Supabase Storage or S3

* **Cleanup:** Auto-delete exports after 24h via background task

  #### **5.7 Audit Logging Service**

* **ORM:** SQLAlchemy model `AuditLog`

* **Middleware:** Log user actions into DB in a transaction

* **Endpoint:** `/audit` for Admins with filtering via SQLAlchemy

  ---

  ### **6\. API Endpoint Summary. API Endpoint Summary**

| Path | Method | Auth | Description |
| ----- | ----- | ----- | ----- |
| /api/intake | POST | Public | Receive intake form webhook |
| /auth/login | POST | Public | User authentication |
| /trials | GET, POST | Admin | List/Create clinical trials |
| /trials/{id} | GET, PUT, DELETE | Admin | CRUD single trial |
| /trials/{id}/rules | GET, POST | Admin | List/Create rules for given trial |
| /consent/trigger/{patient} | POST | Admin | Manually trigger consent |
| /webhooks/consent | POST | Public | Dropbox Sign webhook receiver |
| /matches | GET | Sponsor | List de-identified matches |
| /matches/export | GET | Sponsor | CSV export of matches |
| /files/{envelope\_id} | GET | Sponsor | Download signed consent PDF |
| /audit | GET | Admin | Audit log viewer |

  ---

  ### **7\. Encryption & Key Management for HIPAA Compliance**

To ensure full HIPAA compliance, all PHI must be protected both in transit and at rest, with robust key management and audit controls:

1. **Encryption In Transit**

   * Enforce TLS 1.2+ (ideally TLS 1.3) on all HTTP endpoints and Supabase connections.

   * Use HTTP Strict Transport Security (HSTS) headers to prevent downgrade attacks.

   * Internally, use mTLS between microservices (FastAPI, webhook consumers) to verify client/server certificates.

2. **Encryption At Rest**

   * **Database-level encryption**: Enable PostgreSQL Transparent Data Encryption (TDE) if supported, or rely on full-disk encryption at the file system level (e.g., LUKS).

2. **Field-level encryption**: Use the `pgcrypto` extension for AES-256 encryption of sensitive columns (`encrypted_phi`). Implementation:

    \-- Encrypt data  
3. UPDATE patients  
4.   SET encrypted\_phi \= pgp\_sym\_encrypt(intake\_data-\>\>'phi\_field', current\_setting('encryption.key'));  
5. \-- Decrypt data  
6. SELECT pgp\_sym\_decrypt(encrypted\_phi, current\_setting('encryption.key'))  
7.   FROM patients;  
   *   
   * **Supabase Storage**: Enable S3 SSE-S3 or SSE-KMS for file storage of signed consents.

3. **Key Management**

   * **Hardware Security Module (HSM)** or cloud KMS (e.g., HashiCorp Vault with auto-unseal) stores the master key.

   * Application retrieves DEK (data encryption key) at startup over a secure channel; never embed keys in code or environment variables.

   * Use a unique DEK per environment (dev, staging, prod) and rotate keys at least annually, or immediately if compromise is suspected.

   * Automate key rotation with Vault’s API and update `encryption.key` setting via a secure workflow.

4. **Access Controls & Auditing**

   * Only the Patient Data Module should have the privilege to decrypt PHI; other services see only encrypted blobs.

   * Log all key access and decryption events in `audit_log` with user/service identity, timestamp, and action type.

   * Implement database roles: a low-privilege read-only role for non-decryption queries, and a special role with `pgcrypto.decrypt` permission for decryption.

5. **Backup Encryption & Secure Disposal**

   * Ensure all database backups (pg\_dump, WAL files) are encrypted before writing to offsite S3 (e.g., use `gpg` with the public key from KMS).

   * Implement secure erase (shredding) of decrypted data in memory buffers after processing.

[image1]: <data:image/png;base64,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>