# jd-skill-matrix

Transparent, auditable skill-taxonomy extractor and coverage matrix CLI for comparing job descriptions against candidate or project profiles.

Built with pure Python 3.10+ (standard library only, zero third-party runtime dependencies). Every extracted skill, priority assignment, coverage ratio, gap, and fairness warning is backed by exact line numbers or JSON paths and source excerpts rather than opaque scores.

## Features

- **Canonical skill taxonomy with alias normalization**: Maps shorthand and variant tokens (`k8s` -> `Kubernetes`, `py` -> `Python`, `pg` -> `PostgreSQL`, `gha` -> `GitHub Actions`, `otel` -> `OpenTelemetry`) with boundary-aware regex matching to prevent false substring hits (`C` vs `C++`, `Java` vs `JavaScript`, `Go` vs English verbs).
- **Custom taxonomy extensions**: Extend or replace the built-in taxonomy with a versioned JSON file via `--taxonomy`.
- **Required vs preferred separation**: Parses Markdown and plain-text job descriptions by section headings and inline cues (`(preferred)`, `(nice to have)`, `(bonus)`) while ignoring benefits/EEO boilerplate during skill extraction.
- **Multi-format profile parsing**: Reads Markdown resumes, plain-text portfolios, and structured JSON profiles with exact line numbers or JSON paths (`$.projects[0].technologies[1]`).
- **Auditable coverage matrix and gap report**: Compares one JD against one or multiple profiles side-by-side, showing exact `required_gaps`, `preferred_gaps`, `additional_profile_skills`, and evidence excerpts.
- **Job description fairness and bias check**: Flags gender-coded, age-coded, ableist, exclusionary-jargon, and credential-gatekeeping phrases with line numbers, rationale, and concrete replacement suggestions.
- **Machine-readable output and CI exit codes**: Outputs ASCII tables, GitHub-flavored Markdown, or JSON (`--format json`), with `--fail-under` and `--fail-on-high` gates (exit code `2`).

## Architecture

```
Job Description (MD / TXT)                Profile / Portfolio (MD / TXT / JSON)
          |                                                 |
          v                                                 v
  +-----------------------+                       +---------------------+
  | JD Section & Priority |                       | Text / JSON Walker  |
  | Classifier + Matcher  |                       | + Taxonomy Matcher  |
  +-----------+-----------+                       +----------+----------+
              |                                              |
              | (required / preferred skills + evidence)     | (profile skills + evidence)
              v                                              v
  +-----------------------+                       +---------------------+
  | Fairness / Bias-Word  |                       | Coverage Matrix &   |
  | Lexicon Analyzer      |                       | Exact Gap Builder   |
  +-----------+-----------+                       +----------+----------+
              |                                              |
              +----------------------+-----------------------+
                                     |
                                     v
                    +--------------------------------+
                    | Formatters (table / md / json) |
                    | + CLI Exit Code Gates (0/1/2)  |
                    +--------------------------------+
```

## Installation

```bash
pip install git+https://github.com/amanhammadK/jd-skill-matrix.git
```

Or run directly from a local clone:

```bash
git clone https://github.com/amanhammadK/jd-skill-matrix.git
cd jd-skill-matrix
pip install -e ".[dev]"
```

## Quick Start

### Compare a Job Description Against a Profile

```bash
jd-skill-matrix compare senior_backend_jd.md candidate_profile.json
```

Sample output:

