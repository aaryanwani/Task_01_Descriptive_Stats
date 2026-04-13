# Task_01_Descriptive_Stats

This repository completes Research Task 1: descriptive statistics with and without Pandas. It analyzes Facebook political advertising data from the 2024 U.S. presidential election using two independent scripts:

- `pure_python_stats.py` uses only the Python standard library.
- `pandas_stats.py` repeats the analysis with Pandas and verifies numeric results against manual formulas.

The scripts systematically analyze the dataset structure, infer column types, report missingness, compute descriptive statistics, and add campaign-focused summaries for spend, candidate mentions, and spending over time.

## Dataset

Source: Google Drive folder named "2024 Facebook Political Ads"

https://drive.google.com/drive/folders/1e9FnDRyA-MWt_wLQHCctS5Dw60iC87oW?usp=sharing

Expected file name:

```text
fb_ads_president_scored_anon.csv
```

Do not commit the CSV. Place it at:

```text
data/fb_ads_president_scored_anon.csv
```

or pass the file path directly when running either script.

## Setup

The pure-Python script needs no third-party packages. The Pandas script needs the dependency in `requirements.txt`.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

This project was verified with Python 3.14.3 and Pandas 3.0.2.

## Run

If the CSV is in `data/`:

```bash
python pure_python_stats.py
python pandas_stats.py
```

If the CSV is elsewhere:

```bash
python pure_python_stats.py "/path/to/fb_ads_president_scored_anon.csv"
python pandas_stats.py "/path/to/fb_ads_president_scored_anon.csv"
```

## What The Scripts Compute

For numeric columns, including the 0/1 illuminating flags, both scripts compute count, mean, minimum, maximum, sample standard deviation, and median.

For the bound-style columns `estimated_audience_size`, `impressions`, and `spend`, the source stores values as lower and upper bounds. Both scripts parse those dictionaries and use midpoint estimates for statistics and spending summaries.

For categorical columns, the scripts compute non-null count, number of unique values, mode with frequency, and the top five values by frequency.

For the dataset overall, the scripts report total rows, total columns, missing value counts and percentages, and inferred column types.

## Summary Of Findings

The dataset contains 246,745 rows and 40 columns. Missingness is low: `ad_delivery_stop_time` is missing 2,159 values, or 0.87 percent, `bylines` is missing 1,009 values, or 0.41 percent, and `estimated_audience_size` is missing 579 values, or 0.23 percent.

Using midpoint estimates for the bounded `spend` column, total observed spending is about $261.99 million. Spending is highly concentrated. The top bylines by estimated spend are `HARRIS VICTORY FUND` at about $52.89 million, `HARRIS FOR PRESIDENT` at about $46.59 million, and `BIDEN VICTORY FUND` at about $34.48 million.

The top page by estimated spend is `Kamala Harris`, with about $82.82 million. `Joe Biden` follows at about $26.38 million, and `Donald J. Trump` follows at about $19.62 million.

Spending increases sharply near the end of the election cycle. October 2024 accounts for about $85.88 million in midpoint-estimated spend, followed by September 2024 at about $44.38 million, August 2024 at about $34.64 million, and July 2024 at about $31.23 million.

Candidate mentions are also concentrated. The most frequent parsed mentions are `Donald Trump` with 78,324 appearances, `Kamala Harris` with 53,239, `Joe Biden` with 24,247, `President Trump` with 22,153, and `President Biden` with 16,517.

These findings highlight how political advertising spending is concentrated among a few major organizations and increases significantly closer to election dates. This reflects real campaign strategies where spending intensifies during critical periods to influence voter perception.

Such patterns are important for understanding the role of money in democratic processes and can inform further analysis in political science, campaign strategy, and media transparency research.

See `FINDINGS.md` for the full written analysis and `COMPARISON.md` for the reflection on pure Python versus Pandas.

## Comparison Of Approaches

The pure Python implementation required explicit handling of missing values, type inference, and statistical calculations such as mean, median, and standard deviation. This made the process more transparent and helped identify edge cases in the dataset, especially the bound-style fields for spend, impressions, and estimated audience size.

The Pandas implementation simplified these operations using built-in functions like `describe()`, `value_counts()`, `nunique()`, and `isnull()`-style missingness checks. However, Pandas abstracts many decisions, including type inference and missing value handling, so the script still applies the same parsing rules used in the pure Python version.

The results from the Pandas implementation were compared against the pure Python calculations and matched closely, confirming the correctness of both approaches. Overall, pure Python improved conceptual understanding, while Pandas improved efficiency and scalability.

## Repository Contents

- `pure_python_stats.py`: standard-library descriptive statistics script.
- `pandas_stats.py`: Pandas descriptive statistics script with numeric verification.
- `requirements.txt`: dependency list for the Pandas script.
- `FINDINGS.md`: narrative findings from the dataset.
- `COMPARISON.md`: comparison of the two implementation approaches.
- `data/README.md`: dataset download and placement instructions.
