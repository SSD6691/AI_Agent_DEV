"""
toolbox/physics/electricity.py

Electricity and magnetism (the "Energy", "Electricity and magnetism", "Electricity" and "Magnetism" groups of
the study roadmap, primary to high school).

Circuits:     ohms_law, resistor_network, resistor_colour_code, circuit_solver (Kirchhoff's laws by nodal
              analysis), wheatstone_bridge, internal_resistance, electricity_cost, resistivity_wire
Electrostatics: coulomb_force, electric_field_potential, capacitor, capacitor_network, rc_circuit
Magnetism:    magnetic_force_charge, force_on_wire, magnetic_field, faraday_induction, transformer,
              ac_circuit, rl_circuit

resistor_network reads a small language instead of running code: numbers are resistances in ohms, "+" puts
parts in series and "||" in parallel, brackets group: "100 + (220 || 330)". All results are in SI units.
"""

import math
import re

from ..errors import ToolboxError
from ._base import integer, number, number_list, physics_operation, pick, positive, solve_missing, text, tidy, vector
from .constants import value


# ---------------------------------------------------------------------------- circuits

@physics_operation("middle", "Electricity and magnetism", 'ohms_law(voltage=12, current=0.5)')
def ohms_law(voltage=None, current=None, resistance=None):
    """
    Ohm's law V = I R; give any two and get the third, plus the power P = V I.

    Inputs:
        voltage (float | None):    V.
        current (float | None):    A.
        resistance (float | None): Ω.

    Returns:
        dict: {"solved_for", "voltage (V)", "current (A)", "resistance (Ω)", "power (W)"}.
    """
    result = solve_missing({"voltage": voltage, "current": current, "resistance": resistance},
                           lambda s: s["voltage"] - s["current"] * s["resistance"],
                           {"voltage": "V", "current": "A", "resistance": "Ω"})
    result["power (W)"] = tidy(result["voltage (V)"] * result["current (A)"])
    return result


_NETWORK_TOKEN = re.compile(r"\s*(\|\||\+|\(|\)|\d+(?:\.\d+)?(?:[eE][-+]?\d+)?\s*[kKM]?)")


@physics_operation("middle", "Electricity and magnetism", 'resistor_network("100 + (220 || 330)")')
def resistor_network(description):
    """
    Total resistance of a network of resistors written as text: "+" for series (R = R₁ + R₂), "||" for
    parallel (1/R = 1/R₁ + 1/R₂), brackets to group, and k / M suffixes ("4.7k").

    Inputs:
        description (str): For example "100 + (220 || 330)" or "(1k || 1k) + 2.2k".

    Returns:
        dict: {"total resistance (Ω)", "description"}.

    Raises:
        ToolboxError: If the text cannot be read.
    """
    source = text(description, "description")
    if len(source) > 300:
        raise ToolboxError("The description is too long (at most 300 characters).")
    tokens, position = [], 0
    while position < len(source):
        if not source[position:].strip():
            break
        match = _NETWORK_TOKEN.match(source, position)
        if not match:
            raise ToolboxError(f"Cannot read '{source[position:position + 10]}' - use numbers, +, || and brackets.")
        tokens.append(match.group(1).replace(" ", ""))
        position = match.end()
    index = 0

    def peek():
        """
        The next token.

        Inputs:
            None.

        Returns:
            str | None: The token.
        """
        return tokens[index] if index < len(tokens) else None

    def series():
        """
        Read parts joined by "+".

        Inputs:
            None.

        Returns:
            float: Ω.
        """
        nonlocal index
        total = parallel()
        while peek() == "+":
            index += 1
            total += parallel()
        return total

    def parallel():
        """
        Read parts joined by "||".

        Inputs:
            None.

        Returns:
            float: Ω.
        """
        nonlocal index
        parts = [atom()]
        while peek() == "||":
            index += 1
            parts.append(atom())
        if len(parts) == 1:
            return parts[0]
        if any(p == 0 for p in parts):
            return 0.0
        return 1 / sum(1 / p for p in parts)

    def atom():
        """
        Read a resistance or a bracket.

        Inputs:
            None.

        Returns:
            float: Ω.
        """
        nonlocal index
        token = peek()
        if token is None:
            raise ToolboxError("The description ends too early.")
        index += 1
        if token == "(":
            inside = series()
            if peek() != ")":
                raise ToolboxError("A bracket is not closed.")
            index += 1
            return inside
        if token in ("+", "||", ")"):
            raise ToolboxError(f"Unexpected '{token}'.")
        scale = {"k": 1e3, "K": 1e3, "M": 1e6}.get(token[-1], 1)
        return float(token.rstrip("kKM")) * scale

    total = series()
    if index != len(tokens):
        raise ToolboxError("Cannot read the whole description (check the brackets).")
    return tidy({"total resistance (Ω)": total, "description": source})


