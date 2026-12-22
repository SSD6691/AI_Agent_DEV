"""
toolbox/physics/university_quantum.py

University core physics of the small and the many (the "Quantum mechanics", "Thermal and statistical physics",
"Atomic and molecular physics", "Solid state" and "Nuclear and particle physics" groups of the study
roadmap's university stage).

Quantum mechanics:   particle_in_box, quantum_harmonic_oscillator, hydrogen_levels, wavefunction_statistics,
                     schrodinger_1d, finite_square_well, barrier_tunnelling, spin_half_measurement,
                     clebsch_gordan, first_order_perturbation
Statistical physics: partition_function, quantum_occupation, fermi_gas, planck_radiation, heat_capacity_models,
                     maxwell_speed_probability, bec_temperature
Atomic / molecular:  zeeman_effect, hydrogen_fine_structure, rotational_spectrum, vibrational_levels
Solid state:         bragg_diffraction, crystal_lattice, reciprocal_lattice, tight_binding_1d,
                     semiconductor_carriers, hall_effect, drude_model
Nuclear:             semi_empirical_mass, decay_chain, cyclotron

wavefunction_statistics, schrodinger_1d and first_order_perturbation work in natural units (ħ = m = 1 unless you
say otherwise) and read formulas with the maths library's safe parser.
"""

import math
from fractions import Fraction

from ..errors import ToolboxError
from ..maths._core import parse_expression, sympy_number
from ._base import integer, number, number_list, physics_operation, pick, positive, sympy, text, tidy, vector
from .constants import value


def _ev():
    """
    One electronvolt in joules.

    Inputs:
        None.

    Returns:
        float: 1.602176634e-19.
    """
    return value("e")


def _half(value_, name):
    """
    Read an angular-momentum quantum number (whole or half-integer: 1, 0.5, "3/2").

    Inputs:
        value_ (int | float | str): The number.
        name (str):                 Name used in error messages.

    Returns:
        Fraction: The value.

    Raises:
        ToolboxError: If it is not a multiple of 1/2.
    """
    try:
        f = Fraction(str(value_)) if isinstance(value_, str) else Fraction(value_).limit_denominator(2)
    except (ValueError, TypeError, ZeroDivisionError):
        raise ToolboxError(f"'{name}' must be a whole or half-integer, got {value_!r}.")
    if (2 * f).denominator != 1:
        raise ToolboxError(f"'{name}' must be a whole or half-integer, got {value_!r}.")
    return f


def _function(expression, variable="x"):
    """
    Turn a formula of one variable into a fast NumPy function (complex allowed) and its SymPy form.

    Inputs:
        expression (str): For example "exp(-x**2/2)" or "x**2/2".
        variable (str):   The variable's name.

    Returns:
        tuple: (numpy function, sympy expression, sympy symbol).

    Raises:
        ToolboxError: If the formula has other unknowns.
    """
    sp = sympy()
    expr = parse_expression(text(expression, "formula"))
    lookup = {s.name: s for s in expr.free_symbols}
    x = lookup.get(variable, sp.Symbol(variable))
    extra = [s.name for s in expr.free_symbols if s != x]
    if extra:
        raise ToolboxError(f"The formula may only use {variable}; replace {', '.join(extra)} with numbers.")
    return sp.lambdify(x, expr, "numpy"), expr, x


def _bounds(start, end):
    """
    Read integration limits; "-inf" / "inf" (or -oo / oo) are allowed.

    Inputs:
        start, end (float | str): The limits.

    Returns:
        tuple[float, float]: The limits.
    """
    def one(v, name):
        """
        Read one limit.

        Inputs:
            v (float | str): The limit.
            name (str):      Name used in error messages.

        Returns:
            float: The limit.
        """
        if isinstance(v, str) and v.strip().lower().lstrip("+-") in ("inf", "oo", "infinity", "∞"):
            return -math.inf if v.strip().startswith("-") else math.inf
        return float(number(v, name))
    a, b = one(start, "start"), one(end, "end")
    if not a < b:
        raise ToolboxError("'start' must be less than 'end'.")
    return a, b


def _integrate(f, a, b):
    """
    Integrate a real function numerically (scipy.integrate.quad).

    Inputs:
        f (callable): The integrand.
        a, b (float): Limits (may be infinite).

    Returns:
        float: The integral.
    """
    from scipy.integrate import quad
    result, _ = quad(lambda t: float(f(t)), a, b, limit=400)
    return result


# ---------------------------------------------------------------------------- quantum mechanics

@physics_operation("university", "Quantum mechanics", 'particle_in_box(1e-9)')
def particle_in_box(length, mass=None, levels=5, dimensions=1):
    """
    A particle in an infinitely deep box: Eₙ = n² h² / (8 m L²). In 3-D (a cube) E = (h²/8mL²)(nx² + ny² + nz²),
    listed with each level's degeneracy.

    Inputs:
        length (float):       L, m.
        mass (float | None):  kg (default: an electron).
        levels (int):         How many levels (1-30).
        dimensions (int):     1 or 3.

    Returns:
        dict: {"levels": [{"n" or "states", "energy (J)", "energy (eV)", "degeneracy"}], "ground state (eV)"}.
    """
    l_ = positive(length, "length")
    m = positive(mass, "mass") if mass is not None else value("m_e")
    count = integer(levels, "levels", minimum=1, maximum=30)
    dims = integer(dimensions, "dimensions", minimum=1, maximum=3)
    if dims == 2:
        raise ToolboxError("'dimensions' must be 1 or 3.")
    unit = value("h") ** 2 / (8 * m * l_ * l_)
    rows = []
    if dims == 1:
        rows = [{"n": n, "energy (J)": n * n * unit, "energy (eV)": n * n * unit / _ev(), "degeneracy": 1}
                for n in range(1, count + 1)]
    else:
        sums = {}
        for nx in range(1, 12):
            for ny in range(1, 12):
                for nz in range(1, 12):
                    sums.setdefault(nx * nx + ny * ny + nz * nz, []).append((nx, ny, nz))
        for s in sorted(sums)[:count]:
            rows.append({"nx²+ny²+nz²": s, "energy (J)": s * unit, "energy (eV)": s * unit / _ev(),
                         "degeneracy": len(sums[s]), "states": [list(t) for t in sums[s][:6]]})
    return tidy({"levels": rows, "ground state (eV)": rows[0]["energy (eV)"]})


@physics_operation("university", "Quantum mechanics", 'quantum_harmonic_oscillator(angular_frequency=1e14)')
def quantum_harmonic_oscillator(angular_frequency=None, spring_constant=None, mass=None, levels=5):
    """
    The quantum harmonic oscillator: Eₙ = ħω (n + ½), evenly spaced with zero-point energy ½ħω; ω = √(k/m).

    Inputs:
        angular_frequency (float | None): ω, rad/s (or give spring_constant and mass).
        spring_constant (float | None):   N/m.
        mass (float | None):              kg.
        levels (int):                     How many levels (1-50).

    Returns:
        dict: {"angular frequency (rad/s)", "levels (eV)", "spacing (eV)", "zero-point energy (eV)",
        "ground-state width (m)"}.
    """
    hbar = value("hbar")
    if angular_frequency is not None:
        w = positive(angular_frequency, "angular_frequency")
    elif spring_constant is not None and mass is not None:
        w = math.sqrt(positive(spring_constant, "spring_constant") / positive(mass, "mass"))
    else:
        raise ToolboxError("Give the angular frequency, or the spring constant and the mass.")
    n = integer(levels, "levels", minimum=1, maximum=50)
    result = {"angular frequency (rad/s)": w, "levels (eV)": [hbar * w * (k + 0.5) / _ev() for k in range(n)],
              "spacing (eV)": hbar * w / _ev(), "zero-point energy (eV)": 0.5 * hbar * w / _ev()}
    if mass is not None:
        result["ground-state width (m)"] = math.sqrt(hbar / (positive(mass, "mass") * w))
    return tidy(result)


