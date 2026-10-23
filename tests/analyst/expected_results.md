# Analyst Agent – Expected Results

| File | Line | Category | Expected source | Expected severity |
|---|---|---|---|---|
| syntax_error.py | 1 | syntax | syntax_check | CRITICAL |
| undefined_variable.py | 5 | name | ruff (F821) / pylint (E0602) | MAJOR or higher |
| logic_bug.py | 4 | logic | ruff (PLR1730) / pylint (R1730) flag the pattern; llm should identify the wrong comparison | MAJOR |
| edge_case.py | 2 | edge_case | llm | MINOR or MAJOR |
| clean_code.py | none | none | none | No issues above STYLE |
| infinite_loop.py | 2 | loop | llm | MAJOR |
| missing_return.py | 1 | return_value | pylint (R1710) / llm | MAJOR |
| type_error.py | 2 | type | llm | MAJOR |
| unused_import.py | 1 | smell | ruff (F401) / pylint (W0611) | STYLE or MINOR |
| multiple_bugs.py | 3 and 5 | edge_case + name | llm + ruff (F821) | MAJOR (both reported) |
| empty.py | none | none | none | No issues, no crash |

Note: C0114/C0116 (missing docstrings) and C0304 (final newline) on bug samples are expected style noise.