"""Additional edge-case tests for headings, empty inputs, formatters, and CLI flags."""

from __future__ import annotations

import json
from pathlib import Path

from jd_skill_matrix.cli import main
from jd_skill_matrix.extractor import extract_jd_skills
from jd_skill_matrix.formatters import format_comparison, format_taxonomy
from jd_skill_matrix.matrix import compare_texts
from jd_skill_matrix.taxonomy import default_taxonomy


def test_setext_and_bold_headings_classify_required_and_preferred() -> None:
    jd = """Required Skills
---------------
- Experience with C, Go, and R in production systems

**Nice to Have**
- Experience with Playwright and OpenTelemetry
"""
    skills = extract_jd_skills(jd, source="headings.md")
    by_name = {s.skill: s for s in skills}

    assert by_name["C"].priority == "required"
    assert by_name["Go"].priority == "required"
    assert by_name["R"].priority == "required"
    assert by_name["Playwright"].priority == "preferred"
    assert by_name["OpenTelemetry"].priority == "preferred"


def test_empty_jd_produces_clean_zero_division_safe_summary() -> None:
    result = compare_texts(
        "We value clear communication and collaborative planning.",
        "Built distributed systems with Python and Docker.",
        include_bias_check=True,
    )
    assert result.summary.required_total == 0
    assert result.summary.required_coverage_pct == 100.0
    assert result.summary.overall_total == 0
    assert result.matrix == ()
    assert result.required_gaps == ()
    assert len(result.additional_profile_skills) >= 2

    md = format_comparison(result, fmt="markdown")
    assert "No taxonomy skills detected" in md
    tbl = format_comparison(result, fmt="table")
    assert "No taxonomy skills detected" in tbl


def test_cli_batch_markdown_and_custom_taxonomy(tmp_path: Path, capsys) -> None:
    tax_path = tmp_path / "tax.json"
    tax_path.write_text(
        json.dumps(
            {
                "skills": [
                    {"canonical": "Polars", "category": "data_ml", "aliases": ["polars"]},
                ]
            }
        ),
        encoding="utf-8",
    )
    jd_path = tmp_path / "jd.md"
    jd_path.write_text("## Required\n- Polars\n- Python\n", encoding="utf-8")
    p1 = tmp_path / "p1.md"
    p1.write_text("Uses Python and Polars daily.\n", encoding="utf-8")
    p2 = tmp_path / "p2.md"
    p2.write_text("Uses Python only.\n", encoding="utf-8")

    rc = main(
        [
            "compare",
            str(jd_path),
            str(p1),
            str(p2),
            "--taxonomy",
            str(tax_path),
            "--format",
            "markdown",
            "--fail-under",
            "100",
        ]
    )
    assert rc == 0
    out = capsys.readouterr().out
    assert "# Multi-Profile Skill Coverage Matrix" in out
    assert "| Polars | required | covered | gap |" in out


def test_cli_batch_fail_under_returns_two_when_no_profile_meets_threshold(
    tmp_path: Path, capsys
) -> None:
    jd_path = tmp_path / "jd.md"
    jd_path.write_text("## Required\n- Python\n- Kubernetes\n- Terraform\n", encoding="utf-8")
    p1 = tmp_path / "p1.md"
    p1.write_text("Python\n", encoding="utf-8")
    p2 = tmp_path / "p2.md"
    p2.write_text("Kubernetes\n", encoding="utf-8")

    rc = main(["compare", str(jd_path), str(p1), str(p2), "--fail-under", "50"])
    assert rc == 2
    out = capsys.readouterr().out
    assert "Side-by-Side Skill Matrix:" in out


def test_format_taxonomy_markdown_and_table() -> None:
    defs = default_taxonomy().filter(search="k8s")
    md = format_taxonomy(defs, fmt="markdown")
    tbl = format_taxonomy(defs, fmt="table")
    assert "| Kubernetes | cloud_infra |" in md
    assert "Kubernetes" in tbl
