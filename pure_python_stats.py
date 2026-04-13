#!/usr/bin/env python3
"""Descriptive statistics for the 2024 Facebook political ads CSV.

This script intentionally uses only Python's standard library.
"""

from __future__ import annotations

import argparse
import ast
import csv
import math
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path


EMPTY_MARKERS = {"", "na", "n/a", "nan", "none", "null", "missing", "not available"}
BOUND_COLUMNS = {"estimated_audience_size", "impressions", "spend"}
DATE_FORMATS = ("%Y-%m-%d", "%m/%d/%Y", "%Y/%m/%d")


def build_argument_parser() -> argparse.ArgumentParser:
    parser_shell = argparse.ArgumentParser(
        description="Compute descriptive statistics without pandas or numpy."
    )
    parser_shell.add_argument(
        "csv_path",
        nargs="?",
        default="data/fb_ads_president_scored_anon.csv",
        help="Path to fb_ads_president_scored_anon.csv.",
    )
    parser_shell.add_argument(
        "--top-limit",
        type=int,
        default=5,
        help="Number of frequent categorical values to print.",
    )
    return parser_shell


def is_blankish(raw_token: object) -> bool:
    if raw_token is None:
        return True
    return str(raw_token).strip().lower() in EMPTY_MARKERS


def number_from_text(raw_token: object) -> float | None:
    if is_blankish(raw_token):
        return None
    polished_token = str(raw_token).strip()
    for removable_piece in ("$", ","):
        polished_token = polished_token.replace(removable_piece, "")
    if polished_token.endswith("%"):
        polished_token = polished_token[:-1]
    try:
        return float(polished_token)
    except ValueError:
        return None


def date_from_text(raw_token: object) -> datetime | None:
    if is_blankish(raw_token):
        return None
    polished_token = str(raw_token).strip()
    for date_pattern in DATE_FORMATS:
        try:
            return datetime.strptime(polished_token, date_pattern)
        except ValueError:
            continue
    return None


def bound_pair_from_text(raw_token: object) -> tuple[float, float] | None:
    if is_blankish(raw_token):
        return None
    try:
        decoded_bundle = ast.literal_eval(str(raw_token))
    except (ValueError, SyntaxError):
        return None
    if not isinstance(decoded_bundle, dict):
        return None

    lower_piece = number_from_text(decoded_bundle.get("lower_bound"))
    upper_piece = number_from_text(decoded_bundle.get("upper_bound"))
    if lower_piece is None and upper_piece is None:
        return None
    if lower_piece is None:
        lower_piece = upper_piece
    if upper_piece is None:
        upper_piece = lower_piece
    return float(lower_piece), float(upper_piece)


def midpoint_from_bound(raw_token: object) -> float | None:
    decoded_pair = bound_pair_from_text(raw_token)
    if decoded_pair is None:
        return None
    lower_piece, upper_piece = decoded_pair
    return (lower_piece + upper_piece) / 2


def literal_list_from_text(raw_token: object) -> list[str]:
    if is_blankish(raw_token):
        return []
    try:
        decoded_items = ast.literal_eval(str(raw_token))
    except (ValueError, SyntaxError):
        return []
    if not isinstance(decoded_items, list):
        return []
    return [str(item).strip() for item in decoded_items if str(item).strip()]


def sample_standard_deviation(numeric_trail: list[float]) -> float:
    if len(numeric_trail) < 2:
        return 0.0
    center_value = sum(numeric_trail) / len(numeric_trail)
    squared_gap_sum = sum((item - center_value) ** 2 for item in numeric_trail)
    return math.sqrt(squared_gap_sum / (len(numeric_trail) - 1))


def median_value(numeric_trail: list[float]) -> float | None:
    if not numeric_trail:
        return None
    ordered_trail = sorted(numeric_trail)
    middle_index = len(ordered_trail) // 2
    if len(ordered_trail) % 2 == 1:
        return ordered_trail[middle_index]
    return (ordered_trail[middle_index - 1] + ordered_trail[middle_index]) / 2


def numeric_profile(numeric_trail: list[float]) -> dict[str, float | int | None]:
    if not numeric_trail:
        return {
            "count": 0,
            "mean": None,
            "minimum": None,
            "maximum": None,
            "std_dev": None,
            "median": None,
        }
    return {
        "count": len(numeric_trail),
        "mean": sum(numeric_trail) / len(numeric_trail),
        "minimum": min(numeric_trail),
        "maximum": max(numeric_trail),
        "std_dev": sample_standard_deviation(numeric_trail),
        "median": median_value(numeric_trail),
    }


