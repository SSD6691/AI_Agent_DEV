"""
toolbox/physics/university_classical.py

University core physics without quantum mechanics (the "Classical mechanics", "Relativity", "Electromagnetism",
"Waves and optics" and "Other core areas" groups of the study roadmap's university stage).

Classical mechanics:  equations_of_motion, hamiltonian_from_lagrangian, poisson_bracket, normal_modes,
                      central_force_orbit, inertia_tensor, rotating_frame_forces
Relativity:           lorentz_transform, velocity_addition, invariant_mass, relativistic_doppler, threshold_energy
Electromagnetism:     field_from_potential, em_wave, waveguide_modes, skin_depth, larmor_radiation, image_charge
Optics:               coherence_length, gaussian_beam, fibre_optics, laser_photon_rate
Other core areas:     schwarzschild_radius, cosmology_basics, projectile_with_drag, orbit_simulation

Formulas (Lagrangians, potentials) are read by the maths library's safe parser, which never runs code. In a
Lagrangian write a velocity as the coordinate's name with "_dot" (x_dot, theta_dot). projectile_with_drag
without an angle tries every launch angle at once (a vectorised NumPy simulation) to find the best one.
"""

import math

from ..errors import ToolboxError
from ..maths._core import parse_expression, time_limited
from ._base import integer, number, number_list, physics_operation, pick, positive, sympy, text, tidy, vector
from .constants import ASTRONOMY, PLANETS, value


def _names(items, name, limit=6):
    """
    Check a list of coordinate names.

    Inputs:
        items (list[str] | str): Names such as ["x", "theta"] (or one name).
        name (str):              Name used in error messages.
        limit (int):             Most names allowed.

    Returns:
        list[str]: The names.
    """
    if isinstance(items, str):
        items = [items]
    if not isinstance(items, (list, tuple)) or not 1 <= len(items) <= limit:
        raise ToolboxError(f"'{name}' must be a list of 1-{limit} names.")
    out = [text(item, name) for item in items]
    if len(set(out)) != len(out):
        raise ToolboxError(f"'{name}' has a name twice.")
    return out


# ---------------------------------------------------------------------------- classical mechanics

@physics_operation("university", "Classical mechanics", 'equations_of_motion("m*l**2*theta_dot**2/2 + m*g*l*cos(theta)", '
                                                        '["theta"])')
@time_limited(20)
def equations_of_motion(lagrangian, coordinates):
    """
    Equations of motion from a Lagrangian L(q, q̇) by the Euler-Lagrange equations
    d/dt (∂L/∂q̇) - ∂L/∂q = 0, solved for the accelerations.

    Inputs:
        lagrangian (str):        L in terms of the coordinates and their velocities (name + "_dot"), e.g.
                                 "m*l**2*theta_dot**2/2 + m*g*l*cos(theta)" for a pendulum.
        coordinates (list[str]): The generalised coordinates, e.g. ["theta"] or ["x", "y"].

    Returns:
        dict: {"equations": [text], "accelerations": {"q_ddot": text}, "conjugate momenta": {"p_q": text}}.
    """
    sp = sympy()
    names = _names(coordinates, "coordinates")
    L = parse_expression(text(lagrangian, "lagrangian"))
    t = sp.Symbol("t")
    q_sym = {n: sp.Symbol(n) for n in names}
    v_sym = {n: sp.Symbol(f"{n}_dot") for n in names}
    funcs = {n: sp.Function(n)(t) for n in names}
    symbols = {s.name: s for s in L.free_symbols}
    q_sym = {n: symbols.get(n, q_sym[n]) for n in names}
    v_sym = {n: symbols.get(f"{n}_dot", v_sym[n]) for n in names}
    to_time = {}
    for n in names:
        to_time[v_sym[n]] = funcs[n].diff(t)
        to_time[q_sym[n]] = funcs[n]
    accel = {n: sp.Symbol(f"{n}_ddot") for n in names}
    back = {}
    for n in names:
        back[funcs[n].diff(t, 2)] = accel[n]
        back[funcs[n].diff(t)] = v_sym[n]
    equations, momenta = [], {}
    for n in names:
        dl_dv = sp.diff(L, v_sym[n])
        momenta[f"p_{n}"] = sp.sstr(sp.simplify(dl_dv))
        eq = sp.diff(dl_dv.subs(to_time), t) - sp.diff(L, q_sym[n]).subs(to_time)
        eq = eq.subs(back)
        eq = eq.subs({funcs[m]: q_sym[m] for m in names})
        equations.append(sp.simplify(eq))
    solved = sp.solve(equations, list(accel.values()), dict=True)
    accelerations = {f"{n}_ddot": sp.sstr(sp.simplify(solved[0][accel[n]])) for n in names} if solved else {}
    return {"equations": [f"{sp.sstr(e)} = 0" for e in equations], "accelerations": accelerations,
            "conjugate momenta": momenta}


