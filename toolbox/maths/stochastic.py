"""
toolbox/maths/stochastic.py

Stochastic processes and stochastic calculus (advanced): random quantities
that evolve over time.

    Markov chains    markov_chain (n-step probabilities, stationary distribution,
                     classification of states), absorbing_markov_chain
                     (expected time to absorption, absorption probabilities)
    Random walks     random_walk, gamblers_ruin
    Continuous time  poisson_process, brownian_motion, geometric_brownian_motion
    Calculus         ito_lemma (symbolic Itô differential), black_scholes (option
                     price and Greeks)
    Queues           queue_mm1 (M/M/1 queue performance)

Simulations accept a "seed" so results can be repeated.

Every public function is registered with @operation. All functions return
JSON-friendly values and raise ToolboxError on bad input.
"""

import math
import random

from ..errors import ToolboxError
from ._core import (brief, clean, integer, number, operation, parse_expression, positive, pretty, symbol, sympy,
                    sympy_number, time_limited)
from .linear_algebra import matrix_result, to_matrix


MAX_STEPS = 100_000
MAX_PATH_POINTS = 1000


def _normal_cdf(z):
    """
    Standard normal cumulative probability P(Z ≤ z).

    Inputs:
        z (float): The value.

    Returns:
        float: The probability.
    """
    return 0.5 * (1 + math.erf(z / math.sqrt(2)))


def _rng(seed):
    """
    Random generator, repeatable when a seed is given.

    Inputs:
        seed (int | None): The seed.

    Returns:
        random.Random: The generator.
    """
    if seed is not None:
        integer(seed, "seed")
    return random.Random(seed)


def _thin(path):
    """
    Keep at most MAX_PATH_POINTS evenly spaced points of a long path.

    Inputs:
        path (list): The full path.

    Returns:
        list: The shortened path (first and last points kept).
    """
    if len(path) <= MAX_PATH_POINTS:
        return path
    step = (len(path) - 1) / (MAX_PATH_POINTS - 1)
    return [path[round(i * step)] for i in range(MAX_PATH_POINTS)]


# ---------------------------------------------------------------------------
# Markov chains
# ---------------------------------------------------------------------------

def _transition(matrix):
    """
    Check a transition matrix: square, entries in [0, 1], rows summing to 1.

    Inputs:
        matrix (list[list]): The rows.

    Returns:
        sympy.Matrix: The exact matrix.
    """
    P = to_matrix(matrix, "transition_matrix")
    if P.rows != P.cols:
        raise ToolboxError("The transition matrix must be square.")
    for i in range(P.rows):
        if any(v < 0 or v > 1 for v in P.row(i)):
            raise ToolboxError(f"Row {i + 1} has a probability outside [0, 1].")
        if sum(P.row(i)) != 1:
            raise ToolboxError(f"Row {i + 1} sums to {sum(P.row(i))}, not 1.")
    return P


def _state_names(states, size):
    """
    Names for the states (default S1, S2, ...).

    Inputs:
        states (list | None): Given names.
        size (int):           Number of states.

    Returns:
        list[str]: Names.
    """
    if states is None:
        return [f"S{i + 1}" for i in range(size)]
    if not isinstance(states, (list, tuple)) or len(states) != size or len(set(map(str, states))) != size:
        raise ToolboxError(f"'states' must be {size} different names.")
    return [str(s) for s in states]


def _classes(P):
    """
    Communicating classes of a chain, each marked closed (recurrent) or not.

    Inputs:
        P (sympy.Matrix): Transition matrix.

    Returns:
        list[tuple[list[int], bool]]: (states in the class, is_closed)
    """
    n = P.rows
    reach = [[P[i, j] != 0 or i == j for j in range(n)] for i in range(n)]
    for k in range(n):               # Warshall transitive closure
        for i in range(n):
            if reach[i][k]:
                for j in range(n):
                    if reach[k][j]:
                        reach[i][j] = True
    seen, classes = set(), []
    for i in range(n):
        if i in seen:
            continue
        members = [j for j in range(n) if reach[i][j] and reach[j][i]]
        seen.update(members)
        closed = all(not reach[m][j] or j in members for m in members for j in range(n))
        classes.append((members, closed))
    return classes