@physics_operation("university", "Quantum mechanics", 'hydrogen_levels(3, l=2)')
def hydrogen_levels(n, l=None, z=1):
    """
    The hydrogen atom from the Schrödinger equation: Eₙ = -13.6 eV Z²/n², n² orbitals (2n² with spin),
    l = 0 ... n-1, and ⟨r⟩ = (a₀ / 2Z)(3n² - l(l + 1)).

    Inputs:
        n (int):          Principal quantum number.
        l (int | None):   Orbital quantum number (0 ≤ l < n).
        z (int):          Nuclear charge (default 1).

    Returns:
        dict: {"energy (eV)", "degeneracy (with spin)", "allowed l", "subshells", "mean radius (m)",
        "angular momentum (units of ħ)"}.
    """
    level, charge = integer(n, "n", minimum=1, maximum=1000), integer(z, "z", minimum=1, maximum=118)
    letters = "spdfghiklmnoqrtuv"
    result = {"energy (eV)": -value("Ry_eV") * charge ** 2 / level ** 2, "degeneracy (with spin)": 2 * level * level,
              "allowed l": list(range(level)),
              "subshells": [f"{level}{letters[k] if k < len(letters) else f'(l={k})'}" for k in range(min(level, 20))]}
    if l is not None:
        orbital = integer(l, "l", minimum=0, maximum=level - 1)
        result.update({"mean radius (m)": value("a_0") / (2 * charge) * (3 * level ** 2 - orbital * (orbital + 1)),
                       "angular momentum (units of ħ)": math.sqrt(orbital * (orbital + 1)),
                       "m values": list(range(-orbital, orbital + 1))})
    return tidy(result)


@physics_operation("university", "Quantum mechanics", 'wavefunction_statistics("exp(-x**2/2)", "-inf", "inf")')
def wavefunction_statistics(psi, start, end):
    """
    Normalise a 1-D wavefunction ψ(x) and find ⟨x⟩, ⟨x²⟩, Δx, ⟨p⟩, ⟨p²⟩, Δp and check the uncertainty principle
    Δx Δp ≥ ħ/2 (natural units, ħ = 1). ψ may be complex (use I).

    Inputs:
        psi (str):                   ψ(x), e.g. "exp(-x**2/2)" or "sin(pi*x)".
        start, end (float | str):    The region, e.g. 0 and 1, or "-inf" and "inf".

    Returns:
        dict: {"normalisation constant", "<x>", "<x^2>", "delta x", "<p>", "<p^2>", "delta p",
        "delta x × delta p", "satisfies uncertainty principle"}.
    """
    import numpy as np
    sp = sympy()
    f, expr, x = _function(psi)
    df = sp.lambdify(x, sp.diff(expr, x), "numpy")
    d2f = sp.lambdify(x, sp.diff(expr, x, 2), "numpy")
    a, b = _bounds(start, end)
    c = lambda t: complex(np.asarray(f(t), dtype=complex))            # noqa: E731
    norm2 = _integrate(lambda t: abs(c(t)) ** 2, a, b)
    if not norm2 > 0 or not math.isfinite(norm2):
        raise ToolboxError("ψ cannot be normalised on this region (its integral of |ψ|² is zero or infinite).")
    ex = _integrate(lambda t: t * abs(c(t)) ** 2, a, b) / norm2
    ex2 = _integrate(lambda t: t * t * abs(c(t)) ** 2, a, b) / norm2
    dpsi = lambda t: complex(np.asarray(df(t), dtype=complex))         # noqa: E731
    d2psi = lambda t: complex(np.asarray(d2f(t), dtype=complex))       # noqa: E731
    ep = _integrate(lambda t: (c(t).conjugate() * (-1j) * dpsi(t)).real, a, b) / norm2
    ep2 = _integrate(lambda t: (-(c(t).conjugate() * d2psi(t))).real, a, b) / norm2
    dx, dp = math.sqrt(max(ex2 - ex * ex, 0.0)), math.sqrt(max(ep2 - ep * ep, 0.0))
    return tidy({"normalisation constant": 1 / math.sqrt(norm2), "<x>": ex, "<x^2>": ex2, "delta x": dx, "<p>": ep,
                 "<p^2>": ep2, "delta p": dp, "delta x × delta p": dx * dp,
                 "satisfies uncertainty principle": dx * dp >= 0.5 - 1e-6,
                 "note": "natural units ħ = 1; ⟨p²⟩ uses -∫ψ*ψ'' dx, so ψ should vanish at the ends"}, 8)


@physics_operation("university", "Quantum mechanics", 'schrodinger_1d("x**2/2", -8, 8)')
def schrodinger_1d(potential, start, end, levels=5, points=2000, mass=1.0, hbar=1.0):
    """
    Solve the time-independent Schrödinger equation -ħ²/2m ψ'' + V(x) ψ = E ψ numerically for any potential
    (finite differences, ψ = 0 at the ends of the region): the lowest energies and their node counts.

    Inputs:
        potential (str):  V(x), e.g. "x**2/2" (harmonic: E = 0.5, 1.5, 2.5 ...), "abs(x)", "x**4 - 4*x**2".
        start, end (float): The region, wide enough that ψ has died away.
        levels (int):     How many energies (1-30).
        points (int):     Grid points inside the region (200-20000).
        mass (float):     m (default 1, natural units).
        hbar (float):     ħ (default 1).

    Returns:
        dict: {"energies", "nodes", "grid spacing", "note"}.
    """
    import numpy as np
    from scipy.linalg import eigh_tridiagonal
    f, _, _ = _function(potential)
    a, b = _bounds(start, end)
    if not (math.isfinite(a) and math.isfinite(b)):
        raise ToolboxError("Use a finite region for the numerical solution.")
    n = integer(points, "points", minimum=200, maximum=20000)
    count = integer(levels, "levels", minimum=1, maximum=30)
    m, h = positive(mass, "mass"), positive(hbar, "hbar")
    xs = np.linspace(a, b, n + 2)[1:-1]
    dx = (b - a) / (n + 1)
    v = np.asarray(f(xs), dtype=float) * np.ones_like(xs)
    k = h * h / (2 * m * dx * dx)
    energies, vectors = eigh_tridiagonal(v + 2 * k, -k * np.ones(n - 1), select="i", select_range=(0, count - 1))
    nodes = [int(np.sum(np.diff(np.sign(vectors[:, i][np.abs(vectors[:, i]) > 1e-8 * np.abs(vectors[:, i]).max()])) != 0))
             for i in range(vectors.shape[1])]
    return tidy({"energies": energies.tolist(), "nodes": nodes, "grid spacing": dx,
                 "note": "the error shrinks like (grid spacing)²; the n-th state has n - 1 nodes"}, 8)


