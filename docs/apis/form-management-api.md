# Form Management API Documentation

## Table of Contents

1. [Overview](#overview)
2. [Authentication](#authentication)
3. [Form Endpoints](#form-endpoints)
   - [Create Form](#create-form)
   - [List Forms](#list-forms)
   - [Get Form Details](#get-form-details)
   - [Update Form](#update-form)
   - [Delete Form](#delete-form)
4. [Form Version Endpoints](#form-version-endpoints)
   - [Create Form Version](#create-form-version)
   - [List Form Versions](#list-form-versions)
   - [Get Form Version Definition](#get-form-version-definition)
   - [Get Active Form Version](#get-active-form-version)
   - [Update Form Version](#update-form-version)
5. [Question Endpoints](#question-endpoints)
   - [Create Question](#create-question)
   - [List Questions](#list-questions)
   - [Get Question Details](#get-question-details)
   - [Update Question](#update-question)
   - [Delete Question](#delete-question)
6. [Error Responses](#error-responses)
7. [Data Models](#data-models)
8. [Complete Workflow Guide](#complete-workflow-guide)
   - [Step-by-Step: Creating a Form with Questions](#step-by-step-creating-a-form-with-questions)
   - [Common Workflows](#common-workflows)
   - [Quick Reference: Key IDs You Need](#quick-reference-key-ids-you-need)
   - [Typical Admin Workflow](#typical-admin-workflow)
   - [Frontend Integration](#frontend-integration)

---

## Overview

The Form Management API provides endpoints for creating and managing dynamic forms, form versions, and questions. This system supports version control, question libraries, form versioning, and Protected Health Information (PHI) handling.

**Key Features**:
- **Form Versioning**: Each form includes a `form_version` identifier (e.g., "sylva_intake_v1")
- **Question Hints**: Questions can include `hints` for section headers, validation messages, or help text
- **PHI Compliance**: All question responses are automatically treated as PHI and encrypted
- **Dynamic Forms**: Build forms from reusable question libraries
- **Version Control**: Manage multiple versions of forms with draft/active/archived states

**Base URL**: `/api/forms`

**Authentication**: All endpoints require admin-level authentication unless specified as public.

---

## Authentication

All admin endpoints require a valid JWT token with admin role privileges.

**Header**: `Authorization: Bearer {your_jwt_token}`

### Role-Based Access Control

- **👑 Admins**: Full access to all form management endpoints (create, read, update, delete)
- **🏢 Sponsors**: Read-only access to forms, form versions, and questions (GET endpoints only)
- **🔓 Public**: Limited access to specific form rendering endpoints (form definitions and active versions)

#### Admin-Only Endpoints (Full CRUD)
- `POST /api/forms` - Create Form
- `PUT /api/forms/{form_id}` - Update Form
- `DELETE /api/forms/{form_id}` - Delete Form
- `POST /api/forms/{form_id}/versions` - Create Form Version
- `PUT /api/forms/form-versions/{version_id}` - Update Form Version
- `POST /api/forms/questions` - Create Question
- `PUT /api/forms/questions/{question_id}` - Update Question
- `DELETE /api/forms/questions/{question_id}` - Delete Question

#### Sponsor + Admin Endpoints (Read-Only for Sponsors)
- `GET /api/forms` - List Forms
- `GET /api/forms/{form_id}` - Get Form Details
- `GET /api/forms/{form_id}/versions` - List Form Versions
- `GET /api/forms/questions` - List Questions
- `GET /api/forms/questions/{question_id}` - Get Question Details

#### Public Endpoints (No Authentication Required)
- `GET /api/forms/form-versions/{version_id}` - Get Form Version Definition
- `GET /api/forms/{form_id}/active-version` - Get Active Form Version

---

## Form Endpoints

### Create Form

**Purpose**: Creates a new form with basic metadata.

**Endpoint**: `POST /api/forms`

**Authentication**: Admin required

**Description**: Creates a new form container that can hold multiple versions. This is the first step in creating a dynamic form.

#### Request Body

```json
{
  "name": "string",
  "description": "string (optional)"
}
```

#### Response

**Status**: `201 Created`

```json
{
  "id": "uuid",
  "name": "string",
  "description": "string",
  "versions": [],
  "created_at": "datetime",
  "updated_at": "datetime"
}
```

#### Curl Example

```bash
curl -X POST "http://localhost:8000/api/forms" \
  -H "Authorization: Bearer {{access_token}}" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Patient Intake Form",
    "description": "Initial patient screening and eligibility assessment"
  }'
```

---

### List Forms

**Purpose**: Retrieves a paginated list of all forms with summary information.

**Endpoint**: `GET /api/forms`

**Authentication**: Sponsor or Admin required

**Description**: Returns a summary view of all forms including version counts. Useful for admin dashboards and form management interfaces. Sponsors have read-only access to view all forms.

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
    "active_version_count": 1,
    "total_versions": 3,
    "created_at": "datetime",
    "updated_at": "datetime"
  }
]
```

#### Curl Example

```bash
# Admin or Sponsor access
curl -X GET "http://localhost:8000/api/forms?skip=0&limit=10" \
  -H "Authorization: Bearer {{access_token}}"
```

**Note**: Both admin and sponsor users use the same endpoint, but sponsors have read-only access while admins have full CRUD permissions.

---

### Get Form Details

**Purpose**: Retrieves complete form details including all versions and their questions.

**Endpoint**: `GET /api/forms/{form_id}`

**Authentication**: Sponsor or Admin required

**Description**: Returns full form details with all versions and associated questions. Used for detailed form management and viewing. Sponsors have read-only access to form details.

#### Path Parameters

| Parameter | Type | Description |
|-----------|------|-------------|
| `form_id` | UUID | Unique form identifier |

#### Response

**Status**: `200 OK`

```json
{
  "id": "uuid",
  "name": "string",
  "description": "string",
  "versions": [
    {
      "id": "uuid",
      "form_id": "uuid",
      "version_number": 1,
      "form_version": "sylva_intake_v1",
      "status": "active",
      "form_questions": [
        {
          "id": "uuid",
          "form_version_id": "uuid",
          "question_id": "uuid",
          "display_order": 1,
          "is_required": true,
          "conditional_logic": null,
          "question": {
            "id": "uuid",
            "question_type": "text",
            "text": "What is your full name?",
            "options": null,
            "hints": "Please provide your contact information",
            "created_at": "datetime",
            "updated_at": "datetime"
          },
          "created_at": "datetime"
        }
      ],
      "created_at": "datetime",
      "updated_at": "datetime"
    }
  ],
  "created_at": "datetime",
  "updated_at": "datetime"
}
```

#### Curl Example

```bash
curl -X GET "http://localhost:8000/api/forms/123e4567-e89b-12d3-a456-426614174000" \
  -H "Authorization: Bearer {{access_token}}"
```

---

### Update Form

**Purpose**: Updates form metadata (name and description).

**Endpoint**: `PUT /api/forms/{form_id}`

**Authentication**: Admin required

**Description**: Updates basic form information. Does not affect form versions or questions.

#### Path Parameters

| Parameter | Type | Description |
|-----------|------|-------------|
| `form_id` | UUID | Unique form identifier |

#### Request Body

```json
{
  "name": "string (optional)",
  "description": "string (optional)"
}
```

#### Response

**Status**: `200 OK`

```json
{
  "id": "uuid",
  "name": "string",
  "description": "string",
  "versions": [],
  "created_at": "datetime",
  "updated_at": "datetime"
}
```

#### Curl Example

```bash
curl -X PUT "http://localhost:8000/api/forms/123e4567-e89b-12d3-a456-426614174000" \
  -H "Authorization: Bearer {{access_token}}" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Updated Patient Intake Form",
    "description": "Revised patient screening and eligibility assessment"
  }'
```

---

### Delete Form

**Purpose**: Permanently deletes a form and all its versions.

**Endpoint**: `DELETE /api/forms/{form_id}`

**Authentication**: Admin required

**Description**: Permanently removes a form and all associated versions and question mappings. This action cannot be undone.

#### Path Parameters

| Parameter | Type | Description |
|-----------|------|-------------|
| `form_id` | UUID | Unique form identifier |

#### Response

**Status**: `204 No Content`

#### Curl Example

```bash
curl -X DELETE "http://localhost:8000/api/forms/123e4567-e89b-12d3-a456-426614174000" \
  -H "Authorization: Bearer {{access_token}}"
```

---

## Form Version Endpoints

### Create Form Version

**Purpose**: Creates a new version of a form with specific questions.

**Endpoint**: `POST /api/forms/{form_id}/versions`

**Authentication**: Admin required

**Description**: Creates a new version of an existing form. Automatically increments version number and allows adding questions in specific order.

#### Path Parameters

| Parameter | Type | Description |
|-----------|------|-------------|
| `form_id` | UUID | Unique form identifier |

#### Request Body

```json
{
  "version_number": 1,
  "form_version": "sylva_intake_v1",
  "status": "draft",
  "questions": [
    {
      "question_id": "uuid",
      "display_order": 1,
      "is_required": true,
      "conditional_logic": {
        "show_if": {
          "question_id": "uuid",
          "operator": "equals",
          "value": "Yes"
        }
      }
    }
  ]
}
```

**Note**: `display_order` is optional. If not provided, questions will be auto-assigned sequential orders (1, 2, 3...). If duplicates are provided, the system will intelligently adjust them to ensure uniqueness while preserving relative order.

#### Response

**Status**: `201 Created`

```json
{
  "id": "uuid",
  "form_id": "uuid",
  "version_number": 1,
  "form_version": "sylva_intake_v1",
  "status": "draft",
  "form_questions": [
    {
      "id": "uuid",
      "form_version_id": "uuid",
      "question_id": "uuid",
      "display_order": 1,
      "is_required": true,
      "conditional_logic": null,
      "question": {
        "id": "uuid",
        "question_type": "text",
        "text": "What is your full name?",
        "options": null,
        "hints": "Please provide your contact information",
        "created_at": "datetime",
        "updated_at": "datetime"
      },
      "created_at": "datetime"
    }
  ],
  "created_at": "datetime",
  "updated_at": "datetime"
}
```

#### Curl Example

```bash
curl -X POST "http://localhost:8000/api/forms/123e4567-e89b-12d3-a456-426614174000/versions" \
  -H "Authorization: Bearer {{access_token}}" \
  -H "Content-Type: application/json" \
  -d '{
    "version_number": 1,
    "form_version": "sylva_intake_v1",
    "status": "draft",
    "questions": [
      {
        "question_id": "456e7890-e89b-12d3-a456-426614174000",
        "display_order": 1,
        "is_required": true
      }
    ]
  }'
```

---

### List Form Versions

**Purpose**: Retrieves all versions of a specific form.

**Endpoint**: `GET /api/forms/{form_id}/versions`

**Authentication**: Sponsor or Admin required

**Description**: Returns all versions of a form ordered by version number (newest first). Includes complete question details. Sponsors have read-only access to form versions.

#### Path Parameters

| Parameter | Type | Description |
|-----------|------|-------------|
| `form_id` | UUID | Unique form identifier |

#### Response

**Status**: `200 OK`

```json
[
  {
    "id": "uuid",
    "form_id": "uuid",
    "version_number": 2,
    "status": "active",
    "form_questions": [...],
    "created_at": "datetime",
    "updated_at": "datetime"
  },
  {
    "id": "uuid",
    "form_id": "uuid", 
    "version_number": 1,
    "status": "archived",
    "form_questions": [...],
    "created_at": "datetime",
    "updated_at": "datetime"
  }
]
```

#### Curl Example

```bash
curl -X GET "http://localhost:8000/api/forms/123e4567-e89b-12d3-a456-426614174000/versions" \
  -H "Authorization: Bearer {{access_token}}"
```

---

### Get Form Version Definition

**Purpose**: Retrieves the complete definition of a specific form version for rendering.

**Endpoint**: `GET /api/forms/form-versions/{version_id}`

**Authentication**: Public (no authentication required)

**Description**: Returns the complete form structure for a specific version. Used by frontend applications to render forms dynamically.

#### Path Parameters

| Parameter | Type | Description |
|-----------|------|-------------|
| `version_id` | UUID | Unique form version identifier |

#### Response

**Status**: `200 OK`

```json
{
  "id": "uuid",
  "form_id": "uuid",
  "version_number": 1,
  "form_version": "sylva_intake_v1",
  "status": "active",
  "questions": [
    {
      "id": "uuid",
      "form_version_id": "uuid",
      "question_id": "uuid",
      "display_order": 1,
      "is_required": true,
      "conditional_logic": null,
      "question": {
        "id": "uuid",
        "question_type": "text",
        "text": "What is your full name?",
        "options": null,
        "hints": "Please provide your contact information",
        "created_at": "datetime",
        "updated_at": "datetime"
      },
      "created_at": "datetime"
    }
  ]
}
```

#### Curl Example

```bash
curl -X GET "http://localhost:8000/api/forms/form-versions/789e1234-e89b-12d3-a456-426614174000"
```

---

### Get Active Form Version

**Purpose**: Retrieves the currently active version of a form.

**Endpoint**: `GET /api/forms/{form_id}/active-version`

**Authentication**: Public (no authentication required)

**Description**: Returns the active version of a form for public use. Frontend applications use this to get the current form structure.

#### Path Parameters

| Parameter | Type | Description |
|-----------|------|-------------|
| `form_id` | UUID | Unique form identifier |

#### Response

**Status**: `200 OK`

```json
{
  "id": "uuid",
  "form_id": "uuid",
  "version_number": 2,
  "status": "active",
  "questions": [...]
}
```

#### Curl Example

```bash
curl -X GET "http://localhost:8000/api/forms/123e4567-e89b-12d3-a456-426614174000/active-version"
```

---

### Update Form Version

**Purpose**: Updates form version status or questions.

**Endpoint**: `PUT /api/forms/form-versions/{version_id}`

**Authentication**: Admin required

**Description**: Updates version status (e.g., activate a draft) or modifies the question structure. Setting status to "active" automatically archives the previously active version.

#### Path Parameters

| Parameter | Type | Description |
|-----------|------|-------------|
| `version_id` | UUID | Unique form version identifier |

#### Request Body

```json
{
  "form_version": "sylva_intake_v1.1",
  "status": "active",
  "questions": [
    {
      "question_id": "uuid",
      "display_order": 1,
      "is_required": true,
      "conditional_logic": null
    }
  ]
}
```

#### Response

**Status**: `200 OK`

```json
{
  "id": "uuid",
  "form_id": "uuid",
  "version_number": 1,
  "status": "active",
  "form_questions": [...],
  "created_at": "datetime",
  "updated_at": "datetime"
}
```

#### Curl Example

```bash
curl -X PUT "http://localhost:8000/api/forms/form-versions/789e1234-e89b-12d3-a456-426614174000" \
  -H "Authorization: Bearer {{access_token}}" \
  -H "Content-Type: application/json" \
  -d '{
    "status": "active"
  }'
```

---

## Question Endpoints

### Create Question

**Purpose**: Creates a new reusable question for the question library.

**Endpoint**: `POST /api/forms/questions`

**Authentication**: Admin required

**Description**: Adds a new question to the centralized question library. Questions can be reused across multiple forms and versions.

#### Request Body

```json
{
  "question_type": "text|single-choice|multi-choice|number|date|email|phone",
  "text": "string",
  "options": {
    "choices": ["option1", "option2"],
    "placeholder": "Enter text here",
    "validation": {
      "min_length": 5,
      "max_length": 100
    }
  },
  "hints": "string (optional)"
}
```

#### Response

**Status**: `201 Created`

```json
{
  "id": "uuid",
  "question_type": "text",
  "text": "What is your full name?",
  "options": null,
  "hints": "Please provide your contact information",
  "created_at": "datetime",
  "updated_at": "datetime"
}
```

#### Curl Example

```bash
curl -X POST "http://localhost:8000/api/forms/questions" \
  -H "Authorization: Bearer {{access_token}}" \
  -H "Content-Type: application/json" \
  -d '{
    "question_type": "text",
    "text": "What is your full name?",
    "hints": "Please provide your contact information"
  }'
```

#### Example: Multiple Choice Question

```bash
curl -X POST "http://localhost:8000/api/forms/questions" \
  -H "Authorization: Bearer {{access_token}}" \
  -H "Content-Type: application/json" \
  -d '{
    "question_type": "single-choice",
    "text": "What is your age range?",
    "options": {
      "choices": ["18-25", "26-35", "36-45", "46-55", "55+"]
    },
    "hints": "SECTION 1: BASIC ELIGIBILITY FILTERS"
  }'
```

---

### List Questions

**Purpose**: Retrieves all available questions from the question library.

**Endpoint**: `GET /api/forms/questions`

**Authentication**: Sponsor or Admin required

**Description**: Returns paginated list of all questions available for use in forms. Sponsors have read-only access to the question library.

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
    "question_type": "text",
    "text": "What is your full name?",
    "options": null,
    "hints": "Please provide your contact information",
    "created_at": "datetime",
    "updated_at": "datetime"
  },
  {
    "id": "uuid",
    "question_type": "single-choice",
    "text": "What is your age range?",
    "options": {
      "choices": ["18-25", "26-35", "36-45", "46-55", "55+"]
    },
    "hints": "SECTION 1: BASIC ELIGIBILITY FILTERS",
    "created_at": "datetime",
    "updated_at": "datetime"
  }
]
```

#### Curl Example

```bash
# Admin or Sponsor access
curl -X GET "http://localhost:8000/api/forms/questions?skip=0&limit=50" \
  -H "Authorization: Bearer {{access_token}}"
```

**Note**: Both admin and sponsor users can access the question library, but only admins can create, update, or delete questions.

---

### Get Question Details

**Purpose**: Retrieves details of a specific question.

**Endpoint**: `GET /api/forms/questions/{question_id}`

**Authentication**: Sponsor or Admin required

**Description**: Returns complete details of a single question including all configuration options. Sponsors have read-only access to question details.

#### Path Parameters

| Parameter | Type | Description |
|-----------|------|-------------|
| `question_id` | UUID | Unique question identifier |

#### Response

**Status**: `200 OK`

```json
{
  "id": "uuid",
  "question_type": "single-choice",
  "text": "What is your age range?",
  "options": {
    "choices": ["18-25", "26-35", "36-45", "46-55", "55+"]
  },
  "hints": "SECTION 1: BASIC ELIGIBILITY FILTERS",
  "created_at": "datetime",
  "updated_at": "datetime"
}
```

#### Curl Example

```bash
curl -X GET "http://localhost:8000/api/forms/questions/456e7890-e89b-12d3-a456-426614174000" \
  -H "Authorization: Bearer {{access_token}}"
```

---

### Update Question

**Purpose**: Updates an existing question's properties.

**Endpoint**: `PUT /api/forms/questions/{question_id}`

**Authentication**: Admin required

**Description**: Modifies question text, options, or hints. Changes affect all forms using this question.

#### Path Parameters

| Parameter | Type | Description |
|-----------|------|-------------|
| `question_id` | UUID | Unique question identifier |

#### Request Body

```json
{
  "question_type": "single-choice",
  "text": "Updated: What is your age range?",
  "options": {
    "choices": ["Under 18", "18-25", "26-35", "36-45", "46-55", "Over 55"]
  },
  "hints": "SECTION 1: BASIC ELIGIBILITY FILTERS (updated)"
}
```

#### Response

**Status**: `200 OK`

```json
{
  "id": "uuid",
  "question_type": "single-choice",
  "text": "Updated: What is your age range?",
  "options": {
    "choices": ["Under 18", "18-25", "26-35", "36-45", "46-55", "Over 55"]
  },
  "hints": "SECTION 1: BASIC ELIGIBILITY FILTERS (updated)",
  "created_at": "datetime",
  "updated_at": "datetime"
}
```

#### Curl Example

```bash
curl -X PUT "http://localhost:8000/api/forms/questions/456e7890-e89b-12d3-a456-426614174000" \
  -H "Authorization: Bearer {{access_token}}" \
  -H "Content-Type: application/json" \
  -d '{
    "text": "Updated: What is your age range?",
    "options": {
      "choices": ["Under 18", "18-25", "26-35", "36-45", "46-55", "Over 55"]
    }
  }'
```

---

### Delete Question

**Purpose**: Removes a question from the question library.

**Endpoint**: `DELETE /api/forms/questions/{question_id}`

**Authentication**: Admin required

**Description**: Permanently deletes a question. Will fail if the question is currently used in any form versions.

#### Path Parameters

| Parameter | Type | Description |
|-----------|------|-------------|
| `question_id` | UUID | Unique question identifier |

#### Response

**Status**: `204 No Content`

#### Error Response

**Status**: `400 Bad Request`

```json
{
  "detail": "Cannot delete question: it may be referenced by existing forms"
}
```

#### Curl Example

```bash
curl -X DELETE "http://localhost:8000/api/forms/questions/456e7890-e89b-12d3-a456-426614174000" \
  -H "Authorization: Bearer {{access_token}}"
```

---

## Error Responses

### Common Error Status Codes

| Status Code | Description |
|-------------|-------------|
| `400 Bad Request` | Invalid request data or constraint violation |
| `401 Unauthorized` | Missing or invalid authentication token |
| `403 Forbidden` | Insufficient permissions (admin role required) |
| `404 Not Found` | Requested resource does not exist |
| `422 Unprocessable Entity` | Request validation failed |
| `500 Internal Server Error` | Server error |

### Error Response Format

```json
{
  "detail": "Error description"
}
```

### Validation Error Response

```json
{
  "detail": [
    {
      "type": "missing",
      "loc": ["body", "name"],
      "msg": "Field required",
      "input": {}
    }
  ]
}
```

---

## Data Models

### Question Types

| Type | Description | Options Format |
|------|-------------|----------------|
| `text` | Free text input | `{"placeholder": "string", "validation": {...}}` |
| `single-choice` | Radio buttons/dropdown | `{"choices": ["option1", "option2"]}` |
| `multi-choice` | Checkboxes | `{"choices": ["option1", "option2"]}` |
| `number` | Numeric input | `{"min": 0, "max": 100, "step": 1}` |
| `date` | Date picker | `{"min_date": "2020-01-01", "max_date": "2030-12-31"}` |
| `email` | Email validation | `{"validation": {...}}` |
| `phone` | Phone number | `{"format": "international"}` |

### Form Version Status

| Status | Description |
|--------|-------------|
| `draft` | Editable version, not public |
| `active` | Currently live version (only one per form) |
| `archived` | Historical version, read-only |

### Conditional Logic Format

```json
{
  "show_if": {
    "question_id": "uuid",
    "operator": "equals|not_equals|contains|greater_than|less_than",
    "value": "comparison_value"
  }
}
```

### Display Order Management

The system intelligently handles `display_order` to ensure uniqueness:

**Auto-Assignment**: If `display_order` is not provided, questions are automatically assigned sequential values (1, 2, 3...) based on their order in the request.

**Conflict Resolution**: If duplicate `display_order` values are provided, the system resolves conflicts by:
1. Sorting questions by their intended `display_order`
2. Adjusting duplicates to the next available number
3. Preserving relative positioning when possible

**Examples**:
- Input: `[{order: null}, {order: null}, {order: null}]` → Output: `[{order: 1}, {order: 2}, {order: 3}]`
- Input: `[{order: 1}, {order: 1}, {order: 2}]` → Output: `[{order: 1}, {order: 2}, {order: 3}]`
- Input: `[{order: 3}, {order: null}, {order: 1}]` → Output: `[{order: 1}, {order: 2}, {order: 3}]`

### PHI (Protected Health Information)

All question responses are automatically treated as Protected Health Information (PHI) and will have their answers encrypted when stored. Common PHI fields include:

- Names and addresses
- Social Security Numbers
- Medical record numbers
- Email addresses
- Phone numbers
- Date of birth

**Note**: The `is_phi` field has been removed from the API. All questions are now considered PHI by default for maximum data protection compliance.

---

## Complete Workflow Guide

### Step-by-Step: Creating a Form with Questions

#### Step 1: Create Questions First
Before creating forms, you need questions in the library. Each question is reusable across multiple forms.

```bash
# Create a text question for patient name
curl -X POST "http://localhost:8000/api/forms/questions" \
  -H "Authorization: Bearer your_admin_token" \
  -H "Content-Type: application/json" \
  -d '{
    "question_type": "text",
    "text": "What is your full name?",
    "hints": "Please provide your contact information"
  }'

# Response will include the question ID you need later
# {
#   "id": "550e8400-e29b-41d4-a716-446655440001",
#   "question_type": "text",
#   "text": "What is your full name?",
#   "hints": "Please provide your contact information",
#   ...
# }
```

```bash
# Create a multiple choice question for age range
curl -X POST "http://localhost:8000/api/forms/questions" \
  -H "Authorization: Bearer your_admin_token" \
  -H "Content-Type: application/json" \
  -d '{
    "question_type": "single-choice",
    "text": "What is your age range?",
    "options": {
      "choices": ["18-25", "26-35", "36-45", "46-55", "55+"]
    },
    "hints": "SECTION 1: BASIC ELIGIBILITY FILTERS"
  }'

# Response:
# {
#   "id": "550e8400-e29b-41d4-a716-446655440002",
#   "question_type": "single-choice",
#   "text": "What is your age range?",
#   ...
# }
```

#### Step 2: Create a Form Container
Create the basic form structure:

```bash
curl -X POST "http://localhost:8000/api/forms" \
  -H "Authorization: Bearer your_admin_token" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Patient Intake Form",
    "description": "Initial patient screening form"
  }'

# Response:
# {
#   "id": "123e4567-e89b-12d3-a456-426614174000",
#   "name": "Patient Intake Form",
#   "description": "Initial patient screening form",
#   "versions": [],
#   ...
# }
```

#### Step 3: Add Questions to Form (Create Version)
Now connect your questions to the form by creating a version:

```bash
curl -X POST "http://localhost:8000/api/forms/123e4567-e89b-12d3-a456-426614174000/versions" \
  -H "Authorization: Bearer your_admin_token" \
  -H "Content-Type: application/json" \
  -d '{
    "version_number": 1,
    "form_version": "patient_intake_v1",
    "status": "draft",
    "questions": [
      {
        "question_id": "550e8400-e29b-41d4-a716-446655440001",
        "display_order": 1,
        "is_required": true
      },
      {
        "question_id": "550e8400-e29b-41d4-a716-446655440002",
        "display_order": 2,
        "is_required": true
      }
    ]
  }'
```

**Smart Display Order Handling**: You can omit `display_order` entirely and the system will auto-assign sequential values. If you provide duplicate orders, the system will intelligently resolve conflicts:

```bash
# Example: Auto-assign orders (recommended for simplicity)
curl -X POST "http://localhost:8000/api/forms/123e4567-e89b-12d3-a456-426614174000/versions" \
  -H "Authorization: Bearer your_admin_token" \
  -H "Content-Type: application/json" \
  -d '{
    "version_number": 1,
    "form_version": "patient_intake_v1",
    "status": "draft",
    "questions": [
      {
        "question_id": "550e8400-e29b-41d4-a716-446655440001",
        "is_required": true
      },
      {
        "question_id": "550e8400-e29b-41d4-a716-446655440002",
        "is_required": true
      }
    ]
  }'
# Result: Questions get display_order 1, 2 automatically
```

#### Step 4: Test Your Form
Get the form definition to see how it looks:

```bash
curl -X GET "http://localhost:8000/api/forms/form-versions/your-version-id-here"

# Response shows complete form structure:
# {
#   "id": "version-uuid",
#   "form_id": "123e4567-e89b-12d3-a456-426614174000",
#   "version_number": 1,
#   "status": "draft",
#   "questions": [
#     {
#       "display_order": 1,
#       "is_required": true,
#       "question": {
#         "id": "550e8400-e29b-41d4-a716-446655440001",
#         "question_type": "text",
#         "text": "What is your full name?",
#         "hints": "Please provide your contact information"
#       }
#     },
#     {
#       "display_order": 2,
#       "is_required": true,
#       "question": {
#         "id": "550e8400-e29b-41d4-a716-446655440002",
#         "question_type": "single-choice",
#         "text": "What is your age range?",
#         "options": {
#           "choices": ["18-25", "26-35", "36-45", "46-55", "55+"]
#         }
#       }
#     }
#   ]
# }
```

#### Step 5: Activate Your Form
Make the form live by changing its status:

```bash
curl -X PUT "http://localhost:8000/api/forms/form-versions/your-version-id-here" \
  -H "Authorization: Bearer your_admin_token" \
  -H "Content-Type: application/json" \
  -d '{
    "status": "active"
  }'
```

#### Step 6: Get Active Form (Public Access)
Now anyone can get the active form structure:

```bash
curl -X GET "http://localhost:8000/api/forms/123e4567-e89b-12d3-a456-426614174000/active-version"
```

### Common Workflows

#### Adding More Questions to Existing Form

1. **Create new questions** (if needed):
```bash
curl -X POST "http://localhost:8000/api/forms/questions" \
  -H "Authorization: Bearer your_admin_token" \
  -H "Content-Type: application/json" \
  -d '{
    "question_type": "email",
    "text": "What is your email address?",
    "hints": "Please provide your contact information"
  }'
```

2. **Create new version** with additional questions:
```bash
curl -X POST "http://localhost:8000/api/forms/123e4567-e89b-12d3-a456-426614174000/versions" \
  -H "Authorization: Bearer your_admin_token" \
  -H "Content-Type: application/json" \
  -d '{
    "version_number": 2,
    "form_version": "patient_intake_v2",
    "status": "draft",
    "questions": [
      {
        "question_id": "550e8400-e29b-41d4-a716-446655440001",
        "display_order": 1,
        "is_required": true
      },
      {
        "question_id": "550e8400-e29b-41d4-a716-446655440002",
        "display_order": 2,
        "is_required": true
      },
      {
        "question_id": "550e8400-e29b-41d4-a716-446655440003",
        "display_order": 3,
        "is_required": false
      }
    ]
  }'
```

#### Reordering Questions

Update a form version to change question order:

```bash
curl -X PUT "http://localhost:8000/api/forms/form-versions/your-version-id" \
  -H "Authorization: Bearer your_admin_token" \
  -H "Content-Type: application/json" \
  -d '{
    "questions": [
      {
        "question_id": "550e8400-e29b-41d4-a716-446655440002",
        "display_order": 1,
        "is_required": true
      },
      {
        "question_id": "550e8400-e29b-41d4-a716-446655440001",
        "display_order": 2,
        "is_required": true
      }
    ]
  }'
```

#### Using Conditional Logic

Add questions that show/hide based on previous answers:

```bash
curl -X POST "http://localhost:8000/api/forms/123e4567-e89b-12d3-a456-426614174000/versions" \
  -H "Authorization: Bearer your_admin_token" \
  -H "Content-Type: application/json" \
  -d '{
    "version_number": 1,
    "form_version": "patient_intake_v1",
    "status": "draft",
    "questions": [
      {
        "question_id": "base-question-id",
        "display_order": 1,
        "is_required": true
      },
      {
        "question_id": "follow-up-question-id",
        "display_order": 2,
        "is_required": false,
        "conditional_logic": {
          "show_if": {
            "question_id": "base-question-id",
            "operator": "equals",
            "value": "Yes"
          }
        }
      }
    ]
  }'
```

### Quick Reference: Key IDs You Need

When working with forms, you'll need to track these IDs:

1. **Question IDs**: Returned when you create questions (`POST /api/questions`)
2. **Form ID**: Returned when you create a form (`POST /api/forms`)
3. **Version ID**: Returned when you create a version (`POST /api/forms/{id}/versions`)

### Typical Admin Workflow

1. **Build Question Library**: Create reusable questions first
2. **Create Form Container**: Basic form with name/description
3. **Create Draft Version**: Add questions to form in specific order
4. **Test & Review**: Use public endpoints to verify form structure
5. **Activate Version**: Make form live for public use
6. **Iterate**: Create new versions as requirements change

### Frontend Integration

1. **Get Form Definition**: Call `GET http://localhost:8000/api/forms/{form_id}/active-version`
2. **Render Form**: Use the returned JSON to build dynamic form UI
3. **Submit Responses**: Send completed form data to intake endpoint
4. **Handle Updates**: Monitor for version changes and update UI accordingly 