COLOURS = ["black", "brown", "red", "orange", "yellow", "green", "blue", "violet", "grey", "white"]
MULTIPLIERS = {**{c: 10 ** i for i, c in enumerate(COLOURS)}, "gold": 0.1, "silver": 0.01}
TOLERANCES = {"brown": 1, "red": 2, "green": 0.5, "blue": 0.25, "violet": 0.1, "grey": 0.05, "gold": 5, "silver": 10,
              "none": 20}


@physics_operation("middle", "Electricity and magnetism", 'resistor_colour_code(["yellow", "violet", "red", "gold"])')
def resistor_colour_code(bands):
    """
    Read a resistor's colour bands (4-band: two digits, multiplier, tolerance; 5-band: three digits, ...).

    Inputs:
        bands (list[str]): Colours from the end nearest the bands, e.g. ["yellow", "violet", "red", "gold"].

    Returns:
        dict: {"resistance (Ω)", "tolerance (%)", "range (Ω)"}.
    """
    if not isinstance(bands, (list, tuple)) or len(bands) not in (3, 4, 5):
        raise ToolboxError("Give 3, 4 or 5 colour bands.")
    colours = [text(b, "band").lower().replace("gray", "grey") for b in bands]
    digit_count = 3 if len(colours) == 5 else 2
    digits, rest = colours[:digit_count], colours[digit_count:]
    for c in digits:
        if c not in COLOURS:
            raise ToolboxError(f"'{c}' is not a digit colour ({', '.join(COLOURS)}).")
    if rest[0] not in MULTIPLIERS:
        raise ToolboxError(f"'{rest[0]}' is not a multiplier colour.")
    tolerance_colour = rest[1] if len(rest) > 1 else "none"
    if tolerance_colour not in TOLERANCES:
        raise ToolboxError(f"'{tolerance_colour}' is not a tolerance colour ({', '.join(TOLERANCES)}).")
    ohms = int("".join(str(COLOURS.index(c)) for c in digits)) * MULTIPLIERS[rest[0]]
    tol = TOLERANCES[tolerance_colour]
    return tidy({"resistance (Ω)": ohms, "tolerance (%)": tol, "range (Ω)": [ohms * (1 - tol / 100), ohms * (1 + tol / 100)]})


@physics_operation("high", "Electricity", 'circuit_solver([[1, 0, 100], [1, 2, 200], [2, 0, 300]], '
                                          'sources=[[1, 0, 10]])')
