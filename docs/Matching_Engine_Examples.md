# Matching Engine Practical Examples

This document shows real-world examples of how the matching engine evaluates patients against clinical trial criteria.

## Example 1: Diabetes Trial

### Trial Setup
**Trial Name:** "Type 2 Diabetes Management Study"
**Inclusion Criteria:**
- Age between 21-65
- Diagnosed with Type 2 Diabetes
- Currently taking diabetes medication
- BMI less than 40

**Exclusion Criteria:**
- Pregnant
- History of heart disease

### Trial Rules in Database
```sql
-- Inclusion Rules
INSERT INTO trial_rules (trial_id, question_id, operator, value, rule_type) VALUES
('trial-uuid', 'age-question-uuid', 'greater_equal', '21', 'inclusion'),
('trial-uuid', 'age-question-uuid', 'less_equal', '65', 'inclusion'),
('trial-uuid', 'diabetes-question-uuid', 'equals', 'Type 2 Diabetes', 'inclusion'),
('trial-uuid', 'medications-question-uuid', 'contains', 'diabetes medication', 'inclusion'),
('trial-uuid', 'bmi-question-uuid', 'less_than', '40', 'inclusion');

-- Exclusion Rules  
INSERT INTO trial_rules (trial_id, question_id, operator, value, rule_type) VALUES
('trial-uuid', 'pregnancy-question-uuid', 'equals', 'true', 'exclusion'),
('trial-uuid', 'heart-disease-question-uuid', 'equals', 'true', 'exclusion');
```

### Patient A - MATCHES ✅
**Patient Responses:**
- Age: 45
- Medical condition: "Type 2 Diabetes"  
- Current medications: "Metformin, diabetes medication, blood pressure pills"
- BMI: 32
- Pregnant: false
- Heart disease history: false

**Evaluation:**
```python
# Inclusion Rules Evaluation
age >= 21: 45 >= 21 → True ✅
age <= 65: 45 <= 65 → True ✅  
diabetes condition: "Type 2 Diabetes" == "Type 2 Diabetes" → True ✅
medications contain diabetes: "diabetes medication" in "Metformin, diabetes medication, blood pressure pills" → True ✅
BMI < 40: 32 < 40 → True ✅

# Exclusion Rules Evaluation
pregnant: false == true → False ✅ (good - not excluded)
heart disease: false == true → False ✅ (good - not excluded)

# Final Result: ALL inclusion rules pass AND NO exclusion rules triggered
MATCH SCORE: 7/7 rules = 100%
```

### Patient B - NO MATCH ❌
**Patient Responses:**
- Age: 70
- Medical condition: "Type 1 Diabetes"
- Current medications: "Insulin"
- BMI: 28
- Pregnant: false
- Heart disease history: true

**Evaluation:**
```python
# Inclusion Rules Evaluation
age >= 21: 70 >= 21 → True ✅
age <= 65: 70 <= 65 → False ❌
diabetes condition: "Type 1 Diabetes" == "Type 2 Diabetes" → False ❌
medications contain diabetes: "diabetes medication" in "Insulin" → False ❌
BMI < 40: 28 < 40 → True ✅

# Exclusion Rules Evaluation  
pregnant: false == true → False ✅
heart disease: true == true → True ❌ (EXCLUDED!)

# Final Result: Failed inclusion rules AND triggered exclusion rule
NO MATCH - Multiple disqualifications
```

## Example 2: Cancer Research Trial

### Trial Setup
**Trial Name:** "Breast Cancer Immunotherapy Study"
**Inclusion Criteria:**
- Female gender
- Age 18+
- Diagnosed with breast cancer
- Stage II or Stage III cancer
- ECOG performance status 0-1

**Exclusion Criteria:**
- Previous immunotherapy treatment
- Active autoimmune disease
- Pregnant or breastfeeding

### Patient C - MATCHES ✅
**Patient Responses:**
- Gender: "Female"
- Age: 52
- Cancer type: "Breast Cancer"
- Cancer stage: "Stage II"
- Performance status: "0"
- Previous treatments: "Chemotherapy, Radiation"
- Autoimmune conditions: "None"
- Pregnant/breastfeeding: "No"

