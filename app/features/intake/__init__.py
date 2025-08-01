# Intake Feature Module
"""
Patient Data Collection Module

This module handles the intake form submissions from frontend (currently Framer forms,
future dynamic forms). It processes form responses, extracts patient identity data,
encrypts PHI information, and stores both patient records and individual responses.

Key Features:
- Dynamic form submission handling
- Dual-layer PHI encryption (patient identity + individual responses)
- Form version tracking
- Question mapping support for trial matching
"""

from .router import router as intake_router
from .service import IntakeService
from .schema import IntakeSubmission, IntakeResponse

__all__ = [
    "intake_router",
    "IntakeService", 
    "IntakeSubmission",
    "IntakeResponse"
] 