def circuit_solver(resistors, sources=None, current_sources=None):
    """
    Solve a DC circuit of resistors, voltage sources and current sources with Kirchhoff's laws (modified nodal
    analysis). Node 0 is earth (0 V); number the other junctions 1, 2, 3 ...

    Inputs:
        resistors (list[[node_a, node_b, ohms]]):          Each resistor and the two nodes it joins.
        sources (list[[node_plus, node_minus, volts]]):    Ideal batteries / supplies (the + terminal first).
        current_sources (list[[node_from, node_to, amps]]): Current pushed from one node to another through the
                                                           source.

    Returns:
        dict: {"node voltages (V)": {node: V}, "resistor currents (A)": [{"between", "current (A)", "power (W)"}],
        "source currents (A)": [...], "total power supplied (W)"} - a resistor's current flows from its first
        node to its second when positive.

    Raises:
        ToolboxError: If the circuit has no unique solution (e.g. a floating part or a loop of only batteries).
    """
    import numpy as np

    def rows(items, name):
        """
        Check a list of [node, node, value] elements.

        Inputs:
            items (list): The elements.
            name (str):   Name used in error messages.

        Returns:
            list[tuple[int, int, float]]: The elements.
        """
        if items is None:
            return []
        if not isinstance(items, (list, tuple)) or len(items) > 500:
            raise ToolboxError(f"'{name}' must be a list of at most 500 [node, node, value] items.")
        checked = []
        for i, item in enumerate(items):
            if not isinstance(item, (list, tuple)) or len(item) != 3:
                raise ToolboxError(f"'{name}[{i}]' must be [node, node, value].")
            a, b = integer(item[0], f"{name}[{i}] node", minimum=0), integer(item[1], f"{name}[{i}] node", minimum=0)
            if a == b:
                raise ToolboxError(f"'{name}[{i}]' joins a node to itself.")
            checked.append((a, b, float(number(item[2], f"{name}[{i}] value"))))
        return checked

    res, vs, cs = rows(resistors, "resistors"), rows(sources, "sources"), rows(current_sources, "current_sources")
    if not res and not vs:
        raise ToolboxError("Give at least one resistor or source.")
    if any(r <= 0 for _, _, r in res):
        raise ToolboxError("Every resistance must be greater than zero (a wire is a very small resistance).")
    nodes = sorted({n for a, b, _ in res + vs + cs for n in (a, b)} - {0})
    if 0 not in {n for a, b, _ in res + vs + cs for n in (a, b)}:
        raise ToolboxError("Connect something to node 0 (earth).")
    index = {n: i for i, n in enumerate(nodes)}
    size = len(nodes) + len(vs)
    A = np.zeros((size, size))
    z = np.zeros(size)
    for a, b, r in res:
        g = 1 / r
        for p, q in ((a, b), (b, a)):
            if p:
                A[index[p], index[p]] += g
                if q:
                    A[index[p], index[q]] -= g
    for a, b, amps in cs:
        if a:
            z[index[a]] -= amps
        if b:
            z[index[b]] += amps
    for k, (plus, minus, volts) in enumerate(vs):
        row = len(nodes) + k
        if plus:
            A[index[plus], row] += 1
            A[row, index[plus]] += 1
        if minus:
            A[index[minus], row] -= 1
            A[row, index[minus]] -= 1
        z[row] = volts
    if np.linalg.matrix_rank(A) < size:
        raise ToolboxError("This circuit has no unique solution: check for parts not connected to the rest, or a "
                           "loop made only of voltage sources.")
    solution = np.linalg.solve(A, z)
    volt = {0: 0.0, **{n: float(solution[index[n]]) for n in nodes}}
    resistor_rows = [{"between": [a, b], "resistance (Ω)": r, "current (A)": (volt[a] - volt[b]) / r,
                      "power (W)": (volt[a] - volt[b]) ** 2 / r} for a, b, r in res]
    source_rows = []
    supplied = 0.0
    for k, (plus, minus, volts) in enumerate(vs):
        current = -float(solution[len(nodes) + k])          # current leaving the + terminal into the circuit
        supplied += volts * current
        source_rows.append({"between": [plus, minus], "voltage (V)": volts, "current out of + (A)": current,
                            "power supplied (W)": volts * current})
    for a, b, amps in cs:
        supplied += amps * (volt[b] - volt[a])
    return tidy({"node voltages (V)": {str(n): v for n, v in sorted(volt.items())}, "resistor currents (A)": resistor_rows,
                 "source currents (A)": source_rows, "total power supplied (W)": supplied})


@physics_operation("high", "Electricity", 'wheatstone_bridge(100, 200, 50)')
def wheatstone_bridge(p, q, r, s=None):
    """
    The Wheatstone bridge (and metre bridge): balanced when P/Q = R/S, so the unknown S = R Q / P.

    Inputs:
        p, q, r (float): Ω.
        s (float | None): Ω; leave out to find the value that balances.

    Returns:
        dict: {"balancing S (Ω)", "balanced"}.
    """
    p_, q_, r_ = positive(p, "p"), positive(q, "q"), positive(r, "r")
    needed = r_ * q_ / p_
    result = {"balancing S (Ω)": needed}
    if s is not None:
        result["balanced"] = math.isclose(positive(s, "s"), needed, rel_tol=1e-9)
    return tidy(result)


