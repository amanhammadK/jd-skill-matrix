"""Deterministic canonical skill taxonomy and custom JSON taxonomy loader."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path

from .models import AliasRule, SkillDefinition


class TaxonomyError(ValueError):
    """Raised when a custom taxonomy file is malformed or invalid."""


def _ci(*aliases: str) -> tuple[AliasRule, ...]:
    """Build case-insensitive AliasRule tuples."""
    return tuple(AliasRule(text=alias, case_sensitive=False) for alias in aliases)


_GO_ENGLISH_FOLLOWERS: tuple[str, ...] = (
    "to",
    "beyond",
    "from",
    "into",
    "through",
    "further",
    "ahead",
    "back",
    "on",
    "up",
    "out",
    "over",
    "deep",
    "fast",
    "far",
    "live",
    "wrong",
    "smoothly",
    "without",
    "above",
    "under",
    "after",
    "about",
    "forward",
    "down",
)

_DEFAULT_SKILL_DEFINITIONS: tuple[SkillDefinition, ...] = (
    # Programming Languages
    SkillDefinition(
        canonical="Python",
        category="languages",
        aliases=_ci("python", "python3", "python 3", "py", "py3"),
    ),
    SkillDefinition(
        canonical="TypeScript",
        category="languages",
        aliases=_ci("typescript", "ts"),
    ),
    SkillDefinition(
        canonical="JavaScript",
        category="languages",
        aliases=_ci("javascript", "js", "ecmascript", "es6", "es2015"),
    ),
    SkillDefinition(
        canonical="Go",
        category="languages",
        aliases=(
            AliasRule("golang", case_sensitive=False),
            AliasRule("go lang", case_sensitive=False),
            AliasRule("Go", case_sensitive=True, not_followed_by=_GO_ENGLISH_FOLLOWERS),
        ),
    ),
    SkillDefinition(
        canonical="Rust",
        category="languages",
        aliases=_ci("rust", "rustlang"),
    ),
    SkillDefinition(
        canonical="Java",
        category="languages",
        aliases=_ci("java", "jdk", "jvm"),
    ),
    SkillDefinition(
        canonical="Kotlin",
        category="languages",
        aliases=_ci("kotlin"),
    ),
    SkillDefinition(
        canonical="C++",
        category="languages",
        aliases=_ci("c++", "cpp", "c++17", "c++20"),
    ),
    SkillDefinition(
        canonical="C#",
        category="languages",
        aliases=_ci("c#", "csharp", "c-sharp"),
    ),
    SkillDefinition(
        canonical="C",
        category="languages",
        aliases=(
            AliasRule("ansi c", case_sensitive=False),
            AliasRule("c language", case_sensitive=False),
            AliasRule("C", case_sensitive=True, not_followed_by=("+", "#", "level", "suite")),
        ),
    ),
    SkillDefinition(
        canonical="Swift",
        category="languages",
        aliases=_ci("swift", "swiftui"),
    ),
    SkillDefinition(
        canonical="Ruby",
        category="languages",
        aliases=_ci("ruby"),
    ),
    SkillDefinition(
        canonical="PHP",
        category="languages",
        aliases=_ci("php"),
    ),
    SkillDefinition(
        canonical="Scala",
        category="languages",
        aliases=_ci("scala"),
    ),
    SkillDefinition(
        canonical="R",
        category="languages",
        aliases=(
            AliasRule("r language", case_sensitive=False),
            AliasRule("r programming", case_sensitive=False),
            AliasRule("rstudio", case_sensitive=False),
            AliasRule("R", case_sensitive=True, not_followed_by=("&",)),
        ),
    ),
    SkillDefinition(
        canonical="SQL",
        category="languages",
        aliases=_ci("sql", "t-sql", "tsql", "pl/sql", "plsql"),
    ),
    SkillDefinition(
        canonical="Bash / Shell",
        category="languages",
        aliases=_ci("bash", "shell scripting", "shell scripts", "zsh", "posix shell", "powershell"),
    ),
    SkillDefinition(
        canonical="HTML",
        category="languages",
        aliases=_ci("html", "html5"),
    ),
    SkillDefinition(
        canonical="CSS",
        category="languages",
        aliases=_ci("css", "css3", "scss", "sass"),
    ),
    # Web & Application Frameworks
    SkillDefinition(
        canonical="FastAPI",
        category="frameworks",
        aliases=_ci("fastapi", "fast api"),
    ),
    SkillDefinition(
        canonical="Django",
        category="frameworks",
        aliases=_ci("django", "drf", "django rest framework"),
    ),
    SkillDefinition(
        canonical="Flask",
        category="frameworks",
        aliases=_ci("flask"),
    ),
    SkillDefinition(
        canonical="Node.js",
        category="frameworks",
        aliases=_ci("node.js", "nodejs", "node js"),
    ),
    SkillDefinition(
        canonical="Express.js",
        category="frameworks",
        aliases=_ci("express.js", "expressjs"),
    ),
    SkillDefinition(
        canonical="React",
        category="frameworks",
        aliases=_ci("react", "reactjs", "react.js"),
    ),
    SkillDefinition(
        canonical="Next.js",
        category="frameworks",
        aliases=_ci("next.js", "nextjs"),
    ),
    SkillDefinition(
        canonical="Vue.js",
        category="frameworks",
        aliases=_ci("vue", "vue.js", "vuejs", "nuxt", "nuxt.js"),
    ),
    SkillDefinition(
        canonical="Angular",
        category="frameworks",
        aliases=_ci("angular", "angularjs"),
    ),
    SkillDefinition(
        canonical="Svelte",
        category="frameworks",
        aliases=_ci("svelte", "sveltekit"),
    ),
    SkillDefinition(
        canonical="Tailwind CSS",
        category="frameworks",
        aliases=_ci("tailwind", "tailwindcss", "tailwind css"),
    ),
    SkillDefinition(
        canonical="Spring Boot",
        category="frameworks",
        aliases=_ci("spring boot", "springboot", "spring framework"),
    ),
    SkillDefinition(
        canonical=".NET",
        category="frameworks",
        aliases=_ci(".net", "dotnet", "asp.net", "asp.net core", ".net core"),
    ),
    SkillDefinition(
        canonical="Ruby on Rails",
        category="frameworks",
        aliases=_ci("ruby on rails", "rails", "ror"),
    ),
    SkillDefinition(
        canonical="Flutter",
        category="frameworks",
        aliases=_ci("flutter"),
    ),
    SkillDefinition(
        canonical="React Native",
        category="frameworks",
        aliases=_ci("react native", "react-native"),
    ),
    # Databases & Storage
    SkillDefinition(
        canonical="PostgreSQL",
        category="databases",
        aliases=_ci("postgresql", "postgres", "pg", "psql", "postgis"),
    ),
    SkillDefinition(
        canonical="MySQL",
        category="databases",
        aliases=_ci("mysql", "mariadb"),
    ),
    SkillDefinition(
        canonical="SQLite",
        category="databases",
        aliases=_ci("sqlite", "sqlite3"),
    ),
    SkillDefinition(
        canonical="Redis",
        category="databases",
        aliases=_ci("redis", "valkey"),
    ),
    SkillDefinition(
        canonical="MongoDB",
        category="databases",
        aliases=_ci("mongodb", "mongo"),
    ),
    SkillDefinition(
        canonical="Elasticsearch",
        category="databases",
        aliases=_ci("elasticsearch", "elastic search", "opensearch"),
    ),
    SkillDefinition(
        canonical="DynamoDB",
        category="databases",
        aliases=_ci("dynamodb", "dynamo db"),
    ),
    SkillDefinition(
        canonical="Cassandra",
        category="databases",
        aliases=_ci("cassandra", "apache cassandra"),
    ),
    SkillDefinition(
        canonical="ClickHouse",
        category="databases",
        aliases=_ci("clickhouse"),
    ),
    SkillDefinition(
        canonical="Snowflake",
        category="databases",
        aliases=_ci("snowflake"),
    ),
    SkillDefinition(
        canonical="BigQuery",
        category="databases",
        aliases=_ci("bigquery", "big query"),
    ),
    SkillDefinition(
        canonical="NoSQL",
        category="databases",
        aliases=_ci("nosql", "no-sql"),
    ),
    # Cloud & Infrastructure
    SkillDefinition(
        canonical="AWS",
        category="cloud_infra",
        aliases=_ci("aws", "amazon web services", "ec2", "s3", "eks", "ecs", "aws lambda"),
    ),
    SkillDefinition(
        canonical="Google Cloud",
        category="cloud_infra",
        aliases=_ci("google cloud", "gcp", "google cloud platform", "gke", "cloud run"),
    ),
    SkillDefinition(
        canonical="Microsoft Azure",
        category="cloud_infra",
        aliases=_ci("azure", "microsoft azure", "aks"),
    ),
    SkillDefinition(
        canonical="Kubernetes",
        category="cloud_infra",
        aliases=_ci("kubernetes", "k8s", "kube"),
    ),
    SkillDefinition(
        canonical="Docker",
        category="cloud_infra",
        aliases=_ci("docker", "dockerfile", "docker compose", "docker-compose", "containers"),
    ),
    SkillDefinition(
        canonical="Terraform",
        category="cloud_infra",
        aliases=_ci("terraform", "tf", "opentofu", "hcl"),
    ),
    SkillDefinition(
        canonical="Helm",
        category="cloud_infra",
        aliases=_ci("helm", "helm charts"),
    ),
    SkillDefinition(
        canonical="Ansible",
        category="cloud_infra",
        aliases=_ci("ansible"),
    ),
    SkillDefinition(
        canonical="Linux",
        category="cloud_infra",
        aliases=_ci("linux", "ubuntu", "debian", "rhel", "centos"),
    ),
    SkillDefinition(
        canonical="Cloudflare",
        category="cloud_infra",
        aliases=_ci("cloudflare", "cloudflare workers"),
    ),
    SkillDefinition(
        canonical="NGINX",
        category="cloud_infra",
        aliases=_ci("nginx"),
    ),
    # DevOps, CI/CD & Observability
    SkillDefinition(
        canonical="CI/CD",
        category="devops",
        aliases=_ci("ci/cd", "cicd", "continuous integration", "continuous delivery"),
    ),
    SkillDefinition(
        canonical="GitHub Actions",
        category="devops",
        aliases=_ci("github actions", "gha"),
    ),
    SkillDefinition(
        canonical="GitLab CI",
        category="devops",
        aliases=_ci("gitlab ci", "gitlab-ci", "gitlab ci/cd"),
    ),
    SkillDefinition(
        canonical="Jenkins",
        category="devops",
        aliases=_ci("jenkins"),
    ),
    SkillDefinition(
        canonical="Git",
        category="devops",
        aliases=_ci("git", "gitops"),
    ),
    SkillDefinition(
        canonical="Prometheus",
        category="devops",
        aliases=_ci("prometheus", "promql"),
    ),
    SkillDefinition(
        canonical="Grafana",
        category="devops",
        aliases=_ci("grafana"),
    ),
    SkillDefinition(
        canonical="OpenTelemetry",
        category="devops",
        aliases=_ci("opentelemetry", "otel"),
    ),
    SkillDefinition(
        canonical="Datadog",
        category="devops",
        aliases=_ci("datadog"),
    ),
    # Data, Messaging & ML/AI
    SkillDefinition(
        canonical="Apache Kafka",
        category="data_ml",
        aliases=_ci("kafka", "apache kafka"),
    ),
    SkillDefinition(
        canonical="RabbitMQ",
        category="data_ml",
        aliases=_ci("rabbitmq", "rabbit mq"),
    ),
    SkillDefinition(
        canonical="Apache Spark",
        category="data_ml",
        aliases=_ci("spark", "apache spark", "pyspark"),
    ),
    SkillDefinition(
        canonical="Apache Airflow",
        category="data_ml",
        aliases=_ci("airflow", "apache airflow"),
    ),
    SkillDefinition(
        canonical="dbt",
        category="data_ml",
        aliases=_ci("dbt", "data build tool"),
    ),
    SkillDefinition(
        canonical="PyTorch",
        category="data_ml",
        aliases=_ci("pytorch", "torch"),
    ),
    SkillDefinition(
        canonical="TensorFlow",
        category="data_ml",
        aliases=_ci("tensorflow", "tf2", "keras"),
    ),
    SkillDefinition(
        canonical="scikit-learn",
        category="data_ml",
        aliases=_ci("scikit-learn", "sklearn", "scikit learn"),
    ),
    SkillDefinition(
        canonical="pandas",
        category="data_ml",
        aliases=_ci("pandas"),
    ),
    SkillDefinition(
        canonical="NumPy",
        category="data_ml",
        aliases=_ci("numpy"),
    ),
    SkillDefinition(
        canonical="Machine Learning",
        category="data_ml",
        aliases=_ci("machine learning", "ml"),
    ),
    SkillDefinition(
        canonical="Natural Language Processing",
        category="data_ml",
        aliases=_ci("nlp", "natural language processing"),
    ),
    SkillDefinition(
        canonical="Large Language Models",
        category="data_ml",
        aliases=_ci("llm", "llms", "large language model", "large language models"),
    ),
    SkillDefinition(
        canonical="RAG",
        category="data_ml",
        aliases=_ci("rag", "retrieval-augmented generation", "retrieval augmented generation"),
    ),
    SkillDefinition(
        canonical="MLOps",
        category="data_ml",
        aliases=_ci("mlops", "ml ops", "mlflow"),
    ),
    # Architecture, APIs & Distributed Systems
    SkillDefinition(
        canonical="REST APIs",
        category="architecture_api",
        aliases=_ci("rest", "restful", "rest api", "rest apis", "openapi", "swagger"),
    ),
    SkillDefinition(
        canonical="GraphQL",
        category="architecture_api",
        aliases=_ci("graphql", "gql"),
    ),
    SkillDefinition(
        canonical="gRPC",
        category="architecture_api",
        aliases=_ci("grpc", "protobuf", "protocol buffers"),
    ),
    SkillDefinition(
        canonical="Microservices",
        category="architecture_api",
        aliases=_ci("microservices", "microservice architecture"),
    ),
    SkillDefinition(
        canonical="Distributed Systems",
        category="architecture_api",
        aliases=_ci("distributed systems", "distributed architecture"),
    ),
    SkillDefinition(
        canonical="System Design",
        category="architecture_api",
        aliases=_ci("system design", "architecture design"),
    ),
    SkillDefinition(
        canonical="Event-Driven Architecture",
        category="architecture_api",
        aliases=_ci("event-driven", "event driven", "event-driven architecture"),
    ),
    # Testing & Quality
    SkillDefinition(
        canonical="pytest",
        category="testing_qa",
        aliases=_ci("pytest", "py.test"),
    ),
    SkillDefinition(
        canonical="Playwright",
        category="testing_qa",
        aliases=_ci("playwright"),
    ),
    SkillDefinition(
        canonical="Selenium",
        category="testing_qa",
        aliases=_ci("selenium"),
    ),
    SkillDefinition(
        canonical="Jest",
        category="testing_qa",
        aliases=_ci("jest", "vitest"),
    ),
    SkillDefinition(
        canonical="Automated Testing",
        category="testing_qa",
        aliases=_ci(
            "automated testing",
            "unit testing",
            "integration testing",
            "end-to-end testing",
            "e2e testing",
            "tdd",
            "test-driven development",
        ),
    ),
    # Security & Identity
    SkillDefinition(
        canonical="OAuth / OIDC",
        category="security",
        aliases=_ci("oauth", "oauth2", "oauth 2.0", "oidc", "openid connect"),
    ),
    SkillDefinition(
        canonical="SSO / SAML",
        category="security",
        aliases=_ci("sso", "saml", "single sign-on"),
    ),
    SkillDefinition(
        canonical="Application Security",
        category="security",
        aliases=_ci("appsec", "application security", "owasp", "threat modeling", "rbac"),
    ),
)


@dataclass(frozen=True)
class CompiledAlias:
    """Pre-compiled regex matcher for a single taxonomy alias."""

    skill: SkillDefinition
    rule: AliasRule
    pattern: re.Pattern[str]


def _compile_alias_pattern(rule: AliasRule) -> re.Pattern[str]:
    """Compile a boundary-aware regex for an alias without false substring hits."""
    escaped = re.escape(rule.text)
    # Allow flexible whitespace inside multi-word aliases.
    escaped = escaped.replace(r"\ ", r"\s+")

    # Left boundary: cannot be preceded by alphanumeric or underscore (or dot for .NET).
    left = r"(?<![A-Za-z0-9_])"
    if rule.text.startswith("."):
        left = r"(?<![A-Za-z0-9_.])"

    # Right boundary: cannot be followed by alphanumeric, underscore, +, or #
    # (prevents matching C inside C++ or C#, or Java inside JavaScript).
    right = r"(?![A-Za-z0-9_+#])"
    if rule.text.endswith("+") or rule.text.endswith("#"):
        right = r"(?![A-Za-z0-9_])"

    # Optional negative lookbehind / lookahead for disambiguation (e.g., Go / C / R).
    prefix = ""
    if rule.not_preceded_by:
        joined = "|".join(re.escape(item) for item in rule.not_preceded_by)
        prefix = rf"(?<!(?:{joined})\s)"

    suffix = ""
    if rule.not_followed_by:
        parts: list[str] = []
        for item in rule.not_followed_by:
            if item.isalnum():
                parts.append(rf"\s+{re.escape(item)}\b")
                parts.append(rf"-{re.escape(item)}\b")
            else:
                parts.append(rf"\s*{re.escape(item)}")
        suffix = rf"(?!(?:{'|'.join(parts)}))"

    flags = 0 if rule.case_sensitive else re.IGNORECASE
    return re.compile(f"{prefix}{left}{escaped}{right}{suffix}", flags)


class SkillTaxonomy:
    """Immutable-view skill taxonomy with compiled alias matchers."""

    def __init__(self, definitions: tuple[SkillDefinition, ...]) -> None:
        self._definitions: tuple[SkillDefinition, ...] = tuple(
            sorted(definitions, key=lambda d: (d.category, d.canonical.lower()))
        )
        self._by_canonical: dict[str, SkillDefinition] = {
            d.canonical.lower(): d for d in self._definitions
        }
        compiled: list[CompiledAlias] = []
        for definition in self._definitions:
            for rule in definition.aliases:
                compiled.append(
                    CompiledAlias(
                        skill=definition,
                        rule=rule,
                        pattern=_compile_alias_pattern(rule),
                    )
                )
        # Match longer aliases first so specific tokens (e.g., "React Native", "C++")
        # take precedence over shorter substrings (e.g., "React", "C").
        compiled.sort(key=lambda item: (-len(item.rule.text), item.skill.canonical.lower()))
        self._compiled: tuple[CompiledAlias, ...] = tuple(compiled)

    @property
    def definitions(self) -> tuple[SkillDefinition, ...]:
        return self._definitions

    @property
    def compiled_aliases(self) -> tuple[CompiledAlias, ...]:
        return self._compiled

    @property
    def categories(self) -> list[str]:
        return sorted({d.category for d in self._definitions})

    def get(self, canonical: str) -> SkillDefinition | None:
        return self._by_canonical.get(canonical.lower())

    def resolve_alias(self, token: str) -> SkillDefinition | None:
        """Resolve an exact skill name or alias token to its canonical definition."""
        cleaned = token.strip()
        if not cleaned:
            return None
        direct = self._by_canonical.get(cleaned.lower())
        if direct is not None:
            return direct
        for item in self._compiled:
            if item.rule.case_sensitive:
                if cleaned == item.rule.text:
                    return item.skill
            elif cleaned.lower() == item.rule.text.lower():
                return item.skill
        return None

    def filter(
        self,
        *,
        category: str | None = None,
        search: str | None = None,
    ) -> list[SkillDefinition]:
        """Filter definitions by category and/or substring query."""
        results = list(self._definitions)
        if category:
            cat_lower = category.strip().lower()
            results = [d for d in results if d.category.lower() == cat_lower]
        if search:
            needle = search.strip().lower()
            results = [
                d
                for d in results
                if needle in d.canonical.lower()
                or needle in d.category.lower()
                or any(needle in alias.text.lower() for alias in d.aliases)
            ]
        return results


def default_taxonomy() -> SkillTaxonomy:
    """Return the built-in canonical skill taxonomy."""
    return SkillTaxonomy(_DEFAULT_SKILL_DEFINITIONS)


def load_taxonomy(
    custom_path: str | Path | None = None,
    *,
    replace: bool = False,
) -> SkillTaxonomy:
    """Load the built-in taxonomy, optionally merged with or replaced by a JSON file."""
    if custom_path is None:
        return default_taxonomy()

    path = Path(custom_path)
    if not path.exists():
        raise TaxonomyError(f"Taxonomy file not found: {path}")

    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise TaxonomyError(f"Failed to parse taxonomy JSON '{path}': {exc}") from exc

    if isinstance(raw, dict) and "skills" in raw:
        entries = raw["skills"]
    elif isinstance(raw, list):
        entries = raw
    else:
        raise TaxonomyError(
            "Taxonomy JSON must be a list of skill objects or an object with a 'skills' key."
        )

    if not isinstance(entries, list) or not entries:
        raise TaxonomyError("Taxonomy 'skills' list must be a non-empty JSON array.")

    merged: dict[str, SkillDefinition] = {}
    if not replace:
        for definition in _DEFAULT_SKILL_DEFINITIONS:
            merged[definition.canonical.lower()] = definition

    for idx, entry in enumerate(entries):
        if not isinstance(entry, dict):
            raise TaxonomyError(f"Taxonomy entry #{idx} must be a JSON object.")
        canonical = entry.get("canonical")
        category = entry.get("category", "custom")
        raw_aliases = entry.get("aliases")

        if not isinstance(canonical, str) or not canonical.strip():
            raise TaxonomyError(f"Taxonomy entry #{idx} requires a non-empty 'canonical' string.")
        if not isinstance(category, str) or not category.strip():
            raise TaxonomyError(f"Taxonomy entry #{idx} has an invalid 'category' value.")

        canonical_clean = canonical.strip()
        category_clean = category.strip()

        parsed_aliases: list[AliasRule] = []
        if raw_aliases is None:
            parsed_aliases.append(AliasRule(text=canonical_clean, case_sensitive=False))
        elif isinstance(raw_aliases, list):
            for alias_item in raw_aliases:
                if isinstance(alias_item, str) and alias_item.strip():
                    parsed_aliases.append(AliasRule(text=alias_item.strip(), case_sensitive=False))
                elif isinstance(alias_item, dict) and isinstance(alias_item.get("text"), str):
                    text_val = alias_item["text"].strip()
                    if not text_val:
                        raise TaxonomyError(
                            f"Taxonomy entry '{canonical_clean}' has an empty alias."
                        )
                    parsed_aliases.append(
                        AliasRule(
                            text=text_val,
                            case_sensitive=bool(alias_item.get("case_sensitive", False)),
                        )
                    )
                else:
                    raise TaxonomyError(
                        f"Taxonomy entry '{canonical_clean}' contains an invalid alias: "
                        f"{alias_item!r}"
                    )
        else:
            raise TaxonomyError(f"Taxonomy entry '{canonical_clean}' 'aliases' must be a list.")

        if not any(a.text.lower() == canonical_clean.lower() for a in parsed_aliases):
            parsed_aliases.insert(0, AliasRule(text=canonical_clean, case_sensitive=False))

        key = canonical_clean.lower()
        if key in merged:
            existing = merged[key]
            existing_keys = {(a.text.lower(), a.case_sensitive) for a in existing.aliases}
            combined = list(existing.aliases)
            for alias in parsed_aliases:
                if (alias.text.lower(), alias.case_sensitive) not in existing_keys:
                    combined.append(alias)
                    existing_keys.add((alias.text.lower(), alias.case_sensitive))
            merged[key] = SkillDefinition(
                canonical=existing.canonical,
                category=category_clean if entry.get("category") else existing.category,
                aliases=tuple(combined),
            )
        else:
            merged[key] = SkillDefinition(
                canonical=canonical_clean,
                category=category_clean,
                aliases=tuple(parsed_aliases),
            )

    return SkillTaxonomy(tuple(merged.values()))
