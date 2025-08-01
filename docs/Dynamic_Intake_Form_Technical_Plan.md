## **🔧 Sylva Health Backend — Dynamic Intake Form Technical Plan**

**Project:** Sylva Health Clinical Trial Matching Backend  
**Version:** 2.2  
**Status:** Authentication & Form Management Complete ✅  
**Latest:** Migration Consolidation & Performance Optimizations ✅

### **🚀 Current Implementation Status**

**✅ COMPLETED:**
- **Database Schema:** Complete form management system with consolidated migration architecture
  - All tables: users, forms, form_versions, questions, form_questions, patients, patient_responses
  - UserRole enum with database-level validation (USER, ADMIN, SPONSOR)
  - **Migration Consolidation:** Single comprehensive migration replaces 4+ fragmented migrations
  - Performance optimizations: N+1 query fixes, race condition protection, database-level aggregations
- **API Endpoints:** 15+ form management endpoints with full CRUD operations and performance optimizations
- **Authentication System:** Complete user management with multiple login methods
  - OAuth2 standard (`/auth/token`), JSON body (`/auth/token-json`), query params (`/auth/token-query`)
  - Cookie-based authentication (`/auth/login`), refresh tokens, 2FA support
  - User roles with enum validation, password reset, email verification
  - **Fixed:** Misleading endpoint documentation and naming consistency
- **Data Structure:** `form_version` field for versioning (e.g., "sylva_intake_v1"), `hints` field for section headers
- **PHI Compliance:** All questions treated as PHI by default with dual-layer encryption architecture
- **Sample Data:** Sylva Health intake form with 24 questions successfully populated
- **Documentation:** Comprehensive API docs with examples and workflows
- **Production Readiness:** Clean migration history, optimized queries, comprehensive error handling

**🚧 IN PROGRESS:**
- **Patient Data Collection:** Schema complete, `/api/intake` endpoint ready for implementation
- **Frontend Integration:** API structure finalized for dynamic form rendering

**✅ RECENTLY COMPLETED:**
- **Audit Logging System:** Complete HIPAA-compliant audit logging with comprehensive event tracking
  - AuditLog model with structured event data (JSONB), IP tracking, and outcome monitoring
  - Automatic integration into auth and intake endpoints with PHI access logging
  - Enterprise-grade audit capabilities meeting HIPAA requirements for security monitoring
- **Admin API Module:** Secure administrative endpoints for audit log management
  - Admin-only audit log viewing with pagination and advanced filtering
  - Statistical dashboard for compliance monitoring and security analysis
  - Meta-auditing of all administrative actions for oversight

**🔮 NEXT PHASE:**
- Trial management and matching engine implementation
- Consent workflow integration (Dropbox Sign)
- Advanced form features (conditional logic, validation rules)

---

## **Table of Contents**