def _period(P, members):
    """
    Period of a communicating class: gcd of the lengths of all return paths.

    Inputs:
        P (sympy.Matrix): Transition matrix.
        members (list[int]): States in the class.

    Returns:
        int: The period (1 = aperiodic).
    """
    start = members[0]
    level = {start: 0}
    queue, g = [start], 0
    while queue:
        u = queue.pop(0)
        for v in members:
            if P[u, v] != 0:
                if v not in level:
                    level[v] = level[u] + 1
                    queue.append(v)
                else:
                    g = math.gcd(g, level[u] + 1 - level[v])
    return g or 1


@operation("advanced", "Stochastic processes: Markov chains",
           "markov_chain([[0.9, 0.1], [0.5, 0.5]], initial=[1, 0], steps=3)")
@time_limited(20)
def markov_chain(transition_matrix, initial=None, steps=1, states=None):
    """
    Analyse a discrete-time Markov chain.

    Inputs:
        transition_matrix (list[list]): P[i][j] = probability of moving from
                                        state i to state j (rows sum to 1).
        initial (list | None):          Starting distribution (sums to 1). Default:
                                        start in the first state.
        steps (int):                    Number of steps n for P^n and the
                                        distribution after n steps (0 to 1000).
        states (list[str] | None):      State names.

    Returns:
        dict: {"n_step_matrix", "distribution_after_n_steps", "stationary_distribution",
               "classes": [{"states", "type": "recurrent"/"transient", "period"}],
               "irreducible", "absorbing_states", "ergodic"}
    """
    sp = sympy()
    P = _transition(transition_matrix)
    n = P.rows
    names = _state_names(states, n)
    integer(steps, "steps", 0, 1000)
    if initial is None:
        start = sp.Matrix([[1] + [0] * (n - 1)])
    else:
        if not isinstance(initial, (list, tuple)) or len(initial) != n:
            raise ToolboxError(f"'initial' must list {n} probabilities.")
        start = sp.Matrix([[sympy_number(v, "initial") for v in initial]])
        if sum(start) != 1 or any(v < 0 for v in start):
            raise ToolboxError("'initial' must be probabilities adding up to 1.")
    Pn = P ** steps
    after = start * Pn

    # stationary distribution: π P = π, Σπ = 1
    pis = sp.symbols(f"p0:{n}")
    equations = [sum(pis[i] * P[i, j] for i in range(n)) - pis[j] for j in range(n)] + [sum(pis) - 1]
    solution = sp.solve(equations, pis, dict=True)
    stationary, unique = None, False
    if solution:
        values = [sp.simplify(solution[0].get(p, p)) for p in pis]
        unique = not any(v.free_symbols for v in values)
        if unique:
            stationary = {names[i]: brief(values[i]) for i in range(n)}

    classes = _classes(P)
    described = [{"states": [names[m] for m in members], "type": "recurrent" if closed else "transient",
                  "period": _period(P, members)} for members, closed in classes]
    irreducible = len(classes) == 1
    aperiodic = all(c["period"] == 1 for c in described)
    return {
        "states": names,
        "steps": steps,
        "n_step_matrix": matrix_result(Pn),
        "distribution_after_n_steps": {names[i]: brief(sp.simplify(after[i])) for i in range(n)},
        "stationary_distribution": stationary,
        "stationary_is_unique": unique,
        "classes": described,
        "absorbing_states": [names[i] for i in range(n) if P[i, i] == 1],
        "irreducible": irreducible,
        "ergodic": irreducible and aperiodic,
        "note": ("Irreducible and aperiodic: the distribution tends to the stationary one from any start."
                 if irreducible and aperiodic else
                 "Not ergodic: the long-run behaviour depends on the starting state or oscillates."),
    }


