#!/usr/bin/env python3
"""
Script to populate the Sylva Health Intake Form into the database.
All questions are automatically treated as PHI (Personal Health Information).
Contact information (Question 22) is split into 3 separate questions.

Usage: python scripts/populate_sylva_form.py
"""

import sys
import os
from sqlalchemy.orm import Session

# Add the parent directory to the path so we can import app modules
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.utils.database import get_db
from app.features.forms.service import FormService, FormVersionService, QuestionService
from app.features.forms.schema import FormCreate, FormVersionCreate, QuestionCreate, FormQuestionCreate

def create_sylva_questions():
    """Define all Sylva Health intake form questions with section hints"""
    questions = [
        # Question 1: Age
        {
            "question_type": "number",
            "text": "What is your age?",
            "options": {
                "min": 1,
                "max": 120,
                "placeholder": "Enter your age"
            },
            "hints": "SECTION 1: BASIC ELIGIBILITY FILTERS (shown to all users). If under 18: 'Unfortunately, you must be 18 or older to participate.'"
        },
        
        # Question 2: ZIP Code
        {
            "question_type": "text",
            "text": "What is your ZIP code?",
            "options": {
                "placeholder": "12345",
                "validation": {"pattern": "^[0-9]{5}$"}
            },
            "hints": "Used for geographic matching."
        },
        
        # Question 3: Diagnosed Conditions
        {
            "question_type": "multi-choice",
            "text": "Have you ever been diagnosed with any of the following conditions? (Select all that apply)",
            "options": {
                "choices": [
                    "Major Depressive Disorder (MDD)",
                    "Post-Traumatic Stress Disorder (PTSD)", 
                    "Generalized Anxiety Disorder (GAD)",
                    "Obsessive-Compulsive Disorder (OCD)",
                    "Bipolar II Disorder",
                    "Other (please specify)",
                    "None of the above",
                    "I'm not sure / No formal diagnosis"
                ],
                "allow_other": True
            },
            "hints": None
        },
        
        # Question 4: Disqualifying Conditions
        {
            "question_type": "multi-choice",
            "text": "Have you ever been diagnosed with or experienced any of the following conditions that may disqualify you from most studies? (Select all that apply)",
            "options": {
                "choices": [
                    "Schizophrenia or other psychotic disorders",
                    "Bipolar I Disorder", 
                    "Active suicidal thoughts or suicide attempt in past 6 months",
                    "Substance use disorder within past 6 months",
                    "None of the above"
                ]
            },
            "hints": None
        },
        
        # Question 5: Pregnancy/Breastfeeding
        {
            "question_type": "single-choice",
            "text": "Are you currently pregnant or breastfeeding?",
            "options": {
                "choices": ["Yes", "No"]
            },
            "hints": "If yes, auto disqualify."
        },
        
        # Question 6: Psychiatric Medications
        {
            "question_type": "multi-choice",
            "text": "Are you currently taking any psychiatric medications? (Select all that apply)",
            "options": {
                "choices": [
                    "SSRI (e.g., Prozac, Zoloft)",
                    "Benzodiazepine (e.g., Xanax, Klonopin)",
                    "Antipsychotic (e.g., Abilify, Seroquel)",
                    "Mood stabilizer (e.g., lithium)",
                    "ADHD stimulant (e.g., Adderall, Vyvanse)",
                    "None",
                    "Not sure"
                ]
            },
            "hints": None
        },
        
        # Question 7: Tapering Medications
        {
            "question_type": "single-choice",
            "text": "If required for participation, would you be open to tapering off these medications under medical supervision?",
            "options": {
                "choices": ["Yes", "No", "Not applicable"]
            },
            "hints": None
        },
        
        # Question 8: Treatment Count
        {
            "question_type": "single-choice",
            "text": "How many different treatments have you tried for your mental health condition(s)?",
            "options": {
                "choices": ["0", "1", "2 or more", "Unsure"]
            },
            "hints": "SECTION 2: TREATMENT HISTORY & LOGISTICS"
        },
        
        # Question 9: Treatment History
        {
            "question_type": "multi-choice",
            "text": "Have you ever undergone any of the following? (Select all that apply)",
            "options": {
                "choices": [
                    "Talk therapy",
                    "Ketamine treatment",
                    "TMS (Transcranial Magnetic Stimulation)",
                    "Psychedelic therapy (legal or underground)",
                    "None of the above"
                ]
            },
            "hints": None
        },
        
        # Question 10: In-Person Availability
        {
            "question_type": "single-choice",
            "text": "Are you available to attend multiple in-person sessions, some of which may last several hours?",
            "options": {
                "choices": ["Yes", "No", "It depends on location and schedule"]
            },
            "hints": None
        },
        
        # Question 11: Transportation
        {
            "question_type": "single-choice",
            "text": "Do you have access to reliable transportation for in-person visits?",
            "options": {
                "choices": ["Yes", "No", "Not sure"]
            },
            "hints": None
        },
        
        # Question 12: Major Life Changes
        {
            "question_type": "single-choice",
            "text": "Do you have any major life changes planned in the next 3 to 6 months (e.g., moving, travel, surgery)?",
            "options": {
                "choices": ["Yes", "No"],
                "conditional_text": {
                    "show_if": "Yes",
                    "prompt": "Please describe briefly:"
                }
            },
            "hints": "If yes: 'Please describe briefly.'"
        },
        
        # Question 13: Legal/Disability Status
        {
            "question_type": "single-choice",
            "text": "Are you currently receiving disability benefits or involved in legal proceedings related to mental health?",
            "options": {
                "choices": ["Yes", "No"]
            },
            "hints": None
        },
        
        # Question 14: Psychedelic Interest
        {
            "question_type": "single-choice",
            "text": "Which best describes your current interest in psychedelic treatment?",
            "options": {
                "choices": [
                    "Curious but cautious",
                    "Previously tried it and seeking clinical version",
                    "I've exhausted other options and feel desperate",
                    "I believe it can help me heal",
                    "I want to try something new",
                    "I'm just exploring",
                    "I'm actively seeking clinical treatment"
                ]
            },
            "hints": "SECTION 3: PSYCHOLOGICAL & READINESS FILTERS"
        },
        
        # Question 15: Emotional State
        {
            "question_type": "single-choice",
            "text": "How would you describe your current emotional state?",
            "options": {
                "choices": [
                    "Relatively stable",
                    "Frequently overwhelmed", 
                    "Currently experiencing a mental health crisis",
                    "Other (please specify)"
                ],
                "allow_other": True
            },
            "hints": None
        },
        
        # Question 16: Support System
        {
            "question_type": "single-choice",
            "text": "Do you have someone who can support you through this process (e.g., therapist, partner, close friend)?",
            "options": {
                "choices": ["Yes", "No", "Prefer not to say"]
            },
            "hints": None
        },
        
        # Question 17: Treatment Goals
        {
            "question_type": "text",
            "text": "What are your hopes or goals for participating in this treatment?",
            "options": {
                "placeholder": "Please describe your goals and hopes...",
                "multiline": True
            },
            "hints": "Short answer"
        },
        
        # Question 18: Past Psychedelic Use
        {
            "question_type": "single-choice",
            "text": "Have you used psychedelics before?",
            "options": {
                "choices": ["Yes", "No", "Prefer not to say"],
                "conditional_text": {
                    "show_if": "Yes",
                    "prompt": "Please describe briefly (e.g., substance, context):"
                }
            },
            "hints": "If yes: Please describe briefly (e.g., substance, context)"
        },
        
        # Question 19: Referral Source
        {
            "question_type": "single-choice",
            "text": "How did you hear about Sylva Health?",
            "options": {
                "choices": [
                    "Reddit",
                    "Google",
                    "Referral (friend or professional)",
                    "Instagram / TikTok",
                    "Other (please specify)"
                ],
                "allow_other": True
            },
            "hints": None
        },
        
        # Question 20: Consent
        {
            "question_type": "single-choice",
            "text": "I understand that completing this form is for screening purposes only and does not guarantee participation. I acknowledge that my responses are stored securely in compliance with HIPAA. I may request data deletion at any time.",
            "options": {
                "choices": ["I acknowledge and agree"]
            },
            "hints": "SECTION 4: CONSENT & CONTACT"
        },
        
        # Question 21: Contact Methods
        {
            "question_type": "multi-choice",
            "text": "How may we contact you? (Select all that apply)",
            "options": {
                "choices": ["Email", "Phone", "SMS"]
            },
            "hints": None
        },
        
        # Question 22a: Full Name (split from original question 22)
        {
            "question_type": "text",
            "text": "Full Name",
            "options": {
                "placeholder": "Enter your full name"
            },
            "hints": "Please provide your contact information:"
        },
        
        # Question 22b: Email (split from original question 22)
        {
            "question_type": "email",
            "text": "Email Address",
            "options": {
                "placeholder": "you@example.com",
                "validation": {"type": "email"}
            },
            "hints": None
        },
        
        # Question 22c: Phone (split from original question 22)
        {
            "question_type": "phone",
            "text": "Phone Number",
            "options": {
                "placeholder": "+1234567890",
                "format": "international"
            },
            "hints": None
        }
    ]
    
    return questions

