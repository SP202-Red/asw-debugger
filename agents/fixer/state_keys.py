# agents/fixer/state_keys.py

"""Session-state keys shared by the Analyst, Fixer,
Validator, and Documentation Agent."""

# Input and analysis
STATE_ORIGINAL_CODE = "original_code"
STATE_BASELINE = "baseline"
STATE_ISSUES = "analysis_issues"

# Repair process
STATE_CURRENT_CODE = "current_code"
STATE_FEEDBACK = "validation_feedback"
STATE_ITERATION = "iteration"
STATE_MAX_ITERATIONS = "max_iterations"
STATE_CANDIDATE = "candidate_code"

# Validation and final results
STATE_STATUS = "status"
STATE_FINAL_CODE = "final_code"
STATE_LINT_RESULTS = "lint_results"
STATE_ATTEMPT_HISTORY = "attempt_history"
STATE_TEST_RESULTS = "test_results"

# Documentation Agent
STATE_DOCUMENTATION_REPORT = "documentation_report"
STATE_DOCUMENTATION = "documentation"
STATE_DOCUMENTED_CODE = "documented_code"
STATE_CHANGE_SUMMARY = "change_summary"
STATE_DOC_WARNINGS = "documentation_warnings"

# Pipeline statuses
STATUS_IN_PROGRESS = "IN_PROGRESS"
STATUS_FIXED = "FIXED"
STATUS_UNRESOLVED = "UNRESOLVED"
STATUS_NO_ISSUES_FOUND = "NO_ISSUES_FOUND"