@physics_operation("high", "Electricity", 'internal_resistance(12, 0.5, 5.5)')
def internal_resistance(emf, internal, load):
    """
    A cell with EMF ε and internal resistance r driving a load R: I = ε / (R + r), terminal voltage ε - I r;
    the load gets the most power when R = r.

    Inputs:
        emf (float):      V.
        internal (float): r, Ω.
        load (float):     R, Ω.

    Returns:
        dict: {"current (A)", "terminal voltage (V)", "lost volts (V)", "power in load (W)", "efficiency (%)",
        "maximum power possible (W)"}.
    """
    e, r = positive(emf, "emf"), positive(internal, "internal", allow_zero=True)
    big_r = positive(load, "load", allow_zero=True)
    if r + big_r == 0:
        raise ToolboxError("A short circuit with no internal resistance would draw infinite current.")
    i = e / (big_r + r)
    result = {"current (A)": i, "terminal voltage (V)": e - i * r, "lost volts (V)": i * r,
              "power in load (W)": i * i * big_r, "efficiency (%)": big_r / (big_r + r) * 100}
    if r:
        result["maximum power possible (W)"] = e * e / (4 * r)
    return tidy(result)


@physics_operation("primary", "Energy", 'electricity_cost(2000, 1.5, 8, days=30)')
def electricity_cost(power, hours_per_day, price_per_kwh, days=1):
    """
    Energy used and its cost: kWh = kW × hours (the "units" on an electricity bill).

    Inputs:
        power (float):          The appliance's power, W.
        hours_per_day (float):  Hours used each day.
        price_per_kwh (float):  Price of one kWh (one unit), any currency.
        days (int):             Number of days (default 1).

    Returns:
        dict: {"energy (kWh)", "energy (J)", "cost"}.
    """
    kwh = positive(power, "power") / 1000 * positive(hours_per_day, "hours_per_day", allow_zero=True) * \
        integer(days, "days", minimum=1, maximum=100_000)
    return tidy({"energy (kWh)": kwh, "energy (J)": kwh * 3.6e6,
                 "cost": round(kwh * positive(price_per_kwh, "price_per_kwh", allow_zero=True), 2)})


RESISTIVITY = {"silver": 1.59e-8, "copper": 1.68e-8, "gold": 2.44e-8, "aluminium": 2.65e-8, "tungsten": 5.6e-8,
               "iron": 9.71e-8, "nichrome": 1.10e-6, "constantan": 4.9e-7, "graphite": 3.5e-5}


@physics_operation("high", "Electricity", 'resistivity_wire(2, 0.5e-3, material="copper")')
def resistivity_wire(length, diameter, resistivity=None, material=None):
    """
    Resistance of a wire R = ρ L / A with A = π d² / 4.

    Inputs:
        length (float):             m.
        diameter (float):           m.
        resistivity (float | None): Ω m (or give material).
        material (str | None):      silver, copper, gold, aluminium, tungsten, iron, nichrome, constantan, graphite.

    Returns:
        dict: {"resistance (Ω)", "cross-section (m²)", "resistivity used (Ω m)"}.
    """
    if resistivity is not None:
        rho = positive(resistivity, "resistivity")
    else:
        key = text(material or "", "material").lower()
        if key not in RESISTIVITY:
            raise ToolboxError(f"Unknown material '{material}'. Known: {', '.join(RESISTIVITY)}.")
        rho = RESISTIVITY[key]
    area = math.pi * positive(diameter, "diameter") ** 2 / 4
    return tidy({"resistance (Ω)": rho * positive(length, "length") / area, "cross-section (m²)": area,
                 "resistivity used (Ω m)": rho})


# ---------------------------------------------------------------------------- electrostatics

def _charges(charges):
    """
    Check a list of point charges [q, [x, y(, z)]].

    Inputs:
        charges (list): [[charge in C, position in m], ...].

    Returns:
        list[tuple[float, list[float]]]: The charges with 3-D positions.
    """
    if not isinstance(charges, (list, tuple)) or not 1 <= len(charges) <= 200:
        raise ToolboxError("'charges' must be a list of 1-200 [charge, position] pairs.")
    rows = []
    for i, item in enumerate(charges):
        if not isinstance(item, (list, tuple)) or len(item) != 2:
            raise ToolboxError(f"'charges[{i}]' must be [charge, [x, y]] or [charge, [x, y, z]].")
        q = float(number(item[0], f"charges[{i}] charge"))
        p = vector(item[1], f"charges[{i}] position")
        rows.append((q, p + [0.0] * (3 - len(p))))
    return rows


