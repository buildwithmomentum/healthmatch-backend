
## Sponsor Portal - Complete Functionality

The Sponsor Portal provides a secure, HIPAA-compliant interface for trial sponsors to review matched patient candidates with comprehensive de-identification and audit logging.

### Overview

Trial Sponsors can:
1. **Dashboard Access** - View only trials they sponsor with summary statistics
2. **Candidate Review** - Browse de-identified matched patients with filtering
3. **Detailed Profiles** - Assess individual candidates with eligibility breakdown
4. **Data Export** - Generate CSV exports for offline review
5. **Consent Access** - **Direct PDF download** of signed consent forms (no external authentication required)

### Security & Compliance Features

- **De-identification**: Patient identifiers anonymized using secure hashing
- **Access Control**: Sponsors limited to their own trials only
- **Audit Logging**: All actions logged for HIPAA compliance
- **Data Privacy**: Age ranges, general locations only (no specific addresses)
- **Consent Verification**: Downloads only available after signed consent

---

### 1. Sponsor Dashboard

**Endpoint:** `GET /api/matching/sponsor/dashboard`  
**Authentication:** Sponsor role required  
**Description:** Main dashboard showing trial summaries and statistics

#### Response Example
```json
{
  "trials": [
    {
      "trial_id": "456e7890-e89b-12d3-a456-426614174001",
      "trial_name": "COVID-19 Vaccine Trial Phase 3",
      "description": "Evaluating efficacy and safety of COVID-19 vaccine",
      "status": "active",
      "total_matches": 45,
      "pending_matches": 20,
      "approved_matches": 15,
      "signed_consents": 10,
      "created_at": "2024-12-01T10:00:00Z",
      "last_match_date": "2025-01-15T14:30:00Z"
    }
  ],
  "total_trials": 3,
  "total_matches_across_trials": 120,
  "dashboard_summary": {
    "active_trials": 2,
    "inactive_trials": 1,
    "total_pending_matches": 45,
    "total_signed_consents": 30,
    "avg_matches_per_trial": 40.0
  }
}
```

#### Usage Example
```bash
curl -X GET "http://localhost:8000/api/matching/sponsor/dashboard" \
  -H "Authorization: Bearer {{access_token}}"
```

---

### 2. List De-identified Matches

**Endpoint:** `GET /api/matching/sponsor/matches`  
**Authentication:** Sponsor role required  
**Description:** List matched candidates with filtering and pagination

#### Query Parameters
```typescript
interface SponsorMatchFilters {
  trial_id?: string;           // Filter by specific trial
  age_min?: number;            // Minimum age (0-120)
  age_max?: number;            // Maximum age (0-120)  
  gender?: string;             // Gender filter
  status?: string;             // Match status filter
  consent_status?: string;     // Consent status filter
  min_match_score?: number;    // Minimum match score (0-100)
  page?: number;               // Page number (default: 1)
  page_size?: number;          // Items per page (1-100, default: 10)
}
```

#### Response Example
```json
{
  "matches": [
    {
      "match_id": "789e1234-e89b-12d3-a456-426614174002",
      "patient": {
        "patient_hash": "a1b2c3d4e5f6",
        "age_range": "25-34",
        "gender": "Female",
        "location_region": "Boston, MA",
        "submission_date": "2025-01-15T10:30:00Z",
        "consent_status": "signed"
      },
      "trial_id": "456e7890-e89b-12d3-a456-426614174001",
      "trial_name": "COVID-19 Vaccine Trial Phase 3",
      "match_score": 85.5,
      "inclusion_score": 100.0,
      "exclusion_score": 0.0,
      "confidence_score": 0.92,
      "matched_rules_count": 4,
      "total_rules_count": 5,
      "status": "pending",
      "evaluated_at": "2025-01-15T10:30:00Z",
      "created_at": "2025-01-15T10:30:00Z"
    }
  ],
  "total_count": 25,
  "page": 1,
  "page_size": 10,
  "total_pages": 3,
  "filters_applied": {
    "trial_id": "456e7890-e89b-12d3-a456-426614174001",
    "status": "pending"
  }
}
```

---

### 3. Detailed Candidate Profile

**Endpoint:** `GET /api/matching/sponsor/candidate/{match_id}`  
**Authentication:** Sponsor role required  
**Description:** Get detailed profile for individual candidate assessment

