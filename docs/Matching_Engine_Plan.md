# 🔧 Matching Engine Strategic Plan

**Project:** Sylva Health Clinical Trial Matching Backend  
**Component:** Patient-Trial Matching Engine  
**Trigger:** Consent Signed Event  
**Status:** Strategic Planning Phase 🎯

---

## Table of Contents

1. [Executive Summary](#1-executive-summary)
2. [System Integration Point](#2-system-integration-point)
3. [Core Challenges & AI Solutions](#3-core-challenges--ai-solutions)
4. [AI Text Processing Strategy](#4-ai-text-processing-strategy)
5. [HIPAA Compliance with OpenAI](#5-hipaa-compliance-with-openai)
6. [Implementation Strategy](#6-implementation-strategy)
7. [Success Metrics](#7-success-metrics)
8. [Summary & Recommendations](#8-summary--recommendations)

---

## 1. Executive Summary

The Matching Engine will automatically evaluate patient responses against clinical trial eligibility criteria when consent is signed. The primary challenge is handling free-text medical responses, which requires AI-powered evaluation for accuracy.

### What the Matching Engine Will Do:
- **Trigger**: Automatically run when patient consent is signed
- **Process**: Decrypt patient responses and evaluate against active trial rules
- **Evaluate**: Handle multiple question types (text, numbers, choices, dates, booleans)
- **Match**: Create patient-trial matches with confidence scores
- **Store**: Save match results for sponsor review

### Key Challenge:
**Free-text medical responses are unpredictable** and contain medical terminology, abbreviations, synonyms, and negations that simple string matching cannot handle reliably.

---

## 2. System Integration Point

### Current Consent Webhook Flow
```mermaid
sequenceDiagram
    participant DS as Dropbox Sign
    participant WH as Webhook Handler
    participant CS as Consent Service
    participant DB as Database
    participant ME as Matching Engine

    DS->>+WH: POST /webhooks/consent (signed event)
    WH->>+CS: update_consent_status()
    CS->>+DB: Update consent_request.status = 'signed'
    DB-->>-CS: Status updated
    CS-->>-WH: ConsentRequest object
    
    Note over WH,ME: NEW: Trigger Matching Engine
    WH->>+ME: trigger_matching_for_patient(patient_id)
    ME->>+DB: Get patient responses & active trials
    ME->>ME: Evaluate rules with AI for text questions
    ME->>+DB: Store match results with confidence scores
    DB-->>-ME: Matches stored
    ME-->>-WH: Matching complete
    
    WH-->>-DS: 200 OK
```

---

## 3. Core Challenges & AI Solutions

### Challenge 1: Multiple Question Types
**Problem:** Forms contain different question types requiring different evaluation logic.

**Solution:**
- **Numbers/Dates/Booleans**: Standard operators (equals, greater_than, less_than)
- **Single/Multi-Choice**: Exact matching against predefined options
- **Text Questions**: **AI-powered evaluation** (primary focus)

### Challenge 2: Text Response Complexity (Main Challenge)
**Problem:** Free-text medical responses are unpredictable:
- **Medical terminology**: "diabetes" vs "diabetic" vs "T2DM" vs "type 2 diabetes mellitus"
- **Negations**: "No history of heart disease" (contains "heart disease" but means opposite)
- **Context**: "migraines, sometimes severe" vs "severe depression"

**Solution: AI-Powered Text Evaluation**

Traditional string matching fails with medical text. AI can understand context and medical terminology.

**Example AI Implementation:**

```python
def evaluate_text_rule_with_ai(patient_response: str, rule: TrialRule) -> MatchResult:
    """
    Use AI to evaluate whether a patient response satisfies a trial rule.
    
    Example:
    Trial Rule:
        question_text: "What conditions have you been diagnosed with?"
        operator: "includes"
        value: "diabetes"
    
    Patient Response: "I have type 2 diabetes and take insulin."
    
    AI Response: {"satisfies_rule": True, "confidence": 0.92}
    """
    
    prompt = f"""
    Evaluate if this patient response satisfies the trial inclusion criteria.
    
    Trial Rule: Patient must have {rule.value} (operator: {rule.operator})
    Patient Response: "{patient_response}"
    
    Return JSON with:
    - satisfies_rule: boolean
    - confidence: float (0.0-1.0)
    - reasoning: brief explanation
    """
    
    ai_response = openai_client.chat.completions.create(
        model="gpt-4",
        messages=[{"role": "user", "content": prompt}],
        response_format={"type": "json_object"}
    )
    
    result = json.loads(ai_response.choices[0].message.content)
    
    return MatchResult(
        satisfies_rule=result["satisfies_rule"],
        confidence_score=result["confidence"],
        ai_reasoning=result["reasoning"]
    )
```

**Benefits of AI Approach:**
- **Context Understanding**: Recognizes medical terminology and synonyms
- **Negation Handling**: Understands "no diabetes" vs "has diabetes"
- **Confidence Scoring**: Provides reliability measure for manual review thresholds
- **Flexible**: Adapts to new medical terms without code changes

---

## 4. AI Text Processing Strategy

### AI Implementation Steps

1. **Identify Text Questions**: Flag questions with type='text' for AI evaluation
2. **AI Service Integration**: Use OpenAI GPT-4 or medical-specific models
3. **Structured Prompts**: Create standardized prompts for consistent evaluation
4. **Confidence Thresholding**: Set confidence levels for auto-approval vs manual review

### Confidence-Based Matching Workflow

```mermaid
flowchart TD
    A[Patient Text Response] --> B[AI Evaluation]
    B --> C{Confidence Score}
    C -->|>0.9| D[Auto-Approve Match]
    C -->|0.7-0.9| E[Flag for Review]
    C -->|<0.7| F[Auto-Reject]
    
    D --> G[Sponsor Notification]
    E --> H[Manual Review Queue]
    F --> I[No Match Created]
    
    H --> J{Human Decision}
    J -->|Approve| G
    J -->|Reject| I
```

### Text Evaluation Process

**Step 1: Rule Preprocessing**
- Convert trial rules to natural language prompts
- Include question context and medical domain information

**Step 2: AI Analysis**
- Send patient response + rule to AI model
- Request structured response with confidence score

**Step 3: Result Processing**
- High confidence (>0.9): Auto-approve
- Medium confidence (0.7-0.9): Manual review queue
- Low confidence (<0.7): Auto-reject

---

## 5. HIPAA Compliance with OpenAI

Using AI with Protected Health Information (PHI) requires strict adherence to HIPAA guidelines. The OpenAI API can be used in a compliant manner, but it is not compliant by default.

### Key Compliance Requirements:

**1. Business Associate Agreement (BAA)**
- **Requirement**: A signed BAA with OpenAI is **mandatory** before sending any PHI to the API.
- **Action**: Execute a BAA with OpenAI to ensure they are legally obligated to protect PHI according to HIPAA standards.

**2. Zero Data Retention**
- **Policy**: With a BAA in place, OpenAI's API services operate under a **zero data retention policy**.
- **Impact**:
  - **No Training on PHI**: OpenAI will **not** use patient responses or prompts to train their models.
  - **Temporary Processing**: Data is only used for the matching evaluation and is not stored long-term.

**3. Data Minimization**
- **Principle**: Send only the *minimum necessary* PHI for the AI to perform its evaluation.
- **Implementation**:
  - **Isolate Data**: Send only the specific patient response and the trial rule, not the entire patient profile.
  - **Anonymize Where Possible**: Remove direct identifiers from prompts if not essential for the evaluation.

**4. Shared Responsibility**
- **Our Responsibility**:
  - Securely manage PHI within our own application.
  - Encrypt data in transit to the OpenAI API (using TLS).
  - Implement robust access controls and audit logs for all PHI access.
- **OpenAI's Responsibility**:
  - Secure the API environment as outlined in the BAA.
  - Adhere to the zero data retention policy.

### Compliance Workflow

```mermaid
graph TD
    subgraph "Our Application"
        A[Patient Response] --> B{PHI Handling};
        B --> |Encrypt| C[Database];
        B --> |Minimize & Secure| D[Send to OpenAI API];
    end

    subgraph "OpenAI API (with BAA)"
        D --> E{Process with Zero Retention};
        E --> F[Generate Match Evaluation];
    end

    F --> G[Return Response to Our App];

    subgraph "Our Application"
        G --> H{Process Result};
        H --> I[Store Match Data];
    end
```

By adhering to these steps, we can leverage the power of OpenAI for text matching while ensuring full HIPAA compliance.

---
## 6. Implementation Strategy

### Phase 1: Foundation 
- **HIPAA Compliance**: Execute BAA with OpenAI before development begins.
- Webhook integration for consent events
- Rule evaluation for all question types
- AI integration for text questions with OpenAI API
- Basic confidence scoring and manual review queue

### Phase 2: Enhancement
- Optimize AI prompts based on testing
- Enhanced confidence scoring and batch processing


---

## 7. Success Metrics

### AI Performance Metrics
- **Text Matching Accuracy**: >85% for AI-evaluated text questions
- **Confidence Calibration**: High confidence matches >95% accurate
- **Manual Review Rate**: <30% of text matches require human review
- **Processing Time**: <10 seconds per patient (including AI calls)

### Business Metrics
- **Match Quality**: Sponsor feedback >4.0/5.0
- **Time to Match**: <1 hour from consent to sponsor notification

### Cost Metrics
- **AI Cost per Patient**: <$0.50 per matching session
- **Manual Review Efficiency**: <5 minutes per flagged match

### Compliance Metrics
- **BAA Status**: Signed and active with OpenAI
- **Audit Completeness**: 100% of PHI access and AI requests logged
- **Security Incidents**: Zero PHI-related breaches

---

## 8. Summary & Recommendations

### Recommended Approach
1. **AI-First for Text**: Use AI evaluation for all text questions from the start

### Key Benefits of AI Approach
- **Higher Accuracy**: Better than string matching for medical text
- **Scalability**: Handles new medical terms without code changes
- **Transparency**: Confidence scores and reasoning for audit trails
- **Flexibility**: Easy to adjust thresholds based on sponsor feedback

### Resource Requirements

- **AI Costs**: ~$0.10-0.50 per patient evaluation
- **Legal/Compliance**: Time for BAA review and execution.

This AI-focused approach provides immediate value for text-based matching while maintaining the flexibility to handle complex medical terminology and patient responses accurately. 