"""
toolbox/maths/probability.py

Basic probability (middle school). Later phases add conditional
probability, Bayes' theorem, random variables and distributions.

    simple_probability, complement_probability, sample_space,
    probability_of_sum, coin_probability

Probabilities are given as exact fractions, decimals, percentages and odds.

Every public function is registered with @operation. All functions return
JSON-friendly values and raise ToolboxError on bad input.
"""

import itertools
import math
import statistics
from fractions import Fraction

from ..errors import ToolboxError
from ._core import clean, integer, number, number_list, operation, text
from .fractions_ratios import to_fraction


MAX_OUTCOMES = 10_000


def probability_result(value):
    """
    Describe a probability in every common form.

    Inputs:
        value (Fraction): A probability from 0 to 1.

    Returns:
        dict: {"fraction": "1/6", "decimal": 0.166667, "percent": "16.67%",
               "odds_for": "1 : 5", "description": "unlikely"}
    """
    favourable, unfavourable = value.numerator, value.denominator - value.numerator
    if value == 0:
        description = "impossible"
    elif value == 1:
        description = "certain"
    elif value < Fraction(1, 4):
        description = "unlikely"
    elif value < Fraction(1, 2):
        description = "less likely than not"
    elif value == Fraction(1, 2):
        description = "even chance"
    elif value <= Fraction(3, 4):
        description = "more likely than not"
    else:
        description = "likely"
    return {"fraction": str(value), "decimal": clean(float(value), 6),
            "percent": f"{clean(float(value) * 100, 2)}%", "odds_for": f"{favourable} : {unfavourable}",
            "description": description}


@operation("middle", "Basic probability", "simple_probability(4, 52)")
def simple_probability(favourable, total):
    """
    Probability of an event when all outcomes are equally likely:
    P = favourable outcomes / total outcomes.

    Inputs:
        favourable (int): Number of outcomes where the event happens.
        total (int):      Total number of equally likely outcomes (at least 1).

    Returns:
        dict: probability_result(), e.g. 4/52 -> {"fraction": "1/13", ...}
    """
    integer(total, "total", 1)
    integer(favourable, "favourable", 0, total)
    return probability_result(Fraction(favourable, total))


@operation("middle", "Basic probability", "complement_probability('1/6')")
def complement_probability(probability):
    """
    Probability that an event does NOT happen: P(not A) = 1 − P(A).

    Inputs:
        probability (int | float | str): P(A), e.g. 0.3 or "1/6".

    Returns:
        dict: probability_result() of 1 − P(A).
    """
    p = to_fraction(probability, "probability")
    if not 0 <= p <= 1:
        raise ToolboxError("A probability must be between 0 and 1.")
    return probability_result(1 - p)


@operation("middle", "Basic probability", "sample_space('coin', 3)")
def sample_space(experiment, count=1):
    """
    List every possible outcome of tossing coins or rolling dice.

    Inputs:
        experiment (str): "coin" or "dice" (also "die").
        count (int):      How many coins or dice (1 to 10 coins, 1 to 4 dice).

    Returns:
        dict: {"outcomes": [["H", "H"], ["H", "T"], ...] or [[1, 1], [1, 2], ...],
               "size": int}
    """
    kind = text(experiment, "experiment").lower()
    if kind in ("coin", "coins"):
        integer(count, "count", 1, 10)
        faces = ["H", "T"]
    elif kind in ("dice", "die"):
        integer(count, "count", 1, 4)
        faces = [1, 2, 3, 4, 5, 6]
    else:
        raise ToolboxError("'experiment' must be 'coin' or 'dice'.")
    outcomes = [list(o) for o in itertools.product(faces, repeat=count)]
    return {"outcomes": outcomes, "size": len(outcomes)}


