"""Tests for JD fairness/bias checking, coverage matrix, and CLI subcommands."""

from __future__ import annotations

import json
from pathlib import Path

from jd_skill_matrix.bias import analyze_jd_bias
from jd_skill_matrix.cli import main
from jd_skill_matrix.matrix import compare_files, compare_texts


def test_bias_analyzer_flags_exclusionary_and_coded_terms() -> None:
    jd = """# Backend Rockstar Needed
We are looking for a digital native and 10x engineer to join our team.
Must be a native English speaker from an Ivy League university.
We work hard, play hard and need someone with thick skin for culture fit.
"""
    report = analyze_jd_bias(jd, source="biased_jd.md")
    assert report.status == "review"
    assert report.by_severity["high"] >= 4
    flagged_terms = {f.term.lower() for f in report.findings}
    assert "rockstar" in flagged_terms
    assert "digital native" in flagged_terms
    assert "10x engineer" in flagged_terms
    assert "ivy league" in flagged_terms
    assert "culture fit" in flagged_terms
    assert all(f.suggestion and f.rationale and f.line > 0 for f in report.findings)


def test_bias_analyzer_passes_clean_jd() -> None:
    jd = """# Senior Backend Engineer
## Required Qualifications
- 4+ years building APIs in Python and PostgreSQL.
- Experience operating services on Kubernetes with automated testing.

## Preferred Qualifications
- Familiarity with Terraform or OpenTelemetry.
"""
    report = analyze_jd_bias(jd, source="clean_jd.md")
    assert report.status == "pass"
    assert report.total_findings == 0
    assert report.findings == ()


def test_compare_texts_builds_matrix_and_exact_gaps() -> None:
    jd = """## Required Skills
- Python (py)
- PostgreSQL (pg)
- Kubernetes (k8s)
- Terraform

## Nice to Have
- GraphQL
- Apache Kafka
"""
    profile = """# Candidate Portfolio
Built APIs using Python3, Postgres, and k8s.
Also shipped GraphQL gateways and Redis caches.
"""
    result = compare_texts(jd, profile, jd_source="jd.md", profile_source="cand.md")
    assert result.summary.required_covered == 3
    assert result.summary.required_total == 4
    assert result.summary.required_coverage_pct == 75.0
    assert result.summary.preferred_covered == 1
    assert result.summary.preferred_total == 2
    assert result.summary.preferred_coverage_pct == 50.0

    assert result.required_gaps == ("Terraform",)
    assert result.preferred_gaps == ("Apache Kafka",)
    assert any(s.skill == "Redis" for s in result.additional_profile_skills)

    by_skill = {row.skill: row for row in result.matrix}
    assert by_skill["Kubernetes"].status == "covered"
    assert by_skill["Kubernetes"].jd_evidence
    assert by_skill["Kubernetes"].profile_evidence
    assert by_skill["Terraform"].status == "missing"
    assert by_skill["Terraform"].profile_evidence == ()


def test_multi_profile_batch_comparison_sorts_by_required_coverage(tmp_path: Path) -> None:
    jd_path = tmp_path / "jd.md"
    jd_path.write_text(
        "## Required\n- Python\n- PostgreSQL\n- Docker\n## Preferred\n- Redis\n",
        encoding="utf-8",
    )
    p1 = tmp_path / "alice.md"
    p1.write_text("Skills: Python, Docker\n", encoding="utf-8")
    p2 = tmp_path / "bob.json"
    p2.write_text(
        json.dumps({"name": "Bob", "skills": ["py", "pg", "docker", "redis"]}),
        encoding="utf-8",
    )

    batch = compare_files(jd_path, [p1, p2])
    assert batch.comparisons[0].profile_label == "Bob"
    assert batch.comparisons[0].summary.required_coverage_pct == 100.0
    assert batch.comparisons[1].profile_label == "alice"
    assert batch.comparisons[1].required_gaps == ("PostgreSQL",)


def test_cli_compare_json_and_fail_under_exit_codes(tmp_path: Path, capsys) -> None:
    jd_path = tmp_path / "jd.md"
    jd_path.write_text(
        "# Backend Ninja\n## Required\n- Python\n- Kubernetes\n## Preferred\n- Kafka\n",
        encoding="utf-8",
    )
    profile_path = tmp_path / "profile.md"
    profile_path.write_text("Built services with py and Docker.\n", encoding="utf-8")

    rc = main(["compare", str(jd_path), str(profile_path), "--format", "json"])
    assert rc == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["summary"]["required_coverage_pct"] == 50.0
    assert payload["required_gaps"] == ["Kubernetes"]
    assert payload["preferred_gaps"] == ["Apache Kafka"]
    assert payload["bias_report"]["status"] == "review"

    # Fail-under gate triggers exit code 2.
    rc_fail = main(
        [
            "compare",
            str(jd_path),
            str(profile_path),
            "--format",
            "table",
            "--fail-under",
            "80",
            "--no-bias-check",
        ]
    )
    assert rc_fail == 2
    table_out = capsys.readouterr().out
    assert "Required Gaps:  Kubernetes" in table_out
    assert "JD Fairness" not in table_out


def test_cli_extract_markdown_and_json(tmp_path: Path, capsys) -> None:
    jd_path = tmp_path / "jd.md"
    jd_path.write_text("## Required\n- py\n## Bonus\n- gha\n", encoding="utf-8")

    rc = main(["extract", str(jd_path), "--mode", "jd", "--format", "json"])
    assert rc == 0
    data = json.loads(capsys.readouterr().out)
    assert data["skill_count"] == 2
    priorities = {item["skill"]: item["priority"] for item in data["skills"]}
    assert priorities == {"Python": "required", "GitHub Actions": "preferred"}

    rc_md = main(["extract", str(jd_path), "--mode", "jd", "--format", "markdown"])
    assert rc_md == 0
    md_out = capsys.readouterr().out
    assert "# Extracted Skills (jd)" in md_out
    assert "| Python |" in md_out


def test_cli_bias_check_and_fail_on_high(tmp_path: Path, capsys) -> None:
    jd_path = tmp_path / "jd.md"
    jd_path.write_text("Seeking a rockstar engineer for our team.\n", encoding="utf-8")

    rc = main(["bias-check", str(jd_path), "--format", "json", "--fail-on-high"])
    assert rc == 2
    data = json.loads(capsys.readouterr().out)
    assert data["status"] == "review"
    assert data["by_severity"]["high"] == 1


def test_cli_taxonomy_and_error_handling(tmp_path: Path, capsys) -> None:
    rc = main(["taxonomy", "--search", "postgres", "--format", "json"])
    assert rc == 0
    data = json.loads(capsys.readouterr().out)
    assert data["skill_count"] == 1
    assert data["skills"][0]["canonical"] == "PostgreSQL"

    # Missing file returns exit code 1 with clean stderr message.
    rc_err = main(["compare", str(tmp_path / "missing.md"), str(tmp_path / "p.md")])
    assert rc_err == 1
    assert "error:" in capsys.readouterr().err

    # Out-of-range --fail-under returns exit code 1.
    jd_path = tmp_path / "jd.md"
    jd_path.write_text("Python\n", encoding="utf-8")
    rc_bad = main(["compare", str(jd_path), str(jd_path), "--fail-under", "150"])
    assert rc_bad == 1
    assert "between 0 and 100" in capsys.readouterr().err
