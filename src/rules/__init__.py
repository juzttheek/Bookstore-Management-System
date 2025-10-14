"""
Rules Package
This package contains SWRL (Semantic Web Rule Language) rules for the bookstore system.
"""

from .swrl_rules import (
    SWRLRuleEngine,
    create_rule_engine,
    apply_inventory_rules,
    apply_all_rules,
    define_rules
)

__all__ = [
    'SWRLRuleEngine',
    'create_rule_engine',
    'apply_inventory_rules',
    'apply_all_rules',
    'define_rules'
]
