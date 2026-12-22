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
BUILT_PHASE = 6

STATUS_TEXT = {
    "full": "✅ fully computable",
    "partial": "🟡 the computable parts",
    "reference": "📖 reference only (proof/concept based - nothing to calculate)",
}

# The syllabus follows the study roadmap (toolbox/subjects/roadmap/math.py) group by group. For each group:
# (status, note) - "full", "partial" or "reference" (see STATUS_TEXT). Groups are read from the roadmap when
# coverage() is first called, so the two can never disagree.
ROADMAP_COVERAGE = {
    "primary": {
        "Numbers": ("full", "place_value, round_number, compare and order, Roman numerals, estimate"),
        "Operations": ("full", "+ − × ÷, multiplication tables, long division, order of operations"),
        "Parts of a whole": ("full", "fractions, decimals, percentages and ratio, all exact"),
        "Number properties": ("full", "factors, multiples, primes, HCF, LCM, divisibility rules"),
        "Measurement": ("full", "unit conversion, durations, clock times, money; day_of_week, days_between_dates, "
                                "is_leap_year, month_calendar"),
        "Shapes and space": ("partial", "angles, symmetry, perimeter, area, volume; nets and position/direction are "
                                        "drawing tasks"),
        "Data and patterns": ("partial", "tally and bar-chart data, number patterns; word problems need the AI to set "
                                         "up the calculation"),
    },
    "middle": {
        "Numbers": ("full", ""), "Algebra": ("full", ""), "Commercial and practical math": ("full", ""),
        "Geometry": ("partial", "triangles, polygons, Pythagoras, transform_points, tessellation_check, "
                                "regular_tilings; ruler-and-compass constructions are drawing tasks"),
        "Mensuration": ("full", ""), "Graphs": ("full", ""), "Data and chance": ("full", ""),
        "Sets": ("full", "venn_two, venn_three"),
    },
    "high": {
        "Number systems": ("full", ""),
        "Algebra": ("partial", "everything computable incl. factor_theorem and partial fractions; induction is "
                               "checked for many n, a proof is reasoning"),
        "Functions": ("full", ""), "Trigonometry": ("full", ""),
        "Geometry": ("partial", "similarity checks and locus_equation; circle theorems and formal proof are reasoning"),
        "Coordinate geometry": ("full", "lines, circles, conics, 3D; parametric_curve (implicit equation), polar_area"),
        "Vectors and matrices": ("full", ""), "Counting and probability": ("full", ""), "Statistics": ("full", ""),
        "Calculus": ("full", ""),
        "Other": ("partial", "linear programming, logic, financial math, numerical methods; olympiad problem solving "
                             "is reasoning"),
    },
    "university": {
        "Proof and foundations": ("partial", "finite sets, relations and functions are checked; proof techniques are "
                                             "reasoning"),
        "Calculus": ("full", "theorems of Green, Stokes and Gauss are verified on given examples"),
        "Linear algebra": ("full", "incl. jordan_form, SVD, spectral decomposition"),
        "Differential equations": ("full", "ODEs and systems, series_solution_ode, Laplace transforms, standard PDEs, "
                                           "sturm_liouville_eigenvalues (numeric)"),
        "Real analysis": ("partial", "convergence tests, Riemann sums, metrics, epsilon-delta checks; proofs are "
                                     "reasoning"),
        "Complex analysis": ("full", ""),
        "Abstract algebra": ("partial", "finite groups, ℤn, rings, finite fields, Galois groups, sylow_counts; general "
                                        "module theory is reference only"),
        "Discrete math": ("full", "combinatorics, generating functions, recurrences, graphs, Boolean algebra, "
                                  "poset_analysis"),
        "Probability": ("full", ""),
        "Statistics": ("partial", "estimation, tests, regression, ANOVA, mann_whitney_u, wilcoxon_signed_rank, "
                                  "kruskal_wallis; experimental design is planning, not calculation"),
        "Numerical methods": ("full", ""),
        "Number theory": ("full", "incl. quadratic_reciprocity"),
        "Geometry and topology": ("partial", "homogeneous_coordinates, cross_ratio, curves and surfaces, "
                                             "finite_topology; general non-Euclidean geometry is reference only"),
        "Applied math": ("partial", "optimisation, operations research, game theory, tensors; modelling and history are "
                                    "reference only"),
    },
    "masters": {
        "Analysis": ("partial", "Lp norms, Fourier and other transforms, interval_measure, lebesgue_simple_integral; "
                                "Sobolev spaces and distributions are reference only"),
        "Algebra": ("partial", "lie_bracket, structure_constants; commutative and homological algebra and category "
                               "theory are reference only"),
        "Topology": ("partial", "simplicial_homology (Betti numbers), Euler characteristic; homotopy theory is "
                                "reference only"),
        "Geometry": ("partial", "curvature, Christoffel symbols, Ricci curvature of a metric; manifold theory is "
                                "reference only"),
        "Number theory": ("partial", "p_adic, elliptic_curve_points / add / multiply over F_p, prime counting; L-functions "
                                     "and modular forms are reference only"),
        "Probability": ("partial", "Brownian and geometric Brownian motion, Itô's lemma, Markov chains; martingale "
                                   "theory is reference only"),
        "Statistics": ("partial", "autocorrelation, ar_fit, kaplan_meier, treatment_effect, PCA; asymptotic theory is "
                                  "reference only"),
        "Applied math": ("partial", "calculus of variations, convex and nonlinear optimisation, numerical PDEs, "
                                    "finite_element_1d; perturbation methods and optimal control are reference only"),
        "Dynamics": ("partial", "fixed points, logistic map, Lyapunov exponents, phase plane; ergodic theory is "
                                "reference only"),
        "Logic and discrete math": ("partial", "SAT, Turing machines, automata, coding and information theory, "
                                               "cryptography; model and proof theory are reference only"),
        "Applications": ("partial", "Black-Scholes, Euler-Lagrange; mathematical biology and continuum mechanics are "
                                    "reference only"),
    },
    "phd": {
        "Probability": ("partial", "random_matrix_spectrum and percolation demonstrations; the rest is research"),
        "Topology": ("partial", "persistent_homology_h0 demonstration; the rest is research"),
    },
}
ML_SYLLABUS = ("Linear algebra, multivariable calculus, probability and statistics, optimisation, information theory, "
               "graph theory (as used in AI/ML)",
               "Activations, softmax, losses, attention, gradient checking, SGD/momentum/RMSProp/Adam, similarity, "
               "covariance, scaling, PCA, logistic regression, k-means, classification metrics, ROC/AUC.")