@operation("advanced", "Stochastic processes: Markov chains",
           "absorbing_markov_chain([[1, 0, 0, 0], [0.5, 0, 0.5, 0], [0, 0.5, 0, 0.5], [0, 0, 0, 1]])")
@time_limited(20)
def absorbing_markov_chain(transition_matrix, states=None):
    """
    Absorbing Markov chain analysis. With transient states T and absorbing
    states A, write P = [[Q, R], [0, I]]. Then the fundamental matrix
    N = (I - Q)⁻¹ gives the expected visits, t = N·1 the expected number of
    steps before absorption, and B = N·R the absorption probabilities.

    Inputs:
        transition_matrix (list[list]): The chain (at least one absorbing state,
                                        reachable from every state).
        states (list[str] | None):      State names.

    Returns:
        dict: {"transient_states", "absorbing_states", "fundamental_matrix",
               "expected_steps_to_absorption": {state: value},
               "absorption_probabilities": {state: {absorbing state: value}}}
    """
    sp = sympy()
    P = _transition(transition_matrix)
    names = _state_names(states, P.rows)
    absorbing = [i for i in range(P.rows) if P[i, i] == 1]
    transient = [i for i in range(P.rows) if i not in absorbing]
    if not absorbing:
        raise ToolboxError("There is no absorbing state (a state with P[i][i] = 1).")
    if not transient:
        raise ToolboxError("Every state is absorbing; there is nothing to analyse.")
    Q = P.extract(transient, transient)
    R = P.extract(transient, absorbing)
    I = sp.eye(len(transient))
    if (I - Q).det() == 0:
        raise ToolboxError("Some transient states can never reach an absorbing state, so absorption is not certain.")
    N = (I - Q).inv()
    t = N * sp.ones(len(transient), 1)
    B = N * R
    return {
        "transient_states": [names[i] for i in transient],
        "absorbing_states": [names[i] for i in absorbing],
        "fundamental_matrix": matrix_result(N),
        "expected_steps_to_absorption": {names[s]: brief(sp.simplify(t[k])) for k, s in enumerate(transient)},
        "absorption_probabilities": {names[s]: {names[a]: brief(sp.simplify(B[k, j])) for j, a in enumerate(absorbing)}
                                     for k, s in enumerate(transient)},
    }


# ---------------------------------------------------------------------------
# Random walks
# ---------------------------------------------------------------------------

@operation("advanced", "Stochastic processes: random walks", "random_walk(10, p=0.5, position=2, seed=1)")
def random_walk(steps, p=0.5, position=None, seed=None):
    """
    Simple random walk on the integers: each step +1 with probability p,
    -1 with probability 1 - p, starting at 0.

    Inputs:
        steps (int):            Number of steps n (1 to 100 000).
        p (float):              Probability of a +1 step. Default 0.5.
        position (int | None):  If given, the probability of being exactly there after n steps.
        seed (int | None):      Seed for the simulated sample path.

    Returns:
        dict: {"expected_position": n(2p-1), "variance": 4np(1-p),
               "probability_at_position": ..., "probability_back_at_0": ...,
               "sample_path": [0, 1, 0, ...]}
    """
    integer(steps, "steps", 1, MAX_STEPS)
    number(p, "p")
    if not 0 <= p <= 1:
        raise ToolboxError("'p' must be between 0 and 1.")
    q = 1 - p

    def chance(k):
        """
        Probability of being at position k after n steps (needs (n + k)/2 up-steps: binomial).

        Inputs:
            k (int): The position.

        Returns:
            float: The probability.
        """
        if (steps + k) % 2 or abs(k) > steps:
            return 0.0
        ups = (steps + k) // 2
        downs = steps - ups
        if p == 0:
            return 1.0 if ups == 0 else 0.0
        if q == 0:
            return 1.0 if downs == 0 else 0.0
        log_c = math.lgamma(steps + 1) - math.lgamma(ups + 1) - math.lgamma(downs + 1)
        return math.exp(log_c + ups * math.log(p) + downs * math.log(q))

    rng = _rng(seed)
    path, x = [0], 0
    for _ in range(steps):
        x += 1 if rng.random() < p else -1
        path.append(x)
    result = {"steps": steps, "p": p, "expected_position": clean(steps * (2 * p - 1)),
              "variance": clean(4 * steps * p * q), "standard_deviation": clean(math.sqrt(4 * steps * p * q)),
              "probability_back_at_0": clean(chance(0)),
              "sample_path": _thin(path), "sample_final_position": x,
              "note": "In 1D (and 2D) a symmetric walk returns to 0 with probability 1 (recurrent)."}
    if position is not None:
        integer(position, "position")
        result["probability_at_position"] = clean(chance(position))
    return result