@physics_operation("university", "Quantum mechanics", 'finite_square_well(10, 1)')
def finite_square_well(depth, width, mass=None):
    """
    Bound states of a finite square well of depth V₀ and width a: solve the even (tan) and odd (-cot)
    matching conditions with z₀ = (a/2)√(2mV₀)/ħ; there is always at least one bound state.

    Inputs:
        depth (float):        V₀, eV.
        width (float):        a, nm.
        mass (float | None):  kg (default: an electron).

    Returns:
        dict: {"z0", "bound states": [{"parity", "energy above the bottom (eV)", "binding energy (eV)"}], "count"}.
    """
    from scipy.optimize import brentq
    v0, a = positive(depth, "depth") * _ev(), positive(width, "width") * 1e-9
    m = positive(mass, "mass") if mass is not None else value("m_e")
    hbar = value("hbar")
    z0 = a / 2 * math.sqrt(2 * m * v0) / hbar
    states = []
    k = 0
    while k * math.pi / 2 < z0:
        lo, hi = k * math.pi / 2 + 1e-12, min((k + 1) * math.pi / 2 - 1e-12, z0)
        if k % 2 == 0:
            g = lambda z: math.tan(z) - math.sqrt(max((z0 / z) ** 2 - 1, 0.0))      # noqa: E731
            parity = "even"
        else:
            g = lambda z: -1 / math.tan(z) - math.sqrt(max((z0 / z) ** 2 - 1, 0.0))  # noqa: E731
            parity = "odd"
        try:
            if g(lo) * g(hi) < 0:
                z = brentq(g, lo, hi, xtol=1e-14)
                energy = 2 * hbar * hbar * z * z / (m * a * a)
                states.append({"parity": parity, "energy above the bottom (eV)": energy / _ev(),
                               "binding energy (eV)": (v0 - energy) / _ev()})
        except (ValueError, ZeroDivisionError):
            pass
        k += 1
    return tidy({"z0": z0, "bound states": states, "count": len(states)})


@physics_operation("university", "Quantum mechanics", 'barrier_tunnelling(5, 10, 0.5)')
def barrier_tunnelling(energy, barrier, width, mass=None):
    """
    Transmission through a rectangular barrier (exact): for E < V₀, T = 1 / (1 + V₀² sinh²(κa) / (4E(V₀ - E)))
    with κ = √(2m(V₀ - E))/ħ - quantum tunnelling, as in alpha decay and the scanning tunnelling microscope.

    Inputs:
        energy (float):       E, eV.
        barrier (float):      V₀, eV.
        width (float):        a, nm.
        mass (float | None):  kg (default: an electron).

    Returns:
        dict: {"transmission", "reflection", "classically allowed"}.
    """
    e, v0 = positive(energy, "energy") * _ev(), positive(barrier, "barrier") * _ev()
    a = positive(width, "width") * 1e-9
    m = positive(mass, "mass") if mass is not None else value("m_e")
    hbar = value("hbar")
    if math.isclose(e, v0, rel_tol=1e-12):
        t = 1 / (1 + m * v0 * a * a / (2 * hbar * hbar))
    elif e < v0:
        kappa = math.sqrt(2 * m * (v0 - e)) / hbar
        if kappa * a > 350:
            t = 16 * e * (v0 - e) / v0 ** 2 * math.exp(-2 * kappa * a)
        else:
            t = 1 / (1 + v0 * v0 * math.sinh(kappa * a) ** 2 / (4 * e * (v0 - e)))
    else:
        k2 = math.sqrt(2 * m * (e - v0)) / hbar
        t = 1 / (1 + v0 * v0 * math.sin(k2 * a) ** 2 / (4 * e * (e - v0)))
    return tidy({"transmission": t, "reflection": 1 - t, "classically allowed": e > v0})


@physics_operation("university", "Quantum mechanics", 'spin_half_measurement([1, 0], "x")')
def spin_half_measurement(state, direction="z"):
    """
    Measuring a spin-½ particle (a qubit) along a direction: the probabilities of +ħ/2 and -ħ/2 and the
    expectation value ⟨S·n⟩, using the Pauli matrices.

    Inputs:
        state (list):       [a, b] for a|↑⟩ + b|↓⟩; numbers or text such as "1/sqrt(2)", "I/sqrt(2)" (normalised
                            for you).
        direction (str | list): "x", "y", "z" or a vector [nx, ny, nz].

    Returns:
        dict: {"probability +ħ/2", "probability -ħ/2", "expectation (units of ħ)", "direction"}.
    """
    import numpy as np
    if not isinstance(state, (list, tuple)) or len(state) != 2:
        raise ToolboxError("'state' must be [a, b].")
    psi = np.array([complex(sympy_number(c, "state")) for c in state])
    norm = np.linalg.norm(psi)
    if norm == 0:
        raise ToolboxError("The state cannot be zero.")
    psi = psi / norm
    if isinstance(direction, str):
        axis = {"x": [1, 0, 0], "y": [0, 1, 0], "z": [0, 0, 1]}.get(direction.strip().lower())
        if axis is None:
            raise ToolboxError("'direction' must be x, y, z or a vector.")
    else:
        axis = vector(direction, "direction", sizes=(3,))
    n = np.array(axis, dtype=float)
    if np.linalg.norm(n) == 0:
        raise ToolboxError("The direction cannot be the zero vector.")
    n = n / np.linalg.norm(n)
    pauli = [np.array([[0, 1], [1, 0]]), np.array([[0, -1j], [1j, 0]]), np.array([[1, 0], [0, -1]])]
    s_n = sum(c * p for c, p in zip(n, pauli))
    values, vectors = np.linalg.eigh(s_n)
    plus = vectors[:, np.argmax(values)]
    p_plus = abs(np.vdot(plus, psi)) ** 2
    return tidy({"probability +ħ/2": float(p_plus), "probability -ħ/2": float(1 - p_plus),
                 "expectation (units of ħ)": float(0.5 * np.real(np.vdot(psi, s_n @ psi))), "direction": n.tolist()})