**Matching Engine Logic:**
```python
class MatchingEngine:
    def evaluate_cancer_trial_example(self, patient_responses, trial_rules):
        # Decrypt and get responses
        gender = decrypt_response(patient_responses['gender'])  # "Female"
        age = decrypt_response(patient_responses['age'])        # "52"
        cancer_type = decrypt_response(patient_responses['cancer_type'])  # "Breast Cancer"
        
        results = {
            'inclusion': [],
            'exclusion': []
        }
        
        # Evaluate each rule
        for rule in trial_rules:
            question_id = rule.question_id
            patient_answer = patient_responses.get(question_id)
            
            if not patient_answer:
                continue
                
            decrypted_answer = decrypt_response(patient_answer)
            rule_result = self.rule_evaluator.evaluate_rule(
                decrypted_answer, 
                rule, 
                rule.question.question_type
            )
            
            if rule.rule_type == 'inclusion':
                results['inclusion'].append(rule_result)
            else:
                results['exclusion'].append(rule_result)
        
        # Apply logic: ALL inclusion must pass, NO exclusion may pass
        inclusion_pass = all(results['inclusion']) if results['inclusion'] else True
        exclusion_pass = not any(results['exclusion']) if results['exclusion'] else True
        
        return inclusion_pass and exclusion_pass
```

## Example 3: Multi-Choice Question Handling

### Scenario: Medication Allergy Trial
**Question:** "What medications are you allergic to? (Select all that apply)"
**Options:** ["Penicillin", "Aspirin", "Codeine", "Ibuprofen", "None"]

**Patient Response:** "Penicillin,Aspirin"

**Trial Rules:**
```python
# Inclusion: Must NOT be allergic to study drug (Ibuprofen)
{
    "question_id": "allergy-question-uuid",
    "operator": "not_contains", 
    "value": "Ibuprofen",
    "rule_type": "inclusion"
}

# Exclusion: Cannot be allergic to Penicillin (impacts treatment)
{
    "question_id": "allergy-question-uuid", 
    "operator": "contains",
    "value": "Penicillin", 
    "rule_type": "exclusion"
}
```

**Evaluation Process:**
```python
def _evaluate_multi_choice_rule(self, response: str, operator: str, value: str) -> bool:
    # response = "Penicillin,Aspirin"
    response_items = [item.strip().lower() for item in response.split(',')]
    # response_items = ["penicillin", "aspirin"]
    
    if operator == 'contains':
        # Check if value is in patient's selections
        return value.lower() in response_items
        
    elif operator == 'not_contains':
        # Check if value is NOT in patient's selections  
        return value.lower() not in response_items

# Rule 1 (Inclusion): not_contains "Ibuprofen"
# "ibuprofen" not in ["penicillin", "aspirin"] → True ✅

# Rule 2 (Exclusion): contains "Penicillin" 
# "penicillin" in ["penicillin", "aspirin"] → True ❌ (EXCLUDED!)

# Result: Patient is EXCLUDED due to Penicillin allergy
```

## Example 4: Complex Age Range Trial

### Trial Setup: Pediatric vs Adult Study
**Inclusion Criteria:**
- Participants must be in specific age ranges for different arms
- Pediatric arm: 12-17 years
- Adult arm: 18-65 years

**Implementation with Multiple Rules:**
```python
# Pediatric Arm Trial Rules
INSERT INTO trial_rules (trial_id, question_id, operator, value, rule_type) VALUES
('pediatric-trial-uuid', 'age-question-uuid', 'greater_equal', '12', 'inclusion'),
('pediatric-trial-uuid', 'age-question-uuid', 'less_equal', '17', 'inclusion');

# Adult Arm Trial Rules  
INSERT INTO trial_rules (trial_id, question_id, operator, value, rule_type) VALUES
('adult-trial-uuid', 'age-question-uuid', 'greater_equal', '18', 'inclusion'),
('adult-trial-uuid', 'age-question-uuid', 'less_equal', '65', 'inclusion');
```

**Patient Examples:**
```python
# Patient Age 16 → Matches Pediatric ✅, No Match Adult ❌
# 16 >= 12: True ✅
# 16 <= 17: True ✅
# 16 >= 18: False ❌

# Patient Age 25 → No Match Pediatric ❌, Matches Adult ✅  
# 25 >= 12: True ✅
# 25 <= 17: False ❌
# 25 >= 18: True ✅
# 25 <= 65: True ✅
```

## Example 5: Real-Time Matching Flow

