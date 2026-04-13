#!/usr/bin/env python3
"""Pandas version of the descriptive statistics task."""

from __future__ import annotations

import argparse
import ast
import math
from io import StringIO
from pathlib import Path

import pandas as pd


EMPTY_MARKERS = {"", "na", "n/a", "nan", "none", "null", "missing", "not available"}
BOUND_COLUMNS = {"estimated_audience_size", "impressions", "spend"}
DATE_FORMATS = ("%Y-%m-%d", "%m/%d/%Y", "%Y/%m/%d")


def build_argument_parser() -> argparse.ArgumentParser:
    parser_shell = argparse.ArgumentParser(
        description="Compute descriptive statistics with pandas."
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


def bound_midpoint_from_text(raw_token: object) -> float | None:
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
    return (float(lower_piece) + float(upper_piece)) / 2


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


def date_series_from_text(source_series: pd.Series) -> pd.Series:
    parsed_candidates = pd.Series(pd.NaT, index=source_series.index, dtype="datetime64[ns]")
    for date_pattern in DATE_FORMATS:
        fresh_attempt = pd.to_datetime(source_series, format=date_pattern, errors="coerce")
        parsed_candidates = parsed_candidates.fillna(fresh_attempt)
    return parsed_candidates


def numeric_series_from_text(source_series: pd.Series) -> pd.Series:
    polished_series = source_series.astype(str).str.strip()
    polished_series = polished_series.str.replace("$", "", regex=False)
    polished_series = polished_series.str.replace(",", "", regex=False)
    polished_series = polished_series.str.replace("%", "", regex=False)
    polished_series = polished_series.mask(polished_series.str.lower().isin(EMPTY_MARKERS))
    return pd.to_numeric(polished_series, errors="coerce")


def infer_column_personality(field_name: str, source_series: pd.Series) -> str:
    nonblank_series = source_series[~source_series.map(is_blankish)]
    if nonblank_series.empty:
        return "empty"
    if field_name in BOUND_COLUMNS:
        midpoint_series = nonblank_series.map(bound_midpoint_from_text)
        if midpoint_series.notna().all():
            return "bounded_numeric"
    numeric_candidate = numeric_series_from_text(nonblank_series)
    if numeric_candidate.notna().all():
        return "numeric"
    date_candidate = date_series_from_text(nonblank_series)
    if date_candidate.notna().all():
        return "date"
    return "categorical"


def manual_stat_card(numeric_series: pd.Series) -> dict[str, float | int | None]:
    numeric_trail = [float(item) for item in numeric_series.dropna().tolist()]
    if not numeric_trail:
        return {
            "count": 0,
            "mean": None,
            "minimum": None,
            "maximum": None,
            "std_dev": None,
            "median": None,
        }
    center_value = sum(numeric_trail) / len(numeric_trail)
    if len(numeric_trail) < 2:
        spread_value = 0.0
    else:
        squared_gap_sum = sum((item - center_value) ** 2 for item in numeric_trail)
        spread_value = math.sqrt(squared_gap_sum / (len(numeric_trail) - 1))
    ordered_trail = sorted(numeric_trail)
    middle_index = len(ordered_trail) // 2
    if len(ordered_trail) % 2 == 1:
        median_piece = ordered_trail[middle_index]
    else:
        median_piece = (ordered_trail[middle_index - 1] + ordered_trail[middle_index]) / 2
    return {
        "count": len(numeric_trail),
        "mean": center_value,
        "minimum": min(numeric_trail),
        "maximum": max(numeric_trail),
        "std_dev": spread_value,
        "median": median_piece,
    }


def render_number(raw_number: float | int | None) -> str:
    if raw_number is None or pd.isna(raw_number):
        return "n/a"
    if isinstance(raw_number, int):
        return f"{raw_number:,}"
    return f"{float(raw_number):,.2f}"


def build_typed_table(advertising_frame: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, str]]:
    typed_table = pd.DataFrame(index=advertising_frame.index)
    type_ledger: dict[str, str] = {}

    for field_name in advertising_frame.columns:
        field_personality = infer_column_personality(field_name, advertising_frame[field_name])
        type_ledger[field_name] = field_personality
        if field_personality == "numeric":
            typed_table[field_name] = numeric_series_from_text(advertising_frame[field_name])
        elif field_personality == "bounded_numeric":
            typed_table[f"{field_name}_midpoint"] = advertising_frame[field_name].map(bound_midpoint_from_text)
        elif field_personality == "date":
            typed_table[field_name] = date_series_from_text(advertising_frame[field_name])
        else:
            typed_table[field_name] = advertising_frame[field_name].mask(
                advertising_frame[field_name].map(is_blankish)
            )

    return typed_table, type_ledger


def print_basic_structure(advertising_frame: pd.DataFrame) -> None:
    print("PANDAS DESCRIPTIVE STATISTICS")
    print("=" * 30)
    print(f"Shape: {advertising_frame.shape[0]:,} rows x {advertising_frame.shape[1]:,} columns")
    print()
    print("Raw dtypes")
    print("-" * 10)
    print(advertising_frame.dtypes.to_string())
    print()
    print("info()")
    print("-" * 6)
    buffer_harbor = StringIO()
    advertising_frame.info(buf=buffer_harbor)
    print(buffer_harbor.getvalue())


def print_missing_report(advertising_frame: pd.DataFrame, type_ledger: dict[str, str]) -> None:
    print("Missing values and inferred types")
    print("-" * 34)
    missing_counts = advertising_frame.apply(lambda series: series.map(is_blankish).sum())
    missing_percentages = missing_counts / len(advertising_frame) * 100
    for field_name in advertising_frame.columns:
        print(
            f"{field_name}: missing={int(missing_counts[field_name]):,} "
            f"({missing_percentages[field_name]:.2f}%), inferred_type={type_ledger[field_name]}"
        )


