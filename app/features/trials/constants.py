"""
Constants for trial management features
"""

from typing import List

# Available operators for trial rules
TRIAL_RULE_OPERATORS: List[str] = [
    'equals',
    'not_equals', 
    'greater_than',
    'less_than',
    'greater_equal',
    'less_equal',
    'contains',
    'not_contains',
    'in',
    'not_in',
    'is_null',
    'is_not_null'
]

# Available rule types
TRIAL_RULE_TYPES: List[str] = ['inclusion', 'exclusion'] 