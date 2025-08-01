# Updated Milestones 3 & 4: Consent-First Workflow

This document outlines the revised Milestones 3 and 4 based on the new consent-first workflow architecture. These milestones replace the original intake-first approach with an embedded consent signing experience.

---

## **Milestone 3: Consent-First Integration & Patient Management**

**Goal:** Implement the consent-first workflow where patients must sign consent before accessing intake forms, and establish the core patient data management system.

### **User Stories:**
- **(Patient)** ...provide my email and name to initiate the consent process through an embedded signing experience.
- **(System)** ...create embedded Dropbox Sign consent forms and capture patient data directly from signed consent documents.
- **(System)** ...validate that a patient has signed consent before allowing access to detailed intake forms.
- **(System)** ...create patient records from consent data and link subsequent intake responses to existing patients.
- **(Admin)** ...view all patients with their consent status and basic information captured from consent forms.
- **(Admin)** ...see detailed patient responses linked to their consent records.
- **(System)** ...run the matching engine against patients who have completed both consent and intake processes.

### **Technical Implementation:**
- Refactor consent service to support embedded signing workflow
- Update database schema to make `patient_id` nullable in consent requests
- Implement consent-first patient creation from Dropbox Sign webhook data
- Create new API endpoints: `/api/consent/initiate` and `/api/consent/webhook`
- Update intake service to work with existing patients rather than creating new ones
- Integrate matching engine to process fully consented and surveyed patients

### **Demo Requirements:**
Show the complete consent-first flow: patient provides email → embedded consent signing → patient record creation → intake form unlock → form submission → matching engine execution. Demonstrate admin view of patients with consent status and linked intake responses.

---

## **Milestone 4: Sponsor Portal & System Finalization**

**Goal:** Complete the sponsor portal with secure access to matched candidates, implement data export capabilities, and finalize all administrative features for production readiness.

### **User Stories:**
- **(Sponsor)** ...securely log in to the sponsor portal and view only trials I'm associated with.
- **(Sponsor)** ...see a list of de-identified patient candidates matched to my trials (only for patients with completed consent + intake).
- **(Sponsor)** ...export matched candidate lists to CSV format for external review.
- **(Sponsor)** ...securely download signed consent forms for fully authorized candidates.
- **(Admin)** ...view a comprehensive dashboard with key metrics (total patients, consent completion rates, matching statistics).
- **(Admin)** ...access detailed audit logs showing consent signatures, data access, and system events.
- **(System)** ...maintain HIPAA compliance with proper PHI encryption and audit trails throughout the consent-first workflow.

### **Technical Implementation:**
- Complete sponsor authentication and role-based access control
- Implement sponsor dashboard with trial-specific matched candidates
- Create CSV export functionality for de-identified patient data
- Secure consent document download system for sponsors
- Enhanced admin dashboard with consent-first workflow metrics
- Comprehensive audit logging for consent signatures and data access
- Final API documentation covering consent-first endpoints
- Security and performance review of all consent-first workflow components

### **Demo Requirements:**
Full system walkthrough: sponsor login → view trial matches (consent + intake completed patients) → export CSV → download signed consent documents. Show admin dashboard with consent completion metrics and populated audit logs including consent signature events and sponsor data access.

---

## **Key Changes from Original Milestones**

### **Workflow Architecture Changes:**
1. **Consent-First Focus:** Both milestones now center around the new workflow where consent precedes intake
2. **Embedded Signing:** Milestone 3 emphasizes the embedded consent experience rather than email-based consent
3. **Patient Data Flow:** Updated to reflect patient creation from consent data rather than intake data
4. **Matching Logic:** Now operates on patients who have completed both consent AND intake processes

### **Feature Enhancements:**
5. **Admin Features:** Enhanced to show consent status and completion rates
6. **Sponsor Access:** Clarified that sponsors only see candidates who have completed the full consent + intake flow
7. **Audit Logging:** Expanded to include consent signature events and embedded signing metadata
8. **API Endpoints:** New consent-first endpoints replace the original intake-first approach

### **User Experience Improvements:**
9. **Seamless Flow:** Single-page experience with embedded consent signing
10. **Reduced Friction:** No email interruption or external navigation required
11. **Better Compliance:** Explicit consent before any data collection
12. **Enhanced Security:** Consent metadata captured for audit purposes

---

## **Implementation Priority**

### **Milestone 3 Critical Path:**
1. Database schema updates (nullable patient_id in consent_requests)
2. Consent service refactoring for embedded signing
3. New API endpoints for consent initiation and webhooks
4. Patient creation from consent webhook data
5. Intake service updates to work with existing patients
6. Admin interface updates for consent status visibility

### **Milestone 4 Critical Path:**
1. Sponsor authentication and RBAC completion
2. Trial-specific matching results for sponsors
3. CSV export functionality implementation
4. Consent document download security
5. Enhanced admin dashboard with consent metrics
6. Comprehensive audit logging system
7. Final API documentation and security review

---

## **Success Metrics**

### **Milestone 3:**
- ✅ Embedded consent signing functional with 100% success rate
- ✅ Patient records created from consent data without manual intervention
- ✅ Intake forms only accessible post-consent with proper validation
- ✅ Admin can view all patients with consent status
- ✅ Matching engine processes fully consented patients

### **Milestone 4:**
- ✅ Sponsors can securely access only their trial matches
- ✅ CSV export generates de-identified data correctly
- ✅ Consent documents downloadable with proper authorization
- ✅ Admin dashboard shows consent completion rates and system metrics
- ✅ Audit logs capture all consent and data access events
- ✅ System passes security and performance review

These updated milestones align with the consent-first architecture while maintaining all core functionality required for successful demo presentations and production deployment.