@physics_operation("university", "Quantum mechanics", 'clebsch_gordan("1/2", "1/2", "1/2", "-1/2", 1, 0)')
def clebsch_gordan(j1, m1, j2, m2, j=None, m=None):
    """
    Adding two angular momenta: the allowed total J = |j₁ - j₂| ... j₁ + j₂, and (with J and M) the
    Clebsch-Gordan coefficient ⟨j₁ m₁; j₂ m₂ | J M⟩ exactly (e.g. 1/√2 for two spin-½ in the triplet M = 0).

    Inputs:
        j1, m1, j2, m2 (int | float | str): Quantum numbers (half-integers as 0.5 or "1/2").
        j, m (int | float | str | None):    The total J and M.

    Returns:
        dict: {"allowed J", "coefficient", "coefficient (decimal)", "probability"}.
    """
    sp = sympy()
    from sympy.physics.quantum.cg import CG
    J1, M1, J2, M2 = _half(j1, "j1"), _half(m1, "m1"), _half(j2, "j2"), _half(m2, "m2")
    if J1 < 0 or J2 < 0 or abs(M1) > J1 or abs(M2) > J2 or (J1 - M1).denominator != 1 or (J2 - M2).denominator != 1:
        raise ToolboxError("Each m must be one of -j, -j+1, ..., j.")
    allowed = [str(J1 + J2 - k) for k in range(int(J1 + J2 - abs(J1 - J2)) + 1)]
    result = {"allowed J": allowed}
    if j is not None and m is not None:
        J, M = _half(j, "j"), _half(m, "m")
        rat = lambda f: sp.Rational(f.numerator, f.denominator)        # noqa: E731
        coeff = sp.nsimplify(CG(rat(J1), rat(M1), rat(J2), rat(M2), rat(J), rat(M)).doit()) if M1 + M2 == M else sp.Integer(0)
        result.update({"coefficient": sp.sstr(coeff), "coefficient (decimal)": float(coeff),
                       "probability": float(coeff ** 2)})
    return tidy(result)


@physics_operation("university", "Quantum mechanics", 'first_order_perturbation("sqrt(2)*sin(pi*x)", "0.1*x", 0, 1)')
def first_order_perturbation(psi, perturbation, start, end):
    """
    First-order perturbation theory: the energy shift E⁽¹⁾ = ⟨ψ|H'|ψ⟩ / ⟨ψ|ψ⟩ of an unperturbed state ψ(x).

    Inputs:
        psi (str):          The unperturbed state ψ(x) (normalised for you).
        perturbation (str): H'(x), a potential, e.g. "0.1*x" or "x**4".
        start, end (float | str): The region.

    Returns:
        dict: {"first-order energy shift"}.
    """
    import numpy as np
    f, _, _ = _function(psi)
    h, _, _ = _function(perturbation)
    a, b = _bounds(start, end)
    amp = lambda t: abs(complex(np.asarray(f(t), dtype=complex))) ** 2            # noqa: E731
    pert = lambda t: float(np.real(np.asarray(h(t), dtype=complex)))              # noqa: E731
    norm = _integrate(amp, a, b)
    if not norm > 0:
        raise ToolboxError("ψ cannot be normalised on this region.")
    return tidy({"first-order energy shift": _integrate(lambda t: amp(t) * pert(t), a, b) / norm}, 8)


# ---------------------------------------------------------------------------- statistical physics

@physics_operation("university", "Thermal and statistical physics", 'partition_function([0, 0.01], 300, degeneracies=[1, 3])')
def partition_function(energies, temperature, degeneracies=None):
    """
    The canonical ensemble: Z = Σ gᵢ e^(-Eᵢ/kT), occupation probabilities, mean energy U, entropy S and heat
    capacity C (from the energy fluctuations) for a set of energy levels.

    Inputs:
        energies (list[float]):          Level energies, eV.
        temperature (float):             K.
        degeneracies (list[int] | None): gᵢ (default all 1).

    Returns:
        dict: {"Z", "probabilities", "mean energy (eV)", "entropy (k_B units)", "heat capacity (k_B units)",
        "free energy (eV)"}.
    """
    es = number_list(energies, "energies", maximum=100_000)
    t = positive(temperature, "temperature")
    gs = [1] * len(es) if degeneracies is None else number_list(degeneracies, "degeneracies", minimum=len(es), maximum=len(es))
    if any(g <= 0 for g in gs):
        raise ToolboxError("Degeneracies must be positive.")
    kt = value("k_B") * t / _ev()
    low = min(es)
    weights = [g * math.exp(-(e - low) / kt) for e, g in zip(es, gs)]
    z_shift = sum(weights)
    probs = [w / z_shift for w in weights]
    mean = sum(p * e for p, e in zip(probs, es))
    mean2 = sum(p * e * e for p, e in zip(probs, es))
    log_z = math.log(z_shift) - low / kt
    entropy = log_z + mean / kt
    return tidy({"Z": math.exp(log_z) if log_z < 700 else f"e^{log_z:.6g}", "probabilities": probs,
                 "mean energy (eV)": mean, "entropy (k_B units)": entropy,
                 "heat capacity (k_B units)": (mean2 - mean * mean) / kt ** 2, "free energy (eV)": -kt * log_z})


@physics_operation("university", "Thermal and statistical physics", 'quantum_occupation(0.1, 0, 300)')
def quantum_occupation(energy, chemical_potential, temperature):
    """
    Mean occupation of a single-particle state in the three statistics: Fermi-Dirac 1/(e^x + 1),
    Bose-Einstein 1/(e^x - 1) and Maxwell-Boltzmann e^-x, with x = (E - μ)/kT.

    Inputs:
        energy (float):             E, eV.
        chemical_potential (float): μ, eV.
        temperature (float):        K.

    Returns:
        dict: {"x = (E - μ)/kT", "Fermi-Dirac", "Bose-Einstein", "Maxwell-Boltzmann"}.
    """
    x = (number(energy, "energy") - number(chemical_potential, "chemical_potential")) / \
        (value("k_B") * positive(temperature, "temperature") / _ev())
    fd = 1 / (math.exp(min(x, 700)) + 1)
    be = 1 / math.expm1(x) if x > 0 else None
    return tidy({"x = (E - μ)/kT": x, "Fermi-Dirac": fd, "Bose-Einstein": be if be is not None else
                 "not defined (Bose-Einstein needs E > μ)", "Maxwell-Boltzmann": math.exp(-min(x, 700)) if x > -700 else "∞"})


METAL_DENSITY = {"copper": 8.47e28, "silver": 5.86e28, "gold": 5.90e28, "aluminium": 18.1e28, "sodium": 2.65e28,
                 "potassium": 1.40e28, "iron": 17.0e28, "lithium": 4.70e28, "zinc": 13.2e28}


@physics_operation("university", "Thermal and statistical physics", 'fermi_gas(metal="copper")')
def fermi_gas(electron_density=None, metal=None):
    """
    The free-electron (Fermi) gas of a metal: E_F = ħ²(3π² n)^(2/3) / 2m, Fermi temperature, speed and
    wavenumber. Copper: E_F ≈ 7.0 eV, T_F ≈ 81 000 K.

    Inputs:
        electron_density (float | None): Conduction electrons per m³ (or give metal).
        metal (str | None):              copper, silver, gold, aluminium, sodium, potassium, iron, lithium, zinc.

    Returns:
        dict: {"electron density (1/m³)", "Fermi energy (eV)", "Fermi temperature (K)", "Fermi speed (m/s)",
        "Fermi wavenumber (1/m)"}.
    """
    if electron_density is not None:
        n = positive(electron_density, "electron_density")
    else:
        key = text(metal or "", "metal").lower()
        if key not in METAL_DENSITY:
            raise ToolboxError(f"Unknown metal '{metal}'. Known: {', '.join(METAL_DENSITY)}.")
        n = METAL_DENSITY[key]
    hbar, me = value("hbar"), value("m_e")
    kf = (3 * math.pi ** 2 * n) ** (1 / 3)
    ef = hbar * hbar * kf * kf / (2 * me)
    return tidy({"electron density (1/m³)": n, "Fermi energy (eV)": ef / _ev(), "Fermi temperature (K)": ef / value("k_B"),
                 "Fermi speed (m/s)": hbar * kf / me, "Fermi wavenumber (1/m)": kf})


