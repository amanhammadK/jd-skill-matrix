"""Command-line interface for jd-skill-matrix."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from . import __version__
from .bias import analyze_jd_bias
from .extractor import extract_jd_file, extract_profile_file
from .formatters import (
    format_bias_report,
    format_comparison,
    format_extracted_skills,
    format_taxonomy,
)
from .matrix import compare_files
from .models import BatchComparisonResult
from .taxonomy import TaxonomyError, load_taxonomy


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="jd-skill-matrix",
        description=(
            "Deterministic, auditable skill-taxonomy extractor and coverage matrix CLI "
            "comparing job descriptions against candidate or project profiles."
        ),
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {__version__}",
    )

    subparsers = parser.add_subparsers(dest="command", required=True)

    # compare subcommand
    compare_cmd = subparsers.add_parser(
        "compare",
        help="Compare a job description against one or more candidate/project profiles.",
    )
    compare_cmd.add_argument("jd", help="Path to job description file (Markdown or TXT).")
    compare_cmd.add_argument(
        "profiles",
        nargs="+",
        help="One or more profile/portfolio files (Markdown, TXT, or JSON).",
    )
    compare_cmd.add_argument(
        "--taxonomy",
        default=None,
        help="Path to custom JSON skill taxonomy to extend or replace defaults.",
    )
    compare_cmd.add_argument(
        "--replace-taxonomy",
        action="store_true",
        help="Replace the built-in taxonomy instead of merging when --taxonomy is given.",
    )
    compare_cmd.add_argument(
        "--format",
        choices=("table", "markdown", "json"),
        default="table",
        help="Output format (default: table).",
    )
    compare_cmd.add_argument(
        "--fail-under",
        type=float,
        default=None,
        metavar="PCT",
        help="Exit with code 2 if required skill coverage is below PCT (0-100).",
    )
    compare_cmd.add_argument(
        "--no-bias-check",
        action="store_true",
        help="Skip fairness and exclusionary-jargon checks on the job description.",
    )

    # extract subcommand
    extract_cmd = subparsers.add_parser(
        "extract",
        help="Extract canonical skills and evidence excerpts from a single JD or profile.",
    )
    extract_cmd.add_argument("file", help="Path to JD (MD/TXT) or profile (MD/TXT/JSON).")
    extract_cmd.add_argument(
        "--mode",
        choices=("jd", "profile"),
        default="jd",
        help="Extraction mode: 'jd' (separates required/preferred) or 'profile' (default: jd).",
    )
    extract_cmd.add_argument(
        "--taxonomy",
        default=None,
        help="Path to custom JSON skill taxonomy.",
    )
    extract_cmd.add_argument(
        "--replace-taxonomy",
        action="store_true",
        help="Replace the built-in taxonomy instead of merging when --taxonomy is given.",
    )
    extract_cmd.add_argument(
        "--format",
        choices=("table", "markdown", "json"),
        default="table",
        help="Output format (default: table).",
    )

    # bias-check subcommand
    bias_cmd = subparsers.add_parser(
        "bias-check",
        help="Audit a job description for bias-coded wording and exclusionary jargon.",
    )
    bias_cmd.add_argument("jd", help="Path to job description file (Markdown or TXT).")
    bias_cmd.add_argument(
        "--format",
        choices=("table", "markdown", "json"),
        default="table",
        help="Output format (default: table).",
    )
    bias_cmd.add_argument(
        "--fail-on-high",
        action="store_true",
        help="Exit with code 2 if any high-severity fairness finding is detected.",
    )

    # taxonomy subcommand
    tax_cmd = subparsers.add_parser(
        "taxonomy",
        help="Inspect canonical skills and alias mappings in the taxonomy.",
    )
    tax_cmd.add_argument(
        "--taxonomy",
        default=None,
        help="Path to custom JSON skill taxonomy.",
    )
    tax_cmd.add_argument(
        "--replace-taxonomy",
        action="store_true",
        help="Replace the built-in taxonomy instead of merging when --taxonomy is given.",
    )
    tax_cmd.add_argument(
        "--category",
        default=None,
        help="Filter skills by taxonomy category (e.g., languages, cloud_infra, databases).",
    )
    tax_cmd.add_argument(
        "--search",
        default=None,
        help="Filter skills by canonical name, category, or alias substring.",
    )
    tax_cmd.add_argument(
        "--format",
        choices=("table", "markdown", "json"),
        default="table",
        help="Output format (default: table).",
    )

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """CLI entrypoint returning a POSIX exit code."""
    parser = _build_parser()
    args = parser.parse_args(argv)

    try:
        if args.command == "compare":
            if args.fail_under is not None and not (0.0 <= args.fail_under <= 100.0):
                raise ValueError("--fail-under must be between 0 and 100.")
            taxonomy = load_taxonomy(args.taxonomy, replace=args.replace_taxonomy)
            result = compare_files(
                args.jd,
                args.profiles,
                taxonomy=taxonomy,
                include_bias_check=not args.no_bias_check,
            )
            print(format_comparison(result, fmt=args.format))

            if args.fail_under is not None:
                if isinstance(result, BatchComparisonResult):
                    best_required = max(
                        (c.summary.required_coverage_pct for c in result.comparisons),
                        default=0.0,
                    )
                    if best_required < args.fail_under:
                        return 2
                elif result.summary.required_coverage_pct < args.fail_under:
                    return 2
            return 0

        if args.command == "extract":
            taxonomy = load_taxonomy(args.taxonomy, replace=args.replace_taxonomy)
            if args.mode == "jd":
                _, skills = extract_jd_file(args.file, taxonomy=taxonomy)
            else:
                _, skills = extract_profile_file(args.file, taxonomy=taxonomy)
            print(
                format_extracted_skills(
                    skills,
                    source=str(args.file),
                    mode=args.mode,
                    fmt=args.format,
                )
            )
            return 0

        if args.command == "bias-check":
            jd_path = Path(args.jd)
            if not jd_path.exists():
                raise FileNotFoundError(f"Job description file not found: {jd_path}")
            text = jd_path.read_text(encoding="utf-8")
            report = analyze_jd_bias(text, source=str(jd_path))
            print(format_bias_report(report, fmt=args.format))
            if args.fail_on_high and report.by_severity["high"] > 0:
                return 2
            return 0

        if args.command == "taxonomy":
            taxonomy = load_taxonomy(args.taxonomy, replace=args.replace_taxonomy)
            definitions = taxonomy.filter(category=args.category, search=args.search)
            print(format_taxonomy(definitions, fmt=args.format))
            return 0

        parser.error(f"Unknown command: {args.command}")
        return 2
    except (FileNotFoundError, TaxonomyError, ValueError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
