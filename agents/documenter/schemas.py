# agents/documenter/schemas.py
"""Structured output contract for the Documenter."""

from pydantic import BaseModel, Field


class DocumentationResult(BaseModel):
    """What the Documenter LLM must return."""

    documented_code: str
    readme_md: str
    change_summary: str
    remaining_issues: list[str] = Field(default_factory=list)