@physics_operation("university", "Thermal and statistical physics", 'planck_radiation(5772, wavelength=500e-9)')
def planck_radiation(temperature, wavelength=None, band=None):
    """
    Black-body radiation (Planck's law) B_λ = (2hc²/λ⁵) / (e^(hc/λkT) - 1): the spectral radiance at a
    wavelength, the peak (Wien), the total σT⁴ and optionally the share of the power in a band.

    Inputs:
        temperature (float):            K.
        wavelength (float | None):      m.
        band (list[float] | None):      [λ_min, λ_max] in m, e.g. [380e-9, 750e-9] for visible light.

    Returns:
        dict: {"spectral radiance (W/(m² sr m))", "peak wavelength (m)", "total exitance (W/m²)",
        "fraction in band"}.
    """
    t = positive(temperature, "temperature")
    h, c, k = value("h"), value("c"), value("k_B")

    def radiance(lam):
        """
        Planck's spectral radiance per unit wavelength.

        Inputs:
            lam (float): m.

        Returns:
            float: W/(m² sr m).
        """
        x = h * c / (lam * k * t)
        return 0.0 if x > 700 else 2 * h * c * c / lam ** 5 / math.expm1(x)

    result = {"peak wavelength (m)": value("b_wien") / t, "total exitance (W/m²)": value("sigma") * t ** 4}
    if wavelength is not None:
        result["spectral radiance (W/(m² sr m))"] = radiance(positive(wavelength, "wavelength"))
    if band is not None:
        lo, hi = number_list(band, "band", minimum=2, maximum=2)
        if not 0 < lo < hi:
            raise ToolboxError("'band' must be [λ_min, λ_max] with 0 < λ_min < λ_max.")
        from scipy.integrate import quad
        part, _ = quad(radiance, lo, hi, limit=200)
        result["fraction in band"] = math.pi * part / (value("sigma") * t ** 4)
    return tidy(result)


@physics_operation("university", "Thermal and statistical physics", 'heat_capacity_models(100, debye_temperature=343)')
def heat_capacity_models(temperature, debye_temperature=None, einstein_temperature=None):
    """
    Heat capacity of a solid (per mole of atoms) in the Einstein and Debye models, compared with the classical
    Dulong-Petit value 3R; the Debye model gives the T³ law at low temperature. Copper: θ_D ≈ 343 K.

    Inputs:
        temperature (float):                K.
        debye_temperature (float | None):   θ_D, K.
        einstein_temperature (float | None): θ_E, K.

    Returns:
        dict: {"Dulong-Petit (J/(mol K))", "Debye (J/(mol K))", "Einstein (J/(mol K))", "Debye / 3R", "Einstein / 3R"}.
    """
    from scipy.integrate import quad
    t = positive(temperature, "temperature")
    if debye_temperature is None and einstein_temperature is None:
        raise ToolboxError("Give a Debye temperature, an Einstein temperature or both.")
    three_r = 3 * value("R")
    result = {"Dulong-Petit (J/(mol K))": three_r}
    if einstein_temperature is not None:
        x = positive(einstein_temperature, "einstein_temperature") / t
        ratio = 0.0 if x > 700 else x * x * math.exp(x) / math.expm1(x) ** 2
        result.update({"Einstein (J/(mol K))": three_r * ratio, "Einstein / 3R": ratio})
    if debye_temperature is not None:
        xd = positive(debye_temperature, "debye_temperature") / t
        integrand = lambda u: 0.0 if u > 700 else (u ** 4 * math.exp(u) / math.expm1(u) ** 2 if u > 0 else 0.0)   # noqa: E731
        integral, _ = quad(integrand, 0, min(xd, 700), limit=200)
        ratio = 3 * integral / xd ** 3
        result.update({"Debye (J/(mol K))": three_r * ratio, "Debye / 3R": ratio})
    return tidy(result)


@physics_operation("university", "Thermal and statistical physics", 'maxwell_speed_probability(0.028, 300, 400, 600)')
def maxwell_speed_probability(molar_mass, temperature, speed_low, speed_high):
    """
    The chance that a gas molecule's speed lies between two values, from the Maxwell-Boltzmann distribution
    (exact, using the error function).

    Inputs:
        molar_mass (float):  kg/mol.
        temperature (float): K.
        speed_low (float):   m/s.
        speed_high (float):  m/s.

    Returns:
        dict: {"probability", "most probable speed (m/s)"}.
    """
    vp = math.sqrt(2 * value("R") * positive(temperature, "temperature") / positive(molar_mass, "molar_mass"))
    lo, hi = positive(speed_low, "speed_low", allow_zero=True), positive(speed_high, "speed_high")
    if hi <= lo:
        raise ToolboxError("'speed_high' must be more than 'speed_low'.")

    def cdf(v):
        """
        Fraction of molecules slower than v.

        Inputs:
            v (float): m/s.

        Returns:
            float: The fraction.
        """
        x = v / vp
        return math.erf(x) - 2 / math.sqrt(math.pi) * x * math.exp(-x * x)

    return tidy({"probability": cdf(hi) - cdf(lo), "most probable speed (m/s)": vp})


@physics_operation("university", "Thermal and statistical physics", 'bec_temperature(1e20, 1.443e-25)')
def bec_temperature(density, mass):
    """
    Bose-Einstein condensation temperature of an ideal gas: T_c = (2πħ²/(m k)) (n / ζ(3/2))^(2/3), ζ(3/2) =
    2.612. Rubidium-87 at 10²⁰ atoms/m³ condenses below about 0.4 μK.

    Inputs:
        density (float): Atoms per m³.
        mass (float):    kg per atom (Rb-87: 1.443e-25).

    Returns:
        dict: {"critical temperature (K)", "thermal wavelength at T_c (m)"}.
    """
    n, m = positive(density, "density"), positive(mass, "mass")
    hbar, k = value("hbar"), value("k_B")
    tc = 2 * math.pi * hbar * hbar / (m * k) * (n / 2.612375348685488) ** (2 / 3)
    return tidy({"critical temperature (K)": tc,
                 "thermal wavelength at T_c (m)": math.sqrt(2 * math.pi * hbar * hbar / (m * k * tc))})


# ---------------------------------------------------------------------------- atomic and molecular

@physics_operation("university", "Atomic and molecular physics", 'zeeman_effect(1, "1/2", "3/2", 1.0)')
def zeeman_effect(l, s, j, field):
    """
    The (anomalous) Zeeman effect: a level with quantum numbers l, s, j splits in a field B into 2j + 1
    sublevels ΔE = g_J μ_B B m_j, with the Landé factor g_J = 1 + [j(j+1) + s(s+1) - l(l+1)] / 2j(j+1).

    Inputs:
        l, s, j (int | float | str): Quantum numbers (half-integers as "1/2").
        field (float):               B, T.

    Returns:
        dict: {"Lande g", "sublevels": [{"m_j", "shift (eV)"}], "spacing (eV)", "spacing (GHz)"}.
    """
    L, S, J = _half(l, "l"), _half(s, "s"), _half(j, "j")
    if not abs(L - S) <= J <= L + S or J <= 0:
        raise ToolboxError("j must be between |l - s| and l + s (and above 0).")
    b = positive(field, "field", allow_zero=True)
    g = 1 + (J * (J + 1) + S * (S + 1) - L * (L + 1)) / (2 * J * (J + 1))
    mu_b = value("mu_B")
    levels = [J - k for k in range(int(2 * J) + 1)]
    spacing = float(g) * mu_b * b
    return tidy({"Lande g": float(g), "sublevels": [{"m_j": str(m), "shift (eV)": float(g) * mu_b * b * float(m) / _ev()}
                                                    for m in levels],
                 "spacing (eV)": spacing / _ev(), "spacing (GHz)": spacing / value("h") / 1e9})