#### Response Example
```json
{
  "match_id": "789e1234-e89b-12d3-a456-426614174002",
  "patient": {
    "patient_hash": "a1b2c3d4e5f6",
    "age_range": "25-34",
    "gender": "Female",
    "location_region": "Boston, MA",
    "submission_date": "2025-01-15T10:30:00Z",
    "consent_status": "signed"
  },
  "trial_id": "456e7890-e89b-12d3-a456-426614174001",
  "trial_name": "COVID-19 Vaccine Trial Phase 3",
  "match_details": {
    "inclusion_criteria": {
      "total_rules": 4,
      "matched_rules": 4,
      "rule_details": [
        {
          "rule_category": "Age Requirements",
          "operator": ">=",
          "status": "matched",
          "importance": "high"
        },
        {
          "rule_category": "Health Conditions",
          "operator": "contains",
          "status": "matched",
          "importance": "medium"
        }
      ]
    },
    "exclusion_criteria": {
      "total_rules": 1,
      "passed_rules": 1,
      "rule_details": [
        {
          "rule_category": "Medications",
          "operator": "not_contains",
          "status": "not_matched",
          "importance": "medium"
        }
      ]
    },
    "ai_evaluation": {
      "confidence": 0.92,
      "reasoning": "Strong match based on age and health profile"
    },
    "evaluation_timestamp": "2025-01-15T10:30:00Z"
  },
  "eligibility_summary": {
    "overall_fit": "Excellent",
    "match_score": 85.5,
    "key_qualifications": [
      "Strong inclusion criteria match",
      "Minimal exclusion concerns",
      "High AI confidence rating"
    ],
    "considerations": [
      "Awaiting final review"
    ],
    "recommendation": "Highly recommended for approval"
  },
  "match_score": 85.5,
  "inclusion_score": 100.0,
  "exclusion_score": 0.0,
  "confidence_score": 0.92,
  "matched_rules_count": 4,
  "total_rules_count": 5,
  "status": "pending",
  "can_download_consent": true,
  "evaluated_at": "2025-01-15T10:30:00Z",
  "created_at": "2025-01-15T10:30:00Z"
}
```

#### Usage Example
```bash
curl -X GET "http://localhost:8000/api/matching/sponsor/candidate/789e1234-e89b-12d3-a456-426614174002" \
  -H "Authorization: Bearer {{access_token}}"
```

---

### 4. CSV Export

**Endpoint:** `POST /api/matching/sponsor/export`  
**Authentication:** Sponsor role required  
**Description:** Generate CSV export of matched candidates for offline review

#### Request Body
```json
{
  "trial_id": "456e7890-e89b-12d3-a456-426614174001",
  "status": "pending",
  "min_match_score": 70.0,
  "age_min": 25,
  "age_max": 65,
  "gender": "Female",
  "consent_status": "signed",
  "date_from": "2025-01-01T00:00:00Z",
  "date_to": "2025-01-31T23:59:59Z"
}
```

#### Response Example
```json
{
  "export_id": "exp_a1b2c3d4e5f6",
  "download_url": "/api/matching/sponsor/download/exp_a1b2c3d4e5f6",
  "filename": "matched_candidates_2025-01-15_143022.csv",
  "record_count": 25,
  "filters_applied": {
    "trial_id": "456e7890-e89b-12d3-a456-426614174001",
    "status": "pending",
    "min_match_score": 70.0
  },
  "expires_at": "2025-01-15T16:30:00Z",
  "generated_at": "2025-01-15T15:30:00Z"
}
```

#### CSV Format
```csv
Patient Hash,Age Range,Gender,Location Region,Submission Date,Consent Status,Trial Name,Match Score,Inclusion Score,Exclusion Score,Confidence Score,Matched Rules,Total Rules,Status,Evaluated Date,Created Date
a1b2c3d4e5f6,25-34,Female,Boston MA,2025-01-15T10:30:00Z,signed,COVID-19 Vaccine Trial Phase 3,85.5,100.0,0.0,0.92,4,5,pending,2025-01-15T10:30:00Z,2025-01-15T10:30:00Z
```

---

### 5. Download CSV Export

**Endpoint:** `GET /api/matching/sponsor/download/{export_id}`  
**Authentication:** Sponsor role required  
**Description:** Download previously generated CSV export file

#### Security Features
- **Temporary Links**: Download URLs expire after 1 hour
- **Unique IDs**: Export IDs are non-guessable and unique
- **Access Logging**: All downloads logged for compliance

#### Usage Example
```bash
curl -X GET "http://localhost:8000/api/matching/sponsor/download/exp_a1b2c3d4e5f6" \
  -H "Authorization: Bearer {{access_token}}" \
  -o matched_candidates.csv
```

---

### 6. Download Consent Form

**Endpoint:** `GET /api/matching/sponsor/consent/{match_id}`  
**Authentication:** Sponsor role required  
**Description:** Download signed consent form PDF for authorized candidates

#### Security Requirements
- **Signed Consent**: Available for candidates with `signed` or `completed` consent status
- **Consent Status Support**: 
  - `signed`: Patient has electronically signed the consent form
  - `completed`: Consent form is fully processed and document is available
- **Trial Access**: Sponsors can only access consent forms for their trials
- **Full Authorization**: Requires complete patient consent verification
- **Backend Proxy**: PDF fetched from Dropbox Sign using secure API credentials
- **No External Authentication**: Sponsors don't need Dropbox Sign credentials

