"""
toolbox/maths/game_theory.py

Game theory (advanced): strategic decision making between players.

    nash_equilibria       every Nash equilibrium (pure and mixed) of a two-player
                          game given by payoff tables (support enumeration, exact)
    zero_sum_game         minimax solution of a two-player zero-sum game: value,
                          optimal mixed strategies, saddle points
    dominated_strategies  iterated elimination of strictly dominated strategies
    shapley_value         fair division of a cooperative game's total value

Payoff tables: payoff_a[i][j] is the row player's payoff when the row player
plays strategy i and the column player plays j; payoff_b[i][j] is the column
player's payoff. Exact fractions are used ("1/2" text is accepted).

Every public function is registered with @operation. All functions return
JSON-friendly values and raise ToolboxError on bad input.
"""

import itertools
import math

from ..errors import ToolboxError
from ._core import brief, operation, sympy, sympy_number, time_limited


MAX_STRATEGIES = 8


def _table(values, name):
    """
    Check a payoff table and convert it to exact numbers.

    Inputs:
        values (list[list]): Rows of payoffs.
        name (str):          Name for error messages.

    Returns:
        list[list[sympy.Rational]]: The table.
    """
    if (not isinstance(values, (list, tuple)) or not values or
            not all(isinstance(r, (list, tuple)) for r in values)):
        raise ToolboxError(f"'{name}' must be a table (list of rows), e.g. [[3, 0], [5, 1]].")
    width = len(values[0])
    if width == 0 or any(len(r) != width for r in values):
        raise ToolboxError(f"Every row of '{name}' must have the same, non-zero length.")
    if len(values) > MAX_STRATEGIES or width > MAX_STRATEGIES:
        raise ToolboxError(f"Games are limited to {MAX_STRATEGIES} strategies per player.")
    table = [[sympy_number(v, f"{name}[{i}][{j}]") for j, v in enumerate(r)] for i, r in enumerate(values)]
    for row in table:
        for v in row:
            if not v.is_real:
                raise ToolboxError(f"'{name}' must contain real numbers.")
    return table


def _names(names, count, default):
    """
    Strategy names, or defaults like R1, R2 / C1, C2.

    Inputs:
        names (list | None): Given names.
        count (int):         Number of strategies.
        default (str):       Prefix for default names.

    Returns:
        list[str]: Names.
    """
    if names is None:
        return [f"{default}{i + 1}" for i in range(count)]
    if not isinstance(names, (list, tuple)) or len(names) != count:
        raise ToolboxError(f"Give exactly {count} strategy names.")
    return [str(n) for n in names]


def _games(payoff_a, payoff_b):
    """
    Read the two payoff tables (B = -A when only A is given: zero-sum).

    Inputs:
        payoff_a (list[list]):        Row player's payoffs.
        payoff_b (list[list] | None): Column player's payoffs.

    Returns:
        tuple[list, list]: (A, B)
    """
    A = _table(payoff_a, "payoff_a")
    if payoff_b is None:
        return A, [[-v for v in row] for row in A]
    B = _table(payoff_b, "payoff_b")
    if len(B) != len(A) or len(B[0]) != len(A[0]):
        raise ToolboxError("Both payoff tables must have the same shape.")
    return A, B


