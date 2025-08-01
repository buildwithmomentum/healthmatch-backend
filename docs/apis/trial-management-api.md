# Trial Management API Documentation

## Table of Contents

1. [Overview](#overview)
2. [Authentication](#authentication)
3. [Trial Endpoints](#trial-endpoints)
   - [Create Trial](#create-trial)
   - [List Trials](#list-trials)
   - [Get Trial Details](#get-trial-details)
   - [Update Trial](#update-trial)
   - [Delete Trial](#delete-trial)
4. [Trial Rule Endpoints](#trial-rule-endpoints)
   - [Create Trial Rule](#create-trial-rule)
   - [Create Multiple Trial Rules (Bulk)](#create-multiple-trial-rules-bulk)
   - [List Trial Rules](#list-trial-rules)
   - [Get Trial Rule Details](#get-trial-rule-details)
   - [Update Trial Rule](#update-trial-rule)
   - [Delete Trial Rule](#delete-trial-rule)
5. [Utility Endpoints](#utility-endpoints)
   - [Get Available Operators](#get-available-operators)
   - [Question Type Guide](#question-type-guide)
   - [Get Available Rule Types](#get-available-rule-types)
6. [Error Responses](#error-responses)
7. [Data Models](#data-models)
8. [Complete Workflow Guide](#complete-workflow-guide)
   - [Step-by-Step: Creating a Trial with Rules](#step-by-step-creating-a-trial-with-rules)
   - [Role-Based Access Guide](#role-based-access-guide)
   - [Common Workflows](#common-workflows)

---

## Overview

The Trial Management API provides endpoints for creating and managing clinical trials and their inclusion/exclusion rules. This system supports role-based access control, question-based rule definitions, and comprehensive trial management.

**Key Features**:
- **Role-Based Access**: Sponsors can only manage their own trials, Admins have full access
- **Trial Rules**: Define inclusion/exclusion criteria linked to form questions
- **Bulk Rule Creation**: Create up to 50 rules in a single transaction for efficient frontend workflows
- **Sponsor Ownership**: Trials are automatically linked to their sponsor users
- **Rule Types**: Support for both inclusion and exclusion criteria
- **Question Integration**: Rules reference stable question IDs from the form system
- **Status Management**: Active, paused, completed, and cancelled trial statuses
- **Atomic Operations**: Bulk operations ensure all-or-nothing rule creation

**Base URL**: `/api/trials`

**Authentication**: All endpoints require either Sponsor or Admin level authentication.

---

## Authentication

All endpoints require valid JWT token with either **Sponsor** or **Admin** role privileges.

**Header**: `Authorization: Bearer {your_jwt_token}`

### Role-Based Access Control

- **👑 Admins**: Full access to all trials and rules across the system
- **🏢 Sponsors**: Can only create, read, update, and delete their own trials and rules
- **🚫 Users**: No access to trial management endpoints

---

## Trial Endpoints

### Create Trial

**Purpose**: Creates a new clinical trial.

**Endpoint**: `POST /api/trials`

**Authentication**: Sponsor or Admin required

**Description**: Creates a new clinical trial. Sponsors can only create trials for themselves, while Admins can specify any sponsor or leave unassigned.

#### Request Body

```json
{
  "name": "string",
  "description": "string (optional)",
  "status": "string (optional, defaults to 'active')",
  "sponsor_id": "uuid (optional, Admin only)"
}
```

**Sponsor ID Behavior**:
- **Sponsors**: Always assigned to their own user ID (any `sponsor_id` in request is **ignored for security**)
- **Admins**: Can specify `sponsor_id` to assign trial directly to a sponsor, or leave null for unassigned trial

**🔒 Security Note**: Sponsors cannot create trials for other users. Even if they include a different `sponsor_id` in the request, it will be ignored and the trial will be assigned to them.

**Status Options**: `active`, `paused`, `completed`, `cancelled`

#### Response

**Status**: `201 Created`

```json
{
  "id": "uuid",
  "name": "string",
  "description": "string",
  "sponsor_id": "uuid",
  "status": "string",
  "trial_rules": [],
  "created_at": "datetime",
  "updated_at": "datetime"
}
```

#### Curl Examples

**As Sponsor (automatically assigned to self):**
```bash
curl -X POST "http://localhost:8000/api/trials" \
  -H "Authorization: Bearer your_sponsor_token_here" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "COVID-19 Vaccine Trial Phase 3",
    "description": "Long-term efficacy study for COVID-19 vaccine candidates",
    "status": "active"
  }'
```

**As Admin (assigning to specific sponsor):**
```bash
curl -X POST "http://localhost:8000/api/trials" \
  -H "Authorization: Bearer {{access_token}}" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Diabetes Treatment Study",
    "description": "Comparative effectiveness of new diabetes medication",
    "status": "active",
    "sponsor_id": "sponsor-user-uuid-here"
  }'
```

**As Admin (creating unassigned trial):**
```bash
curl -X POST "http://localhost:8000/api/trials" \
  -H "Authorization: Bearer {{access_token}}" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Research Protocol Study",
    "description": "Unassigned trial for future sponsor assignment",
    "status": "active"
  }'
```

---

### List Trials

**Purpose**: Retrieves a paginated list of trials with summary information.

**Endpoint**: `GET /api/trials`

**Authentication**: Sponsor or Admin required

**Description**: Returns trials filtered by user role. Sponsors only see their own trials, Admins see all trials.

#### Query Parameters

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `skip` | integer | 0 | Number of records to skip |
| `limit` | integer | 100 | Maximum records to return (1-1000) |

#### Response

**Status**: `200 OK`

```json
[
  {
    "id": "uuid",
    "name": "string",
    "description": "string",
    "sponsor_id": "uuid",
    "status": "string",
    "rule_count": 5,
    "created_at": "datetime",
    "updated_at": "datetime"
  }
]
```

#### Curl Example

```bash
curl -X GET "http://localhost:8000/api/trials?skip=0&limit=10" \
  -H "Authorization: Bearer {{access_token}}"
```

---

### Get Trial Details

**Purpose**: Retrieves complete trial details including all rules.

**Endpoint**: `GET /api/trials/{trial_id}`

**Authentication**: Sponsor or Admin required

**Description**: Returns full trial details with all associated rules. Access is restricted based on trial ownership.

#### Path Parameters

| Parameter | Type | Description |
|-----------|------|-------------|
| `trial_id` | UUID | Unique trial identifier |

#### Response

**Status**: `200 OK`

```json
{
  "id": "uuid",
  "name": "string",
  "description": "string",
  "sponsor_id": "uuid",
  "status": "string",
  "trial_rules": [
    {
      "id": "uuid",
      "trial_id": "uuid",
      "question_id": "uuid",
      "operator": "equals",
      "value": "18-65",
      "rule_type": "inclusion",
      "created_at": "datetime"
    }
  ],
  "created_at": "datetime",
  "updated_at": "datetime"
}
```

#### Curl Example

```bash
curl -X GET "http://localhost:8000/api/trials/{trial_id}" \
  -H "Authorization: Bearer {{access_token}}"
```

---

### Update Trial

**Purpose**: Updates trial information.

**Endpoint**: `PUT /api/trials/{trial_id}`

**Authentication**: Sponsor or Admin required

**Description**: Updates trial details. Sponsors can only update their own trials (excluding sponsor assignment). Admins can update any trial and assign/reassign sponsors.

#### Path Parameters

| Parameter | Type | Description |
|-----------|------|-------------|
| `trial_id` | UUID | Unique trial identifier |

#### Request Body

```json
{
  "name": "string (optional)",
  "description": "string (optional)",
  "status": "string (optional)",
  "sponsor_id": "uuid (optional, Admin only)"
}
```

**Role-Based Field Access**:
- **Sponsors**: Can update `name`, `description`, and `status` only
- **Admins**: Can update all fields including `sponsor_id` for trial assignment

#### Response

**Status**: `200 OK`

```json
{
  "id": "uuid",
  "name": "string",
  "description": "string", 
  "sponsor_id": "uuid",
  "status": "string",
  "trial_rules": [],
  "created_at": "datetime",
  "updated_at": "datetime"
}
```

#### Curl Examples

**Sponsor updating their own trial:**
```bash
curl -X PUT "http://localhost:8000/api/trials/trial-uuid-here" \
  -H "Authorization: Bearer your_sponsor_token_here" \
  -H "Content-Type: application/json" \
  -d '{
    "status": "paused",
    "description": "Updated study description with new protocols"
  }'
```

**Admin assigning trial to a sponsor:**
```bash
curl -X PUT "http://localhost:8000/api/trials/trial-uuid-here" \
  -H "Authorization: Bearer {{access_token}}" \
  -H "Content-Type: application/json" \
  -d '{
    "sponsor_id": "sponsor-user-uuid-here",
    "status": "active"
  }'
```

**Admin creating unassigned trial (remove sponsor):**
```bash
curl -X PUT "http://localhost:8000/api/trials/trial-uuid-here" \
  -H "Authorization: Bearer {{access_token}}" \
  -H "Content-Type: application/json" \
  -d '{
    "sponsor_id": null
  }'
```

---

### Delete Trial

**Purpose**: Deletes a trial and all associated rules.

**Endpoint**: `DELETE /api/trials/{trial_id}`

**Authentication**: Sponsor or Admin required

**Description**: Permanently deletes a trial and cascades to remove all associated rules. Sponsors can only delete their own trials.

#### Path Parameters

| Parameter | Type | Description |
|-----------|------|-------------|
| `trial_id` | UUID | Unique trial identifier |

#### Response

**Status**: `204 No Content`

#### Curl Example

```bash
curl -X DELETE "http://localhost:8000/api/trials/trial-uuid-here" \
  -H "Authorization: Bearer {{access_token}}"
```

---

## Trial Rule Endpoints

### Create Trial Rule

**Purpose**: Creates a new inclusion/exclusion rule for a trial.

**Endpoint**: `POST /api/trials/{trial_id}/rules`

**Authentication**: Sponsor or Admin required

**Description**: Creates eligibility rules that link trial criteria to form questions. Access is based on trial ownership.

#### Path Parameters

| Parameter | Type | Description |
|-----------|------|-------------|
| `trial_id` | UUID | Unique trial identifier |

#### Request Body

```json
{
  "question_id": "uuid",
  "operator": "string",
  "value": "string",
  "rule_type": "string (optional, defaults to 'inclusion')"
}
```

**Available Operators**: `equals`, `not_equals`, `greater_than`, `less_than`, `greater_equal`, `less_equal`, `contains`, `not_contains`, `in`, `not_in`, `is_null`, `is_not_null`

**Rule Types**: `inclusion`, `exclusion`

#### Response

**Status**: `201 Created`

```json
{
  "id": "uuid",
  "trial_id": "uuid",
  "question_id": "uuid",
  "operator": "string",
  "value": "string",
  "rule_type": "string",
  "created_at": "datetime"
}
```

#### Curl Examples

**Inclusion Rule (Age Range):**
```bash
curl -X POST "http://localhost:8000/api/trials/trial-uuid-here/rules" \
  -H "Authorization: Bearer {{access_token}}" \
  -H "Content-Type: application/json" \
  -d '{
    "question_id": "age-question-uuid",
    "operator": "greater_equal",
    "value": "50",
    "rule_type": "inclusion"
  }'
```

**Exclusion Rule (Medical Condition):**
```bash
curl -X POST "http://localhost:8000/api/trials/trial-uuid-here/rules" \
  -H "Authorization: Bearer {{access_token}}" \
  -H "Content-Type: application/json" \
  -d '{
    "question_id": "diabetes-question-uuid",
    "operator": "equals",
    "value": "true",
    "rule_type": "exclusion"
  }'
```

---

### Create Multiple Trial Rules (Bulk)

**Purpose**: Creates multiple trial rules in a single transaction for efficient frontend workflows.

**Endpoint**: `POST /api/trials/{trial_id}/rules/bulk`

**Authentication**: Sponsor or Admin required

**Description**: Creates multiple eligibility rules at once for a trial. All rules are validated before creation, and if any rule fails validation, none of the rules will be created (atomic operation). Maximum 50 rules per request.

#### Path Parameters

| Parameter | Type | Description |
|-----------|------|-------------|
| `trial_id` | UUID | Unique trial identifier |

#### Request Body

```json
{
  "rules": [
    {
      "question_id": "uuid",
      "operator": "string",
      "value": "string",
      "rule_type": "string (optional, defaults to 'inclusion')"
    }
  ]
}
```

**Validation Limits**:
- Minimum: 1 rule
- Maximum: 50 rules per request
- All question IDs must exist
- All operators and rule types must be valid

#### Response

**Status**: `201 Created`

```json
{
  "created_rules": [
    {
      "id": "uuid",
      "trial_id": "uuid",
      "question_id": "uuid",
      "operator": "string",
      "value": "string",
      "rule_type": "string",
      "created_at": "datetime"
    }
  ],
  "success_count": 3,
  "total_count": 3
}
```

#### Curl Examples

**Create Multiple Rules for Age and Medical History:**
```bash
curl -X POST "http://localhost:8000/api/trials/trial-uuid-here/rules/bulk" \
  -H "Authorization: Bearer {{access_token}}" \
  -H "Content-Type: application/json" \
  -d '{
    "rules": [
      {
        "question_id": "age-question-uuid",
        "operator": "greater_equal",
        "value": "18",
        "rule_type": "inclusion"
      },
      {
        "question_id": "age-question-uuid",
        "operator": "less_equal",
        "value": "65",
        "rule_type": "inclusion"
      },
      {
        "question_id": "diabetes-question-uuid",
        "operator": "equals",
        "value": "true",
        "rule_type": "exclusion"
      }
    ]
  }'
```

**Complex Trial Setup (Mixed Question Types):**
```bash
curl -X POST "http://localhost:8000/api/trials/trial-uuid-here/rules/bulk" \
  -H "Authorization: Bearer {{access_token}}" \
  -H "Content-Type: application/json" \
  -d '{
    "rules": [
      {
        "question_id": "age-question-uuid",
        "operator": "greater_equal",
        "value": "21",
        "rule_type": "inclusion",
        "comment": "Number: Age >= 21"
      },
      {
        "question_id": "age-question-uuid",
        "operator": "less_than",
        "value": "65",
        "rule_type": "inclusion",
        "comment": "Number: Age < 65"
      },
      {
        "question_id": "gender-question-uuid",
        "operator": "in",
        "value": "Female,Other",
        "rule_type": "inclusion",
        "comment": "Single-choice: Female or Other gender"
      },
      {
        "question_id": "pregnancy-question-uuid",
        "operator": "equals",
        "value": "false",
        "rule_type": "inclusion",
        "comment": "Boolean: Not pregnant"
      },
      {
        "question_id": "medical-conditions-uuid",
        "operator": "not_in",
        "value": "Heart Disease,Kidney Disease",
        "rule_type": "inclusion",
        "comment": "Single-choice: Exclude major conditions"
      },
      {
        "question_id": "medications-uuid",
        "operator": "not_contains",
        "value": "Blood thinners",
        "rule_type": "inclusion",
        "comment": "Multiple-choice: Not taking blood thinners"
      },
      {
        "question_id": "symptoms-uuid",
        "operator": "contains",
        "value": "Fatigue",
        "rule_type": "inclusion",
        "comment": "Multiple-choice: Must have fatigue symptom"
      },
      {
        "question_id": "bmi-question-uuid",
        "operator": "less_than",
        "value": "40",
        "rule_type": "inclusion",
        "comment": "Number: BMI < 40"
      },
      {
        "question_id": "consent-uuid",
        "operator": "equals",
        "value": "true",
        "rule_type": "inclusion",
        "comment": "Boolean: Must consent to participate"
      },
      {
        "question_id": "medical-history-text-uuid",
        "operator": "not_contains",
        "value": "cancer",
        "rule_type": "inclusion",
        "comment": "Text: No mention of cancer in history"
      }
    ]
  }'
```

#### Error Responses

**Validation Errors:**
```json
{
  "detail": "Rule 3: Invalid operator 'invalid_op'"
}
```

```json
{
  "detail": "Questions not found: age-question-uuid-2, invalid-question-uuid"
}
```

```json
{
  "detail": "Cannot create more than 50 rules at once"
}
```

**Partial Failure (Atomic Operation):**
If any rule fails validation or creation, no rules are created:
```json
{
  "detail": "Rule 5: Question not found"
}
```

---

### List Trial Rules

**Purpose**: Retrieves all rules for a trial with question details.

**Endpoint**: `GET /api/trials/{trial_id}/rules`

**Authentication**: Sponsor or Admin required

**Description**: Returns all rules for a trial including question text and type for display purposes.

#### Path Parameters

| Parameter | Type | Description |
|-----------|------|-------------|
| `trial_id` | UUID | Unique trial identifier |

#### Response

**Status**: `200 OK`

```json
[
  {
    "id": "uuid",
    "trial_id": "uuid",
    "question_id": "uuid",
    "operator": "greater_equal",
    "value": "18",
    "rule_type": "inclusion",
    "created_at": "datetime",
    "question_text": "What is your age?",
    "question_type": "number"
  }
]
```

#### Curl Example

```bash
curl -X GET "http://localhost:8000/api/trials/trial-uuid-here/rules" \
  -H "Authorization: Bearer {{access_token}}"
```

---

### Get Trial Rule Details

**Purpose**: Retrieves a specific trial rule by ID.

**Endpoint**: `GET /api/trials/rules/{rule_id}`

**Authentication**: Sponsor or Admin required

**Description**: Returns detailed information about a specific rule. Access is based on the rule's trial ownership.

#### Path Parameters

| Parameter | Type | Description |
|-----------|------|-------------|
| `rule_id` | UUID | Unique rule identifier |

#### Response

**Status**: `200 OK`

```json
{
  "id": "uuid",
  "trial_id": "uuid",
  "question_id": "uuid",
  "operator": "string",
  "value": "string",
  "rule_type": "string",
  "created_at": "datetime"
}
```

#### Curl Example

```bash
curl -X GET "http://localhost:8000/api/trials/rules/rule-uuid-here" \
  -H "Authorization: Bearer {{access_token}}"
```

---

### Update Trial Rule

**Purpose**: Updates an existing trial rule.

**Endpoint**: `PUT /api/trials/rules/{rule_id}`

**Authentication**: Sponsor or Admin required

**Description**: Updates rule criteria. Access is based on the rule's trial ownership.

#### Path Parameters

| Parameter | Type | Description |
|-----------|------|-------------|
| `rule_id` | UUID | Unique rule identifier |

#### Request Body

```json
{
  "operator": "string (optional)",
  "value": "string (optional)",
  "rule_type": "string (optional)"
}
```

#### Response

**Status**: `200 OK`

```json
{
  "id": "uuid",
  "trial_id": "uuid",
  "question_id": "uuid",
  "operator": "string",
  "value": "string",
  "rule_type": "string",
  "created_at": "datetime"
}
```

#### Curl Example

```bash
curl -X PUT "http://localhost:8000/api/trials/rules/rule-uuid-here" \
  -H "Authorization: Bearer {{access_token}}" \
  -H "Content-Type: application/json" \
  -d '{
    "operator": "greater_than",
    "value": "21"
  }'
```

---

### Delete Trial Rule

**Purpose**: Deletes a trial rule.

**Endpoint**: `DELETE /api/trials/rules/{rule_id}`

**Authentication**: Sponsor or Admin required

**Description**: Permanently removes a rule from a trial. Access is based on the rule's trial ownership.

#### Path Parameters

| Parameter | Type | Description |
|-----------|------|-------------|
| `rule_id` | UUID | Unique rule identifier |

#### Response

**Status**: `204 No Content`

#### Curl Example

```bash
curl -X DELETE "http://localhost:8000/api/trials/rules/rule-uuid-here" \
  -H "Authorization: Bearer {{access_token}}"
```

---

## Utility Endpoints

### Get Available Operators

**Purpose**: Returns list of available operators for trial rules.

**Endpoint**: `GET /api/trials/meta/operators`

**Authentication**: Sponsor or Admin required

**Description**: Provides reference list of all supported comparison operators for building rule conditions.

#### Response

**Status**: `200 OK`

```json
{
  "operators": [
    "equals",
    "not_equals",
    "greater_than",
    "less_than",
    "greater_equal",
    "less_equal",
    "contains",
    "not_contains",
    "in",
    "not_in",
    "is_null",
    "is_not_null"
  ]
}
```

#### Curl Example

```bash
curl -X GET "http://localhost:8000/api/trials/meta/operators" \
  -H "Authorization: Bearer {{access_token}}"
```

---

### Question Type Guide

**Purpose**: Understanding how to create effective trial rules for different question types.

#### Question Types & Recommended Operators

| Question Type | Description | Best Operators | Value Format | Example |
|---------------|-------------|----------------|--------------|---------|
| **text** | Free text input | `equals`, `not_equals`, `contains`, `not_contains` | String | `"diabetes"` |
| **number** | Numeric input | `equals`, `not_equals`, `greater_than`, `less_than`, `greater_equal`, `less_equal` | Number as string | `"25"`, `"18.5"` |
| **single-choice** | Select one option | `equals`, `not_equals`, `in`, `not_in` | Option text or comma-separated list | `"Male"` or `"Type 1,Type 2"` |
| **multiple-choice** | Select multiple options | `contains`, `not_contains`, `in`, `not_in` | Option text or comma-separated list | `"Insulin"` or `"Fatigue,Nausea"` |
| **boolean** | Yes/No, True/False | `equals`, `not_equals` | `"true"` or `"false"` | `"true"` |
| **date** | Date input | `equals`, `not_equals`, `greater_than`, `less_than` | ISO date string | `"2024-01-15"` |

#### Detailed Examples by Question Type

**1. Single-Choice Questions**
```json
// Question: "What is your gender?"
// Options: ["Male", "Female", "Other", "Prefer not to say"]

// Include only females
{
  "question_id": "gender-uuid",
  "operator": "equals",
  "value": "Female",
  "rule_type": "inclusion"
}

// Exclude multiple options
{
  "question_id": "gender-uuid", 
  "operator": "not_in",
  "value": "Other,Prefer not to say",
  "rule_type": "inclusion"
}
```

**2. Multiple-Choice Questions**
```json
// Question: "What medications are you currently taking?"
// Options: ["Insulin", "Metformin", "Aspirin", "Blood pressure medication", "None"]

// Must be taking insulin
{
  "question_id": "medications-uuid",
  "operator": "contains",
  "value": "Insulin",
  "rule_type": "inclusion"
}

// Cannot be taking blood thinners
{
  "question_id": "medications-uuid",
  "operator": "not_contains", 
  "value": "Blood pressure medication",
  "rule_type": "inclusion"
}

// Must be taking one of several options
{
  "question_id": "medications-uuid",
  "operator": "in",
  "value": "Insulin,Metformin",
  "rule_type": "inclusion"
}
```

**3. Number Questions**
```json
// Question: "What is your age in years?"

// Age range 21-65
{
  "question_id": "age-uuid",
  "operator": "greater_equal",
  "value": "21",
  "rule_type": "inclusion"
}

// BMI less than 40
{
  "question_id": "bmi-uuid",
  "operator": "less_than",
  "value": "40",
  "rule_type": "inclusion"
}
```

**4. Boolean Questions**
```json
// Question: "Are you currently pregnant?"

// Must not be pregnant
{
  "question_id": "pregnancy-uuid",
  "operator": "equals",
  "value": "false",
  "rule_type": "inclusion"
}

// Must have given consent
{
  "question_id": "consent-uuid",
  "operator": "equals",
  "value": "true", 
  "rule_type": "inclusion"
}
```

**5. Text Questions**
```json
// Question: "Please describe your symptoms"

// Must mention specific symptom
{
  "question_id": "symptoms-uuid",
  "operator": "contains",
  "value": "headache",
  "rule_type": "inclusion"
}

// Must not mention certain conditions
{
  "question_id": "medical-history-uuid",
  "operator": "not_contains",
  "value": "cancer",
  "rule_type": "inclusion"
}
```

#### Multi-Value Operators (for `in` and `not_in`)

When using `in` or `not_in` operators, separate multiple values with commas:

```json
{
  "operator": "in",
  "value": "Option1,Option2,Option3"
}
```

**How it works:**
- **Single-choice + `in`**: Patient's selection must be one of the specified options
- **Multiple-choice + `in`**: At least one of patient's selections must be in the specified list
- **Single-choice + `not_in`**: Patient's selection must NOT be any of the specified options
- **Multiple-choice + `not_in`**: None of patient's selections should be in the specified list

---

### Get Available Rule Types

**Purpose**: Returns list of available rule types.

**Endpoint**: `GET /api/trials/meta/rule-types`

**Authentication**: Sponsor or Admin required

**Description**: Provides reference list of supported rule types for eligibility criteria.

#### Response

**Status**: `200 OK`

```json
{
  "rule_types": [
    "inclusion",
    "exclusion"
  ]
}
```

#### Curl Example

```bash
curl -X GET "http://localhost:8000/api/trials/meta/rule-types" \
  -H "Authorization: Bearer {{access_token}}"
```

---

## Error Responses

### Common Error Codes

| Status Code | Description | Response Body |
|-------------|-------------|---------------|
| `400` | Bad Request - Invalid data, missing question, or invalid sponsor | `{"detail": "Question not found"}` or `{"detail": "Sponsor user not found or user is not a sponsor"}` |
| `401` | Unauthorized - Invalid or missing token | `{"detail": "Not authenticated"}` |
| `403` | Forbidden - Insufficient permissions | `{"detail": "Admin or Sponsor access required"}` |
| `404` | Not Found - Trial/rule not found or access denied | `{"detail": "Trial not found or access denied"}` |
| `422` | Validation Error - Invalid request format | `{"detail": [{"field": "error_message"}]}` |

### Role-Based Error Examples

**Sponsor trying to access another sponsor's trial:**
```json
{
  "detail": "Trial not found or access denied"
}
```

**User with insufficient role trying to access trials:**
```json
{
  "detail": "Admin or Sponsor access required"
}
```

**Admin trying to assign trial to invalid sponsor:**
```json
{
  "detail": "Sponsor user not found or user is not a sponsor"
}
```

**Sponsor trying to assign trial to another user:**
```json
{
  "detail": "Trial not found or access denied"
}
```

---

## Data Models

### Trial Object

```json
{
  "id": "uuid",
  "name": "string",
  "description": "string | null",
  "sponsor_id": "uuid | null",
  "status": "active | paused | completed | cancelled",
  "trial_rules": "TrialRule[]",
  "created_at": "datetime",
  "updated_at": "datetime"
}
```

### Trial Rule Object

```json
{
  "id": "uuid",
  "trial_id": "uuid",
  "question_id": "uuid",
  "operator": "equals | not_equals | greater_than | less_than | greater_equal | less_equal | contains | not_contains | in | not_in | is_null | is_not_null",
  "value": "string",
  "rule_type": "inclusion | exclusion",
  "created_at": "datetime"
}
```

### Trial Summary Object

```json
{
  "id": "uuid",
  "name": "string",
  "description": "string | null",
  "sponsor_id": "uuid | null",
  "status": "string",
  "rule_count": "integer",
  "created_at": "datetime",
  "updated_at": "datetime"
}
```

### Trial Rule with Question Details

```json
{
  "id": "uuid",
  "trial_id": "uuid",
  "question_id": "uuid",
  "operator": "string",
  "value": "string",
  "rule_type": "string",
  "created_at": "datetime",
  "question_text": "string | null",
  "question_type": "string | null"
}
```

---

## Complete Workflow Guide

### Step-by-Step: Creating a Trial with Rules

This guide walks through creating a complete trial with inclusion and exclusion rules.

#### Step 1: Create a Trial

First, create the basic trial structure. The `sponsor_id` behavior depends on your role:

**As Sponsor (auto-assigned to self):**
```bash
curl -X POST "http://localhost:8000/api/trials" \
  -H "Authorization: Bearer {{access_token}}" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Alzheimer Disease Prevention Study",
    "description": "Phase 2 trial investigating preventive interventions for at-risk individuals",
    "status": "active"
  }'
```

**As Admin (assigning to sponsor):**
```bash
curl -X POST "http://localhost:8000/api/trials" \
  -H "Authorization: Bearer your_admin_token" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Alzheimer Disease Prevention Study",
    "description": "Phase 2 trial investigating preventive interventions for at-risk individuals",
    "status": "active",
    "sponsor_id": "target-sponsor-user-id"
  }'
```

**Expected Response (Sponsor - auto-assigned):**
```json
{
  "id": "550e8400-e29b-41d4-a716-446655440000",
  "name": "COVID-19 Vaccine Trial Phase 3",
  "description": "Long-term efficacy study for COVID-19 vaccine candidates",
  "sponsor_id": "your-sponsor-user-id",
  "status": "active",
  "trial_rules": [],
  "created_at": "2024-01-15T10:30:00Z",
  "updated_at": "2024-01-15T10:30:00Z"
}
```

**Expected Response (Admin - assigned to sponsor):**
```json
{
  "id": "750e8400-e29b-41d4-a716-446655440001",
  "name": "Diabetes Treatment Study",
  "description": "Comparative effectiveness of new diabetes medication",
  "sponsor_id": "sponsor-user-uuid-here",
  "status": "active",
  "trial_rules": [],
  "created_at": "2024-01-15T10:30:00Z",
  "updated_at": "2024-01-15T10:30:00Z"
}
```

**Expected Response (Admin - unassigned):**
```json
{
  "id": "850e8400-e29b-41d4-a716-446655440002",
  "name": "Research Protocol Study",
  "description": "Unassigned trial for future sponsor assignment",
  "sponsor_id": null,
  "status": "active",
  "trial_rules": [],
  "created_at": "2024-01-15T10:30:00Z",
  "updated_at": "2024-01-15T10:30:00Z"
}
```

**📝 Note the `trial_id`**: `550e8400-e29b-41d4-a716-446655440000`

#### Step 2: Get Available Questions

Before creating rules, you need to know what questions are available from the form version you want to use for trial matching:

```bash
# Get questions from specific form version
curl -X GET "http://localhost:8000/api/forms/form-versions/{version_id}" \
  -H "Authorization: Bearer your_token"
```

**Sample Form Version Response:**
```json
{
  "id": "form-version-uuid",
  "form_id": "parent-form-uuid",
  "version_number": 1,
  "form_version": "sylva_intake_v1",
  "status": "active",
  "questions": [
    {
      "id": "form-question-uuid-1",
      "form_version_id": "form-version-uuid",
      "question_id": "age-question-uuid",
      "display_order": 1,
      "is_required": true,
      "conditional_logic": null,
      "question": {
        "id": "age-question-uuid",
        "question_type": "number",
        "text": "What is your age?",
        "options": null,
        "hints": "Enter your age in years",
        "created_at": "2024-01-01T00:00:00Z",
        "updated_at": "2024-01-01T00:00:00Z"
      },
      "created_at": "2024-01-01T00:00:00Z"
    },
    {
      "id": "form-question-uuid-2",
      "form_version_id": "form-version-uuid",
      "question_id": "medical-history-uuid",
      "display_order": 2,
      "is_required": true,
      "conditional_logic": null,
      "question": {
        "id": "medical-history-uuid",
        "question_type": "single-choice",
        "text": "Do you have a history of cardiovascular disease?",
        "options": {"choices": ["Yes", "No"]},
        "hints": null,
        "created_at": "2024-01-01T00:00:00Z",
        "updated_at": "2024-01-01T00:00:00Z"
      },
      "created_at": "2024-01-01T00:00:00Z"
    }
  ]
}
```

**📝 Note**: Use the `question.id` values (like `age-question-uuid`, `medical-history-uuid`) when creating trial rules, as these are the stable question identifiers that rules reference.

#### Step 3: Create All Trial Rules at Once (Recommended)

**🚀 Best Practice**: Use the bulk endpoint to create all rules in a single transaction:

```bash
# Create all inclusion and exclusion rules together
curl -X POST "http://localhost:8000/api/trials/550e8400-e29b-41d4-a716-446655440000/rules/bulk" \
  -H "Authorization: Bearer your_token" \
  -H "Content-Type: application/json" \
  -d '{
    "rules": [
      {
        "question_id": "age-question-uuid",
        "operator": "greater_equal",
        "value": "50",
        "rule_type": "inclusion"
      },
      {
        "question_id": "age-question-uuid",
        "operator": "less_equal",
        "value": "80",
        "rule_type": "inclusion"
      },
      {
        "question_id": "medical-history-uuid",
        "operator": "equals",
        "value": "Yes",
        "rule_type": "exclusion"
      }
    ]
  }'
```

**Expected Response:**
```json
{
  "created_rules": [
    {
      "id": "rule-uuid-1",
      "trial_id": "550e8400-e29b-41d4-a716-446655440000",
      "question_id": "age-question-uuid",
      "operator": "greater_equal",
      "value": "50",
      "rule_type": "inclusion",
      "created_at": "2024-01-15T10:35:00Z"
    },
    {
      "id": "rule-uuid-2", 
      "trial_id": "550e8400-e29b-41d4-a716-446655440000",
      "question_id": "age-question-uuid",
      "operator": "less_equal",
      "value": "80",
      "rule_type": "inclusion",
      "created_at": "2024-01-15T10:35:00Z"
    },
    {
      "id": "rule-uuid-3",
      "trial_id": "550e8400-e29b-41d4-a716-446655440000", 
      "question_id": "medical-history-uuid",
      "operator": "equals",
      "value": "Yes",
      "rule_type": "exclusion",
      "created_at": "2024-01-15T10:35:00Z"
    }
  ],
  "success_count": 3,
  "total_count": 3
}
```

**✅ Benefits of Bulk Creation**:
- **Atomic Operation**: All rules created or none (transaction safety)
- **Better Performance**: Single API call instead of multiple
- **Frontend Friendly**: Easier to handle in UI forms
- **Validation Efficiency**: All rules validated together upfront

#### Step 3 (Alternative): Create Individual Rules

If you prefer creating rules one at a time:

```bash
# Age inclusion (50-80 years old)
curl -X POST "http://localhost:8000/api/trials/550e8400-e29b-41d4-a716-446655440000/rules" \
  -H "Authorization: Bearer your_token" \
  -H "Content-Type: application/json" \
  -d '{
    "question_id": "age-question-uuid",
    "operator": "greater_equal",
    "value": "50",
    "rule_type": "inclusion"
  }'

# Continue with individual calls for each rule...
```

#### Step 4: Verify Trial Setup

Check that your trial and rules were created correctly:

```bash
# Get complete trial details
curl -X GET "http://localhost:8000/api/trials/550e8400-e29b-41d4-a716-446655440000" \
  -H "Authorization: Bearer your_token"

# Get rules with question details
curl -X GET "http://localhost:8000/api/trials/550e8400-e29b-41d4-a716-446655440000/rules" \
  -H "Authorization: Bearer your_token"
```

---

### Role-Based Access Guide

#### Sponsor User Workflow

**Sponsors can only manage their own trials:**

1. **Create trials** - Automatically assigned as sponsor
2. **View own trials** - Only see trials they sponsor
3. **Manage own rules** - Full CRUD on rules for their trials
4. **Cannot access** - Other sponsors' trials or admin-managed trials

```bash
# Sponsor creates trial (sponsor_id auto-set)
POST /api/trials
{
  "name": "My Clinical Trial",
  "description": "Trial I am sponsoring"
}

# Sponsor sees only their trials
GET /api/trials
# Returns: Only trials where sponsor_id = current_user.id
```

#### Admin User Workflow

**Admins have full system access:**

1. **Create trials** - Can assign directly to sponsors or create unassigned
2. **Assign/Reassign trials** - Can change sponsor assignments via update endpoint
3. **View all trials** - See every trial in the system
4. **Manage any rules** - Full CRUD on any trial's rules
5. **Full access** - No restrictions based on ownership

```bash
# Option 1: Admin creates trial directly assigned to sponsor (recommended)
POST /api/trials
{
  "name": "Sponsored Clinical Trial",
  "description": "Trial for external sponsor",
  "sponsor_id": "external-sponsor-user-id"
}

# Option 2: Admin creates unassigned trial, then assigns later
POST /api/trials
{
  "name": "Research Protocol",
  "description": "Unassigned trial"
}
# Then: PUT /api/trials/{trial_id} with sponsor_id

# Admin sees all trials
GET /api/trials
# Returns: All trials in the system
```

#### Error Scenarios

**Sponsor tries to access another sponsor's trial:**
```bash
GET /api/trials/other-sponsor-trial-id
# Response: 404 "Trial not found or access denied"
```

**User with insufficient role tries to access trials:**
```bash
GET /api/trials
# Response: 403 "Admin or Sponsor access required"
```

---

#### Frontend Implementation Guide

**Building Rule Creation UI for Different Question Types**

When building a frontend interface for trial rule creation, you'll need different UI components based on question type:

```javascript
// Example: Building rule creation form
function RuleCreationForm({ question, onRuleChange }) {
  const [operator, setOperator] = useState('');
  const [value, setValue] = useState('');
  const [ruleType, setRuleType] = useState('inclusion');

  // Get appropriate operators based on question type
  const getOperatorsForQuestionType = (questionType) => {
    switch (questionType) {
      case 'single-choice':
        return ['equals', 'not_equals', 'in', 'not_in'];
      case 'multiple-choice':
        return ['contains', 'not_contains', 'in', 'not_in'];
      case 'number':
        return ['equals', 'not_equals', 'greater_than', 'less_than', 'greater_equal', 'less_equal'];
      case 'boolean':
        return ['equals', 'not_equals'];
      case 'text':
        return ['equals', 'not_equals', 'contains', 'not_contains'];
      case 'date':
        return ['equals', 'not_equals', 'greater_than', 'less_than'];
      default:
        return ['equals', 'not_equals'];
    }
  };

  // Render value input based on question type and operator
  const renderValueInput = () => {
    if (question.question_type === 'boolean') {
      return (
        <select value={value} onChange={(e) => setValue(e.target.value)}>
          <option value="true">Yes/True</option>
          <option value="false">No/False</option>
        </select>
      );
    }
    
    if ((question.question_type === 'single-choice' || question.question_type === 'multiple-choice') 
        && question.options?.choices) {
      
      if (operator === 'in' || operator === 'not_in') {
        // Multi-select for multiple values
        return (
          <MultiSelectDropdown 
            options={question.options.choices}
            value={value.split(',')}
            onChange={(selected) => setValue(selected.join(','))}
            placeholder="Select one or more options..."
          />
        );
      } else if (operator === 'contains' || operator === 'not_contains') {
        // Single select for contains operations
        return (
          <select value={value} onChange={(e) => setValue(e.target.value)}>
            <option value="">Select an option</option>
            {question.options.choices.map(choice => (
              <option key={choice} value={choice}>{choice}</option>
            ))}
          </select>
        );
      } else {
        // Single select for equals/not_equals
        return (
          <select value={value} onChange={(e) => setValue(e.target.value)}>
            <option value="">Select an option</option>
            {question.options.choices.map(choice => (
              <option key={choice} value={choice}>{choice}</option>
            ))}
          </select>
        );
      }
    }
    
    // Default text input for other types
    return (
      <input 
        type={question.question_type === 'number' ? 'number' : 
              question.question_type === 'date' ? 'date' : 'text'}
        value={value}
        onChange={(e) => setValue(e.target.value)}
        placeholder={getPlaceholderForType(question.question_type, operator)}
      />
    );
  };

  const getPlaceholderForType = (type, op) => {
    if (type === 'number') return 'Enter number (e.g., 25, 18.5)';
    if (type === 'date') return 'YYYY-MM-DD';
    if (op === 'contains' || op === 'not_contains') return 'Text to search for';
    return 'Enter value';
  };

  return (
    <div className="rule-creation-form">
      <div className="form-group">
        <label>Question: {question.text}</label>
        <span className="question-type">({question.question_type})</span>
      </div>
      
      <div className="form-group">
        <label>Operator:</label>
        <select value={operator} onChange={(e) => setOperator(e.target.value)}>
          <option value="">Select operator</option>
          {getOperatorsForQuestionType(question.question_type).map(op => (
            <option key={op} value={op}>{op.replace('_', ' ')}</option>
          ))}
        </select>
      </div>
      
      <div className="form-group">
        <label>Value:</label>
        {renderValueInput()}
      </div>
      
      <div className="form-group">
        <label>Rule Type:</label>
        <select value={ruleType} onChange={(e) => setRuleType(e.target.value)}>
          <option value="inclusion">Inclusion (must meet this criteria)</option>
          <option value="exclusion">Exclusion (cannot meet this criteria)</option>
        </select>
      </div>
    </div>
  );
}
```

**Validation Tips:**
- Always validate that selected operators are appropriate for the question type
- For `in`/`not_in` operators, validate that values are comma-separated
- For choice-based questions, validate that values exist in the question's options
- For number questions, validate that values are numeric
- For date questions, validate date format

---

### Common Workflows

#### Managing Trial Status

```bash
# Pause a trial
PUT /api/trials/{trial_id}
{
  "status": "paused"
}

# Resume trial
PUT /api/trials/{trial_id}
{
  "status": "active"
}

# Complete trial
PUT /api/trials/{trial_id}
{
  "status": "completed"
}
```

#### Complex Rule Examples

**Age Range (18-65):**
```json
[
  {
    "question_id": "age-question-uuid",
    "operator": "greater_equal",
    "value": "18",
    "rule_type": "inclusion"
  },
  {
    "question_id": "age-question-uuid", 
    "operator": "less_equal",
    "value": "65",
    "rule_type": "inclusion"
  }
]
```

**Single-Choice Questions:**
```json
[
  {
    "question_id": "gender-question-uuid",
    "operator": "equals",
    "value": "Female",
    "rule_type": "inclusion"
  },
  {
    "question_id": "medical-condition-uuid",
    "operator": "in",
    "value": "Diabetes,Hypertension,Heart Disease",
    "rule_type": "exclusion"
  }
]
```

**Multiple-Choice Questions:**
```json
[
  {
    "question_id": "medications-question-uuid",
    "operator": "contains",
    "value": "Insulin",
    "rule_type": "inclusion"
  },
  {
    "question_id": "allergies-question-uuid",
    "operator": "not_contains",
    "value": "Penicillin",
    "rule_type": "inclusion"
  },
  {
    "question_id": "symptoms-question-uuid",
    "operator": "in",
    "value": "Fatigue,Dizziness",
    "rule_type": "inclusion"
  }
]
```

**Boolean Questions:**
```json
[
  {
    "question_id": "pregnancy-question-uuid",
    "operator": "equals",
    "value": "false",
    "rule_type": "inclusion"
  },
  {
    "question_id": "consent-question-uuid",
    "operator": "equals",
    "value": "true",
    "rule_type": "inclusion"
  }
]
```

**Text Pattern Matching:**
```json
{
  "question_id": "symptoms-question-uuid",
  "operator": "contains",
  "value": "headache",
  "rule_type": "inclusion"
}
```

#### Trial Management Best Practices

1. **Start with Basic Info**: Create trial with name and description first
2. **Add Rules Incrementally**: Build inclusion rules, then exclusion rules
3. **Test with Sample Data**: Verify rules work as expected
4. **Use Descriptive Names**: Make trial names and descriptions clear
5. **Monitor Rule Count**: Use the trials list to see rule_count summary
6. **Update Status Appropriately**: Use proper status transitions

---

This documentation provides comprehensive coverage of the Trial Management API, including role-based access controls, detailed examples, and complete workflow guides for both Sponsors and Admins. 