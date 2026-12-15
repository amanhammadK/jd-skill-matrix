"""Tests for JD and profile skill extraction, disambiguation, and priority classification."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from jd_skill_matrix.extractor import (
    extract_jd_skills,
    extract_profile_file,
    extract_profile_skills_from_json,
    extract_profile_skills_from_text,
)


def test_jd_separates_required_and_preferred_sections() -> None:
    jd = """# Senior Backend Engineer

## Required Qualifications
- 4+ years building backend services in py and Go
- Strong experience with pg and k8s

## Preferred Qualifications
- Experience with Kafka and GraphQL
- Familiarity with Terraform

## Benefits
- Competitive compensation and Rust-free vacation policy
"""
    skills = extract_jd_skills(jd, source="jd.md")
    by_name = {s.skill: s for s in skills}

    assert by_name["Python"].priority == "required"
    assert "py" in by_name["Python"].matched_aliases
    assert by_name["Go"].priority == "required"
    assert by_name["PostgreSQL"].priority == "required"
    assert "pg" in by_name["PostgreSQL"].matched_aliases
    assert by_name["Kubernetes"].priority == "required"
    assert "k8s" in by_name["Kubernetes"].matched_aliases

    assert by_name["Apache Kafka"].priority == "preferred"
    assert by_name["GraphQL"].priority == "preferred"
    assert by_name["Terraform"].priority == "preferred"

    # Benefits section should be ignored for JD skill extraction.
    assert "Rust" not in by_name


def test_inline_preferred_cue_and_required_precedence() -> None:
    jd = """## Technical Requirements
- Strong Python and PostgreSQL skills
- Experience with Redis (nice to have)
- Helm charts would be a plus

## Bonus Points
- Python scripting for internal tooling
"""
    skills = extract_jd_skills(jd, source="inline.md")
    by_name = {s.skill: s for s in skills}

    # Python appears in both Required and Bonus Points -> required wins, 2 evidence items kept.
    assert by_name["Python"].priority == "required"
    assert by_name["Python"].mentions == 2
    assert by_name["PostgreSQL"].priority == "required"
    assert by_name["Redis"].priority == "preferred"
    assert by_name["Helm"].priority == "preferred"


def test_boundary_and_disambiguation_prevent_false_positives() -> None:
    text = """
    We go to production weekly and Go beyond expectations for customers.
    Our team builds JavaScript and React Native apps using C++ and NoSQL stores.
    We invest heavily in R&D and C-level executive alignment.
    """
    skills = extract_profile_skills_from_text(text, source="prose.txt")
    names = {s.skill for s in skills}

    assert "JavaScript" in names
    assert "Java" not in names
    assert "React Native" in names
    assert "React" not in names
    assert "C++" in names
    assert "C" not in names
    assert "NoSQL" in names
    assert "SQL" not in names
    assert "Go" not in names
    assert "R" not in names


def test_profile_extraction_from_structured_json(tmp_path: Path) -> None:
    profile_data = {
        "name": "Samira Patel",
        "skills": ["py", "postgres", "k8s"],
        "projects": [
            {
                "name": "Telemetry Pipeline",
                "stack": ["otel", "Prometheus", "Grafana"],
                "summary": "Migrated services to Docker and GitHub Actions.",
            }
        ],
    }
    label, skills = extract_profile_skills_from_json(profile_data, source="samira.json")
    assert label == "Samira Patel"
    by_name = {s.skill: s for s in skills}

    assert by_name["Python"].evidence[0].location == "$.skills[0]"
    assert by_name["PostgreSQL"].evidence[0].location == "$.skills[1]"
    assert by_name["Kubernetes"].evidence[0].location == "$.skills[2]"
    assert by_name["OpenTelemetry"].evidence[0].location == "$.projects[0].stack[0]"
    assert by_name["GitHub Actions"].evidence[0].location == "$.projects[0].summary"

    # Also test file loader auto-detection for JSON.
    json_path = tmp_path / "samira.json"
    json_path.write_text(json.dumps(profile_data), encoding="utf-8")
    loaded_label, loaded_skills = extract_profile_file(json_path)
    assert loaded_label == "Samira Patel"
    assert len(loaded_skills) == len(skills)


def test_extract_profile_file_invalid_json_raises(tmp_path: Path) -> None:
    broken = tmp_path / "broken.json"
    broken.write_text("{bad json", encoding="utf-8")
    with pytest.raises(ValueError, match="Invalid JSON"):
        extract_profile_file(broken)