@operation("advanced", "Stochastic processes: random walks", "gamblers_ruin(start=10, target=20, p=0.49)")
def gamblers_ruin(start, target, p=0.5):
    """
    Gambler's ruin: start with i units, win 1 with probability p or lose 1,
    stop at 0 (ruin) or at the target N.

        P(reach N) = (1 - (q/p)^i) / (1 - (q/p)^N)   (p ≠ q),   i/N   (p = q)
        Expected duration = i(N - i) (p = q), or i/(q-p) - (N/(q-p))·P(reach N).

    Inputs:
        start (int):  Starting amount i (0 ≤ i ≤ N).
        target (int): Target N (1 to 10^6).
        p (float):    Probability of winning each round.

    Returns:
        dict: {"probability_of_reaching_target", "probability_of_ruin", "expected_number_of_rounds"}
    """
    integer(target, "target", 1, 10 ** 6)
    integer(start, "start", 0, target)
    number(p, "p")
    if not 0 < p < 1:
        raise ToolboxError("'p' must be strictly between 0 and 1.")
    q = 1 - p
    if abs(p - q) < 1e-15:
        win = start / target
        duration = start * (target - start)
    else:
        r = q / p
        # work with logs to avoid overflow for big targets
        if r > 1:
            win = math.exp((start - target) * math.log(r)) * (1 - r ** -start) / (1 - r ** -target) \
                if start else 0.0
        else:
            win = (1 - r ** start) / (1 - r ** target)
        duration = start / (q - p) - target / (q - p) * win
    return {"start": start, "target": target, "p": p, "probability_of_reaching_target": clean(win),
            "probability_of_ruin": clean(1 - win), "expected_number_of_rounds": clean(duration)}


# ---------------------------------------------------------------------------
# Continuous-time processes
# ---------------------------------------------------------------------------

@operation("advanced", "Stochastic processes: Poisson process", "poisson_process(rate=3, time=2, k=4)")
def poisson_process(rate, time, k=None, wait=None, seed=None):
    """
    Poisson process with rate λ: N(t) ~ Poisson(λt) events by time t, and
    exponential(λ) gaps between events.

    Inputs:
        rate (float):        λ, events per unit time (> 0).
        time (float):        t (> 0).
        k (int | None):      If given, P(N(t) = k) and P(N(t) ≤ k).
        wait (float | None): If given, P(the next event takes longer than wait) = e^(-λ·wait).
        seed (int | None):   Seed for a simulated list of event times in [0, t].

    Returns:
        dict: {"expected_events", "variance", "probability_of_k", "probability_at_most_k",
               "probability_no_event", "mean_gap", "sample_event_times"}
    """
    positive(rate, "rate")
    positive(time, "time")
    mean = rate * time
    if mean > 1e6:
        raise ToolboxError("λt is too large (limit 1 000 000).")
    rng = _rng(seed)
    events, t = [], rng.expovariate(rate)
    while t <= time and len(events) < MAX_PATH_POINTS:
        events.append(round(t, 6))
        t += rng.expovariate(rate)
    result = {"rate": rate, "time": time, "expected_events": clean(mean), "variance": clean(mean),
              "probability_no_event": clean(math.exp(-mean)), "mean_gap": clean(1 / rate),
              "sample_event_times": events}
    if k is not None:
        integer(k, "k", 0, 10 ** 6)
        pmf = lambda j: math.exp(-mean + j * math.log(mean) - math.lgamma(j + 1)) if mean > 0 else float(j == 0)
        result["probability_of_k"] = clean(pmf(k))
        result["probability_at_most_k"] = clean(min(1.0, sum(pmf(j) for j in range(k + 1))))
    if wait is not None:
        positive(wait, "wait", allow_zero=True)
        result["probability_wait_longer"] = clean(math.exp(-rate * wait))
    return result