@operation("advanced", "Game theory", "nash_equilibria([[3, 0], [5, 1]], [[3, 5], [0, 1]])")
@time_limited(30)
def nash_equilibria(payoff_a, payoff_b=None, row_names=None, column_names=None):
    """
    Find the Nash equilibria of a two-player game: strategy pairs where
    neither player can gain by changing strategy alone. Pure equilibria are
    found by best responses; mixed ones by support enumeration (each player
    mixes so the other is indifferent between the strategies they use).

    Inputs:
        payoff_a (list[list]):        Row player's payoffs, e.g. prisoner's dilemma [[3, 0], [5, 1]].
        payoff_b (list[list] | None): Column player's payoffs. None = zero-sum (B = -A).
        row_names (list | None):      Names of the row player's strategies.
        column_names (list | None):   Names of the column player's strategies.

    Returns:
        dict: {"equilibria": [{"type": "pure"/"mixed", "row_strategy": {name: prob},
               "column_strategy": {...}, "row_payoff", "column_payoff"}], "count"}
    """
    sp = sympy()
    A, B = _games(payoff_a, payoff_b)
    m, n = len(A), len(A[0])
    rows, cols = _names(row_names, m, "R"), _names(column_names, n, "C")
    found = []

    def record(x, y):
        """
        Store an equilibrium (if new) together with both players' expected payoffs.

        Inputs:
            x (list): Row player's mixed strategy.
            y (list): Column player's mixed strategy.

        Returns:
            None.
        """
        key = (tuple(x), tuple(y))
        if key in {(tuple(a), tuple(b)) for a, b, _ in found}:
            return
        u = sp.simplify(sum(x[i] * A[i][j] * y[j] for i in range(m) for j in range(n)))
        v = sp.simplify(sum(x[i] * B[i][j] * y[j] for i in range(m) for j in range(n)))
        found.append((list(x), list(y), (u, v)))

    for k in range(1, min(m, n) + 1):
        for I in itertools.combinations(range(m), k):
            for J in itertools.combinations(range(n), k):
                ys = sp.symbols(f"y0:{k}")
                xs = sp.symbols(f"x0:{k}")
                u, v = sp.Symbol("u"), sp.Symbol("v")
                eq_y = [sum(A[i][J[t]] * ys[t] for t in range(k)) - u for i in I] + [sum(ys) - 1]
                eq_x = [sum(B[I[t]][j] * xs[t] for t in range(k)) - v for j in J] + [sum(xs) - 1]
                sol_y = sp.solve(eq_y, list(ys) + [u], dict=True)
                sol_x = sp.solve(eq_x, list(xs) + [v], dict=True)
                if len(sol_y) != 1 or len(sol_x) != 1:
                    continue
                yv = [sol_y[0].get(s) for s in ys]
                xv = [sol_x[0].get(s) for s in xs]
                if any(val is None or val.free_symbols or val < 0 for val in yv + xv):
                    continue
                y = [sp.Integer(0)] * n
                x = [sp.Integer(0)] * m
                for t in range(k):
                    y[J[t]], x[I[t]] = yv[t], xv[t]
                # no profitable deviation for either player
                row_values = [sum(A[i][j] * y[j] for j in range(n)) for i in range(m)]
                col_values = [sum(x[i] * B[i][j] for i in range(m)) for j in range(n)]
                if max(row_values) - row_values[I[0]] > 0 or max(col_values) - col_values[J[0]] > 0:
                    continue
                record(x, y)

    def as_strategy(probs, names):
        """
        Write a mixed strategy as {strategy name: probability}, leaving out zeros.

        Inputs:
            probs (list): Probabilities.
            names (list[str]): Strategy names.

        Returns:
            dict[str, str]: The strategy.
        """
        return {names[i]: str(p) for i, p in enumerate(probs) if p != 0}

    equilibria = [{"type": "pure" if all(p in (0, 1) for p in x + y) else "mixed",
                   "row_strategy": as_strategy(x, rows), "column_strategy": as_strategy(y, cols),
                   "row_payoff": brief(u), "column_payoff": brief(v)} for x, y, (u, v) in found]
    equilibria.sort(key=lambda e: e["type"] != "pure")
    result = {"equilibria": equilibria, "count": len(equilibria)}
    if not equilibria:
        result["note"] = ("No equilibrium was found by support enumeration; this can happen in degenerate games "
                          "(where equilibria form a continuum).")
    return result


