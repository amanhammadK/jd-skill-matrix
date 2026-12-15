---
name: jd-skill-matrix
description: Run deterministic, auditable skill extraction, JD-to-profile coverage matrices, skill gap analysis, and JD fairness/bias-word checks using the jd-skill-matrix CLI.
---

# jd-skill-matrix Agent Skill

Use `jd-skill-matrix` whenever you need to compare a job description (Markdown or TXT) against one or more candidate resumes, project portfolios, or structured JSON profiles, extract normalized canonical skills with evidence excerpts, or audit a job description for exclusionary/bias-coded wording.

Always request `--format json` when invoking the CLI programmatically so output is deterministic and easy to inspect.

## CLI Invocation Patterns

### 1. Compare a JD Against One or More Profiles

```bash
jd-skill-matrix compare <jd.md> <profile.md|profile.json> [--format json]
```

Optional flags:
- Pass multiple profile paths (`jd.md alice.md bob.json`) for a side-by-side batch comparison sorted by required coverage.
- `--taxonomy custom.json` to extend built-in aliases/skills (add `--replace-taxonomy` to replace defaults).
- `--no-bias-check` to omit the JD fairness report.
- `--fail-under 80` to return exit code `2` if required skill coverage is below 80%.

### 2. Extract Skills from a Single Document

```bash
jd-skill-matrix extract <file> --mode jd --format json
jd-skill-matrix extract <file> --mode profile --format json
```

### 3. Audit a Job Description for Bias-Coded Phrasing

```bash
jd-skill-matrix bias-check <jd.md> --format json [--fail-on-high]
```

### 4. Inspect Built-in Taxonomy and Canonical Aliases

```bash
jd-skill-matrix taxonomy --search k8s --format json
jd-skill-matrix taxonomy --category databases --format json
```

## Interpreting JSON Output

### Single-Profile `compare --format json`

Top-level keys:
- `summary`: Deterministic coverage counts and percentages (`required_covered`, `required_total`, `required_coverage_pct`, `preferred_covered`, `preferred_total`, `preferred_coverage_pct`, `overall_covered`, `overall_total`, `overall_coverage_pct`).
- `required_gaps`: List of canonical required skill names missing from the profile.
- `preferred_gaps`: List of canonical preferred skill names missing from the profile.
- `matrix`: Array of rows, one per JD skill:
  - `skill`: Canonical skill name (e.g., `Kubernetes`, `PostgreSQL`, `Python`).
  - `category`: Taxonomy category (e.g., `cloud_infra`, `databases`, `languages`).
  - `priority`: `"required"` or `"preferred"`.
  - `status`: `"covered"` or `"missing"`.
  - `jd_aliases` / `profile_aliases`: Exact raw alias tokens matched in each source (e.g., `["k8s"]`).
  - `jd_evidence` / `profile_evidence`: Array of `{source, location, section, alias, excerpt}` objects with exact line numbers (`line 12`) or JSON paths (`$.projects[0].stack[1]`).
- `additional_profile_skills`: Skills detected in the profile that were not requested in the JD.
- `bias_report`: Present unless `--no-bias-check` is set:
  - `status`: `"pass"` (0 findings), `"warn"` (medium/low findings only), or `"review"` (at least one `high` severity finding).
  - `by_severity`: Counts for `high`, `medium`, `low`.
  - `findings`: Array of `{term, category, severity, line, excerpt, rationale, suggestion}`.

### Multi-Profile `compare --format json`

When two or more profiles are passed, the JSON object contains:
- `jd_source`, `jd_skill_count`, `jd_skills`
- `comparisons`: Array of single-profile comparison objects sorted by `required_coverage_pct` descending, then `preferred_coverage_pct` descending.
- `bias_report`: Shared JD fairness report.

## Exit Codes

- `0`: Success (and all thresholds passed).
- `1`: Missing file, malformed JSON/taxonomy, or invalid CLI flag.
- `2`: Threshold gate failed (`--fail-under` or `--fail-on-high`).

## Agent Guidelines

- Cite exact `location` and `excerpt` evidence from `matrix` rather than summarizing coverage without proof.
- Always distinguish `required_gaps` from `preferred_gaps` when advising on resume improvements, hiring rubrics, or study plans.
- When `bias_report.findings` is non-empty, surface each flagged `term`, `line`, and concrete `suggestion` to help improve the job description.
- If a domain uses specialized tooling not in the default taxonomy, create a small custom JSON taxonomy file and pass `--taxonomy <path>` rather than hand-editing output.