@operation("advanced", "Stochastic processes: Brownian motion", "brownian_motion(time=4, level=2)")
def brownian_motion(time, drift=0, volatility=1, start=0, level=None, steps=200, seed=None):
    """
    Brownian motion X(t) = start + drift·t + volatility·W(t), where W is a
    standard Wiener process: X(t) ~ Normal(start + drift·t, volatility²·t).

    Inputs:
        time (float):         t (> 0).
        drift (float):        μ. Default 0.
        volatility (float):   σ (> 0). Default 1.
        start (float):        X(0). Default 0.
        level (float | None): If given, P(X(t) > level), and for zero drift the
                              reflection principle P(max over [0, t] ≥ level) = 2·P(X(t) ≥ level).
        steps (int):          Points in the simulated path (1 to 100 000).
        seed (int | None):    Seed for the simulated path.

    Returns:
        dict: {"mean", "variance", "standard_deviation", "probability_above_level",
               "probability_max_reaches_level", "sample_path": [[t, x], ...]}
    """
    positive(time, "time")
    number(drift, "drift")
    positive(volatility, "volatility")
    number(start, "start")
    integer(steps, "steps", 1, MAX_STEPS)
    mean, var = start + drift * time, volatility ** 2 * time
    sd = math.sqrt(var)
    rng = _rng(seed)
    dt = time / steps
    path, x = [[0.0, start]], start
    for i in range(1, steps + 1):
        x += drift * dt + volatility * math.sqrt(dt) * rng.gauss(0, 1)
        path.append([round(i * dt, 6), round(x, 6)])
    result = {"time": time, "mean": clean(mean), "variance": clean(var), "standard_deviation": clean(sd),
              "sample_path": _thin(path)}
    if level is not None:
        number(level, "level")
        above = 1 - _normal_cdf((level - mean) / sd)
        result["probability_above_level"] = clean(above)
        if drift == 0 and level >= start:
            result["probability_max_reaches_level"] = clean(min(1.0, 2 * above))
    return result


@operation("advanced", "Stochastic processes: Brownian motion",
           "geometric_brownian_motion(100, 0.05, 0.2, 1, level=120)")