@operation("middle", "Basic probability", "probability_of_sum(7, dice=2)")
def probability_of_sum(total, dice=2, sides=6):
    """
    Probability that the faces of several fair dice add up to a total.

    Inputs:
        total (int): The total wanted.
        dice (int):  Number of dice (1 to 50). Default 2.
        sides (int): Sides per die (2 to 100). Default 6.

    Returns:
        dict: probability_result() plus "ways" (how many outcomes give the
              total) and "outcomes" (total number of outcomes).
    """
    integer(dice, "dice", 1, 50)
    integer(sides, "sides", 2, 100)
    integer(total, "total")
    ways = [1]  # ways[s] = number of ways to make sum s with the dice so far
    for _ in range(dice):
        new = [0] * (len(ways) + sides)
        for s, w in enumerate(ways):
            if w:
                for face in range(1, sides + 1):
                    new[s + face] += w
        ways = new
    count = ways[total] if 0 <= total < len(ways) else 0
    outcomes = sides ** dice
    result = probability_result(Fraction(count, outcomes))
    result.update({"ways": count, "outcomes": outcomes})
    return result


@operation("middle", "Basic probability", "coin_probability(4, heads=2)")
def coin_probability(coins, heads, at_least=False):
    """
    Probability of getting a number of heads when tossing fair coins.

    Inputs:
        coins (int):     Number of coins (1 to 1000).
        heads (int):     Number of heads wanted (0 to coins).
        at_least (bool): True for "at least this many heads". Default False (exactly).

    Returns:
        dict: probability_result(), e.g. exactly 2 heads from 4 coins = 3/8.
    """
    integer(coins, "coins", 1, 1000)
    integer(heads, "heads", 0, coins)
    wanted = range(heads, coins + 1) if at_least else [heads]
    ways = sum(math.comb(coins, k) for k in wanted)
    return probability_result(Fraction(ways, 2 ** coins))


# ===========================================================================
# HIGH SCHOOL: probability rules, conditional probability, Bayes,
# random variables and the binomial, Poisson and normal distributions
# ===========================================================================

def _probability(value, name):
    """
    Read a probability (number or fraction text) and check it is in [0, 1].

    Inputs:
        value (number | str): e.g. 0.3 or "1/6".
        name (str):           Name for error messages.

    Returns:
        Fraction: The exact probability.
    """
    p = to_fraction(value, name)
    if not 0 <= p <= 1:
        raise ToolboxError(f"'{name}' must be a probability between 0 and 1.")
    return p


def _scipy_stats():
    """
    Import scipy.stats only when a distribution function is used.

    Inputs:
        None.

    Returns:
        module: scipy.stats.

    Raises:
        ToolboxError: If SciPy is not installed.
    """
    try:
        from scipy import stats
        return stats
    except ImportError:
        raise ToolboxError("This operation needs SciPy. Install it with: pip install scipy")


@operation("high", "Probability: rules and conditional probability", "probability_rules(0.5, 0.4, p_a_and_b=0.2)")
def probability_rules(p_a, p_b, p_a_and_b=None, independent=False, mutually_exclusive=False):
    """
    Combine the probabilities of two events with the addition and
    multiplication rules, and check independence.

    Give P(A ∩ B) directly, or say the events are independent
    (P(A ∩ B) = P(A)·P(B)) or mutually exclusive (P(A ∩ B) = 0).

    Inputs:
        p_a (number | str):              P(A).
        p_b (number | str):              P(B).
        p_a_and_b (number | str | None): P(A ∩ B), if known.
        independent (bool):              True if A and B are independent.
        mutually_exclusive (bool):       True if A and B cannot both happen.

    Returns:
        dict: {"p_a_and_b", "p_a_or_b", "p_a_given_b", "p_b_given_a",
               "p_neither", "independent", "mutually_exclusive"} (each a probability dict)
    """
    a, b = _probability(p_a, "p_a"), _probability(p_b, "p_b")
    if sum(x is not None and x is not False for x in (p_a_and_b, independent or None, mutually_exclusive or None)) != 1:
        raise ToolboxError("Give exactly one of: p_a_and_b, independent=True or mutually_exclusive=True.")
    if p_a_and_b is not None:
        both = _probability(p_a_and_b, "p_a_and_b")
    elif independent:
        both = a * b
    else:
        both = Fraction(0)
    if both > min(a, b) or a + b - both > 1:
        raise ToolboxError("These probabilities are inconsistent.")
    either = a + b - both
    return {"p_a_and_b": probability_result(both), "p_a_or_b": probability_result(either),
            "p_a_given_b": probability_result(both / b) if b else None,
            "p_b_given_a": probability_result(both / a) if a else None,
            "p_neither": probability_result(1 - either),
            "independent": both == a * b, "mutually_exclusive": both == 0}