@physics_operation("high", "Electricity", 'coulomb_force(2e-6, -3e-6, 0.05)')
def coulomb_force(charge_1, charge_2, distance, relative_permittivity=1.0):
    """
    Coulomb's law F = k q₁ q₂ / r² (k = 1/4πε₀ ≈ 8.99 × 10⁹ N m²/C²): attractive for opposite charges.

    Inputs:
        charge_1, charge_2 (float):    C.
        distance (float):              m.
        relative_permittivity (float): εᵣ of the medium (default 1, vacuum; water about 80).

    Returns:
        dict: {"force (N)", "kind", "potential energy (J)"}.
    """
    q1, q2 = number(charge_1, "charge_1"), number(charge_2, "charge_2")
    r, er = positive(distance, "distance"), positive(relative_permittivity, "relative_permittivity")
    k = 1 / (4 * math.pi * value("epsilon_0") * er)
    f = k * q1 * q2 / r ** 2
    return tidy({"force (N)": abs(f), "kind": "repulsive" if f > 0 else ("attractive" if f < 0 else "none"),
                 "potential energy (J)": k * q1 * q2 / r})


@physics_operation("high", "Electricity", 'electric_field_potential([[1e-9, [0, 0]], [-1e-9, [0.1, 0]]], [0.05, 0.05])')
def electric_field_potential(charges, point):
    """
    Electric field (a vector, by superposition E = Σ k qᵢ r̂ / r²) and potential (V = Σ k qᵢ / r) of point
    charges at a point.

    Inputs:
        charges (list[[charge, position]]): C and m, e.g. [[1e-9, [0, 0]], [-1e-9, [0.1, 0]]].
        point (list[float]):                Where to evaluate, m.

    Returns:
        dict: {"field (V/m)", "field strength (V/m)", "direction (° from +x)", "potential (V)"}.
    """
    rows = _charges(charges)
    p = vector(point, "point")
    p = p + [0.0] * (3 - len(p))
    k = 1 / (4 * math.pi * value("epsilon_0"))
    field, potential = [0.0, 0.0, 0.0], 0.0
    for q, position in rows:
        d = [a - b for a, b in zip(p, position)]
        r = math.sqrt(sum(c * c for c in d))
        if r < 1e-15:
            raise ToolboxError("The point is on a charge, where the field is infinite.")
        for i in range(3):
            field[i] += k * q * d[i] / r ** 3
        potential += k * q / r
    return tidy({"field (V/m)": field, "field strength (V/m)": math.sqrt(sum(c * c for c in field)),
                 "direction (° from +x)": math.degrees(math.atan2(field[1], field[0])), "potential (V)": potential})


@physics_operation("high", "Electricity", 'capacitor(area=0.01, separation=1e-3, voltage=12)')
def capacitor(capacitance=None, area=None, separation=None, relative_permittivity=1.0, voltage=None):
    """
    A capacitor: parallel plates have C = ε₀ εᵣ A / d; with a voltage, the charge Q = C V, the energy ½ C V² and
    the field between the plates V / d.

    Inputs:
        capacitance (float | None):     F (or give the plate area and separation).
        area (float | None):            m².
        separation (float | None):      m.
        relative_permittivity (float):  εᵣ of the dielectric (default 1).
        voltage (float | None):         V.

    Returns:
        dict: {"capacitance (F)", "charge (C)", "energy (J)", "field between the plates (V/m)"}.
    """
    if capacitance is not None:
        c = positive(capacitance, "capacitance")
    else:
        if area is None or separation is None:
            raise ToolboxError("Give the capacitance, or the plate area and separation.")
        c = value("epsilon_0") * positive(relative_permittivity, "relative_permittivity") * positive(area, "area") / \
            positive(separation, "separation")
    result = {"capacitance (F)": c}
    if voltage is not None:
        v = number(voltage, "voltage")
        result.update({"charge (C)": c * v, "energy (J)": 0.5 * c * v * v})
        if separation is not None:
            result["field between the plates (V/m)"] = v / positive(separation, "separation")
    return tidy(result)


