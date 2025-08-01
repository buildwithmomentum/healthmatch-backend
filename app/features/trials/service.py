from sqlalchemy.orm import Session, joinedload
from sqlalchemy import func, and_
from typing import List, Optional, Dict, Any, Union
import uuid

from app.models.trial import Trial, TrialRule
from app.models.form import Question
from app.models.user import User
from app.features.trials.schema import (
    TrialCreate, TrialUpdate, TrialRuleCreate, TrialRuleUpdate,
    TrialRuleCreateRequest
)
from app.features.trials.constants import TRIAL_RULE_OPERATORS, TRIAL_RULE_TYPES
from app.features.auth.schema import UserRole

class TrialService:
    @staticmethod
    def create_trial(db: Session, trial_data: TrialCreate, current_user: User) -> Trial:
        """Create a new trial"""
        
        # Set sponsor_id based on user role and request
        sponsor_id = None
        if current_user.role == UserRole.SPONSOR:
            # Sponsors automatically create trials for themselves (ignore any sponsor_id in request)
            sponsor_id = current_user.id
        elif current_user.role == UserRole.ADMIN:
            # Admins can specify sponsor_id or leave it null
            sponsor_id = trial_data.sponsor_id
            
            # Validate sponsor exists if provided
            if sponsor_id is not None:
                sponsor = db.query(User).filter(
                    and_(User.id == sponsor_id, User.role == UserRole.SPONSOR)
                ).first()
                if not sponsor:
                    raise ValueError("Sponsor user not found or user is not a sponsor")

        trial = Trial(
            name=trial_data.name,
            description=trial_data.description,
            status=trial_data.status,
            sponsor_id=sponsor_id
        )
        
        db.add(trial)
        db.commit()
        db.refresh(trial)
        return trial

    @staticmethod
    def get_trials(db: Session, skip: int = 0, limit: int = 100, current_user: User = None) -> List[Trial]:
        """Get trials with role-based filtering"""
        query = db.query(Trial).options(joinedload(Trial.trial_rules))
        
        # Apply role-based filtering
        if current_user and current_user.role == UserRole.SPONSOR:
            query = query.filter(Trial.sponsor_id == current_user.id)
        
        return query.offset(skip).limit(limit).all()

    @staticmethod
    def get_trials_with_counts(db: Session, skip: int = 0, limit: int = 100, current_user: User = None) -> List[Dict[str, Any]]:
        """Get trials with rule counts for summary display"""
        query = db.query(
            Trial.id,
            Trial.name,
            Trial.description,
            Trial.sponsor_id,
            Trial.status,
            Trial.created_at,
            Trial.updated_at,
            func.count(TrialRule.id).label('rule_count')
        ).outerjoin(TrialRule)
        
        # Apply role-based filtering
        if current_user and current_user.role == UserRole.SPONSOR:
            query = query.filter(Trial.sponsor_id == current_user.id)
            
        trials_with_counts = query.group_by(Trial.id).offset(skip).limit(limit).all()
        
        return [
            {
                'id': trial.id,
                'name': trial.name,
                'description': trial.description,
                'sponsor_id': trial.sponsor_id,
                'status': trial.status,
                'rule_count': trial.rule_count,
                'created_at': trial.created_at,
                'updated_at': trial.updated_at
            }
            for trial in trials_with_counts
        ]

    @staticmethod
    def get_trial(db: Session, trial_id: uuid.UUID, current_user: User = None) -> Optional[Trial]:
        """Get a single trial by ID with role-based access control"""
        query = db.query(Trial).options(joinedload(Trial.trial_rules)).filter(Trial.id == trial_id)
        
        # Apply role-based filtering
        if current_user and current_user.role == UserRole.SPONSOR:
            query = query.filter(Trial.sponsor_id == current_user.id)
            
        return query.first()

    @staticmethod
    def update_trial(db: Session, trial_id: uuid.UUID, trial_data: TrialUpdate, current_user: User = None) -> Optional[Trial]:
        """Update a trial with role-based access control"""
        trial = TrialService.get_trial(db, trial_id, current_user)
        if not trial:
            return None

        # Update fields with role-based restrictions
        update_data = trial_data.model_dump(exclude_unset=True)
        
        # Handle sponsor_id updates - only admins can change sponsor assignment
        if 'sponsor_id' in update_data:
            if current_user.role != UserRole.ADMIN:
                # Sponsors cannot change sponsor assignment
                update_data.pop('sponsor_id')
            else:
                # Validate sponsor exists if provided
                if update_data['sponsor_id'] is not None:
                    sponsor = db.query(User).filter(
                        and_(User.id == update_data['sponsor_id'], User.role == UserRole.SPONSOR)
                    ).first()
                    if not sponsor:
                        raise ValueError("Sponsor user not found or user is not a sponsor")

        # Apply updates
        for field, value in update_data.items():
            setattr(trial, field, value)

        db.commit()
        db.refresh(trial)
        return trial

    @staticmethod
    def delete_trial(db: Session, trial_id: uuid.UUID, current_user: User = None) -> bool:
        """Delete a trial with role-based access control"""
        trial = TrialService.get_trial(db, trial_id, current_user)
        if not trial:
            return False

        db.delete(trial)
        db.commit()
        return True

    @staticmethod
    def delete_trial_by_object(db: Session, trial: Trial) -> bool:
        """
        Delete a trial using an already-fetched Trial object.
        
        This method eliminates redundant database queries when the trial
        object has already been fetched for access control or audit logging.
        
        Args:
            db: Database session
            trial: Already-fetched Trial object
            
        Returns:
            bool: True if deletion was successful
        """
        if not trial:
            return False

        db.delete(trial)
        db.commit()
        return True

    @staticmethod
    def can_access_trial(db: Session, trial_id: uuid.UUID, current_user: User) -> bool:
        """Check if user can access a specific trial"""
        if current_user.role == UserRole.ADMIN:
            return True
        elif current_user.role == UserRole.SPONSOR:
            trial = db.query(Trial).filter(
                and_(Trial.id == trial_id, Trial.sponsor_id == current_user.id)
            ).first()
            return trial is not None
        return False

