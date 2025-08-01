import json
import logging
from typing import Any, Dict, List, Union
from datetime import datetime, date
from decimal import Decimal

from app.models.trial import TrialRule
from app.models.form import Question
from app.features.ai import openai_evaluator

logger = logging.getLogger(__name__)


class RuleEvaluator:
    """Evaluates patient responses against trial rules for different question types"""
    
    async def evaluate_rule(
        self,
        patient_answer: Any,
        rule: TrialRule,
        question_type: str
    ) -> Dict[str, Any]:
        """
        Evaluate a single rule against a patient's answer
        
        Returns:
            Dict with:
                - matched: bool - Whether the rule was satisfied
                - details: str - Explanation of the evaluation
                - confidence: float - Confidence in the result (1.0 for non-text)
        """
        try:
            # Normalize the answer based on question type
            normalized_answer = self._normalize_answer(patient_answer, question_type)
            
            # Select evaluator based on question type
            if question_type in ['number', 'date']:
                result = self._evaluate_numeric_rule(normalized_answer, rule.operator, rule.value, question_type)
            elif question_type == 'boolean':
                result = self._evaluate_boolean_rule(normalized_answer, rule.operator, rule.value)
            elif question_type == 'single-choice':
                result = self._evaluate_single_choice_rule(normalized_answer, rule.operator, rule.value)
            elif question_type in ['multi-choice', 'multiple-choice']:
                result = self._evaluate_multi_choice_rule(normalized_answer, rule.operator, rule.value)
            elif question_type == 'text':
                # AI-powered text evaluation (async)
                result = await self._evaluate_text_rule_with_ai(
                    normalized_answer, 
                    rule.operator, 
                    rule.value,
                    getattr(rule.question, 'text', None) if hasattr(rule, 'question') else None
                )
            else:
                logger.warning(f"Unknown question type: {question_type}")
                result = {
                    'matched': False,
                    'details': f'Unknown question type: {question_type}',
                    'confidence': 0.0
                }
            
            # Add rule information to result
            result['rule_id'] = str(rule.id)
            result['question_id'] = str(rule.question_id)
            result['rule_type'] = rule.rule_type
            result['operator'] = rule.operator
            result['expected_value'] = rule.value
            # Note: patient_answer removed for HIPAA compliance
            
            return result
            
        except Exception as e:
            logger.error(f"Error evaluating rule {rule.id}: {str(e)}")
            return {
                'matched': False,
                'details': f'Error evaluating rule: {str(e)}',
                'confidence': 0.0,
                'rule_id': str(rule.id),
                'question_id': str(rule.question_id),
                'rule_type': rule.rule_type,
                'error': True
            }
    
    def _normalize_answer(self, answer: Any, question_type: str) -> Any:
        """Normalize answer based on question type"""
        if answer is None or answer == '':
            return None
            
        if question_type == 'number':
            try:
                return float(answer)
            except (ValueError, TypeError):
                return None
                
        elif question_type == 'date':
            if isinstance(answer, (date, datetime)):
                return answer
            try:
                # Try parsing common date formats
                for fmt in ['%Y-%m-%d', '%m/%d/%Y', '%d/%m/%Y']:
                    try:
                        return datetime.strptime(str(answer), fmt).date()
                    except ValueError:
                        continue
                return None
            except Exception:
                return None
                
        elif question_type == 'boolean':
            if isinstance(answer, bool):
                return answer
            if isinstance(answer, str):
                return answer.lower() in ['true', 'yes', '1', 'y']
            return bool(answer)
            
        elif question_type in ['multi-choice', 'multiple-choice']:
            if isinstance(answer, list):
                return [str(item).strip() for item in answer]
            elif isinstance(answer, str):
                # Handle comma-separated values
                return [item.strip() for item in answer.split(',') if item.strip()]
            return []
            
        else:
            # For text and single-choice, return as string
            return str(answer).strip()
    
    def _evaluate_numeric_rule(
        self,
        value: Union[float, date, None],
        operator: str,
        rule_value: str,
        value_type: str
    ) -> Dict[str, Any]:
        """Evaluate numeric or date rules"""
        if value is None:
            return {
                'matched': operator == 'is_null',
                'details': 'Patient did not provide an answer',
                'confidence': 1.0
            }
        
        try:
            # Convert rule value based on type
            if value_type == 'date':
                compare_value = datetime.strptime(rule_value, '%Y-%m-%d').date()
            else:
                compare_value = float(rule_value)
            
            # Evaluate based on operator
            if operator == 'equals':
                matched = value == compare_value
            elif operator == 'not_equals':
                matched = value != compare_value
            elif operator == 'greater_than':
                matched = value > compare_value
            elif operator == 'less_than':
                matched = value < compare_value
            elif operator == 'greater_equal':
                matched = value >= compare_value
            elif operator == 'less_equal':
                matched = value <= compare_value
            elif operator == 'is_null':
                matched = False  # We already handled null case above
            elif operator == 'is_not_null':
                matched = True
            else:
                return {
                    'matched': False,
                    'details': f'Unknown operator for numeric comparison: {operator}',
                    'confidence': 0.0
                }
            
            # Format details message
            symbol_map = {
                'equals': '==',
                'not_equals': '!=',
                'greater_than': '>',
                'less_than': '<',
                'greater_equal': '>=',
                'less_equal': '<='
            }
            symbol = symbol_map.get(operator, operator)
            
            return {
                'matched': matched,
                'details': f'{value} {symbol} {compare_value} = {matched}',
                'confidence': 1.0
            }
            
        except ValueError as e:
            return {
                'matched': False,
                'details': f'Invalid rule value for {value_type}: {rule_value}',
                'confidence': 0.0
            }
    
    def _evaluate_boolean_rule(
        self,
        value: Union[bool, None],
        operator: str,
        rule_value: str
    ) -> Dict[str, Any]:
        """Evaluate boolean rules"""
        if value is None:
            return {
                'matched': operator == 'is_null',
                'details': 'Patient did not provide an answer',
                'confidence': 1.0
            }
        
        expected = rule_value.lower() in ['true', 'yes', '1']
        
        if operator == 'equals':
            matched = value == expected
        elif operator == 'not_equals':
            matched = value != expected
        else:
            return {
                'matched': False,
                'details': f'Invalid operator for boolean: {operator}',
                'confidence': 0.0
            }
        
        return {
            'matched': matched,
            'details': f'{value} {operator} {expected} = {matched}',
            'confidence': 1.0
        }
    
    def _evaluate_single_choice_rule(
        self,
        value: Union[str, None],
        operator: str,
        rule_value: str
    ) -> Dict[str, Any]:
        """Evaluate single-choice rules"""
        if value is None or value == '':
            return {
                'matched': operator == 'is_null',
                'details': 'Patient did not provide an answer',
                'confidence': 1.0
            }
        
        # Case-insensitive comparison
        value_lower = value.lower()
        
        if operator == 'equals':
            matched = value_lower == rule_value.lower()
            details = f'"{value}" == "{rule_value}" = {matched}'
        elif operator == 'not_equals':
            matched = value_lower != rule_value.lower()
            details = f'"{value}" != "{rule_value}" = {matched}'
        elif operator in ['in', 'not_in']:
            # Handle comma-separated values in rule
            rule_values = [v.strip().lower() for v in rule_value.split(',')]
            matched = (value_lower in rule_values) if operator == 'in' else (value_lower not in rule_values)
            details = f'"{value}" {"in" if operator == "in" else "not in"} {rule_values} = {matched}'
        else:
            return {
                'matched': False,
                'details': f'Invalid operator for single-choice: {operator}',
                'confidence': 0.0
            }
        
        return {
            'matched': matched,
            'details': details,
            'confidence': 1.0
        }
    
    def _evaluate_multi_choice_rule(
        self,
        values: List[str],
        operator: str,
        rule_value: str
    ) -> Dict[str, Any]:
        """Evaluate multiple-choice rules"""
        if not values:
            return {
                'matched': operator == 'is_null',
                'details': 'Patient did not select any options',
                'confidence': 1.0
            }
        
        # Case-insensitive comparison
        values_lower = [v.lower() for v in values]
        rule_value_lower = rule_value.lower()
        
        if operator == 'contains':
            matched = rule_value_lower in values_lower
            details = f'"{rule_value}" in {values} = {matched}'
        elif operator == 'not_contains':
            matched = rule_value_lower not in values_lower
            details = f'"{rule_value}" not in {values} = {matched}'
        elif operator in ['in', 'not_in']:
            # Check if ANY of the patient's selections match ANY of the rule values
            rule_values = [v.strip().lower() for v in rule_value.split(',')]
            has_match = any(pv in rule_values for pv in values_lower)
            matched = has_match if operator == 'in' else not has_match
            details = f'{values} {"has match in" if operator == "in" else "has no match in"} {rule_values} = {matched}'
        else:
            return {
                'matched': False,
                'details': f'Invalid operator for multi-choice: {operator}',
                'confidence': 0.0
            }
        
        return {
            'matched': matched,
            'details': details,
            'confidence': 1.0
        }
    
    async def _evaluate_text_rule_with_ai(
        self,
        value: Union[str, None],
        operator: str,
        rule_value: str,
        question_context: Union[str, None] = None
    ) -> Dict[str, Any]:
        """
        AI-powered text evaluation using OpenAI for medical terminology understanding
        """
        if value is None or value == '':
            return {
                'matched': operator == 'is_null',
                'details': 'Patient did not provide an answer',
                'confidence': 1.0,
                'ai_reasoning': 'No response provided'
            }
        
        # Use OpenAI service for intelligent text evaluation (async)
        ai_result = await openai_evaluator.evaluate_medical_text(
            patient_response=str(value),
            rule_operator=operator,
            rule_value=rule_value,
            question_context=question_context
        )
        
        # Log AI evaluation for audit purposes
        logger.info(
            f"AI text evaluation: '{rule_value}' {operator} in '{value[:50]}...' "
            f"→ {ai_result['matched']} (confidence: {ai_result['confidence']:.2f})"
        )
        
        return ai_result
    
 