def categorical_profile(raw_trail: list[str], top_limit: int) -> dict[str, object]:
    nonblank_trail = [item for item in raw_trail if not is_blankish(item)]
    frequency_board = Counter(nonblank_trail)
    top_entries = frequency_board.most_common(top_limit)
    champion_value, champion_count = ("", 0)
    if top_entries:
        champion_value, champion_count = top_entries[0]
    return {
        "count": len(nonblank_trail),
        "unique": len(frequency_board),
        "mode": champion_value,
        "mode_frequency": champion_count,
        "top_values": top_entries,
    }


def infer_column_personality(field_name: str, raw_trail: list[str]) -> str:
    nonblank_trail = [item for item in raw_trail if not is_blankish(item)]
    if not nonblank_trail:
        return "empty"
    if field_name in BOUND_COLUMNS and all(bound_pair_from_text(item) for item in nonblank_trail):
        return "bounded_numeric"
    if all(number_from_text(item) is not None for item in nonblank_trail):
        return "numeric"
    if all(date_from_text(item) is not None for item in nonblank_trail):
        return "date"
    return "categorical"


def render_number(raw_number: float | int | None) -> str:
    if raw_number is None:
        return "n/a"
    if isinstance(raw_number, int):
        return f"{raw_number:,}"
    return f"{raw_number:,.2f}"


def load_column_harvest(csv_path: Path) -> tuple[list[str], dict[str, list[str]], int]:
    with csv_path.open(newline="", encoding="utf-8-sig") as source_stream:
        ledger_reader = csv.DictReader(source_stream)
        if ledger_reader.fieldnames is None:
            raise ValueError("The CSV file has no header row.")

        field_roster = list(ledger_reader.fieldnames)
        column_harvest: dict[str, list[str]] = {field: [] for field in field_roster}
        observed_rows = 0

        for ledger_record in ledger_reader:
            observed_rows += 1
            for field_name in field_roster:
                column_harvest[field_name].append(ledger_record.get(field_name, ""))

    return field_roster, column_harvest, observed_rows


def build_focus_findings(
    field_roster: list[str],
    column_harvest: dict[str, list[str]],
) -> dict[str, object]:
    spend_by_byline: defaultdict[str, float] = defaultdict(float)
    spend_by_page: defaultdict[str, float] = defaultdict(float)
    spend_by_month: defaultdict[str, float] = defaultdict(float)
    mention_counter: Counter[str] = Counter()
    start_date_counter: Counter[str] = Counter()
    total_spend_midpoint = 0.0

    zipped_records = zip(*(column_harvest[field] for field in field_roster))
    for record_tuple in zipped_records:
        ledger_record = dict(zip(field_roster, record_tuple))
        spend_midpoint = midpoint_from_bound(ledger_record.get("spend")) or 0.0
        total_spend_midpoint += spend_midpoint

        byline_name = ledger_record.get("bylines") or "(missing byline)"
        page_name = ledger_record.get("page_name") or "(missing page)"
        spend_by_byline[byline_name] += spend_midpoint
        spend_by_page[page_name] += spend_midpoint

        start_stamp = ledger_record.get("ad_delivery_start_time", "")
        parsed_start = date_from_text(start_stamp)
        if parsed_start is not None:
            month_key = parsed_start.strftime("%Y-%m")
            spend_by_month[month_key] += spend_midpoint
            start_date_counter[start_stamp] += 1

        for mention_name in literal_list_from_text(ledger_record.get("illuminating_mentions")):
            mention_counter[mention_name] += 1

    return {
        "total_spend_midpoint": total_spend_midpoint,
        "top_bylines": sorted(spend_by_byline.items(), key=lambda item: item[1], reverse=True)[:10],
        "top_pages": sorted(spend_by_page.items(), key=lambda item: item[1], reverse=True)[:10],
        "top_months": sorted(spend_by_month.items(), key=lambda item: item[1], reverse=True)[:10],
        "top_mentions": mention_counter.most_common(10),
        "top_start_dates": start_date_counter.most_common(10),
    }


def print_overall_summary(
    csv_path: Path,
    field_roster: list[str],
    column_harvest: dict[str, list[str]],
    observed_rows: int,
) -> None:
    print("PURE PYTHON DESCRIPTIVE STATISTICS")
    print("=" * 42)
    print(f"CSV path: {csv_path}")
    print(f"Total row count: {observed_rows:,}")
    print(f"Total column count: {len(field_roster):,}")
    print()
    print("Missing values and inferred types")
    print("-" * 34)
    for field_name in field_roster:
        missing_count = sum(1 for item in column_harvest[field_name] if is_blankish(item))
        missing_share = (missing_count / observed_rows * 100) if observed_rows else 0
        field_personality = infer_column_personality(field_name, column_harvest[field_name])
        print(
            f"{field_name}: missing={missing_count:,} ({missing_share:.2f}%), "
            f"inferred_type={field_personality}"
        )


