"""
tests/test_maths_roadmap.py

Tests for the maths update that follows the study roadmap (Phase 2):
  - school stages: estimating, calendars and dates, transformations, tessellations, the factor theorem,
    parametric curves turned into x-y equations, loci, polar area
  - university: Jordan form, power-series ODE solutions, Sturm-Liouville eigenvalues, partial orders,
    rank tests (Mann-Whitney, Wilcoxon, Kruskal-Wallis), quadratic reciprocity, projective geometry,
    finite topologies, Sylow counts
  - master's: p-adic numbers, elliptic curves over F_p, simplicial homology, Lie brackets and structure
    constants, measure of intervals, Lebesgue integral of simple functions, Kaplan-Meier, time series,
    treatment effects, 1-D finite elements
  - PhD demos: random-matrix spectra, percolation (with the process pool for big runs), 0-dimensional
    persistent homology
  - the catalogue: the subject filter, stage names as levels, coverage built from the roadmap's topic groups,
    /math coverage showing stage names, and wrong input giving a clear error instead of a crash

Every expected value is a textbook value worked out by hand. Everything runs offline.

How to run (from any folder):  python tests/test_maths_roadmap.py
It prints "FAILURES: 0" when everything passes.
"""


def _find_project_root():
    """
    Find the project folder (the one that contains assistant_5.py), so the tests run from anywhere.

    Inputs:
        None (starts from this file's folder and walks up).

    Returns:
        str: The project folder.

    Raises:
        SystemExit: If assistant_5.py cannot be found above this file.
    """
    from pathlib import Path as _Path
    for folder in _Path(__file__).resolve().parents:
        if (folder / "assistant_5.py").is_file():
            return str(folder)
    raise SystemExit("Could not find assistant_5.py above " + str(_Path(__file__).resolve()))


PROJECT_ROOT = _find_project_root()

import math
import os
import shutil
import sys
import tempfile
from pathlib import Path

# Only the main run makes a temporary folder; process-pool workers re-import this file and inherit its
# DATABASE_URL, so they need none of their own.
TEMP = tempfile.mkdtemp(prefix="assistant5_maths_roadmap_test_") if __name__ == "__main__" else None
if TEMP:
    os.environ.setdefault("DATABASE_URL", f"sqlite:///{(Path(TEMP) / 'maths.db').as_posix()}")
os.environ["AI_WELCOME"] = "off"
sys.path.insert(0, PROJECT_ROOT)
os.chdir(PROJECT_ROOT)
import assistant_5 as a5
from toolbox import ToolboxError
from toolbox.maths import _core, catalog
from toolbox.subjects import roadmap

fails = 0


def check(label, got, expected):
    """
    Compare a result with the expected value; print and count a failure when they differ.

    Inputs:
        label (str):       What is checked.
        got (object):      The actual value.
        expected (object): The expected value.

    Returns:
        None.
    """
    global fails
    if got == expected:
        print(f"ok   {label}")
    else:
        fails += 1
        print(f"FAIL {label}: got {got!r}, expected {expected!r}")


def close(label, got, expected, tolerance=1e-6):
    """
    Check that a number is within a tolerance of the expected value.

    Inputs:
        label (str):        What is checked.
        got (float):        The actual number.
        expected (float):   The expected number.
        tolerance (float):  The largest allowed difference.

    Returns:
        None.
    """
    try:
        ok = abs(float(got) - float(expected)) <= tolerance
    except (TypeError, ValueError):
        ok = False
    check(label, True if ok else got, True if ok else expected)


def raises(label, function, *args, errors=(ToolboxError,), **kwargs):
    """
    Check that a call raises one of the given errors.

    Inputs:
        label (str):         What is checked.
        function (callable): The call.
        *args, **kwargs:     Its inputs.
        errors (tuple):      The accepted error types.

    Returns:
        None.
    """
    try:
        function(*args, **kwargs)
    except errors:
        check(label, "raised", "raised")
        return
    except Exception as error:                      # the wrong error type is a failure too
        check(label, type(error).__name__, "/".join(e.__name__ for e in errors))
        return
    check(label, "no error", "/".join(e.__name__ for e in errors))


