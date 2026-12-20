"""
toolbox/maths/statistics_ext.py

Handling data (primary and middle school). Later phases add estimation,
hypothesis tests and regression to this module.

    tally, frequency_table, bar_chart, pictograph, pie_chart_angles,
    histogram, grouped_data_statistics, summary_statistics

(mean, median, mode, variance and standard_deviation are in basic.py and
are also available through the calculator.)

Chart functions return the DATA for a chart (and a simple text drawing for
the terminal); they do not draw images.

Every public function is registered with @operation. All functions return
JSON-friendly values and raise ToolboxError on bad input.
"""

import math
import statistics
from collections import Counter

from ..errors import ToolboxError
from ._core import clean, integer, number, number_list, operation, positive


MAX_VALUES = 100_000
BAR_WIDTH = 40


def _values(values, name="values"):
    """
    Check a list of data values (numbers or labels).

    Inputs:
        values (list): Data items (numbers or text labels).
        name (str):    Name for error messages.

    Returns:
        list: The values.

    Raises:
        ToolboxError: If it is not a non-empty list or is too long.
    """
    if not isinstance(values, (list, tuple)) or not values:
        raise ToolboxError(f"'{name}' must be a non-empty list.")
    if len(values) > MAX_VALUES:
        raise ToolboxError(f"'{name}' can have at most {MAX_VALUES:,} items.")
    for i, v in enumerate(values):
        if isinstance(v, (list, dict, tuple, set)):
            raise ToolboxError(f"{name}[{i}] must be a number or a label, not a {type(v).__name__}.")
    return list(values)


def _counts(data, name="data"):
    """
    Turn chart data into an ordered {label: count} dict.

    Inputs:
        data (dict | list): Either {label: value} or a list of raw values to count.

    Returns:
        dict: {label: number} in a sensible order (given order for dicts,
              sorted labels for lists).
    """
    if isinstance(data, dict):
        if not data:
            raise ToolboxError(f"'{name}' must not be empty.")
        return {str(k): positive(v, f"{name}[{k!r}]", allow_zero=True) for k, v in data.items()}
    counted = Counter(_values(data, name))
    try:
        keys = sorted(counted)
    except TypeError:
        keys = list(counted)
    return {str(k): counted[k] for k in keys}


