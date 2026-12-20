"""
toolbox/maths/catalog.py

The "map" of the calculator, so people and AI agents can find and use its
hundreds of operations:

    list_operations(level, topic, search) - browse operations with a summary,
                                            inputs and an example for each.
    find_operations(query)                - best matches for a plain-English
                                            query such as "compound interest".
    describe_operation(name)              - full documentation of one operation.
    compute(operation, **inputs)          - call any operation by name.
    coverage(level)                       - the whole school-to-graduate maths
                                            syllabus, marked full / partial /
                                            reference-only, and whether it is
                                            built yet.

Nothing here prints or asks for input. Errors raise ToolboxError.
"""

import difflib
import inspect
import re

from ..errors import ToolboxError
from ._core import LEVELS, REGISTRY, text


# Phase that has been built so far (see the plan: 1 = foundation,
# 2 = primary + middle, 3 = high school, 4 = university core,
# 5 = advanced + AI/ML).
BUILT_PHASE = 5

STATUS_TEXT = {
    "full": "✅ fully computable",
    "partial": "🟡 the computable parts",
    "reference": "📖 reference only (proof/concept based - nothing to calculate)",
}

# (level, topic, status, phase, note) for every line of the syllabus
SYLLABUS = [
    ("primary", "Numbers: counting, place value, comparing and ordering, even and odd, Roman numerals", "full", 2, ""),
    ("primary", "Operations: + − × ÷, multiplication tables, order of operations", "full", 2, ""),
    ("primary", "Fractions, decimals, percentages, ratio basics", "full", 2, ""),
    ("primary", "Factors, multiples, primes, HCF and LCM, divisibility rules", "full", 2, ""),
    ("primary", "Measurement: length, mass, capacity, time, money, temperature, unit conversion", "full", 2, ""),
    ("primary", "Shapes: 2D and 3D shapes, symmetry, angles, perimeter, area, volume", "full", 2, ""),
    ("primary", "Data: tally charts, pictographs, bar graphs", "full", 2, "Chart data and text drawings; no images."),
    ("primary", "Patterns and simple word problems", "partial", 2,
     "Patterns are solved; word problems need the AI to turn words into a calculation."),
    ("middle", "Integers, rational numbers, exponents, square and cube roots, scientific notation", "full", 2, ""),
    ("middle", "Algebra basics: variables, expressions, linear equations and inequalities", "full", 2, ""),
    ("middle", "Ratio and proportion, percentages, profit and loss, simple and compound interest, "
               "speed-distance-time", "full", 2, ""),
    ("middle", "Geometry: lines and angles, triangles, congruence, quadrilaterals, circles, Pythagoras", "partial", 2,
     "Constructions with ruler and compass are drawing tasks; congruence checks come with triangle solving in phase 3."),
    ("middle", "Mensuration: surface area and volume of cubes, cylinders, cones, spheres", "full", 2, ""),
    ("middle", "Coordinate geometry basics, linear graphs", "full", 2, ""),
    ("middle", "Statistics: mean, median, mode, range, pie charts, histograms", "full", 2, ""),
    ("middle", "Basic probability", "full", 2, ""),
    ("high", "Number systems: real numbers, irrationals, surds, logarithms", "full", 3, ""),
    ("high", "Algebra: polynomials, factorisation, quadratics, simultaneous equations, AP/GP, binomial theorem",
     "full", 3, ""),
    ("high", "Mathematical induction", "partial", 3, "Formulas can be CHECKED for many n; a proof is reasoning."),
    ("high", "Sets, relations, functions, inverse and composite functions", "full", 3, ""),
    ("high", "Trigonometry: ratios, identities, equations, heights and distances, inverse trig", "full", 3, ""),
    ("high", "Coordinate geometry: lines, circles, parabola, ellipse, hyperbola, 3D coordinates", "full", 3, ""),
    ("high", "Similarity, theorems on circles, vectors basics", "partial", 3, "Theorems are proofs; vectors are full."),
    ("high", "Permutations and combinations, probability, conditional probability, Bayes' theorem", "full", 3, ""),
    ("high", "Statistics: variance, standard deviation, distributions", "full", 3, ""),
    ("high", "Complex numbers", "full", 3, ""),
    ("high", "Matrices and determinants", "full", 3, ""),
    ("high", "Calculus: limits, continuity, derivatives, integrals and their applications, basic ODEs", "full", 3, ""),
    ("high", "Linear programming, mathematical reasoning and logic", "full", 3, ""),
    ("university", "Multivariable and vector calculus (gradient, divergence, curl, Green, Stokes, Gauss)", "full", 4,
     "Theorems are verified on given examples."),
    ("university", "Linear algebra: vector spaces, linear maps, eigenvalues, diagonalisation, inner products",
     "full", 4, ""),
    ("university", "Ordinary and partial differential equations", "partial", 4,
     "ODEs fully; PDEs by separation of variables and finite differences for standard equations."),
    ("university", "Real analysis: sequences, series, continuity, Riemann integration, metric spaces", "partial", 4,
     "Convergence tests, Riemann sums and metric checks; proofs are reasoning."),
    ("university", "Complex analysis: analytic functions, contour integrals, residues, conformal maps", "full", 4, ""),
    ("university", "Abstract algebra: groups, rings, fields, Galois theory, modules", "partial", 4,
     "Finite groups, ℤn, permutations and finite fields; general Galois theory and modules are reference-only."),
    ("university", "Discrete maths: logic, proofs, sets, combinatorics, graph theory, recurrences", "partial", 4,
     "Everything except writing proofs."),
    ("university", "Probability theory and statistics: random variables, distributions, estimation, "
                   "hypothesis tests, regression", "full", 4, ""),
    ("university", "Numerical methods: root finding, interpolation, numerical integration, error analysis",
     "full", 4, ""),
    ("university", "Number theory: divisibility, congruences, primes, Diophantine equations", "full", 4, ""),
    ("advanced", "Topology (point-set and algebraic), differential geometry, manifolds", "partial", 5,
     "Euler characteristic and genus, curvature/torsion of curves, Gaussian/mean curvature of surfaces, "
     "Christoffel symbols and Ricci curvature of a metric; general topology and manifold theory are reference-only."),
    ("advanced", "Measure theory, Lebesgue integration, functional analysis, Hilbert and Banach spaces", "partial", 5,
     "Lp norms of vectors and functions, L² inner products, orthogonality; the theory itself is reference-only."),
    ("advanced", "Fourier and harmonic analysis, transforms (Laplace, Fourier, Z)", "full", 5,
     "Laplace (with ODE solving), Z and inverse Z, Fourier series and transform, convolution, discrete Fourier transform."),
    ("advanced", "Algebraic geometry, representation theory, category theory, homological algebra", "reference", 5,
     "Abstract structure theories with no general calculation to perform."),
    ("advanced", "Analytic and algebraic number theory, cryptography", "partial", 5,
     "Prime counting, Legendre/Jacobi symbols, modular square roots, continued fractions, arithmetic functions, "
     "discrete logarithms, RSA and Diffie-Hellman (for learning); algebraic number theory is reference-only."),
    ("advanced", "Stochastic processes, Markov chains, martingales, stochastic calculus", "partial", 5,
     "Markov chains (incl. absorbing), random walks, gambler's ruin, Poisson process, Brownian and geometric "
     "Brownian motion, Itô's lemma, Black-Scholes, M/M/1 queues; martingale theory is reference-only."),
    ("advanced", "Optimisation (linear, convex, nonlinear), operations research, game theory", "full", 5,
     "LP, simplex tableaux, integer and nonlinear programming, gradient methods, convexity, transportation, "
     "assignment, knapsack, queues, Nash equilibria, zero-sum games, Shapley values."),
    ("advanced", "Set theory, mathematical logic, computability, model theory", "partial", 5,
     "SAT (DPLL), CNF/DNF, Turing machines, finite automata (DFA/NFA), Cantor pairing; model theory is reference-only."),
    ("advanced", "Dynamical systems and chaos, calculus of variations", "full", 5, ""),
    ("advanced", "Information theory, coding theory, combinatorial design", "full", 5, ""),
    ("advanced", "Mathematical physics, tensor analysis, numerical PDEs", "partial", 5,
     "Einstein-summation tensor algebra, Christoffel symbols, Euler-Lagrange equations, and numerical PDE schemes "
     "(heat, wave, Laplace, advection, Crank-Nicolson)."),
    ("ml", "Linear algebra, multivariable calculus, probability and statistics, optimisation, "
           "information theory, graph theory (as used in AI/ML)", "full", 5,
     "Activations, softmax, losses, attention, gradient checking, SGD/momentum/RMSProp/Adam, similarity, "
     "covariance, scaling, PCA, logistic regression, k-means, classification metrics, ROC/AUC."),
]