def populate_sylva_form():
    """Main function to populate the Sylva Health intake form"""
    # Get database session
    db = next(get_db())
    
    try:
        print("🏥 Creating Sylva Health Intake Form...")
        
        # Create the form
        form_data = FormCreate(
            name="Sylva Health Intake Form",
            description="Intake form to determine eligibility and readiness for psychedelic clinical trials or therapy. All responses are confidential and stored securely in compliance with HIPAA regulations."
        )
        
        form = FormService.create_form(db, form_data)
        print(f"✅ Created form: {form.name} (ID: {form.id})")
        
        # Create all questions
        questions_data = create_sylva_questions()
        created_questions = []
        
        print(f"📝 Creating {len(questions_data)} questions...")
        
        for i, question_data in enumerate(questions_data, 1):
            question_create = QuestionCreate(**question_data)
            question = QuestionService.create_question(db, question_create)
            created_questions.append(question)
            print(f"  ✅ Question {i}: {question.text[:50]}...")
        
        # Create form version with all questions
        print("🔗 Linking questions to form version...")
        
        form_questions = []
        for i, question in enumerate(created_questions, 1):
            form_question = FormQuestionCreate(
                question_id=question.id,
                display_order=i,
                is_required=True,  # All questions required by default
                conditional_logic=None
            )
            form_questions.append(form_question)
        
        version_data = FormVersionCreate(
            version_number=1,
            form_version="sylva_intake_v1",  # Add the form version identifier
            status="active",  # Make this the active version
            questions=form_questions
        )
        
        version = FormVersionService.create_version(db, form.id, version_data)
        print(f"✅ Created form version: v{version.version_number} (ID: {version.id})")
        print(f"📋 Form Version Identifier: {version.form_version}")
        print(f"🎯 Status: {version.status}")
        
        print(f"\n🎉 Successfully created Sylva Health Intake Form!")
        print(f"📊 Form ID: {form.id}")
        print(f"📋 Version ID: {version.id}")
        print(f"📋 Form Version Identifier: {version.form_version}")
        print(f"🔢 Total Questions: {len(created_questions)}")
        print(f"🔒 All questions treated as PHI: Yes (automatic)")
        print(f"📝 Questions with hints: {len([q for q in questions_data if q.get('hints')])}")
        
        return form, version, created_questions
        
    except Exception as e:
        print(f"❌ Error creating form: {str(e)}")
        db.rollback()
        raise
    finally:
        db.close()

if __name__ == "__main__":
    print("🚀 Starting Sylva Health Intake Form population...")
    form, version, questions = populate_sylva_form()
    print("✨ Population complete!") 