def print_column_profiles(
    field_roster: list[str],
    column_harvest: dict[str, list[str]],
    top_limit: int,
) -> None:
    print()
    print("Column-level statistics")
    print("-" * 23)
    for field_name in field_roster:
        raw_trail = column_harvest[field_name]
        field_personality = infer_column_personality(field_name, raw_trail)
        print()
        print(f"[{field_name}] {field_personality}")

        if field_personality == "numeric":
            numeric_trail = [number_from_text(item) for item in raw_trail if number_from_text(item) is not None]
            stats_card = numeric_profile(numeric_trail)
            print(
                "count={count}, mean={mean}, min={minimum}, max={maximum}, "
                "std_dev={std_dev}, median={median}".format(
                    count=render_number(stats_card["count"]),
                    mean=render_number(stats_card["mean"]),
                    minimum=render_number(stats_card["minimum"]),
                    maximum=render_number(stats_card["maximum"]),
                    std_dev=render_number(stats_card["std_dev"]),
                    median=render_number(stats_card["median"]),
                )
            )
        elif field_personality == "bounded_numeric":
            numeric_trail = [
                midpoint_from_bound(item) for item in raw_trail if midpoint_from_bound(item) is not None
            ]
            stats_card = numeric_profile(numeric_trail)
            print("parsed as lower/upper-bound dictionaries; statistics use midpoint values")
            print(
                "count={count}, mean={mean}, min={minimum}, max={maximum}, "
                "std_dev={std_dev}, median={median}".format(
                    count=render_number(stats_card["count"]),
                    mean=render_number(stats_card["mean"]),
                    minimum=render_number(stats_card["minimum"]),
                    maximum=render_number(stats_card["maximum"]),
                    std_dev=render_number(stats_card["std_dev"]),
                    median=render_number(stats_card["median"]),
                )
            )
        elif field_personality == "date":
            nonblank_dates = [item for item in raw_trail if not is_blankish(item)]
            parsed_dates = [date_from_text(item) for item in nonblank_dates]
            print(f"count={len(nonblank_dates):,}")
            print(f"min={min(parsed_dates).date() if parsed_dates else 'n/a'}")
            print(f"max={max(parsed_dates).date() if parsed_dates else 'n/a'}")
        else:
            stats_card = categorical_profile(raw_trail, top_limit)
            print(
                f"count={stats_card['count']:,}, unique={stats_card['unique']:,}, "
                f"mode={stats_card['mode']!r}, mode_frequency={stats_card['mode_frequency']:,}"
            )
            print("top values:")
            for value_label, value_count in stats_card["top_values"]:
                print(f"  - {value_label!r}: {value_count:,}")


def print_focus_findings(focus_bundle: dict[str, object]) -> None:
    print()
    print("Dataset-focused findings")
    print("-" * 24)
    print(f"Estimated total spend midpoint: ${focus_bundle['total_spend_midpoint']:,.2f}")

    print()
    print("Top bylines by estimated spend midpoint:")
    for byline_name, spend_total in focus_bundle["top_bylines"]:
        print(f"  - {byline_name}: ${spend_total:,.2f}")

    print()
    print("Top page names by estimated spend midpoint:")
    for page_name, spend_total in focus_bundle["top_pages"]:
        print(f"  - {page_name}: ${spend_total:,.2f}")

    print()
    print("Top months by estimated spend midpoint:")
    for month_key, spend_total in focus_bundle["top_months"]:
        print(f"  - {month_key}: ${spend_total:,.2f}")

    print()
    print("Most frequent candidate mentions:")
    for mention_name, mention_count in focus_bundle["top_mentions"]:
        print(f"  - {mention_name}: {mention_count:,}")

    print()
    print("Most common ad delivery start dates:")
    for start_stamp, start_count in focus_bundle["top_start_dates"]:
        print(f"  - {start_stamp}: {start_count:,}")


def main() -> None:
    parser_shell = build_argument_parser()
    cli_bundle = parser_shell.parse_args()
    csv_path = Path(cli_bundle.csv_path).expanduser()

    if not csv_path.exists():
        raise SystemExit(
            f"Could not find {csv_path}. Download the dataset and pass its path, "
            "or place it at data/fb_ads_president_scored_anon.csv."
        )

    field_roster, column_harvest, observed_rows = load_column_harvest(csv_path)
    print_overall_summary(csv_path, field_roster, column_harvest, observed_rows)
    print_column_profiles(field_roster, column_harvest, cli_bundle.top_limit)
    focus_bundle = build_focus_findings(field_roster, column_harvest)
    print_focus_findings(focus_bundle)


if __name__ == "__main__":
    main()
