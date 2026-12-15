"""Output formatters (ASCII table, Markdown, and JSON) for jd-skill-matrix."""

from __future__ import annotations

import json
from typing import Any, Literal

from .models import (
    BatchComparisonResult,
    BiasReport,
    ComparisonResult,
    ExtractedSkill,
    SkillDefinition,
)

OutputFormat = Literal["table", "markdown", "json"]


def _ascii_table(headers: list[str], rows: list[list[str]]) -> str:
    widths = [len(h) for h in headers]
    for row in rows:
        for idx, cell in enumerate(row):
            widths[idx] = max(widths[idx], len(cell))

    def _fmt_row(values: list[str]) -> str:
        return " | ".join(val.ljust(widths[i]) for i, val in enumerate(values))

    sep = "-+-".join("-" * w for w in widths)
    lines = [_fmt_row(headers), sep]
    for row in rows:
        lines.append(_fmt_row(row))
    return "\n".join(lines)


def _md_escape(value: str) -> str:
    return value.replace("|", r"\|").replace("\n", " ")


def _md_table(headers: list[str], rows: list[list[str]]) -> str:
    lines = [
        "| " + " | ".join(_md_escape(h) for h in headers) + " |",
        "| " + " | ".join("---" for _ in headers) + " |",
    ]
    for row in rows:
        lines.append("| " + " | ".join(_md_escape(cell) for cell in row) + " |")
    return "\n".join(lines)


def _truncate(text: str, limit: int = 64) -> str:
    if len(text) <= limit:
        return text
    return text[: limit - 3].rstrip() + "..."


def _to_json(payload: Any) -> str:
    return json.dumps(payload, indent=2, ensure_ascii=False)


def format_comparison(
    result: ComparisonResult | BatchComparisonResult,
    fmt: OutputFormat = "table",
) -> str:
    """Render a single or multi-profile comparison report."""
    if fmt == "json":
        return _to_json(result.to_dict())
    if isinstance(result, BatchComparisonResult):
        return _format_batch_markdown(result) if fmt == "markdown" else _format_batch_table(result)
    return _format_single_markdown(result) if fmt == "markdown" else _format_single_table(result)


def _format_single_table(result: ComparisonResult) -> str:
    s = result.summary
    lines: list[str] = [
        f"JD:      {result.jd_source}",
        f"Profile: {result.profile_label} ({result.profile_source})",
        "",
        "Coverage Summary:",
        f"  Required:  {s.required_covered}/{s.required_total} ({s.required_coverage_pct:.1f}%)",
        f"  Preferred: {s.preferred_covered}/{s.preferred_total} ({s.preferred_coverage_pct:.1f}%)",
        f"  Overall:   {s.overall_covered}/{s.overall_total} ({s.overall_coverage_pct:.1f}%)",
        "",
    ]

    if result.matrix:
        rows: list[list[str]] = []
        for row in result.matrix:
            jd_ev = (
                f"{row.jd_evidence[0].location}: {_truncate(row.jd_evidence[0].excerpt, 48)}"
                if row.jd_evidence
                else "-"
            )
            prof_ev = (
                f"{row.profile_evidence[0].location}: "
                f"{_truncate(row.profile_evidence[0].excerpt, 48)}"
                if row.profile_evidence
                else "-"
            )
            rows.append(
                [
                    row.skill,
                    row.category,
                    row.priority,
                    row.status.upper(),
                    jd_ev,
                    prof_ev,
                ]
            )
        lines.append("Skill Coverage Matrix:")
        lines.append(
            _ascii_table(
                ["Skill", "Category", "Priority", "Status", "JD Evidence", "Profile Evidence"],
                rows,
            )
        )
    else:
        lines.append("Skill Coverage Matrix: No taxonomy skills detected in JD.")

    lines.append("")
    lines.append(
        "Required Gaps:  " + (", ".join(result.required_gaps) if result.required_gaps else "None")
    )
    lines.append(
        "Preferred Gaps: " + (", ".join(result.preferred_gaps) if result.preferred_gaps else "None")
    )
    if result.additional_profile_skills:
        extras = ", ".join(skill.skill for skill in result.additional_profile_skills)
        lines.append(f"Additional Profile Skills: {extras}")

    if result.bias_report is not None:
        lines.append("")
        lines.append(format_bias_report(result.bias_report, fmt="table"))

    return "\n".join(lines)