@physics_operation("university", "Classical mechanics", 'hamiltonian_from_lagrangian("m*x_dot**2/2 - k*x**2/2", ["x"])')
@time_limited(20)
def hamiltonian_from_lagrangian(lagrangian, coordinates):
    """
    The Hamiltonian by a Legendre transform, H = Σ pᵢ q̇ᵢ - L with pᵢ = ∂L/∂q̇ᵢ, and Hamilton's equations
    q̇ = ∂H/∂p, ṗ = -∂H/∂q.

    Inputs:
        lagrangian (str):        L with velocities written name + "_dot".
        coordinates (list[str]): The coordinates.

    Returns:
        dict: {"hamiltonian", "momenta": {p: text}, "hamilton's equations": [text]}.
    """
    sp = sympy()
    names = _names(coordinates, "coordinates")
    L = parse_expression(text(lagrangian, "lagrangian"))
    symbols = {s.name: s for s in L.free_symbols}
    q = [symbols.get(n, sp.Symbol(n)) for n in names]
    v = [symbols.get(f"{n}_dot", sp.Symbol(f"{n}_dot")) for n in names]
    p = [sp.Symbol(f"p_{n}") for n in names]
    defs = [sp.Eq(pi, sp.diff(L, vi)) for pi, vi in zip(p, v)]
    solved = sp.solve(defs, v, dict=True)
    if not solved:
        raise ToolboxError("The velocities cannot be written in terms of the momenta (a singular Lagrangian).")
    sub = solved[0]
    H = sp.simplify((sum(pi * vi for pi, vi in zip(p, v)) - L).subs(sub))
    eqs = []
    for n, qi, pi in zip(names, q, p):
        eqs.append(f"{n}_dot = {sp.sstr(sp.simplify(sp.diff(H, pi)))}")
        eqs.append(f"p_{n}_dot = {sp.sstr(sp.simplify(-sp.diff(H, qi)))}")
    return {"hamiltonian": sp.sstr(H), "momenta": {sp.sstr(d.lhs): sp.sstr(d.rhs) for d in defs},
            "hamilton's equations": eqs}


@physics_operation("university", "Classical mechanics", 'poisson_bracket("x", "p_x", ["x"], ["p_x"])')
@time_limited(20)
def poisson_bracket(f, g, coordinates, momenta):
    """
    The Poisson bracket {f, g} = Σ (∂f/∂qᵢ ∂g/∂pᵢ - ∂f/∂pᵢ ∂g/∂qᵢ); {q, p} = 1, and a quantity is conserved when
    its bracket with H is zero.

    Inputs:
        f, g (str):              Functions of the coordinates and momenta.
        coordinates (list[str]): q names.
        momenta (list[str]):     p names, in the same order.

    Returns:
        dict: {"bracket", "zero"}.
    """
    sp = sympy()
    qs, ps = _names(coordinates, "coordinates"), _names(momenta, "momenta")
    if len(qs) != len(ps):
        raise ToolboxError("Give one momentum per coordinate.")
    F, Gx = parse_expression(text(f, "f")), parse_expression(text(g, "g"))
    lookup = {s.name: s for s in F.free_symbols | Gx.free_symbols}
    total = 0
    for qn, pn in zip(qs, ps):
        qv, pv = lookup.get(qn, sp.Symbol(qn)), lookup.get(pn, sp.Symbol(pn))
        total += sp.diff(F, qv) * sp.diff(Gx, pv) - sp.diff(F, pv) * sp.diff(Gx, qv)
    result = sp.simplify(total)
    return {"bracket": sp.sstr(result), "zero": result == 0}


@physics_operation("university", "Classical mechanics", 'normal_modes([[1, 0], [0, 1]], [[2, -1], [-1, 2]])')
def normal_modes(mass_matrix, stiffness_matrix):
    """
    Normal modes of small oscillations: solve K v = ω² M v (coupled pendulums, masses on springs, molecules).

    Inputs:
        mass_matrix (list[list[float]]):      M, symmetric and positive definite (kg).
        stiffness_matrix (list[list[float]]): K, symmetric (N/m).

    Returns:
        dict: {"angular frequencies (rad/s)", "frequencies (Hz)", "mode shapes": [[...]], "stable"}.
    """
    import numpy as np
    from scipy.linalg import eigh

    def square(rows, name):
        """
        Check a square symmetric matrix of numbers.

        Inputs:
            rows (list): The matrix.
            name (str):  Name used in error messages.

        Returns:
            numpy.ndarray: The matrix.
        """
        if not isinstance(rows, (list, tuple)) or not 1 <= len(rows) <= 50:
            raise ToolboxError(f"'{name}' must be a square matrix of size 1-50.")
        m = np.array([number_list(r, f"{name} row", minimum=len(rows), maximum=len(rows)) for r in rows], dtype=float)
        if not np.allclose(m, m.T):
            raise ToolboxError(f"'{name}' must be symmetric.")
        return m

    M, K = square(mass_matrix, "mass_matrix"), square(stiffness_matrix, "stiffness_matrix")
    if M.shape != K.shape:
        raise ToolboxError("The two matrices must be the same size.")
    try:
        w2, vecs = eigh(K, M)
    except np.linalg.LinAlgError:
        raise ToolboxError("The mass matrix must be positive definite.")
    shapes = []
    for k in range(vecs.shape[1]):
        v = vecs[:, k]
        biggest = v[np.argmax(np.abs(v))]
        shapes.append((v / biggest).tolist())
    omegas = [math.sqrt(x) if x > 0 else 0.0 for x in w2]
    return tidy({"angular frequencies (rad/s)": omegas, "frequencies (Hz)": [w / (2 * math.pi) for w in omegas],
                 "mode shapes": shapes, "stable": bool(all(x >= -1e-12 for x in w2))})


