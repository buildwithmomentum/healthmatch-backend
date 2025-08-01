import json
import logging
import asyncio
import random
from typing import Dict, Any, Optional
from openai import AsyncOpenAI
import openai
from app.utils.config import settings

logger = logging.getLogger(__name__)


class OpenAITextEvaluator:
    """OpenAI-powered text evaluation for clinical trial matching"""
    
    def __init__(self):
        """Initialize AsyncOpenAI client with configuration"""
        if not settings.OPENAI_API_KEY:
            logger.warning("OpenAI API key not configured - AI text evaluation disabled")
            self.client = None
        else:
            self.client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
    
    async def evaluate_medical_text(
        self,
        patient_response: str,
        rule_operator: str,
        rule_value: str,
        question_context: Optional[str] = None
    ) -> Dict[str, Any]:
        """ Evaluate patient text response against trial rule using AI (async) """
        # Guard against empty or whitespace-only patient responses
        if not patient_response or not patient_response.strip():
            logger.info("Empty or whitespace-only patient response received")
            return self._fallback_evaluation(patient_response, rule_operator, rule_value)
        
        if not self.client:
            return self._fallback_evaluation(patient_response, rule_operator, rule_value)
        
        # Retry logic with exponential backoff for transient errors
        max_retries = 3
        base_delay = 1.0  # Base delay in seconds
        
        for attempt in range(max_retries + 1):
            try:
                # Create medical evaluation prompt
                prompt = self._create_medical_evaluation_prompt(
                    patient_response, rule_operator, rule_value, question_context
                )
                
                # Call OpenAI Chat Completions API asynchronously
                response = await self.client.chat.completions.create(
                    model=settings.OPENAI_MODEL,
                    messages=[
                        {
                            "role": "system", 
                            "content": "You are a medical AI assistant evaluating patient responses for clinical trial eligibility. Always respond in valid JSON format."
                        },
                        {
                            "role": "user",
                            "content": prompt
                        }
                    ],
                    temperature=settings.OPENAI_TEMPERATURE
                )
                
                # Parse AI response from chat completions API
                ai_result = json.loads(response.choices[0].message.content)
                
                return {
                    'matched': ai_result.get('satisfies_rule', False),
                    'confidence': float(ai_result.get('confidence', 0.5)),
                    'details': f"AI evaluation: {ai_result.get('reasoning', 'No reasoning provided')}",
                    'ai_reasoning': ai_result.get('reasoning', ''),
                    'ai_model': settings.OPENAI_MODEL
                }
                
            except (openai.APIConnectionError, openai.APIStatusError) as e:
                # Check if this is a transient error that should be retried
                should_retry = False
                
                if isinstance(e, openai.APIConnectionError):
                    should_retry = True
                    error_type = "connection error"
                elif isinstance(e, openai.APIStatusError) and e.status_code >= 500:
                    should_retry = True
                    error_type = f"server error (HTTP {e.status_code})"
                
                if should_retry and attempt < max_retries:
                    # Calculate exponential backoff delay with jitter
                    delay = base_delay * (2 ** attempt) + random.uniform(0, 1)
                    logger.warning(f"OpenAI {error_type} on attempt {attempt + 1}/{max_retries + 1}: {e}. Retrying in {delay:.2f}s...")
                    await asyncio.sleep(delay)
                    continue
                else:
                    # Max retries reached or non-retryable error
                    if should_retry:
                        logger.error(f"OpenAI {error_type} after {max_retries + 1} attempts: {e}")
                    else:
                        logger.error(f"OpenAI non-retryable error: {e}")
                    return self._error_evaluation(f"OpenAI API error after retries: {str(e)}")
            
            except json.JSONDecodeError as e:
                logger.error(f"Failed to parse OpenAI JSON response: {e}")
                return self._error_evaluation(f"AI response parsing error: {str(e)}")
            
            
            except openai.RateLimitError as e:
                logger.warning(f"OpenAI rate limit exceeded: {e}")
                return self._fallback_evaluation(patient_response, rule_operator, rule_value)
                
            except openai.BadRequestError as e:
                logger.error(f"OpenAI bad request: {e}")
                return self._error_evaluation(f"Invalid request to OpenAI: {e.message}")
                
            except openai.NotFoundError as e:
                logger.error(f"OpenAI model/endpoint not found: {e}")
                return self._error_evaluation(f"OpenAI resource not found: {e.message}")
                
            except openai.APIError as e:
                logger.error(f"General OpenAI API error: {e}")
                return self._error_evaluation(f"OpenAI API error: {str(e)}")
                
            except Exception as e:
                logger.error(f"Unexpected error during AI evaluation: {e}")
                return self._error_evaluation(f"Unexpected error: {str(e)}")
        
        # This should never be reached due to the retry loop, but added for safety
        return self._error_evaluation("Maximum retries exceeded")
    
    def _create_medical_evaluation_prompt(
        self,
        patient_response: str,
        rule_operator: str,
        rule_value: str,
        question_context: Optional[str] = None
    ) -> str:
        """Create a structured prompt for medical text evaluation"""
        
        # Map operators to natural language
        operator_explanations = {
            'contains': f"must mention or include '{rule_value}'",
            'not_contains': f"must NOT mention or include '{rule_value}'",
            'equals': f"must exactly match '{rule_value}'",
            'not_equals': f"must NOT exactly match '{rule_value}'"
        }
        
        operator_desc = operator_explanations.get(rule_operator, f"operator '{rule_operator}' with '{rule_value}'")
        
        context_info = f"\nQuestion context: {question_context}" if question_context else ""
        
        prompt = f"""TASK: Determine if a patient's response satisfies a specific medical criterion.

CRITERION: The patient's response {operator_desc}
PATIENT RESPONSE: "{patient_response}"{context_info}

EVALUATION GUIDELINES:
1. Consider medical terminology, synonyms, abbreviations, and context
2. Handle negations carefully (e.g., "no diabetes" means they DON'T have diabetes)
3. Consider partial matches and medical context
4. For conditions, consider all forms: "diabetes", "diabetic", "T2DM", "type 2 diabetes"
5. Be conservative with confidence - use lower scores for ambiguous cases

EXAMPLES OF MEDICAL REASONING:
- "I have type 2 diabetes" + contains "diabetes" → TRUE (medical synonym match)
- "No history of heart disease" + contains "heart disease" → FALSE (negation)
- "T2DM controlled with metformin" + contains "diabetes" → TRUE (medical abbreviation)
- "migraines sometimes" + contains "severe headaches" → PARTIAL MATCH (related conditions)

RETURN JSON FORMAT:
{{
    "satisfies_rule": true/false,
    "confidence": 0.0-1.0,
    "reasoning": "Clear explanation of why the criterion is/isn't satisfied, including medical context"
}}

CONFIDENCE GUIDELINES:
- 0.9-1.0: Clear, unambiguous match or non-match
- 0.7-0.8: Good match with medical context/synonyms
- 0.5-0.6: Partial or uncertain match
- 0.2-0.4: Likely no match but some ambiguity
- 0.0-0.1: Clear non-match"""

        return prompt
    
    def _fallback_evaluation(
        self,
        patient_response: str,
        rule_operator: str,
        rule_value: str
    ) -> Dict[str, Any]:
        """Fallback to basic string matching when OpenAI is unavailable"""
        logger.warning("Using fallback text evaluation - OpenAI not available")
        
        if not patient_response:
            # Handle empty patient responses explicitly for different operators
            if rule_operator == 'is_null':
                matched = True
            elif rule_operator == 'not_contains':
                matched = True
            elif rule_operator == 'equals':
                matched = (rule_value == '')
            elif rule_operator == 'not_equals':
                matched = (rule_value != '')
            else:  # 'contains', 'is_not_null', etc.
                matched = False
            
            return {
                'matched': matched,
                'confidence': 1.0,
                'details': 'No patient response provided',
                'ai_reasoning': 'Fallback: No AI evaluation (empty response)'
            }
        
        # Basic string matching
        response_lower = patient_response.lower()
        value_lower = rule_value.lower()
        
        if rule_operator == 'contains':
            matched = value_lower in response_lower
        elif rule_operator == 'not_contains':
            matched = value_lower not in response_lower
        elif rule_operator == 'equals':
            matched = response_lower.strip() == value_lower.strip()
        elif rule_operator == 'not_equals':
            matched = response_lower.strip() != value_lower.strip()
        else:
            matched = False
        
        return {
            'matched': matched,
            'confidence': 0.3,  # Low confidence for basic matching
            'details': f'Fallback string matching: {rule_operator} "{rule_value}" = {matched}',
            'ai_reasoning': 'Fallback: Basic string matching used (OpenAI unavailable)'
        }
    
    def _error_evaluation(self, error_message: str) -> Dict[str, Any]:
        """Return error evaluation result"""
        return {
            'matched': False,
            'confidence': 0.0,
            'details': f'AI evaluation failed: {error_message}',
            'ai_reasoning': f'Error occurred during AI evaluation: {error_message}'
        }


# Global instance
openai_evaluator = OpenAITextEvaluator() 