@operation("advanced", "Game theory", "zero_sum_game([[3, -1], [-2, 4]])")
@time_limited(20)
def zero_sum_game(payoff, row_names=None, column_names=None):
    """
    Solve a two-player zero-sum game (the column player pays the row player
    payoff[i][j]). By von Neumann's minimax theorem both players have optimal
    mixed strategies and the game has a value V:
        row player guarantees at least V, column player concedes at most V.

    Inputs:
        payoff (list[list]):        Payoffs to the row player.
        row_names (list | None):    Row strategy names.
        column_names (list | None): Column strategy names.

    Returns:
        dict: {"value", "row_strategy", "column_strategy", "saddle_point": {...} | None,
               "maximin" (best pure guarantee for rows), "minimax"}
    """
    try:
        import numpy as np
        from scipy.optimize import linprog
    except ImportError:
        raise ToolboxError("This operation needs SciPy. Install it with: pip install scipy")
    sp = sympy()
    A = _table(payoff, "payoff")
    m, n = len(A), len(A[0])
    rows, cols = _names(row_names, m, "R"), _names(column_names, n, "C")
    maximin = max(min(r) for r in A)
    minimax = min(max(A[i][j] for i in range(m)) for j in range(n))
    saddle = None
    if maximin == minimax:
        for i in range(m):
            for j in range(n):
                if A[i][j] == min(A[i]) == max(A[k][j] for k in range(m)):
                    saddle = {"row": rows[i], "column": cols[j], "value": brief(A[i][j])}
                    break
            if saddle:
                break
    # LP for the row player: maximise v with Σ_i x_i A[i][j] >= v for all j, Σx = 1
    M = np.array([[float(v) for v in r] for r in A])
    c = np.zeros(m + 1)
    c[-1] = -1
    A_ub = np.hstack([-M.T, np.ones((n, 1))])
    res_row = linprog(c, A_ub=A_ub, b_ub=np.zeros(n), A_eq=[[1] * m + [0]], b_eq=[1],
                      bounds=[(0, None)] * m + [(None, None)], method="highs")
    c2 = np.zeros(n + 1)
    c2[-1] = 1
    A_ub2 = np.hstack([M, -np.ones((m, 1))])
    res_col = linprog(c2, A_ub=A_ub2, b_ub=np.zeros(m), A_eq=[[1] * n + [0]], b_eq=[1],
                      bounds=[(0, None)] * n + [(None, None)], method="highs")
    if res_row.status != 0 or res_col.status != 0:
        raise ToolboxError("The game could not be solved.")

    def exact(values):
        """
        Turn solver decimals into exact fractions where possible.

        Inputs:
            values (list[float]): Probabilities from the LP solver.

        Returns:
            list[sympy.Rational]: Exact values.
        """
        return [sp.nsimplify(round(float(v), 10), rational=True, tolerance=1e-9) for v in values]

    x, y = exact(res_row.x[:m]), exact(res_col.x[:n])
    value = sp.nsimplify(sum(x[i] * A[i][j] * y[j] for i in range(m) for j in range(n)))
    return {"value": brief(value),
            "row_strategy": {rows[i]: str(p) for i, p in enumerate(x) if p != 0},
            "column_strategy": {cols[j]: str(p) for j, p in enumerate(y) if p != 0},
            "saddle_point": saddle, "maximin": brief(maximin), "minimax": brief(minimax),
            "fair_game": value == 0,
            "note": ("Saddle point: both players should play a pure strategy." if saddle else
                     "No saddle point: the players should randomise with the probabilities shown.")}