def _signature(func):
    """
    Text form of a function's inputs, e.g. "(principal, rate, years, compounds_per_year=1)".

    Inputs:
        func (callable): The operation.

    Returns:
        str: The signature text.
    """
    try:
        return str(inspect.signature(func))
    except (TypeError, ValueError):
        return "(...)"


def _entry(name, info):
    """
    Public description of one registered operation.

    Inputs:
        name (str):  Operation name.
        info (dict): Its REGISTRY record.

    Returns:
        dict: {"name", "level", "topic", "summary", "inputs", "example"}
    """
    return {"name": name, "level": info["level"], "topic": info["topic"], "summary": info["summary"],
            "inputs": _signature(info["function"]), "example": info["example"]}


def list_operations(level=None, topic=None, search=None):
    """
    List the calculator's operations, optionally filtered.

    Inputs:
        level (str | None):  "general", "primary", "middle", "high",
                             "university", "advanced" or "ml".
        topic (str | None):  Text that must appear in the topic, e.g. "interest".
        search (str | None): Text that must appear in the name or summary.

    Returns:
        list[dict]: [{"name", "level", "topic", "summary", "inputs", "example"}, ...]
                    sorted by level, then topic, then name.

    Raises:
        ToolboxError: If the level is unknown.
    """
    if level is not None and level not in LEVELS:
        raise ToolboxError(f"Unknown level '{level}'. Choose from: {', '.join(LEVELS)}.")
    topic_text = topic.lower() if isinstance(topic, str) else None
    search_text = search.lower() if isinstance(search, str) else None
    rows = []
    for name, info in REGISTRY.items():
        if level and info["level"] != level:
            continue
        if topic_text and topic_text not in info["topic"].lower():
            continue
        if search_text and search_text not in name.lower() and search_text not in info["summary"].lower():
            continue
        rows.append(_entry(name, info))
    return sorted(rows, key=lambda r: (LEVELS.index(r["level"]), r["topic"], r["name"]))