```text
JD:      senior_backend_jd.md
Profile: Maya Lin (candidate_profile.json)

Coverage Summary:
  Required:  3/4 (75.0%)
  Preferred: 1/2 (50.0%)
  Overall:   4/6 (66.7%)

Skill Coverage Matrix:
Skill      | Category    | Priority  | Status  | JD Evidence                                      | Profile Evidence
-----------+-------------+-----------+---------+--------------------------------------------------+-------------------------------------------------
Kubernetes | cloud_infra | required  | COVERED | line 6: - Production k8s deployments             | $.projects[0].stack[1]: k8s
PostgreSQL | databases   | required  | COVERED | line 5: - Strong pg and SQL schema design        | $.skills[1]: postgres
Python     | languages   | required  | COVERED | line 4: - 4+ years building py backend services  | $.skills[0]: Python
Terraform  | cloud_infra | required  | MISSING | line 7: - Infrastructure as code with Terraform  | -
Apache Kafka | data_ml   | preferred | MISSING | line 11: - Streaming pipelines with Kafka        | -
GraphQL    | architecture_api | preferred | COVERED | line 10: - GraphQL API design (nice to have) | $.projects[1].summary: Built GraphQL gateway

Required Gaps:  Terraform
Preferred Gaps: Apache Kafka
Additional Profile Skills: Docker, FastAPI, Redis

JD Fairness & Bias Check (senior_backend_jd.md): status=REVIEW (total=1, high=1, medium=0, low=0)
Line | Severity | Category     | Term     | Suggestion
-----+----------+--------------+----------+-----------------------------------------------------------------
2    | HIGH     | gender_coded | rockstar | Specify the concrete technical level and outcomes (e.g., 'exp...
```

### Multi-Profile Side-by-Side Matrix (Markdown or JSON)

```bash
jd-skill-matrix compare jd.md alice.md bob.json --format markdown
jd-skill-matrix compare jd.md alice.md bob.json --format json --fail-under 75
```

### Extract Skills from a Single Document

```bash
jd-skill-matrix extract jd.md --mode jd --format json
jd-skill-matrix extract portfolio.md --mode profile --format table
```

### Audit a Job Description for Bias-Coded Phrasing

```bash
jd-skill-matrix bias-check jd.md --fail-on-high
```

### Inspect or Extend the Skill Taxonomy

```bash
jd-skill-matrix taxonomy --category cloud_infra
jd-skill-matrix taxonomy --search k8s --format json
```

Custom taxonomy JSON schema (`custom_taxonomy.json`):

```json
{
  "skills": [
    {
      "canonical": "Polars",
      "category": "data_ml",
      "aliases": ["polars", "py-polars"]
    },
    {
      "canonical": "Kubernetes",
      "category": "cloud_infra",
      "aliases": ["k8s-operator"]
    }
  ]
}
```

Use `--taxonomy custom_taxonomy.json` to merge into defaults (or add `--replace-taxonomy` to use only your file).

## CLI Reference

| Subcommand | Arguments | Key Flags | Description |
| --- | --- | --- | --- |
| `compare` | `jd profile [profile ...]` | `--taxonomy PATH`, `--replace-taxonomy`, `--format table\|markdown\|json`, `--fail-under PCT`, `--no-bias-check` | Compare one JD against one or more profiles, build the coverage matrix, list exact gaps, and run JD fairness checks. |
| `extract` | `file` | `--mode jd\|profile`, `--taxonomy PATH`, `--replace-taxonomy`, `--format table\|markdown\|json` | Extract canonical skills, aliases, and evidence excerpts from a single JD or profile. |
| `bias-check` | `jd` | `--format table\|markdown\|json`, `--fail-on-high` | Audit a job description for gender-coded, age-coded, ableist, exclusionary, or pedigree-gatekeeping phrasing. |
| `taxonomy` | *(none)* | `--taxonomy PATH`, `--replace-taxonomy`, `--category CAT`, `--search QUERY`, `--format table\|markdown\|json` | List or search canonical skills and alias mappings. |

### Exit Codes

| Code | Meaning |
| --- | --- |
| `0` | Command succeeded and all policy thresholds passed. |
| `1` | Input, file, JSON, taxonomy, or argument error. |
| `2` | Policy check failed (`--fail-under` required coverage threshold not met, or `--fail-on-high` bias finding detected). |

## Development and Testing

```bash
ruff format src tests
ruff check src tests
pytest -q
python -m jd_skill_matrix --help
```

## License

MIT License. See [LICENSE](LICENSE).
