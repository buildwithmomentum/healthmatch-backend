-- PostgreSQL Schema for Sylva Health Form Management System
-- Run this script in your PostgreSQL database to create all necessary tables

-- Enable UUID extension if not already enabled
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Create UserRole enum type for consistent role validation
-- This enum matches the UserRole enum defined in app/features/auth/schema.py
-- providing data integrity at both the database and application levels
DO $$ BEGIN
    CREATE TYPE userrole AS ENUM ('USER', 'ADMIN', 'SPONSOR');
EXCEPTION
    WHEN duplicate_object THEN null;
END $$;

-- Create Users table (for authentication)
CREATE TABLE IF NOT EXISTS users (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    first_name VARCHAR NOT NULL,
    last_name VARCHAR NOT NULL,
    email VARCHAR UNIQUE NOT NULL,
    password_hash VARCHAR NOT NULL,
    role userrole NOT NULL DEFAULT 'USER',  -- Uses enum: USER, ADMIN, SPONSOR
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    is_user_confirmed BOOLEAN NOT NULL DEFAULT FALSE,
    user_data JSONB DEFAULT '{}',
    last_password_reset_token_hash VARCHAR,
    last_password_reset_at TIMESTAMPTZ,
    twofa_enabled BOOLEAN NOT NULL DEFAULT FALSE,
    twofa_secret VARCHAR,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
    
    -- Note: No CHECK constraint needed - enum type provides built-in validation
);

