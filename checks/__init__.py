# -*- coding: utf-8 -*-
"""The six scored categories (5 points each, 30 total)."""
from .checkout_gate import find_checkout_issues, find_error_handling
from .deps_check import find_dependency_issues
from .env_check import find_env_issues, find_url_issues
from .stubs import find_stubs

CATEGORIES = [
    ("stubs", "Stubs & fake UI", find_stubs),
    ("env", "Env contract", find_env_issues),
    ("urls", "Hard-coded local URLs", find_url_issues),
    ("deps", "Dependency integrity", find_dependency_issues),
    ("checkout", "Checkout safety", find_checkout_issues),
    ("errors", "Boundary error handling", find_error_handling),
]
MAX_SCORE = 5 * len(CATEGORIES)


def run_checks(root):
    return [{"key": key, "label": label, "findings": function(root)}
            for key, label, function in CATEGORIES]