_STOP_WORDS = {"a", "an", "the", "to", "of", "in", "on", "for", "and", "or", "with", "from", "by", "is",
               "what", "how", "me", "my", "find", "get", "calculate", "work", "out", "do", "i", "it"}


def _word_match(stem, words):
    """
    Check whether a query word matches any word in a list, as a whole word
    or as the start of one ("fraction" matches "fractions", "conv" does not
    match "reconvert").

    Inputs:
        stem (str):        The query word (plural "s" already removed).
        words (list[str]): Words of a name, topic or summary.

    Returns:
        bool: True if it matches.
    """
    return any(w == stem or (len(stem) >= 3 and w.startswith(stem)) for w in words)


def find_operations(query, limit=8):
    """
    Find the operations that best match a plain-English description.

    Each word of the query scores points when it appears in an operation's
    name (most), topic or summary, with partial credit for close spellings.

    Inputs:
        query (str): e.g. "compound interest", "roman numerals", "area of trapezium".
        limit (int): Most results to return (1 to 50). Default 8.

    Returns:
        list[dict]: Best matches first, each {"name", "level", "topic",
                    "summary", "inputs", "example", "score"}. Empty if nothing matches.
    """
    # single letters are kept (they matter in names like "z_transform") but only ever match exactly
    words = [w for w in re.findall(r"[a-z0-9]+", text(query, "query").lower()) if w not in _STOP_WORDS]
    if not words:
        raise ToolboxError("The query needs at least one meaningful word.")
    if not isinstance(limit, int) or not 1 <= limit <= 50:
        raise ToolboxError("'limit' must be a whole number from 1 to 50.")
    scored = []
    for name, info in REGISTRY.items():
        name_words = name.lower().split("_")
        topic_words = re.findall(r"[a-z0-9]+", info["topic"].lower())
        summary_words = re.findall(r"[a-z0-9]+", info["summary"].lower())
        score = 0.0
        for word in words:
            stem = word[:-1] if len(word) > 4 and word.endswith("s") else word
            if _word_match(stem, name_words):
                score += 3
            elif len(word) > 2 and difflib.get_close_matches(word, name_words, n=1, cutoff=0.82):
                score += 2  # small typo, e.g. "fractoin"
            if _word_match(stem, topic_words):
                score += 1.5
            if _word_match(stem, summary_words):
                score += 1
        if score:
            entry = _entry(name, info)
            entry["score"] = score
            scored.append(entry)
    # ties: the shorter, more direct name first (laplace_transform before inverse_laplace_transform)
    scored.sort(key=lambda e: (-e["score"], len(e["name"].split("_")), e["name"]))
    return scored[:limit]