@physics_operation("university", "Classical mechanics", 'central_force_orbit(1, 1, energy=-0.25, angular_momentum=1)')
def central_force_orbit(mass, strength, energy, angular_momentum):
    """
    An orbit in an inverse-square attraction V = -k/r (planets, satellites, electrons in the Bohr picture):
    eccentricity e = √(1 + 2 E L² / (m k²)), shape, closest and farthest distances, semi-major axis and period.

    Inputs:
        mass (float):             Reduced mass m.
        strength (float):         k > 0 (G M m for gravity).
        energy (float):           Total energy E.
        angular_momentum (float): L > 0.
        (Any consistent units, e.g. SI.)

    Returns:
        dict: {"eccentricity", "shape", "semi-latus rectum", "closest distance", "farthest distance",
        "semi-major axis", "period"}.
    """
    m, k = positive(mass, "mass"), positive(strength, "strength")
    E, L = number(energy, "energy"), positive(angular_momentum, "angular_momentum")
    inside = 1 + 2 * E * L * L / (m * k * k)
    if inside < -1e-12:
        raise ToolboxError("No orbit has this energy and angular momentum (E is below the effective potential's minimum).")
    e = math.sqrt(max(inside, 0.0))
    p = L * L / (m * k)
    shape = "circle" if e < 1e-9 else ("ellipse" if e < 1 - 1e-12 else ("parabola" if abs(e - 1) <= 1e-12 else "hyperbola"))
    result = {"eccentricity": e, "shape": shape, "semi-latus rectum": p, "closest distance": p / (1 + e)}
    if e < 1:
        a = -k / (2 * E)
        result.update({"farthest distance": p / (1 - e), "semi-major axis": a,
                       "period": 2 * math.pi * math.sqrt(m * a ** 3 / k)})
    else:
        result["farthest distance"] = "∞ (unbound)"
    return tidy(result)


@physics_operation("university", "Classical mechanics", 'inertia_tensor([1, 1, 1], [[1, 0, 0], [0, 1, 0], [0, 0, 1]])')
def inertia_tensor(masses, positions, about_centre_of_mass=False):
    """
    The inertia tensor of point masses Iᵢⱼ = Σ m (r² δᵢⱼ - rᵢ rⱼ), its principal moments and principal axes.

    Inputs:
        masses (list[float]):            kg.
        positions (list[list[float]]):   3-D positions, m.
        about_centre_of_mass (bool):     True to use the centre of mass as the origin.

    Returns:
        dict: {"tensor (kg m²)", "principal moments (kg m²)", "principal axes", "origin"}.
    """
    import numpy as np
    ms = number_list(masses, "masses", maximum=10_000)
    if any(m <= 0 for m in ms) or not isinstance(positions, (list, tuple)) or len(positions) != len(ms):
        raise ToolboxError("Give a positive mass and a 3-D position for each point.")
    r = np.array([vector(p, f"positions[{i}]", sizes=(3,)) for i, p in enumerate(positions)])
    m = np.array(ms, dtype=float)
    origin = (m[:, None] * r).sum(axis=0) / m.sum() if about_centre_of_mass else np.zeros(3)
    r = r - origin
    tensor = np.zeros((3, 3))
    for mi, ri in zip(m, r):
        tensor += mi * (np.dot(ri, ri) * np.eye(3) - np.outer(ri, ri))
    moments, axes = np.linalg.eigh(tensor)
    return tidy({"tensor (kg m²)": tensor.tolist(), "principal moments (kg m²)": moments.tolist(),
                 "principal axes": axes.T.tolist(), "origin": origin.tolist()})


@physics_operation("university", "Classical mechanics", 'rotating_frame_forces(1, [0, 0, 7.29e-5], [6.371e6, 0, 0], '
                                                        '[0, 100, 0])')
def rotating_frame_forces(mass, angular_velocity, position, velocity):
    """
    Fictitious forces seen in a rotating frame (the Earth): Coriolis -2m ω × v and centrifugal -m ω × (ω × r).

    Inputs:
        mass (float):                    kg.
        angular_velocity (list[float]):  ω vector, rad/s.
        position (list[float]):          r from the axis origin, m.
        velocity (list[float]):          v measured in the rotating frame, m/s.

    Returns:
        dict: {"Coriolis force (N)", "centrifugal force (N)", "sizes (N)"}.
    """
    import numpy as np
    m = positive(mass, "mass")
    w = np.array(vector(angular_velocity, "angular_velocity", sizes=(3,)))
    r, v = np.array(vector(position, "position", sizes=(3,))), np.array(vector(velocity, "velocity", sizes=(3,)))
    coriolis = -2 * m * np.cross(w, v)
    centrifugal = -m * np.cross(w, np.cross(w, r))
    return tidy({"Coriolis force (N)": coriolis.tolist(), "centrifugal force (N)": centrifugal.tolist(),
                 "sizes (N)": {"Coriolis": float(np.linalg.norm(coriolis)),
                               "centrifugal": float(np.linalg.norm(centrifugal))}})


# ---------------------------------------------------------------------------- relativity

def _beta(speed):
    """
    A speed as a fraction of c (numbers below 1 are fractions already; others are m/s).

    Inputs:
        speed (float): v.

    Returns:
        float: β, |β| < 1.
    """
    v = number(speed, "speed")
    beta = v if abs(v) < 1 else v / value("c")
    if abs(beta) >= 1:
        raise ToolboxError("The speed must be below the speed of light.")
    return beta


@physics_operation("university", "Relativity", 'lorentz_transform(1e-6, 100, 0.6)')
def lorentz_transform(time, position, speed):
    """
    Lorentz transformation of an event (t, x) into a frame moving at v along x: t' = γ(t - v x / c²),
    x' = γ(x - v t); the spacetime interval c²t² - x² is the same in both.

    Inputs:
        time (float):     t, s.
        position (float): x, m.
        speed (float):    v as a fraction of c (below 1) or in m/s.

    Returns:
        dict: {"t' (s)", "x' (m)", "gamma", "interval c²t² - x² (m²)", "interval kind"}.
    """
    c = value("c")
    t, x, beta = number(time, "time"), number(position, "position"), _beta(speed)
    v = beta * c
    gamma = 1 / math.sqrt(1 - beta * beta)
    t2, x2 = gamma * (t - v * x / c ** 2), gamma * (x - v * t)
    interval = (c * t) ** 2 - x * x
    kind = "timelike" if interval > 1e-12 * max(1.0, x * x) else ("spacelike" if interval < -1e-12 * max(1.0, x * x)
                                                                    else "lightlike")
    return tidy({"t' (s)": t2, "x' (m)": x2, "gamma": gamma, "interval c²t² - x² (m²)": interval, "interval kind": kind})