@physics_operation("high", "Electricity", 'capacitor_network([2e-6, 3e-6], "series")')
def capacitor_network(capacitances, arrangement="parallel"):
    """
    Capacitors combined: in parallel C = C₁ + C₂ + ...; in series 1/C = 1/C₁ + 1/C₂ + ... (the opposite of
    resistors).

    Inputs:
        capacitances (list[float]): F.
        arrangement (str):          "series" or "parallel".

    Returns:
        dict: {"total capacitance (F)"}.
    """
    cs = number_list(capacitances, "capacitances", maximum=1000)
    if any(c <= 0 for c in cs):
        raise ToolboxError("Every capacitance must be greater than zero.")
    kind = pick(("series", "parallel"), arrangement, "arrangement")
    total = sum(cs) if kind == "parallel" else 1 / sum(1 / c for c in cs)
    return tidy({"total capacitance (F)": total})


@physics_operation("high", "Electricity", 'rc_circuit(1000, 100e-6, 9, time=0.1)')
def rc_circuit(resistance, capacitance, voltage, time, mode="charging"):
    """
    Charging or discharging a capacitor through a resistor: time constant τ = R C;
    charging V_C = V (1 - e^(-t/τ)), discharging V_C = V e^(-t/τ).

    Inputs:
        resistance (float):  Ω.
        capacitance (float): F.
        voltage (float):     Supply voltage (charging) or starting voltage (discharging), V.
        time (float):        s.
        mode (str):          "charging" or "discharging".

    Returns:
        dict: {"time constant (s)", "capacitor voltage (V)", "current (A)", "charge (C)", "% of final"}.
    """
    r, c = positive(resistance, "resistance"), positive(capacitance, "capacitance")
    v, t = number(voltage, "voltage"), positive(time, "time", allow_zero=True)
    kind = pick(("charging", "discharging"), mode, "mode")
    tau = r * c
    decay = math.exp(-t / tau)
    vc = v * (1 - decay) if kind == "charging" else v * decay
    current = v / r * decay
    return tidy({"time constant (s)": tau, "capacitor voltage (V)": vc, "current (A)": current, "charge (C)": c * vc,
                 "% of final": (1 - decay) * 100 if kind == "charging" else decay * 100})


# ---------------------------------------------------------------------------- magnetism

@physics_operation("high", "Magnetism", 'magnetic_force_charge(1.602e-19, [2e5, 0, 0], [0, 0, 0.5], mass=9.109e-31)')
def magnetic_force_charge(charge, velocity, field, mass=None, electric_field=None):
    """
    The Lorentz force on a moving charge F = q (E + v × B); with the mass, the radius r = m v⊥ / |q| B, period and
    cyclotron frequency of its circular path.

    Inputs:
        charge (float):                    C.
        velocity (list[float]):            m/s, 3 components.
        field (list[float]):               B in T, 3 components.
        mass (float | None):               kg.
        electric_field (list | None):      E in V/m, 3 components.

    Returns:
        dict: {"force (N)", "force size (N)", "radius (m)", "period (s)", "cyclotron frequency (Hz)"}.
    """
    q = number(charge, "charge")
    v, b = vector(velocity, "velocity", sizes=(3,)), vector(field, "field", sizes=(3,))
    e = vector(electric_field, "electric_field", sizes=(3,)) if electric_field is not None else [0.0, 0.0, 0.0]
    cross = [v[1] * b[2] - v[2] * b[1], v[2] * b[0] - v[0] * b[2], v[0] * b[1] - v[1] * b[0]]
    force = [q * (e[i] + cross[i]) for i in range(3)]
    result = {"force (N)": force, "force size (N)": math.sqrt(sum(f * f for f in force))}
    bsize = math.sqrt(sum(x * x for x in b))
    if mass is not None and bsize > 0 and q != 0:
        m = positive(mass, "mass")
        along = sum(x * y for x, y in zip(v, b)) / bsize
        perp = math.sqrt(max(sum(x * x for x in v) - along * along, 0.0))
        result.update({"radius (m)": m * perp / (abs(q) * bsize), "period (s)": 2 * math.pi * m / (abs(q) * bsize),
                       "cyclotron frequency (Hz)": abs(q) * bsize / (2 * math.pi * m)})
    return tidy(result)