@operation("high", "Probability: rules and conditional probability", "conditional_probability(0.12, 0.4)")
def conditional_probability(p_a_and_b, p_b):
    """
    Conditional probability: P(A | B) = P(A ∩ B) / P(B).

    Inputs:
        p_a_and_b (number | str): P(A ∩ B).
        p_b (number | str):       P(B) (greater than zero).

    Returns:
        dict: probability_result() of P(A | B).
    """
    both, b = _probability(p_a_and_b, "p_a_and_b"), _probability(p_b, "p_b")
    if b == 0:
        raise ToolboxError("P(B) must be greater than zero.")
    if both > b:
        raise ToolboxError("P(A ∩ B) cannot be bigger than P(B).")
    return probability_result(both / b)


@operation("high", "Probability: Bayes' theorem", "bayes_theorem([0.01, 0.99], [0.95, 0.05])")
def bayes_theorem(priors, likelihoods, labels=None):
    """
    Bayes' theorem: update the probabilities of several causes after
    seeing evidence. P(Hᵢ | E) = P(E | Hᵢ)·P(Hᵢ) / Σ P(E | Hⱼ)·P(Hⱼ).

    Example: a disease affects 1% of people; a test is positive for 95% of
    sick people and 5% of healthy people. priors = [0.01, 0.99] (sick,
    healthy), likelihoods = [0.95, 0.05] (P(positive | each)). Result: only
    about 16% of people who test positive are sick.

    Inputs:
        priors (list[number | str]):      P(Hᵢ) for each cause (must add up to 1).
        likelihoods (list[number | str]): P(evidence | Hᵢ) for each cause.
        labels (list[str] | None):        Optional names of the causes.

    Returns:
        dict: {"p_evidence": {...}, "posteriors": [{"label", "prior", "posterior"}, ...]}
    """
    if not isinstance(priors, (list, tuple)) or not isinstance(likelihoods, (list, tuple)):
        raise ToolboxError("'priors' and 'likelihoods' must be lists.")
    if len(priors) != len(likelihoods) or not 1 <= len(priors) <= 100:
        raise ToolboxError("'priors' and 'likelihoods' must have the same length (1 to 100).")
    p = [_probability(v, f"priors[{i}]") for i, v in enumerate(priors)]
    likely = [_probability(v, f"likelihoods[{i}]") for i, v in enumerate(likelihoods)]
    if sum(p) != 1:
        raise ToolboxError(f"The priors must add up to 1 (they add up to {sum(p)}).")
    names = labels if isinstance(labels, (list, tuple)) and len(labels) == len(p) else [f"H{i + 1}" for i in range(len(p))]
    evidence = sum(a * b for a, b in zip(p, likely))
    if evidence == 0:
        raise ToolboxError("The evidence has probability 0 under every cause, so Bayes' theorem cannot be applied.")
    return {"p_evidence": probability_result(evidence),
            "posteriors": [{"label": str(n), "prior": probability_result(a),
                            "posterior": probability_result(a * b / evidence)} for n, a, b in zip(names, p, likely)]}


