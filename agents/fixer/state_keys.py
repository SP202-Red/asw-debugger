# agents/fixer/state_keys.py
"""Session-state keys shared by the analyst, fixer, and validator.

Writer ownership (one writer per key):
    original_code        seeded by the app before the pipeline starts
    baseline             seeded by the deterministic baseline step (Analyst input)
    analysis_issues      Analyst (list of Issue dicts)
    current_code         Validator (promotes candidate_code)
    candidate_code       Fixer (code only, fences stripped; "" if unusable)
    iteration            Fixer (number of repair attempts made so far)
    max_iterations       seeded by the app; must equal LoopAgent.max_iterations
    validation_feedback  Validator (baseline) or evaluator (honors); str or JSON-able
    status               Validator (one of STATUS_*)
    final_code           Validator (promotes candidate_code when done)
"""

STATE_ORIGINAL_CODE = "original_code"
STATE_CURRENT_CODE = "current_code"
STATE_ISSUES = "analysis_issues"
STATE_FEEDBACK = "validation_feedback"
STATE_ITERATION = "iteration"
STATE_MAX_ITERATIONS = "max_iterations"
STATE_CANDIDATE = "candidate_code"
STATE_STATUS = "status"
STATE_FINAL_CODE = "final_code"
STATE_LINT_RESULTS = "lint_results"
STATE_ATTEMPT_HISTORY = "attempt_history"
STATUS_IN_PROGRESS = "IN_PROGRESS"
STATUS_FIXED = "FIXED"
STATUS_UNRESOLVED = "UNRESOLVED"
STATE_TEST_RESULTS = "test_results"
STATE_DOCUMENTATION_REPORT = "documentation_report"  # raw Documenter output
STATE_DOCUMENTATION = "documentation"                # README.md content
STATE_DOCUMENTED_CODE = "documented_code"
STATE_CHANGE_SUMMARY = "change_summary"
STATE_DOC_WARNINGS = "documentation_warnings"