import json
import logging
import hashlib
import re
import csv
import io
import tempfile
import os
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, func, desc, text, case
import uuid
from decimal import Decimal
from math import ceil
from pathlib import Path
from fastapi import HTTPException, status

from app.models.patient import Patient, PatientResponse
from app.models.trial import Trial, TrialRule
from app.models.match import Match
from app.models.form import Question
from app.models.consent import ConsentRequest, ConsentStatus
from app.utils.encryption import EncryptionService
from .evaluators import RuleEvaluator
from .schema import (
    SponsorMatchFilters, DeidentifiedPatient, DeidentifiedMatchDetails, 
    SponsorMatchListResponse, SponsorTrial, SponsorDashboardResponse,
    CandidateProfile, ExportFilters, ExportResponse
)
from app.utils.config import settings

logger = logging.getLogger(__name__)


class MatchingService:
    """Service for evaluating patients against clinical trials and creating matches"""
    
    def __init__(self):
        self.rule_evaluator = RuleEvaluator()
    
    async def trigger_matching_for_patient(
        self,
        db: Session,
        patient_id: uuid.UUID,
        trial_ids: Optional[List[uuid.UUID]] = None
    ) -> List[Match]:
        """Evaluate patient against trials (all active or specific trial_ids)."""
        try:
            # Get patient responses
            patient_responses = self._get_patient_responses(db, patient_id)
            if not patient_responses:
                logger.warning(f"No responses found for patient {patient_id}")
                return []
            
            # Get trials to evaluate
            if trial_ids:
                # Match against specific trials
                trials = db.query(Trial).filter(
                    Trial.id.in_(trial_ids),
                    Trial.status == 'active'
                ).all()
                
                if not trials:
                    logger.warning(f"No active trials found for specified trial IDs: {trial_ids}")
                    return []
                    
                logger.info(f"Matching patient {patient_id} against {len(trials)} specific trials")
            else:
                # Match against all active trials
                trials = db.query(Trial).filter(
                    Trial.status == 'active'
                ).all()
                
                if not trials:
                    logger.info("No active trials found")
                    return []
                    
                logger.info(f"Matching patient {patient_id} against {len(trials)} active trials")

            matches_created = []
            
            # Evaluate patient against each trial
            for trial in trials:
                try:
                    # Skip if match already exists
                    existing_match = db.query(Match).filter(
                        and_(
                            Match.patient_id == patient_id,
                            Match.trial_id == trial.id
                        )
                    ).first()
                    
                    if existing_match:
                        logger.info(f"Match already exists for patient {patient_id} and trial {trial.id}")
                        continue
                    
                    # Get trial rules
                    trial_rules = db.query(TrialRule).filter(
                        TrialRule.trial_id == trial.id
                    ).all()
                    
                    if not trial_rules:
                        logger.info(f"No rules defined for trial {trial.id}")
                        continue
                    
                    # Evaluate patient against trial rules (async)
                    match_result = await self._evaluate_patient_for_trial(
                        patient_responses,
                        trial_rules
                    )
                    
                    # Create match record
                    match = self._create_match_record(
                        db,
                        patient_id,
                        trial.id,
                        match_result
                    )
                    
                    db.add(match)
                    matches_created.append(match)
                    
                    logger.info(
                        f"Created match for patient {patient_id} and trial {trial.id} "
                        f"with score {match.match_score}"
                    )
                    
                except Exception as e:
                    logger.error(f"Error evaluating trial {trial.id} for patient {patient_id}: {str(e)}")
                    continue
            
            # Commit all matches
            if matches_created:
                db.commit()
                
                # Refresh match objects
                for match in matches_created:
                    db.refresh(match)
            
            logger.info(f"Created {len(matches_created)} matches for patient {patient_id}")
            return matches_created
            
        except Exception as e:
            db.rollback()
            logger.error(f"Error in matching process for patient {patient_id}: {str(e)}")
            raise
    
    def _get_patient_responses(
        self,
        db: Session,
        patient_id: uuid.UUID
    ) -> Dict[str, Dict[str, Any]]:
        """Get and decrypt patient responses."""
        responses = db.query(PatientResponse).join(Question).filter(
            PatientResponse.patient_id == patient_id
        ).all()
        
        if not responses:
            return {}
        
        decrypted_responses = {}
        
        for response in responses:
            try:
                # Decrypt answer
                decrypted_answer = EncryptionService.decrypt_data(
                    response.encrypted_answer.decode()
                )
                
                # Try to parse JSON if applicable
                try:
                    answer_value = json.loads(decrypted_answer)
                except (json.JSONDecodeError, TypeError):
                    answer_value = decrypted_answer
                
                decrypted_responses[str(response.question_id)] = {
                    'answer': answer_value,
                    'question_type': response.question.question_type,
                    'question_text': response.question.text
                }
                
            except Exception as e:
                logger.error(f"Error decrypting response {response.id}: {str(e)}")
                continue
        
        return decrypted_responses
    
    async def _evaluate_patient_for_trial(
        self,
        patient_responses: Dict[str, Dict[str, Any]],
        trial_rules: List[TrialRule]
    ) -> Dict[str, Any]:
        """Evaluate patient responses against trial rules."""
        inclusion_results = []
        exclusion_results = []
        all_evaluations = []
        
        for rule in trial_rules:
            question_id = str(rule.question_id)
            
            # Check if patient answered this question
            if question_id not in patient_responses:
                # Missing required answer
                evaluation = {
                    'matched': False,
                    'details': 'Patient did not answer this question',
                    'confidence': 1.0,
                    'rule_id': str(rule.id),
                    'question_id': question_id,
                    'rule_type': rule.rule_type,
                    'missing_answer': True
                }
            else:
                # Evaluate the rule (async)
                response_data = patient_responses[question_id]
                evaluation = await self.rule_evaluator.evaluate_rule(
                    patient_answer=response_data['answer'],
                    rule=rule,
                    question_type=response_data['question_type']
                )
                evaluation['question_text'] = response_data['question_text']
            
            all_evaluations.append(evaluation)
            
            # Separate by rule type
            if rule.rule_type == 'inclusion':
                inclusion_results.append(evaluation)
            else:  # exclusion
                exclusion_results.append(evaluation)
        
        # Calculate match status and scores
        inclusion_matched = [r for r in inclusion_results if r['matched']]
        inclusion_failed = [r for r in inclusion_results if not r['matched']]
        exclusion_matched = [r for r in exclusion_results if r['matched']]
        
        # For a successful match:
        # - ALL inclusion rules must pass
        # - NO exclusion rules should match
        all_inclusions_pass = len(inclusion_failed) == 0 and len(inclusion_results) > 0
        no_exclusions_match = len(exclusion_matched) == 0
        
        is_match = all_inclusions_pass and no_exclusions_match
        
        # Calculate scores
        inclusion_score = (
            (len(inclusion_matched) / len(inclusion_results) * 100)
            if inclusion_results else 100.0
        )
        
        exclusion_score = (
            (len(exclusion_matched) / len(exclusion_results) * 100)
            if exclusion_results else 0.0
        )
        
        # Overall match score
        if is_match:
            match_score = inclusion_score  # Full inclusion score if matched
        else:
            # Penalize based on what failed
            if not all_inclusions_pass:
                match_score = inclusion_score * 0.5  # Half credit for partial inclusion
            else:
                match_score = inclusion_score * (1 - exclusion_score / 100)  # Reduce by exclusion failures
        
        return {
            'is_match': is_match,
            'match_score': round(match_score, 2),
            'inclusion_score': round(inclusion_score, 2),
            'exclusion_score': round(exclusion_score, 2),
            'total_rules': len(trial_rules),
            'matched_rules': len(inclusion_matched),
            'inclusion_rules': {
                'total': len(inclusion_results),
                'matched': len(inclusion_matched),
                'failed': inclusion_failed
            },
            'exclusion_rules': {
                'total': len(exclusion_results),
                'matched': len(exclusion_matched),
                'passed': len(exclusion_results) - len(exclusion_matched)
            },
            'evaluations': all_evaluations,
            'failure_reasons': self._get_failure_reasons(
                inclusion_failed,
                exclusion_matched
            )
        }
    
    def _get_failure_reasons(
        self,
        inclusion_failed: List[Dict],
        exclusion_matched: List[Dict]
    ) -> List[str]:
        """Get human-readable failure reasons"""
        reasons = []
        
        for rule in inclusion_failed:
            if rule.get('missing_answer'):
                reasons.append(f"Missing required answer for: {rule.get('question_id')}")
            else:
                reasons.append(
                    f"Failed inclusion: {rule.get('details', 'Unknown reason')}"
                )
        
        for rule in exclusion_matched:
            reasons.append(
                f"Matched exclusion: {rule.get('details', 'Unknown reason')}"
            )
        
        return reasons
    
    def _create_match_record(
        self,
        db: Session,
        patient_id: uuid.UUID,
        trial_id: uuid.UUID,
        match_result: Dict[str, Any]
    ) -> Match:
        """Create a Match record from evaluation results"""
        
        # Determine status based on match result
        if match_result['is_match']:
            status = 'pending'  # Successful matches start as pending
        else:
            status = 'rejected'  # Failed matches are auto-rejected
        
        # Collect AI evaluation results from text evaluations
        ai_evaluation_data = self._collect_ai_evaluation_data(match_result['evaluations'])
        
        match = Match(
            patient_id=patient_id,
            trial_id=trial_id,
            match_score=match_result['match_score'],
            inclusion_score=match_result['inclusion_score'],
            exclusion_score=match_result['exclusion_score'],
            status=status,
            matched_rules_count=match_result['matched_rules'],
            total_rules_count=match_result['total_rules'],
            matching_details={
                'inclusion_rules': match_result['inclusion_rules'],
                'exclusion_rules': match_result['exclusion_rules'],
                'failure_reasons': match_result['failure_reasons'],
                'evaluations': match_result['evaluations']
            },
            ai_evaluation=ai_evaluation_data['ai_evaluation'],
            confidence_score=ai_evaluation_data['confidence_score'],
            evaluated_at=datetime.utcnow()
        )
        
        return match
    
    def _collect_ai_evaluation_data(self, evaluations: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Collect and aggregate AI evaluation results from text evaluations."""
        ai_evaluations = []
        ai_confidences = []
        ai_models_used = set()
        total_tokens_used = 0
        text_evaluations_count = 0
        
        for evaluation in evaluations:
            # Check if this evaluation includes AI results
            if 'ai_reasoning' in evaluation:
                text_evaluations_count += 1
                
                ai_eval_record = {
                    'rule_id': evaluation.get('rule_id'),
                    'question_id': evaluation.get('question_id'),
                    'rule_type': evaluation.get('rule_type'),
                    'operator': evaluation.get('operator'),
                    'expected_value': evaluation.get('expected_value'),
                    'matched': evaluation.get('matched'),
                    'confidence': evaluation.get('confidence'),
                    'ai_reasoning': evaluation.get('ai_reasoning'),
                    'details': evaluation.get('details')
                }
                
                # Add AI-specific fields if available
                if 'ai_model' in evaluation:
                    ai_eval_record['ai_model'] = evaluation['ai_model']
                    ai_models_used.add(evaluation['ai_model'])
                
                if 'tokens_used' in evaluation:
                    ai_eval_record['tokens_used'] = evaluation['tokens_used']
                    total_tokens_used += evaluation['tokens_used']
                
                ai_evaluations.append(ai_eval_record)
                
                # Collect confidence scores for aggregation
                if evaluation.get('confidence') is not None:
                    ai_confidences.append(float(evaluation['confidence']))
        
        # Calculate overall confidence score
        if ai_confidences:
            # Use weighted average of confidence scores
            # Higher confidence scores get more weight in the average
            weights = [conf for conf in ai_confidences]  # Use confidence as weight
            weighted_sum = sum(conf * weight for conf, weight in zip(ai_confidences, weights))
            weight_sum = sum(weights)
            overall_confidence = weighted_sum / weight_sum if weight_sum > 0 else 0.0
        else:
            overall_confidence = None
        
        # Prepare AI evaluation summary
        ai_evaluation = None
        if ai_evaluations:
            ai_evaluation = {
                'evaluations': ai_evaluations,
                'summary': {
                    'total_text_evaluations': text_evaluations_count,
                    'ai_evaluations_count': len(ai_evaluations),
                    'overall_confidence': overall_confidence,
                    'ai_models_used': list(ai_models_used),
                    'total_tokens_used': total_tokens_used,
                    'evaluation_timestamp': datetime.utcnow().isoformat()
                },
                'statistics': {
                    'confidence_scores': ai_confidences,
                    'avg_confidence': sum(ai_confidences) / len(ai_confidences) if ai_confidences else 0.0,
                    'min_confidence': min(ai_confidences) if ai_confidences else 0.0,
                    'max_confidence': max(ai_confidences) if ai_confidences else 0.0
                }
            }
        
        return {
            'ai_evaluation': ai_evaluation,
            'confidence_score': overall_confidence
        }
    
    def get_match_details(
        self,
        db: Session,
        match_id: uuid.UUID
    ) -> Optional[Dict[str, Any]]:
        """Get detailed information about a specific match"""
        
        match = db.query(Match).filter(Match.id == match_id).first()
        if not match:
            return None
        
        return {
            'id': str(match.id),
            'patient_id': str(match.patient_id),
            'trial_id': str(match.trial_id),
            'match_score': float(match.match_score) if match.match_score else None,
            'inclusion_score': float(match.inclusion_score) if match.inclusion_score else None,
            'exclusion_score': float(match.exclusion_score) if match.exclusion_score else None,
            'status': match.status,
            'matched_rules_count': match.matched_rules_count,
            'total_rules_count': match.total_rules_count,
            'matching_details': match.matching_details,
            'ai_evaluation': match.ai_evaluation,
            'confidence_score': float(match.confidence_score) if match.confidence_score else None,
            'evaluated_at': match.evaluated_at.isoformat() if match.evaluated_at else None,
            'created_at': match.created_at.isoformat()
        } 

    def get_sponsor_matches(
        self,
        db: Session,
        sponsor_id: uuid.UUID,
        filters: SponsorMatchFilters,
        page: int = 1,
        page_size: int = 10
    ) -> SponsorMatchListResponse:
        """Get de-identified matches for a sponsor with pagination and filtering."""
        try:
            # Build base query - only matches for sponsor's trials
            query = db.query(Match).join(Trial).filter(
                Trial.sponsor_id == sponsor_id,
                Trial.status == 'active'
            )
            
            # Apply filters
            if filters.trial_id:
                # Verify sponsor owns this trial
                trial = db.query(Trial).filter(
                    Trial.id == filters.trial_id,
                    Trial.sponsor_id == sponsor_id
                ).first()
                if not trial:
                    raise ValueError(f"Sponsor does not have access to trial {filters.trial_id}")
                query = query.filter(Match.trial_id == filters.trial_id)
            
            if filters.status:
                query = query.filter(Match.status == filters.status)
                
            if filters.min_match_score is not None:
                query = query.filter(Match.match_score >= filters.min_match_score)
            
            # Patient-specific filters require joining patient data
            if any([filters.age_min, filters.age_max, filters.gender, filters.consent_status, 
                   filters.submission_date_from, filters.submission_date_to]):
                query = query.join(Patient)
                
                if filters.submission_date_from:
                    query = query.filter(Patient.created_at >= filters.submission_date_from)
                if filters.submission_date_to:
                    query = query.filter(Patient.created_at <= filters.submission_date_to)
            
        
            # We'll fetch records in batches until we have enough that pass filters
            deidentified_matches = []
            actual_page_size = page_size
            current_offset = (page - 1) * page_size
            max_fetch_multiplier = 3  # Fetch up to 3x page_size to account for filtering
            
            # For total count, we need to count records that actually pass all filters
            # Simple approximation: get total from DB query and adjust based on filter ratio
            db_total_count = query.count()
            
            while len(deidentified_matches) < page_size and current_offset < db_total_count:
                # Fetch a batch of records
                batch_size = min(actual_page_size * max_fetch_multiplier, page_size * 2)
                matches = query.order_by(desc(Match.created_at)).offset(current_offset).limit(batch_size).all()
                
                if not matches:
                    break
                
                # Process batch and apply post-query filters
                batch_processed = 0
                for match in matches:
                    try:
                        deidentified_patient = self._create_deidentified_patient(db, match.patient)
                        
                        # Apply age and gender filters on de-identified data
                        if not self._matches_age_gender_filters(deidentified_patient, filters):
                            batch_processed += 1
                            continue
                    
                        deidentified_match = DeidentifiedMatchDetails(
                            match_id=match.id,
                            patient=deidentified_patient,
                            trial_id=match.trial_id,
                            trial_name=match.trial.name,
                            match_score=match.match_score,
                            inclusion_score=match.inclusion_score,
                            exclusion_score=match.exclusion_score,
                            confidence_score=match.confidence_score,
                            matched_rules_count=match.matched_rules_count or 0,
                            total_rules_count=match.total_rules_count or 0,
                            status=match.status,
                            evaluated_at=match.evaluated_at,
                            created_at=match.created_at
                        )
                        deidentified_matches.append(deidentified_match)
                        batch_processed += 1
                        
                        # Stop if we have enough records for this page
                        if len(deidentified_matches) >= page_size:
                            break
                            
                    except Exception as e:
                        logger.error(f"Error de-identifying match {match.id}: {str(e)}")
                        batch_processed += 1
                        continue
                
                # Move to next batch
                current_offset += len(matches)
                
                # If we processed very few records in this batch, we might be filtering too much
                if batch_processed > 0 and len(matches) > 0:
                    # Estimate filter efficiency and adjust next batch size
                    filter_efficiency = (len(matches) - batch_processed + len(deidentified_matches)) / len(matches)
                    if filter_efficiency < 0.3:  # If less than 30% pass filters
                        actual_page_size = min(page_size * 4, 50)  # Fetch larger batches
            
            # Estimate total count based on filter efficiency
            if deidentified_matches and db_total_count > 0:
                # Simple estimation: assume similar filter ratio across all data
                records_examined = current_offset
                if records_examined > 0:
                    filter_ratio = len(deidentified_matches) / min(records_examined, len(deidentified_matches) + 20)
                    estimated_total = max(int(db_total_count * filter_ratio), len(deidentified_matches))
                else:
                    estimated_total = db_total_count
            else:
                estimated_total = 0
            
            total_pages = ceil(estimated_total / page_size) if estimated_total > 0 else 0
            
            # Create filters summary for response
            filters_applied = self._create_filters_summary(filters)
            
            return SponsorMatchListResponse(
                matches=deidentified_matches,
                total_count=estimated_total,
                page=page,
                page_size=page_size,
                total_pages=total_pages,
                filters_applied=filters_applied
            )
            
        except Exception as e:
            logger.error(f"Error retrieving sponsor matches: {str(e)}")
            raise
    
    def get_sponsor_dashboard(
        self, 
        db: Session, 
        sponsor_id: uuid.UUID
    ) -> SponsorDashboardResponse:
        """Get sponsor dashboard with trial summaries and statistics."""
        try:
            # Get all trials for this sponsor
            trials = db.query(Trial).filter(
                Trial.sponsor_id == sponsor_id
            ).all()
            
            if not trials:
                return SponsorDashboardResponse(
                    trials=[],
                    total_trials=0,
                    total_matches_across_trials=0,
                    dashboard_summary={
                        "active_trials": 0,
                        "inactive_trials": 0,
                        "total_pending_matches": 0,
                        "total_signed_consents": 0,
                        "avg_matches_per_trial": 0
                    }
                )
            
            # Extract trial IDs for bulk queries
            trial_ids = [trial.id for trial in trials]
            
            # BULK QUERY 1: Get all match statistics at once (fixes N+1 problem)
            match_stats_query = db.query(
                Match.trial_id,
                func.count(Match.id).label('total'),
                func.sum(case((Match.status == 'pending', 1), else_=0)).label('pending'),
                func.sum(case((Match.status == 'approved', 1), else_=0)).label('approved'),
                func.max(Match.created_at).label('last_match')
            ).filter(
                Match.trial_id.in_(trial_ids)
            ).group_by(Match.trial_id).all()
            
            # Convert to dict for O(1) lookup
            match_stats_dict = {
                stat.trial_id: {
                    'total': stat.total or 0,
                    'pending': stat.pending or 0,
                    'approved': stat.approved or 0,
                    'last_match': stat.last_match
                }
                for stat in match_stats_query
            }
            
            # BULK QUERY 2: Get all signed consent counts at once (fixes N+1 problem)
            consent_stats_query = db.query(
                Match.trial_id,
                func.count(ConsentRequest.id).label('signed_consents')
            ).join(
                ConsentRequest, Match.patient_id == ConsentRequest.patient_id
            ).filter(
                Match.trial_id.in_(trial_ids),
                ConsentRequest.status.in_([ConsentStatus.SIGNED, ConsentStatus.COMPLETED])
            ).group_by(Match.trial_id).all()
            
            # Convert to dict for O(1) lookup
            consent_stats_dict = {
                stat.trial_id: stat.signed_consents or 0
                for stat in consent_stats_query
            }
            
            # Build sponsor trials using bulk data (no more N+1 queries!)
            sponsor_trials = []
            total_matches = 0
            
            for trial in trials:
                # Get stats from bulk queries (O(1) lookup)
                trial_match_stats = match_stats_dict.get(trial.id, {
                    'total': 0, 'pending': 0, 'approved': 0, 'last_match': None
                })
                signed_consents = consent_stats_dict.get(trial.id, 0)
                
                trial_matches = trial_match_stats['total']
                total_matches += trial_matches
                
                sponsor_trial = SponsorTrial(
                    trial_id=trial.id,
                    trial_name=trial.name,
                    description=trial.description,
                    status=trial.status,
                    total_matches=trial_matches,
                    pending_matches=trial_match_stats['pending'],
                    approved_matches=trial_match_stats['approved'],
                    signed_consents=signed_consents,
                    created_at=trial.created_at,
                    last_match_date=trial_match_stats['last_match']
                )
                sponsor_trials.append(sponsor_trial)
            
            # Create dashboard summary
            active_trials = len([t for t in trials if t.status == 'active'])
            inactive_trials = len(trials) - active_trials
            total_pending = sum(t.pending_matches for t in sponsor_trials)
            total_signed = sum(t.signed_consents for t in sponsor_trials)
            
            dashboard_summary = {
                "active_trials": active_trials,
                "inactive_trials": inactive_trials,
                "total_pending_matches": total_pending,
                "total_signed_consents": total_signed,
                "avg_matches_per_trial": round(total_matches / len(trials), 1) if trials else 0
            }
            
            return SponsorDashboardResponse(
                trials=sponsor_trials,
                total_trials=len(trials),
                total_matches_across_trials=total_matches,
                dashboard_summary=dashboard_summary
            )
            
        except Exception as e:
            logger.error(f"Error getting sponsor dashboard: {str(e)}")
            raise
    
    def get_candidate_profile(
        self,
        db: Session,
        sponsor_id: uuid.UUID,
        match_id: uuid.UUID
    ) -> CandidateProfile:
        """Get detailed de-identified candidate profile for sponsor review."""
        try:
            # Get match with trial verification
            match = db.query(Match).join(Trial).filter(
                Match.id == match_id,
                Trial.sponsor_id == sponsor_id  # Verify sponsor owns this trial
            ).first()
            
            if not match:
                raise ValueError(f"Match {match_id} not found or not accessible by sponsor")
            
            # Create de-identified patient data
            deidentified_patient = self._create_deidentified_patient(db, match.patient)
            
            # Create detailed match information
            match_details = self._create_detailed_match_info(db, match)
            
            # Create eligibility summary
            eligibility_summary = self._create_eligibility_summary(db, match)
            
            # Check if consent can be downloaded
            can_download_consent = self._can_download_consent(db, match.patient_id)
            
            return CandidateProfile(
                match_id=match.id,
                patient=deidentified_patient,
                trial_id=match.trial_id,
                trial_name=match.trial.name,
                match_details=match_details,
                eligibility_summary=eligibility_summary,
                match_score=match.match_score,
                inclusion_score=match.inclusion_score,
                exclusion_score=match.exclusion_score,
                confidence_score=match.confidence_score,
                matched_rules_count=match.matched_rules_count or 0,
                total_rules_count=match.total_rules_count or 0,
                status=match.status,
                can_download_consent=can_download_consent,
                evaluated_at=match.evaluated_at,
                created_at=match.created_at
            )
            
        except Exception as e:
            logger.error(f"Error getting candidate profile: {str(e)}")
            raise
    
    def export_matches_csv(
        self,
        db: Session,
        sponsor_id: uuid.UUID,
        filters: ExportFilters
    ) -> ExportResponse:
        """Export sponsor matches to CSV file."""
        try:
            # Convert ExportFilters to SponsorMatchFilters for reuse
            sponsor_filters = SponsorMatchFilters(
                trial_id=filters.trial_id,
                status=filters.status,
                min_match_score=filters.min_match_score,
                age_min=filters.age_min,
                age_max=filters.age_max,
                gender=filters.gender,
                consent_status=filters.consent_status,
                submission_date_from=filters.date_from,
                submission_date_to=filters.date_to
            )
            
            # Generate unique export ID
            export_id = f"exp_{self._generate_patient_hash(uuid.uuid4())}"
            
            # Generate filename
            timestamp = datetime.now().strftime("%Y-%m-%d_%H%M%S")
            trial_filter = f"_trial_{filters.trial_id}" if filters.trial_id else ""
            filename = f"matched_candidates_{timestamp}{trial_filter}.csv"
            
            # Use streaming CSV generation to avoid memory issues
            total_records = self._stream_matches_to_csv(
                db=db,
                sponsor_id=sponsor_id,
                filters=sponsor_filters,
                export_id=export_id
            )
            
            # Create download URL
            download_url = f"/api/matching/sponsor/download/{export_id}"
            
            # Set expiration (1 hour from now)
            expires_at = datetime.now() + timedelta(hours=1)
            
            return ExportResponse(
                export_id=export_id,
                download_url=download_url,
                filename=filename,
                record_count=total_records,
                filters_applied=self._create_filters_summary(sponsor_filters),
                expires_at=expires_at,
                generated_at=datetime.now()
            )
            
        except Exception as e:
            logger.error(f"Error exporting matches to CSV: {str(e)}")
            raise

    def _stream_matches_to_csv(
        self,
        db: Session,
        sponsor_id: uuid.UUID,
        filters: SponsorMatchFilters,
        export_id: str
    ) -> int:
        """
        Stream matches to CSV file in chunks to avoid memory issues.
        

        """
        try:
            # Get secure file path for writing
            file_path = self._validate_and_secure_export_path(export_id)
            
            chunk_size = 50  # Process 50 records at a time to manage memory
            page = 1
            total_records = 0
            is_first_chunk = True
            
            with open(file_path, 'w', newline='', encoding='utf-8') as csvfile:
                writer = csv.writer(csvfile)
                
                # Write CSV header once
                self._write_csv_header(writer)
                
                # Stream data in chunks
                while True:
                    # Fetch a small chunk of data
                    matches_response = self.get_sponsor_matches(
                        db=db,
                        sponsor_id=sponsor_id,
                        filters=filters,
                        page=page,
                        page_size=chunk_size
                    )
                    
                    # If no more data, break
                    if not matches_response.matches:
                        logger.info(f"CSV export completed: {total_records} records written to {export_id}")
                        break
                    
                    # Write this chunk to CSV
                    for match in matches_response.matches:
                        try:
                            row_data = self._create_csv_row(match)
                            writer.writerow(row_data)
                            total_records += 1
                        except Exception as e:
                            logger.warning(f"Error writing match {match.match_id} to CSV: {str(e)}")
                            continue
                    
                    # Force write to disk (good for large files)
                    csvfile.flush()
                    
                    # Move to next page
                    page += 1
                    
                    # Safety check: prevent infinite loops
                    if page > 1000:  # Max 50,000 records (50 * 1000)
                        logger.warning(f"CSV export stopped at page {page} to prevent runaway processing")
                        break
                        
                    # Log progress for large exports
                    if total_records % 500 == 0:
                        logger.info(f"CSV export progress: {total_records} records processed")
            
            return total_records
            
        except Exception as e:
            logger.error(f"Error in streaming CSV export: {str(e)}")
            # Clean up failed export file
            try:
                file_path = self._validate_and_secure_export_path(export_id)
                if os.path.exists(file_path):
                    os.remove(file_path)
            except:
                pass
            raise

    def _write_csv_header(self, writer: csv.writer) -> None:
        """Write CSV header row."""
        writer.writerow([
            "Patient ID (Anonymized)",
            "Age Range", 
            "Gender",
            "Location (General)",
            "Trial Name",
            "Match Score",
            "Inclusion Score", 
            "Exclusion Score",
            "Status",
            "Matched Criteria",
            "Total Criteria",
            "Confidence Score",
            "Submission Date",
            "Match Date",
            "Recommendation"
        ])

    def _create_csv_row(self, match: DeidentifiedMatchDetails) -> List[str]:
        """Create a single CSV row from match data."""
        return [
            match.patient.patient_hash,
            match.patient.age_range,
            match.patient.gender or "Not specified",
            match.patient.location_general or "Not specified", 
            match.trial_name,
            f"{match.match_score:.1f}%" if match.match_score else "N/A",
            f"{match.inclusion_score:.1f}%" if match.inclusion_score else "N/A",
            f"{match.exclusion_score:.1f}%" if match.exclusion_score else "N/A",
            match.status.title(),
            str(match.matched_rules_count),
            str(match.total_rules_count),
            f"{match.confidence_score:.2f}" if match.confidence_score else "N/A",
            match.created_at.strftime("%Y-%m-%d") if match.created_at else "N/A",
            match.evaluated_at.strftime("%Y-%m-%d") if match.evaluated_at else "N/A",
            self._get_recommendation(match.match_score, match.status)
        ]
    
    def get_consent_download_info(
        self,
        db: Session,
        sponsor_id: uuid.UUID,
        match_id: uuid.UUID
    ) -> Dict[str, Any]:
        """Get consent form download information for a specific match."""
        try:
            # Verify sponsor has access to this match
            match = db.query(Match).join(Trial).filter(
                Match.id == match_id,
                Trial.sponsor_id == sponsor_id
            ).first()
            
            if not match:
                raise ValueError(f"Match {match_id} not found or not accessible")
            
            # Get consent request
            consent_request = db.query(ConsentRequest).filter(
                ConsentRequest.patient_id == match.patient_id
            ).order_by(desc(ConsentRequest.created_at)).first()
            
            if not consent_request:
                raise ValueError("No consent request found for this patient")
            
            if consent_request.status not in [ConsentStatus.SIGNED, ConsentStatus.COMPLETED]:
                raise ValueError("Consent form is not signed yet")
            
            # Return consent download information
            return {
                "consent_request_id": consent_request.id,
                "envelope_id": consent_request.envelope_id,
                "patient_hash": self._generate_patient_hash(match.patient_id),
                "trial_name": match.trial.name,
                "signed_at": consent_request.signed_at,
                "final_document_url": consent_request.final_document_url,
                "download_available": bool(consent_request.final_document_url)
            }
            
        except Exception as e:
            logger.error(f"Error getting consent download info: {str(e)}")
            raise
    
    def download_consent_pdf(
        self,
        db: Session,
        sponsor_id: uuid.UUID,
        match_id: uuid.UUID
    ) -> tuple[bytes, str, dict]:
        """Download the actual PDF file for a consent form.
        
        Returns:
            tuple: (pdf_content, filename, consent_info) to avoid redundant database calls
        """
        try:
            # Get consent download information first
            consent_info = self.get_consent_download_info(db, sponsor_id, match_id)
            
            if not consent_info.get("download_available"):
                raise ValueError("Consent form not available for download")
            
            # Extract signature request ID from the final_document_url
            # URL format: /v3/signature_request/final_copy/{signature_request_id}
            final_url = consent_info["final_document_url"]
            if not final_url:
                raise ValueError("No download URL available")
            
            # Extract the signature request ID from the URL using pathlib for robustness
            signature_request_id = Path(final_url).name
            
            # Initialize Dropbox client and download the file
            from app.features.consent.dropbox_client import DropboxSignClient
            dropbox_client = DropboxSignClient()
            
            try:
                pdf_content = dropbox_client.download_files(signature_request_id, "pdf")
            except Exception as dropbox_error:
                logger.error(f"Failed to download PDF from Dropbox Sign: {str(dropbox_error)}")
                raise ValueError(f"Failed to download consent form: {str(dropbox_error)}")
            
            # Generate filename
            patient_hash = consent_info["patient_hash"]
            trial_name = consent_info["trial_name"].replace(" ", "_").replace("/", "_")
            filename = f"consent_form_{patient_hash}_{trial_name}.pdf"
            
            return pdf_content, filename, consent_info
            
        except Exception as e:
            logger.error(f"Error downloading consent PDF: {str(e)}")
            raise
    
    def _create_deidentified_patient(self, db: Session, patient: Patient) -> DeidentifiedPatient:
        """Create de-identified patient data from PHI."""
        try:
            # Get PHI data using real decryption instead of mock data
            phi_data = self._get_patient_phi(db, patient)
            
            # Generate patient hash (anonymized identifier)
            patient_hash = self._generate_patient_hash(patient.id)
            
            # Extract and anonymize age
            age_range = self._calculate_age_range(phi_data.get('age') or phi_data.get('birth_date'))
            
            # Get consent status
            consent_status = self._get_consent_status(db, patient.id)
            
            # Extract and anonymize location (remove specific address, keep general region)
            location_region = self._anonymize_location(phi_data.get('address', ''))
            
            return DeidentifiedPatient(
                patient_hash=patient_hash,
                age_range=age_range,
                gender=phi_data.get('gender'),
                location_region=location_region,
                submission_date=patient.created_at,
                consent_status=consent_status
            )
            
        except Exception as e:
            logger.error(f"Error creating de-identified patient data: {str(e)}")
            raise
    
    def _generate_patient_hash(self, patient_id: uuid.UUID) -> str:
        """Generate a consistent but anonymous hash for patient ID."""
        # Use secure salt from environment variable
        salt = settings.PATIENT_HASH_SALT
        combined = f"{patient_id}{salt}"
        hash_object = hashlib.sha256(combined.encode())
        # Return first 12 characters for readability
        return hash_object.hexdigest()[:12]
    
    def _calculate_age_range(self, age_data) -> str:
        """Convert age or birth date to age range for anonymization."""
        try:
            if isinstance(age_data, (int, float)):
                age = int(age_data)
            elif isinstance(age_data, str):
                # Try to parse as age first, then as date
                try:
                    age = int(age_data)
                except ValueError:
                    # Parse as date and calculate age
                    from datetime import datetime
                    birth_date = datetime.strptime(age_data, '%Y-%m-%d')
                    age = datetime.now().year - birth_date.year
            else:
                return "Unknown"
            
            # Convert to age ranges for privacy
            if age < 18:
                return "Under 18"
            elif age < 25:
                return "18-24"
            elif age < 35:
                return "25-34"
            elif age < 45:
                return "35-44"
            elif age < 55:
                return "45-54"
            elif age < 65:
                return "55-64"
            else:
                return "65+"
                
        except Exception as e:
            logger.warning(f"Error calculating age range: {str(e)}")
            return "Unknown"
    
    def _get_consent_status(self, db: Session, patient_id: uuid.UUID) -> str:
        """Get the current consent status for a patient."""
        try:
            consent_request = db.query(ConsentRequest).filter(
                ConsentRequest.patient_id == patient_id
            ).order_by(desc(ConsentRequest.created_at)).first()
            
            if consent_request:
                return consent_request.status
            else:
                return "not_requested"
                
        except Exception as e:
            logger.warning(f"Error getting consent status: {str(e)}")
            return "unknown"
    
    def _anonymize_location(self, address: str) -> Optional[str]:
        """Anonymize address to general region (city, state only)."""
        if not address:
            return None
            
        try:
            # Simple regex to extract city and state (this would be enhanced in production)
            # Look for patterns like "City, ST" or "City, State"
            pattern = r'([A-Za-z\s]+),\s*([A-Z]{2}|[A-Za-z\s]+)(?:\s+\d{5})?'
            match = re.search(pattern, address)
            
            if match:
                city = match.group(1).strip()
                state = match.group(2).strip()
                return f"{city}, {state}"
            else:
                # Fallback: just return first part before comma
                parts = address.split(',')
                if len(parts) >= 2:
                    return f"{parts[0].strip()}, {parts[1].strip()}"
                else:
                    return "Location provided"
                    
        except Exception as e:
            logger.warning(f"Error anonymizing location: {str(e)}")
            return "Location provided"
    
    def _get_patient_phi(self, db: Session, patient: Patient) -> Dict[str, Any]:
        """Get patient PHI data by decrypting the encrypted_phi field."""
        try:
            # Use the same decryption logic as IntakeService - NO MORE MOCK DATA!
            decrypted_phi = EncryptionService.decrypt_data(patient.encrypted_phi)
            phi_data = json.loads(decrypted_phi)
            
            # The encrypted PHI contains: email, full_name, phone_number, age
            # Some fields like gender and address might not be in the current intake form
            return {
                "email": phi_data.get("email", ""),
                "full_name": phi_data.get("full_name", ""),
                "age": phi_data.get("age"),
                "gender": phi_data.get("gender"),  # May not exist in current schema
                "phone_number": phi_data.get("phone_number", ""),
                "address": phi_data.get("address", "")  # May not exist in current schema
            }
            
        except Exception as e:
            logger.error(f"Error decrypting patient PHI: {str(e)}")
            return {}
    
    def _matches_age_gender_filters(self, patient: DeidentifiedPatient, filters: SponsorMatchFilters) -> bool:
        """Check if de-identified patient matches age and gender filters."""
        # Gender filter
        if filters.gender and patient.gender != filters.gender:
            return False
            
        # Age range filter
        if filters.age_min is not None or filters.age_max is not None:
            age_range_min, age_range_max = self._parse_age_range(patient.age_range)
            
            if filters.age_min is not None and age_range_max < filters.age_min:
                return False
            if filters.age_max is not None and age_range_min > filters.age_max:
                return False
                
        # Consent status filter
        if filters.consent_status and patient.consent_status != filters.consent_status:
            return False
            
        return True
    
    def _parse_age_range(self, age_range: str) -> Tuple[int, int]:
        """Parse age range string to min/max values."""
        try:
            if age_range == "Under 18":
                return (0, 17)
            elif age_range == "18-24":
                return (18, 24)
            elif age_range == "25-34":
                return (25, 34)
            elif age_range == "35-44":
                return (35, 44)
            elif age_range == "45-54":
                return (45, 54)
            elif age_range == "55-64":
                return (55, 64)
            elif age_range == "65+":
                return (65, 120)
            else:
                return (0, 120)  # Unknown, allow all
                
        except Exception:
            return (0, 120)
    
    def _create_filters_summary(self, filters: SponsorMatchFilters) -> Dict[str, Any]:
        """Create a summary of applied filters for response."""
        summary = {}
        
        for field_name, field_value in filters.dict().items():
            if field_value is not None:
                summary[field_name] = field_value
                
        return summary 

    def _create_detailed_match_info(self, db: Session, match: Match) -> Dict[str, Any]:
        """Create detailed match information for candidate profile."""
        try:
            # Get trial rules for this trial
            trial_rules = db.query(TrialRule).filter(
                TrialRule.trial_id == match.trial_id
            ).all()
            
            inclusion_rules = [rule for rule in trial_rules if rule.rule_type == 'inclusion']
            exclusion_rules = [rule for rule in trial_rules if rule.rule_type == 'exclusion']
            
            # Extract matching details from stored data
            matching_details = match.matching_details or {}
            
            return {
                "inclusion_criteria": {
                    "total_rules": len(inclusion_rules),
                    "matched_rules": matching_details.get('inclusion_rules', {}).get('matched', 0),
                    "rule_details": self._anonymize_rule_details(inclusion_rules, matching_details)
                },
                "exclusion_criteria": {
                    "total_rules": len(exclusion_rules),
                    "passed_rules": matching_details.get('exclusion_rules', {}).get('passed', 0),
                    "rule_details": self._anonymize_rule_details(exclusion_rules, matching_details)
                },
                "ai_evaluation": match.ai_evaluation or {},
                "evaluation_timestamp": match.evaluated_at
            }
            
        except Exception as e:
            logger.warning(f"Error creating detailed match info: {str(e)}")
            return {"error": "Unable to load detailed match information"}
    
    def _create_eligibility_summary(self, db: Session, match: Match) -> Dict[str, Any]:
        """Create eligibility summary for candidate profile."""
        try:
            match_score = match.match_score or 0
            
            # Determine overall fit
            if match_score >= 90:
                overall_fit = "Excellent"
            elif match_score >= 75:
                overall_fit = "Good"
            elif match_score >= 60:
                overall_fit = "Fair"
            else:
                overall_fit = "Limited"
            
            # Create key qualifications and considerations
            qualifications = []
            considerations = []
            
            if match.inclusion_score and match.inclusion_score > 80:
                qualifications.append("Strong inclusion criteria match")
            if match.exclusion_score is not None and match.exclusion_score < 20:
                qualifications.append("Minimal exclusion concerns")
            if match.confidence_score and match.confidence_score > 0.8:
                qualifications.append("High AI confidence rating")
            
            if match.status == 'pending':
                considerations.append("Awaiting final review")
            if match_score < 80:
                considerations.append("Review match details carefully")
                
            return {
                "overall_fit": overall_fit,
                "match_score": float(match_score) if match_score else 0,
                "key_qualifications": qualifications,
                "considerations": considerations,
                "recommendation": self._get_recommendation(match_score, match.status)
            }
            
        except Exception as e:
            logger.warning(f"Error creating eligibility summary: {str(e)}")
            return {"overall_fit": "Unknown", "error": "Unable to generate summary"}
    
    def _anonymize_rule_details(self, rules: List[TrialRule], matching_details: Dict) -> List[Dict]:
        """Create anonymized rule details for display to sponsors."""
        anonymized_rules = []
        
        for rule in rules:
            # Create anonymized rule description
            rule_info = {
                "rule_category": self._categorize_rule(rule),
                "operator": rule.operator,
                "status": "matched" if rule.id in matching_details.get('matched_rule_ids', []) else "not_matched",
                "importance": "high" if "age" in rule.question.question_text.lower() else "medium"
            }
            anonymized_rules.append(rule_info)
            
        return anonymized_rules
    
    def _categorize_rule(self, rule: TrialRule) -> str:
        """Categorize a rule for display purposes."""
        question_text = rule.question.question_text.lower()
        
        if "age" in question_text:
            return "Age Requirements"
        elif "condition" in question_text or "diagnosis" in question_text:
            return "Health Conditions"
        elif "medication" in question_text:
            return "Medications"
        elif "location" in question_text or "zip" in question_text:
            return "Geographic Eligibility"
        else:
            return "Other Criteria"
    
    def _get_recommendation(self, match_score: Optional[Decimal], status: str) -> str:
        """Generate recommendation based on match score and status."""
        if status == 'approved':
            return "Approved for contact"
        elif status == 'rejected':
            return "Not suitable for this trial"
        elif status == 'contacted':
            return "Patient has been contacted"
        
        score = float(match_score) if match_score else 0
        
        if score >= 85:
            return "Highly recommended for approval"
        elif score >= 70:
            return "Recommended for consideration"
        elif score >= 50:
            return "Requires careful review"
        else:
            return "Limited suitability"
    
    def _can_download_consent(self, db: Session, patient_id: uuid.UUID) -> bool:
        """Check if consent form can be downloaded for a patient."""
        try:
            consent_request = db.query(ConsentRequest).filter(
                ConsentRequest.patient_id == patient_id,
                ConsentRequest.status.in_([ConsentStatus.SIGNED, ConsentStatus.COMPLETED])
            ).first()
            
            return bool(consent_request and consent_request.final_document_url)
            
        except Exception:
            return False
    
    def _create_csv_content(self, matches: List[DeidentifiedMatchDetails]) -> str:
        """Create CSV content from matches data."""
        output = io.StringIO()
        writer = csv.writer(output)
        
        # Write header
        writer.writerow([
            'Patient Hash',
            'Age Range', 
            'Gender',
            'Location Region',
            'Submission Date',
            'Consent Status',
            'Trial Name',
            'Match Score',
            'Inclusion Score',
            'Exclusion Score',
            'Confidence Score',
            'Matched Rules',
            'Total Rules',
            'Status',
            'Evaluated Date',
            'Created Date'
        ])
        
        # Write data rows
        for match in matches:
            writer.writerow([
                match.patient.patient_hash,
                match.patient.age_range,
                match.patient.gender or '',
                match.patient.location_region or '',
                match.patient.submission_date.isoformat() if match.patient.submission_date else '',
                match.patient.consent_status,
                match.trial_name,
                float(match.match_score) if match.match_score else '',
                float(match.inclusion_score) if match.inclusion_score else '',
                float(match.exclusion_score) if match.exclusion_score else '',
                float(match.confidence_score) if match.confidence_score else '',
                match.matched_rules_count,
                match.total_rules_count,
                match.status,
                match.evaluated_at.isoformat() if match.evaluated_at else '',
                match.created_at.isoformat()
            ])
        
        return output.getvalue()
    
    def _validate_and_secure_export_path(self, export_id: str) -> str:
        """
        Securely validate export_id and construct safe file path.
        """
        # Validate export_id format - should be UUID-like (alphanumeric + hyphens only)
        if not re.match(r'^[a-f0-9\-]{36}$', export_id.lower()):
            raise ValueError(f"Invalid export ID format: {export_id}")
        
        # Additional sanitization - remove any potential directory traversal sequences
        sanitized_id = re.sub(r'[^\w\-]', '', export_id)
        
        # Ensure the sanitized ID is not empty after cleaning
        if not sanitized_id:
            raise ValueError("Invalid export ID after sanitization")
        
        # Get temp directory and construct path using pathlib for safety
        temp_dir = Path(tempfile.gettempdir())
        file_path = temp_dir / f"{sanitized_id}.csv"
        
        # Resolve the path and ensure it's within the temp directory (prevent path traversal)
        resolved_path = file_path.resolve()
        if not str(resolved_path).startswith(str(temp_dir.resolve())):
            raise ValueError(f"Path traversal attempt detected: {export_id}")
        
        return str(resolved_path)

    def _store_export_file(self, export_id: str, content: str) -> str:
        """Store export file temporarily with path traversal protection."""
        try:
            # In production, this would use cloud storage (S3, Azure Blob, etc.)
            # For now, use temporary directory with secure path validation
            file_path = self._validate_and_secure_export_path(export_id)
            
            with open(file_path, 'w', newline='', encoding='utf-8') as f:
                f.write(content)
                
            return file_path
            
        except ValueError as e:
            logger.error(f"Security violation in export file storage: {str(e)}")
            raise ValueError(f"Invalid export configuration: {str(e)}")
        except Exception as e:
            logger.error(f"Error storing export file: {str(e)}")
            raise 