def _format_single_markdown(result: ComparisonResult) -> str:
    s = result.summary
    lines: list[str] = [
        "# Skill Coverage Matrix",
        "",
        f"- **Job Description:** `{result.jd_source}`",
        f"- **Profile:** `{result.profile_label}` (`{result.profile_source}`)",
        f"- **Required Coverage:** {s.required_covered}/{s.required_total} "
        f"({s.required_coverage_pct:.1f}%)",
        f"- **Preferred Coverage:** {s.preferred_covered}/{s.preferred_total} "
        f"({s.preferred_coverage_pct:.1f}%)",
        f"- **Overall Coverage:** {s.overall_covered}/{s.overall_total} "
        f"({s.overall_coverage_pct:.1f}%)",
        "",
    ]

    if result.matrix:
        rows: list[list[str]] = []
        for row in result.matrix:
            jd_ev = (
                f"{row.jd_evidence[0].location}: {_truncate(row.jd_evidence[0].excerpt, 60)}"
                if row.jd_evidence
                else "-"
            )
            prof_ev = (
                f"{row.profile_evidence[0].location}: "
                f"{_truncate(row.profile_evidence[0].excerpt, 60)}"
                if row.profile_evidence
                else "-"
            )
            rows.append(
                [
                    row.skill,
                    row.category,
                    row.priority,
                    row.status,
                    jd_ev,
                    prof_ev,
                ]
            )
        lines.append("## Matrix")
        lines.append("")
        lines.append(
            _md_table(
                ["Skill", "Category", "Priority", "Status", "JD Evidence", "Profile Evidence"],
                rows,
            )
        )
    else:
        lines.append("_No taxonomy skills detected in the job description._")

    lines.extend(
        [
            "",
            "## Gaps",
            "",
            "- **Required Gaps:** "
            + (", ".join(result.required_gaps) if result.required_gaps else "None"),
            "- **Preferred Gaps:** "
            + (", ".join(result.preferred_gaps) if result.preferred_gaps else "None"),
        ]
    )

    if result.additional_profile_skills:
        extras = ", ".join(skill.skill for skill in result.additional_profile_skills)
        lines.append(f"- **Additional Profile Skills:** {extras}")

    if result.bias_report is not None:
        lines.append("")
        lines.append(format_bias_report(result.bias_report, fmt="markdown"))

    return "\n".join(lines)


def _format_batch_table(result: BatchComparisonResult) -> str:
    lines: list[str] = [
        f"JD: {result.jd_source} ({len(result.jd_skills)} skills extracted)",
        "",
        "Profile Summary:",
    ]
    summary_rows: list[list[str]] = []
    for comp in result.comparisons:
        s = comp.summary
        summary_rows.append(
            [
                comp.profile_label,
                f"{s.required_covered}/{s.required_total} ({s.required_coverage_pct:.1f}%)",
                f"{s.preferred_covered}/{s.preferred_total} ({s.preferred_coverage_pct:.1f}%)",
                ", ".join(comp.required_gaps) if comp.required_gaps else "None",
            ]
        )
    lines.append(_ascii_table(["Profile", "Required", "Preferred", "Required Gaps"], summary_rows))

    if result.jd_skills:
        lines.append("")
        lines.append("Side-by-Side Skill Matrix:")
        headers = ["Skill", "Priority"] + [c.profile_label for c in result.comparisons]
        status_by_profile = [
            {row.skill: row.status for row in comp.matrix} for comp in result.comparisons
        ]
        matrix_rows: list[list[str]] = []
        for jd_skill in result.jd_skills:
            row_cells = [jd_skill.skill, jd_skill.priority or "required"]
            for mapping in status_by_profile:
                row_cells.append("COVERED" if mapping.get(jd_skill.skill) == "covered" else "GAP")
            matrix_rows.append(row_cells)
        lines.append(_ascii_table(headers, matrix_rows))

    if result.bias_report is not None:
        lines.append("")
        lines.append(format_bias_report(result.bias_report, fmt="table"))

    return "\n".join(lines)


def _format_batch_markdown(result: BatchComparisonResult) -> str:
    lines: list[str] = [
        "# Multi-Profile Skill Coverage Matrix",
        "",
        f"- **Job Description:** `{result.jd_source}` ({len(result.jd_skills)} skills)",
        "",
        "## Profile Summary",
        "",
    ]
    summary_rows: list[list[str]] = []
    for comp in result.comparisons:
        s = comp.summary
        summary_rows.append(
            [
                comp.profile_label,
                f"{s.required_covered}/{s.required_total} ({s.required_coverage_pct:.1f}%)",
                f"{s.preferred_covered}/{s.preferred_total} ({s.preferred_coverage_pct:.1f}%)",
                ", ".join(comp.required_gaps) if comp.required_gaps else "None",
            ]
        )
    lines.append(_md_table(["Profile", "Required", "Preferred", "Required Gaps"], summary_rows))

    if result.jd_skills:
        lines.extend(["", "## Side-by-Side Matrix", ""])
        headers = ["Skill", "Priority"] + [c.profile_label for c in result.comparisons]
        status_by_profile = [
            {row.skill: row.status for row in comp.matrix} for comp in result.comparisons
        ]
        matrix_rows: list[list[str]] = []
        for jd_skill in result.jd_skills:
            row_cells = [jd_skill.skill, jd_skill.priority or "required"]
            for mapping in status_by_profile:
                row_cells.append("covered" if mapping.get(jd_skill.skill) == "covered" else "gap")
            matrix_rows.append(row_cells)
        lines.append(_md_table(headers, matrix_rows))

    if result.bias_report is not None:
        lines.append("")
        lines.append(format_bias_report(result.bias_report, fmt="markdown"))

    return "\n".join(lines)