@operation("primary", "Data handling", "tally(['red', 'blue', 'red', 'green', 'red'])")
def tally(values):
    """
    Tally chart: count each value and draw tally marks (groups of five).

    Inputs:
        values (list): Data items, e.g. ["red", "blue", "red"].

    Returns:
        list[dict]: [{"value": "red", "count": 3, "tally": "|||"}, ...]
                    Five is drawn as "卌" (four strokes crossed by a fifth).
    """
    result = []
    for label, count in _counts(values, "values").items():
        marks = "卌 " * (count // 5) + "|" * (count % 5)
        result.append({"value": label, "count": count, "tally": marks.strip()})
    return result


@operation("primary", "Data handling", "frequency_table([3, 1, 3, 2, 3, 1])")
def frequency_table(values):
    """
    Frequency table with relative and cumulative frequencies.

    Inputs:
        values (list): Data items (numbers or labels).

    Returns:
        list[dict]: [{"value", "frequency", "relative_frequency",
                      "percent", "cumulative_frequency"}, ...]
    """
    data = _values(values)
    total = len(data)
    rows, running = [], 0
    for label, count in _counts(data, "values").items():
        running += count
        rows.append({"value": label, "frequency": count, "relative_frequency": clean(count / total, 6),
                     "percent": clean(count / total * 100, 4), "cumulative_frequency": running})
    return rows


@operation("primary", "Data handling", "bar_chart({'Mon': 12, 'Tue': 7, 'Wed': 15})")
def bar_chart(data):
    """
    Data for a bar chart, plus a text drawing for the terminal.

    Inputs:
        data (dict | list): {label: value}, or a list of raw values to count.

    Returns:
        dict: {"labels": [...], "values": [...], "max": 15,
               "text": "Mon | ████████████████████████████████ 12\n..."}
    """
    counts = _counts(data)
    biggest = max(counts.values()) or 1
    width = max(len(label) for label in counts)
    lines = [f"{label.rjust(width)} | {'█' * round(value / biggest * BAR_WIDTH)} {clean(value)}"
             for label, value in counts.items()]
    return {"labels": list(counts), "values": list(counts.values()), "max": biggest, "text": "\n".join(lines)}


@operation("primary", "Data handling", "pictograph({'Apples': 20, 'Pears': 15}, symbol_value=5)")
def pictograph(data, symbol_value=1, symbol="●"):
    """
    Pictograph: each symbol stands for a number of items.

    Inputs:
        data (dict | list):         {label: value}, or raw values to count.
        symbol_value (int | float): How many items one symbol represents. Default 1.
        symbol (str):               The symbol to draw. Default "●".

    Returns:
        dict: {"key": "● = 5", "rows": [{"label", "value", "symbols": 4.0, "drawing"}],
               "text": "Apples | ●●●●\n..."}  (half symbols are drawn as "◐")
    """
    positive(symbol_value, "symbol_value")
    counts = _counts(data)
    width = max(len(label) for label in counts)
    rows, lines = [], []
    for label, value in counts.items():
        amount = value / symbol_value
        whole = int(amount)
        drawing = str(symbol) * whole + ("◐" if amount - whole >= 0.5 else "")
        rows.append({"label": label, "value": value, "symbols": clean(amount, 3), "drawing": drawing})
        lines.append(f"{label.rjust(width)} | {drawing}")
    return {"key": f"{symbol} = {symbol_value}", "rows": rows, "text": "\n".join(lines)}


@operation("middle", "Data handling", "pie_chart_angles({'Rent': 1200, 'Food': 600, 'Other': 600})")
def pie_chart_angles(data):
    """
    Angle and percentage of each slice of a pie chart.

    Inputs:
        data (dict | list): {label: value}, or raw values to count.

    Returns:
        list[dict]: [{"label": "Rent", "value": 1200, "percent": 50.0, "angle": 180.0}, ...]
    """
    counts = _counts(data)
    total = sum(counts.values())
    if total == 0:
        raise ToolboxError("The values add up to zero, so there is no pie to divide.")
    return [{"label": label, "value": value, "percent": clean(value / total * 100, 4),
             "angle": clean(value / total * 360, 4)} for label, value in counts.items()]


@operation("middle", "Data handling", "histogram([12, 15, 21, 22, 28, 35, 41], bins=4)")
def histogram(values, bins=None, bin_width=None):
    """
    Group numbers into equal-width classes for a histogram.

    Inputs:
        values (list[number]):        The data.
        bins (int | None):            Number of classes (1 to 100). Default: √n rule.
        bin_width (number | None):    Width of each class (instead of bins).

    Returns:
        list[dict]: [{"low": 12.0, "high": 19.25, "count": 2, "label": "12–19.25"}, ...]
                    Each class includes its low end; the last also includes its high end.
    """
    data = number_list(values, maximum=MAX_VALUES)
    low, high = min(data), max(data)
    if bin_width is not None:
        positive(bin_width, "bin_width")
        bins = max(1, math.ceil((high - low) / bin_width)) if high > low else 1
        width = bin_width
    else:
        bins = integer(bins, "bins", 1, 100) if bins is not None else max(1, round(math.sqrt(len(data))))
        width = (high - low) / bins if high > low else 1
    if bins > 1000:
        raise ToolboxError("That would make more than 1000 classes; use a bigger bin_width.")
    counts = [0] * bins
    for v in data:
        index = min(int((v - low) / width), bins - 1)
        counts[index] += 1
    return [{"low": clean(low + i * width), "high": clean(low + (i + 1) * width), "count": c,
             "label": f"{clean(low + i * width)}–{clean(low + (i + 1) * width)}"} for i, c in enumerate(counts)]


@operation("middle", "Statistics", "grouped_data_statistics([[0, 10], [10, 20], [20, 30]], [5, 8, 7])")
def grouped_data_statistics(intervals, frequencies):
    """
    Mean, median and mode of grouped data (class intervals with frequencies),
    using the standard school formulas.

    Inputs:
        intervals (list[list[number]]): Class intervals [[low, high], ...] in
                                        increasing order, all the same width.
        frequencies (list[int]):        Frequency of each class.

    Returns:
        dict: {"mean": 16.0, "median": 16.25, "mode": 16.0, "modal_class": [10, 20],
               "median_class": [10, 20], "total_frequency": 20}
    """
    if not isinstance(intervals, (list, tuple)) or len(intervals) < 1:
        raise ToolboxError("'intervals' must be a list of [low, high] pairs.")
    freqs = number_list(frequencies, "frequencies")
    if len(freqs) != len(intervals):
        raise ToolboxError("'intervals' and 'frequencies' must have the same length.")
    classes = []
    for i, pair in enumerate(intervals):
        if not isinstance(pair, (list, tuple)) or len(pair) != 2:
            raise ToolboxError(f"intervals[{i}] must be [low, high].")
        lo, hi = number(pair[0], "low"), number(pair[1], "high")
        if hi <= lo:
            raise ToolboxError(f"intervals[{i}]: high must be greater than low.")
        classes.append((lo, hi))
    if any(f < 0 for f in freqs) or sum(freqs) == 0:
        raise ToolboxError("Frequencies must be zero or more, and not all zero.")
    n = sum(freqs)
    mean = sum(f * (lo + hi) / 2 for f, (lo, hi) in zip(freqs, classes)) / n

    cumulative = 0
    median = median_class = None
    for f, (lo, hi) in zip(freqs, classes):
        if cumulative + f >= n / 2 and f > 0:
            median = lo + (n / 2 - cumulative) / f * (hi - lo)
            median_class = [lo, hi]
            break
        cumulative += f

    m = freqs.index(max(freqs))
    lo, hi = classes[m]
    f1 = freqs[m]
    f0 = freqs[m - 1] if m > 0 else 0
    f2 = freqs[m + 1] if m + 1 < len(freqs) else 0
    denominator = 2 * f1 - f0 - f2
    mode = lo + (f1 - f0) / denominator * (hi - lo) if denominator else (lo + hi) / 2
    return {"mean": clean(mean, 6), "median": clean(median, 6), "mode": clean(mode, 6),
            "modal_class": [lo, hi], "median_class": median_class, "total_frequency": clean(n)}


@operation("middle", "Statistics", "summary_statistics([4, 8, 15, 16, 23, 42])")
def summary_statistics(values):
    """
    All the basic statistics of a list of numbers in one go.

    Inputs:
        values (list[number]): The data (at least one number).

    Returns:
        dict: {"count", "sum", "min", "max", "range", "mean", "median",
               "mode" (list), "quartile_1", "quartile_3", "interquartile_range",
               "population_std_dev", "sample_std_dev" (None if only one value)}
    """
    data = number_list(values, maximum=MAX_VALUES)
    ordered = sorted(data)
    if len(data) >= 2:
        q1, _, q3 = statistics.quantiles(ordered, n=4, method="inclusive")
    else:
        q1 = q3 = ordered[0]
    return {
        "count": len(data), "sum": clean(sum(data)), "min": ordered[0], "max": ordered[-1],
        "range": clean(ordered[-1] - ordered[0]), "mean": clean(statistics.fmean(data)),
        "median": clean(statistics.median(data)), "mode": statistics.multimode(data),
        "quartile_1": clean(q1), "quartile_3": clean(q3), "interquartile_range": clean(q3 - q1),
        "population_std_dev": clean(statistics.pstdev(data)),
        "sample_std_dev": clean(statistics.stdev(data)) if len(data) >= 2 else None,
    }


# ===========================================================================
# HIGH SCHOOL: spread, position and frequency-table statistics
# ===========================================================================

@operation("high", "Statistics: variance and standard deviation", "z_score(85, 70, 10)")
def z_score(x, mean, sd):
    """
    z-score (standard score): how many standard deviations x is from the mean.

    Inputs:
        x (number):    The value.
        mean (number): The mean.
        sd (number):   The standard deviation (greater than zero).

    Returns:
        dict: {"z": 1.5, "interpretation": "1.5 standard deviations above the mean"}
    """
    number(x, "x")
    number(mean, "mean")
    positive(sd, "sd")
    z = clean((x - mean) / sd, 6)
    side = "above" if z > 0 else ("below" if z < 0 else "at")
    text_ = "exactly at the mean" if z == 0 else f"{abs(z)} standard deviations {side} the mean"
    return {"z": z, "interpretation": text_}


@operation("high", "Statistics: variance and standard deviation", "five_number_summary([2, 4, 4, 5, 7, 9, 30])")
def five_number_summary(values):
    """
    Five-number summary for a box plot (min, Q1, median, Q3, max), the
    interquartile range, and outliers by the 1.5 × IQR rule.

    Inputs:
        values (list[number]): The data (at least 2 numbers).

    Returns:
        dict: {"min", "q1", "median", "q3", "max", "iqr", "lower_fence",
               "upper_fence", "outliers": [30]}
    """
    data = sorted(number_list(values, minimum=2, maximum=MAX_VALUES))
    q1, median, q3 = statistics.quantiles(data, n=4, method="inclusive")
    iqr = q3 - q1
    low, high = q1 - 1.5 * iqr, q3 + 1.5 * iqr
    return {"min": data[0], "q1": clean(q1), "median": clean(median), "q3": clean(q3), "max": data[-1],
            "iqr": clean(iqr), "lower_fence": clean(low), "upper_fence": clean(high),
            "outliers": [v for v in data if v < low or v > high]}


@operation("high", "Statistics: variance and standard deviation", "coefficient_of_variation([10, 12, 23, 23, 16])")
def coefficient_of_variation(values, sample=True):
    """
    Coefficient of variation: standard deviation as a percentage of the mean.
    Used to compare how variable two data sets are.

    Inputs:
        values (list[number]): The data (mean must not be zero).
        sample (bool):         True (default) for sample SD, False for population SD.

    Returns:
        dict: {"mean": 16.8, "standard_deviation": 5.762, "cv_percent": 34.3}
    """
    data = number_list(values, minimum=2, maximum=MAX_VALUES)
    mean_value = statistics.fmean(data)
    if mean_value == 0:
        raise ToolboxError("The coefficient of variation is undefined when the mean is zero.")
    sd = statistics.stdev(data) if sample else statistics.pstdev(data)
    return {"mean": clean(mean_value), "standard_deviation": clean(sd, 6),
            "cv_percent": clean(sd / abs(mean_value) * 100, 4)}


@operation("high", "Statistics: variance and standard deviation", "mean_deviation([3, 6, 6, 7, 8, 11, 15, 16])")
def mean_deviation(values, about="mean"):
    """
    Mean absolute deviation: the average distance of the values from the
    mean (or median).

    Inputs:
        values (list[number]): The data.
        about (str):           "mean" (default) or "median".

    Returns:
        dict: {"about": "mean", "centre": 9.0, "mean_deviation": 3.75}
    """
    data = number_list(values, maximum=MAX_VALUES)
    if about not in ("mean", "median"):
        raise ToolboxError("'about' must be 'mean' or 'median'.")
    centre = statistics.fmean(data) if about == "mean" else statistics.median(data)
    return {"about": about, "centre": clean(centre),
            "mean_deviation": clean(sum(abs(v - centre) for v in data) / len(data), 6)}


@operation("high", "Statistics: variance and standard deviation", "frequency_table_statistics([1, 2, 3, 4], [3, 5, 8, 4])")
def frequency_table_statistics(values, frequencies):
    """
    Mean, variance and standard deviation from a frequency table
    (each value xᵢ occurs fᵢ times).

    Inputs:
        values (list[number]):      The values xᵢ.
        frequencies (list[number]): Their frequencies fᵢ (zero or more, not all zero).

    Returns:
        dict: {"n": 20, "mean": 2.65, "variance": 0.9275, "standard_deviation": 0.963068,
               "sample_variance": 0.976316}
    """
    xs = number_list(values, "values", maximum=MAX_VALUES)
    fs = number_list(frequencies, "frequencies", maximum=MAX_VALUES)
    if len(xs) != len(fs):
        raise ToolboxError("'values' and 'frequencies' must have the same length.")
    if any(f < 0 for f in fs) or sum(fs) == 0:
        raise ToolboxError("Frequencies must be zero or more, and not all zero.")
    n = sum(fs)
    mean_value = sum(x * f for x, f in zip(xs, fs)) / n
    variance_value = sum(f * (x - mean_value) ** 2 for x, f in zip(xs, fs)) / n
    sample_variance = variance_value * n / (n - 1) if n > 1 else None
    return {"n": clean(n), "mean": clean(mean_value, 6), "variance": clean(variance_value, 6),
            "standard_deviation": clean(math.sqrt(variance_value), 6),
            "sample_variance": clean(sample_variance, 6) if sample_variance is not None else None}


# ===========================================================================
# UNIVERSITY: confidence intervals, hypothesis tests, correlation, regression
# ===========================================================================

def _stats():
    """
    Import scipy.stats only when needed.

    Inputs:
        None.

    Returns:
        module: scipy.stats.
    """
    try:
        from scipy import stats
        return stats
    except ImportError:
        raise ToolboxError("This operation needs SciPy. Install it with: pip install scipy")


def _decision(p_value, alpha):
    """
    Plain-English conclusion of a hypothesis test.

    Inputs:
        p_value (float): The p-value.
        alpha (float):   Significance level.

    Returns:
        dict: {"p_value", "alpha", "reject_null", "conclusion"}
    """
    reject = p_value < alpha
    return {"p_value": float(f"{p_value:.6g}"), "alpha": alpha, "reject_null": bool(reject),
            "conclusion": (f"p = {p_value:.4g} < {alpha}: reject the null hypothesis (the result is statistically significant)."
                           if reject else
                           f"p = {p_value:.4g} ≥ {alpha}: do not reject the null hypothesis (not statistically significant).")}


def _alpha(alpha):
    """
    Check a significance level.

    Inputs:
        alpha (number): Strictly between 0 and 1.

    Returns:
        float: alpha.
    """
    if not 0 < number(alpha, "alpha") < 1:
        raise ToolboxError("'alpha' must be strictly between 0 and 1 (e.g. 0.05).")
    return float(alpha)


def _alternative(alternative):
    """
    Check the alternative hypothesis name.

    Inputs:
        alternative (str): "two-sided", "less" or "greater".

    Returns:
        str: The SciPy name.
    """
    if alternative not in ("two-sided", "less", "greater"):
        raise ToolboxError("'alternative' must be 'two-sided', 'less' or 'greater'.")
    return alternative


@operation("university", "Statistics: estimation", "confidence_interval([12.1, 11.8, 12.4, 12.0, 11.9], 0.95)")
def confidence_interval(data=None, confidence=0.95, mean=None, sd=None, n=None, successes=None, known_sd=False):
    """
    Confidence interval for a mean (t-interval, or z-interval if σ is known)
    or for a proportion (Wald/normal approximation).

    Give EITHER the raw data, OR summary values mean, sd and n, OR (for a
    proportion) successes and n.

    Inputs:
        data (list[number] | None): The sample.
        confidence (number):        e.g. 0.95. Default 0.95.
        mean, sd (number | None):   Sample mean and SD (summary form).
        n (int | None):             Sample size.
        successes (int | None):     Number of successes (proportion interval).
        known_sd (bool):            True if sd is the known population σ (z-interval).

    Returns:
        dict: {"estimate": 12.04, "lower": 11.79, "upper": 12.29, "margin_of_error": 0.25,
               "method": "t-interval (df = 4)"}
    """
    stats = _stats()
    conf = number(confidence, "confidence")
    if not 0 < conf < 1:
        raise ToolboxError("'confidence' must be strictly between 0 and 1.")
    if successes is not None:
        integer(n, "n", 1)
        integer(successes, "successes", 0, n)
        p_hat = successes / n
        z = float(stats.norm.ppf(1 - (1 - conf) / 2))
        margin = z * math.sqrt(p_hat * (1 - p_hat) / n)
        return {"estimate": clean(p_hat, 8), "lower": clean(max(0.0, p_hat - margin), 8),
                "upper": clean(min(1.0, p_hat + margin), 8), "margin_of_error": clean(margin, 8),
                "method": "proportion (normal approximation)"}
    if data is not None:
        values = number_list(data, "data", minimum=2, maximum=MAX_VALUES)
        m, s, size = statistics.fmean(values), statistics.stdev(values), len(values)
    else:
        if mean is None or sd is None or n is None:
            raise ToolboxError("Give data, or mean, sd and n, or successes and n.")
        m, s, size = number(mean, "mean"), positive(sd, "sd"), integer(n, "n", 2)
    if known_sd:
        critical, method = float(stats.norm.ppf(1 - (1 - conf) / 2)), "z-interval (σ known)"
    else:
        critical, method = float(stats.t.ppf(1 - (1 - conf) / 2, size - 1)), f"t-interval (df = {size - 1})"
    margin = critical * s / math.sqrt(size)
    return {"estimate": clean(m, 8), "lower": clean(m - margin, 8), "upper": clean(m + margin, 8),
            "margin_of_error": clean(margin, 8), "method": method}


@operation("university", "Statistics: hypothesis tests", "z_test(sample_mean=103, population_mean=100, sd=15, n=50)")
def z_test(sample_mean, population_mean, sd, n, alternative="two-sided", alpha=0.05):
    """
    One-sample z-test for a mean when the population SD σ is known.
    H₀: μ = population_mean.

    Inputs:
        sample_mean (number), population_mean (number): x̄ and μ₀.
        sd (number):         Known population σ.
        n (int):             Sample size.
        alternative (str):   "two-sided" (default), "less" or "greater".
        alpha (number):      Significance level. Default 0.05.

    Returns:
        dict: {"z": 1.414, "p_value": 0.157, "reject_null": False, "conclusion": str}
    """
    stats = _stats()
    number(sample_mean, "sample_mean")
    number(population_mean, "population_mean")
    positive(sd, "sd")
    integer(n, "n", 1)
    z = (sample_mean - population_mean) / (sd / math.sqrt(n))
    alt = _alternative(alternative)
    p = {"two-sided": 2 * stats.norm.sf(abs(z)), "less": stats.norm.cdf(z), "greater": stats.norm.sf(z)}[alt]
    return {"z": clean(z, 6), **_decision(float(p), _alpha(alpha))}


@operation("university", "Statistics: hypothesis tests", "t_test([5.1, 4.9, 5.6, 5.8, 6.0, 5.5], population_mean=5)")
def t_test(sample, population_mean=None, sample2=None, paired=False, equal_variance=False,
           alternative="two-sided", alpha=0.05):
    """
    t-tests for means:
      - one-sample: give sample and population_mean (H₀: μ = μ₀);
      - two independent samples: give sample and sample2 (Welch's test by
        default; equal_variance=True for the pooled test);
      - paired: give sample, sample2 and paired=True (before/after data).

    Inputs:
        sample (list[number]):          First sample.
        population_mean (number | None): μ₀ for the one-sample test.
        sample2 (list[number] | None):   Second sample.
        paired (bool):                   Paired test. Default False.
        equal_variance (bool):           Pooled two-sample test. Default False (Welch).
        alternative (str):               "two-sided", "less" or "greater".
        alpha (number):                  Default 0.05.

    Returns:
        dict: {"test": "one-sample t-test", "t": 2.79, "df": 5, "p_value": 0.038, ...}
    """
    stats = _stats()
    a = number_list(sample, "sample", minimum=2, maximum=MAX_VALUES)
    alt = _alternative(alternative)
    if sample2 is None:
        if population_mean is None:
            raise ToolboxError("Give population_mean (one-sample test) or sample2 (two-sample test).")
        result = stats.ttest_1samp(a, number(population_mean, "population_mean"), alternative=alt)
        name, df = "one-sample t-test", len(a) - 1
    else:
        b = number_list(sample2, "sample2", minimum=2, maximum=MAX_VALUES)
        if paired:
            if len(a) != len(b):
                raise ToolboxError("Paired samples must have the same length.")
            result = stats.ttest_rel(a, b, alternative=alt)
            name, df = "paired t-test", len(a) - 1
        else:
            result = stats.ttest_ind(a, b, equal_var=bool(equal_variance), alternative=alt)
            name = "two-sample t-test (pooled)" if equal_variance else "Welch's two-sample t-test"
            df = float(getattr(result, "df", len(a) + len(b) - 2))
    return {"test": name, "t": clean(float(result.statistic), 6), "df": clean(float(df), 4),
            **_decision(float(result.pvalue), _alpha(alpha))}


@operation("university", "Statistics: hypothesis tests", "proportion_z_test(successes=58, n=100, p0=0.5)")
def proportion_z_test(successes, n, p0, alternative="two-sided", alpha=0.05):
    """
    One-sample z-test for a proportion. H₀: p = p0.

    Inputs:
        successes (int): Number of successes.
        n (int):         Sample size.
        p0 (number):     Hypothesised proportion (0 < p0 < 1).
        alternative (str), alpha (number): As for the other tests.

    Returns:
        dict: {"sample_proportion": 0.58, "z": 1.6, "p_value": 0.1096, ...}
    """
    stats = _stats()
    integer(n, "n", 1)
    integer(successes, "successes", 0, n)
    if not 0 < number(p0, "p0") < 1:
        raise ToolboxError("'p0' must be strictly between 0 and 1.")
    p_hat = successes / n
    z = (p_hat - p0) / math.sqrt(p0 * (1 - p0) / n)
    alt = _alternative(alternative)
    p = {"two-sided": 2 * stats.norm.sf(abs(z)), "less": stats.norm.cdf(z), "greater": stats.norm.sf(z)}[alt]
    return {"sample_proportion": clean(p_hat, 8), "z": clean(z, 6), **_decision(float(p), _alpha(alpha))}


@operation("university", "Statistics: hypothesis tests", "chi_square_goodness_of_fit([18, 22, 20, 15, 25], alpha=0.05)")
def chi_square_goodness_of_fit(observed, expected=None, alpha=0.05):
    """
    Chi-square goodness-of-fit test: do observed counts match expected
    counts (equal counts by default, e.g. is a die fair)?

    Inputs:
        observed (list[number]):        Observed counts per category.
        expected (list[number] | None): Expected counts (same total). Default: all equal.
        alpha (number):                 Default 0.05.

    Returns:
        dict: {"chi_square": 2.9, "df": 4, "p_value": 0.575, ...}
    """
    stats = _stats()
    obs = number_list(observed, "observed", minimum=2, maximum=1000)
    if expected is None:
        exp = [sum(obs) / len(obs)] * len(obs)
    else:
        exp = number_list(expected, "expected", minimum=2, maximum=1000)
        if len(exp) != len(obs):
            raise ToolboxError("'observed' and 'expected' must have the same length.")
        if abs(sum(exp) - sum(obs)) > 1e-6 * max(1, sum(obs)):
            exp = [e * sum(obs) / sum(exp) for e in exp]  # rescale proportions to counts
    if any(e <= 0 for e in exp):
        raise ToolboxError("Expected counts must be greater than zero.")
    result = stats.chisquare(obs, exp)
    return {"chi_square": clean(float(result.statistic), 6), "df": len(obs) - 1,
            "low_expected_warning": any(e < 5 for e in exp), **_decision(float(result.pvalue), _alpha(alpha))}


@operation("university", "Statistics: hypothesis tests", "chi_square_independence([[30, 10], [20, 40]])")
def chi_square_independence(table, alpha=0.05):
    """
    Chi-square test of independence on a contingency table: are the row
    and column variables related?

    Inputs:
        table (list[list[number]]): Observed counts, rows × columns (at least 2×2).
        alpha (number):             Default 0.05.

    Returns:
        dict: {"chi_square": 16.67, "df": 1, "p_value": 4.5e-5, "expected": [[...]], ...}
    """
    stats = _stats()
    if not isinstance(table, (list, tuple)) or len(table) < 2:
        raise ToolboxError("'table' must have at least 2 rows.")
    rows = [number_list(r, "table row", minimum=2, maximum=100) for r in table]
    if len({len(r) for r in rows}) != 1:
        raise ToolboxError("Every row must have the same number of columns.")
    chi2, p, df, expected = stats.chi2_contingency(rows)
    return {"chi_square": clean(float(chi2), 6), "df": int(df),
            "expected": [[clean(float(v), 4) for v in row] for row in expected],
            **_decision(float(p), _alpha(alpha))}


@operation("university", "Statistics: hypothesis tests", "anova_one_way([[85, 86, 88], [78, 80, 79], [90, 92, 91]])")
def anova_one_way(groups, alpha=0.05):
    """
    One-way ANOVA: do several groups have the same mean?

    Inputs:
        groups (list[list[number]]): Two or more samples.
        alpha (number):              Default 0.05.

    Returns:
        dict: {"F": 49.6, "df_between": 2, "df_within": 6, "p_value": 0.00019,
               "group_means": [...], ...}
    """
    stats = _stats()
    if not isinstance(groups, (list, tuple)) or len(groups) < 2:
        raise ToolboxError("'groups' must contain at least two samples.")
    samples = [number_list(g, "group", minimum=2, maximum=MAX_VALUES) for g in groups]
    result = stats.f_oneway(*samples)
    total = sum(len(s) for s in samples)
    return {"F": clean(float(result.statistic), 6), "df_between": len(samples) - 1, "df_within": total - len(samples),
            "group_means": [clean(statistics.fmean(s), 6) for s in samples],
            **_decision(float(result.pvalue), _alpha(alpha))}


@operation("university", "Statistics: correlation and regression", "correlation([1, 2, 3, 4, 5], [2, 4, 5, 4, 5])")
def correlation(x, y, method="pearson"):
    """
    Correlation coefficient between two variables, with a significance test.
    Pearson measures linear association; Spearman measures monotonic (rank) association.

    Inputs:
        x (list[number]), y (list[number]): Paired data (same length, ≥ 3).
        method (str): "pearson" (default) or "spearman".

    Returns:
        dict: {"r": 0.775, "r_squared": 0.6, "p_value": 0.124, "strength": "strong positive"}
    """
    stats = _stats()
    a = number_list(x, "x", minimum=3, maximum=MAX_VALUES)
    b = number_list(y, "y", minimum=3, maximum=MAX_VALUES)
    if len(a) != len(b):
        raise ToolboxError("'x' and 'y' must have the same length.")
    if method == "pearson":
        r, p = stats.pearsonr(a, b)
    elif method == "spearman":
        r, p = stats.spearmanr(a, b)
    else:
        raise ToolboxError("'method' must be 'pearson' or 'spearman'.")
    r = float(r)
    size = abs(r)
    strength = "no" if size < 0.1 else "weak" if size < 0.3 else "moderate" if size < 0.7 else "strong"
    direction = "" if strength == "no" else (" positive" if r > 0 else " negative")
    return {"r": clean(r, 8), "r_squared": clean(r * r, 8), "p_value": float(f"{float(p):.6g}"),
            "strength": f"{strength}{direction} correlation", "method": method}


@operation("university", "Statistics: correlation and regression", "linear_regression([1, 2, 3, 4, 5], [2.2, 4.1, 6.2, 7.9, 10.1])")
def linear_regression(x, y, predict=None):
    """
    Simple linear regression y = a + b·x by least squares, with R², the
    standard errors and a significance test of the slope.

    Inputs:
        x (list[number]), y (list[number]): Paired data (same length, ≥ 3).
        predict (number | list | None):     x value(s) to predict y for.

    Returns:
        dict: {"equation": "y = 0.13 + 1.97x", "slope": 1.97, "intercept": 0.13,
               "r_squared": 0.998, "slope_p_value": ..., "predictions": [...]}
    """
    stats = _stats()
    a = number_list(x, "x", minimum=3, maximum=MAX_VALUES)
    b = number_list(y, "y", minimum=3, maximum=MAX_VALUES)
    if len(a) != len(b):
        raise ToolboxError("'x' and 'y' must have the same length.")
    if len(set(a)) == 1:
        raise ToolboxError("All x values are the same, so no line can be fitted.")
    fit = stats.linregress(a, b)
    slope, intercept = float(fit.slope), float(fit.intercept)
    result = {"equation": f"y = {clean(intercept, 6)} {'+' if slope >= 0 else '-'} {clean(abs(slope), 6)}x",
              "slope": clean(slope, 10), "intercept": clean(intercept, 10),
              "r": clean(float(fit.rvalue), 10), "r_squared": clean(float(fit.rvalue) ** 2, 10),
              "slope_standard_error": clean(float(fit.stderr), 10), "slope_p_value": float(f"{float(fit.pvalue):.6g}")}
    if predict is not None:
        points = predict if isinstance(predict, (list, tuple)) else [predict]
        result["predictions"] = [{"x": number(p, "predict"), "y": clean(intercept + slope * p, 10)} for p in points[:1000]]
    return result


@operation("university", "Statistics: correlation and regression", "multiple_regression([[1, 2], [2, 1], [3, 4], [4, 3], [5, 5]], [6, 5, 12, 11, 15])")
def multiple_regression(features, y, feature_names=None):
    """
    Multiple linear regression y = b₀ + b₁x₁ + b₂x₂ + ... by least squares,
    with R² and adjusted R².

    Inputs:
        features (list[list[number]]): One row per observation, one column per variable.
        y (list[number]):              The response values.
        feature_names (list[str] | None): Names for the variables.

    Returns:
        dict: {"intercept": ..., "coefficients": {"x1": ..., "x2": ...},
               "r_squared": ..., "adjusted_r_squared": ..., "equation": str}
    """
    import numpy as np
    if not isinstance(features, (list, tuple)) or len(features) < 3:
        raise ToolboxError("'features' must have at least 3 rows.")
    rows = [number_list(r, "features row", maximum=50) for r in features]
    if len({len(r) for r in rows}) != 1:
        raise ToolboxError("Every row of 'features' must have the same length.")
    response = number_list(y, "y", minimum=3, maximum=MAX_VALUES)
    if len(response) != len(rows):
        raise ToolboxError("'y' must have one value per row of 'features'.")
    k = len(rows[0])
    if len(rows) <= k + 1:
        raise ToolboxError("Need more observations than variables + 1.")
    names = list(feature_names) if feature_names and len(feature_names) == k else [f"x{i + 1}" for i in range(k)]
    X = np.column_stack([np.ones(len(rows)), np.array(rows, dtype=float)])
    Y = np.array(response, dtype=float)
    beta, *_ = np.linalg.lstsq(X, Y, rcond=None)
    fitted = X @ beta
    ss_res = float(((Y - fitted) ** 2).sum())
    ss_tot = float(((Y - Y.mean()) ** 2).sum())
    r2 = 1 - ss_res / ss_tot if ss_tot else 1.0
    n = len(rows)
    adjusted = 1 - (1 - r2) * (n - 1) / (n - k - 1)
    terms = " ".join(f"{'+' if b >= 0 else '-'} {clean(abs(float(b)), 6)}·{nm}" for b, nm in zip(beta[1:], names))
    return {"intercept": clean(float(beta[0]), 10), "coefficients": {nm: clean(float(b), 10) for nm, b in zip(names, beta[1:])},
            "r_squared": clean(r2, 10), "adjusted_r_squared": clean(adjusted, 10),
            "equation": f"y = {clean(float(beta[0]), 6)} {terms}"}


@operation("university", "Statistics: correlation and regression", "polynomial_regression([0, 1, 2, 3, 4], [1, 2, 5, 10, 17], 2)")
def polynomial_regression(x, y, degree=2, predict=None):
    """
    Polynomial regression: least-squares fit of y = c₀ + c₁x + ... + c_d·x^d.

    Inputs:
        x (list[number]), y (list[number]): Data (same length, more points than degree).
        degree (int):                       Polynomial degree (1 to 10). Default 2.
        predict (number | list | None):     x value(s) to predict.

    Returns:
        dict: {"coefficients": [1.0, 0.0, 1.0] (c₀ first), "equation": "y = 1 + x^2",
               "r_squared": 1.0, "predictions": [...]}
    """
    import numpy as np
    a = number_list(x, "x", minimum=2, maximum=MAX_VALUES)
    b = number_list(y, "y", minimum=2, maximum=MAX_VALUES)
    integer(degree, "degree", 1, 10)
    if len(a) != len(b) or len(a) <= degree:
        raise ToolboxError("Give equal-length x and y with more points than the degree.")
    coefficients = np.polynomial.polynomial.polyfit(a, b, degree)
    fitted = np.polynomial.polynomial.polyval(a, coefficients)
    ss_res = float(((np.array(b) - fitted) ** 2).sum())
    ss_tot = float(((np.array(b) - np.mean(b)) ** 2).sum())
    cs = [clean(float(c), 8) for c in coefficients]
    terms = [f"{c}" if i == 0 else (f"{c}x" if i == 1 else f"{c}x^{i}") for i, c in enumerate(cs) if abs(c) > 1e-10]
    result = {"coefficients": cs, "equation": "y = " + (" + ".join(terms) if terms else "0").replace("+ -", "- "),
              "r_squared": clean(1 - ss_res / ss_tot, 10) if ss_tot else 1.0}
    if predict is not None:
        points = predict if isinstance(predict, (list, tuple)) else [predict]
        result["predictions"] = [{"x": number(p, "predict"),
                                  "y": clean(float(np.polynomial.polynomial.polyval(p, coefficients)), 10)}
                                 for p in points[:1000]]
    return result