@physics_operation("university", "Relativity", 'velocity_addition(0.6, 0.7)')
def velocity_addition(velocity, frame_speed):
    """
    Relativistic addition of velocities u = (u' + v) / (1 + u' v / c²) - never more than c.

    Inputs:
        velocity (float):    u' in the moving frame (fraction of c, or m/s).
        frame_speed (float): v of that frame (fraction of c, or m/s).

    Returns:
        dict: {"result (fraction of c)", "result (m/s)", "classical sum (fraction of c)"}.
    """
    u, v = _beta(velocity), _beta(frame_speed)
    w = (u + v) / (1 + u * v)
    return tidy({"result (fraction of c)": w, "result (m/s)": w * value("c"), "classical sum (fraction of c)": u + v})


@physics_operation("university", "Relativity", 'invariant_mass([[938.272, [0, 0, 1000]], [938.272, [0, 0, 0]]])')
def invariant_mass(particles):
    """
    Invariant (rest) mass of a system of particles, M c² = √(E² - p² c²) in MeV units, and the speed of its
    centre-of-momentum frame - how particle physicists find a new particle from its decay products.

    Inputs:
        particles (list[[mass, [px, py, pz]]]): Each particle's mass (MeV/c²) and momentum (MeV/c).

    Returns:
        dict: {"invariant mass (MeV/c²)", "total energy (MeV)", "total momentum (MeV/c)",
        "centre-of-momentum speed (fraction of c)"}.
    """
    if not isinstance(particles, (list, tuple)) or not particles:
        raise ToolboxError("'particles' must be a list of [mass, [px, py, pz]].")
    energy, momentum = 0.0, [0.0, 0.0, 0.0]
    for i, item in enumerate(particles):
        if not isinstance(item, (list, tuple)) or len(item) != 2:
            raise ToolboxError(f"'particles[{i}]' must be [mass, [px, py, pz]].")
        m = positive(item[0], f"particles[{i}] mass", allow_zero=True)
        p = vector(item[1], f"particles[{i}] momentum", sizes=(3,))
        energy += math.sqrt(m * m + sum(c * c for c in p))
        momentum = [a + b for a, b in zip(momentum, p)]
    p_total = math.sqrt(sum(c * c for c in momentum))
    return tidy({"invariant mass (MeV/c²)": math.sqrt(max(energy ** 2 - p_total ** 2, 0.0)), "total energy (MeV)": energy,
                 "total momentum (MeV/c)": p_total, "centre-of-momentum speed (fraction of c)": p_total / energy})


@physics_operation("university", "Relativity", 'relativistic_doppler(656.3e-9, 0.1, approaching=False)')
def relativistic_doppler(wavelength, speed, approaching=True):
    """
    The relativistic Doppler effect for light along the line of sight: λ_observed = λ √((1 + β)/(1 - β)) when
    the source moves away (redshift), the inverse when it approaches.

    Inputs:
        wavelength (float):   Emitted wavelength, m.
        speed (float):        Source speed (fraction of c, or m/s).
        approaching (bool):   True if the source comes towards us.

    Returns:
        dict: {"observed wavelength (m)", "redshift z", "frequency ratio (observed/emitted)"}.
    """
    lam = positive(wavelength, "wavelength")
    beta = abs(_beta(speed))
    factor = math.sqrt((1 + beta) / (1 - beta))
    observed = lam / factor if approaching else lam * factor
    return tidy({"observed wavelength (m)": observed, "redshift z": observed / lam - 1,
                 "frequency ratio (observed/emitted)": lam / observed})


@physics_operation("university", "Relativity", 'threshold_energy(938.272, 938.272, 4 * 938.272)')
def threshold_energy(beam_mass, target_mass, products_mass):
    """
    Threshold for a reaction with a beam hitting a target at rest: the beam's total energy must reach
    E = (M² - m_b² - m_t²) / (2 m_t) in mass units (M = total mass of the products). Antiprotons from p + p:
    6 m_p of kinetic energy.

    Inputs:
        beam_mass (float):     MeV/c².
        target_mass (float):   MeV/c².
        products_mass (float): Sum of the products' masses, MeV/c².

    Returns:
        dict: {"threshold total energy (MeV)", "threshold kinetic energy (MeV)", "colliding-beam kinetic energy each (MeV)"}.
    """
    mb, mt = positive(beam_mass, "beam_mass", allow_zero=True), positive(target_mass, "target_mass")
    big = positive(products_mass, "products_mass")
    if big <= mb + mt:
        return {"threshold total energy (MeV)": mb, "threshold kinetic energy (MeV)": 0.0,
                "note": "no threshold: the products are lighter than the beam and target"}
    total = (big ** 2 - mb ** 2 - mt ** 2) / (2 * mt)
    return tidy({"threshold total energy (MeV)": total, "threshold kinetic energy (MeV)": total - mb,
                 "colliding-beam kinetic energy each (MeV)": (big - mb - mt) / 2 if math.isclose(mb, mt) else None})


# ---------------------------------------------------------------------------- electromagnetism