@operation("high", "Probability: random variables", "expected_value([0, 1, 2], ['1/4', '1/2', '1/4'])")
def expected_value(values, probabilities):
    """
    Mean (expected value), variance and standard deviation of a discrete
    random variable.

    Inputs:
        values (list[number]):              The possible values xᵢ.
        probabilities (list[number | str]): P(X = xᵢ) for each (must add up to 1).

    Returns:
        dict: {"expected_value": {...}, "variance": {...}, "standard_deviation": float}
    """
    if not isinstance(values, (list, tuple)) or not isinstance(probabilities, (list, tuple)) \
            or len(values) != len(probabilities) or not values:
        raise ToolboxError("'values' and 'probabilities' must be lists of the same non-zero length.")
    xs = [to_fraction(v, f"values[{i}]") for i, v in enumerate(values)]
    ps = [_probability(v, f"probabilities[{i}]") for i, v in enumerate(probabilities)]
    if sum(ps) != 1:
        raise ToolboxError(f"The probabilities must add up to 1 (they add up to {sum(ps)}).")
    mean = sum(x * p for x, p in zip(xs, ps))
    variance = sum(p * (x - mean) ** 2 for x, p in zip(xs, ps))
    return {"expected_value": {"exact": str(mean), "decimal": clean(float(mean))},
            "variance": {"exact": str(variance), "decimal": clean(float(variance))},
            "standard_deviation": clean(math.sqrt(variance))}


def _kind(kind):
    """
    Check the kind of probability wanted.

    Inputs:
        kind (str): "exactly", "at_most", "at_least", "less_than" or "more_than".

    Returns:
        str: The kind.
    """
    kinds = ("exactly", "at_most", "at_least", "less_than", "more_than")
    if kind not in kinds:
        raise ToolboxError(f"'kind' must be one of: {', '.join(kinds)}.")
    return kind


@operation("high", "Probability distributions", "binomial_distribution(10, 0.3, 4, 'at_most')")
def binomial_distribution(n, p, k=None, kind="exactly"):
    """
    Binomial distribution: the number of successes in n independent trials,
    each with success probability p. P(X = k) = C(n, k)·pᵏ·(1 − p)ⁿ⁻ᵏ.

    Inputs:
        n (int):              Number of trials (1 to 10000).
        p (number | str):     Probability of success on each trial.
        k (int | None):       Number of successes. Leave out to get the whole
                              table (n up to 100).
        kind (str):           "exactly" (default), "at_most", "at_least",
                              "less_than" or "more_than".

    Returns:
        dict: {"probability": 0.649611, "mean": 3.0, "variance": 2.1,
               "standard_deviation": 1.449138} or, without k,
               {"table": [{"k": 0, "probability": ...}, ...], "mean", ...}
    """
    integer(n, "n", 1, 10_000)
    prob = float(_probability(p, "p"))
    stats = _scipy_stats()
    summary = {"mean": clean(n * prob), "variance": clean(n * prob * (1 - prob)),
               "standard_deviation": clean(math.sqrt(n * prob * (1 - prob)))}
    if k is None:
        if n > 100:
            raise ToolboxError("Give k, or use n up to 100 for the full table.")
        return {"table": [{"k": i, "probability": clean(float(stats.binom.pmf(i, n, prob)), 10)} for i in range(n + 1)],
                **summary}
    integer(k, "k", 0, n)
    kind = _kind(kind)
    value = {"exactly": stats.binom.pmf(k, n, prob), "at_most": stats.binom.cdf(k, n, prob),
             "at_least": stats.binom.sf(k - 1, n, prob), "less_than": stats.binom.cdf(k - 1, n, prob),
             "more_than": stats.binom.sf(k, n, prob)}[kind]
    return {"probability": clean(float(value), 10), "kind": kind, **summary}


