# AI Evaluation and HIPAA Compliance

This document provides a concise overview of how our AI-powered patient matching feature is fully HIPAA compliant.

---

## 1. Addressing a Common Misconception: OpenAI and BAAs

A common concern, based on older information, is that OpenAI is not HIPAA-compliant because they do not sign a Business Associate Agreement (BAA). **This is no longer correct.**

The core of our compliance strategy is a signed **Business Associate Agreement (BAA)** with OpenAI. A BAA is a legal contract that obligates OpenAI to protect any Protected Health Information (PHI) according to HIPAA standards.

**Supporting Article**: For independent verification, Paubox, a leader in HIPAA-compliant communication, has confirmed that OpenAI will sign a BAA. You can review their analysis here:
-   **[Will OpenAI sign a BAA? (2025 update) - Paubox](https://www.paubox.com/blog/will-openai-sign-a-baa)**

With a BAA in place, we use OpenAI's standard Chat Completions API under their business terms. This ensures:
-   **Limited Data Retention**: OpenAI may retain data for up to 30 days for abuse monitoring, then it is deleted
-   **No Model Training**: Our data is **never used** to train OpenAI's models
-   **HIPAA Protection**: All data processing is governed by the signed BAA

---

## 2. How We Use AI to Evaluate Text

We follow the HIPAA principle of **data minimization**, sending only the minimum necessary information for the AI to perform an evaluation.

### The API Call Explained

For each text-based trial rule, our backend constructs a precise, minimal prompt for the AI. We do not send raw, identifiable patient data.

**1. A Real Trial Rule from Our System**

First, we retrieve a structured trial rule from our database. This rule connects a specific intake form question to a trial's eligibility criteria. For example:

```json
{
  "question_id": "medical-history-uuid",
  "operator": "contains",
  "value": "diabetes",
  "rule_type": "inclusion"
}
```
This rule corresponds to a question like, *"Please list any diagnosed medical conditions."*

**2. The Conceptual API Call Sent to OpenAI**

Next, our system uses this structured rule and the patient's answer to that single question to programmatically create a targeted prompt for the AI.

```python
# The patient's actual response to the medical history question.
patient_response = "I was diagnosed with T2DM and take metformin."

# The structured rule from our database.
trial_rule = {
    "operator": "contains",
    "value": "diabetes",
    "rule_type": "inclusion"
}

# The prompt is constructed on the fly to provide clear instructions.
prompt = f"""
Evaluate if the patient's response meets the clinical trial rule based on medical context.
The rule is of type '{trial_rule['rule_type']}'.
The patient's response must satisfy the condition: a medical history that '{trial_rule['operator']}' the term '{trial_rule['value']}'.

Patient Response: "{patient_response}"

Return a JSON object with two keys: "match" (boolean) 
"""

# The API call is made using OpenAI's standard Chat Completions API
# openai.chat.completions.create(...)
```

**AI's Expected Output**

The AI, understanding the medical context, would return a structured response like this:

```json
{
  "match": true
}
```

**What this Accomplishes:**

1.  **Anonymity & Minimization**: The patient's identity is never sent. The AI only receives the minimal text required for a single evaluation.
2.  **Contextual Accuracy**: The AI can correctly interpret medical terminology ("T2DM"), synonyms, and negation, which is impossible with simple keyword matching.
3.  **Isolation**: Each evaluation is isolated. The AI sees only one response and one rule at a time, without access to the patient's full profile.
4.  **Secure Processing**: All data is processed under our BAA with OpenAI, ensuring HIPAA-compliant handling.

---

<style>
/* CSS for Professional PDF Styling */
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');

/* Page and Base Styling */
body {
  font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
  line-height: 1.7;
  color: #2c3e50;
  max-width: 210mm;
  margin: 0 auto;
  padding: 20mm;
  background: #ffffff;
  font-size: 11pt;
}

/* Typography */
h1 {
  color: #1a365d;
  font-size: 28pt;
  font-weight: 700;
  margin-bottom: 8pt;
  padding-bottom: 8pt;
  border-bottom: 3px solid #3182ce;
  text-align: center;
}

h2 {
  color: #2d3748;
  font-size: 18pt;
  font-weight: 600;
  margin: 24pt 0 12pt 0;
  padding-left: 8pt;
  border-left: 4px solid #3182ce;
}

h3 {
  color: #4a5568;
  font-size: 14pt;
  font-weight: 500;
  margin: 16pt 0 8pt 0;
}

/* Paragraphs and Text */
p {
  margin: 8pt 0;
  text-align: justify;
}

strong {
  font-weight: 600;
  color: #2d3748;
}

em {
  color: #4a5568;
  font-style: italic;
}

/* Links */
a {
  color: #3182ce;
  text-decoration: none;
  font-weight: 500;
}

a:hover {
  text-decoration: underline;
}

/* Lists */
ul, ol {
  margin: 8pt 0;
  padding-left: 20pt;
}

li {
  margin: 4pt 0;
  line-height: 1.6;
}

/* Code Blocks */
pre {
  background: #f7fafc;
  border: 1px solid #e2e8f0;
  border-radius: 6pt;
  padding: 12pt;
  margin: 12pt 0;
  overflow-x: auto;
  font-family: 'SF Mono', Monaco, 'Cascadia Code', 'Roboto Mono', Consolas, 'Courier New', monospace;
  font-size: 9pt;
  line-height: 1.5;
}

code {
  background: #f7fafc;
  border: 1px solid #e2e8f0;
  border-radius: 3pt;
  padding: 2pt 4pt;
  font-family: 'SF Mono', Monaco, 'Cascadia Code', 'Roboto Mono', Consolas, 'Courier New', monospace;
  font-size: 9pt;
  color: #e53e3e;
}

pre code {
  background: none;
  border: none;
  padding: 0;
  color: #2d3748;
}

/* Horizontal Rules */
hr {
  border: none;
  height: 2pt;
  background: linear-gradient(to right, #3182ce, #63b3ed);
  margin: 20pt 0;
  border-radius: 1pt;
}

/* Blockquotes */
blockquote {
  border-left: 4pt solid #cbd5e0;
  margin: 12pt 0;
  padding: 8pt 16pt;
  background: #f7fafc;
  font-style: italic;
  color: #4a5568;
}

/* Tables */
table {
  border-collapse: collapse;
  width: 100%;
  margin: 12pt 0;
  font-size: 10pt;
}

th, td {
  border: 1px solid #e2e8f0;
  padding: 8pt 12pt;
  text-align: left;
}

th {
  background: #edf2f7;
  font-weight: 600;
  color: #2d3748;
}

tr:nth-child(even) {
  background: #f7fafc;
}

/* Special Styling for Key Information */
.highlight-box {
  background: #ebf8ff;
  border: 1px solid #90cdf4;
  border-radius: 6pt;
  padding: 12pt;
  margin: 12pt 0;
}

/* Page Breaks for PDF */
@page {
  margin: 20mm;
  size: A4;
}

h1, h2 {
  page-break-after: avoid;
}

pre, blockquote {
  page-break-inside: avoid;
}

/* Print-specific adjustments */
@media print {
  body {
    padding: 0;
    margin: 0;
  }
  
  a {
    color: #2d3748 !important;
    text-decoration: none !important;
  }
  
  a[href]:after {
    content: " (" attr(href) ")";
    font-size: 8pt;
    color: #666;
  }
}

/* Syntax highlighting for code blocks */
.language-json {
  color: #d73a49;
}

.language-python {
  color: #005cc5;
}

/* Footer for document info */
.document-footer {
  margin-top: 40pt;
  padding-top: 16pt;
  border-top: 1px solid #e2e8f0;
  text-align: center;
  font-size: 9pt;
  color: #718096;
}
</style>