class TrialRuleService:

    @staticmethod
    def create_rule(db: Session, trial_id: uuid.UUID, rule_data: TrialRuleCreateRequest) -> TrialRule:
        """Create a new trial rule"""
        # Validate that the question exists
        question = db.query(Question).filter(Question.id == rule_data.question_id).first()
        if not question:
            raise ValueError("Question not found")

        rule = TrialRule(
            trial_id=trial_id,
            question_id=rule_data.question_id,
            operator=rule_data.operator,
            value=rule_data.value,
            rule_type=rule_data.rule_type
        )
        
        db.add(rule)
        db.commit()
        db.refresh(rule)
        return rule

    @staticmethod
    def create_bulk_rules(db: Session, trial_id: uuid.UUID, rules_data: List[TrialRuleCreateRequest]) -> List[TrialRule]:
        """Create multiple trial rules in a single transaction"""
        if not rules_data:
            raise ValueError("No rules provided")
        
        if len(rules_data) > 50:  # Limit to prevent abuse
            raise ValueError("Cannot create more than 50 rules at once")
        
        # Validate all questions exist before creating any rules
        question_ids = [rule.question_id for rule in rules_data]
        existing_questions = db.query(Question.id).filter(Question.id.in_(question_ids)).all()
        existing_question_ids = {q.id for q in existing_questions}
        
        missing_questions = set(question_ids) - existing_question_ids
        if missing_questions:
            raise ValueError(f"Questions not found: {', '.join(str(q) for q in missing_questions)}")
        
        # Validate operators and rule types
        valid_operators = set(TRIAL_RULE_OPERATORS)
        valid_rule_types = set(TRIAL_RULE_TYPES)
        
        for i, rule_data in enumerate(rules_data):
            if rule_data.operator not in valid_operators:
                raise ValueError(f"Rule {i+1}: Invalid operator '{rule_data.operator}'")
            if rule_data.rule_type not in valid_rule_types:
                raise ValueError(f"Rule {i+1}: Invalid rule type '{rule_data.rule_type}'")
        
        # Create all rules in a transaction
        created_rules = []
        try:
            for rule_data in rules_data:
                rule = TrialRule(
                    trial_id=trial_id,
                    question_id=rule_data.question_id,
                    operator=rule_data.operator,
                    value=rule_data.value,
                    rule_type=rule_data.rule_type
                )
                db.add(rule)
                created_rules.append(rule)
            
            db.commit()
            
            # Refresh all created rules to get IDs and timestamps
            for rule in created_rules:
                db.refresh(rule)
                
            return created_rules
            
        except Exception as e:
            db.rollback()
            raise ValueError(f"Failed to create rules: {str(e)}")

    @staticmethod
    def get_rules(db: Session, trial_id: uuid.UUID) -> List[Dict[str, Any]]:
        """Get all rules for a trial with question details"""
        rules = db.query(
            TrialRule.id,
            TrialRule.trial_id,
            TrialRule.question_id,
            TrialRule.operator,
            TrialRule.value,
            TrialRule.rule_type,
            TrialRule.created_at,
            Question.text.label('question_text'),
            Question.question_type.label('question_type')
        ).join(Question).filter(TrialRule.trial_id == trial_id).all()
        
        return [
            {
                'id': rule.id,
                'trial_id': rule.trial_id,
                'question_id': rule.question_id,
                'operator': rule.operator,
                'value': rule.value,
                'rule_type': rule.rule_type,
                'created_at': rule.created_at,
                'question_text': rule.question_text,
                'question_type': rule.question_type
            }
            for rule in rules
        ]

    @staticmethod
    def get_rule(db: Session, rule_id: uuid.UUID) -> Optional[TrialRule]:
        """Get a single rule by ID"""
        return db.query(TrialRule).filter(TrialRule.id == rule_id).first()

    @staticmethod
    def update_rule(db: Session, rule_id: uuid.UUID, rule_data: TrialRuleUpdate) -> Optional[TrialRule]:
        """Update a trial rule"""
        rule = TrialRuleService.get_rule(db, rule_id)
        if not rule:
            return None

        # Update only provided fields
        for field, value in rule_data.model_dump(exclude_unset=True).items():
            setattr(rule, field, value)

        db.commit()
        db.refresh(rule)
        return rule

    @staticmethod
    def delete_rule(db: Session, rule_id: uuid.UUID) -> bool:
        """Delete a trial rule"""
        rule = TrialRuleService.get_rule(db, rule_id)
        if not rule:
            return False

        db.delete(rule)
        db.commit()
        return True

    @staticmethod
    def delete_rule_by_object(db: Session, rule: TrialRule) -> bool:
        """
        Delete a trial rule using an already-fetched TrialRule object.
        
        This method eliminates redundant database queries when the rule
        object has already been fetched for access control or audit logging.
        
        Args:
            db: Database session
            rule: Already-fetched TrialRule object
            
        Returns:
            bool: True if deletion was successful
        """
        if not rule:
            return False

        db.delete(rule)
        db.commit()
        return True

    @staticmethod
    def get_available_operators() -> List[str]:
        """Get list of available operators for trial rules"""
        return TRIAL_RULE_OPERATORS

    @staticmethod
    def get_available_rule_types() -> List[str]:
        """Get list of available rule types"""
        return TRIAL_RULE_TYPES 