@physics_operation("university", "Atomic and molecular physics", 'hydrogen_fine_structure(2, "1/2")')
def hydrogen_fine_structure(n, j):
    """
    Fine structure of hydrogen (Dirac, to order α²): E = Eₙ [1 + (α²/n²)(n/(j + ½) - ¾)] - levels with the same
    n and j (like 2s½ and 2p½) stay together (until the Lamb shift).

    Inputs:
        n (int):                   Principal quantum number.
        j (float | str):           Total angular momentum (½, 3/2, ... up to n - ½).

    Returns:
        dict: {"Bohr energy (eV)", "fine-structure shift (eV)", "energy (eV)"}.
    """
    level = integer(n, "n", minimum=1, maximum=1000)
    J = _half(j, "j")
    if J.denominator != 2 or not 0 < J <= level - Fraction(1, 2):
        raise ToolboxError("j must be a half-integer from 1/2 to n - 1/2.")
    alpha = value("alpha")
    bohr = -value("Ry_eV") / level ** 2
    shift = bohr * alpha ** 2 / level ** 2 * (level / (float(J) + 0.5) - 0.75)
    return tidy({"Bohr energy (eV)": bohr, "fine-structure shift (eV)": shift, "energy (eV)": bohr + shift})


@physics_operation("university", "Atomic and molecular physics", 'rotational_spectrum([12, 16], 1.128e-10)')
def rotational_spectrum(atomic_masses, bond_length, lines=5):
    """
    Rotational spectrum of a diatomic molecule (rigid rotor): moment of inertia I = μ r², rotational constant
    B = ħ²/2I, levels E_J = B J(J+1) and absorption lines J → J+1 at 2B(J + 1) - evenly spaced. CO: about
    3.8 cm⁻¹ apart.

    Inputs:
        atomic_masses (list[float]): The two atoms' masses, u.
        bond_length (float):         r, m.
        lines (int):                 Lines to list (1-30).

    Returns:
        dict: {"reduced mass (kg)", "moment of inertia (kg m²)", "B (cm⁻¹)", "B (eV)", "lines (cm⁻¹)", "lines (GHz)"}.
    """
    m1, m2 = number_list(atomic_masses, "atomic_masses", minimum=2, maximum=2)
    if m1 <= 0 or m2 <= 0:
        raise ToolboxError("Masses must be positive.")
    mu = m1 * m2 / (m1 + m2) * value("u")
    inertia = mu * positive(bond_length, "bond_length") ** 2
    b_joule = value("hbar") ** 2 / (2 * inertia)
    to_wavenumber = 1 / (value("h") * value("c") * 100)
    count = integer(lines, "lines", minimum=1, maximum=30)
    return tidy({"reduced mass (kg)": mu, "moment of inertia (kg m²)": inertia, "B (cm⁻¹)": b_joule * to_wavenumber,
                 "B (eV)": b_joule / _ev(), "lines (cm⁻¹)": [2 * b_joule * (k + 1) * to_wavenumber for k in range(count)],
                 "lines (GHz)": [2 * b_joule * (k + 1) / value("h") / 1e9 for k in range(count)]})


@physics_operation("university", "Atomic and molecular physics", 'vibrational_levels(1902, [12, 16])')
def vibrational_levels(force_constant, atomic_masses, levels=4):
    """
    Vibrations of a diatomic molecule as a harmonic oscillator: ω = √(k/μ), E_v = ħω(v + ½), the fundamental
    band ν̃ = ω/(2πc). CO: k ≈ 1902 N/m gives about 2170 cm⁻¹.

    Inputs:
        force_constant (float):      k, N/m.
        atomic_masses (list[float]): The two atoms' masses, u.
        levels (int):                Levels to list (1-20).

    Returns:
        dict: {"angular frequency (rad/s)", "fundamental (cm⁻¹)", "levels (eV)", "zero-point energy (eV)"}.
    """
    m1, m2 = number_list(atomic_masses, "atomic_masses", minimum=2, maximum=2)
    if m1 <= 0 or m2 <= 0:
        raise ToolboxError("Masses must be positive.")
    mu = m1 * m2 / (m1 + m2) * value("u")
    w = math.sqrt(positive(force_constant, "force_constant") / mu)
    hw = value("hbar") * w
    count = integer(levels, "levels", minimum=1, maximum=20)
    return tidy({"angular frequency (rad/s)": w, "fundamental (cm⁻¹)": w / (2 * math.pi * value("c") * 100),
                 "levels (eV)": [hw * (v + 0.5) / _ev() for v in range(count)], "zero-point energy (eV)": hw / 2 / _ev()})


# ---------------------------------------------------------------------------- solid state

@physics_operation("university", "Solid state", 'bragg_diffraction(1.5406e-10, lattice_constant=3.615e-10, miller=[1, 1, 1])')
def bragg_diffraction(wavelength, spacing=None, lattice_constant=None, miller=None, order=1):
    """
    X-ray diffraction from crystal planes, Bragg's law 2 d sin θ = n λ; for a cubic crystal the plane spacing is
    d = a / √(h² + k² + l²).

    Inputs:
        wavelength (float):               λ, m (copper Kα 1.5406e-10).
        spacing (float | None):           d, m (or give lattice_constant and miller).
        lattice_constant (float | None):  a, m (cubic).
        miller (list[int] | None):        [h, k, l].
        order (int):                      n (default 1).

    Returns:
        dict: {"plane spacing (m)", "Bragg angle (°)", "2θ (°)"}.
    """
    lam = positive(wavelength, "wavelength")
    n = integer(order, "order", minimum=1, maximum=100)
    if spacing is not None:
        d = positive(spacing, "spacing")
    else:
        if lattice_constant is None or miller is None:
            raise ToolboxError("Give the spacing, or the lattice constant and the Miller indices.")
        hkl = number_list(miller, "miller", minimum=3, maximum=3)
        if any(int(v) != v for v in hkl) or not any(hkl):
            raise ToolboxError("Miller indices must be whole numbers, not all zero.")
        d = positive(lattice_constant, "lattice_constant") / math.sqrt(sum(v * v for v in hkl))
    s = n * lam / (2 * d)
    if s > 1:
        raise ToolboxError("No diffraction: n λ / 2d is more than 1 for these planes.")
    theta = math.degrees(math.asin(s))
    return tidy({"plane spacing (m)": d, "Bragg angle (°)": theta, "2θ (°)": 2 * theta})