@physics_operation("university", "Electromagnetism", 'field_from_potential("q/(4*pi*epsilon_0*sqrt(x**2+y**2+z**2))")')
@time_limited(20)
def field_from_potential(potential, point=None, variables=("x", "y", "z")):
    """
    Electric field from a potential, E = -∇V; also ∇²V and the charge density ρ = -ε₀ ∇²V (Poisson's equation;
    zero where Laplace's equation holds).

    Inputs:
        potential (str):            V(x, y, z), e.g. "x**2 - y**2" or "k*q/sqrt(x**2+y**2+z**2)".
        point (list[float] | None): Where to evaluate (only if V has no other symbols).
        variables (list[str]):      The coordinate names (default x, y, z).

    Returns:
        dict: {"field": [Ex, Ey, Ez] as text, "laplacian", "charge density", "field at the point"}.
    """
    sp = sympy()
    names = _names(list(variables), "variables", limit=3)
    V = parse_expression(text(potential, "potential"))
    lookup = {s.name: s for s in V.free_symbols}
    coords = [lookup.get(n, sp.Symbol(n)) for n in names]
    field = [sp.simplify(-sp.diff(V, c)) for c in coords]
    lap = sp.simplify(sum(sp.diff(V, c, 2) for c in coords))
    result = {"field": [sp.sstr(f) for f in field], "laplacian": sp.sstr(lap),
              "charge density": "0 (Laplace's equation holds)" if lap == 0 else sp.sstr(sp.simplify(-sp.Symbol("epsilon_0") * lap))}
    if point is not None:
        p = vector(point, "point", sizes=(len(names),))
        subs = dict(zip(coords, p))
        try:
            result["field at the point"] = [float(f.subs(subs)) for f in field]
        except TypeError:
            raise ToolboxError("To evaluate at a point the potential may only use the coordinates (put numbers in).")
    return tidy(result)


@physics_operation("university", "Electromagnetism", 'em_wave(intensity=1361)')
def em_wave(intensity=None, electric_amplitude=None, reflect=False):
    """
    A plane electromagnetic wave in vacuum: B₀ = E₀ / c, intensity I = ½ c ε₀ E₀², energy density I / c and
    radiation pressure I / c (absorbed) or 2I / c (reflected). Sunlight at the Earth is about 1361 W/m².

    Inputs:
        intensity (float | None):          W/m².
        electric_amplitude (float | None): E₀, V/m.
        reflect (bool):                    True for a perfectly reflecting surface.

    Returns:
        dict: {"E amplitude (V/m)", "B amplitude (T)", "intensity (W/m²)", "energy density (J/m³)",
        "radiation pressure (Pa)"}.
    """
    c, eps = value("c"), value("epsilon_0")
    if (intensity is None) == (electric_amplitude is None):
        raise ToolboxError("Give the intensity or the electric-field amplitude (one of them).")
    if intensity is not None:
        i = positive(intensity, "intensity")
        e0 = math.sqrt(2 * i / (c * eps))
    else:
        e0 = positive(electric_amplitude, "electric_amplitude")
        i = 0.5 * c * eps * e0 * e0
    return tidy({"E amplitude (V/m)": e0, "B amplitude (T)": e0 / c, "intensity (W/m²)": i,
                 "energy density (J/m³)": i / c, "radiation pressure (Pa)": (2 if reflect else 1) * i / c})


@physics_operation("university", "Electromagnetism", 'waveguide_modes(0.02286, 0.01016)')
def waveguide_modes(width, height, count=6, relative_permittivity=1.0):
    """
    Cut-off frequencies of a hollow rectangular waveguide, f_c = (c / 2√εᵣ) √((m/a)² + (n/b)²): TE_mn for
    m, n ≥ 0 (not both 0), TM_mn for m, n ≥ 1. Below the lowest cut-off (TE₁₀ when a > b) nothing propagates.

    Inputs:
        width (float):                 a, m (the longer side; WR-90 is 22.86 mm × 10.16 mm).
        height (float):                b, m.
        count (int):                   Modes to list (1-30).
        relative_permittivity (float): εᵣ of the filling.

    Returns:
        dict: {"modes": [{"mode", "cut-off (Hz)"}], "single-mode band (Hz)"}.
    """
    a, b = positive(width, "width"), positive(height, "height")
    n_modes = integer(count, "count", minimum=1, maximum=30)
    v = value("c") / math.sqrt(positive(relative_permittivity, "relative_permittivity"))
    modes = []
    for m in range(0, 8):
        for n in range(0, 8):
            if m == 0 and n == 0:
                continue
            fc = v / 2 * math.hypot(m / a, n / b)
            modes.append((fc, f"TE{m}{n}"))
            if m and n:
                modes.append((fc, f"TM{m}{n}"))
    modes.sort()
    listed = [{"mode": name, "cut-off (Hz)": fc} for fc, name in modes[:n_modes]]
    return tidy({"modes": listed, "single-mode band (Hz)": [modes[0][0], modes[1][0]]})


@physics_operation("university", "Electromagnetism", 'skin_depth(1.68e-8, 50)')
def skin_depth(resistivity, frequency, relative_permeability=1.0):
    """
    How far an AC field gets into a conductor: δ = √(2ρ / (ω μ)) - copper at 50 Hz about 9 mm, at 1 GHz about
    2 μm.

    Inputs:
        resistivity (float):           Ω m.
        frequency (float):             Hz.
        relative_permeability (float): μᵣ (default 1).

    Returns:
        dict: {"skin depth (m)"}.
    """
    rho, f = positive(resistivity, "resistivity"), positive(frequency, "frequency")
    mu = value("mu_0") * positive(relative_permeability, "relative_permeability")
    return tidy({"skin depth (m)": math.sqrt(2 * rho / (2 * math.pi * f * mu))})