@physics_operation("high", "Magnetism", 'force_on_wire(5, 0.2, 0.3, angle=90)')
def force_on_wire(current, length, field, angle=90):
    """
    Force on a current-carrying wire in a magnetic field F = B I L sin θ (the motor effect; direction by
    Fleming's left-hand rule).

    Inputs:
        current (float): A.
        length (float):  m in the field.
        field (float):   B, T.
        angle (float):   Between the wire and the field, degrees (default 90).

    Returns:
        dict: {"force (N)"}.
    """
    f = positive(field, "field") * positive(current, "current") * positive(length, "length") * \
        math.sin(math.radians(number(angle, "angle")))
    return tidy({"force (N)": abs(f) if abs(f) > 1e-15 else 0.0})


@physics_operation("high", "Magnetism", 'magnetic_field("solenoid", 2, turns=500, length=0.25)')
def magnetic_field(source, current, distance=None, radius=None, turns=1, length=None, relative_permeability=1.0):
    """
    Magnetic field of common sources (Biot-Savart and Ampère's law): long straight wire μ₀I/2πr, centre of a
    circular coil μ₀NI/2R, long solenoid μ₀nI, toroid μ₀NI/2πr.

    Inputs:
        source (str):                 "wire", "loop", "solenoid" or "toroid".
        current (float):              A.
        distance (float | None):      m from a wire, or the toroid's mean radius.
        radius (float | None):        m, the loop's radius.
        turns (int):                  N (loop, solenoid, toroid).
        length (float | None):        m, the solenoid's length.
        relative_permeability (float): μᵣ of a core (default 1).

    Returns:
        dict: {"field (T)", "field (gauss)"}.
    """
    kind = pick(("wire", "loop", "solenoid", "toroid"), source, "source")
    i = positive(current, "current")
    n = integer(turns, "turns", minimum=1, maximum=10_000_000)
    mu = value("mu_0") * positive(relative_permeability, "relative_permeability")
    if kind == "wire":
        b = mu * i / (2 * math.pi * positive(distance, "distance"))
    elif kind == "loop":
        b = mu * n * i / (2 * positive(radius, "radius"))
    elif kind == "solenoid":
        b = mu * n / positive(length, "length") * i
    else:
        b = mu * n * i / (2 * math.pi * positive(distance, "distance"))
    return tidy({"field (T)": b, "field (gauss)": b * 1e4})


@physics_operation("high", "Magnetism", 'faraday_induction(turns=200, flux_change=0.03, time=0.1)')
def faraday_induction(turns=1, flux_change=None, time=None, field=None, length=None, speed=None):
    """
    Electromagnetic induction: Faraday's law ε = -N ΔΦ / Δt (Lenz's law gives the minus sign), or the EMF of a
    rod moving through a field ε = B L v.

    Inputs:
        turns (int):                 N (default 1).
        flux_change (float | None):  ΔΦ, Wb.
        time (float | None):         Δt, s.
        field (float | None):        B, T (moving rod).
        length (float | None):       m (moving rod).
        speed (float | None):        m/s (moving rod).

    Returns:
        dict: {"EMF (V)", "how"}.
    """
    if flux_change is not None and time is not None:
        emf = integer(turns, "turns", minimum=1) * number(flux_change, "flux_change") / positive(time, "time")
        return tidy({"EMF (V)": abs(emf), "how": "Faraday's law; the induced current opposes the change (Lenz's law)"})
    if field is not None and length is not None and speed is not None:
        emf = positive(field, "field") * positive(length, "length") * positive(speed, "speed")
        return tidy({"EMF (V)": emf, "how": "a rod cutting field lines, ε = B L v"})
    raise ToolboxError("Give flux_change and time, or field, length and speed.")