def print_describe_blocks(typed_table: pd.DataFrame) -> None:
    print()
    print("DataFrame.describe(include='all') on typed columns")
    print("-" * 50)
    with pd.option_context("display.max_columns", None, "display.width", 220):
        print(typed_table.describe(include="all").to_string())


def print_categorical_details(
    advertising_frame: pd.DataFrame,
    type_ledger: dict[str, str],
    top_limit: int,
) -> None:
    print()
    print("Categorical columns: nunique() and value_counts()")
    print("-" * 48)
    categorical_fields = [
        field_name for field_name, field_type in type_ledger.items() if field_type == "categorical"
    ]
    for field_name in categorical_fields:
        cleaned_series = advertising_frame[field_name].mask(advertising_frame[field_name].map(is_blankish))
        print()
        print(f"[{field_name}]")
        print(f"non-null count: {cleaned_series.notna().sum():,}")
        print(f"unique values: {cleaned_series.nunique(dropna=True):,}")
        print(cleaned_series.value_counts(dropna=True).head(top_limit).to_string())


def print_numeric_comparison(
    advertising_frame: pd.DataFrame,
    type_ledger: dict[str, str],
) -> None:
    print()
    print("Numeric verification against manual formulas")
    print("-" * 45)
    for field_name, field_type in type_ledger.items():
        if field_type == "numeric":
            pandas_series = numeric_series_from_text(advertising_frame[field_name])
            comparison_label = field_name
        elif field_type == "bounded_numeric":
            pandas_series = advertising_frame[field_name].map(bound_midpoint_from_text)
            comparison_label = f"{field_name}_midpoint"
        else:
            continue

        pandas_card = {
            "count": int(pandas_series.count()),
            "mean": pandas_series.mean(),
            "minimum": pandas_series.min(),
            "maximum": pandas_series.max(),
            "std_dev": pandas_series.std(ddof=1),
            "median": pandas_series.median(),
        }
        manual_card = manual_stat_card(pandas_series)
        fields_agree = True
        for stat_name, manual_value in manual_card.items():
            pandas_value = pandas_card[stat_name]
            if manual_value is None and pd.isna(pandas_value):
                continue
            if stat_name == "count":
                fields_agree = fields_agree and int(manual_value) == int(pandas_value)
            else:
                fields_agree = fields_agree and math.isclose(
                    float(manual_value), float(pandas_value), rel_tol=1e-9, abs_tol=1e-9
                )

        print()
        print(f"[{comparison_label}] match={fields_agree}")
        print(
            "pandas: count={count}, mean={mean}, min={minimum}, max={maximum}, "
            "std_dev={std_dev}, median={median}".format(
                count=render_number(pandas_card["count"]),
                mean=render_number(pandas_card["mean"]),
                minimum=render_number(pandas_card["minimum"]),
                maximum=render_number(pandas_card["maximum"]),
                std_dev=render_number(pandas_card["std_dev"]),
                median=render_number(pandas_card["median"]),
            )
        )


def print_focus_findings(advertising_frame: pd.DataFrame) -> None:
    spend_midpoints = advertising_frame["spend"].map(bound_midpoint_from_text)
    enriched_frame = advertising_frame.assign(spend_midpoint=spend_midpoints)
    start_dates = date_series_from_text(enriched_frame["ad_delivery_start_time"])
    enriched_frame = enriched_frame.assign(delivery_month=start_dates.dt.strftime("%Y-%m"))

    mention_counter = {}
    for mention_pack in enriched_frame["illuminating_mentions"].map(literal_list_from_text):
        for mention_name in mention_pack:
            mention_counter[mention_name] = mention_counter.get(mention_name, 0) + 1

    print()
    print("Dataset-focused findings")
    print("-" * 24)
    print(f"Estimated total spend midpoint: ${enriched_frame['spend_midpoint'].sum():,.2f}")

    print()
    print("Top bylines by estimated spend midpoint:")
    print(enriched_frame.groupby("bylines")["spend_midpoint"].sum().sort_values(ascending=False).head(10).to_string())

    print()
    print("Top page names by estimated spend midpoint:")
    print(enriched_frame.groupby("page_name")["spend_midpoint"].sum().sort_values(ascending=False).head(10).to_string())

    print()
    print("Top months by estimated spend midpoint:")
    print(
        enriched_frame.groupby("delivery_month")["spend_midpoint"]
        .sum()
        .sort_values(ascending=False)
        .head(10)
        .to_string()
    )

    print()
    print("Most frequent candidate mentions:")
    for mention_name, mention_count in sorted(
        mention_counter.items(), key=lambda item: item[1], reverse=True
    )[:10]:
        print(f"  - {mention_name}: {mention_count:,}")


def main() -> None:
    parser_shell = build_argument_parser()
    cli_bundle = parser_shell.parse_args()
    csv_path = Path(cli_bundle.csv_path).expanduser()

    if not csv_path.exists():
        raise SystemExit(
            f"Could not find {csv_path}. Download the dataset and pass its path, "
            "or place it at data/fb_ads_president_scored_anon.csv."
        )

    advertising_frame = pd.read_csv(csv_path, dtype=str, keep_default_na=False)
    typed_table, type_ledger = build_typed_table(advertising_frame)

    print_basic_structure(advertising_frame)
    print_missing_report(advertising_frame, type_ledger)
    print_describe_blocks(typed_table)
    print_categorical_details(advertising_frame, type_ledger, cli_bundle.top_limit)
    print_numeric_comparison(advertising_frame, type_ledger)
    print_focus_findings(advertising_frame)


if __name__ == "__main__":
    main()