@operation("high", "Probability distributions", "poisson_distribution(3, 5, 'at_least')")
def poisson_distribution(rate, k, kind="exactly"):
    """
    Poisson distribution: the number of events in a fixed interval when
    they happen independently at an average rate λ. P(X = k) = λᵏe^(−λ)/k!.

    Inputs:
        rate (number): λ, the average number of events (greater than 0).
        k (int):       Number of events (0 or more).
        kind (str):    "exactly" (default), "at_most", "at_least", "less_than" or "more_than".

    Returns:
        dict: {"probability": 0.184737, "mean": 3, "variance": 3, "standard_deviation": 1.732051}
    """
    lam = number(rate, "rate")
    if lam <= 0:
        raise ToolboxError("'rate' must be greater than zero.")
    integer(k, "k", 0, 10_000_000)
    kind = _kind(kind)
    stats = _scipy_stats()
    value = {"exactly": stats.poisson.pmf(k, lam), "at_most": stats.poisson.cdf(k, lam),
             "at_least": stats.poisson.sf(k - 1, lam), "less_than": stats.poisson.cdf(k - 1, lam),
             "more_than": stats.poisson.sf(k, lam)}[kind]
    return {"probability": clean(float(value), 10), "kind": kind, "mean": lam, "variance": lam,
            "standard_deviation": clean(math.sqrt(lam))}


@operation("high", "Probability distributions", "normal_distribution(100, 15, lower=85, upper=115)")
def normal_distribution(mean, sd, x=None, lower=None, upper=None):
    """
    Normal (bell curve) distribution probabilities.

    Give x for P(X < x) and P(X > x), or lower and/or upper for
    P(lower < X < upper).

    Inputs:
        mean (number):          μ.
        sd (number):            σ (greater than zero).
        x (number | None):      A single value.
        lower (number | None):  Lower bound of a range.
        upper (number | None):  Upper bound of a range.

    Returns:
        dict: {"z": ..., "p_less_than": ..., "p_more_than": ..., "density": ...} for x, or
              {"z_lower", "z_upper", "probability_between"} for a range.
    """
    mu, sigma = number(mean, "mean"), number(sd, "sd")
    if sigma <= 0:
        raise ToolboxError("'sd' must be greater than zero.")
    stats = _scipy_stats()
    if x is not None:
        number(x, "x")
        z = (x - mu) / sigma
        return {"z": clean(z, 6), "p_less_than": clean(float(stats.norm.cdf(z)), 10),
                "p_more_than": clean(float(stats.norm.sf(z)), 10),
                "density": clean(float(stats.norm.pdf(x, mu, sigma)), 10)}
    if lower is None and upper is None:
        raise ToolboxError("Give x, or a range with lower and/or upper.")
    lo = -math.inf if lower is None else number(lower, "lower")
    hi = math.inf if upper is None else number(upper, "upper")
    if lo >= hi:
        raise ToolboxError("'lower' must be less than 'upper'.")
    probability = stats.norm.cdf(hi, mu, sigma) - stats.norm.cdf(lo, mu, sigma)
    return {"z_lower": None if lower is None else clean((lo - mu) / sigma, 6),
            "z_upper": None if upper is None else clean((hi - mu) / sigma, 6),
            "probability_between": clean(float(probability), 10)}


@operation("high", "Probability distributions", "inverse_normal(0.95, 100, 15)")
def inverse_normal(probability, mean=0, sd=1):
    """
    Inverse normal: the value x with P(X < x) = probability.

    Inputs:
        probability (number): Area to the left, strictly between 0 and 1.
        mean (number):        μ. Default 0.
        sd (number):          σ (greater than zero). Default 1.

    Returns:
        dict: {"x": 124.672804, "z": 1.644854}
    """
    p = number(probability, "probability")
    if not 0 < p < 1:
        raise ToolboxError("'probability' must be strictly between 0 and 1.")
    mu, sigma = number(mean, "mean"), number(sd, "sd")
    if sigma <= 0:
        raise ToolboxError("'sd' must be greater than zero.")
    z = float(_scipy_stats().norm.ppf(p))
    return {"x": clean(mu + z * sigma, 6), "z": clean(z, 6)}


# ===========================================================================
# UNIVERSITY: general distributions and maximum-likelihood fitting
# ===========================================================================