@physics_operation("university", "Electromagnetism", 'larmor_radiation(1.602176634e-19, 1e20)')
def larmor_radiation(charge, acceleration):
    """
    Power radiated by an accelerating charge (Larmor formula, non-relativistic): P = q² a² / (6π ε₀ c³).

    Inputs:
        charge (float):       C.
        acceleration (float): m/s².

    Returns:
        dict: {"power (W)"}.
    """
    q, a = number(charge, "charge"), positive(acceleration, "acceleration")
    return tidy({"power (W)": q * q * a * a / (6 * math.pi * value("epsilon_0") * value("c") ** 3)})


@physics_operation("university", "Electromagnetism", 'image_charge("plane", 1e-9, 0.1)')
def image_charge(kind, charge, distance, radius=None):
    """
    The method of images: a charge q a distance d from an earthed conducting plane sees an image -q at -d; near
    an earthed sphere of radius R the image is -qR/d at R²/d from the centre.

    Inputs:
        kind (str):            "plane" or "sphere".
        charge (float):        C.
        distance (float):      d from the plane, or from the sphere's centre (d > R), m.
        radius (float | None): R, m (sphere).

    Returns:
        dict: {"image charge (C)", "image position (m)", "force (N)", "kind of force"}.
    """
    shape = pick(("plane", "sphere"), kind, "kind")
    q, d = number(charge, "charge"), positive(distance, "distance")
    k = 1 / (4 * math.pi * value("epsilon_0"))
    if shape == "plane":
        image, where = -q, -d
        separation = 2 * d
    else:
        r = positive(radius, "radius")
        if d <= r:
            raise ToolboxError("The charge must be outside the sphere (distance > radius).")
        image, where = -q * r / d, r * r / d
        separation = d - where
    force = k * q * image / separation ** 2
    return tidy({"image charge (C)": image, "image position (m)": where, "force (N)": abs(force),
                 "kind of force": "attraction towards the conductor" if force < 0 else "none"})


# ---------------------------------------------------------------------------- optics

@physics_operation("university", "Waves and optics", 'coherence_length(633e-9, 0.002e-9)')
def coherence_length(wavelength, bandwidth):
    """
    Coherence length L ≈ λ² / Δλ and time L / c: how far apart two paths can be and still interfere (a laser
    reaches metres, white light about a micrometre).

    Inputs:
        wavelength (float): λ, m.
        bandwidth (float):  Δλ, m.

    Returns:
        dict: {"coherence length (m)", "coherence time (s)", "frequency bandwidth (Hz)"}.
    """
    lam, dl = positive(wavelength, "wavelength"), positive(bandwidth, "bandwidth")
    length = lam * lam / dl
    return tidy({"coherence length (m)": length, "coherence time (s)": length / value("c"),
                 "frequency bandwidth (Hz)": value("c") * dl / lam ** 2})


@physics_operation("university", "Waves and optics", 'gaussian_beam(1e-3, 633e-9, 10)')
def gaussian_beam(waist, wavelength, distance):
    """
    A Gaussian laser beam: Rayleigh range z_R = π w₀² / λ, width w(z) = w₀ √(1 + (z/z_R)²), wavefront radius
    R(z) = z (1 + (z_R/z)²), far-field divergence θ = λ / (π w₀) and the Gouy phase.

    Inputs:
        waist (float):      w₀, m (radius at the narrowest point).
        wavelength (float): m.
        distance (float):   z from the waist, m.

    Returns:
        dict: {"Rayleigh range (m)", "beam radius (m)", "wavefront radius (m)", "divergence (rad)", "Gouy phase (rad)"}.
    """
    w0, lam, z = positive(waist, "waist"), positive(wavelength, "wavelength"), number(distance, "distance")
    zr = math.pi * w0 * w0 / lam
    return tidy({"Rayleigh range (m)": zr, "beam radius (m)": w0 * math.sqrt(1 + (z / zr) ** 2),
                 "wavefront radius (m)": "∞" if z == 0 else z * (1 + (zr / z) ** 2),
                 "divergence (rad)": lam / (math.pi * w0), "Gouy phase (rad)": math.atan(z / zr)})


@physics_operation("university", "Waves and optics", 'fibre_optics(1.48, 1.46, core_radius=4.1e-6, wavelength=1.55e-6)')
def fibre_optics(core_index, cladding_index, core_radius=None, wavelength=None):
    """
    An optical fibre: numerical aperture NA = √(n₁² - n₂²), acceptance angle, critical angle, modal dispersion
    per km, and (with the core radius and wavelength) the V-number - single mode when V < 2.405.

    Inputs:
        core_index (float):           n₁.
        cladding_index (float):       n₂ < n₁.
        core_radius (float | None):   m.
        wavelength (float | None):    m.

    Returns:
        dict: {"numerical aperture", "acceptance half-angle (°)", "critical angle (°)",
        "modal dispersion (s/km)", "V number", "single mode"}.
    """
    n1, n2 = positive(core_index, "core_index"), positive(cladding_index, "cladding_index")
    if n2 >= n1:
        raise ToolboxError("The core's index must be higher than the cladding's.")
    na = math.sqrt(n1 * n1 - n2 * n2)
    result = {"numerical aperture": na, "acceptance half-angle (°)": math.degrees(math.asin(min(na, 1.0))),
              "critical angle (°)": math.degrees(math.asin(n2 / n1)),
              "modal dispersion (s/km)": n1 * (n1 - n2) / (n2 * value("c")) * 1000}
    if core_radius is not None and wavelength is not None:
        v = 2 * math.pi * positive(core_radius, "core_radius") / positive(wavelength, "wavelength") * na
        result.update({"V number": v, "single mode": v < 2.405})
    return tidy(result)