STAGE_TO_LEVEL = {"primary": "primary", "middle": "middle", "high": "high", "university": "university",
                  "masters": "advanced", "phd": "phd"}


def syllabus():
    """
    The syllabus lines, built from the study roadmap's maths groups and ROADMAP_COVERAGE.

    Inputs:
        None.

    Returns:
        list[tuple]: (level, stage, topic text, status, note) per roadmap group, plus the AI/ML line.
    """
    from toolbox.subjects import roadmap
    rows = []
    for stage in roadmap.subject("math")["stages"]:
        marks = ROADMAP_COVERAGE.get(stage["stage"], {})
        for group in stage["groups"]:
            status, note = marks.get(group["name"], ("reference", "a research area - see the roadmap's resources")
                                     if stage["stage"] == "phd" else ("reference", ""))
            rows.append((STAGE_TO_LEVEL[stage["stage"]], stage["stage"],
                         f"{group['name']}: {', '.join(group['topics'])}", status, note))
    rows.append(("ml", "masters", ML_SYLLABUS[0], "full", ML_SYLLABUS[1]))
    return rows


def _same_level(level):
    """
    Treat the master's level the same whatever it is called ("masters" is used by the newer subjects).

    Inputs:
        level (str): A registry level.

    Returns:
        str: "advanced" for "masters", otherwise the level itself.
    """
    return "advanced" if level == "masters" else level


def level_key(level):
    """
    A maths level from a level or a roadmap stage name ("masters" -> "advanced", "class 11" -> "high").

    Inputs:
        level (str | None): A level, stage or alias.

    Returns:
        str | None: A LEVELS key (None stays None).

    Raises:
        ToolboxError: For unknown names.
    """
    if level is None:
        return None
    if level in ("masters", "advanced"):              # maths files master's work under "advanced"
        return "advanced"
    if level in LEVELS:
        return level
    from toolbox.subjects import stage_key
    stage = stage_key(level)
    if stage:
        return STAGE_TO_LEVEL[stage]
    raise ToolboxError(f"Unknown level '{level}'. Choose from: {', '.join(LEVELS)} (or a stage such as 'masters').")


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


def list_operations(level=None, topic=None, search=None, subject="math"):
    """
    List the calculator's operations, optionally filtered.

    Inputs:
        level (str | None):  "general", "primary", "middle", "high",
                             "university", "advanced" or "ml".
        topic (str | None):  Text that must appear in the topic, e.g. "interest".
        search (str | None): Text that must appear in the name or summary.
        subject (str | None): "math" (default), "physics", "chemistry", "cs", or None for every subject.

    Returns:
        list[dict]: [{"name", "level", "topic", "summary", "inputs", "example"}, ...]
                    sorted by level, then topic, then name.

    Raises:
        ToolboxError: If the level is unknown.
    """
    level = level_key(level)
    topic_text = topic.lower() if isinstance(topic, str) else None
    search_text = search.lower() if isinstance(search, str) else None
    rows = []
    for name, info in REGISTRY.items():
        if subject and info.get("subject", "math") != subject:
            continue
        if level and _same_level(info["level"]) != level:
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


def find_operations(query, limit=8, subject="math"):
    """
    Find the operations that best match a plain-English description.

    Each word of the query scores points when it appears in an operation's
    name (most), topic or summary, with partial credit for close spellings.

    Inputs:
        query (str): e.g. "compound interest", "roman numerals", "area of trapezium".
        limit (int): Most results to return (1 to 50). Default 8.
        subject (str | None): "math" (default), "physics", "chemistry", "cs", or None for every subject.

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
        if subject and info.get("subject", "math") != subject:
            continue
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
        level (str | None): Show only one level or roadmap stage ("primary", "middle", "high", "university",
                            "advanced" / "masters", "phd", "ml", or "class 11", "uni" ...). Default: all.

    Returns:
        dict: {"built_phase", "operations_available" (maths operations), "topics": [{"level", "stage", "topic",
               "status", "status_text", "phase", "available_now", "note"}, ...], "counts": {status: n}}
    """
    level = level_key(level)
    topics = [{"level": lv, "stage": stage, "topic": topic, "status": status, "status_text": STATUS_TEXT[status],
               "phase": BUILT_PHASE, "available_now": True, "note": note}
              for lv, stage, topic, status, note in syllabus() if level is None or lv == level]
    counts = {key: sum(1 for t in topics if t["status"] == key) for key in STATUS_TEXT}
    return {"built_phase": BUILT_PHASE, "operations_available": sum(1 for e in REGISTRY.values()
                                                                    if e.get("subject", "math") == "math"),
            "topics": topics, "counts": counts}