### Complete Workflow Example
```python
# Triggered by consent webhook
@webhook_handler.route('/webhooks/consent', methods=['POST'])
def process_consent_webhook():
    # ... webhook validation ...
    
    if event_type == 'signature_request_signed':
        # Update consent status
        consent_request = update_consent_status(
            envelope_id=signature_request_id,
            status='signed'
        )
        
        if consent_request:
            # TRIGGER MATCHING ENGINE
            matching_engine = MatchingEngine()
            matches = matching_engine.trigger_matching_for_patient(
                db=db,
                patient_id=consent_request.patient_id
            )
            
            # Log results
            logger.info(f"Patient {consent_request.patient_id} matched to {len(matches)} trials")
            
            # Notify relevant sponsors
            for match in matches:
                notify_sponsor_of_new_match(match)
    
    return {"status": "processed"}

def trigger_matching_for_patient(self, db: Session, patient_id: UUID):
    """Complete matching process for a newly consented patient"""
    
    # 1. Get patient's encrypted responses
    patient_responses = db.query(PatientResponse).filter(
        PatientResponse.patient_id == patient_id
    ).all()
    
    # 2. Get all active trials
    active_trials = db.query(Trial).filter(Trial.status == 'active').all()
    
    matches_created = []
    
    # 3. Evaluate patient against each trial
    for trial in active_trials:
        try:
            # Get trial rules
            trial_rules = db.query(TrialRule).filter(
                TrialRule.trial_id == trial.id
            ).all()
            
            if not trial_rules:
                continue  # Skip trials with no rules
                
            # Evaluate rules
            is_match, score = self._evaluate_patient_against_rules(
                patient_responses, 
                trial_rules
            )
            
            if is_match:
                # Create match record
                match = Match(
                    patient_id=patient_id,
                    trial_id=trial.id,
                    match_score=score,
                    status='pending'
                )
                
                db.add(match)
                matches_created.append(match)
                
                # Log successful match
                self._log_match_created(patient_id, trial.id, score)
                
        except Exception as e:
            # Log error but continue with other trials
            logger.error(f"Error evaluating trial {trial.id}: {str(e)}")
            continue
    
    # 4. Commit all matches
    db.commit()
    
    # 5. Refresh match objects
    for match in matches_created:
        db.refresh(match)
    
    return matches_created

def _evaluate_patient_against_rules(self, patient_responses, trial_rules):
    """Evaluate if patient matches trial criteria"""
    
    inclusion_results = []
    exclusion_results = []
    
    # Decrypt patient responses once
    decrypted_responses = {}
    for response in patient_responses:
        decrypted_responses[response.question_id] = self._decrypt_response(
            response.encrypted_answer
        )
    
    # Evaluate each rule
    for rule in trial_rules:
        if rule.question_id not in decrypted_responses:
            # Patient didn't answer this question
            if rule.rule_type == 'inclusion':
                inclusion_results.append(False)  # Failed required inclusion
            continue
            
        patient_answer = decrypted_responses[rule.question_id]
        result = self.rule_evaluator.evaluate_rule(
            patient_answer,
            rule,
            rule.question.question_type
        )
        
        if rule.rule_type == 'inclusion':
            inclusion_results.append(result)
        else:
            exclusion_results.append(result)
    
    # Apply matching logic
    inclusion_pass = all(inclusion_results) if inclusion_results else True
    exclusion_pass = not any(exclusion_results) if exclusion_results else True
    
    is_match = inclusion_pass and exclusion_pass
    
    # Calculate score
    if is_match:
        total_rules = len(trial_rules)
        passed_rules = sum(inclusion_results) + sum(not r for r in exclusion_results)
        score = (passed_rules / total_rules) * 100 if total_rules > 0 else 0
    else:
        score = 0
    
    return is_match, round(score, 2)
```

## Example 3: Text Question Handling

### Trial Setup
**Trial Name:** "Neurological Disorder Research Study"
**Inclusion Criteria:**
- Must mention "headaches" in symptom description
- Medical history must include one of: "migraine", "tension headache", "cluster headache"
- Current medications cannot include "opioids"
- Age range 18-70

**Exclusion Criteria:**
- Cannot mention "cancer" in medical history
- Previous treatment description cannot include "brain surgery"

### Trial Rules in Database
```sql
-- Text-based Inclusion Rules
INSERT INTO trial_rules (trial_id, question_id, operator, value, rule_type) VALUES
('neuro-trial-uuid', 'symptoms-text-uuid', 'contains', 'headaches', 'inclusion'),
('neuro-trial-uuid', 'medical-history-uuid', 'in', 'migraine,tension headache,cluster headache', 'inclusion'),
('neuro-trial-uuid', 'medications-text-uuid', 'not_contains', 'opioids', 'inclusion'),
('neuro-trial-uuid', 'age-question-uuid', 'greater_equal', '18', 'inclusion'),
('neuro-trial-uuid', 'age-question-uuid', 'less_equal', '70', 'inclusion');

-- Text-based Exclusion Rules  
INSERT INTO trial_rules (trial_id, question_id, operator, value, rule_type) VALUES
('neuro-trial-uuid', 'medical-history-uuid', 'not_contains', 'cancer', 'exclusion'),
('neuro-trial-uuid', 'previous-treatment-uuid', 'not_contains', 'brain surgery', 'exclusion');
```