#### Response Details
- **Content Type**: `application/pdf`
- **Response Headers**:
  - `Content-Disposition: attachment; filename=consent_form_{patient_hash}_{trial_name}.pdf`
  - `Content-Length: {file_size_bytes}`
- **File Format**: PDF document with signed consent form
- **Filename Pattern**: `consent_form_{patient_hash}_{trial_name}.pdf`

#### Usage Examples

**Download PDF file:**
```bash
curl -X GET "http://localhost:8000/api/matching/sponsor/consent/789e1234-e89b-12d3-a456-426614174002" \
  -H "Authorization: Bearer {{access_token}}" \
  --output consent_form.pdf
```

**Check file info before download:**
```bash
curl -I "http://localhost:8000/api/matching/sponsor/consent/789e1234-e89b-12d3-a456-426614174002" \
  -H "Authorization: Bearer {{access_token}}"
```

**Response Headers Example:**
```
HTTP/1.1 200 OK
content-disposition: attachment; filename=consent_form_a1b2c3d4e5f6_COVID-19_Vaccine_Trial_Phase_3.pdf
content-length: 478087
content-type: application/pdf
```

#### Error Responses

**404 Not Found - Consent Not Available:**
```json
{
  "detail": "Consent form is not signed yet"
}
```

**404 Not Found - Match Not Accessible:**
```json
{
  "detail": "Match not found or not accessible by sponsor"
}
```

**403 Forbidden - Non-sponsor Access:**
```json
{
  "detail": "Only sponsors can download consent forms"
}
```

---

### Technical Implementation

#### PDF Download Architecture

The consent form download endpoint implements a **secure proxy pattern** to provide seamless PDF access:

**Flow Diagram:**
```
Sponsor Request → Backend API → Dropbox Sign API → PDF Response → Sponsor
```

**Security Benefits:**
1. **No External Dependencies**: Sponsors don't need Dropbox Sign accounts or credentials
2. **Credential Protection**: Backend uses secure API keys, not exposed to frontend
3. **Access Control**: Full authentication and authorization through existing system
4. **Audit Trail**: Complete logging of all download attempts and successes

**Implementation Details:**
- **Dropbox Integration**: Uses `DropboxSignClient.download_files()` method
- **File Streaming**: Direct binary content transfer for large PDFs
- **Error Handling**: Graceful fallback for API failures
- **Filename Generation**: Descriptive naming pattern for downloaded files

**Performance Considerations:**
- **Memory Efficient**: Streams PDF content without storing on disk
- **Response Size**: Typical consent forms range 200KB-500KB
- **Timeout Handling**: Robust handling of Dropbox Sign API delays

#### Best Practices for PDF Downloads

**File Management:**
```bash
# Create organized download directory
mkdir -p ./consent_forms/trial_name/

# Download with descriptive naming
curl -X GET "/api/matching/sponsor/consent/{match_id}" \
  -H "Authorization: Bearer {token}" \
  --output "./consent_forms/trial_name/consent_$(date +%Y%m%d)_{match_id}.pdf"
```

**Error Handling:**
```python
def download_consent_form(api_client, match_id: str) -> Optional[bytes]:
    """Safely download consent form with error handling."""
    try:
        response = api_client.get(f"/api/matching/sponsor/consent/{match_id}")
        
        if response.status_code == 200:
            # Verify it's actually a PDF
            if response.headers.get('content-type') == 'application/pdf':
                return response.content
            else:
                logger.error(f"Unexpected content type: {response.headers.get('content-type')}")
                return None
                
        elif response.status_code == 404:
            logger.info(f"Consent form not yet available for match {match_id}")
            return None
        else:
            logger.error(f"Download failed: {response.status_code}")
            return None
            
    except requests.RequestException as e:
        logger.error(f"Network error downloading consent: {e}")
        return None
```

**Integration Considerations:**
- **Check `can_download_consent`** flag in candidate profile before attempting download
- **Handle temporary Dropbox Sign API outages** gracefully
- **Store downloaded files securely** with proper access controls
- **Implement retry logic** for failed downloads with exponential backoff

---

### Audit & Compliance

All sponsor actions are comprehensively logged:

**Dashboard Access**:
- User ID and timestamp
- Number of trials and matches viewed
- Dashboard summary statistics

**Candidate Browsing**:
- Filters applied and results returned
- Individual patient hashes viewed (no actual patient IDs)
- Match scores and trial information

**Profile Views**:
- Detailed candidate profile access
- Patient hash and trial information
- Eligibility assessment details

**Data Exports**:
- Export generation with filters applied
- Number of records exported
- Download activity tracking

**Consent Downloads**:
- Patient hash and trial information
- PDF file access and download success/failure
- File details (filename, size in bytes)
- Dropbox Sign integration status
- Document download timestamps

This comprehensive audit trail ensures full HIPAA compliance and regulatory oversight while providing sponsors with the tools they need for effective candidate review and selection. 