def describe_operation(name):
    """
    Full documentation of one operation.

    Inputs:
        name (str): Operation name, e.g. "compound_interest".

    Returns:
        dict: {"name", "level", "topic", "summary", "inputs", "example", "documentation"}

    Raises:
        ToolboxError: If the operation does not exist (with suggestions).
    """
    info = _lookup(name)
    entry = _entry(name, info)
    entry["documentation"] = inspect.getdoc(info["function"]) or ""
    return entry


def _lookup(name):
    """
    Find a registered operation by name.

    Inputs:
        name (str): Operation name.

    Returns:
        dict: Its REGISTRY record.

    Raises:
        ToolboxError: If it does not exist, suggesting close names.
    """
    key = text(name, "operation").strip()
    if key in REGISTRY:
        return REGISTRY[key]
    close = difflib.get_close_matches(key, list(REGISTRY), n=3, cutoff=0.6)
    hint = f" Did you mean: {', '.join(close)}?" if close else " Search by description with find_operations (/math find <words> in the assistant)."
    raise ToolboxError(f"Unknown operation '{name}'.{hint}")


def compute(operation, /, **inputs):
    """
    Call any calculator operation by name.

    Inputs:
        operation (str):  Operation name, e.g. "compound_interest".
        **inputs:         Its inputs by name, e.g. principal=1000, rate=5, years=3.
                          For operations that take a variable number of values
                          (e.g. hcf(*numbers)), pass them as a list under that
                          name: compute("hcf", numbers=[12, 18]).

    Returns:
        Whatever the operation returns (JSON-friendly).

    Raises:
        ToolboxError: If the operation is unknown, the inputs do not match
                      (listing the expected inputs), or the operation fails.
    """
    info = _lookup(operation)
    func = info["function"]
    signature = inspect.signature(func)
    args = []
    for parameter in signature.parameters.values():
        if parameter.kind is inspect.Parameter.VAR_POSITIONAL and parameter.name in inputs:
            values = inputs.pop(parameter.name)
            args = list(values) if isinstance(values, (list, tuple)) else [values]
    try:
        signature.bind(*args, **inputs)
    except TypeError as error:
        raise ToolboxError(f"Wrong inputs for '{operation}': {error}. Expected {_signature(func)}.")
    return func(*args, **inputs)


def coverage(level=None):
    """
    The whole maths syllabus (school to graduate) and how much of each topic
    the calculator covers.

    Inputs:
        level (str | None): Show only one level ("primary", "middle", "high",
                            "university", "advanced", "ml"). Default: all.

    Returns:
        dict: {"built_phase": 2, "operations_available": int,
               "topics": [{"level", "topic", "status", "status_text",
                           "phase", "available_now", "note"}, ...]}
    """
    if level is not None and level not in LEVELS:
        raise ToolboxError(f"Unknown level '{level}'. Choose from: {', '.join(LEVELS)}.")
    topics = [{"level": lv, "topic": topic, "status": status, "status_text": STATUS_TEXT[status],
               "phase": phase, "available_now": phase <= BUILT_PHASE, "note": note}
              for lv, topic, status, phase, note in SYLLABUS if level is None or lv == level]
    return {"built_phase": BUILT_PHASE, "operations_available": len(REGISTRY), "topics": topics}
