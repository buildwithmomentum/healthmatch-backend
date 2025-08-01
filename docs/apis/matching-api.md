# Matching Engine API Documentation

## Table of Contents

1. [Overview](#overview)
2. [Authentication](#authentication)
3. [Matching Endpoints](#matching-endpoints)
   - [Trigger Manual Matching](#trigger-manual-matching) - `POST /api/matching/trigger`
   - [List Matches](#list-matches) - `GET /api/matching/matches`
   - [Get Match Details](#get-match-details) - `GET /api/matching/matches/{match_id}`
   - [Update Match Status](#update-match-status) - `PUT /api/matching/matches/{match_id}/status`
   - [Get Matching Statistics](#get-matching-statistics) - `GET /api/matching/statistics`
   - [Get Trial Matches](#get-trial-matches) - `GET /api/matching/trials/{trial_id}/matches`
5. [Error Responses](#error-responses)
6. [Data Models](#data-models)
7. [Workflow Guide](#workflow-guide)

---
## Overview

The Matching Engine API provides endpoints for managing patient-trial matching operations. The system automatically evaluates patients against clinical trial eligibility criteria and provides tools for reviewing match results.

**Key Features**:
- **🤖 AI-Powered Text Evaluation**: Advanced medical text analysis using OpenAI GPT-4o-mini
- **Real Patient Data Processing**: Full encryption/decryption of actual patient PHI data
- **Automatic Matching**: Triggered when patient consent is signed
- **Manual Matching**: Admin-triggered re-evaluation 
- **Comprehensive Evaluation**: Support for all question types with intelligent reasoning
- **Medical Terminology Understanding**: Handles synonyms, abbreviations, and negations
- **Match Management**: Status updates and review tracking with AI confidence scores
- **Role-Based Access**: Admin and Sponsor access controls
- **HIPAA-Compliant De-identification**: Real patient data properly anonymized for sponsors

**Base URL**: `/api/matching`

### ⚙️ **AI Setup Requirements**

To enable AI-powered text evaluation:

1. **Environment Variables**:
   ```bash
   OPENAI_API_KEY=your_openai_api_key
   OPENAI_MODEL=gpt-4o-mini
   OPENAI_TEMPERATURE=0.1
   ```

2. **Fallback Behavior**: If OpenAI API is unavailable, the system automatically falls back to basic string matching to ensure reliability.

3. **HIPAA Compliance**: AI evaluation is designed with medical data privacy in mind - minimal data retention and secure transmission.

### 🔐 **Real Patient Data Processing**

The system  processes ** encrypted patient PHI data**:

- **Data Source**:  patient intake form submissions with encrypted PHI
- **Decryption**: Uses production-grade AES-256 encryption via Fernet
- **PHI Fields**: Full name, email, phone number, age, and form responses
- **De-identification**: Secure hashing and anonymization for sponsor access
- **Audit Trail**: All PHI access logged for HIPAA compliance

---

## Authentication

All endpoints require JWT token with appropriate role.

**Header**: `Authorization: Bearer {token}`

### Access Control
- **👑 Admins**: Full access to all matching operations
- **🏢 Sponsors**: Access to their trial matches only

---

## Matching Endpoints

### Trigger Manual Matching

**Endpoint**: `POST /api/matching/trigger`
**Auth**: Admin required

Manually trigger matching for a patient against trials (all active trials or specific trials).

#### Request

**Match against all active trials:**
```json
{
  "patient_id": "123e4567-e89b-12d3-a456-426614174000"
}
```

**Match against specific trials:**
```json
{
  "patient_id": "123e4567-e89b-12d3-a456-426614174000",
  "trial_ids": [
    "456e7890-e89b-12d3-a456-426614174001",
    "789e1234-e89b-12d3-a456-426614174002"
  ]
}
```

#### Curl Examples

**Trigger matching against all active trials:**
```bash
curl -X POST "http://localhost:8000/api/matching/trigger" \
  -H "Authorization: Bearer {{access_token}}" \
  -H "Content-Type: application/json" \
  -d '{
    "patient_id": "123e4567-e89b-12d3-a456-426614174000"
  }'
```

**Trigger matching against specific trials:**
```bash
curl -X POST "http://localhost:8000/api/matching/trigger" \
  -H "Authorization: Bearer {{access_token}}" \
  -H "Content-Type: application/json" \
  -d '{
    "patient_id": "123e4567-e89b-12d3-a456-426614174000",
    "trial_ids": [
      "456e7890-e89b-12d3-a456-426614174001",
      "789e1234-e89b-12d3-a456-426614174002"
    ]
  }'
```

#### Response

**Response for all trials:**
```json
{
  "patient_id": "123e4567-e89b-12d3-a456-426614174000",
  "matches_created": 3,
  "matches_updated": 0,
  "total_trials_evaluated": 8,
  "message": "Matching completed against all active trials. 3 matches created."
}
```

**Response for specific trials:**
```json
{
  "patient_id": "123e4567-e89b-12d3-a456-426614174000",
  "matches_created": 2,
  "matches_updated": 0,
  "total_trials_evaluated": 2,
  "message": "Matching completed against 2 specific trials. 2 matches created."
}
```

### List Matches

**Endpoint**: `GET /api/matching/matches`
**Auth**: Admin required

Retrieve paginated list of matches with filtering.

#### Query Parameters
- `skip`: Records to skip (default: 0)
- `limit`: Max records (default: 50, max: 100)
- `status`: Filter by status (pending, approved, rejected, contacted)
- `trial_id`: Filter by trial
- `patient_id`: Filter by patient

#### Curl Examples

**Get all matches (default pagination):**
```bash
curl -X GET "http://localhost:8000/api/matching/matches" \
  -H "Authorization: Bearer {{access_token}}"
```

**Get pending matches with pagination:**
```bash
curl -X GET "http://localhost:8000/api/matching/matches?status=pending&skip=0&limit=10" \
  -H "Authorization: Bearer {{access_token}}"
```

**Filter by specific patient:**
```bash
curl -X GET "http://localhost:8000/api/matching/matches?patient_id=123e4567-e89b-12d3-a456-426614174000" \
  -H "Authorization: Bearer {{access_token}}"
```

**Filter by trial and status:**
```bash
curl -X GET "http://localhost:8000/api/matching/matches?trial_id=456e7890-e89b-12d3-a456-426614174001&status=approved" \
  -H "Authorization: Bearer {{access_token}}"
```

#### Response
```json
{
  "matches": [
    {
      "id": "789e1234-e89b-12d3-a456-426614174002",
      "patient_id": "123e4567-e89b-12d3-a456-426614174000",
      "trial_id": "456e7890-e89b-12d3-a456-426614174001",
      "trial_name": "COVID-19 Vaccine Trial Phase 3",
      "match_score": 85.5,
      "status": "pending",
      "evaluated_at": "2025-01-15T10:30:00Z",
      "created_at": "2025-01-15T10:30:00Z"
    }
  ],
  "total_count": 15,
  "page": 1,
  "page_size": 10,
  "message": "Retrieved 10 matches (page 1)"
}
```

### Get Match Details

**Endpoint**: `GET /api/matching/matches/{match_id}`
**Auth**: Admin required

Get comprehensive details about a specific match.

#### Curl Examples

```bash
curl -X GET "http://localhost:8000/api/matching/matches/789e1234-e89b-12d3-a456-426614174002" \
  -H "Authorization: Bearer {{access_token}}"
```

#### Response
```json
{
  "id": "789e1234-e89b-12d3-a456-426614174002",
  "patient_id": "123e4567-e89b-12d3-a456-426614174000",
  "trial_id": "456e7890-e89b-12d3-a456-426614174001",
  "match_score": 85.5,
  "inclusion_score": 100.0,
  "exclusion_score": 0.0,
  "status": "pending",
  "matched_rules_count": 4,
  "total_rules_count": 5,
  "matching_details": {
    "inclusion_rules": {"total": 4, "matched": 4, "failed": []},
    "exclusion_rules": {"total": 1, "matched": 0, "passed": 1},
    "evaluations": [
      {
        "rule_id": "rule-uuid-1",
        "question_id": "age-question-uuid",
        "matched": true,
        "details": "45.0 >= 18.0 = True",
        "confidence": 1.0,
        "rule_type": "inclusion"
      },
      {
        "rule_id": "rule-uuid-2",
        "question_id": "medical-history-uuid",
        "matched": true,
        "details": "AI evaluation: Patient mentions 'T2DM controlled with metformin' which is medical terminology for Type 2 Diabetes, satisfying the diabetes criterion",
        "confidence": 0.95,
        "rule_type": "inclusion",
        "ai_reasoning": "T2DM is a medical abbreviation for Type 2 Diabetes Mellitus, which satisfies the diabetes criterion",
        "ai_model": "gpt-4o-mini",
        "tokens_used": 87
      }
    ],
    "ai_evaluation": {
      "text_evaluations_count": 1,
      "average_confidence": 0.95,
      "models_used": ["gpt-4o-mini"],
      "total_tokens_used": 87
    }
  },
  "evaluated_at": "2025-01-15T10:30:00Z",
  "created_at": "2025-01-15T10:30:00Z"
}
```

### Update Match Status

**Endpoint**: `PUT /api/matching/matches/{match_id}/status`
**Auth**: Admin required

Update match review status with notes.

#### Request
```json
{
  "status": "approved",
  "review_notes": "Patient meets all criteria and is an excellent candidate"
}
```

#### Curl Examples

**Approve a match:**
```bash
curl -X PUT "http://localhost:8000/api/matching/matches/789e1234-e89b-12d3-a456-426614174002/status" \
  -H "Authorization: Bearer {{access_token}}" \
  -H "Content-Type: application/json" \
  -d '{
    "status": "approved",
    "review_notes": "Patient meets all criteria and is an excellent candidate"
  }'
```

**Reject a match:**
```bash
curl -X PUT "http://localhost:8000/api/matching/matches/789e1234-e89b-12d3-a456-426614174002/status" \
  -H "Authorization: Bearer {{access_token}}" \
  -H "Content-Type: application/json" \
  -d '{
    "status": "rejected",
    "review_notes": "Patient does not meet eligibility criteria"
  }'
```

**Mark as contacted:**
```bash
curl -X PUT "http://localhost:8000/api/matching/matches/789e1234-e89b-12d3-a456-426614174002/status" \
  -H "Authorization: Bearer {{access_token}}" \
  -H "Content-Type: application/json" \
  -d '{
    "status": "contacted",
    "review_notes": "Initial contact made, patient interested"
  }'
```

Valid statuses: `pending`, `approved`, `rejected`, `contacted`

### Get Matching Statistics

**Endpoint**: `GET /api/matching/statistics`
**Auth**: Admin required

Get system-wide matching statistics.

#### Curl Examples

```bash
curl -X GET "http://localhost:8000/api/matching/statistics" \
  -H "Authorization: Bearer {{access_token}}"
```

#### Response
```json
{
  "total_matches": 150,
  "pending_matches": 45,
  "approved_matches": 75,
  "rejected_matches": 25,
  "contacted_matches": 5,
  "average_match_score": 78.5,
  "total_patients_matched": 50,
  "total_active_trials": 12
}
```

### Get Trial Matches

**Endpoint**: `GET /api/matching/trials/{trial_id}/matches`
**Auth**: Sponsor or Admin

Get matches for a specific trial. Sponsors can only access their own trials.

#### Query Parameters
- `skip`: Records to skip (default: 0)
- `limit`: Max records (default: 50, max: 100)
- `status`: Filter by status (pending, approved, rejected, contacted)

#### Curl Examples

**Admin - Get all matches for a trial:**
```bash
curl -X GET "http://localhost:8000/api/matching/trials/456e7890-e89b-12d3-a456-426614174001/matches" \
  -H "Authorization: Bearer {{access_token}}"
```

**Sponsor - Get approved matches for their trial:**
```bash
curl -X GET "http://localhost:8000/api/matching/trials/456e7890-e89b-12d3-a456-426614174001/matches?status=approved" \
  -H "Authorization: Bearer {{sponsor_token}}"
```

**Paginated results:**
```bash
curl -X GET "http://localhost:8000/api/matching/trials/456e7890-e89b-12d3-a456-426614174001/matches?skip=10&limit=5" \
  -H "Authorization: Bearer {{sponsor_token}}"
```

#### Response
```json
{
  "matches": [
    {
      "id": "789e1234-e89b-12d3-a456-426614174002",
      "patient_id": "123e4567-e89b-12d3-a456-426614174000",
      "trial_id": "456e7890-e89b-12d3-a456-426614174001",
      "match_score": 85.5,
      "status": "approved",
      "evaluated_at": "2025-01-15T10:30:00Z",
      "reviewed_at": "2025-01-15T14:20:00Z",
      "review_notes": "Excellent candidate"
    }
  ],
  "total_count": 8,
  "trial_name": "COVID-19 Vaccine Trial Phase 3",
  "message": "Retrieved 1 matches for trial"
}
```

---

## Error Responses

| Status | Description | Example |
|--------|-------------|---------|
| `400` | Bad Request | `{"detail": "Invalid status"}` |
| `401` | Unauthorized | `{"detail": "Not authenticated"}` |
| `403` | Forbidden | `{"detail": "Admin access required"}` |
| `404` | Not Found | `{"detail": "Match not found"}` |
| `500` | Server Error | `{"detail": "Error triggering matching"}` |

---

## Data Models

### Question Type Support

| Type | Operators | Example | AI Features |
|------|-----------|---------|-------------|
| `number` | `equals`, `greater_than`, `less_than`, etc. | Age >= 18 | - |
| `boolean` | `equals`, `not_equals` | Pregnant == false | - |
| `single-choice` | `equals`, `in`, `not_in` | Gender == "Female" | - |
| `multi-choice` | `contains`, `not_contains` | Medications contains "Insulin" | - |
| `text` | `contains`, `not_contains`, `equals`, `not_equals` | Medical history contains "diabetes" | **🤖 AI-Powered**: Medical terminology, synonyms, abbreviations, negation detection, confidence scoring |

### Match Statuses

- **pending**: New match awaiting review
- **approved**: Match approved by admin
- **rejected**: Match rejected by admin
- **contacted**: Patient has been contacted

### AI Text Evaluation Features

The matching engine now includes **advanced AI-powered text evaluation** for medical text questions using **OpenAI GPT-4o-mini** via the Chat Completions API.

#### 🧠 **AI Capabilities**

| Feature | Description | Example |
|---------|-------------|---------|
| **Medical Terminology** | Understands medical terms, synonyms, and abbreviations | "T2DM" = "Type 2 Diabetes" = "diabetes mellitus" |
| **Negation Detection** | Properly handles negative statements | "No history of heart disease" ≠ "heart disease" |
| **Context Understanding** | Considers medical context and relationships | "Migraines" may relate to "severe headaches" |
| **Confidence Scoring** | Provides 0.0-1.0 confidence scores | High confidence: 0.9+, Uncertain: 0.5-0.6 |
| **Fallback Protection** | Falls back to basic matching if AI unavailable | Ensures system reliability |

#### 🤖 **AI Evaluation Examples**

**Medical Terminology Recognition:**
```json
{
  "patient_response": "I have T2DM controlled with metformin",
  "rule": "contains 'diabetes'",
  "ai_result": {
    "matched": true,
    "confidence": 0.95,
    "reasoning": "T2DM is a medical abbreviation for Type 2 Diabetes Mellitus, which satisfies the diabetes criterion"
  }
}
```

**Negation Handling:**
```json
{
  "patient_response": "No history of heart disease or cardiac issues",
  "rule": "contains 'heart disease'",
  "ai_result": {
    "matched": false,
    "confidence": 0.98,
    "reasoning": "Patient explicitly states 'No history of heart disease', indicating they do not have this condition"
  }
}
```

**Synonym Recognition:**
```json
{
  "patient_response": "I suffer from severe migraines weekly",
  "rule": "contains 'headaches'",
  "ai_result": {
    "matched": true,
    "confidence": 0.85,
    "reasoning": "Migraines are a specific type of severe headache, satisfying the headache criterion"
  }
}
```

#### ⚙️ **Configuration**

- **Model**: `gpt-4o-mini` (cost-effective, optimized for reasoning tasks)
- **API**: OpenAI Chat Completions (optimized for conversational responses)
- **Temperature**: `0.1` (low for consistent medical evaluations)
- **Token Limit**: Unlimited (allows complete medical reasoning without artificial constraints)
- **Fallback**: Basic string matching when AI unavailable

---

## Workflow Guide

### Complete End-to-End Flow Story

#### 1. Patient Intake Submission
```bash
# Patient fills out intake form on frontend
POST /api/intake
{
  "form_version": "sylva_intake_v1",
  "responses": {
    "age": 45,
    "medical_conditions": "Diabetes",
    "contact_info": {
      "full_name": "John Doe",
      "email": "john@example.com",
      "phone": "+1234567890"
    }
  }
}
```

#### 2. Automatic Consent Trigger
- System extracts patient contact info
- Creates encrypted patient record in database
- **Automatically triggers consent form via Dropbox Sign**
- Patient receives email with consent form link

#### 3. Patient Consent Journey
```mermaid
sequenceDiagram
    participant P as Patient
    participant DS as Dropbox Sign
    participant WH as Webhook Handler
    participant ME as Matching Engine
    participant DB as Database
    participant S as Sponsor

    P->>DS: Clicks email link
    DS->>WH: POST /webhooks/consent (viewed)
    WH->>DB: Update status = 'viewed'
    
    P->>DS: Signs consent form
    DS->>WH: POST /webhooks/consent (signed)
    WH->>DB: Update status = 'signed'
    
    Note over WH,ME: AUTOMATIC MATCHING TRIGGER
    WH->>ME: trigger_matching_for_patient(patient_id)
    ME->>DB: Get patient responses & active trials
    ME->>ME: Evaluate rules for each trial
    ME->>DB: Create match records with scores
    ME->>WH: Return matches created
    
    Note over S: Sponsor Notification
    DB->>S: New matches available for review
```

#### 4. Consent Webhook Processing
```bash
# Dropbox Sign sends webhook when patient signs
POST /webhooks/consent
{
  "event": {
    "event_type": "signature_request_signed",
    "signature_request": {
      "signature_request_id": "abc123",
      "is_complete": true
    }
  }
}

# System processes webhook:
# 1. Updates consent_requests.status = 'signed'
# 2. Triggers matching engine automatically
# 3. Creates match records
# 4. Logs all actions for audit
```

#### 5. Automatic Matching Execution
```python
# Matching engine automatically evaluates patient with AI
def process_signed_consent(consent_request):
    # 1. Get patient responses (encrypted) -
    patient_responses = get_patient_responses(consent_request.patient_id)
    
    # 2. Get all active trials
    active_trials = get_active_trials()
    
    # 3. Evaluate against each trial with AI-powered text analysis
    for trial in active_trials:
        rules = get_trial_rules(trial.id)
        # AI evaluation for text questions, standard evaluation for others
        # decrypted patient PHI data for accurate matching
        match_result = evaluate_patient_rules_with_ai(patient_responses, rules)
        
        if match_result.is_match:
            create_match_record(patient_id, trial.id, match_result)
    
    # 4. Notify relevant sponsors with de-identified  patient data
    notify_sponsors_of_new_matches()
```

#### 6. Match Results Available
```json
// Matches created automatically with AI evaluation
{
  "patient_id": "123e4567-e89b-12d3-a456-426614174000",
  "matches": [
    {
      "trial_id": "trial-diabetes-001",
      "match_score": 92.5,
      "status": "pending",
      "inclusion_score": 100.0,
      "exclusion_score": 0.0,
      "ai_evaluation": {
        "text_evaluations_count": 2,
        "average_confidence": 0.93,
        "models_used": ["gpt-4o-mini"],
        "total_tokens_used": 156
      }
    },
    {
      "trial_id": "trial-cardio-002", 
      "match_score": 78.0,
      "status": "pending",
      "inclusion_score": 85.0,
      "exclusion_score": 10.0,
      "ai_evaluation": {
        "text_evaluations_count": 1,
        "average_confidence": 0.87,
        "models_used": ["gpt-4o-mini"],
        "total_tokens_used": 89
      }
    }
  ]
}
```

#### 7. Sponsor Dashboard Updates
- Sponsors log into their dashboard
- See new pending matches for their trials
- Can review patient details (de-identified)
- Can approve/reject matches for contact

### Automatic Matching (Primary Flow)

**This is the main production flow - completely automated:**

1. **Patient Intake** → Patient submits form via `/api/intake`
2. **Consent Trigger** → System automatically sends consent via Dropbox Sign
3. **Patient Signs** → Patient receives email and signs consent form
4. **Webhook Fires** → Dropbox Sign sends signed event to `/webhooks/consent`
5. **Auto Matching** → Webhook handler triggers `trigger_matching_for_patient()`
6. **Match Creation** → System evaluates all active trials and creates matches
7. **Sponsor Notification** → Sponsors see new matches in their dashboard

### Manual Matching (Admin)

```bash
# Trigger manual matching against all active trials
curl -X POST "http://localhost:8000/api/matching/trigger" \
  -H "Authorization: Bearer {{access_token}}" \
  -H "Content-Type: application/json" \
  -d '{"patient_id": "123e4567-e89b-12d3-a456-426614174000"}'

# Trigger manual matching against specific trials
curl -X POST "http://localhost:8000/api/matching/trigger" \
  -H "Authorization: Bearer {{access_token}}" \
  -H "Content-Type: application/json" \
  -d '{
    "patient_id": "123e4567-e89b-12d3-a456-426614174000",
    "trial_ids": [
      "456e7890-e89b-12d3-a456-426614174001",
      "789e1234-e89b-12d3-a456-426614174002"
    ]
  }'

# Review results
curl -X GET "http://localhost:8000/api/matching/matches?patient_id=123e4567-e89b-12d3-a456-426614174000" \
  -H "Authorization: Bearer {{access_token}}"
```

### Match Review Process

```bash
# Get pending matches
curl -X GET "http://localhost:8000/api/matching/matches?status=pending" \
  -H "Authorization: Bearer {{access_token}}"

# Get match details
curl -X GET "http://localhost:8000/api/matching/matches/{match_id}" \
  -H "Authorization: Bearer {{access_token}}"

# Approve match
curl -X PUT "http://localhost:8000/api/matching/matches/{match_id}/status" \
  -H "Authorization: Bearer {{access_token}}" \
  -d '{"status": "approved", "review_notes": "Excellent candidate"}'
```

### Sponsor Workflow

```bash
# View trial matches (sponsors can only access their own trials)
curl -X GET "http://localhost:8000/api/matching/trials/{trial_id}/matches" \
  -H "Authorization: Bearer {{sponsor_token}}"

# Filter by approved matches
curl -X GET "http://localhost:8000/api/matching/trials/{trial_id}/matches?status=approved" \
  -H "Authorization: Bearer {{sponsor_token}}"
```

### Best Practices

**For Admins:**
- Monitor statistics regularly
- Review pending matches promptly
- Use manual matching after rule changes
- Document decisions in review notes
- **🤖 Review AI confidence scores** - Pay attention to low confidence (<0.7) text evaluations
- **Monitor AI token usage** for cost management
- **Verify AI evaluations** for critical medical criteria
- **✅ Data Authenticity** - All patient data encrypted, ensuring accurate clinical assessments

**For Sponsors:**
- Monitor approved matches for recruitment
- Track contacted patients
- Use match scores to prioritize candidates
- **🧠 Leverage AI insights** - Review AI reasoning for better candidate understanding
- **Focus on high-confidence matches** (>0.8) for priority recruitment

**For AI Text Evaluation:**
- **Configure environment variables** properly for optimal AI performance
- **Test text questions** with various medical terminology after setup
- **Monitor fallback events** to ensure system reliability
- **Review AI reasoning** for medical accuracy and context understanding

The matching engine provides automated, comprehensive patient-trial evaluation with **AI-powered medical text understanding**, detailed tracking, and flexible review processes for effective clinical trial management.

## Sponsor Endpoints

> **📋 Complete Sponsor Portal API**: For full sponsor functionality including dashboard, candidate profiles, CSV exports, and consent form downloads, see the [Sponsor Portal API Documentation](./sponsor-portal-api.md).

### Get De-identified Matched Patient Data
**Endpoint:** `GET /api/matching/sponsor/matches`  
**Authentication:** Sponsor role required  
**Description:** Returns de-identified matched patient data with comprehensive filtering and pagination

#### Security Features
- **Patient Anonymization:** Patient identifiers are replaced with secure hashes
- **Data De-identification:** Only non-PHI data is returned (age ranges, general location)
- **Access Control:** Sponsors can only access matches for their own trials
- **Audit Logging:** All access is logged for HIPAA compliance
- **Rate Limiting:** Maximum 100 items per page to prevent data mining

#### Query Parameters
```typescript
interface SponsorMatchFilters {
  trial_id?: string;           // Filter by specific trial ID
  age_min?: number;            // Minimum age (0-120)
  age_max?: number;            // Maximum age (0-120)
  gender?: string;             // Gender filter
  status?: string;             // Match status (pending, approved, rejected, contacted)
  consent_status?: string;     // Consent form status
  min_match_score?: number;    // Minimum match score (0-100)
  page?: number;               // Page number (default: 1)
  page_size?: number;          // Items per page (1-100, default: 10)
}
```

#### Example Request
```bash
curl -X GET "http://localhost:8000/api/matching/sponsor/matches?trial_id=456e7890-e89b-12d3-a456-426614174001&age_min=25&age_max=65&status=pending&page=1&page_size=20" \
  -H "Authorization: Bearer {{access_token}}"
```

#### Example Response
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
  "page_size": 20,
  "total_pages": 2,
  "filters_applied": {
    "trial_id": "456e7890-e89b-12d3-a456-426614174001",
    "age_min": 25,
    "age_max": 65,
    "status": "pending"
  }
}
```

#### De-identification Details

**Patient Hash Generation:**
- Uses SHA-256 with application-specific salt
- Consistent across sessions for same patient
- First 12 characters for readability
- Cannot be reverse-engineered to patient ID

**Age Anonymization:**
- Converts  patient ages from decrypted PHI to ranges: "18-24", "25-34", "35-44", "45-54", "55-64", "65+"
- Prevents identification while maintaining clinical relevance

**Location Anonymization:**
- Removes street addresses and zip codes from real patient data
- Returns only city and state: "Boston, MA"
- Maintains geographic relevance for trial logistics

#### Compliance Features

**Audit Logging:**
Every access is logged with:
- User ID and timestamp
- Filters applied and data accessed
- Patient hashes viewed (no actual patient IDs)
- Trial and match information
- IP address and user agent

**Access Controls:**
- Only SPONSOR role users can access endpoint
- Sponsors limited to their own trials only
- Cross-trial access attempts logged as security violations
- Failed access attempts trigger alerts

#### Error Responses

**403 Forbidden - Non-sponsor Access:**
```json
{
  "detail": "Only sponsors can access this endpoint"
}
```

**400 Bad Request - Invalid Trial Access:**
```json
{
  "detail": "Sponsor does not have access to trial 456e7890-e89b-12d3-a456-426614174001"
}
```

**422 Validation Error - Invalid Parameters:**
```json
{
  "detail": [
    {
      "loc": ["query", "age_min"],
      "msg": "ensure this value is greater than or equal to 0",
      "type": "value_error.number.not_ge"
    }
  ]
}
```

#### Integration Example (Python)

```python
import requests
from typing import Optional, List

class SylvaHealthSponsorAPI:
    def __init__(self, api_key: str, base_url: str = "http://localhost:8000"):
        self.api_key = api_key
        self.base_url = base_url
        self.headers = {"Authorization": f"Bearer {api_key}"}
    
    def get_matched_patients(
        self,
        trial_id: Optional[str] = None,
        age_min: Optional[int] = None,
        age_max: Optional[int] = None,
        gender: Optional[str] = None,
        status: str = "pending",
        page: int = 1,
        page_size: int = 10
    ) -> dict:
        """Get de-identified matched patient data for sponsor trials."""
        
        params = {
            "page": page,
            "page_size": page_size,
            "status": status
        }
        
        # Add optional filters
        if trial_id:
            params["trial_id"] = trial_id
        if age_min is not None:
            params["age_min"] = age_min
        if age_max is not None:
            params["age_max"] = age_max
        if gender:
            params["gender"] = gender
            
        response = requests.get(
            f"{self.base_url}/api/matching/sponsor/matches",
            headers=self.headers,
            params=params
        )
        
        if response.status_code == 200:
            return response.json()
        else:
            response.raise_for_status()

# Usage example
api = SylvaHealthSponsorAPI("your_sponsor_api_key")

# Get all pending matches for women aged 25-45
matches = api.get_matched_patients(
    age_min=25,
    age_max=45,
    gender="Female",
    status="pending",
    page_size=50
)

print(f"Found {matches['total_count']} matching patients")
for match in matches['matches']:
    patient = match['patient']
    print(f"Patient {patient['patient_hash']}: {patient['age_range']}, {patient['location_region']}")
    print(f"  Match Score: {match['match_score']}%, Consent: {patient['consent_status']}")
```

#### Data Export Considerations

**CSV Export Pattern:**
```python
import csv
from io import StringIO

def export_matches_to_csv(matches_data: dict) -> str:
    """Convert de-identified matches to CSV format."""
    
    output = StringIO()
    writer = csv.writer(output)
    
    # Write headers
    writer.writerow([
        'Patient Hash', 'Age Range', 'Gender', 'Location', 
        'Trial Name', 'Match Score', 'Status', 'Consent Status', 
        'Submission Date'
    ])
    
    # Write data rows
    for match in matches_data['matches']:
        patient = match['patient']
        writer.writerow([
            patient['patient_hash'],
            patient['age_range'],
            patient.get('gender', ''),
            patient.get('location_region', ''),
            match['trial_name'],
            match['match_score'],
            match['status'],
            patient['consent_status'],
            patient['submission_date']
        ])
    
    return output.getvalue()
```

**Important Notes:**
- All data exports are logged for compliance
- Patient hashes remain consistent for follow-up tracking
- No reversible patient identifiers are included
- Geographic data limited to city/state level 
