"""Deterministic fairness, bias-word, and exclusionary-jargon analyzer for job descriptions."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Literal

from .models import BiasFinding, BiasReport, BiasSeverity


@dataclass(frozen=True)
class BiasRule:
    """Single deterministic lexicon rule for JD fairness auditing."""

    phrase: str
    category: str
    severity: BiasSeverity
    rationale: str
    suggestion: str
    pattern: re.Pattern[str]


def _rule(
    phrase: str,
    *,
    category: str,
    severity: BiasSeverity,
    rationale: str,
    suggestion: str,
    regex: str | None = None,
) -> BiasRule:
    expr = regex if regex is not None else rf"\b{re.escape(phrase)}\b"
    return BiasRule(
        phrase=phrase,
        category=category,
        severity=severity,
        rationale=rationale,
        suggestion=suggestion,
        pattern=re.compile(expr, re.IGNORECASE),
    )


_BIAS_RULES: tuple[BiasRule, ...] = (
    # Gender-coded / bro-culture / exclusionary archetypes
    _rule(
        "rockstar",
        category="gender_coded",
        severity="high",
        rationale=(
            "Informal hero-archetype phrasing correlates with lower application rates "
            "from underrepresented candidates."
        ),
        suggestion=(
            "Specify the concrete technical level and outcomes (e.g., 'experienced engineer')."
        ),
        regex=r"\brock[\s\-]?stars?\b",
    ),
    _rule(
        "ninja",
        category="gender_coded",
        severity="high",
        rationale="Masculine-coded buzzword that obscures actual role expectations.",
        suggestion="Use the exact role title and domain responsibilities.",
        regex=r"\bninjas?\b",
    ),
    _rule(
        "guru",
        category="gender_coded",
        severity="high",
        rationale=(
            "Vague archetype term that can deter qualified candidates who do not "
            "self-identify with hyperbole."
        ),
        suggestion=(
            "State the required depth of expertise "
            "(e.g., 'deep experience with PostgreSQL internals')."
        ),
        regex=r"\bgurus?\b",
    ),
    _rule(
        "wizard",
        category="gender_coded",
        severity="medium",
        rationale="Hyperbolic archetype phrasing obscures concrete skill criteria.",
        suggestion="Describe the specific technical capabilities needed for the role.",
        regex=r"\bwizards?\b",
    ),
    _rule(
        "10x engineer",
        category="exclusionary_jargon",
        severity="high",
        rationale=(
            "Mythologized productivity label discourages collaborative and "
            "non-traditional applicants."
        ),
        suggestion="Describe measurable impact expectations and engineering standards.",
        regex=r"\b10x\s+(?:engineer|developer|coder)s?\b",
    ),
    _rule(
        "superhero",
        category="exclusionary_jargon",
        severity="medium",
        rationale="Signals unrealistic individual workload expectations instead of team support.",
        suggestion="Define clear scope, ownership boundaries, and team support.",
        regex=r"\bsuper[\s\-]?hero(?:es)?\b",
    ),
    _rule(
        "unicorn",
        category="exclusionary_jargon",
        severity="medium",
        rationale=(
            "Implies an unrealistic checklist of unrelated skills and deters qualified applicants."
        ),
        suggestion="Separate core required skills from optional preferred skills.",
        regex=r"\bunicorns?\b",
    ),
    _rule(
        "dominate",
        category="gender_coded",
        severity="medium",
        rationale="Aggression-coded language is associated with masculine-coded job postings.",
        suggestion="Use outcome-oriented verbs such as 'lead', 'grow', or 'deliver'.",
        regex=r"\bdominat(?:e|ing|ed)\b",
    ),
    _rule(
        "crush it",
        category="gender_coded",
        severity="medium",
        rationale="Informal competitive phrasing can narrow the applicant pool.",
        suggestion="State concrete success criteria for the first 3-6 months.",
        regex=r"\bcrush(?:ing)?\s+it\b",
    ),
    _rule(
        "killer instinct",
        category="gender_coded",
        severity="high",
        rationale="Aggressive idiom that signals an exclusionary workplace culture.",
        suggestion="Describe analytical rigor, ownership, or customer focus directly.",
    ),
    _rule(
        "fearless",
        category="gender_coded",
        severity="low",
        rationale="Personality-coded trait that favors masculine-stereotyped self-descriptions.",
        suggestion="Use observable behaviors such as 'comfortable working through ambiguity'.",
    ),
    _rule(
        "aggressive",
        category="gender_coded",
        severity="medium",
        rationale=(
            "Masculine-coded adjective that can deter applicants seeking collaborative teams."
        ),
        suggestion="Use 'ambitious', 'proactive', or specific delivery targets.",
    ),
    _rule(
        "manpower",
        category="gender_coded",
        severity="high",
        rationale="Gendered noun when referring to engineering or team capacity.",
        suggestion="Use 'staffing', 'capacity', or 'workforce'.",
    ),
    _rule(
        "guys",
        category="gender_coded",
        severity="medium",
        rationale="Gendered collective noun in formal role descriptions.",
        suggestion="Use 'team', 'engineers', or 'folks'.",
    ),
    # Age-coded phrasing
    _rule(
        "digital native",
        category="age_coded",
        severity="high",
        rationale="Age-coded proxy that implies preference for younger candidates.",
        suggestion="List the exact digital tools and platforms required for the role.",
        regex=r"\bdigital\s+natives?\b",
    ),
    _rule(
        "young and energetic",
        category="age_coded",
        severity="high",
        rationale="Explicitly age-coded phrasing that may introduce age discrimination risk.",
        suggestion="Describe the team's working style and mission directly.",
        regex=r"\byoung\s+(?:and\s+)?energetic\b",
    ),
    _rule(
        "youthful",
        category="age_coded",
        severity="high",
        rationale="Age-coded modifier unrelated to job performance.",
        suggestion="Remove age-related descriptors and focus on role responsibilities.",
    ),
    _rule(
        "recent grad only",
        category="age_coded",
        severity="high",
        rationale=(
            "Restricting strictly to recent graduates can exclude career-changers "
            "and returning workers."
        ),
        suggestion="State 'entry-level role' and list the actual baseline skills required.",
        regex=r"\brecent\s+grad(?:uate)?s?\s+only\b",
    ),
    _rule(
        "fresh blood",
        category="age_coded",
        severity="high",
        rationale="Age-coded idiom suggesting preference for younger hires.",
        suggestion="Use 'new perspectives' or specify the skills the team is adding.",
    ),
    # Ableist or health-coded phrasing
    _rule(
        "crazy fast",
        category="ableist_language",
        severity="medium",
        rationale="Mental-health idiom used informally to describe pace.",
        suggestion="State realistic release cadence or turnaround expectations.",
    ),
    _rule(
        "insane pace",
        category="ableist_language",
        severity="medium",
        rationale="Mental-health idiom that also signals burnout risk.",
        suggestion="Describe sprint cadence, on-call rotation, and delivery expectations clearly.",
        regex=r"\binsane\s+(?:pace|speed|growth)\b",
    ),
    _rule(
        "sanity check",
        category="ableist_language",
        severity="low",
        rationale="Common idiom with mental-health phrasing.",
        suggestion="Use 'confidence check', 'smoke check', or 'quick verification'.",
        regex=r"\bsanity[\s\-]?checks?\b",
    ),
    _rule(
        "able-bodied",
        category="ableist_language",
        severity="high",
        rationale=(
            "Exclusionary physical requirement unless tied to a bona fide occupational "
            "need with accommodations."
        ),
        suggestion=(
            "Describe essential physical tasks objectively and note reasonable accommodations."
        ),
        regex=r"\bable[\s\-]?bodied\b",
    ),
    # Exclusionary jargon & vague gatekeeping
    _rule(
        "culture fit",
        category="exclusionary_jargon",
        severity="medium",
        rationale="'Culture fit' often functions as an uncalibrated similarity bias filter.",
        suggestion="Use 'values alignment' and list concrete team behaviors.",
        regex=r"\bcultur(?:e|al)\s+fit\b",
    ),
    _rule(
        "native english speaker",
        category="exclusionary_jargon",
        severity="high",
        rationale=(
            "Excludes fluent multilingual speakers based on origin rather than communication skill."
        ),
        suggestion="Specify 'strong written and verbal English communication skills'.",
        regex=r"\bnative\s+english(?:\s+speaker)?\b",
    ),
    _rule(
        "work hard play hard",
        category="exclusionary_jargon",
        severity="medium",
        rationale=(
            "Often signals long hours and alcohol-centric socializing, excluding "
            "caregivers and diverse groups."
        ),
        suggestion="Describe actual working hours, flexibility, and collaboration norms.",
        regex=r"\bwork\s+hard[\s,]+play\s+hard\b",
    ),
    _rule(
        "like a family",
        category="exclusionary_jargon",
        severity="low",
        rationale="Can signal blurred work-life boundaries rather than healthy team practices.",
        suggestion="Use 'supportive, collaborative team' with concrete benefits or practices.",
        regex=r"\blike\s+a\s+family\b",
    ),
    _rule(
        "thick skin",
        category="exclusionary_jargon",
        severity="medium",
        rationale="Often interpreted as tolerating abrasive feedback or poor management.",
        suggestion="Use 'open to direct, constructive peer feedback'.",
    ),
    _rule(
        "hit the ground running",
        category="exclusionary_jargon",
        severity="low",
        rationale=(
            "Implies minimal onboarding support and can deter qualified candidates "
            "switching domains."
        ),
        suggestion="Outline the onboarding plan and concrete 30/60/90-day goals.",
    ),
    _rule(
        "wear many hats",
        category="exclusionary_jargon",
        severity="low",
        rationale="Vague idiom that hides unclear scope and workload boundaries.",
        suggestion="List the 2-3 specific functional areas the role spans.",
    ),
    # Credential gatekeeping
    _rule(
        "ivy league",
        category="credential_gatekeeping",
        severity="high",
        rationale=(
            "Pedigree-based screening excludes qualified engineers from non-elite institutions."
        ),
        suggestion="Assess demonstrated engineering skills and equivalent practical experience.",
    ),
    _rule(
        "top-tier university",
        category="credential_gatekeeping",
        severity="high",
        rationale=(
            "Institution-prestige filter introduces socioeconomic bias without "
            "predicting job performance."
        ),
        suggestion="State 'BS in Computer Science or equivalent practical engineering experience'.",
        regex=(
            r"\b(?:top[\s\-]?tier|prestigious|elite)\s+"
            r"(?:university|universities|school|schools|college)\b"
        ),
    ),
)


def _trim_excerpt(line: str, max_len: int = 140) -> str:
    clean = " ".join(line.strip().split())
    if len(clean) <= max_len:
        return clean
    return clean[: max_len - 3].rstrip() + "..."


def analyze_jd_bias(text: str, *, source: str = "<jd>") -> BiasReport:
    """Audit a job description for bias-coded terms and exclusionary jargon."""
    findings: list[BiasFinding] = []
    lines = text.splitlines()

    for line_no, line in enumerate(lines, start=1):
        if not line.strip():
            continue
        for rule in _BIAS_RULES:
            match = rule.pattern.search(line)
            if match is None:
                continue
            findings.append(
                BiasFinding(
                    term=match.group(0),
                    category=rule.category,
                    severity=rule.severity,
                    line=line_no,
                    excerpt=_trim_excerpt(line),
                    rationale=rule.rationale,
                    suggestion=rule.suggestion,
                )
            )

    severity_order = {"high": 0, "medium": 1, "low": 2}
    findings.sort(key=lambda f: (severity_order[f.severity], f.line, f.term.lower()))

    by_severity = {"high": 0, "medium": 0, "low": 0}
    by_category: dict[str, int] = {}
    for finding in findings:
        by_severity[finding.severity] += 1
        by_category[finding.category] = by_category.get(finding.category, 0) + 1

    status: Literal["pass", "warn", "review"]
    if by_severity["high"] > 0:
        status = "review"
    elif findings:
        status = "warn"
    else:
        status = "pass"

    return BiasReport(
        source=source,
        status=status,
        total_findings=len(findings),
        by_severity=by_severity,
        by_category=dict(sorted(by_category.items())),
        findings=tuple(findings),
    )
