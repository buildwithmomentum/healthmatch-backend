# Matching Engine Feature Module
"""
Patient-Trial Matching Engine

This module handles the automatic evaluation of patients against clinical trial criteria.
It processes patient responses, evaluates them against trial rules, and creates match records.

Key Features:
- Support for all question types (number, single-choice, multiple-choice, boolean, date)
- Rule-based evaluation with operators (equals, not_equals, greater_than, etc.)
- Inclusion/exclusion criteria handling
- Match scoring and confidence tracking
- Placeholder for future AI text evaluation
- Comprehensive API endpoints for match management
"""

from .service import MatchingService
from .evaluators import RuleEvaluator
from .router import router as matching_router
from .schema import (
    MatchRequest, MatchResponse, MatchDetails, MatchSummary,
    MatchStatusUpdate, MatchListResponse, MatchStatistics
)

__all__ = [
    "MatchingService",
    "RuleEvaluator",
    "matching_router",
    "MatchRequest",
    "MatchResponse", 
    "MatchDetails",
    "MatchSummary",
    "MatchStatusUpdate",
    "MatchListResponse",
    "MatchStatistics"
] 