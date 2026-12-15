"""jd-skill-matrix: Deterministic skill-taxonomy extractor and coverage matrix CLI."""

from __future__ import annotations

__version__ = "0.1.0"

from .bias import analyze_jd_bias
from .extractor import (
    extract_jd_file,
    extract_jd_skills,
    extract_profile_file,
    extract_profile_skills_from_json,
    extract_profile_skills_from_text,
)
from .matrix import build_comparison, compare_files, compare_texts
from .models import (
    BatchComparisonResult,
    BiasFinding,
    BiasReport,
    ComparisonResult,
    CoverageSummary,
    Evidence,
    ExtractedSkill,
    MatrixRow,
    SkillDefinition,
)
from .taxonomy import SkillTaxonomy, TaxonomyError, default_taxonomy, load_taxonomy

__all__ = [
    "BatchComparisonResult",
    "BiasFinding",
    "BiasReport",
    "ComparisonResult",
    "CoverageSummary",
    "Evidence",
    "ExtractedSkill",
    "MatrixRow",
    "SkillDefinition",
    "SkillTaxonomy",
    "TaxonomyError",
    "__version__",
    "analyze_jd_bias",
    "build_comparison",
    "compare_files",
    "compare_texts",
    "default_taxonomy",
    "extract_jd_file",
    "extract_jd_skills",
    "extract_profile_file",
    "extract_profile_skills_from_json",
    "extract_profile_skills_from_text",
    "load_taxonomy",
]
