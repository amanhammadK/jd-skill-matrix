"""Core immutable data models for jd-skill-matrix."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal

Priority = Literal["required", "preferred"]
CoverageStatus = Literal["covered", "missing"]
BiasSeverity = Literal["high", "medium", "low"]


@dataclass(frozen=True)
class AliasRule:
    """Matching rule for a single skill alias."""

    text: str
    case_sensitive: bool = False
    not_followed_by: tuple[str, ...] = ()
    not_preceded_by: tuple[str, ...] = ()


@dataclass(frozen=True)
class SkillDefinition:
    """Canonical skill entry in the taxonomy."""

    canonical: str
    category: str
    aliases: tuple[AliasRule, ...]

    def alias_strings(self) -> list[str]:
        """Return displayable alias strings."""
        return [alias.text for alias in self.aliases]

    def to_dict(self) -> dict[str, Any]:
        return {
            "canonical": self.canonical,
            "category": self.category,
            "aliases": self.alias_strings(),
        }


@dataclass(frozen=True)
class Evidence:
    """Single auditable piece of evidence where a skill was detected."""

    source: str
    location: str
    section: str
    alias: str
    excerpt: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "source": self.source,
            "location": self.location,
            "section": self.section,
            "alias": self.alias,
            "excerpt": self.excerpt,
        }


@dataclass(frozen=True)
class ExtractedSkill:
    """Canonical skill extracted from a JD or candidate/project profile."""

    skill: str
    category: str
    priority: Priority | None = None
    matched_aliases: tuple[str, ...] = ()
    evidence: tuple[Evidence, ...] = ()

    @property
    def mentions(self) -> int:
        return len(self.evidence)

    def to_dict(self) -> dict[str, Any]:
        data: dict[str, Any] = {
            "skill": self.skill,
            "category": self.category,
            "mentions": self.mentions,
            "matched_aliases": list(self.matched_aliases),
            "evidence": [ev.to_dict() for ev in self.evidence],
        }
        if self.priority is not None:
            data["priority"] = self.priority
        return data


@dataclass(frozen=True)
class BiasFinding:
    """Single fairness or exclusionary-jargon finding in a job description."""

    term: str
    category: str
    severity: BiasSeverity
    line: int
    excerpt: str
    rationale: str
    suggestion: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "term": self.term,
            "category": self.category,
            "severity": self.severity,
            "line": self.line,
            "excerpt": self.excerpt,
            "rationale": self.rationale,
            "suggestion": self.suggestion,
        }


@dataclass(frozen=True)
class BiasReport:
    """Summary of fairness and bias-word findings on a job description."""

    source: str
    status: Literal["pass", "warn", "review"]
    total_findings: int
    by_severity: dict[str, int]
    by_category: dict[str, int]
    findings: tuple[BiasFinding, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        return {
            "source": self.source,
            "status": self.status,
            "total_findings": self.total_findings,
            "by_severity": dict(self.by_severity),
            "by_category": dict(self.by_category),
            "findings": [f.to_dict() for f in self.findings],
        }


@dataclass(frozen=True)
class MatrixRow:
    """One row of the transparent JD-to-profile skill coverage matrix."""

    skill: str
    category: str
    priority: Priority
    status: CoverageStatus
    jd_aliases: tuple[str, ...]
    profile_aliases: tuple[str, ...]
    jd_evidence: tuple[Evidence, ...]
    profile_evidence: tuple[Evidence, ...]

    def to_dict(self) -> dict[str, Any]:
        return {
            "skill": self.skill,
            "category": self.category,
            "priority": self.priority,
            "status": self.status,
            "jd_aliases": list(self.jd_aliases),
            "profile_aliases": list(self.profile_aliases),
            "jd_evidence": [ev.to_dict() for ev in self.jd_evidence],
            "profile_evidence": [ev.to_dict() for ev in self.profile_evidence],
        }


@dataclass(frozen=True)
class CoverageSummary:
    """Deterministic coverage counts and percentages without opaque weights."""

    required_covered: int
    required_total: int
    required_coverage_pct: float
    preferred_covered: int
    preferred_total: int
    preferred_coverage_pct: float
    overall_covered: int
    overall_total: int
    overall_coverage_pct: float

    def to_dict(self) -> dict[str, Any]:
        return {
            "required_covered": self.required_covered,
            "required_total": self.required_total,
            "required_coverage_pct": self.required_coverage_pct,
            "preferred_covered": self.preferred_covered,
            "preferred_total": self.preferred_total,
            "preferred_coverage_pct": self.preferred_coverage_pct,
            "overall_covered": self.overall_covered,
            "overall_total": self.overall_total,
            "overall_coverage_pct": self.overall_coverage_pct,
        }


@dataclass(frozen=True)
class ComparisonResult:
    """Complete comparison report for one job description and one profile."""

    jd_source: str
    profile_source: str
    profile_label: str
    summary: CoverageSummary
    matrix: tuple[MatrixRow, ...]
    required_gaps: tuple[str, ...]
    preferred_gaps: tuple[str, ...]
    additional_profile_skills: tuple[ExtractedSkill, ...] = field(default_factory=tuple)
    bias_report: BiasReport | None = None

    def to_dict(self) -> dict[str, Any]:
        data: dict[str, Any] = {
            "jd_source": self.jd_source,
            "profile_source": self.profile_source,
            "profile_label": self.profile_label,
            "summary": self.summary.to_dict(),
            "required_gaps": list(self.required_gaps),
            "preferred_gaps": list(self.preferred_gaps),
            "matrix": [row.to_dict() for row in self.matrix],
            "additional_profile_skills": [s.to_dict() for s in self.additional_profile_skills],
        }
        if self.bias_report is not None:
            data["bias_report"] = self.bias_report.to_dict()
        return data


@dataclass(frozen=True)
class BatchComparisonResult:
    """Side-by-side comparison of one job description against multiple profiles."""

    jd_source: str
    jd_skills: tuple[ExtractedSkill, ...]
    comparisons: tuple[ComparisonResult, ...]
    bias_report: BiasReport | None = None

    def to_dict(self) -> dict[str, Any]:
        data: dict[str, Any] = {
            "jd_source": self.jd_source,
            "jd_skill_count": len(self.jd_skills),
            "jd_skills": [s.to_dict() for s in self.jd_skills],
            "comparisons": [c.to_dict() for c in self.comparisons],
        }
        if self.bias_report is not None:
            data["bias_report"] = self.bias_report.to_dict()
        return data
