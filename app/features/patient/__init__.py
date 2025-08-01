"""
Patient feature module.

This module provides services for patient creation and management,
specifically designed for the consent-first workflow.
"""

from .service import PatientService
from .router import router

__all__ = ["PatientService", "router"] 