LATTICES = {"sc": (1, 6, math.pi / 6, 1.0), "bcc": (2, 8, math.pi * math.sqrt(3) / 8, math.sqrt(3) / 2),
            "fcc": (4, 12, math.pi * math.sqrt(2) / 6, math.sqrt(2) / 2),
            "diamond": (8, 4, math.pi * math.sqrt(3) / 16, math.sqrt(3) / 4)}


@physics_operation("university", "Solid state", 'crystal_lattice("fcc", 3.615e-10, molar_mass=63.546)')
def crystal_lattice(kind, lattice_constant, molar_mass=None):
    """
    Facts of a cubic crystal lattice: atoms per cell, coordination number, packing fraction, nearest-neighbour
    distance and (with the molar mass) the density. Copper is fcc with a = 3.615 Å, density 8.96 g/cm³.

    Inputs:
        kind (str):                 "sc", "bcc", "fcc" or "diamond".
        lattice_constant (float):   a, m.
        molar_mass (float | None):  g/mol.

    Returns:
        dict: {"atoms per cell", "coordination number", "packing fraction", "nearest-neighbour distance (m)",
        "density (kg/m³)"}.
    """
    key = pick(tuple(LATTICES), kind, "kind")
    atoms, coordination, packing, nn = LATTICES[key]
    a = positive(lattice_constant, "lattice_constant")
    result = {"atoms per cell": atoms, "coordination number": coordination, "packing fraction": packing,
              "nearest-neighbour distance (m)": nn * a}
    if molar_mass is not None:
        result["density (kg/m³)"] = atoms * positive(molar_mass, "molar_mass") / 1000 / value("N_A") / a ** 3
    return tidy(result)


@physics_operation("university", "Solid state", 'reciprocal_lattice([1, 0, 0], [0, 1, 0], [0, 0, 1])')
def reciprocal_lattice(a1, a2, a3):
    """
    Reciprocal lattice vectors b₁ = 2π (a₂ × a₃) / (a₁ · (a₂ × a₃)) (and cyclic), with aᵢ · bⱼ = 2π δᵢⱼ, and the
    unit cell volume.

    Inputs:
        a1, a2, a3 (list[float]): The primitive vectors (any length unit).

    Returns:
        dict: {"b1", "b2", "b3", "cell volume", "reciprocal cell volume"}.
    """
    import numpy as np
    A = [np.array(vector(v, name, sizes=(3,))) for v, name in ((a1, "a1"), (a2, "a2"), (a3, "a3"))]
    volume = float(np.dot(A[0], np.cross(A[1], A[2])))
    if abs(volume) < 1e-300:
        raise ToolboxError("The three vectors lie in a plane; they are not a lattice.")
    b = [2 * math.pi * np.cross(A[(i + 1) % 3], A[(i + 2) % 3]) / volume for i in range(3)]
    return tidy({"b1": b[0].tolist(), "b2": b[1].tolist(), "b3": b[2].tolist(), "cell volume": abs(volume),
                 "reciprocal cell volume": (2 * math.pi) ** 3 / abs(volume)})


@physics_operation("university", "Solid state", 'tight_binding_1d(1.0, 3e-10)')
def tight_binding_1d(hopping, spacing, onsite=0.0, points=9):
    """
    The simplest band: electrons hopping between neighbouring atoms of a chain give E(k) = ε - 2t cos(k a),
    a band 4t wide, with effective mass ħ² / (2 t a²) at the bottom.

    Inputs:
        hopping (float):  t, eV.
        spacing (float):  a, m.
        onsite (float):   ε, eV (default 0).
        points (int):     k points from 0 to π/a (2-101).

    Returns:
        dict: {"band": [[k (1/m), E (eV)]], "band width (eV)", "effective mass (m_e)"}.
    """
    t, a = positive(hopping, "hopping"), positive(spacing, "spacing")
    eps = number(onsite, "onsite")
    n = integer(points, "points", minimum=2, maximum=101)
    ks = [k * math.pi / a / (n - 1) for k in range(n)]
    m_eff = value("hbar") ** 2 / (2 * t * _ev() * a * a)
    band = [[k, eps - 2 * t * math.cos(k * a)] for k in ks]
    band = [[k, 0.0 if abs(e) < 1e-12 * t else e] for k, e in band]
    return tidy({"band": band, "band width (eV)": 4 * t,
                 "effective mass (m_e)": m_eff / value("m_e")})


@physics_operation("university", "Solid state", 'semiconductor_carriers(1.12, 300, donors=1e22)')
def semiconductor_carriers(band_gap, temperature, electron_mass=1.08, hole_mass=0.56, donors=0.0, acceptors=0.0):
    """
    Carriers in a semiconductor: the intrinsic density nᵢ = √(N_c N_v) e^(-E_g/2kT), and with doping n and p from
    charge neutrality and n p = nᵢ², plus the Fermi level. Defaults are silicon (E_g = 1.12 eV, density-of-states
    masses 1.08 and 0.56 m_e), giving nᵢ ≈ 7 × 10¹⁵ m⁻³ at 300 K (measured: 9.7 × 10¹⁵).

    Inputs:
        band_gap (float):       E_g, eV.
        temperature (float):    K.
        electron_mass (float):  Density-of-states mass of electrons, m_e.
        hole_mass (float):      Density-of-states mass of holes, m_e.
        donors (float):         N_D, per m³ (fully ionised).
        acceptors (float):      N_A, per m³.

    Returns:
        dict: {"intrinsic density (1/m³)", "electrons (1/m³)", "holes (1/m³)", "type",
        "Fermi level above mid-gap (eV)"}.
    """
    eg, t = positive(band_gap, "band_gap"), positive(temperature, "temperature")
    me, mh = positive(electron_mass, "electron_mass") * value("m_e"), positive(hole_mass, "hole_mass") * value("m_e")
    nd, na = positive(donors, "donors", allow_zero=True), positive(acceptors, "acceptors", allow_zero=True)
    k, h = value("k_B"), value("h")
    kt = k * t
    nc = 2 * (2 * math.pi * me * kt / h ** 2) ** 1.5
    nv = 2 * (2 * math.pi * mh * kt / h ** 2) ** 1.5
    ni = math.sqrt(nc * nv) * math.exp(-eg * _ev() / (2 * kt))
    net = nd - na
    n = net / 2 + math.sqrt((net / 2) ** 2 + ni * ni)
    p = ni * ni / n
    kind = "intrinsic" if abs(net) < 1e-3 * ni else ("n-type" if net > 0 else "p-type")
    return tidy({"intrinsic density (1/m³)": ni, "electrons (1/m³)": n, "holes (1/m³)": p, "type": kind,
                 "Fermi level above mid-gap (eV)": kt * math.log(n / ni) / _ev() + 0.75 * kt * math.log(mh / me) / _ev()})