# name -> (scipy object name, parameter names, how to turn our parameters into scipy arguments, discrete?)
_DISTRIBUTIONS = {
    "uniform": ("uniform", ["low", "high"], lambda p: {"loc": p["low"], "scale": p["high"] - p["low"]}, False),
    "normal": ("norm", ["mean", "sd"], lambda p: {"loc": p["mean"], "scale": p["sd"]}, False),
    "exponential": ("expon", ["rate"], lambda p: {"scale": 1 / p["rate"]}, False),
    "gamma": ("gamma", ["shape", "scale"], lambda p: {"a": p["shape"], "scale": p["scale"]}, False),
    "beta": ("beta", ["alpha", "beta"], lambda p: {"a": p["alpha"], "b": p["beta"]}, False),
    "chi_square": ("chi2", ["df"], lambda p: {"df": p["df"]}, False),
    "t": ("t", ["df"], lambda p: {"df": p["df"]}, False),
    "f": ("f", ["df1", "df2"], lambda p: {"dfn": p["df1"], "dfd": p["df2"]}, False),
    "lognormal": ("lognorm", ["mu", "sigma"], lambda p: {"s": p["sigma"], "scale": math.exp(p["mu"])}, False),
    "weibull": ("weibull_min", ["shape", "scale"], lambda p: {"c": p["shape"], "scale": p["scale"]}, False),
    "binomial": ("binom", ["n", "p"], lambda p: {"n": p["n"], "p": p["p"]}, True),
    "poisson": ("poisson", ["rate"], lambda p: {"mu": p["rate"]}, True),
    "geometric": ("geom", ["p"], lambda p: {"p": p["p"]}, True),
    "negative_binomial": ("nbinom", ["r", "p"], lambda p: {"n": p["r"], "p": p["p"]}, True),
    "hypergeometric": ("hypergeom", ["population", "successes", "draws"],
                       lambda p: {"M": p["population"], "n": p["successes"], "N": p["draws"]}, True),
}


def _distribution(name, parameters):
    """
    Build a frozen SciPy distribution from a name and parameters.

    Inputs:
        name (str):        A key of _DISTRIBUTIONS.
        parameters (dict): Its parameters.

    Returns:
        tuple: (frozen distribution, is_discrete)
    """
    key = text(name, "distribution").lower().replace(" ", "_").replace("-", "_")
    if key not in _DISTRIBUTIONS:
        raise ToolboxError(f"Unknown distribution '{name}'. Choose from: {', '.join(_DISTRIBUTIONS)}.")
    scipy_name, needed, convert, discrete = _DISTRIBUTIONS[key]
    if not isinstance(parameters, dict):
        raise ToolboxError(f"'parameters' must be a dict with {', '.join(needed)}.")
    missing = [p for p in needed if p not in parameters]
    if missing:
        raise ToolboxError(f"The {key} distribution needs: {', '.join(needed)} (missing {', '.join(missing)}).")
    values = {p: number(parameters[p], p) for p in needed}
    stats = _scipy_stats()
    frozen = getattr(stats, scipy_name)(**convert(values))
    if not math.isfinite(frozen.mean()) and key not in ("t", "f"):
        raise ToolboxError("Those parameters are not valid for this distribution.")
    return frozen, discrete