1. [Executive Summary](#1-executive-summary)
2. [Technology Stack](#2-technology-stack)
3. [System Workflow (Updated)](#3-system-workflow-updated)
4. [Database Architecture (Updated)](#4-database-architecture-updated)
5. [Backend Service Modules (Updated)](#5-backend-service-modules-updated)
6. [API Endpoint Summary (Updated)](#6-api-endpoint-summary-updated)
7. [Encryption & HIPAA Compliance](#7-encryption--hipaa-compliance)
8. [2-Week Milestones Plan (Updated)](#8-2-week-milestones-plan-updated)
9. [Next Steps & Open Questions](#9-next-steps--open-questions)
10. [API Documentation](#10-api-documentation)

---

### **1. Executive Summary**

This document outlines the technical architecture for the Sylva Health backend system. Following client feedback, the architecture has been updated to support a **dynamic form engine**. This addresses the core requirements for flexibility, versioning, and long-term maintainability as clinical trial and data collection needs evolve.

The original goal remains: to securely process patient intake data, match candidates to clinical trials, and provide secure portals for Admins and Sponsors. This plan adapts the implementation to handle variable intake forms, ensuring that the backend is not tied to a static set of questions and can adapt to new studies, privacy requirements, and UX optimizations without requiring significant engineering rework.

**Key principles based on client direction:**
*   **Forms are Dynamic:** The system will not assume a fixed form structure.
*   **Stable Question IDs:** All form fields will be referenced by a stable, unique `question_id`.
*   **Support for Multiple Form Versions:** Different trials and flows will use distinct, version-controlled forms.
*   **Evolvability:** The database and services are structured to accommodate a future rules engine for more complex eligibility logic.

---

### **2. Technology Stack**

*   **Backend Framework:** FastAPI (Python 3.11)
*   **ORM:** SQLAlchemy Core + SQLAlchemy ORM
*   **Database & Auth:** PostgreSQL with custom authentication system
*   **Signature Service:** Dropbox Sign REST API & Webhooks
*   **Secrets Management:** HashiCorp Vault or similar
*   **CI/CD & Testing:** Pytest, HTTPX, Docker

---

### **3. System Workflow (Updated)**

This workflow incorporates the dynamic form structure.

1.  **Form Configuration (Admin):** An Internal Admin uses a secure portal to create and manage forms and their versions. They define questions, their order, types (text, multiple-choice), and conditional logic.
2.  **Patient Intake:** A patient visits the intake page. The frontend requests the definition for the active form version from the backend API.
3.  **Dynamic Form Rendering:** The frontend renders the form based on the JSON structure received from the backend.
4.  **Data Submission:** The patient fills out the form. Upon submission, the frontend sends the data, including the `form_version_id` and a list of `question_id` / `answer` pairs, to the secure `/api/intake` endpoint.
5.  **Data Processing & Storage:** The backend validates the submission against the stored form version definition. Core patient identity data (email, full_name, phone_number, age) is extracted and encrypted in the `patients.encrypted_phi` field. All individual answers are encrypted and stored in the `patient_responses` table with references to patient, question, and form version.
6.  **Automated Consent:** The system triggers the Dropbox Sign API to send a consent form.
7.  **Consent Tracking:** The backend listens for status updates from Dropbox Sign.
8.  **Trial Matching:** The matching engine compares the stored, structured `patient_responses` against trial rules, which are also mapped to `question_id`s.
9.  **Sponsor Review & Export:** The rest of the workflow (de-identified review, data export) proceeds as originally planned.

#### **Workflow Diagram**
```mermaid
sequenceDiagram
    participant P as Patient
    participant FE as Frontend
    participant BE as Backend API
    participant DB as Database

    P->>+FE: Visits intake page
    FE->>+BE: GET /api/form-versions/{active_version_id}
    BE->>+DB: Load form definition
    DB-->>-BE: Return form structure
    BE-->>-FE: Return form JSON
    FE-->>P: Render dynamic form

    P->>FE: Fill out form and submit
    FE->>+BE: POST /api/intake (form_version_id, responses)
    BE->>+DB: Validate against form definition
    BE->>DB: Extract & encrypt patient identity (email, full_name, phone, age)
    BE->>DB: Encrypt all individual answers
    DB-->>BE: Store in patients.encrypted_phi & patient_responses
    BE-->>-FE: Submission success

    BE->>BE: Trigger Consent Flow (Dropbox Sign)
    BE->>BE: Run Matching Engine
```

---

### **4. Database Architecture (Updated)**

The schema is redesigned to be "form-aware," separating form structure from patient data. The previous `intake_data` JSON field in the `patients` table is now deprecated in favor of a structured approach.

#### **Schema Diagram**
```mermaid
erDiagram
    users {
        UUID id PK
        string first_name
        string last_name
        string email
        string password_hash
        string role "user, admin, sponsor"
        boolean is_active
        boolean is_user_confirmed
        jsonb user_data
        string last_password_reset_token_hash
        timestamp last_password_reset_at
        boolean twofa_enabled
        string twofa_secret
        timestamp created_at
    }

    patients {
        UUID id PK
        text encrypted_phi "Stores email, full_name, phone_number, age (encrypted)"
        timestamp created_at
        timestamp updated_at
    }

    patient_responses {
        UUID id PK
        UUID patient_id FK
        UUID question_id FK
        bytea encrypted_answer "All answers encrypted"
        UUID form_version_id FK "Reference to form version used"
        timestamp created_at
    }

    forms {
        UUID id PK
        string name
        string description
        timestamp created_at
        timestamp updated_at
    }

    form_versions {
        UUID id PK
        UUID form_id FK
        integer version_number
        string form_version "e.g., sylva_intake_v1"
        string status "draft, active, archived"
        timestamp created_at
        timestamp updated_at
    }

    questions {
        UUID id PK "Stable Question ID"
        string question_type "text, single-choice, multi-choice, number, date, email, phone, boolean, textarea, radio, checkbox"
        text text
        jsonb options "For choice-based questions"
        text hints "Section headers, validation messages, help text"
        timestamp created_at
        timestamp updated_at
    }

    form_questions {
        UUID id PK
        UUID form_version_id FK
        UUID question_id FK
        integer display_order
        boolean is_required
        jsonb conditional_logic
        timestamp created_at
    }

    trials {
        UUID id PK
        string name
        string description
    }

    trial_rules {
        UUID id PK
        UUID trial_id FK
        UUID question_id FK "Links rule to a specific question"
        string operator
        string value
    }

    matches {
        UUID id PK
        UUID patient_id FK
        UUID trial_id FK
    }

    audit_log {
        UUID id PK
        UUID user_id FK
        string action
    }

    users ||--o{ audit_log : "logs actions of"
    patients ||--o{ patient_responses : "has many"
    patients ||--o{ matches : "is matched to"
    forms ||--o{ form_versions : "has"
    form_versions ||--|{ form_questions : "defines structure via"
    form_versions ||--o{ patient_responses : "used in"
    questions ||--o{ form_questions : "is included in"
    questions ||--o{ patient_responses : "is answered in"
    questions ||--o{ trial_rules : "is used in"
    trials ||--o{ trial_rules : "has many"
    trials ||--o{ matches : "has many"
```

#### **Table Definitions**

| Table | Key Columns | Description |
| :--- | :--- | :--- |
| **`users`** | `id`, `email`, `role`, `password_hash`, `first_name`, `last_name` | User authentication with roles (user, admin, sponsor). Includes 2FA support, password reset functionality, and user confirmation system. |
| **`patients`** | `id`, `encrypted_phi`, `created_at`, `updated_at` | Stores patient identity data. The `encrypted_phi` field contains encrypted JSON with email, full_name, phone_number, and age. |
| **`patient_responses`** | `id`, `patient_id`, `question_id`, `encrypted_answer`, `form_version_id` | Stores individual encrypted answers from patients. Links to the specific form version used and the question answered. |
| **`forms`** | `id`, `name`, `description`, `created_at`, `updated_at` | Defines a high-level form, e.g., "Sylva Health Intake Form". |
| **`form_versions`** | `id`, `form_id`, `version_number`, `form_version`, `status` | Manages different versions of a form. The `form_version` field stores identifiers like "sylva_intake_v1". Only one version can be "active" at a time. |
| **`questions`** | `id`, `question_type`, `text`, `options`, `hints` | The central repository for all possible questions. `id` is the stable identifier used everywhere. `hints` stores section headers, validation messages, and help text. **All questions are treated as PHI by default** (no `is_phi` flag needed). |
| **`form_questions`** | `id`, `form_version_id`, `question_id`, `display_order`, `is_required`, `conditional_logic` | A join table that defines the structure of a specific form version by linking it to questions. Holds metadata like order, requirement status, and conditional logic. |
| `trial_rules` | `id`, `trial_id`, `question_id`, `operator`, `value` | Links trial eligibility rules to specific questions using stable `question_id` references. |
| *Other tables* | ... | `trials`, `matches`, `audit_log` remain largely as planned. |


---

### **5. Backend Service Modules (Updated)**

#### **5.1 Form Management Module (New)**
*   **Models:** `Form`, `FormVersion`, `Question`, `FormQuestion`
*   **Responsibility:** Provides CRUD operations for creating and managing the entire form structure.
*   **Access:** Admin-only.
*   **Endpoints:** Exposes APIs for admins to build forms and for the frontend to fetch form definitions for rendering.

#### **5.2 Patient Data Module** 
*   **Endpoint:** `POST /api/intake`
*   **Logic:**
    1.  Receives a payload containing `form_version_id` and a list of `responses` (`question_id`, `answer`).
    2.  Fetches the form definition from the DB using `form_version_id`.
    3.  Validates that all required questions are answered and that responses match the expected types.
    4.  **Extracts key patient identity data** (email, full_name, phone_number, age) from specific question responses.
    5.  **Encrypts patient identity data** and stores in `patients.encrypted_phi` field as JSON.
    6.  **Encrypts all individual answers** and stores each in `patient_responses` table with references to `patient_id`, `question_id`, and `form_version_id`.
    7.  Commits the `patient` and all `patient_responses` to the database in a single transaction.
    8.  Triggers the consent and matching flows.

*Implementation includes dual-layer PHI protection: core patient identity data in encrypted JSON + individual encrypted responses.*

#### **5.3 Trial Management Module**
*   **Logic:** When an admin defines inclusion/exclusion rules, the frontend will fetch the list of available questions from `/api/questions` for the admin to choose from. The backend then stores the rule with the selected `question_id`.

#### **5.4 Matching Engine** *(Ready for Implementation)*
*   **Logic:** The engine performs its queries against the `patient_responses` table. For example, to find patients who answered "Yes" to a specific question, it will query for `patient_responses` where `question_id` matches the rule and the (decrypted) `answer` matches the value.
*   **Data Access:** Can decrypt and analyze individual responses while maintaining patient identity protection through the separate `patients.encrypted_phi` storage.
*   **Trial Matching:** Links `patients` to `trials` through the `matches` table based on rule evaluation results.

*Note: Ready for implementation now that patient data collection structure is defined.*

---

### **6. API Endpoint Summary (Updated)**

| Path | Method | Auth | Description |
| :--- | :--- | :--- | :--- |
| **`/api/forms`** | **GET, POST** | **Admin** | **✅ Implemented** - List/Create high-level forms. |
| **`/api/forms/{form_id}`** | **GET, PUT, DELETE** | **Admin** | **✅ Implemented** - Manage individual forms. |
| **`/api/forms/{form_id}/versions`** | **GET, POST** | **Admin** | **✅ Implemented** - List/Create versions for a form. |
| **`/api/form-versions/{id}`** | **GET, PUT, DELETE** | **Admin** | **✅ Implemented** - Manage form versions (includes `form_version` field). |
| **`/api/questions`** | **GET, POST** | **Admin** | **✅ Implemented** - Manage the central question library (with `hints` field). |
| **`/api/questions/{id}`** | **GET, PUT, DELETE** | **Admin** | **✅ Implemented** - Manage individual questions. |
| **`/api/form-questions`** | **GET, POST** | **Admin** | **✅ Implemented** - Link questions to form versions. |
| **`/api/form-questions/{id}`** | **GET, PUT, DELETE** | **Admin** | **✅ Implemented** - Manage form-question relationships. |
| **`/auth/token`** | **POST** | **Public** | **✅ Implemented** - OAuth2 standard login (form data). |
| **`/auth/token-json`** | **POST** | **Public** | **✅ Implemented** - JSON body login for backward compatibility. |
| **`/auth/token-query`** | **POST** | **Public** | **✅ Implemented** - Query parameter login for backward compatibility. |
| **`/auth/login`** | **POST** | **Public** | **✅ Implemented** - Cookie-based authentication. |
| **`/auth/register`** | **POST** | **Public** | **✅ Implemented** - User registration with email verification. |
| **`/auth/refresh`** | **POST** | **Authenticated** | **✅ Implemented** - Token refresh (body or cookies). |
| **`/auth/logout`** | **POST** | **Public** | **✅ Implemented** - Clear authentication cookies. |
| **`/auth/me`** | **GET** | **Authenticated** | **✅ Implemented** - Get current user profile. |
| **`/auth/reset-password/*`** | **POST** | **Public** | **✅ Implemented** - Password reset workflow. |
| **`/auth/2fa/*`** | **POST** | **Authenticated** | **✅ Implemented** - Two-factor authentication setup/verify. |
| **`/api/intake`** | **POST** | **Public** | 🚧 **Ready for Implementation** - Receive dynamic form submission (form_version_id + responses). |
| `/trials` | GET, POST | Admin | 🔮 **Future** - List/Create clinical trials. |
| `/trials/{id}/rules` | GET, POST | Admin | 🔮 **Future** - Manage rules for a trial, referencing question IDs. |
| `/matches` | GET | Sponsor | 🔮 **Future** - List de-identified matches for a sponsor's trials. |
| `/matches/export` | GET | Sponsor | 🔮 **Future** - CSV export of matches. |
| `/files/{envelope_id}`| GET | Sponsor | 🔮 **Future** - Download signed consent PDF. |
| `/audit` | GET | Admin | 🔮 **Future** - View the audit log. |

---

### **7. Encryption & HIPAA Compliance**

**Updated PHI Handling Strategy:**
*   **Default PHI Treatment:** All questions are now treated as containing Personal Health Information (PHI) by default. This simplifies compliance and ensures maximum protection without requiring granular `is_phi` flags.
*   **Form-Level Security:** The entire form submission process assumes PHI handling, with appropriate encryption, access controls, and audit logging applied consistently.
*   **Key Management:** A dedicated Data Encryption Key (DEK), managed by a service like HashiCorp Vault, will be used by the Patient Data Module for all encryption/decryption operations. No other service will have access to this key.
*   **In-Transit & At-Rest:** TLS 1.2+ is enforced on all endpoints, and database-level/disk-level encryption will be enabled on the PostgreSQL instance.
*   **Access Controls:** Role-based access control (RBAC) ensures only authorized personnel can access sensitive data, with comprehensive audit logging for all data access.

---

### **8. 2-Week Milestones Plan (Updated)**

This plan is adjusted to prioritize the foundational dynamic form capabilities.

#### **Milestone 1: Dynamic Form Foundation** ✅ **COMPLETED**
*   **Goal:** Build the core database schema and APIs for creating and ingesting dynamic forms.
*   **Tasks:**
    *   ✅ Implement updated DB schema: `users`, `forms`, `form_versions`, `questions`, `form_questions`, `patients`, `patient_responses`.
    *   ✅ Build the new **Form Management Module** with Admin-only CRUD endpoints for `forms`, `versions`, and `questions`.
    *   ✅ Add `form_version` field to `form_versions` table for identifiers like "sylva_intake_v1".
    *   ✅ Add `hints` field to `questions` table for section headers and validation messages.
    *   ✅ Remove `is_phi` flag - all questions now treated as PHI by default.
    *   ✅ Create comprehensive populate script for Sylva Health intake form (24 questions).
    *   ✅ Create PostgreSQL schema script for direct database setup.
    *   ✅ **Migration Consolidation:** Unified all migrations into single comprehensive migration.
    *   ✅ **Performance Optimization:** Fixed N+1 queries, race conditions, implemented database-level aggregations.
*   **Demo:** ✅ Complete form management system with 15+ API endpoints, allowing creation of forms, versions, questions, and their relationships. Sylva Health intake form successfully populated with all 24 questions.

#### **Milestone 2: Authentication & Production Readiness** ✅ **COMPLETED**
*   **Goal:** Implement complete user authentication system and production-ready architecture.
*   **Tasks:**
    *   ✅ **Complete Authentication System** with multiple login methods:
        - OAuth2 standard (`/auth/token`), JSON body (`/auth/token-json`), query parameters (`/auth/token-query`)
        - Cookie-based authentication (`/auth/login`), refresh tokens, logout functionality
        - User registration with email verification, password reset workflows
        - Two-factor authentication (2FA) support with QR code generation
    *   ✅ **User Role Management** with database-level enum validation (USER, ADMIN, SPONSOR).
    *   ✅ **Performance & Security** - optimized queries, race condition protection, comprehensive error handling.

#### **Milestone 3: Patient Data Collection** 🚧 **READY FOR IMPLEMENTATION**
*   **Goal:** Implement patient intake data collection with dynamic form processing.
*   **Tasks:**
    *   ✅ **Database Schema** complete: `patients` and `patient_responses` tables with dual-layer PHI encryption.
    *   🚧 **Intake Endpoint** (`/api/intake`) - schema defined, ready for implementation.
    *   🚧 **Form Validation** - validate submissions against dynamic form definitions.
    *   🚧 **PHI Encryption** - implement dual-layer encryption (patient identity + individual responses).
    *   🔮 **Future:** Integration with Dropbox Sign for consent workflow.
*   **Demo:** 🚧 **Next:** Complete intake endpoint with form validation and PHI encryption.


*   ✅ **User Role Validation:** Implemented database-level enum constraints for USER/ADMIN/SPONSOR roles

*(Future milestones for Trial Management, Consent Workflow, and Sponsor features will build on this production-ready foundation.)*

---

### **9. Current Status & Next Steps**

#### **✅ Completed:**
*   **Database Schema:** Complete form management schema with all necessary tables and relationships.

*   **Form Management API:** 15+ endpoints for full CRUD operations on forms, versions, questions, and their relationships.
*   **Authentication System:** Complete user management with multiple login methods, roles, 2FA, password reset, and email verification.
*   **Performance Optimizations:** Fixed N+1 query problems, race conditions, and implemented database-level aggregations.
*   **API Documentation:** Comprehensive documentation with examples, workflows, and corrected misleading endpoint descriptions.
*   **User Role System:** Database-level enum validation for USER, ADMIN, SPONSOR roles with proper constraints.
*   **Data Population:** Sylva Health intake form with 24 questions successfully populated via script.
*   **Production Readiness:** Clean architecture, optimized queries, comprehensive error handling, and security best practices.

#### **🚧 Ready for Implementation:**
*   **Patient Data Collection:** 
    - ✅ **Database Schema Complete:** `patients` and `patient_responses` tables with dual-layer PHI encryption architecture
    - ✅ **API Structure Defined:** `/api/intake` endpoint specification ready for implementation
    - 🚧 **Implementation Needed:** Form validation logic, PHI encryption/decryption, and response processing

#### **🔮 Next Steps (Priority Order):**
1.  **Patient Intake Implementation:** 
    - 🚧 **High Priority:** Complete `/api/intake` endpoint with dynamic form validation
    - 📋 **Data Flow:** form_version_id + responses → validation → dual-layer PHI encryption → database storage
    - 🔒 **Security:** Implement encryption for patient identity JSON + individual response encryption
2.  **Trial Management System:** Create trial and trial rules management connecting to stable question IDs.
3.  **Matching Engine:** Implement patient-trial matching based on encrypted responses and rules evaluation.
4.  **Consent Workflow:** Integrate Dropbox Sign for automated consent form generation and tracking.
5.  **Frontend Integration:** Coordinate dynamic form rendering from API responses with form validation feedback.
6.  **Advanced Features:** Conditional logic processing, complex validation rules, and form analytics.

---

### **10. API Documentation**

For detailed API documentation including request/response examples, curl commands, and usage workflows, see:

**[Form Management API Documentation](./apis/form-management-api.md)**

This comprehensive guide covers:
- All 15 Form Management API endpoints
- Complete request/response examples with JSON schemas
- Step-by-step workflows for creating and managing forms
- Curl command examples for testing
- Error handling and status codes
- Data models and question types
- PHI handling and security considerations

**[Admin API Documentation](./apis/admin-api.md)**

Complete administrative API documentation:
- Admin-only audit log management endpoints (3 endpoints)
- Advanced filtering and pagination for compliance reporting
- Statistical dashboard metrics and security monitoring
- HIPAA-compliant audit trail access with meta-auditing
- Integration examples for JavaScript/TypeScript and Python
- Security best practices and error handling

**[Audit Logging System Documentation](./audit-logging-system.md)**

Complete documentation for the enterprise-grade audit logging system:
- HIPAA-compliant audit trail capabilities
- Comprehensive event tracking and outcome monitoring
- PHI access logging and security monitoring
- Database schema and querying examples
- Integration guidelines and best practices
- Compliance reporting and data retention policies 