-- Create Forms table
CREATE TABLE IF NOT EXISTS forms (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name VARCHAR NOT NULL,
    description TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Create Form Versions table
CREATE TABLE IF NOT EXISTS form_versions (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    form_id UUID NOT NULL REFERENCES forms(id) ON DELETE CASCADE,
    version_number INTEGER NOT NULL,
    form_version VARCHAR,  -- e.g., "sylva_intake_v1"
    status VARCHAR NOT NULL DEFAULT 'draft',  -- draft, active, archived
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    
    -- Ensure unique version numbers per form
    CONSTRAINT unique_form_version_number UNIQUE (form_id, version_number),
    
    -- Validate status values
    CONSTRAINT valid_status CHECK (status IN ('draft', 'active', 'archived'))
);

-- Create Questions table
CREATE TABLE IF NOT EXISTS questions (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    question_type VARCHAR NOT NULL,  -- text, single-choice, multi-choice, number, date, etc.
    text TEXT NOT NULL,
    options JSONB,  -- For choice-based questions
    hints TEXT,  -- Section headers, validation messages, help text
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    
    -- Validate question types
    CONSTRAINT valid_question_type CHECK (question_type IN (
        'text', 'single-choice', 'multi-choice', 'number', 'date', 
        'email', 'phone', 'boolean', 'textarea', 'radio', 'checkbox'
    ))
);

-- Create Form Questions junction table
CREATE TABLE IF NOT EXISTS form_questions (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    form_version_id UUID NOT NULL REFERENCES form_versions(id) ON DELETE CASCADE,
    question_id UUID NOT NULL REFERENCES questions(id) ON DELETE CASCADE,
    display_order INTEGER NOT NULL,
    is_required BOOLEAN NOT NULL DEFAULT TRUE,
    conditional_logic JSONB,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    
    -- Ensure unique display order per form version
    CONSTRAINT unique_form_question_order UNIQUE (form_version_id, display_order),
    
    -- Ensure a question can't be added twice to the same form version
    CONSTRAINT unique_form_question UNIQUE (form_version_id, question_id)
);

-- Create Patients table (for patient data collection)
CREATE TABLE IF NOT EXISTS patients (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    encrypted_phi TEXT NOT NULL,  -- Stores encrypted JSON with email, full_name, phone_number, age
    email_hash VARCHAR(64) NOT NULL UNIQUE,  -- SHA-256 hash of lowercase email for efficient lookups
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Create Patient Responses table (for storing individual encrypted answers)
CREATE TABLE IF NOT EXISTS patient_responses (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    patient_id UUID NOT NULL REFERENCES patients(id) ON DELETE CASCADE,
    question_id UUID NOT NULL REFERENCES questions(id) ON DELETE CASCADE,
    form_version_id UUID NOT NULL REFERENCES form_versions(id) ON DELETE CASCADE,
    encrypted_answer BYTEA NOT NULL,  -- All answers encrypted as binary data
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    
    -- Ensure a patient can't answer the same question twice in the same form version
    CONSTRAINT unique_patient_question_response UNIQUE (patient_id, question_id, form_version_id)
);

-- Create Trials table
CREATE TABLE IF NOT EXISTS trials (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name VARCHAR NOT NULL,
    description TEXT,
    sponsor_id UUID REFERENCES users(id) ON DELETE SET NULL,  -- Links trial to sponsor user
    status VARCHAR NOT NULL DEFAULT 'active',  -- active, paused, completed, cancelled
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    
    -- Validate status values
    CONSTRAINT valid_trial_status CHECK (status IN ('active', 'paused', 'completed', 'cancelled'))
);

-- Create Trial Rules table (for inclusion/exclusion criteria)
CREATE TABLE IF NOT EXISTS trial_rules (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    trial_id UUID NOT NULL REFERENCES trials(id) ON DELETE CASCADE,
    question_id UUID NOT NULL REFERENCES questions(id) ON DELETE CASCADE,
    operator VARCHAR NOT NULL,  -- equals, not_equals, greater_than, less_than, contains, in, not_in
    value TEXT NOT NULL,  -- The value to compare against (stored as text, parsed based on question type)
    rule_type VARCHAR NOT NULL DEFAULT 'inclusion',  -- inclusion, exclusion
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    
    -- Validate operator values
    CONSTRAINT valid_operator CHECK (operator IN (
        'equals', 'not_equals', 'greater_than', 'less_than', 
        'greater_equal', 'less_equal', 'contains', 'not_contains',
        'in', 'not_in', 'is_null', 'is_not_null'
    )),
    
    -- Validate rule type
    CONSTRAINT valid_rule_type CHECK (rule_type IN ('inclusion', 'exclusion'))
);

-- Create Matches table (for patient-trial matching results)
CREATE TABLE IF NOT EXISTS matches (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    patient_id UUID NOT NULL REFERENCES patients(id) ON DELETE CASCADE,
    trial_id UUID NOT NULL REFERENCES trials(id) ON DELETE CASCADE,
    
    -- Matching scores
    match_score DECIMAL(5,2),  -- Overall match score (0.00-100.00)
    inclusion_score DECIMAL(5,2),  -- Inclusion criteria score (0.00-100.00)
    exclusion_score DECIMAL(5,2),  -- Exclusion criteria score (0.00-100.00)
    
    -- Match status
    status VARCHAR NOT NULL DEFAULT 'pending',  -- pending, approved, rejected, contacted
    
    -- Matching details
    matching_details JSONB DEFAULT '{}',  -- Stores detailed rule evaluation results
    matched_rules_count INTEGER DEFAULT 0,  -- Number of rules that matched
    total_rules_count INTEGER DEFAULT 0,  -- Total number of rules evaluated
    
    -- AI evaluation placeholder for future text matching
    ai_evaluation JSONB,  -- For future AI text evaluation results
    confidence_score DECIMAL(3,2),  -- AI confidence (0.00-1.00)
    
    -- Metadata
    evaluated_at TIMESTAMPTZ,  -- When matching was performed
    reviewed_at TIMESTAMPTZ,  -- When match was manually reviewed
    reviewed_by UUID REFERENCES users(id),  -- Who reviewed the match
    review_notes TEXT,  -- Manual review notes
    
    -- Timestamps
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    
    -- Ensure a patient can only be matched to a trial once
    CONSTRAINT unique_patient_trial_match UNIQUE (patient_id, trial_id),
    
    -- Validate status values
    CONSTRAINT valid_match_status CHECK (status IN ('pending', 'approved', 'rejected', 'contacted'))
);

-- Create Consent Templates table (for Dropbox Sign integration)
CREATE TABLE IF NOT EXISTS consent_templates (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name VARCHAR NOT NULL,
    dropbox_template_id VARCHAR UNIQUE NOT NULL,
    merge_fields JSONB DEFAULT '{}',
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Create Consent Requests table (for tracking Dropbox Sign envelopes)
CREATE TABLE IF NOT EXISTS consent_requests (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    patient_id UUID NOT NULL REFERENCES patients(id) ON DELETE CASCADE,
    template_id UUID NOT NULL REFERENCES consent_templates(id),
    envelope_id VARCHAR UNIQUE,
    status VARCHAR DEFAULT 'preparing',
    sent_at TIMESTAMPTZ,
    signed_at TIMESTAMPTZ,
    completed_at TIMESTAMPTZ,
    dropbox_sign_url VARCHAR,
    final_document_url VARCHAR,
    error_message TEXT,
    request_metadata JSONB DEFAULT '{}',
    created_at TIMESTAMPTZ DEFAULT NOW(),
    
    -- Validate status values for consent process
    CONSTRAINT valid_consent_status CHECK (status IN (
        'preparing', 'sent', 'viewed', 'signed', 'completed', 'declined', 'error'
    ))
);

-- Create indexes for better performance
CREATE INDEX IF NOT EXISTS idx_users_email ON users(email);
CREATE INDEX IF NOT EXISTS idx_users_role ON users(role);
CREATE INDEX IF NOT EXISTS idx_users_is_active ON users(is_active);
CREATE INDEX IF NOT EXISTS idx_users_is_confirmed ON users(is_user_confirmed);
CREATE INDEX IF NOT EXISTS idx_users_created_at ON users(created_at);

CREATE INDEX IF NOT EXISTS idx_forms_name ON forms(name);
CREATE INDEX IF NOT EXISTS idx_forms_created_at ON forms(created_at);

CREATE INDEX IF NOT EXISTS idx_form_versions_form_id ON form_versions(form_id);
CREATE INDEX IF NOT EXISTS idx_form_versions_status ON form_versions(status);
CREATE INDEX IF NOT EXISTS idx_form_versions_form_version ON form_versions(form_version);
CREATE INDEX IF NOT EXISTS idx_form_versions_created_at ON form_versions(created_at);

CREATE INDEX IF NOT EXISTS idx_questions_type ON questions(question_type);
CREATE INDEX IF NOT EXISTS idx_questions_created_at ON questions(created_at);

CREATE INDEX IF NOT EXISTS idx_form_questions_form_version ON form_questions(form_version_id);
CREATE INDEX IF NOT EXISTS idx_form_questions_question ON form_questions(question_id);
CREATE INDEX IF NOT EXISTS idx_form_questions_order ON form_questions(form_version_id, display_order);
CREATE INDEX IF NOT EXISTS idx_form_questions_required ON form_questions(is_required);

CREATE INDEX IF NOT EXISTS idx_patients_created_at ON patients(created_at);
CREATE UNIQUE INDEX IF NOT EXISTS idx_patients_email_hash ON patients(email_hash);

CREATE INDEX IF NOT EXISTS idx_patient_responses_patient ON patient_responses(patient_id);
CREATE INDEX IF NOT EXISTS idx_patient_responses_question ON patient_responses(question_id);
CREATE INDEX IF NOT EXISTS idx_patient_responses_form_version ON patient_responses(form_version_id);
CREATE INDEX IF NOT EXISTS idx_patient_responses_created_at ON patient_responses(created_at);
CREATE INDEX IF NOT EXISTS idx_patient_responses_patient_form ON patient_responses(patient_id, form_version_id);

CREATE INDEX IF NOT EXISTS idx_trials_name ON trials(name);
CREATE INDEX IF NOT EXISTS idx_trials_sponsor_id ON trials(sponsor_id);
CREATE INDEX IF NOT EXISTS idx_trials_status ON trials(status);
CREATE INDEX IF NOT EXISTS idx_trials_created_at ON trials(created_at);

CREATE INDEX IF NOT EXISTS idx_trial_rules_trial_id ON trial_rules(trial_id);
CREATE INDEX IF NOT EXISTS idx_trial_rules_question_id ON trial_rules(question_id);
CREATE INDEX IF NOT EXISTS idx_trial_rules_operator ON trial_rules(operator);
CREATE INDEX IF NOT EXISTS idx_trial_rules_rule_type ON trial_rules(rule_type);
CREATE INDEX IF NOT EXISTS idx_trial_rules_trial_question ON trial_rules(trial_id, question_id);

CREATE INDEX IF NOT EXISTS idx_matches_patient_id ON matches(patient_id);
CREATE INDEX IF NOT EXISTS idx_matches_trial_id ON matches(trial_id);
CREATE INDEX IF NOT EXISTS idx_matches_status ON matches(status);
CREATE INDEX IF NOT EXISTS idx_matches_created_at ON matches(created_at);
CREATE INDEX IF NOT EXISTS idx_matches_patient_trial ON matches(patient_id, trial_id);

CREATE INDEX IF NOT EXISTS idx_consent_templates_name ON consent_templates(name);
CREATE INDEX IF NOT EXISTS idx_consent_templates_dropbox_id ON consent_templates(dropbox_template_id);
CREATE INDEX IF NOT EXISTS idx_consent_templates_is_active ON consent_templates(is_active);
CREATE INDEX IF NOT EXISTS idx_consent_templates_created_at ON consent_templates(created_at);

CREATE INDEX IF NOT EXISTS idx_consent_requests_patient_id ON consent_requests(patient_id);
CREATE INDEX IF NOT EXISTS idx_consent_requests_template_id ON consent_requests(template_id);
CREATE INDEX IF NOT EXISTS idx_consent_requests_envelope_id ON consent_requests(envelope_id);
CREATE INDEX IF NOT EXISTS idx_consent_requests_status ON consent_requests(status);
CREATE INDEX IF NOT EXISTS idx_consent_requests_sent_at ON consent_requests(sent_at);
CREATE INDEX IF NOT EXISTS idx_consent_requests_signed_at ON consent_requests(signed_at);
CREATE INDEX IF NOT EXISTS idx_consent_requests_completed_at ON consent_requests(completed_at);
CREATE INDEX IF NOT EXISTS idx_consent_requests_created_at ON consent_requests(created_at);
-- GIN index for JSONB queries on request_metadata (optimizes contains operations)
CREATE INDEX IF NOT EXISTS idx_consent_requests_request_metadata ON consent_requests USING GIN (request_metadata);

-- Create function to update updated_at timestamp
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ language 'plpgsql';

-- Create triggers to automatically update updated_at columns
CREATE TRIGGER update_forms_updated_at BEFORE UPDATE ON forms
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_form_versions_updated_at BEFORE UPDATE ON form_versions
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_questions_updated_at BEFORE UPDATE ON questions
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_patients_updated_at BEFORE UPDATE ON patients
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_trials_updated_at BEFORE UPDATE ON trials
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_matches_updated_at BEFORE UPDATE ON matches
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- Create Audit Log table (for comprehensive system auditing)
CREATE TABLE IF NOT EXISTS audit_log (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID REFERENCES users(id) ON DELETE SET NULL,  -- Nullable for system events
    event_type VARCHAR NOT NULL,  -- LOGIN, LOGOUT, CREATE, UPDATE, DELETE, ACCESS, etc.
    resource_type VARCHAR,  -- form, question, patient, trial, user, etc.
    resource_id UUID,  -- ID of the affected resource
    action VARCHAR NOT NULL,  -- Detailed action description
    event_data JSONB,  -- Additional context and details
    ip_address INET,  -- Source IP address
    user_agent TEXT,  -- Browser/client information
    request_id VARCHAR,  -- Request tracking ID
    session_id VARCHAR,  -- User session ID
    outcome VARCHAR NOT NULL DEFAULT 'SUCCESS',  -- SUCCESS, FAILURE, ERROR
    error_message TEXT,  -- Error details if outcome is not SUCCESS
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    
    -- Validate outcome values
    CONSTRAINT valid_audit_outcome CHECK (outcome IN ('SUCCESS', 'FAILURE', 'ERROR'))
);

-- Create indexes for audit log performance
CREATE INDEX IF NOT EXISTS idx_audit_log_user_id ON audit_log(user_id);
CREATE INDEX IF NOT EXISTS idx_audit_log_event_type ON audit_log(event_type);
CREATE INDEX IF NOT EXISTS idx_audit_log_resource_type ON audit_log(resource_type);
CREATE INDEX IF NOT EXISTS idx_audit_log_resource_id ON audit_log(resource_id);
CREATE INDEX IF NOT EXISTS idx_audit_log_outcome ON audit_log(outcome);
CREATE INDEX IF NOT EXISTS idx_audit_log_created_at ON audit_log(created_at);
CREATE INDEX IF NOT EXISTS idx_audit_log_ip_address ON audit_log(ip_address);
CREATE INDEX IF NOT EXISTS idx_audit_log_session_id ON audit_log(session_id);

-- Schema creation complete
DO $$
BEGIN
    RAISE NOTICE 'Schema created successfully!';
    RAISE NOTICE 'Tables created: users, forms, form_versions, questions, form_questions, patients, patient_responses, trials, trial_rules, matches, consent_templates, consent_requests, audit_log';
    RAISE NOTICE 'UserRole enum type created: provides database-level validation for user roles (USER, ADMIN, SPONSOR)';
    RAISE NOTICE 'Patient data collection ready: encrypted PHI storage + individual encrypted responses';
    RAISE NOTICE 'Trial management ready: trials with sponsor ownership, rule-based matching, and patient-trial matches';
    RAISE NOTICE 'Consent management ready: Dropbox Sign integration with template management and envelope tracking';
    RAISE NOTICE 'Audit logging ready: comprehensive system activity tracking with user attribution and detailed context';
    RAISE NOTICE 'Role-based access: Sponsors can only manage their own trials, Admins have full access';
    RAISE NOTICE 'All necessary indexes, constraints, and enum types have been applied.';
    RAISE NOTICE 'Ready to use with your Sylva Health Form Management System.';
    RAISE NOTICE 'Use your populate scripts to add data as needed.';
END $$; 