@operation("university", "Probability theory: distributions", "distribution_info('exponential', {'rate': 0.5}, x=3)")
def distribution_info(distribution, parameters, x=None, lower=None, upper=None, quantile=None):
    """
    Facts and probabilities for 15 standard distributions: uniform, normal,
    exponential, gamma, beta, chi_square, t, f, lognormal, weibull, binomial,
    poisson, geometric, negative_binomial, hypergeometric.

    Inputs:
        distribution (str):   Its name.
        parameters (dict):    e.g. {"mean": 0, "sd": 1}, {"rate": 2}, {"n": 10, "p": 0.3}.
                              (Call with wrong parameters to see the needed names.)
        x (number | None):    Point for the density/mass and P(X ≤ x).
        lower, upper (number | None): Range for P(lower < X ≤ upper).
        quantile (number | None):     p in (0, 1) to find x with P(X ≤ x) = p.

    Returns:
        dict: {"mean", "variance", "sd", "density_or_mass", "p_at_most_x",
               "p_more_than_x", "p_between", "quantile_value"} (as requested)
    """
    frozen, discrete = _distribution(distribution, parameters)
    result = {"mean": clean(float(frozen.mean()), 10), "variance": clean(float(frozen.var()), 10),
              "sd": clean(float(frozen.std()), 10), "discrete": discrete}
    if x is not None:
        number(x, "x")
        density = frozen.pmf(x) if discrete else frozen.pdf(x)
        result.update({"density_or_mass": clean(float(density), 10), "p_at_most_x": clean(float(frozen.cdf(x)), 10),
                       "p_more_than_x": clean(float(frozen.sf(x)), 10)})
    if lower is not None or upper is not None:
        lo = -math.inf if lower is None else number(lower, "lower")
        hi = math.inf if upper is None else number(upper, "upper")
        result["p_between"] = clean(float(frozen.cdf(hi) - frozen.cdf(lo)), 10)
    if quantile is not None:
        q = number(quantile, "quantile")
        if not 0 < q < 1:
            raise ToolboxError("'quantile' must be strictly between 0 and 1.")
        result["quantile_value"] = clean(float(frozen.ppf(q)), 10)
    return result


@operation("university", "Probability theory: estimation", "fit_distribution([2.1, 3.4, 1.9, 2.8, 3.1], 'normal')")
def fit_distribution(data, distribution="normal"):
    """
    Maximum-likelihood estimates (MLE) of a distribution's parameters from
    data, with the log-likelihood.

    Inputs:
        data (list[number]): The sample (at least 2 values).
        distribution (str):  "normal", "exponential", "poisson", "uniform",
                             "gamma", "lognormal" or "weibull". Default "normal".

    Returns:
        dict: {"distribution": "normal", "parameters": {"mean": 2.66, "sd": 0.55}, "log_likelihood": -3.99}
    """
    values = number_list(data, "data", minimum=2, maximum=100_000)
    stats = _scipy_stats()
    key = text(distribution, "distribution").lower()
    if key == "normal":
        mu, sd = stats.norm.fit(values)
        params, ll = {"mean": mu, "sd": sd}, stats.norm.logpdf(values, mu, sd).sum()
    elif key == "exponential":
        if min(values) < 0:
            raise ToolboxError("Exponential data must be zero or more.")
        rate = 1 / statistics.fmean(values)
        params, ll = {"rate": rate}, stats.expon.logpdf(values, scale=1 / rate).sum()
    elif key == "poisson":
        if any(v < 0 or v != int(v) for v in values):
            raise ToolboxError("Poisson data must be counts (whole numbers ≥ 0).")
        lam = statistics.fmean(values)
        params, ll = {"rate": lam}, stats.poisson.logpmf(values, lam).sum()
    elif key == "uniform":
        params = {"low": min(values), "high": max(values)}
        width = params["high"] - params["low"]
        ll = -len(values) * math.log(width) if width > 0 else float("inf")
    elif key in ("gamma", "lognormal", "weibull"):
        if min(values) <= 0:
            raise ToolboxError(f"{key} data must be positive.")
        if key == "gamma":
            a, _, scale = stats.gamma.fit(values, floc=0)
            params, ll = {"shape": a, "scale": scale}, stats.gamma.logpdf(values, a, 0, scale).sum()
        elif key == "lognormal":
            s, _, scale = stats.lognorm.fit(values, floc=0)
            params, ll = {"mu": math.log(scale), "sigma": s}, stats.lognorm.logpdf(values, s, 0, scale).sum()
        else:
            c, _, scale = stats.weibull_min.fit(values, floc=0)
            params, ll = {"shape": c, "scale": scale}, stats.weibull_min.logpdf(values, c, 0, scale).sum()
    else:
        raise ToolboxError("'distribution' must be normal, exponential, poisson, uniform, gamma, lognormal or weibull.")
    return {"distribution": key, "parameters": {k: clean(float(v), 8) for k, v in params.items()},
            "log_likelihood": clean(float(ll), 8), "n": len(values)}