def format_extracted_skills(
    skills: list[ExtractedSkill],
    *,
    source: str,
    mode: str,
    fmt: OutputFormat = "table",
) -> str:
    """Render extracted skills from a single JD or profile."""
    if fmt == "json":
        return _to_json(
            {
                "source": source,
                "mode": mode,
                "skill_count": len(skills),
                "skills": [s.to_dict() for s in skills],
            }
        )

    headers = (
        ["Skill", "Category", "Priority", "Aliases", "Mentions", "Sample Evidence"]
        if mode == "jd"
        else ["Skill", "Category", "Aliases", "Mentions", "Sample Evidence"]
    )
    rows: list[list[str]] = []
    for skill in skills:
        ev = (
            f"{skill.evidence[0].location}: {_truncate(skill.evidence[0].excerpt, 55)}"
            if skill.evidence
            else "-"
        )
        aliases = ", ".join(skill.matched_aliases)
        if mode == "jd":
            rows.append(
                [
                    skill.skill,
                    skill.category,
                    skill.priority or "required",
                    aliases,
                    str(skill.mentions),
                    ev,
                ]
            )
        else:
            rows.append([skill.skill, skill.category, aliases, str(skill.mentions), ev])

    if fmt == "markdown":
        lines = [
            f"# Extracted Skills ({mode})",
            "",
            f"- **Source:** `{source}`",
            f"- **Detected Skills:** {len(skills)}",
            "",
        ]
        lines.append(_md_table(headers, rows) if rows else "_No taxonomy skills detected._")
        return "\n".join(lines)

    lines = [f"Source: {source} (mode: {mode}, detected: {len(skills)})", ""]
    lines.append(_ascii_table(headers, rows) if rows else "No taxonomy skills detected.")
    return "\n".join(lines)


def format_bias_report(report: BiasReport, fmt: OutputFormat = "table") -> str:
    """Render a JD fairness and exclusionary-jargon audit report."""
    if fmt == "json":
        return _to_json(report.to_dict())

    if fmt == "markdown":
        lines = [
            "## JD Fairness and Bias Check",
            "",
            f"- **Source:** `{report.source}`",
            f"- **Status:** `{report.status}` ({report.total_findings} findings: "
            f"high={report.by_severity['high']}, medium={report.by_severity['medium']}, "
            f"low={report.by_severity['low']})",
            "",
        ]
        if report.findings:
            rows = [
                [
                    str(f.line),
                    f.severity,
                    f.category,
                    f.term,
                    f.suggestion,
                ]
                for f in report.findings
            ]
            lines.append(_md_table(["Line", "Severity", "Category", "Term", "Suggestion"], rows))
        else:
            lines.append("_No bias-coded terms or exclusionary jargon detected._")
        return "\n".join(lines)

    lines = [
        f"JD Fairness & Bias Check ({report.source}): status={report.status.upper()} "
        f"(total={report.total_findings}, high={report.by_severity['high']}, "
        f"medium={report.by_severity['medium']}, low={report.by_severity['low']})"
    ]
    if report.findings:
        rows = [
            [
                str(f.line),
                f.severity.upper(),
                f.category,
                f.term,
                _truncate(f.suggestion, 64),
            ]
            for f in report.findings
        ]
        lines.append(_ascii_table(["Line", "Severity", "Category", "Term", "Suggestion"], rows))
    else:
        lines.append("  No bias-coded terms or exclusionary jargon detected.")
    return "\n".join(lines)


def format_taxonomy(
    definitions: list[SkillDefinition],
    fmt: OutputFormat = "table",
) -> str:
    """Render canonical skill taxonomy definitions."""
    if fmt == "json":
        return _to_json(
            {
                "skill_count": len(definitions),
                "categories": sorted({d.category for d in definitions}),
                "skills": [d.to_dict() for d in definitions],
            }
        )

    rows = [[d.canonical, d.category, ", ".join(d.alias_strings())] for d in definitions]
    headers = ["Canonical Skill", "Category", "Aliases"]

    if fmt == "markdown":
        lines = [f"# Skill Taxonomy ({len(definitions)} skills)", ""]
        lines.append(_md_table(headers, rows) if rows else "_No matching skills found._")
        return "\n".join(lines)

    lines = [f"Skill Taxonomy ({len(definitions)} skills)", ""]
    lines.append(_ascii_table(headers, rows) if rows else "No matching skills found.")
    return "\n".join(lines)