@operation("advanced", "Game theory", "dominated_strategies([[3, 0], [5, 1]], [[3, 5], [0, 1]])")
def dominated_strategies(payoff_a, payoff_b=None, row_names=None, column_names=None):
    """
    Iterated elimination of strictly dominated strategies: repeatedly remove
    any strategy that is always worse than another strategy of the same
    player, whatever the opponent does.

    Inputs:
        payoff_a (list[list]):        Row player's payoffs.
        payoff_b (list[list] | None): Column player's payoffs (None = zero-sum).
        row_names (list | None):      Row strategy names.
        column_names (list | None):   Column strategy names.

    Returns:
        dict: {"steps": ["R1 is dominated by R2 (row player)", ...],
               "remaining_rows", "remaining_columns", "solved_by_dominance": bool}
    """
    A, B = _games(payoff_a, payoff_b)
    rows = list(range(len(A)))
    cols = list(range(len(A[0])))
    rn, cn = _names(row_names, len(A), "R"), _names(column_names, len(A[0]), "C")
    steps, changed = [], True
    while changed:
        changed = False
        for r in rows:
            other = next((s for s in rows if s != r and all(A[s][c] > A[r][c] for c in cols)), None)
            if other is not None:
                rows.remove(r)
                steps.append(f"{rn[r]} is strictly dominated by {rn[other]} (row player) - removed")
                changed = True
                break
        for c in cols:
            other = next((d for d in cols if d != c and all(B[r][d] > B[r][c] for r in rows)), None)
            if other is not None:
                cols.remove(c)
                steps.append(f"{cn[c]} is strictly dominated by {cn[other]} (column player) - removed")
                changed = True
                break
    result = {"steps": steps, "remaining_rows": [rn[r] for r in rows], "remaining_columns": [cn[c] for c in cols],
              "solved_by_dominance": len(rows) == 1 and len(cols) == 1}
    if result["solved_by_dominance"]:
        result["outcome"] = {"row": rn[rows[0]], "column": cn[cols[0]],
                             "payoffs": [str(A[rows[0]][cols[0]]), str(B[rows[0]][cols[0]])]}
    return result


@operation("advanced", "Game theory", "shapley_value(['A', 'B', 'C'], {'A': 10, 'B': 20, 'C': 30, 'A,B': 40, 'A,C': 50, 'B,C': 60, 'A,B,C': 90})")
def shapley_value(players, coalition_values):
    """
    Shapley value of a cooperative game: each player's average marginal
    contribution over every order in which the players could join.

    Inputs:
        players (list[str]):     Player names (2 to 8).
        coalition_values (dict): Value of each coalition, keyed by comma-separated
                                 names, e.g. {"A": 10, "A,B": 40, "A,B,C": 90}.
                                 Missing coalitions are worth 0.

    Returns:
        dict: {"shapley_values": {"A": "...", ...}, "grand_coalition_value", "efficient": bool}
    """
    sp = sympy()
    if not isinstance(players, (list, tuple)) or not 2 <= len(players) <= 8:
        raise ToolboxError("'players' must be a list of 2 to 8 names.")
    names = [str(p).strip() for p in players]
    if len(set(names)) != len(names):
        raise ToolboxError("Player names must be different.")
    if not isinstance(coalition_values, dict):
        raise ToolboxError("'coalition_values' must be a dict such as {'A': 10, 'A,B': 40}.")
    worth = {frozenset(): sp.Integer(0)}
    for key, value in coalition_values.items():
        members = frozenset(p.strip() for p in str(key).split(",") if p.strip())
        unknown = members - set(names)
        if unknown:
            raise ToolboxError(f"Unknown player(s) in coalition '{key}': {', '.join(sorted(unknown))}.")
        worth[members] = sympy_number(value, f"value of {key}")
    v = lambda s: worth.get(frozenset(s), sp.Integer(0))
    n = len(names)
    shapley = {}
    for p in names:
        others = [q for q in names if q != p]
        total = sp.Integer(0)
        for size in range(n):
            weight = sp.Rational(math.factorial(size) * math.factorial(n - size - 1), math.factorial(n))
            for group in itertools.combinations(others, size):
                total += weight * (v(set(group) | {p}) - v(group))
        shapley[p] = sp.simplify(total)
    grand = v(names)
    return {"shapley_values": {p: brief(val) for p, val in shapley.items()}, "grand_coalition_value": brief(grand),
            "efficient": sp.simplify(sum(shapley.values()) - grand) == 0}