@physics_operation("university", "Waves and optics", 'laser_photon_rate(0.005, 633e-9)')
def laser_photon_rate(power, wavelength):
    """
    How many photons a light source sends out each second: N = P λ / (h c).

    Inputs:
        power (float):      W.
        wavelength (float): m.

    Returns:
        dict: {"photons per second", "photon energy (J)"}.
    """
    p, lam = positive(power, "power"), positive(wavelength, "wavelength")
    energy = value("h") * value("c") / lam
    return tidy({"photons per second": p / energy, "photon energy (J)": energy})


# ---------------------------------------------------------------------------- other core areas

@physics_operation("university", "Other core areas", 'schwarzschild_radius(solar_masses=10)')
def schwarzschild_radius(mass=None, solar_masses=None):
    """
    A black hole of mass M: event horizon r_s = 2GM/c², photon sphere 1.5 r_s, innermost stable circular orbit
    3 r_s, and the Hawking temperature ħc³ / (8πGMk).

    Inputs:
        mass (float | None):          kg.
        solar_masses (float | None):  M in solar masses.

    Returns:
        dict: {"mass (kg)", "Schwarzschild radius (m)", "photon sphere (m)", "ISCO (m)", "Hawking temperature (K)"}.
    """
    if (mass is None) == (solar_masses is None):
        raise ToolboxError("Give the mass in kg or in solar masses (one of them).")
    m = positive(mass, "mass") if mass is not None else positive(solar_masses, "solar_masses") * ASTRONOMY["M_sun"][0]
    G, c = value("G"), value("c")
    rs = 2 * G * m / c ** 2
    return tidy({"mass (kg)": m, "Schwarzschild radius (m)": rs, "photon sphere (m)": 1.5 * rs, "ISCO (m)": 3 * rs,
                 "Hawking temperature (K)": value("hbar") * c ** 3 / (8 * math.pi * G * m * value("k_B"))})


@physics_operation("university", "Other core areas", 'cosmology_basics(redshift=1100)')
def cosmology_basics(hubble_constant=67.4, redshift=None):
    """
    Basic cosmology from the Hubble constant: Hubble time 1/H₀, Hubble radius c/H₀ and the critical density
    3H₀²/(8πG); with a redshift, the scale factor a = 1/(1 + z) (the universe was that fraction of today's size).

    Inputs:
        hubble_constant (float): km/s per Mpc (default 67.4, Planck 2018).
        redshift (float | None): z.

    Returns:
        dict: {"Hubble time (billion years)", "Hubble radius (billion light years)", "critical density (kg/m³)",
        "critical density (protons per m³)", "scale factor", "temperature of the CMB then (K)"}.
    """
    h0 = positive(hubble_constant, "hubble_constant") * 1000 / (ASTRONOMY["pc"][0] * 1e6)      # in 1/s
    G, c = value("G"), value("c")
    rho = 3 * h0 * h0 / (8 * math.pi * G)
    result = {"Hubble time (billion years)": 1 / h0 / ASTRONOMY["year"][0] / 1e9,
              "Hubble radius (billion light years)": c / h0 / ASTRONOMY["ly"][0] / 1e9,
              "critical density (kg/m³)": rho, "critical density (protons per m³)": rho / value("m_p")}
    if redshift is not None:
        z = positive(redshift, "redshift", allow_zero=True)
        result.update({"scale factor": 1 / (1 + z), "temperature of the CMB then (K)": 2.7255 * (1 + z)})
    return tidy(result)


def _drag_run(speed, angles, mass, k, height, g, dt, max_steps):
    """
    Simulate projectiles with quadratic air drag for many launch angles at once (vectorised semi-implicit Euler
    with a final linear interpolation to the ground).

    Inputs:
        speed (float):        m/s.
        angles (numpy array): Launch angles, radians.
        mass (float):         kg.
        k (float):            ½ ρ C_d A, kg/m.
        height (float):       Launch height, m.
        g (float):            m/s².
        dt (float):           Time step, s.
        max_steps (int):      Step limit.

    Returns:
        tuple[numpy array, numpy array, numpy array]: (ranges, flight times, peak heights).
    """
    import numpy as np
    vx, vy = speed * np.cos(angles), speed * np.sin(angles)
    x, y = np.zeros_like(angles), np.full_like(angles, height)
    flying = np.ones(angles.shape, dtype=bool)
    ranges, times, peaks = np.zeros_like(angles), np.zeros_like(angles), np.full_like(angles, height)
    for step in range(1, max_steps + 1):
        v = np.hypot(vx, vy)
        ax, ay = -k / mass * v * vx, -g - k / mass * v * vy
        vx_new, vy_new = vx + ax * dt, vy + ay * dt
        x_new, y_new = x + vx_new * dt, y + vy_new * dt
        landed = flying & (y_new <= 0)
        if landed.any():
            frac = np.where(landed, y / np.where(y - y_new == 0, 1, y - y_new), 0)
            ranges = np.where(landed, x + frac * (x_new - x), ranges)
            times = np.where(landed, (step - 1 + frac) * dt, times)
            flying &= ~landed
        x, y, vx, vy = np.where(flying, x_new, x), np.where(flying, y_new, y), np.where(flying, vx_new, vx), \
            np.where(flying, vy_new, vy)
        peaks = np.maximum(peaks, np.where(flying, y, peaks))
        if not flying.any():
            break
    if flying.any():
        raise ToolboxError("The simulation ran out of steps before landing; use a bigger time step.")
    return ranges, times, peaks


@physics_operation("university", "Other core areas", 'projectile_with_drag(50, 45, 0.145, drag_coefficient=0.35, '
                                                     'area=0.0042)')