def geometric_brownian_motion(s0, mu, sigma, time, level=None, steps=200, seed=None):
    """
    Geometric Brownian motion dS = μS dt + σS dW (the standard stock-price
    model). Solution: S(t) = S0·exp((μ - σ²/2)t + σW(t)), which is log-normal.

    Inputs:
        s0 (float):           Starting value (> 0).
        mu (float):           Drift μ per unit time.
        sigma (float):        Volatility σ (> 0).
        time (float):         t (> 0).
        level (float | None): If given, P(S(t) > level).
        steps (int):          Points in the simulated path.
        seed (int | None):    Seed for the simulated path.

    Returns:
        dict: {"expected_value": S0 e^(μt), "variance", "median", "log_mean", "log_sd",
               "probability_above_level", "95%_range", "sample_path"}
    """
    positive(s0, "s0")
    number(mu, "mu")
    positive(sigma, "sigma")
    positive(time, "time")
    integer(steps, "steps", 1, MAX_STEPS)
    m = math.log(s0) + (mu - sigma ** 2 / 2) * time
    s = sigma * math.sqrt(time)
    expected = s0 * math.exp(mu * time)
    variance = s0 ** 2 * math.exp(2 * mu * time) * (math.exp(sigma ** 2 * time) - 1)
    rng = _rng(seed)
    dt = time / steps
    path, x = [[0.0, s0]], s0
    for i in range(1, steps + 1):
        x *= math.exp((mu - sigma ** 2 / 2) * dt + sigma * math.sqrt(dt) * rng.gauss(0, 1))
        path.append([round(i * dt, 6), round(x, 6)])
    result = {"solution": "S(t) = S0·exp((μ - σ²/2)t + σW(t))", "expected_value": clean(expected),
              "variance": clean(variance), "median": clean(math.exp(m)), "log_mean": clean(m), "log_sd": clean(s),
              "95%_range": [clean(math.exp(m - 1.959963984540054 * s)), clean(math.exp(m + 1.959963984540054 * s))],
              "sample_path": _thin(path)}
    if level is not None:
        positive(level, "level")
        result["probability_above_level"] = clean(1 - _normal_cdf((math.log(level) - m) / s))
    return result


# ---------------------------------------------------------------------------
# Stochastic calculus
# ---------------------------------------------------------------------------

@operation("advanced", "Stochastic calculus", "ito_lemma('x^2', drift='mu*x', diffusion='sigma*x')")
@time_limited(15)
def ito_lemma(function, drift, diffusion, variable="x", time="t"):
    """
    Itô's lemma. If dX = a(t, X) dt + b(t, X) dW and Y = f(t, X), then
        dY = (∂f/∂t + a·∂f/∂x + ½·b²·∂²f/∂x²) dt + b·∂f/∂x dW.

    Inputs:
        function (str):  f(t, x), e.g. "x^2", "log(x)", "exp(t)*x".
        drift (str):     a(t, x), e.g. "mu*x".
        diffusion (str): b(t, x), e.g. "sigma*x".
        variable (str):  Name of the process variable. Default "x".
        time (str):      Name of time. Default "t".

    Returns:
        dict: {"dY": "(...) dt + (...) dW", "dt_coefficient", "dW_coefficient",
               "partial_derivatives": {"f_t", "f_x", "f_xx"}}
    """
    sp = sympy()
    x, t = symbol(variable), symbol(time)
    f, a, b = parse_expression(function), parse_expression(drift), parse_expression(diffusion)
    ft, fx, fxx = sp.diff(f, t), sp.diff(f, x), sp.diff(f, x, 2)
    dt_part = sp.simplify(ft + a * fx + sp.Rational(1, 2) * b ** 2 * fxx)
    dw_part = sp.simplify(b * fx)
    return {"process": f"d{x.name} = ({pretty(a)}) dt + ({pretty(b)}) dW",
            "Y": pretty(f),
            "partial_derivatives": {"f_t": pretty(ft), "f_x": pretty(fx), "f_xx": pretty(fxx)},
            "dt_coefficient": pretty(dt_part), "dW_coefficient": pretty(dw_part),
            "dY": f"dY = ({pretty(dt_part)}) dt + ({pretty(dw_part)}) dW",
            "latex": f"dY = \\left({sp.latex(dt_part)}\\right) dt + \\left({sp.latex(dw_part)}\\right) dW"}