### Patient C - MATCHES ✅
**Patient Responses:**
- Age: 35
- Symptoms: "I experience severe headaches, nausea, and sensitivity to light"
- Medical history: "Diagnosed with migraine disorder in 2020, also have high blood pressure"
- Current medications: "Sumatriptan for migraines, Lisinopril for blood pressure"
- Previous treatments: "Physical therapy, acupuncture, dietary changes"

**Evaluation:**
```python
# Text-based Rule Evaluation with Normalization

# Inclusion Rules
symptoms_contains_headaches = evaluate_text_rule(
    response="I experience severe headaches, nausea, and sensitivity to light",
    operator="contains",
    value="headaches"
)
# Normalized: "headaches" in "i experience severe headaches, nausea, and sensitivity to light"
# Result: True ✅

medical_history_matches = evaluate_text_rule(
    response="Diagnosed with migraine disorder in 2020, also have high blood pressure", 
    operator="in",
    value="migraine,tension headache,cluster headache"
)
# Check if full response matches any value: 
# "diagnosed with migraine disorder in 2020, also have high blood pressure" in ["migraine", "tension headache", "cluster headache"]
# Result: False ❌ (full response doesn't exactly match any single value)

# Better rule approach - use contains for partial matching:
medical_history_contains_migraine = evaluate_text_rule(
    response="Diagnosed with migraine disorder in 2020, also have high blood pressure",
    operator="contains", 
    value="migraine"
)
# Result: True ✅

medications_no_opioids = evaluate_text_rule(
    response="Sumatriptan for migraines, Lisinopril for blood pressure",
    operator="not_contains",
    value="opioids"
)
# Result: True ✅ (opioids not mentioned)

age_checks = [
    35 >= 18,  # True ✅
    35 <= 70   # True ✅
]

# Exclusion Rules
no_cancer_history = evaluate_text_rule(
    response="Diagnosed with migraine disorder in 2020, also have high blood pressure",
    operator="not_contains", 
    value="cancer"
)
# Result: True ✅ (cancer not mentioned - good for exclusion rule)

no_brain_surgery = evaluate_text_rule(
    response="Physical therapy, acupuncture, dietary changes",
    operator="not_contains",
    value="brain surgery"
)
# Result: True ✅ (brain surgery not mentioned - good for exclusion rule)

# Final Result: ALL inclusion rules pass AND NO exclusion rules triggered
MATCH SCORE: 6/6 rules = 100%
```

### Patient D - NO MATCH ❌ (Text Issues)
**Patient Responses:**
- Age: 42
- Symptoms: "I have chronic migraines and dizzy spells"
- Medical history: "Family history of brain cancer, currently managing migraine condition"
- Current medications: "Morphine for pain management, Topiramate for prevention"
- Previous treatments: "Tried various medications, considering brain surgery consultation"

**Evaluation:**
```python
# Text-based Rule Evaluation

# Inclusion Rules
symptoms_contains_headaches = evaluate_text_rule(
    response="I have chronic migraines and dizzy spells",
    operator="contains",
    value="headaches"
)
# Result: False ❌ ("headaches" not in "i have chronic migraines and dizzy spells")

medical_history_contains_migraine = evaluate_text_rule(
    response="Family history of brain cancer, currently managing migraine condition",
    operator="contains",
    value="migraine"
)
# Result: True ✅

medications_no_opioids = evaluate_text_rule(
    response="Morphine for pain management, Topiramate for prevention",
    operator="not_contains",
    value="opioids"
)
# Result: True ✅ (technically "opioids" not mentioned, but "morphine" is an opioid)
# NOTE: This shows the limitation of simple text matching for medical terms

age_checks = [
    42 >= 18,  # True ✅
    42 <= 70   # True ✅
]

# Exclusion Rules
no_cancer_history = evaluate_text_rule(
    response="Family history of brain cancer, currently managing migraine condition",
    operator="not_contains",
    value="cancer"
)
# Result: False ❌ ("cancer" found in text - EXCLUSION TRIGGERED!)

no_brain_surgery = evaluate_text_rule(
    response="Tried various medications, considering brain surgery consultation",
    operator="not_contains", 
    value="brain surgery"
)
# Result: False ❌ ("brain surgery" found in text - EXCLUSION TRIGGERED!)

# Final Result: Failed inclusion rule AND triggered exclusion rules
NO MATCH - Multiple disqualifications
```