@physics_operation("high", "Magnetism", 'transformer(primary_turns=500, secondary_turns=50, primary_voltage=230)')
def transformer(primary_turns, secondary_turns, primary_voltage, primary_current=None, efficiency=100.0):
    """
    A transformer: Vₛ / Vₚ = Nₛ / Nₚ; for an ideal one the power in equals the power out, so Iₛ = Iₚ Vₚ / Vₛ.

    Inputs:
        primary_turns, secondary_turns (int): Turns on each coil.
        primary_voltage (float):              V (AC).
        primary_current (float | None):       A.
        efficiency (float):                   % (default 100, ideal).

    Returns:
        dict: {"secondary voltage (V)", "type", "secondary current (A)", "power in (W)", "power out (W)"}.
    """
    np_, ns = integer(primary_turns, "primary_turns", minimum=1), integer(secondary_turns, "secondary_turns", minimum=1)
    vp = positive(primary_voltage, "primary_voltage")
    eff = number(efficiency, "efficiency")
    if not 0 < eff <= 100:
        raise ToolboxError("'efficiency' must be between 0 and 100.")
    vs = vp * ns / np_
    result = {"secondary voltage (V)": vs, "type": "step-down" if ns < np_ else ("step-up" if ns > np_ else "isolating")}
    if primary_current is not None:
        power_in = vp * positive(primary_current, "primary_current")
        result.update({"power in (W)": power_in, "power out (W)": power_in * eff / 100,
                       "secondary current (A)": power_in * eff / 100 / vs})
    return tidy(result)


@physics_operation("high", "Magnetism", 'ac_circuit(230, 50, resistance=100, inductance=0.5, capacitance=20e-6)')
def ac_circuit(voltage, frequency, resistance=0.0, inductance=0.0, capacitance=None):
    """
    A series RLC circuit on AC: reactances X_L = ωL and X_C = 1/ωC, impedance Z = √(R² + (X_L - X_C)²), current,
    phase, power factor and the resonant frequency 1/(2π√(LC)).

    Inputs:
        voltage (float):             RMS supply voltage, V.
        frequency (float):           Hz.
        resistance (float):          Ω (default 0).
        inductance (float):          H (default 0).
        capacitance (float | None):  F (None = no capacitor).

    Returns:
        dict: {"inductive reactance (Ω)", "capacitive reactance (Ω)", "impedance (Ω)", "rms current (A)",
        "phase angle (°)", "power factor", "average power (W)", "resonant frequency (Hz)", "peak voltage (V)"}.
    """
    v, f = positive(voltage, "voltage"), positive(frequency, "frequency")
    r, l_ = positive(resistance, "resistance", allow_zero=True), positive(inductance, "inductance", allow_zero=True)
    w = 2 * math.pi * f
    xl = w * l_
    xc = 1 / (w * positive(capacitance, "capacitance")) if capacitance is not None else 0.0
    z = math.hypot(r, xl - xc)
    if z == 0:
        raise ToolboxError("The impedance is zero (no resistance, at resonance): the current would be infinite.")
    i = v / z
    phase = math.degrees(math.atan2(xl - xc, r))
    result = {"inductive reactance (Ω)": xl, "capacitive reactance (Ω)": xc, "impedance (Ω)": z, "rms current (A)": i,
              "phase angle (°)": phase, "power factor": r / z, "average power (W)": i * i * r,
              "peak voltage (V)": v * math.sqrt(2),
              "current": "lags the voltage" if phase > 0 else ("leads the voltage" if phase < 0 else "in phase")}
    if capacitance is not None and l_ > 0:
        result["resonant frequency (Hz)"] = 1 / (2 * math.pi * math.sqrt(l_ * capacitance))
    return tidy(result)


@physics_operation("high", "Magnetism", 'rl_circuit(10, 0.5, 12, time=0.05)')
def rl_circuit(resistance, inductance, voltage, time):
    """
    Current growing in an inductor after switching on: I = (V/R)(1 - e^(-t R/L)), time constant L / R, and the
    energy stored ½ L I².

    Inputs:
        resistance (float): Ω.
        inductance (float): H.
        voltage (float):    V.
        time (float):       s after switching on.

    Returns:
        dict: {"time constant (s)", "current (A)", "final current (A)", "energy stored (J)", "back EMF (V)"}.
    """
    r, l_ = positive(resistance, "resistance"), positive(inductance, "inductance")
    v, t = number(voltage, "voltage"), positive(time, "time", allow_zero=True)
    tau = l_ / r
    i = v / r * (1 - math.exp(-t / tau))
    return tidy({"time constant (s)": tau, "current (A)": i, "final current (A)": v / r,
                 "energy stored (J)": 0.5 * l_ * i * i, "back EMF (V)": v * math.exp(-t / tau)})
