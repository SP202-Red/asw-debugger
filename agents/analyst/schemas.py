from typing import Literal

from pydantic import BaseModel, Field


Severity = Literal[
    "CRITICAL",
    "MAJOR",
    "MINOR",
    "STYLE",
]

Category = Literal[
    "syntax",
    "name",
    "logic",
    "edge_case",
    "loop",
    "return_value",
    "type",
    "smell",
    "style",
    "other",
]

Source = Literal[
    "syntax_check",
    "ruff",
    "pylint",
    "pytest",
    "llm",
]


class AnalystIssue(BaseModel):
    line: int | None = None
    symbol: str | None = None
    severity: Severity
    category: Category
    source: Source
    rule: str | None = None
    message: str


class Issue(AnalystIssue):
    id: str


class AnalysisReport(BaseModel):
    issues: list[AnalystIssue] = Field(default_factory=list)