### Text Matching Edge Cases

**Case 1: Synonym Recognition**
```python
# Patient says "headache" but rule looks for "headaches"
Patient Response: "I get a bad headache every morning"
Rule: operator="contains", value="headaches"  
Result: ❌ NO MATCH

# Solution: Use multiple variations in rules
Rule: operator="in", value="headache,headaches,head pain,cephalgia"
```

**Case 2: Medical Abbreviations**
```python
# Patient uses medical abbreviation
Patient Response: "Diagnosed with T2DM in 2019"
Rule: operator="contains", value="diabetes"
Result: ❌ NO MATCH

# Solution: Include common abbreviations
Rule: operator="in", value="diabetes,t2dm,type 2 diabetes,dm2,diabetic"
```

**Case 3: Negation Handling**
```python
# Patient mentions condition in negative context
Patient Response: "No history of heart disease or diabetes"  
Rule: operator="contains", value="diabetes"
Result: ✅ MATCH (but incorrect - patient said NO diabetes)

# Solution: Use more specific rules or structured questions
Better Question Type: single-choice with "Yes/No" options
```

**Case 4: Empty Response Handling**
```python
# Patient skipped text question
Patient Response: "" or "   " or None
Rule: operator="contains", value="headaches"
Result: ❌ NO MATCH (empty responses fail all content checks)

# Check for required vs optional questions
Rule: operator="is_not_null", value="", rule_type="inclusion"  # Require non-empty response
```

### Implementation Code Example

```python
def evaluate_text_rule(response: str, operator: str, value: str) -> bool:
    """Enhanced text rule evaluation with comprehensive handling"""
    
    # Handle empty/null responses
    if not response or not response.strip():
        if operator == 'is_null':
            return True
        elif operator == 'is_not_null': 
            return False
        else:
            return False  # Empty responses fail content checks
    
    # Normalize for case-insensitive comparison
    response_clean = response.strip().lower()
    value_clean = value.strip().lower()
    
    if operator == 'contains':
        return value_clean in response_clean
    elif operator == 'not_contains':
        return value_clean not in response_clean
    elif operator == 'equals':
        return response_clean == value_clean
    elif operator == 'not_equals':
        return response_clean != value_clean
    elif operator == 'in':
        # Check if response exactly matches any of the comma-separated values
        values = [v.strip().lower() for v in value.split(',')]
        return response_clean in values
    elif operator == 'not_in':
        values = [v.strip().lower() for v in value.split(',')]
        return response_clean not in values
    else:
        logger.warning(f"Unsupported text operator: {operator}")
        return False
```

### Best Practices for Text Questions

1. **Use `contains` for symptom descriptions**: Look for keywords in longer text
2. **Use `in` for controlled vocabularies**: When response should match specific terms
3. **Include synonyms and abbreviations**: Account for different ways patients express conditions
4. **Consider negation**: "No diabetes" vs "diabetes" - use structured questions when possible
5. **Handle empty responses**: Decide if missing text should disqualify or be neutral
6. **Log text evaluations**: Essential for debugging and improving rules

This example demonstrates the complexity and power of text-based matching in clinical trial scenarios.

## Performance Considerations

### Bulk Processing Example
```python
# For processing large numbers of consented patients
def process_consent_backlog(self):
    """Process all patients who have signed consent but haven't been matched recently"""
    
    # Get patients with recent consent but no recent matches
    patients_to_process = db.query(Patient.id).join(ConsentRequest).filter(
        ConsentRequest.status.in_(['signed', 'completed']),
        ConsentRequest.signed_at > datetime.utcnow() - timedelta(days=7),
        ~Patient.id.in_(
            db.query(Match.patient_id).filter(
                Match.created_at > datetime.utcnow() - timedelta(days=1)
            )
        )
    ).limit(100).all()  # Process in batches
    
    for patient_id_tuple in patients_to_process:
        patient_id = patient_id_tuple[0]
        try:
            matches = self.trigger_matching_for_patient(db, patient_id)
            logger.info(f"Processed patient {patient_id}: {len(matches)} matches")
        except Exception as e:
            logger.error(f"Failed to process patient {patient_id}: {str(e)}")
            continue
```

This comprehensive example shows how the matching engine handles real-world scenarios with proper error handling, performance optimization, and complete integration with the existing consent workflow. 