def projectile_with_drag(speed, angle=None, mass=1.0, drag_coefficient=0.47, area=0.01, air_density=1.225, height=0.0,
                         g=9.81, time_step=0.001):
    """
    A projectile with quadratic air resistance F = ½ ρ C_d A v² (computational physics: no formula exists), with
    the range in a vacuum for comparison. Without an angle it tries every angle from 1° to 89° at once and
    reports the best - always below 45° with drag.

    Inputs:
        speed (float):            m/s.
        angle (float | None):     Degrees (None = find the best angle).
        mass (float):             kg (a baseball is 0.145).
        drag_coefficient (float): C_d (sphere 0.47, baseball about 0.35).
        area (float):             Cross-section, m².
        air_density (float):      kg/m³ (default 1.225).
        height (float):           Launch height, m.
        g (float):                m/s².
        time_step (float):        s (default 0.001).

    Returns:
        dict: {"angle (°)", "range (m)", "flight time (s)", "peak height (m)", "range in vacuum (m)",
        "terminal speed (m/s)"} (+ "best angle (°)" when searching).
    """
    import numpy as np
    v0, m = positive(speed, "speed"), positive(mass, "mass")
    k = 0.5 * positive(air_density, "air_density", allow_zero=True) * positive(drag_coefficient, "drag_coefficient",
                                                                                allow_zero=True) * positive(area, "area")
    h, gg = positive(height, "height", allow_zero=True), positive(g, "g")
    dt = positive(time_step, "time_step")
    if dt > 0.1:
        raise ToolboxError("'time_step' must be at most 0.1 s.")
    vacuum_time = lambda th: (v0 * math.sin(th) + math.sqrt((v0 * math.sin(th)) ** 2 + 2 * gg * h)) / gg   # noqa: E731
    if angle is None:
        angles = np.radians(np.arange(1.0, 90.0, 1.0))
    else:
        a = number(angle, "angle")
        if not 0 < a < 90:
            raise ToolboxError("'angle' must be between 0 and 90 degrees.")
        angles = np.radians(np.array([a]))
    max_steps = int(min(2_000_000, 4 * max(vacuum_time(math.pi / 2), 1.0) / dt + 10))
    ranges, times, peaks = _drag_run(v0, angles, m, k, h, gg, dt, max_steps)
    best = int(np.argmax(ranges))
    theta = float(angles[best])
    result = {"angle (°)": math.degrees(theta), "range (m)": float(ranges[best]), "flight time (s)": float(times[best]),
              "peak height (m)": float(peaks[best]),
              "range in vacuum (m)": v0 * math.cos(theta) * vacuum_time(theta),
              "terminal speed (m/s)": math.sqrt(m * gg / k) if k else "∞"}
    if angle is None:
        result["best angle (°)"] = math.degrees(theta)
    return tidy(result, 6)


@physics_operation("university", "Other core areas", 'orbit_simulation([6.771e6, 0], [0, 7672], 5600)')
def orbit_simulation(position, velocity, duration, central_mass=None, body="earth", steps=20000):
    """
    Integrate a two-body orbit numerically with the velocity Verlet method (energy-conserving, the standard for
    orbits and molecular dynamics) and report how well energy and angular momentum stay constant.

    Inputs:
        position (list[float]):        [x, y] from the central body's centre, m.
        velocity (list[float]):        [vx, vy], m/s.
        duration (float):              s to simulate.
        central_mass (float | None):   kg (default: the body's mass).
        body (str):                    Central body from the fact sheet (default "earth").
        steps (int):                   Time steps (100-1,000,000).

    Returns:
        dict: {"final position (m)", "final velocity (m/s)", "closest distance (m)", "farthest distance (m)",
        "relative energy drift", "relative angular momentum drift", "crashed", "path": [[x, y]] (≤ 200 points)}.
    """
    import numpy as np
    r = np.array(vector(position, "position", sizes=(2,)))
    v = np.array(vector(velocity, "velocity", sizes=(2,)))
    t_total = positive(duration, "duration")
    n = integer(steps, "steps", minimum=100, maximum=1_000_000)
    if central_mass is not None:
        mass, radius = positive(central_mass, "central_mass"), 0.0
    else:
        key = text(body, "body").lower()
        if key not in PLANETS:
            raise ToolboxError(f"Unknown body '{body}'.")
        mass, radius = PLANETS[key][0], PLANETS[key][1]
    gm = value("G") * mass
    dt = t_total / n

    def accel(pos):
        """
        Gravitational acceleration towards the origin.

        Inputs:
            pos (numpy array): Position.

        Returns:
            numpy array: Acceleration.
        """
        d = math.hypot(pos[0], pos[1])
        return -gm * pos / d ** 3

    energy0 = 0.5 * v.dot(v) - gm / np.linalg.norm(r)
    l0 = r[0] * v[1] - r[1] * v[0]
    a = accel(r)
    rmin = rmax = float(np.linalg.norm(r))
    every = max(1, n // 200)
    path = [r.tolist()]
    crashed = False
    for step in range(1, n + 1):
        r = r + v * dt + 0.5 * a * dt * dt
        a_new = accel(r)
        v = v + 0.5 * (a + a_new) * dt
        a = a_new
        d = float(np.linalg.norm(r))
        rmin, rmax = min(rmin, d), max(rmax, d)
        if step % every == 0:
            path.append(r.tolist())
        if d < radius:
            crashed = True
            break
    energy = 0.5 * v.dot(v) - gm / np.linalg.norm(r)
    l1 = r[0] * v[1] - r[1] * v[0]
    return tidy({"final position (m)": r.tolist(), "final velocity (m/s)": v.tolist(), "closest distance (m)": rmin,
                 "farthest distance (m)": rmax, "relative energy drift": abs((energy - energy0) / energy0),
                 "relative angular momentum drift": abs((l1 - l0) / l0) if l0 else 0.0, "crashed": crashed,
                 "path": path}, 8)