@physics_operation("university", "Solid state", 'hall_effect(0.1, 1.0, 1e-4, hall_voltage=-7.4e-8)')
def hall_effect(current, field, thickness, hall_voltage):
    """
    The Hall effect: V_H = I B / (n q t), so the carrier density n = I B / (|q| t |V_H|) and the sign of V_H tells
    whether the carriers are electrons or holes.

    Inputs:
        current (float):      A.
        field (float):        B, T.
        thickness (float):    t, m (along B).
        hall_voltage (float): V (negative for electrons in the usual sign convention).

    Returns:
        dict: {"carrier density (1/m³)", "Hall coefficient (m³/C)", "carriers"}.
    """
    i, b, t = positive(current, "current"), positive(field, "field"), positive(thickness, "thickness")
    vh = number(hall_voltage, "hall_voltage")
    if vh == 0:
        raise ToolboxError("A zero Hall voltage gives no density.")
    n = i * b / (value("e") * t * abs(vh))
    return tidy({"carrier density (1/m³)": n, "Hall coefficient (m³/C)": vh * t / (i * b),
                 "carriers": "electrons (negative)" if vh < 0 else "holes (positive)"})


@physics_operation("university", "Solid state", 'drude_model(8.47e28, resistivity=1.68e-8)')
def drude_model(electron_density, relaxation_time=None, resistivity=None):
    """
    The Drude model of conduction: σ = n e² τ / m, mobility e τ / m and (with the Fermi speed of the free-electron
    gas) the mean free path. Give τ or the measured resistivity.

    Inputs:
        electron_density (float):        n, per m³.
        relaxation_time (float | None):  τ, s.
        resistivity (float | None):      ρ, Ω m.

    Returns:
        dict: {"conductivity (S/m)", "resistivity (Ω m)", "relaxation time (s)", "mobility (m²/(V s))",
        "mean free path (m)"}.
    """
    n = positive(electron_density, "electron_density")
    e, me = value("e"), value("m_e")
    if (relaxation_time is None) == (resistivity is None):
        raise ToolboxError("Give the relaxation time or the resistivity (one of them).")
    tau = positive(relaxation_time, "relaxation_time") if relaxation_time is not None else \
        me / (n * e * e * positive(resistivity, "resistivity"))
    sigma = n * e * e * tau / me
    vf = value("hbar") * (3 * math.pi ** 2 * n) ** (1 / 3) / me
    return tidy({"conductivity (S/m)": sigma, "resistivity (Ω m)": 1 / sigma, "relaxation time (s)": tau,
                 "mobility (m²/(V s))": e * tau / me, "mean free path (m)": vf * tau})


# ---------------------------------------------------------------------------- nuclear

@physics_operation("university", "Nuclear and particle physics", 'semi_empirical_mass(26, 56)')
def semi_empirical_mass(z, a):
    """
    The liquid-drop model (Bethe-Weizsäcker formula): B = a_V A - a_S A^(2/3) - a_C Z(Z-1)/A^(1/3) -
    a_A (A-2Z)²/A ± δ, with a_V 15.75, a_S 17.8, a_C 0.711, a_A 23.7 and a_P 11.18 MeV; also the most stable Z
    for this A.

    Inputs:
        z (int): Protons.
        a (int): Nucleons.

    Returns:
        dict: {"binding energy (MeV)", "per nucleon (MeV)", "terms (MeV)", "most stable Z for this A"}.
    """
    zz = integer(z, "z", minimum=1, maximum=130)
    aa = integer(a, "a", minimum=max(zz, 2), maximum=350)
    av, as_, ac, aa_, ap = 15.75, 17.8, 0.711, 23.7, 11.18
    terms = {"volume": av * aa, "surface": -as_ * aa ** (2 / 3), "Coulomb": -ac * zz * (zz - 1) / aa ** (1 / 3),
             "asymmetry": -aa_ * (aa - 2 * zz) ** 2 / aa}
    n = aa - zz
    pairing = ap / math.sqrt(aa) * (1 if zz % 2 == 0 and n % 2 == 0 else (-1 if zz % 2 and n % 2 else 0))
    terms["pairing"] = pairing
    b = sum(terms.values())
    stable = aa / (2 + ac * aa ** (2 / 3) / (2 * aa_))
    return tidy({"binding energy (MeV)": b, "per nucleon (MeV)": b / aa, "terms (MeV)": terms,
                 "most stable Z for this A": round(stable, 2)})


@physics_operation("university", "Nuclear and particle physics", 'decay_chain([1, 0.5], [100, 0], 2)')
def decay_chain(half_lives, initial, time):
    """
    A radioactive decay chain A → B → C → ... (the Bateman equations), solved exactly with a matrix
    exponential; the last member is taken as stable unless you give it a half-life too.

    Inputs:
        half_lives (list[float]):  Half-lives of the members in order (any one time unit); give one fewer than the
                                   members to make the last stable.
        initial (list[float]):     Starting amounts of every member.
        time (float):              Elapsed time (same unit).

    Returns:
        dict: {"amounts", "activities (per time unit)"}.
    """
    import numpy as np
    from scipy.linalg import expm
    amounts = number_list(initial, "initial", maximum=30)
    halves = number_list(half_lives, "half_lives", maximum=30)
    if len(halves) not in (len(amounts), len(amounts) - 1):
        raise ToolboxError("Give one half-life per member, or one fewer (the last member is then stable).")
    if any(h <= 0 for h in halves) or any(x < 0 for x in amounts):
        raise ToolboxError("Half-lives must be positive and amounts not negative.")
    lam = [math.log(2) / h for h in halves] + ([0.0] if len(halves) < len(amounts) else [])
    n = len(amounts)
    matrix = np.zeros((n, n))
    for i in range(n):
        matrix[i, i] = -lam[i]
        if i:
            matrix[i, i - 1] = lam[i - 1]
    result = expm(matrix * positive(time, "time", allow_zero=True)) @ np.array(amounts, dtype=float)
    return tidy({"amounts": result.tolist(), "activities (per time unit)": [l_ * x for l_, x in zip(lam, result)]})


@physics_operation("university", "Nuclear and particle physics", 'cyclotron(1.5, 0.5, particle="proton")')
def cyclotron(field, radius, particle="proton", mass=None, charge=None):
    """
    A cyclotron (non-relativistic): the orbit frequency f = qB / 2πm does not depend on speed, and the largest
    radius R sets the final kinetic energy q²B²R² / 2m.

    Inputs:
        field (float):            B, T.
        radius (float):           R of the dees, m.
        particle (str):           "proton", "deuteron", "alpha" or "electron" (or give mass and charge).
        mass (float | None):      kg.
        charge (float | None):    C.

    Returns:
        dict: {"frequency (Hz)", "final kinetic energy (MeV)", "final speed (fraction of c)", "relativistic"}.
    """
    b, r = positive(field, "field"), positive(radius, "radius")
    table = {"proton": (value("m_p"), value("e")), "deuteron": (value("m_d"), value("e")),
             "alpha": (value("m_alpha"), 2 * value("e")), "electron": (value("m_e"), value("e"))}
    if mass is not None and charge is not None:
        m, q = positive(mass, "mass"), abs(number(charge, "charge"))
    else:
        key = text(particle, "particle").lower()
        if key not in table:
            raise ToolboxError(f"Unknown particle '{particle}'. Choose one of: {', '.join(table)}.")
        m, q = table[key]
    ke = (q * b * r) ** 2 / (2 * m)
    beta = q * b * r / m / value("c")
    return tidy({"frequency (Hz)": q * b / (2 * math.pi * m), "final kinetic energy (MeV)": ke / _ev() / 1e6,
                 "final speed (fraction of c)": beta, "relativistic": beta > 0.1})