def op(name, *args, **kwargs):
    """
    Call a registered maths operation by name.

    Inputs:
        name (str):       The operation's name in the registry.
        *args, **kwargs:  Its inputs.

    Returns:
        object: The operation's result.
    """
    return _core.REGISTRY[name]["function"](*args, **kwargs)


def main():
    """
    Run every check in this file and print the result of each.

    It sits in a function behind `if __name__ == "__main__"` because the percolation check starts a process
    pool: on Windows each worker imports this file again, and must not run the tests a second time.

    Inputs:
        None.

    Returns:
        int: The number of failed checks.
    """
    global fails
    try:
        # ------------------------------------------------------------------ school stages
        check("estimate 48 + 33 to the nearest 10", op("estimate", [48, 33], "add", 10),
              {"rounded": [50, 30], "estimate": 80, "exact": 81, "difference": 1})
        check("1 January 2024 was a Monday", op("day_of_week", "2024-01-01")["day"], "Monday")
        check("days from 1 Jan to 1 Mar 2024 (leap year)", op("days_between_dates", "2024-01-01", "2024-03-01")["days"], 60)
        check("1900 is not a leap year", op("is_leap_year", 1900)["leap"], False)
        check("2000 is a leap year", op("is_leap_year", 2000)["leap"], True)
        feb = op("month_calendar", 2024, 2)
        check("February 2024 has 29 days", feb["days"], 29)
        check("February 2024 starts on a Thursday", feb["weeks"][0].index(1), 3)
        check("reflect in the x-axis", op("transform_points", [[1, 2]], "reflect")["image"], [[1, -2]])
        rotated = op("transform_points", [[1, 0]], "rotate")["image"][0]
        close("rotate 90° x", rotated[0], 0)
        close("rotate 90° y", rotated[1], 1)
        check("six triangles fit round a point", op("tessellation_check", [3] * 6)["fits"], True)
        check("pentagons do not tile", op("tessellation_check", [5])["fits"], False)
        tilings = op("regular_tilings")
        check("17 combinations of regular polygons fit round a point", len(tilings), 17)
        check("3, 7, 42 is one of them", [3, 7, 42] in tilings, True)
        ft = op("factor_theorem", "x**3-6*x**2+11*x-6", 1)
        check("x - 1 is a factor", (ft["is_factor"], ft["quotient"]), (True, "x**2 - 5*x + 6"))
        check("cos t, sin t is the unit circle", op("parametric_curve", "cos(t)", "sin(t)")["cartesian"], "x**2 + y**2 - 1 = 0")
        check("perpendicular bisector of (0,0) and (4,2)", op("locus_equation", "bisector", [0, 0], [4, 2])["equation"],
              "2*x + y - 5 = 0")
        check("polar area of r = 2cos θ is π", op("polar_area", "2*cos(theta)", "-pi/2", "pi/2")["exact"], "pi")

        # ------------------------------------------------------------------ university
        jordan = op("jordan_form", [[5, 4], [1, 2]])
        check("Jordan form of [[5,4],[1,2]]", (jordan["J"], jordan["diagonalisable"]), ([["1", "0"], ["0", "6"]], True))
        shear = op("jordan_form", [[1, 1], [0, 1]])
        check("a shear is one 2x2 block", (shear["blocks"], shear["diagonalisable"]), ([{"eigenvalue": "1", "size": 2}], False))
        series = op("series_solution_ode", "y''+y=0")["series"]
        check("y'' + y = 0 gives the cos and sin series", "x**2/2" in series and "x**2/6" in series, True)
        eigen = op("sturm_liouville_eigenvalues")["eigenvalues"]
        for n in range(1, 5):
            close(f"-y'' = λy on [0, π]: λ{n} = {n * n}", eigen[n - 1], n * n, 0.01)
        poset = op("poset_analysis", [1, 2, 3, 6])
        check("divisors of 6: Hasse diagram", poset["hasse_edges"], [[1, 2], [1, 3], [2, 6], [3, 6]])
        check("divisors of 6 form a lattice", poset["is_lattice"], True)
        close("Mann-Whitney U for separated samples", op("mann_whitney_u", [1, 2, 3], [4, 5, 6])["U"], 0)
        close("Mann-Whitney exact p = 0.1", op("mann_whitney_u", [1, 2, 3], [4, 5, 6])["p_value"], 0.1)
        close("Wilcoxon exact p = 1/16", op("wilcoxon_signed_rank", [1, 2, 3, 4, 5], [2, 3, 5, 6, 8])["p_value"], 0.0625)
        close("Kruskal-Wallis H = 27/7", op("kruskal_wallis", [[1, 2, 3], [4, 5, 6]])["H"], 27 / 7, 1e-9)
        qr = op("quadratic_reciprocity", 3, 7)
        check("(3/7) = -1, (7/3) = 1", (qr["(p/q)"], qr["(q/p)"], qr["holds"]), (-1, 1, True))
        check("homogeneous coordinates of (1, 2)", op("homogeneous_coordinates", [1, 2])["point"], [1, 2, 1])
        close("cross ratio (0,1;2,3) = 4/3", op("cross_ratio", 0, 1, 2, 3)["cross_ratio"], 4 / 3, 1e-9)
        harmonic = op("cross_ratio", 0, 6, 2, -6)
        check("(0, 6; 2, -6) is harmonic", (round(harmonic["cross_ratio"], 9), harmonic["harmonic"]), (-1.0, True))
        check("Sierpinski space is a topology", op("finite_topology", [1, 2], [[], [1], [1, 2]])["is_topology"], True)
        check("missing union is not a topology", op("finite_topology", [1, 2, 3], [[], [1], [2], [1, 2, 3]])["is_topology"], False)
        sylow = op("sylow_counts", 12)["sylow"]
        check("Sylow counts for order 12", [s["possible_n_p"] for s in sylow], [[1, 3], [1, 4]])
        check("order 15 has normal Sylow subgroups", all(s["unique_so_normal"] for s in op("sylow_counts", 15)["sylow"]), True)

        # ------------------------------------------------------------------ master's
        padic = op("p_adic", "12", 2)
        check("12 = 2² · 3, so v₂ = 2 and |12|₂ = 1/4", (padic["valuation"], padic["absolute_value"]), (2, "1/4"))
        check("1/3 in Z₅ starts 2, 3, 1, 3", op("p_adic", "1/3", 5)["digits"][:4], [2, 3, 1, 3])
        curve = op("elliptic_curve_points", 2, 3, 97)
        check("y² = x³ + 2x + 3 over F₉₇ has 100 points", (curve["count"], curve["within_hasse"]), (100, True))
        check("doubling (3, 6)", op("elliptic_curve_add", 2, 3, 97, [3, 6], [3, 6])["sum"], [80, 10])
        check("(3, 6) has order 5", op("elliptic_curve_multiply", 2, 3, 97, [3, 6], 5)["order_of_P"], 5)
        raises("a point not on the curve is refused", op, "elliptic_curve_add", 2, 3, 97, [1, 1], [3, 6])
        check("a hollow triangle is a circle", op("simplicial_homology", [[0, 1], [1, 2], [0, 2]])["betti"], [1, 1])
        check("a filled triangle is a point", op("simplicial_homology", [[0, 1, 2]])["betti"], [1, 0, 0])
        check("[E, F] = H in sl(2)", op("lie_bracket", [[0, 1], [0, 0]], [[0, 0], [1, 0]])["bracket"], [["1", "0"], ["0", "-1"]])
        sl2 = op("structure_constants", [[[0, 1], [0, 0]], [[0, 0], [1, 0]], [[1, 0], [0, -1]]])["constants"]
        check("sl(2) structure constants", sl2, {"[E1,E2]": "E3", "[E1,E3]": "-2*E1", "[E2,E3]": "2*E2"})
        check("[0,1] ∪ [0.5,2] has measure 2", op("interval_measure", [[0, 1], [0.5, 2]])["measure"], 2)
        check("∫ (2 on [0,1], 3 on [1,3]) = 8", op("lebesgue_simple_integral", [2, 3], [[[0, 1]], [[1, 3]]])["integral"], 8)
        km = op("kaplan_meier", [5, 8, 12, 12, 15, 20], [1, 0, 1, 1, 0, 1])
        close("Kaplan-Meier S(5) = 5/6", km["table"][0]["survival"], 5 / 6, 1e-5)
        close("Kaplan-Meier S(12) = 5/12", km["table"][1]["survival"], 5 / 12, 1e-5)
        check("Kaplan-Meier median is 12", km["median_survival"], 12)
        close("lag-1 autocorrelation of 1..6 is 0.5", op("autocorrelation", [1, 2, 3, 4, 5, 6], 2)["acf"][0], 0.5)
        check("AR fit gives a forecast of the asked length", len(op("ar_fit", [1, 2, 4, 8, 16, 32], 1, 3)["forecast"]), 3)
        effect = op("treatment_effect", [5, 6, 7], [1, 2, 3])
        close("treatment effect 6 - 2 = 4", effect["effect"], 4)
        check("the 95% interval holds the effect", effect["ci_95"][0] < 4 < effect["ci_95"][1], True)
        fem = op("finite_element_1d", "1")
        close("-u'' = 1: FEM is exact at the middle node (1/8)", fem["u"][5], 0.125, 1e-9)
        check("FEM keeps the boundary values", (fem["u"][0], fem["u"][-1]), (0.0, 0.0))

        # ------------------------------------------------------------------ PhD demos
        spectrum = op("random_matrix_spectrum", 200, 5, 7)
        gap = max(abs(row["simulated"] - row["semicircle"]) for row in spectrum["histogram"])
        check("eigenvalues follow the semicircle", gap < 0.08, True)
        check("percolation never happens at p = 0", op("percolation", 20, 0.0, 10, 1)["percolation_share"], 0.0)
        check("percolation always happens at p = 1", op("percolation", 20, 1.0, 10, 1)["percolation_share"], 1.0)
        big = op("percolation", 100, 0.5927, 200, 3)
        check("a big percolation run uses the process pool", big["processes"] >= 1, True)
        check("same seed gives the same answer", op("percolation", 30, 0.6, 30, 5), op("percolation", 30, 0.6, 30, 5))
        bars = op("persistent_homology_h0", [[0, 0], [1, 0], [5, 0]])
        check("persistence bars of three points on a line", bars["bars"], [[0, 1.0], [0, 4.0], [0, None]])
        check("two clusters by the biggest gap", bars["clusters_by_gap"], 2)
        raises("percolation rejects a probability above 1", op, "percolation", 10, 1.5, 10)

        # ------------------------------------------------------------------ bad input gives clear errors
        raises("a date that does not exist", op, "day_of_week", "2023-02-30")
        raises("a polygon with two sides", op, "tessellation_check", [2])
        raises("an unknown transformation", op, "transform_points", [[1, 2]], "melt")
        raises("reciprocity needs odd primes", op, "quadratic_reciprocity", 4, 7)
        raises("p-adic needs a prime", op, "p_adic", "3", 6)
        raises("a non-square matrix has no Jordan form", op, "jordan_form", [[1, 2, 3], [4, 5, 6]])

        # ------------------------------------------------------------------ the registry and the catalogue
        new_names = ["estimate", "day_of_week", "parametric_curve", "jordan_form", "kaplan_meier", "p_adic",
                     "percolation", "persistent_homology_h0", "finite_element_1d", "sylow_counts"]
        check("new operations are registered", all(n in _core.REGISTRY for n in new_names), True)
        check("every operation has a docstring and a summary",
              [n for n, e in _core.REGISTRY.items() if not (e["function"].__doc__ and e["summary"])], [])
        # only the toolbox.maths modules: assistant_5 also loads the chemistry package (its safety guardrail)
        check("every maths operation is subject math", {e["subject"] for e in _core.REGISTRY.values()
                                                       if e["function"].__module__.startswith("toolbox.maths")}, {"math"})
        check("registry has at least 537 operations", len(_core.REGISTRY) >= 537, True)
        check("research demos are PhD level", {_core.REGISTRY[n]["level"] for n in
                                               ("percolation", "random_matrix_spectrum", "persistent_homology_h0")}, {"phd"})
        check("level_key: masters is the advanced level", catalog.level_key("masters"), "advanced")
        check("level_key: class 7 is the middle stage", catalog.level_key("class 7"), "middle")
        check("level_key: uni is university", catalog.level_key("uni"), "university")
        raises("level_key refuses nonsense", catalog.level_key, "banana")
        phd_ops = {o["name"] for o in catalog.list_operations(level="phd")}
        check("listing the PhD level", phd_ops >= {"percolation", "persistent_homology_h0"}, True)
        masters_ops = {o["name"] for o in catalog.list_operations(level="masters")}
        check("listing by stage name 'masters'", {"p_adic", "kaplan_meier"} <= masters_ops, True)
        import toolbox.physics                              # noqa: F401  (registers the physics calculators)
        maths_names = {o["name"] for o in catalog.list_operations()}
        check("the maths list holds no other subject", {"ohms_law", "suvat"} & maths_names, set())
        check("the physics list holds physics", {"ohms_law", "suvat"} <= {o["name"] for o in
                                                                      catalog.list_operations(subject="physics")}, True)
        check("find elliptic curves", catalog.find_operations("elliptic curve")[0]["name"].startswith("elliptic_curve"), True)

        rows = catalog.syllabus()
        groups = sum(len(s["groups"]) for s in roadmap.subject("math")["stages"])
        check("one coverage row per roadmap maths group (+ ML rows)", len(rows) >= groups, True)
        coverage = catalog.coverage()
        counts = coverage["counts"]
        check("coverage counts add up", sum(counts.values()), len(coverage["topics"]))
        from toolbox.subjects import STAGES
        check("every coverage topic names a stage", all(t.get("stage") in STAGES for t in coverage["topics"]), True)
        check("most groups are computable", counts["full"] + counts["partial"] > counts["reference"], True)
        check("PhD groups are mostly reference", catalog.coverage("phd")["counts"]["reference"] >= 10, True)

        # ------------------------------------------------------------------ the /math command
        shown = a5.handle_command("/math coverage masters")
        check("/math coverage shows the stage name", "[masters]" in shown and "[advanced]" not in shown, True)
        check("/math list masters", a5.handle_command("/math list masters").startswith("📐 88 operation"), True)
        check("/math list class 4 is the primary stage", "Primary" in a5.handle_command("/math list class 4")
              or a5.handle_command("/math list class 4").startswith("📐 74 operation"), True)
        check("/math list still searches topics", "compound" in a5.handle_command("/math list interest"), True)
        check("/math labels the PhD level", "PhD (research demos)" in a5.handle_command("/math"), True)
        check("/math runs a new operation", "valuation: 2" in a5.handle_command("/math p_adic 12 2"), True)
        check("/math find finds Kaplan-Meier", "kaplan_meier" in a5.handle_command("/math find survival curve"), True)
        check("ROADMAP.md matches the registry", Path(PROJECT_ROOT, "ROADMAP.md").read_text(encoding="utf-8"),
              roadmap.roadmap_markdown())
    except Exception as error:                            # an unexpected crash counts as a failure
        import traceback
        traceback.print_exc()
        fails += 1
        print(f"FAIL unexpected error: {type(error).__name__}: {error}")
    finally:
        if TEMP:
            shutil.rmtree(TEMP, ignore_errors=True)

    print(f"FAILURES: {fails}")
    return fails


if __name__ == "__main__":
    sys.exit(1 if main() else 0)
