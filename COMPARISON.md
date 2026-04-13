# Comparison

The pure-Python and Pandas scripts agree on the numeric results. In the Pandas script, every numeric verification line reports `match=True` when compared against the manual formulas used in the pure-Python approach. This includes the parsed midpoint columns for `estimated_audience_size`, `impressions`, and `spend`, plus all 0/1 Illuminating label columns.

The agreement depends on making the same decisions in both scripts. The most important decision is how to handle bound-style values. The source stores spend, impressions, and estimated audience size as lower and upper bounds, not as exact numbers. The pure-Python script uses `ast.literal_eval` to parse those strings and then computes midpoint values. The Pandas script does the same before calling summary methods. If the Pandas script had used `DataFrame.describe()` on the raw file without this conversion, those columns would have been treated as text and the key financial statistics would have been missed.

Missing values also required explicit choices. The scripts treat blank strings and common text markers such as `NA`, `N/A`, `null`, and `nan` as missing. This matters because `pandas.read_csv()` can silently choose its own missing-value behavior. In this project, the Pandas script reads columns as strings with `keep_default_na=False`, then applies the same missing-value rule as the pure-Python script. That keeps the comparison fair.

The pure-Python version forces each assumption into the open. It must decide how to parse a number, how to detect a date, how to count missing values, what to do with a column that has only one numeric value, and how to compute sample standard deviation. This makes the script longer, but it also makes the data cleaning logic visible. The process is useful because it reveals that several important fields are not simple numeric columns even though they contain numeric information.

The Pandas version is much shorter for summary statistics once the columns are typed correctly. Methods such as `describe()`, `value_counts()`, `nunique()`, `mean()`, `std()`, and `median()` remove repetitive code and make it easy to inspect many columns quickly. Pandas is also better suited for grouped summaries, such as spending by byline or spending by month.

The tradeoff is that Pandas can hide important decisions. A raw `describe(include='all')` call is convenient, but it does not know that `"{'lower_bound': '200', 'upper_bound': '299'}"` should be interpreted as a bounded numeric value. Pandas also does not know that candidate mention strings should be parsed as lists before counting individual names. Those decisions still belong to the analyst.

The main lesson from writing both scripts is that libraries accelerate analysis, but they do not replace data understanding. The pure-Python version establishes the rules. The Pandas version applies the same rules faster and with less boilerplate. When the rules match, the results match.