@operation("advanced", "Stochastic calculus", "black_scholes(100, 105, 1, 0.05, 0.2, 'call')")
def black_scholes(spot, strike, time, rate, volatility, option="call", dividend_yield=0):
    """
    Black-Scholes price of a European option, with the Greeks.

        d1 = (ln(S/K) + (r - q + σ²/2)T) / (σ√T),  d2 = d1 - σ√T
        call = S e^(-qT) N(d1) - K e^(-rT) N(d2)
        put  = K e^(-rT) N(-d2) - S e^(-qT) N(-d1)

    Inputs:
        spot (float):           Current price S (> 0).
        strike (float):         Strike K (> 0).
        time (float):           Years to expiry T (> 0).
        rate (float):           Risk-free rate r (e.g. 0.05).
        volatility (float):     σ (> 0, e.g. 0.2).
        option (str):           "call" or "put".
        dividend_yield (float): q. Default 0.

    Returns:
        dict: {"price", "d1", "d2", "delta", "gamma", "vega" (per 1.00 of σ),
               "theta" (per year), "rho" (per 1.00 of r), "put_call_parity_check"}
    """
    for value, name in ((spot, "spot"), (strike, "strike"), (time, "time"), (volatility, "volatility")):
        positive(value, name)
    number(rate, "rate")
    number(dividend_yield, "dividend_yield")
    option = str(option).lower()
    if option not in ("call", "put"):
        raise ToolboxError("'option' must be 'call' or 'put'.")
    S, K, T, r, s, q = spot, strike, time, rate, volatility, dividend_yield
    d1 = (math.log(S / K) + (r - q + s * s / 2) * T) / (s * math.sqrt(T))
    d2 = d1 - s * math.sqrt(T)
    pdf = math.exp(-d1 * d1 / 2) / math.sqrt(2 * math.pi)
    dq, dr = math.exp(-q * T), math.exp(-r * T)
    call = S * dq * _normal_cdf(d1) - K * dr * _normal_cdf(d2)
    put = K * dr * _normal_cdf(-d2) - S * dq * _normal_cdf(-d1)
    gamma = dq * pdf / (S * s * math.sqrt(T))
    vega = S * dq * pdf * math.sqrt(T)
    if option == "call":
        price, delta = call, dq * _normal_cdf(d1)
        theta = -S * dq * pdf * s / (2 * math.sqrt(T)) - r * K * dr * _normal_cdf(d2) + q * S * dq * _normal_cdf(d1)
        rho = K * T * dr * _normal_cdf(d2)
    else:
        price, delta = put, -dq * _normal_cdf(-d1)
        theta = -S * dq * pdf * s / (2 * math.sqrt(T)) + r * K * dr * _normal_cdf(-d2) - q * S * dq * _normal_cdf(-d1)
        rho = -K * T * dr * _normal_cdf(-d2)
    return {"option": option, "price": round(price, 6), "d1": round(d1, 6), "d2": round(d2, 6),
            "delta": round(delta, 6), "gamma": round(gamma, 6), "vega": round(vega, 6),
            "theta": round(theta, 6), "rho": round(rho, 6),
            "put_call_parity_check": round(call - put - (S * dq - K * dr), 10) == 0}


# ---------------------------------------------------------------------------
# Queueing
# ---------------------------------------------------------------------------

@operation("advanced", "Operations research: queueing", "queue_mm1(arrival_rate=4, service_rate=5)")
def queue_mm1(arrival_rate, service_rate):
    """
    M/M/1 queue (Poisson arrivals at rate λ, one server with exponential
    service at rate μ). Needs ρ = λ/μ < 1 to be stable.

    Inputs:
        arrival_rate (float): λ (> 0).
        service_rate (float): μ (> λ).

    Returns:
        dict: {"utilisation", "average_in_system" L, "average_in_queue" Lq,
               "average_time_in_system" W, "average_wait_in_queue" Wq,
               "probability_empty"}
    """
    lam, mu = positive(arrival_rate, "arrival_rate"), positive(service_rate, "service_rate")
    if lam >= mu:
        raise ToolboxError("The queue is unstable: the arrival rate must be smaller than the service rate.")
    rho = lam / mu
    return {"utilisation": clean(rho), "probability_empty": clean(1 - rho),
            "average_in_system": clean(rho / (1 - rho)), "average_in_queue": clean(rho ** 2 / (1 - rho)),
            "average_time_in_system": clean(1 / (mu - lam)), "average_wait_in_queue": clean(rho / (mu - lam)),
            "note": "Little's law: L = λW."}
