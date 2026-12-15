"""Transparent coverage matrix builder and single/multi-profile comparator."""

from __future__ import annotations

from pathlib import Path

from .bias import analyze_jd_bias
from .extractor import (
    extract_jd_file,
    extract_jd_skills,
    extract_profile_file,
    extract_profile_skills_from_text,
)
from .models import (
    BatchComparisonResult,
    BiasReport,
    ComparisonResult,
    CoverageSummary,
    ExtractedSkill,
    MatrixRow,
)
from .taxonomy import SkillTaxonomy, default_taxonomy


def _pct(covered: int, total: int) -> float:
    if total == 0:
        return 100.0
    return round((covered / total) * 100.0, 1)


def build_comparison(
    *,
    jd_source: str,
    jd_skills: list[ExtractedSkill],
    profile_source: str,
    profile_label: str,
    profile_skills: list[ExtractedSkill],
    bias_report: BiasReport | None = None,
) -> ComparisonResult:
    """Compare extracted JD skills against extracted profile skills."""
    profile_map = {skill.skill: skill for skill in profile_skills}
    jd_skill_names = {skill.skill for skill in jd_skills}

    rows: list[MatrixRow] = []
    required_total = 0
    required_covered = 0
    preferred_total = 0
    preferred_covered = 0
    required_gaps: list[str] = []
    preferred_gaps: list[str] = []

    for jd_skill in jd_skills:
        priority = jd_skill.priority or "required"
        matched = profile_map.get(jd_skill.skill)
        is_covered = matched is not None

        if priority == "required":
            required_total += 1
            if is_covered:
                required_covered += 1
            else:
                required_gaps.append(jd_skill.skill)
        else:
            preferred_total += 1
            if is_covered:
                preferred_covered += 1
            else:
                preferred_gaps.append(jd_skill.skill)

        rows.append(
            MatrixRow(
                skill=jd_skill.skill,
                category=jd_skill.category,
                priority=priority,
                status="covered" if is_covered else "missing",
                jd_aliases=jd_skill.matched_aliases,
                profile_aliases=matched.matched_aliases if matched else (),
                jd_evidence=jd_skill.evidence,
                profile_evidence=matched.evidence if matched else (),
            )
        )

    overall_total = required_total + preferred_total
    overall_covered = required_covered + preferred_covered

    summary = CoverageSummary(
        required_covered=required_covered,
        required_total=required_total,
        required_coverage_pct=_pct(required_covered, required_total),
        preferred_covered=preferred_covered,
        preferred_total=preferred_total,
        preferred_coverage_pct=_pct(preferred_covered, preferred_total),
        overall_covered=overall_covered,
        overall_total=overall_total,
        overall_coverage_pct=_pct(overall_covered, overall_total),
    )

    additional = tuple(
        sorted(
            (s for s in profile_skills if s.skill not in jd_skill_names),
            key=lambda s: (s.category, s.skill.lower()),
        )
    )

    return ComparisonResult(
        jd_source=jd_source,
        profile_source=profile_source,
        profile_label=profile_label,
        summary=summary,
        matrix=tuple(rows),
        required_gaps=tuple(required_gaps),
        preferred_gaps=tuple(preferred_gaps),
        additional_profile_skills=additional,
        bias_report=bias_report,
    )


def compare_texts(
    jd_text: str,
    profile_text: str,
    *,
    jd_source: str = "<jd>",
    profile_source: str = "<profile>",
    profile_label: str = "profile",
    taxonomy: SkillTaxonomy | None = None,
    include_bias_check: bool = True,
) -> ComparisonResult:
    """Compare raw JD text and raw profile text in memory."""
    tax = taxonomy or default_taxonomy()
    jd_skills = extract_jd_skills(jd_text, source=jd_source, taxonomy=tax)
    profile_skills = extract_profile_skills_from_text(
        profile_text,
        source=profile_source,
        taxonomy=tax,
    )
    bias_report = analyze_jd_bias(jd_text, source=jd_source) if include_bias_check else None
    return build_comparison(
        jd_source=jd_source,
        jd_skills=jd_skills,
        profile_source=profile_source,
        profile_label=profile_label,
        profile_skills=profile_skills,
        bias_report=bias_report,
    )


def compare_files(
    jd_path: str | Path,
    profile_paths: list[str | Path],
    *,
    taxonomy: SkillTaxonomy | None = None,
    include_bias_check: bool = True,
) -> ComparisonResult | BatchComparisonResult:
    """Compare one JD file against one or more profile files (Markdown, TXT, or JSON)."""
    if not profile_paths:
        raise ValueError("At least one profile path is required.")

    tax = taxonomy or default_taxonomy()
    jd_text, jd_skills = extract_jd_file(jd_path, taxonomy=tax)
    bias_report = analyze_jd_bias(jd_text, source=str(jd_path)) if include_bias_check else None

    if len(profile_paths) == 1:
        p_path = profile_paths[0]
        label, profile_skills = extract_profile_file(p_path, taxonomy=tax)
        return build_comparison(
            jd_source=str(jd_path),
            jd_skills=jd_skills,
            profile_source=str(p_path),
            profile_label=label,
            profile_skills=profile_skills,
            bias_report=bias_report,
        )

    comparisons: list[ComparisonResult] = []
    for p_path in profile_paths:
        label, profile_skills = extract_profile_file(p_path, taxonomy=tax)
        comparisons.append(
            build_comparison(
                jd_source=str(jd_path),
                jd_skills=jd_skills,
                profile_source=str(p_path),
                profile_label=label,
                profile_skills=profile_skills,
                bias_report=None,
            )
        )

    # Sort multi-profile comparisons transparently by required coverage, then preferred coverage.
    comparisons.sort(
        key=lambda c: (
            -c.summary.required_coverage_pct,
            -c.summary.preferred_coverage_pct,
            c.profile_label.lower(),
        )
    )

    return BatchComparisonResult(
        jd_source=str(jd_path),
        jd_skills=tuple(jd_skills),
        comparisons=tuple(comparisons),
        bias_report=bias_report,
    )
