"""Tests for canonical skill taxonomy and custom JSON taxonomy loading."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from jd_skill_matrix.taxonomy import TaxonomyError, default_taxonomy, load_taxonomy


def test_canonical_alias_resolution() -> None:
    tax = default_taxonomy()
    assert tax.resolve_alias("k8s") is not None
    assert tax.resolve_alias("k8s").canonical == "Kubernetes"
    assert tax.resolve_alias("py").canonical == "Python"
    assert tax.resolve_alias("pg").canonical == "PostgreSQL"
    assert tax.resolve_alias("gha").canonical == "GitHub Actions"
    assert tax.resolve_alias("otel").canonical == "OpenTelemetry"
    assert tax.resolve_alias("unknown-nonexistent-skill") is None


def test_taxonomy_filtering_by_category_and_search() -> None:
    tax = default_taxonomy()
    db_skills = tax.filter(category="databases")
    assert len(db_skills) >= 5
    assert all(s.category == "databases" for s in db_skills)

    k8s_hits = tax.filter(search="k8s")
    assert [s.canonical for s in k8s_hits] == ["Kubernetes"]


def test_custom_taxonomy_merge_extends_existing_and_adds_new(tmp_path: Path) -> None:
    custom_file = tmp_path / "custom_tax.json"
    custom_file.write_text(
        json.dumps(
            {
                "skills": [
                    {
                        "canonical": "Polars",
                        "category": "data_ml",
                        "aliases": ["polars", "py-polars"],
                    },
                    {
                        "canonical": "Kubernetes",
                        "aliases": ["k8s-operator"],
                    },
                ]
            }
        ),
        encoding="utf-8",
    )

    tax = load_taxonomy(custom_file)
    assert tax.resolve_alias("py-polars").canonical == "Polars"
    assert tax.resolve_alias("k8s-operator").canonical == "Kubernetes"
    # Existing built-in alias remains intact.
    assert tax.resolve_alias("k8s").canonical == "Kubernetes"
    assert tax.resolve_alias("pg").canonical == "PostgreSQL"


def test_custom_taxonomy_replace_mode(tmp_path: Path) -> None:
    custom_file = tmp_path / "only_custom.json"
    custom_file.write_text(
        json.dumps(
            [
                {
                    "canonical": "DuckDB",
                    "category": "databases",
                    "aliases": ["duckdb"],
                }
            ]
        ),
        encoding="utf-8",
    )

    tax = load_taxonomy(custom_file, replace=True)
    assert [d.canonical for d in tax.definitions] == ["DuckDB"]
    assert tax.resolve_alias("Python") is None


def test_custom_taxonomy_errors_on_malformed_input(tmp_path: Path) -> None:
    missing = tmp_path / "does_not_exist.json"
    with pytest.raises(TaxonomyError, match="not found"):
        load_taxonomy(missing)

    bad_json = tmp_path / "bad.json"
    bad_json.write_text("{not valid json", encoding="utf-8")
    with pytest.raises(TaxonomyError, match="Failed to parse"):
        load_taxonomy(bad_json)

    empty_skills = tmp_path / "empty.json"
    empty_skills.write_text(json.dumps({"skills": []}), encoding="utf-8")
    with pytest.raises(TaxonomyError, match="non-empty"):
        load_taxonomy(empty_skills)

    missing_canonical = tmp_path / "no_canonical.json"
    missing_canonical.write_text(json.dumps({"skills": [{"aliases": ["foo"]}]}), encoding="utf-8")
    with pytest.raises(TaxonomyError, match="canonical"):
        load_taxonomy(missing_canonical)
