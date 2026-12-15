"""Deterministic skill extraction for job descriptions and candidate/project profiles."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from .models import Evidence, ExtractedSkill, Priority
from .taxonomy import SkillTaxonomy, default_taxonomy

_MD_HEADING_RE = re.compile(r"^\s{0,3}#{1,6}\s+(.+?)\s*#*\s*$")
_BOLD_HEADING_RE = re.compile(r"^\s*\*\*([^*]{2,80})\*\*:?\s*$")
_COLON_HEADING_RE = re.compile(r"^\s*([A-Z][A-Za-z0-9 '&/\-]{2,60}):\s*$")
_UNDERLINE_RE = re.compile(r"^\s*(=+|-+)\s*$")

_PREFERRED_HEADING_RE = re.compile(
    r"\b("
    r"preferred|nice[\s\-]+to[\s\-]+have|bonus|plus|desired|good[\s\-]+to[\s\-]+have|"
    r"optional|extra[\s\-]+credit|stand[\s\-]+out|helpful|ideal[\s\-]+candidate"
    r")\b",
    re.IGNORECASE,
)

_REQUIRED_HEADING_RE = re.compile(
    r"\b("
    r"required|requirements?|must[\s\-]+have|minimum[\s\-]+qualifications?|"
    r"basic[\s\-]+qualifications?|qualifications?|what\s+you(?:'ll|\s+will)?\s+bring|"
    r"who\s+you\s+are|essential|core\s+(?:skills|competencies)|"
    r"technical\s+(?:skills|requirements)|key\s+skills|"
    r"what\s+we(?:'re|\s+are)\s+looking\s+for|your\s+background|skills\s+needed"
    r")\b",
    re.IGNORECASE,
)

_NON_SKILL_HEADING_RE = re.compile(
    r"\b("
    r"benefits?|perks?|compensation|salary|pay\s+range|equal\s+opportunity|eeo|"
    r"diversity\s+statement|how\s+to\s+apply|application\s+process|interview\s+process|"
    r"about\s+(?:us|the\s+company)"
    r")\b",
    re.IGNORECASE,
)

_INLINE_PREFERRED_RE = re.compile(
    r"(\(\s*(?:preferred|nice[\s\-]+to[\s\-]+have|bonus|plus|optional)\s*\)|"
    r"\b(?:nice[\s\-]+to[\s\-]+have|preferred|bonus|optional)\s*:|"
    r"\b(?:is|would\s+be|considered)\s+a\s+(?:big\s+|strong\s+)?(?:plus|bonus)\b|"
    r"\bbonus\s+points?\s+(?:for|if)\b)",
    re.IGNORECASE,
)

_INLINE_REQUIRED_RE = re.compile(
    r"(\(\s*(?:required|must[\s\-]+have|mandatory)\s*\)|"
    r"\b(?:required|must[\s\-]+have)\s*:)",
    re.IGNORECASE,
)

_MAX_EXCERPT_LEN = 140


def _make_excerpt(text: str, start: int, end: int, max_len: int = _MAX_EXCERPT_LEN) -> str:
    """Create a clean, single-line evidence excerpt centered around a match span."""
    normalized = " ".join(text.strip().split())
    if len(normalized) <= max_len:
        return normalized

    # Recompute approximate center in normalized string.
    center = min(len(normalized), max(0, (start + end) // 2))
    half = max_len // 2
    lo = max(0, center - half)
    hi = min(len(normalized), lo + max_len)
    if hi - lo < max_len:
        lo = max(0, hi - max_len)

    snippet = normalized[lo:hi].strip()
    if lo > 0:
        snippet = "..." + snippet
    if hi < len(normalized):
        snippet = snippet + "..."
    return snippet


def _scan_text_for_skills(
    text: str,
    taxonomy: SkillTaxonomy,
) -> list[tuple[str, str, str, int, int]]:
    """Return non-overlapping (canonical, category, matched_text, start, end) hits."""
    hits: list[tuple[str, str, str, int, int]] = []
    occupied: list[tuple[int, int]] = []

    def _overlaps(start: int, end: int) -> bool:
        return any(start < occ_end and end > occ_start for occ_start, occ_end in occupied)

    for compiled in taxonomy.compiled_aliases:
        for match in compiled.pattern.finditer(text):
            start, end = match.span()
            if _overlaps(start, end):
                continue
            occupied.append((start, end))
            hits.append(
                (
                    compiled.skill.canonical,
                    compiled.skill.category,
                    match.group(0),
                    start,
                    end,
                )
            )

    hits.sort(key=lambda item: item[3])
    return hits


def _detect_heading(lines: list[str], index: int) -> tuple[str | None, bool]:
    """Detect whether line `index` is a heading. Returns (heading_text, consumed_next_line)."""
    line = lines[index]
    md_match = _MD_HEADING_RE.match(line)
    if md_match:
        return md_match.group(1).strip(), False

    # Setext-style underlined heading (Heading\n--- or Heading\n===).
    if (
        index + 1 < len(lines)
        and line.strip()
        and _UNDERLINE_RE.match(lines[index + 1])
        and not line.lstrip().startswith(("-", "*", "+", ">"))
    ):
        return line.strip(), True

    bold_match = _BOLD_HEADING_RE.match(line)
    if bold_match:
        return bold_match.group(1).strip(), False

    colon_match = _COLON_HEADING_RE.match(line)
    if colon_match:
        candidate = colon_match.group(1).strip()
        # Avoid treating bullet items or sentences as section headers.
        if len(candidate.split()) <= 6:
            return candidate, False

    return None, False


def _classify_section(heading: str) -> str:
    """Classify a JD section heading into required, preferred, ignore, or general."""
    if _PREFERRED_HEADING_RE.search(heading):
        return "preferred"
    if _REQUIRED_HEADING_RE.search(heading):
        return "required"
    if _NON_SKILL_HEADING_RE.search(heading):
        return "ignore"
    return "general"


def extract_jd_skills(
    text: str,
    *,
    source: str = "<jd>",
    taxonomy: SkillTaxonomy | None = None,
) -> list[ExtractedSkill]:
    """Extract canonical skills from a job description with required/preferred priority."""
    tax = taxonomy or default_taxonomy()
    lines = text.splitlines()

    current_section_name = "general"
    current_section_kind = "general"

    # canonical -> {"category": str, "priority": Priority, "aliases": set[str], "evidence": list}
    collected: dict[str, dict[str, Any]] = {}

    idx = 0
    while idx < len(lines):
        line = lines[idx]
        line_no = idx + 1

        heading, consumed_next = _detect_heading(lines, idx)
        if heading is not None:
            current_section_name = heading
            current_section_kind = _classify_section(heading)
            # Also scan heading itself for skills (e.g., "# Senior Python & Kubernetes Engineer")
            # unless the heading opens an ignored section.
            if current_section_kind != "ignore":
                heading_priority: Priority = (
                    "preferred" if current_section_kind == "preferred" else "required"
                )
                for canonical, category, matched, start, end in _scan_text_for_skills(heading, tax):
                    _record_jd_hit(
                        collected,
                        canonical=canonical,
                        category=category,
                        priority=heading_priority,
                        matched_alias=matched,
                        evidence=Evidence(
                            source=source,
                            location=f"line {line_no}",
                            section=current_section_name,
                            alias=matched,
                            excerpt=_make_excerpt(line, start, end),
                        ),
                    )
            idx += 2 if consumed_next else 1
            continue

        if current_section_kind == "ignore" or not line.strip():
            idx += 1
            continue

        # Determine line-level priority from section kind + inline markers.
        if _INLINE_PREFERRED_RE.search(line):
            line_priority: Priority = "preferred"
        elif _INLINE_REQUIRED_RE.search(line):
            line_priority = "required"
        elif current_section_kind == "preferred":
            line_priority = "preferred"
        else:
            line_priority = "required"

        for canonical, category, matched, start, end in _scan_text_for_skills(line, tax):
            _record_jd_hit(
                collected,
                canonical=canonical,
                category=category,
                priority=line_priority,
                matched_alias=matched,
                evidence=Evidence(
                    source=source,
                    location=f"line {line_no}",
                    section=current_section_name,
                    alias=matched,
                    excerpt=_make_excerpt(line, start, end),
                ),
            )

        idx += 1

    return _finalize_extracted_skills(collected, include_priority=True)


def _record_jd_hit(
    collected: dict[str, dict[str, Any]],
    *,
    canonical: str,
    category: str,
    priority: Priority,
    matched_alias: str,
    evidence: Evidence,
) -> None:
    if canonical not in collected:
        collected[canonical] = {
            "category": category,
            "priority": priority,
            "aliases": [matched_alias],
            "evidence": [evidence],
        }
        return

    entry = collected[canonical]
    # Required always takes precedence over preferred when mentioned in both.
    if priority == "required":
        entry["priority"] = "required"
    if matched_alias not in entry["aliases"]:
        entry["aliases"].append(matched_alias)
    entry["evidence"].append(evidence)


def _record_profile_hit(
    collected: dict[str, dict[str, Any]],
    *,
    canonical: str,
    category: str,
    matched_alias: str,
    evidence: Evidence,
) -> None:
    if canonical not in collected:
        collected[canonical] = {
            "category": category,
            "priority": None,
            "aliases": [matched_alias],
            "evidence": [evidence],
        }
        return

    entry = collected[canonical]
    if matched_alias not in entry["aliases"]:
        entry["aliases"].append(matched_alias)
    entry["evidence"].append(evidence)


def _finalize_extracted_skills(
    collected: dict[str, dict[str, Any]],
    *,
    include_priority: bool,
) -> list[ExtractedSkill]:
    results: list[ExtractedSkill] = []
    for canonical, data in collected.items():
        results.append(
            ExtractedSkill(
                skill=canonical,
                category=data["category"],
                priority=data["priority"] if include_priority else None,
                matched_aliases=tuple(data["aliases"]),
                evidence=tuple(data["evidence"]),
            )
        )

    if include_priority:
        priority_rank = {"required": 0, "preferred": 1}
        results.sort(
            key=lambda s: (
                priority_rank.get(s.priority or "required", 2),
                s.category,
                s.skill.lower(),
            )
        )
    else:
        results.sort(key=lambda s: (s.category, s.skill.lower()))
    return results


def extract_profile_skills_from_text(
    text: str,
    *,
    source: str = "<profile>",
    taxonomy: SkillTaxonomy | None = None,
) -> list[ExtractedSkill]:
    """Extract canonical skills and evidence excerpts from a Markdown/TXT profile."""
    tax = taxonomy or default_taxonomy()
    lines = text.splitlines()
    current_section = "profile"
    collected: dict[str, dict[str, Any]] = {}

    idx = 0
    while idx < len(lines):
        line = lines[idx]
        line_no = idx + 1

        heading, consumed_next = _detect_heading(lines, idx)
        if heading is not None:
            current_section = heading
            for canonical, category, matched, start, end in _scan_text_for_skills(heading, tax):
                _record_profile_hit(
                    collected,
                    canonical=canonical,
                    category=category,
                    matched_alias=matched,
                    evidence=Evidence(
                        source=source,
                        location=f"line {line_no}",
                        section=current_section,
                        alias=matched,
                        excerpt=_make_excerpt(line, start, end),
                    ),
                )
            idx += 2 if consumed_next else 1
            continue

        if not line.strip():
            idx += 1
            continue

        for canonical, category, matched, start, end in _scan_text_for_skills(line, tax):
            _record_profile_hit(
                collected,
                canonical=canonical,
                category=category,
                matched_alias=matched,
                evidence=Evidence(
                    source=source,
                    location=f"line {line_no}",
                    section=current_section,
                    alias=matched,
                    excerpt=_make_excerpt(line, start, end),
                ),
            )
        idx += 1

    return _finalize_extracted_skills(collected, include_priority=False)


def extract_profile_skills_from_json(
    data: Any,
    *,
    source: str = "<profile.json>",
    taxonomy: SkillTaxonomy | None = None,
) -> tuple[str, list[ExtractedSkill]]:
    """Extract canonical skills from a structured JSON profile or portfolio object.

    Returns (inferred_label, extracted_skills).
    """
    tax = taxonomy or default_taxonomy()
    collected: dict[str, dict[str, Any]] = {}

    label = Path(source).stem if source and not source.startswith("<") else "profile"
    if isinstance(data, dict):
        for key in ("name", "candidate", "title", "id"):
            val = data.get(key)
            if isinstance(val, str) and val.strip():
                label = val.strip()
                break

    def _walk(node: Any, json_path: str, section: str) -> None:
        if isinstance(node, str):
            for canonical, category, matched, start, end in _scan_text_for_skills(node, tax):
                _record_profile_hit(
                    collected,
                    canonical=canonical,
                    category=category,
                    matched_alias=matched,
                    evidence=Evidence(
                        source=source,
                        location=json_path,
                        section=section,
                        alias=matched,
                        excerpt=_make_excerpt(node, start, end),
                    ),
                )
        elif isinstance(node, list):
            for i, item in enumerate(node):
                _walk(item, f"{json_path}[{i}]", section)
        elif isinstance(node, dict):
            for key, val in node.items():
                key_str = str(key)
                next_section = key_str if json_path == "$" else section
                _walk(val, f"{json_path}.{key_str}", next_section)

    _walk(data, "$", "root")
    return label, _finalize_extracted_skills(collected, include_priority=False)


def extract_profile_file(
    path: str | Path,
    *,
    taxonomy: SkillTaxonomy | None = None,
) -> tuple[str, list[ExtractedSkill]]:
    """Load and extract skills from a Markdown, TXT, or JSON profile file."""
    file_path = Path(path)
    if not file_path.exists():
        raise FileNotFoundError(f"Profile file not found: {file_path}")

    content = file_path.read_text(encoding="utf-8")
    source_str = str(file_path)

    is_json = file_path.suffix.lower() == ".json"
    if not is_json:
        stripped = content.lstrip()
        if stripped.startswith("{") or stripped.startswith("["):
            try:
                parsed = json.loads(content)
            except json.JSONDecodeError:
                parsed = None
            else:
                return extract_profile_skills_from_json(
                    parsed,
                    source=source_str,
                    taxonomy=taxonomy,
                )

    if is_json:
        try:
            parsed = json.loads(content)
        except json.JSONDecodeError as exc:
            raise ValueError(f"Invalid JSON in profile '{file_path}': {exc}") from exc
        return extract_profile_skills_from_json(parsed, source=source_str, taxonomy=taxonomy)

    return file_path.stem, extract_profile_skills_from_text(
        content,
        source=source_str,
        taxonomy=taxonomy,
    )


def extract_jd_file(
    path: str | Path,
    *,
    taxonomy: SkillTaxonomy | None = None,
) -> tuple[str, list[ExtractedSkill]]:
    """Load a job description file and return (raw_text, extracted_skills)."""
    file_path = Path(path)
    if not file_path.exists():
        raise FileNotFoundError(f"Job description file not found: {file_path}")
    text = file_path.read_text(encoding="utf-8")
    return text, extract_jd_skills(text, source=str(file_path), taxonomy=taxonomy)
