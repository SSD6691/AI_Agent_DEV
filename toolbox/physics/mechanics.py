"""
toolbox/physics/mechanics.py

Forces, motion, energy, rotation and gravitation, from primary school to the end of high school (the
"Forces and motion", "Earth and space", "Measurement", "Motion and forces", "Energy" and "Mechanics" groups of
the study roadmap).

Primary:   weight_on_planet, float_or_sink, shadow_length, moon_phase, day_length
Middle:    density_mass_volume, pressure_force_area, liquid_pressure, moments_balance, simple_machine,
           work_done, power_work_time, efficiency_energy, mechanical_energy, distance_time_graph
High:      suvat, projectile, inclined_plane, resultant_force, newtons_second_law, atwood_machine,
           table_pulley, circular_motion, banked_road, vertical_circle, collision_1d, collision_2d_inelastic,
           impulse_momentum, centre_of_mass, moment_of_inertia, rolling_motion, rotational_dynamics,
           angular_momentum_change, gravitational_force, gravity_variation, orbit, kepler_third_law,
           escape_velocity

All results are in SI units (the unit is part of each result's name) and every input is checked; bad input
raises ToolboxError. Angles are in degrees.
"""

import math
from datetime import date as _date, datetime

from ..errors import ToolboxError
from ._base import angle_rad, integer, number, number_list, physics_operation, pick, positive, solve_missing, \
    sympy, text, tidy, vector
from .constants import ASTRONOMY, PLANETS, value

G_EARTH = 9.81       # the school value of g; every operation lets you pass your own


def _body(name):
    """
    Mass and radius of a body from the NASA fact sheet.

    Inputs:
        name (str): "earth", "moon", "mars", ...

    Returns:
        tuple[float, float, float]: (mass kg, radius m, surface gravity m/s²).

    Raises:
        ToolboxError: If the body is unknown.
    """
    key = text(name, "body").lower()
    if key not in PLANETS:
        raise ToolboxError(f"Unknown body '{name}'. Choose one of: {', '.join(PLANETS)}.")
    mass, radius, gravity, _, _ = PLANETS[key]
    return mass, radius, gravity


# ---------------------------------------------------------------------------- primary school

@physics_operation("primary", "Forces and motion", 'weight_on_planet(30)')
def weight_on_planet(mass, body=None):
    """
    Weight (the pull of gravity, in newtons) of a mass on the Earth and other worlds. Mass stays the same
    everywhere; weight changes with gravity.

    Inputs:
        mass (float):      The mass in kg.
        body (str | None): One body ("moon", "mars", ...), or None for all of them.

    Returns:
        dict: {"mass (kg)", "weights (N)": {body: weight}, "note"} - or for one body {"body", "weight (N)",
        "compared with Earth"}.
    """
    m = positive(mass, "mass")
    if body:
        _, _, g = _body(body)
        return tidy({"body": body.title(), "mass (kg)": m, "weight (N)": m * g,
                     "compared with Earth": g / PLANETS["earth"][2]}, 4)
    weights = {key.title(): m * info[2] for key, info in PLANETS.items()}
    return tidy({"mass (kg)": m, "weights (N)": weights,
                 "note": "your mass is the same everywhere; only the pull of gravity (your weight) changes"}, 4)


LIQUIDS = {"water": 1000, "sea water": 1025, "oil": 920, "mercury": 13534, "alcohol": 789, "honey": 1420,
           "milk": 1030, "glycerine": 1260}


@physics_operation("primary", "Forces and motion", 'float_or_sink(mass=0.5, volume=0.0006)')
def float_or_sink(density=None, mass=None, volume=None, liquid="water", liquid_density=None):
    """
    Will an object float or sink? It floats if it is less dense than the liquid; then the fraction under the
    surface equals object density / liquid density.

    Inputs:
        density (float | None):        The object's density in kg/m³ (or give mass and volume).
        mass (float | None):           The object's mass in kg.
        volume (float | None):         The object's volume in m³.
        liquid (str):                  "water", "sea water", "oil", "mercury", "alcohol", "honey", "milk",
                                       "glycerine".
        liquid_density (float | None): Your own liquid density in kg/m³ (overrides liquid).

    Returns:
        dict: {"object density (kg/m³)", "liquid density (kg/m³)", "result", "fraction under the surface"}.
    """
    if density is None:
        if mass is None or volume is None:
            raise ToolboxError("Give the density, or the mass and the volume.")
        density = positive(mass, "mass") / positive(volume, "volume")
    rho = positive(density, "density")
    if liquid_density is not None:
        fluid = positive(liquid_density, "liquid_density")
    else:
        key = text(liquid, "liquid").lower()
        if key not in LIQUIDS:
            raise ToolboxError(f"Unknown liquid '{liquid}'. Choose one of: {', '.join(LIQUIDS)} or give liquid_density.")
        fluid = LIQUIDS[key]
    if math.isclose(rho, fluid, rel_tol=1e-9):
        result, fraction = "stays where it is put (neutral buoyancy)", 1.0
    elif rho < fluid:
        result, fraction = "floats", rho / fluid
    else:
        result, fraction = "sinks", 1.0
    return tidy({"object density (kg/m³)": rho, "liquid density (kg/m³)": fluid, "result": result,
                 "fraction under the surface": fraction}, 4)


@physics_operation("primary", "Light and sound", 'shadow_length(2, 30)')
def shadow_length(height, sun_elevation):
    """
    How long a shadow is: length = height / tan(elevation of the Sun). Low Sun (morning, evening, winter) means
    long shadows.

    Inputs:
        height (float):        Height of the object in m.
        sun_elevation (float): Angle of the Sun above the horizon in degrees (0-90).

    Returns:
        dict: {"shadow length (m)", "note"}.
    """
    h = positive(height, "height")
    angle = number(sun_elevation, "sun_elevation")
    if not 0 < angle <= 90:
        raise ToolboxError("'sun_elevation' must be between 0 (exclusive) and 90 degrees.")
    length = 0.0 if angle == 90 else h / math.tan(math.radians(angle))
    return tidy({"shadow length (m)": length,
                 "note": "no shadow: the Sun is straight overhead" if angle == 90 else
                 "the lower the Sun, the longer the shadow"}, 4)


SYNODIC_MONTH = 29.530588853               # days, mean new moon to new moon
REFERENCE_NEW_MOON = datetime(2000, 1, 6, 18, 14)  # a known new moon (UTC)


def _read_date(value_, name="date"):
    """
    Read a date given as "YYYY-MM-DD" or a date object.

    Inputs:
        value_ (str | date): The date.
        name (str):          Name used in error messages.

    Returns:
        date: The date.
    """
    if isinstance(value_, _date):
        return value_
    try:
        return _date.fromisoformat(text(value_, name))
    except ValueError:
        raise ToolboxError(f"'{name}' must be a date like 2025-03-21, got {value_!r}.")


@physics_operation("primary", "Earth and space", 'moon_phase("2025-01-13")')
def moon_phase(date):
    """
    The Moon's phase on a date, from the mean synodic month (29.53 days) counted from a known new moon. Accurate
    to about a day - good for learning the cycle, not for eclipse prediction.

    Inputs:
        date (str): The date, e.g. "2025-01-13".

    Returns:
        dict: {"date", "age (days)", "phase", "illuminated (%)", "next full moon in (days)"}.
    """
    day = _read_date(date)
    moment = datetime(day.year, day.month, day.day, 12)
    age = ((moment - REFERENCE_NEW_MOON).total_seconds() / 86400) % SYNODIC_MONTH
    fraction = age / SYNODIC_MONTH
    names = ["new moon", "waxing crescent", "first quarter", "waxing gibbous", "full moon", "waning gibbous",
             "last quarter", "waning crescent"]
    phase = names[int((fraction * 8 + 0.5) % 8)]
    illuminated = (1 - math.cos(2 * math.pi * fraction)) / 2 * 100
    to_full = (SYNODIC_MONTH / 2 - age) % SYNODIC_MONTH
    return tidy({"date": day.isoformat(), "age (days)": age, "phase": phase, "illuminated (%)": illuminated,
                 "next full moon in (days)": to_full}, 4)


@physics_operation("primary", "Earth and space", 'day_length(28.6, "2025-06-21")')
def day_length(latitude, date):
    """
    Hours of daylight at a latitude on a date - why seasons happen: the Earth's axis is tilted 23.44°, so the
    Sun's declination changes through the year. Uses the sunrise equation with the usual 0.833° correction for
    refraction and the Sun's size.

    Inputs:
        latitude (float): Degrees north (+) or south (-), -90 to 90.
        date (str):       The date, e.g. "2025-06-21".

    Returns:
        dict: {"date", "latitude", "solar declination (°)", "daylight (hours)", "season (northern)",
        "season (southern)"}.
    """
    lat = number(latitude, "latitude")
    if not -90 <= lat <= 90:
        raise ToolboxError("'latitude' must be between -90 and 90.")
    day = _read_date(date)
    n = day.timetuple().tm_yday
    declination = -23.44 * math.cos(math.radians(360 / 365 * (n + 10)))
    phi, delta = math.radians(lat), math.radians(declination)
    cos_h = (math.sin(math.radians(-0.833)) - math.sin(phi) * math.sin(delta)) / (math.cos(phi) * math.cos(delta)
                                                                                   or 1e-12)
    if cos_h <= -1:
        hours = 24.0
    elif cos_h >= 1:
        hours = 0.0
    else:
        hours = 2 * math.degrees(math.acos(cos_h)) / 15
    month = day.month
    north = ["winter", "winter", "spring", "spring", "spring", "summer", "summer", "summer", "autumn", "autumn",
             "autumn", "winter"][month - 1]
    south = {"winter": "summer", "summer": "winter", "spring": "autumn", "autumn": "spring"}[north]
    return tidy({"date": day.isoformat(), "latitude": lat, "solar declination (°)": declination,
                 "daylight (hours)": hours, "season (northern)": north, "season (southern)": south}, 4)


# ---------------------------------------------------------------------------- middle school

@physics_operation("middle", "Measurement", 'density_mass_volume(mass=2.7, volume=0.001)')
def density_mass_volume(density=None, mass=None, volume=None):
    """
    Density = mass / volume; give any two and get the third.

    Inputs:
        density (float | None): kg/m³.
        mass (float | None):    kg.
        volume (float | None):  m³.

    Returns:
        dict: {"solved_for", "density (kg/m³)", "mass (kg)", "volume (m³)"}.
    """
    return solve_missing({"density": density, "mass": mass, "volume": volume},
                         lambda s: s["density"] * s["volume"] - s["mass"],
                         {"density": "kg/m³", "mass": "kg", "volume": "m³"})


@physics_operation("middle", "Motion and forces", 'pressure_force_area(force=600, area=0.02)')
def pressure_force_area(pressure=None, force=None, area=None):
    """
    Pressure = force / area; give any two and get the third (sharp knives and snowshoes).

    Inputs:
        pressure (float | None): Pa (N/m²).
        force (float | None):    N.
        area (float | None):     m².

    Returns:
        dict: {"solved_for", "pressure (Pa)", "force (N)", "area (m²)"}.
    """
    return solve_missing({"pressure": pressure, "force": force, "area": area},
                         lambda s: s["pressure"] * s["area"] - s["force"], {"pressure": "Pa", "force": "N", "area": "m²"})


@physics_operation("middle", "Motion and forces", 'liquid_pressure(10)')
def liquid_pressure(depth, density=1000, g=G_EARTH, surface_pressure=101325):
    """
    Pressure under a liquid: p = p₀ + ρ g h (gauge pressure ρ g h is what a diver's gauge reads).

    Inputs:
        depth (float):            m below the surface.
        density (float):          kg/m³ (default water, 1000).
        g (float):                m/s² (default 9.81).
        surface_pressure (float): Pa at the surface (default one atmosphere, 101325).

    Returns:
        dict: {"gauge pressure (Pa)", "absolute pressure (Pa)", "absolute pressure (atm)"}.
    """
    h = positive(depth, "depth", allow_zero=True)
    gauge = positive(density, "density") * positive(g, "g") * h
    absolute = gauge + positive(surface_pressure, "surface_pressure", allow_zero=True)
    return tidy({"gauge pressure (Pa)": gauge, "absolute pressure (Pa)": absolute,
                 "absolute pressure (atm)": absolute / 101325})


@physics_operation("middle", "Motion and forces", 'moments_balance([[20, 0.5]], [[None, 0.25]])')
def moments_balance(clockwise, anticlockwise):
    """
    The principle of moments (a see-saw or a lever): in balance, total clockwise moment = total anticlockwise
    moment, where moment = force × perpendicular distance from the pivot. One force or distance may be None to
    find the value that balances.

    Inputs:
        clockwise (list[[force, distance]]):     Forces (N) turning clockwise and their distances (m).
        anticlockwise (list[[force, distance]]): Forces turning anticlockwise.

    Returns:
        dict: {"clockwise moment (N m)", "anticlockwise moment (N m)", "balanced", "turns"} or, with one
        unknown, {"missing", "value", ...}.
    """
    def read(rows, name):
        """
        Check a list of [force, distance] pairs.

        Inputs:
            rows (list): The pairs.
            name (str):  Name used in error messages.

        Returns:
            list[list]: The pairs.
        """
        if not isinstance(rows, (list, tuple)):
            raise ToolboxError(f"'{name}' must be a list of [force, distance] pairs.")
        checked = []
        for i, row in enumerate(rows):
            if not isinstance(row, (list, tuple)) or len(row) != 2:
                raise ToolboxError(f"'{name}[{i}]' must be [force, distance].")
            checked.append([None if v is None else positive(v, f"{name}[{i}]", allow_zero=True) for v in row])
        return checked

    cw, acw = read(clockwise, "clockwise"), read(anticlockwise, "anticlockwise")
    blanks = [(side, i, j) for side, rows in (("clockwise", cw), ("anticlockwise", acw))
              for i, row in enumerate(rows) for j, v in enumerate(row) if v is None]
    if len(blanks) > 1:
        raise ToolboxError("Leave at most one force or distance as None.")
    total = lambda rows: sum(f * d for f, d in rows if f is not None and d is not None)   # noqa: E731
    if blanks:
        side, i, j = blanks[0]
        rows = cw if side == "clockwise" else acw
        other = total(acw if side == "clockwise" else cw)
        needed = other - total(rows)
        known = rows[i][1 - j]
        if not known:
            raise ToolboxError("The known partner of the missing value must not be zero.")
        if needed < 0:
            raise ToolboxError("The other side already turns more; no positive value balances it.")
        found = needed / known
        rows[i][j] = found
        return tidy({"missing": f"{'force (N)' if j == 0 else 'distance (m)'} on the {side} side", "value": found,
                     "each side's moment (N m)": other})
    m_cw, m_acw = total(cw), total(acw)
    turns = "balanced" if math.isclose(m_cw, m_acw, rel_tol=1e-12, abs_tol=1e-12) else \
        ("clockwise" if m_cw > m_acw else "anticlockwise")
    return tidy({"clockwise moment (N m)": m_cw, "anticlockwise moment (N m)": m_acw,
                 "balanced": turns == "balanced", "turns": turns, "resultant moment (N m)": abs(m_cw - m_acw)})


@physics_operation("middle", "Motion and forces", 'simple_machine(load=600, effort=250, load_distance=1, '
                                                  'effort_distance=3)')
def simple_machine(load, effort, load_distance=None, effort_distance=None):
    """
    Mechanical advantage (MA = load / effort), velocity ratio (VR = distance moved by effort / by load) and
    efficiency (MA / VR) of a lever, pulley, ramp, screw or wheel and axle.

    Inputs:
        load (float):                   Force lifted, N.
        effort (float):                 Force applied, N.
        load_distance (float | None):   Distance the load moves, m.
        effort_distance (float | None): Distance the effort moves, m.

    Returns:
        dict: {"mechanical advantage", "velocity ratio", "efficiency (%)", "work in (J)", "work out (J)"}.
    """
    ma = positive(load, "load") / positive(effort, "effort")
    result = {"mechanical advantage": ma}
    if load_distance is not None and effort_distance is not None:
        vr = positive(effort_distance, "effort_distance") / positive(load_distance, "load_distance")
        result.update({"velocity ratio": vr, "efficiency (%)": ma / vr * 100,
                       "work in (J)": effort * effort_distance, "work out (J)": load * load_distance})
        if ma > vr * (1 + 1e-9):
            result["note"] = "efficiency above 100% is impossible - check the numbers"
    return tidy(result)


@physics_operation("middle", "Energy", 'work_done(50, 10, angle=60)')
def work_done(force, distance, angle=0):
    """
    Work done by a force: W = F d cos θ (θ = angle between the force and the motion).

    Inputs:
        force (float):    N.
        distance (float): m moved.
        angle (float):    Degrees between the force and the motion (default 0).

    Returns:
        dict: {"work (J)", "note"}.
    """
    w = number(force, "force") * positive(distance, "distance", allow_zero=True) * math.cos(angle_rad(angle))
    note = "no work: the force is at right angles to the motion" if abs(w) < 1e-12 else \
        ("negative work: the force opposes the motion" if w < 0 else "positive work: energy is transferred")
    return tidy({"work (J)": 0.0 if abs(w) < 1e-12 else w, "note": note})


@physics_operation("middle", "Energy", 'power_work_time(work=1200, time=60)')
def power_work_time(power=None, work=None, time=None):
    """
    Power = work (or energy) / time; give any two and get the third.

    Inputs:
        power (float | None): W.
        work (float | None):  J.
        time (float | None):  s.

    Returns:
        dict: {"solved_for", "power (W)", "work (J)", "time (s)"}.
    """
    return solve_missing({"power": power, "work": work, "time": time}, lambda s: s["power"] * s["time"] - s["work"],
                         {"power": "W", "work": "J", "time": "s"})


@physics_operation("middle", "Energy", 'efficiency_energy(useful_output=30, total_input=100)')
def efficiency_energy(useful_output, total_input):
    """
    Efficiency of an energy transfer = useful output / total input; the rest is wasted (mostly as heat).

    Inputs:
        useful_output (float): Useful energy (J) or power (W) out.
        total_input (float):   Energy or power in (same unit).

    Returns:
        dict: {"efficiency (%)", "wasted", "efficiency as a fraction"}.
    """
    out, inp = positive(useful_output, "useful_output", allow_zero=True), positive(total_input, "total_input")
    if out > inp:
        raise ToolboxError("The useful output cannot be more than the input (energy is conserved).")
    return tidy({"efficiency (%)": out / inp * 100, "efficiency as a fraction": out / inp, "wasted": inp - out})


@physics_operation("middle", "Energy", 'mechanical_energy(2, speed=3, height=5)')
def mechanical_energy(mass, speed=0, height=0, g=G_EARTH):
    """
    Kinetic energy ½ m v², gravitational potential energy m g h, their total, and the speed the object would
    have if all of that energy became kinetic (falling to height 0 without air resistance).

    Inputs:
        mass (float):   kg.
        speed (float):  m/s (default 0).
        height (float): m above the reference level (default 0).
        g (float):      m/s² (default 9.81).

    Returns:
        dict: {"kinetic energy (J)", "potential energy (J)", "total (J)", "speed at height 0 (m/s)"}.
    """
    m = positive(mass, "mass")
    v = number(speed, "speed")
    h = number(height, "height")
    ke, pe = 0.5 * m * v * v, m * positive(g, "g") * h
    total = ke + pe
    return tidy({"kinetic energy (J)": ke, "potential energy (J)": pe, "total (J)": total,
                 "speed at height 0 (m/s)": math.sqrt(2 * total / m) if total >= 0 else None})


@physics_operation("middle", "Motion and forces", 'distance_time_graph([[0, 0], [10, 50], [20, 50], [30, 120]])')
def distance_time_graph(points):
    """
    Read a distance-time graph: the gradient of each straight piece is the speed; a flat piece means stopped.

    Inputs:
        points (list[[time, distance]]): Points in time order, s and m.

    Returns:
        dict: {"segments": [{"from (s)", "to (s)", "speed (m/s)", "motion"}], "total distance (m)",
        "average speed (m/s)"}.
    """
    if not isinstance(points, (list, tuple)) or len(points) < 2:
        raise ToolboxError("Give at least two [time, distance] points.")
    rows = [vector(p, f"points[{i}]", sizes=(2,)) for i, p in enumerate(points)]
    segments, travelled = [], 0.0
    for (t0, d0), (t1, d1) in zip(rows, rows[1:]):
        if t1 <= t0:
            raise ToolboxError("Times must increase from point to point.")
        speed = (d1 - d0) / (t1 - t0)
        travelled += abs(d1 - d0)
        motion = "stopped" if abs(speed) < 1e-12 else ("moving away" if speed > 0 else "coming back")
        segments.append({"from (s)": t0, "to (s)": t1, "speed (m/s)": abs(speed), "motion": motion})
    return tidy({"segments": segments, "total distance (m)": travelled,
                 "average speed (m/s)": travelled / (rows[-1][0] - rows[0][0])})


# ---------------------------------------------------------------------------- high school: kinematics

@physics_operation("high", "Mechanics", 'suvat(u=0, a=9.81, s=20)')
def suvat(s=None, u=None, v=None, a=None, t=None):
    """
    The equations of uniformly accelerated motion (v = u + at, s = ut + ½at², v² = u² + 2as, s = ½(u+v)t):
    give any three of s, u, v, a, t and get the other two.

    Inputs:
        s (float | None): Displacement, m.
        u (float | None): Initial velocity, m/s.
        v (float | None): Final velocity, m/s.
        a (float | None): Acceleration, m/s².
        t (float | None): Time, s (must be ≥ 0).

    Returns:
        dict: {"solutions": [{"s (m)", "u (m/s)", "v (m/s)", "a (m/s²)", "t (s)"}], "count"} - two solutions are
        possible (e.g. a ball passes a height on the way up and on the way down).
    """
    sp = sympy()
    given = {"s": s, "u": u, "v": v, "a": a, "t": t}
    if sum(x is not None for x in given.values()) != 3:
        raise ToolboxError("Give exactly three of s, u, v, a and t.")
    for key, x in given.items():
        if x is not None:
            number(x, key)
    if t is not None and t < 0:
        raise ToolboxError("'t' must be zero or more.")
    S, U, V, A, T = syms = sp.symbols("s u v a t", real=True)
    names = dict(zip("suvat", syms))
    known = {names[k]: sp.nsimplify(x) if isinstance(x, int) else sp.Float(x, 30) for k, x in given.items() if x is not None}
    unknown = [names[k] for k, x in given.items() if x is None]
    equations = [sp.Eq(V, U + A * T).subs(known), sp.Eq(S, (U + V) / 2 * T).subs(known)]
    try:
        raw = sp.solve(equations, unknown, dict=True)
    except (NotImplementedError, ValueError) as error:
        raise ToolboxError(f"Could not solve these: {error}")
    answers = []
    for solution in raw:
        full = {**known, **solution}
        try:
            row = {k: float(sp.N(full[names[k]])) for k in "suvat"}
        except (TypeError, KeyError):
            continue
        if row["t"] < -1e-12:
            continue
        answers.append({"s (m)": row["s"], "u (m/s)": row["u"], "v (m/s)": row["v"], "a (m/s²)": row["a"],
                        "t (s)": row["t"]})
    if not answers:
        raise ToolboxError("No motion with t ≥ 0 fits these values (for example the object never reaches s).")
    return tidy({"solutions": answers, "count": len(answers)})


@physics_operation("high", "Mechanics", 'projectile(20, 45)')
def projectile(speed, angle, height=0, g=G_EARTH, points=11):
    """
    Projectile motion without air resistance: launched at a speed and angle, from a height above the ground.

    Inputs:
        speed (float):  Launch speed, m/s.
        angle (float):  Launch angle above the horizontal, degrees (-90 to 90).
        height (float): Launch height above the landing level, m (default 0).
        g (float):      m/s² (default 9.81).
        points (int):   Trajectory points returned (2-101).

    Returns:
        dict: {"time of flight (s)", "range (m)", "maximum height (m)", "time to maximum height (s)",
        "impact speed (m/s)", "impact angle (° below horizontal)", "trajectory": [[t, x, y]]}.
    """
    v0 = positive(speed, "speed")
    theta = number(angle, "angle")
    if not -90 <= theta <= 90:
        raise ToolboxError("'angle' must be between -90 and 90 degrees.")
    h = positive(height, "height", allow_zero=True)
    gg = positive(g, "g")
    n = integer(points, "points", minimum=2, maximum=101)
    ux, uy = v0 * math.cos(math.radians(theta)), v0 * math.sin(math.radians(theta))
    flight = (uy + math.sqrt(uy * uy + 2 * gg * h)) / gg
    if flight <= 0:
        raise ToolboxError("The projectile never leaves the ground (give a height or an upward angle).")
    t_top = max(uy / gg, 0.0)
    top = h + uy * t_top - 0.5 * gg * t_top ** 2
    vy_end = uy - gg * flight
    trajectory = [[k * flight / (n - 1), ux * k * flight / (n - 1),
                   h + uy * k * flight / (n - 1) - 0.5 * gg * (k * flight / (n - 1)) ** 2] for k in range(n)]
    trajectory[-1][2] = 0.0
    return tidy({"time of flight (s)": flight, "range (m)": ux * flight, "maximum height (m)": top,
                 "time to maximum height (s)": t_top, "impact speed (m/s)": math.hypot(ux, vy_end),
                 "impact angle (° below horizontal)": math.degrees(math.atan2(-vy_end, ux)),
                 "trajectory": trajectory}, 8)


@physics_operation("high", "Mechanics", 'inclined_plane(5, 30, mu_static=0.4, mu_kinetic=0.3)')
def inclined_plane(mass, angle, mu_static=0.0, mu_kinetic=None, applied_force=0.0, g=G_EARTH):
    """
    A block on a rough slope: weight components, normal force, friction and whether (and how fast) it slides.

    Inputs:
        mass (float):               kg.
        angle (float):              Slope angle, degrees (0-90).
        mu_static (float):          Coefficient of static friction (default 0).
        mu_kinetic (float | None):  Coefficient of kinetic friction (default: the static one).
        applied_force (float):      A push up the slope (negative = down the slope), N, parallel to the slope.
        g (float):                  m/s² (default 9.81).

    Returns:
        dict: {"weight along the slope (N)", "normal force (N)", "maximum static friction (N)", "slides",
        "direction", "friction (N)", "acceleration (m/s²)"}.
    """
    m, gg = positive(mass, "mass"), positive(g, "g")
    theta = number(angle, "angle")
    if not 0 <= theta <= 90:
        raise ToolboxError("'angle' must be between 0 and 90 degrees.")
    mus = positive(mu_static, "mu_static", allow_zero=True)
    muk = mus if mu_kinetic is None else positive(mu_kinetic, "mu_kinetic", allow_zero=True)
    push = number(applied_force, "applied_force")
    along = m * gg * math.sin(math.radians(theta))
    normal = m * gg * math.cos(math.radians(theta))
    net_without_friction = push - along            # positive = up the slope
    limit = mus * normal
    if abs(net_without_friction) <= limit + 1e-12:
        return tidy({"weight along the slope (N)": along, "normal force (N)": normal,
                     "maximum static friction (N)": limit, "slides": False, "direction": "stays still",
                     "friction (N)": abs(net_without_friction), "acceleration (m/s²)": 0.0})
    direction = "up the slope" if net_without_friction > 0 else "down the slope"
    friction = muk * normal
    accel = (abs(net_without_friction) - friction) / m
    return tidy({"weight along the slope (N)": along, "normal force (N)": normal, "maximum static friction (N)": limit,
                 "slides": True, "direction": direction, "friction (N)": friction,
                 "acceleration (m/s²)": max(accel, 0.0)})


@physics_operation("high", "Mechanics", 'resultant_force([[10, 0], [10, 90]])')
def resultant_force(forces):
    """
    Add forces given as [magnitude, direction in degrees] (0° = east / +x, 90° = north / +y); the equilibrant is
    the single force that would balance them.

    Inputs:
        forces (list[[magnitude, angle]]): Up to 50 forces.

    Returns:
        dict: {"resultant (N)", "direction (°)", "components (N)": [x, y], "equilibrant direction (°)",
        "in equilibrium"}.
    """
    if not isinstance(forces, (list, tuple)) or not 1 <= len(forces) <= 50:
        raise ToolboxError("'forces' must be a list of 1-50 [magnitude, angle] pairs.")
    fx = fy = 0.0
    for i, item in enumerate(forces):
        magnitude, direction = vector(item, f"forces[{i}]", sizes=(2,))
        fx += magnitude * math.cos(math.radians(direction))
        fy += magnitude * math.sin(math.radians(direction))
    size = math.hypot(fx, fy)
    if size < 1e-12:
        return {"resultant (N)": 0.0, "direction (°)": None, "components (N)": [0.0, 0.0],
                "equilibrant direction (°)": None, "in equilibrium": True}
    heading = math.degrees(math.atan2(fy, fx)) % 360
    return tidy({"resultant (N)": size, "direction (°)": heading, "components (N)": [fx, fy],
                 "equilibrant direction (°)": (heading + 180) % 360, "in equilibrium": False})


@physics_operation("high", "Mechanics", 'newtons_second_law(mass=1200, acceleration=2.5)')
def newtons_second_law(force=None, mass=None, acceleration=None):
    """
    Newton's second law F = m a; give any two and get the third.

    Inputs:
        force (float | None):        Resultant force, N.
        mass (float | None):         kg.
        acceleration (float | None): m/s².

    Returns:
        dict: {"solved_for", "force (N)", "mass (kg)", "acceleration (m/s²)"}.
    """
    return solve_missing({"force": force, "mass": mass, "acceleration": acceleration},
                         lambda s: s["force"] - s["mass"] * s["acceleration"],
                         {"force": "N", "mass": "kg", "acceleration": "m/s²"})


@physics_operation("high", "Mechanics", 'atwood_machine(3, 5)')
def atwood_machine(mass_1, mass_2, g=G_EARTH):
    """
    Two masses over a light, frictionless pulley: a = (m₂ - m₁) g / (m₁ + m₂), T = 2 m₁ m₂ g / (m₁ + m₂).

    Inputs:
        mass_1 (float): kg.
        mass_2 (float): kg.
        g (float):      m/s² (default 9.81).

    Returns:
        dict: {"acceleration (m/s²)", "tension (N)", "heavier side goes down"}.
    """
    m1, m2, gg = positive(mass_1, "mass_1"), positive(mass_2, "mass_2"), positive(g, "g")
    return tidy({"acceleration (m/s²)": abs(m2 - m1) * gg / (m1 + m2), "tension (N)": 2 * m1 * m2 * gg / (m1 + m2),
                 "heavier side goes down": "neither (balanced)" if m1 == m2 else ("mass_2" if m2 > m1 else "mass_1")})


@physics_operation("high", "Mechanics", 'table_pulley(4, 2, mu=0.2)')
def table_pulley(mass_on_table, hanging_mass, mu=0.0, g=G_EARTH):
    """
    A block on a table pulled by a hanging mass over a pulley at the edge, with friction μ on the table.

    Inputs:
        mass_on_table (float): kg.
        hanging_mass (float):  kg.
        mu (float):            Coefficient of friction (default 0).
        g (float):             m/s² (default 9.81).

    Returns:
        dict: {"moves", "acceleration (m/s²)", "tension (N)", "friction (N)"}.
    """
    m1, m2, gg = positive(mass_on_table, "mass_on_table"), positive(hanging_mass, "hanging_mass"), positive(g, "g")
    friction_max = positive(mu, "mu", allow_zero=True) * m1 * gg
    pull = m2 * gg
    if pull <= friction_max:
        return tidy({"moves": False, "acceleration (m/s²)": 0.0, "tension (N)": pull, "friction (N)": pull})
    a = (pull - friction_max) / (m1 + m2)
    return tidy({"moves": True, "acceleration (m/s²)": a, "tension (N)": m2 * (gg - a), "friction (N)": friction_max})


@physics_operation("high", "Mechanics", 'circular_motion(0.5, 2, speed=4)')
def circular_motion(mass, radius, speed=None, period=None, rpm=None):
    """
    Uniform circular motion: ω = v / r, centripetal acceleration v² / r and force m v² / r. Give one of speed,
    period or revolutions per minute.

    Inputs:
        mass (float):           kg.
        radius (float):         m.
        speed (float | None):   m/s.
        period (float | None):  s per revolution.
        rpm (float | None):     revolutions per minute.

    Returns:
        dict: {"speed (m/s)", "angular velocity (rad/s)", "period (s)", "frequency (Hz)",
        "centripetal acceleration (m/s²)", "centripetal force (N)"}.
    """
    m, r = positive(mass, "mass"), positive(radius, "radius")
    if sum(x is not None for x in (speed, period, rpm)) != 1:
        raise ToolboxError("Give exactly one of speed, period or rpm.")
    if speed is not None:
        v = positive(speed, "speed")
    elif period is not None:
        v = 2 * math.pi * r / positive(period, "period")
    else:
        v = 2 * math.pi * r * positive(rpm, "rpm") / 60
    omega = v / r
    return tidy({"speed (m/s)": v, "angular velocity (rad/s)": omega, "period (s)": 2 * math.pi / omega,
                 "frequency (Hz)": omega / (2 * math.pi), "centripetal acceleration (m/s²)": v * v / r,
                 "centripetal force (N)": m * v * v / r})


@physics_operation("high", "Mechanics", 'banked_road(50, 15, mu=0.3)')
def banked_road(radius, angle, mu=0.0, g=G_EARTH):
    """
    Speeds on a banked curve: with no friction the design speed is √(r g tan θ); with friction μ the car can go
    between a minimum and a maximum speed without slipping.

    Inputs:
        radius (float): m.
        angle (float):  Banking angle, degrees (0-89).
        mu (float):     Coefficient of friction (default 0).
        g (float):      m/s² (default 9.81).

    Returns:
        dict: {"design speed (m/s)", "minimum speed (m/s)", "maximum speed (m/s)", "design speed (km/h)"}.
    """
    r, gg, mu_ = positive(radius, "radius"), positive(g, "g"), positive(mu, "mu", allow_zero=True)
    theta = number(angle, "angle")
    if not 0 <= theta < 90:
        raise ToolboxError("'angle' must be between 0 and 90 degrees.")
    t = math.tan(math.radians(theta))
    design = math.sqrt(r * gg * t)
    low_ratio = (t - mu_) / (1 + mu_ * t)
    vmin = math.sqrt(r * gg * low_ratio) if low_ratio > 0 else 0.0
    high_den = 1 - mu_ * t
    vmax = math.sqrt(r * gg * (t + mu_) / high_den) if high_den > 0 else math.inf
    return tidy({"design speed (m/s)": design, "minimum speed (m/s)": vmin, "maximum speed (m/s)": vmax,
                 "design speed (km/h)": design * 3.6})


@physics_operation("high", "Mechanics", 'vertical_circle(1.2)')
def vertical_circle(radius, g=G_EARTH):
    """
    The slowest motion that keeps a mass on a string going round a vertical circle: √(g r) at the top, which
    needs √(5 g r) at the bottom.

    Inputs:
        radius (float): m.
        g (float):      m/s² (default 9.81).

    Returns:
        dict: {"minimum speed at the top (m/s)", "minimum speed at the bottom (m/s)",
        "string tension at the bottom (× weight)"}.
    """
    r, gg = positive(radius, "radius"), positive(g, "g")
    return tidy({"minimum speed at the top (m/s)": math.sqrt(gg * r),
                 "minimum speed at the bottom (m/s)": math.sqrt(5 * gg * r),
                 "string tension at the bottom (× weight)": 6.0})


@physics_operation("high", "Mechanics", 'collision_1d(2, 3, 1, -1, restitution=1)')
def collision_1d(mass_1, velocity_1, mass_2, velocity_2, restitution=1.0):
    """
    A head-on collision: momentum is conserved and the coefficient of restitution e sets the bounce
    (e = 1 elastic, 0 perfectly inelastic - they stick together).

    Inputs:
        mass_1, mass_2 (float):          kg.
        velocity_1, velocity_2 (float):  m/s before the collision (sign gives the direction).
        restitution (float):             e, 0 to 1 (default 1).

    Returns:
        dict: {"velocity_1 after (m/s)", "velocity_2 after (m/s)", "momentum (kg m/s)",
        "kinetic energy before (J)", "kinetic energy after (J)", "kinetic energy lost (J)"}.
    """
    m1, m2 = positive(mass_1, "mass_1"), positive(mass_2, "mass_2")
    u1, u2 = number(velocity_1, "velocity_1"), number(velocity_2, "velocity_2")
    e = number(restitution, "restitution")
    if not 0 <= e <= 1:
        raise ToolboxError("'restitution' must be between 0 and 1.")
    p = m1 * u1 + m2 * u2
    v1 = (p - m2 * e * (u1 - u2)) / (m1 + m2)
    v2 = (p + m1 * e * (u1 - u2)) / (m1 + m2)
    before = 0.5 * m1 * u1 ** 2 + 0.5 * m2 * u2 ** 2
    after = 0.5 * m1 * v1 ** 2 + 0.5 * m2 * v2 ** 2
    return tidy({"velocity_1 after (m/s)": v1, "velocity_2 after (m/s)": v2, "momentum (kg m/s)": p,
                 "kinetic energy before (J)": before, "kinetic energy after (J)": after,
                 "kinetic energy lost (J)": 0.0 if before - after <= 1e-12 * max(before, 1.0) else before - after})


@physics_operation("high", "Mechanics", 'collision_2d_inelastic(1000, [20, 0], 1500, [0, 15])')
def collision_2d_inelastic(mass_1, velocity_1, mass_2, velocity_2):
    """
    Two bodies that stick together (perfectly inelastic) in 2-D or 3-D: v = (m₁ v₁ + m₂ v₂) / (m₁ + m₂).

    Inputs:
        mass_1, mass_2 (float):                 kg.
        velocity_1, velocity_2 (list[float]):   Velocity vectors before, m/s.

    Returns:
        dict: {"velocity after (m/s)", "speed after (m/s)", "direction (° from +x)", "kinetic energy lost (J)"}.
    """
    m1, m2 = positive(mass_1, "mass_1"), positive(mass_2, "mass_2")
    a, b = vector(velocity_1, "velocity_1"), vector(velocity_2, "velocity_2")
    if len(a) != len(b):
        raise ToolboxError("Both velocities need the same number of components.")
    v = [(m1 * x + m2 * y) / (m1 + m2) for x, y in zip(a, b)]
    ke = lambda m, w: 0.5 * m * sum(c * c for c in w)                          # noqa: E731
    return tidy({"velocity after (m/s)": v, "speed after (m/s)": math.sqrt(sum(c * c for c in v)),
                 "direction (° from +x)": math.degrees(math.atan2(v[1], v[0])),
                 "kinetic energy lost (J)": ke(m1, a) + ke(m2, b) - ke(m1 + m2, v)})


@physics_operation("high", "Mechanics", 'impulse_momentum(0.15, 30, -20, time=0.01)')
def impulse_momentum(mass, initial_velocity, final_velocity, time=None):
    """
    Impulse = change of momentum = m (v - u); with the contact time, the average force = impulse / time.

    Inputs:
        mass (float):             kg.
        initial_velocity (float): m/s.
        final_velocity (float):   m/s.
        time (float | None):      Contact time, s.

    Returns:
        dict: {"impulse (N s)", "initial momentum (kg m/s)", "final momentum (kg m/s)", "average force (N)"}.
    """
    m = positive(mass, "mass")
    u, v = number(initial_velocity, "initial_velocity"), number(final_velocity, "final_velocity")
    result = {"impulse (N s)": m * (v - u), "initial momentum (kg m/s)": m * u, "final momentum (kg m/s)": m * v}
    if time is not None:
        result["average force (N)"] = m * (v - u) / positive(time, "time")
    return tidy(result)


@physics_operation("high", "Mechanics", 'centre_of_mass([2, 3, 5], [[0, 0], [4, 0], [0, 3]])')
def centre_of_mass(masses, positions):
    """
    Centre of mass of point masses: r = Σ mᵢ rᵢ / Σ mᵢ (1-D, 2-D or 3-D positions).

    Inputs:
        masses (list[float]):           kg.
        positions (list[list[float]]):  One position per mass (a number for 1-D, or [x, y] / [x, y, z]).

    Returns:
        dict: {"centre of mass (m)", "total mass (kg)"}.
    """
    ms = number_list(masses, "masses", maximum=10_000)
    if any(m <= 0 for m in ms):
        raise ToolboxError("Every mass must be greater than zero.")
    if not isinstance(positions, (list, tuple)) or len(positions) != len(ms):
        raise ToolboxError("Give one position per mass.")
    rows = [[float(number(p, f"positions[{i}]"))] if not isinstance(p, (list, tuple)) else
            vector(p, f"positions[{i}]", sizes=(1, 2, 3)) for i, p in enumerate(positions)]
    size = len(rows[0])
    if any(len(r) != size for r in rows):
        raise ToolboxError("Every position needs the same number of components.")
    total = sum(ms)
    centre = [sum(m * r[k] for m, r in zip(ms, rows)) / total for k in range(size)]
    return tidy({"centre of mass (m)": centre[0] if size == 1 else centre, "total mass (kg)": total})


# shape -> (I / (m × size²), the size it uses)
INERTIA_SHAPES = {
    "rod_centre": (1 / 12, "length"), "rod_end": (1 / 3, "length"), "ring": (1.0, "radius"),
    "disc": (0.5, "radius"), "solid_cylinder": (0.5, "radius"), "hollow_cylinder": (1.0, "radius"),
    "solid_sphere": (0.4, "radius"), "hollow_sphere": (2 / 3, "radius"), "ring_diameter": (0.5, "radius"),
    "disc_diameter": (0.25, "radius"),
}


@physics_operation("high", "Mechanics", 'moment_of_inertia("solid_sphere", 2, 0.1)')
def moment_of_inertia(shape, mass, size, offset=0.0, width=None):
    """
    Moment of inertia of a standard shape about its usual axis, moved by the parallel-axis theorem
    I = I_cm + m d² if an offset is given.

    Inputs:
        shape (str):         rod_centre, rod_end, ring, disc, solid_cylinder, hollow_cylinder, solid_sphere,
                             hollow_sphere, ring_diameter, disc_diameter (about a diameter) or rectangle (a flat
                             plate about the axis through its centre at right angles to it; give width too).
        mass (float):        kg.
        size (float):        The radius, or the length of a rod or a rectangle side, m.
        offset (float):      Distance from the centre-of-mass axis to the parallel axis wanted, m (default 0).
        width (float|None):  The other side of a rectangle, m.

    Returns:
        dict: {"moment of inertia (kg m²)", "about", "radius of gyration (m)"}.
    """
    m, a = positive(mass, "mass"), positive(size, "size")
    d = positive(offset, "offset", allow_zero=True)
    key = text(shape, "shape").lower().replace(" ", "_")
    if key == "rectangle":
        if width is None:
            raise ToolboxError("A rectangle needs width as well as size.")
        inertia = m * (a * a + positive(width, "width") ** 2) / 12
        about = "an axis through the centre, at right angles to the plate"
    elif key in INERTIA_SHAPES:
        factor, _ = INERTIA_SHAPES[key]
        inertia = factor * m * a * a
        about = "one end" if key == "rod_end" else ("a diameter" if "diameter" in key else "the central axis")
        if key in ("rod_end",) and d:
            raise ToolboxError("For an offset axis start from rod_centre (the parallel-axis theorem uses the centre).")
    else:
        raise ToolboxError(f"Unknown shape '{shape}'. Choose one of: {', '.join(list(INERTIA_SHAPES) + ['rectangle'])}.")
    if d:
        inertia += m * d * d
        about = f"a parallel axis {d} m from the centre"
    return tidy({"moment of inertia (kg m²)": inertia, "about": about, "radius of gyration (m)": math.sqrt(inertia / m)})


ROLLING = {"ring": 1.0, "hollow_cylinder": 1.0, "disc": 0.5, "solid_cylinder": 0.5, "solid_sphere": 0.4,
           "hollow_sphere": 2 / 3, "sliding_block": 0.0}


@physics_operation("high", "Mechanics", 'rolling_motion("solid_sphere", 30, height=2)')
def rolling_motion(shape, angle, height=None, g=G_EARTH):
    """
    Rolling without slipping down a slope: a = g sin θ / (1 + k²/r²), where k²/r² is 1 for a ring, ½ for a disc,
    2/5 for a solid sphere; the speed at the bottom is √(2 g h / (1 + k²/r²)).

    Inputs:
        shape (str):           ring, hollow_cylinder, disc, solid_cylinder, solid_sphere, hollow_sphere or
                               sliding_block (no rolling, for comparison).
        angle (float):         Slope angle, degrees.
        height (float | None): Height dropped, m (for the final speed).
        g (float):             m/s² (default 9.81).

    Returns:
        dict: {"acceleration (m/s²)", "speed at the bottom (m/s)", "share of kinetic energy in rotation",
        "minimum friction coefficient"}.
    """
    key = text(shape, "shape").lower().replace(" ", "_")
    if key not in ROLLING:
        raise ToolboxError(f"Unknown shape '{shape}'. Choose one of: {', '.join(ROLLING)}.")
    k2 = ROLLING[key]
    theta = number(angle, "angle")
    if not 0 < theta < 90:
        raise ToolboxError("'angle' must be between 0 and 90 degrees.")
    gg = positive(g, "g")
    t = math.radians(theta)
    result = {"acceleration (m/s²)": gg * math.sin(t) / (1 + k2), "share of kinetic energy in rotation": k2 / (1 + k2),
              "minimum friction coefficient": math.tan(t) * k2 / (1 + k2)}
    if height is not None:
        result["speed at the bottom (m/s)"] = math.sqrt(2 * gg * positive(height, "height") / (1 + k2))
    return tidy(result)


@physics_operation("high", "Mechanics", 'rotational_dynamics(torque=12, inertia=3)')
def rotational_dynamics(torque=None, inertia=None, angular_acceleration=None):
    """
    Newton's second law for rotation, τ = I α; give any two and get the third.

    Inputs:
        torque (float | None):               N m.
        inertia (float | None):              Moment of inertia, kg m².
        angular_acceleration (float | None): rad/s².

    Returns:
        dict: {"solved_for", "torque (N m)", "inertia (kg m²)", "angular_acceleration (rad/s²)"}.
    """
    return solve_missing({"torque": torque, "inertia": inertia, "angular_acceleration": angular_acceleration},
                         lambda s: s["torque"] - s["inertia"] * s["angular_acceleration"],
                         {"torque": "N m", "inertia": "kg m²", "angular_acceleration": "rad/s²"})


@physics_operation("high", "Mechanics", 'angular_momentum_change(4, 2, 1.6)')
def angular_momentum_change(inertia_before, angular_velocity_before, inertia_after):
    """
    Conservation of angular momentum (a skater pulling in their arms): I₁ ω₁ = I₂ ω₂.

    Inputs:
        inertia_before (float):          kg m².
        angular_velocity_before (float): rad/s.
        inertia_after (float):           kg m².

    Returns:
        dict: {"angular velocity after (rad/s)", "angular momentum (kg m²/s)", "kinetic energy before (J)",
        "kinetic energy after (J)"}.
    """
    i1, i2 = positive(inertia_before, "inertia_before"), positive(inertia_after, "inertia_after")
    w1 = number(angular_velocity_before, "angular_velocity_before")
    w2 = i1 * w1 / i2
    return tidy({"angular velocity after (rad/s)": w2, "angular momentum (kg m²/s)": i1 * w1,
                 "kinetic energy before (J)": 0.5 * i1 * w1 ** 2, "kinetic energy after (J)": 0.5 * i2 * w2 ** 2})


# ---------------------------------------------------------------------------- gravitation

@physics_operation("high", "Mechanics", 'gravitational_force(5.97e24, 7.35e22, 3.84e8)')
def gravitational_force(mass_1, mass_2, distance):
    """
    Newton's law of gravitation, F = G m₁ m₂ / r², and the gravitational potential energy -G m₁ m₂ / r.

    Inputs:
        mass_1, mass_2 (float): kg.
        distance (float):       Centre-to-centre distance, m.

    Returns:
        dict: {"force (N)", "potential energy (J)"}.
    """
    m1, m2, r = positive(mass_1, "mass_1"), positive(mass_2, "mass_2"), positive(distance, "distance")
    G = value("G")
    return tidy({"force (N)": G * m1 * m2 / r ** 2, "potential energy (J)": -G * m1 * m2 / r})


@physics_operation("high", "Mechanics", 'gravity_variation(height=400000)')
def gravity_variation(height=0.0, depth=0.0, body="earth"):
    """
    Acceleration due to gravity above the surface, g = GM / (R + h)², or below it (uniform-density model),
    g = g_surface (1 - d / R).

    Inputs:
        height (float): m above the surface (default 0).
        depth (float):  m below the surface (default 0; give height or depth).
        body (str):     A body from the fact sheet (default "earth").

    Returns:
        dict: {"g (m/s²)", "g at the surface (m/s²)", "fraction of surface g"}.
    """
    mass, radius, _ = _body(body)
    h, d = positive(height, "height", allow_zero=True), positive(depth, "depth", allow_zero=True)
    if h and d:
        raise ToolboxError("Give a height or a depth, not both.")
    if d > radius:
        raise ToolboxError("The depth is more than the body's radius.")
    surface = value("G") * mass / radius ** 2
    g = value("G") * mass / (radius + h) ** 2 if h else surface * (1 - d / radius)
    return tidy({"g (m/s²)": g, "g at the surface (m/s²)": surface, "fraction of surface g": g / surface})


@physics_operation("high", "Mechanics", 'orbit(altitude=400000)')
def orbit(body="earth", radius=None, altitude=None, period=None, central_mass=None):
    """
    A circular orbit: speed √(GM/r), period 2π√(r³/GM), escape speed √(2GM/r), energy per kg -GM/2r. Give the
    orbit radius, the altitude above the surface, or the period (e.g. 86164 s for a geostationary orbit).

    Inputs:
        body (str):                  The central body (default "earth"); ignored if central_mass is given.
        radius (float | None):       Orbit radius from the centre, m.
        altitude (float | None):     Height above the surface, m.
        period (float | None):       Orbital period, s.
        central_mass (float | None): Your own central mass, kg.

    Returns:
        dict: {"radius (m)", "altitude (km)", "speed (m/s)", "period (s)", "period (hours)",
        "escape speed there (m/s)", "energy per kg (J/kg)"}.
    """
    if central_mass is not None:
        mass, surface_radius = positive(central_mass, "central_mass"), None
    else:
        mass, surface_radius, _ = _body(body)
    if sum(x is not None for x in (radius, altitude, period)) != 1:
        raise ToolboxError("Give exactly one of radius, altitude or period.")
    GM = value("G") * mass
    if radius is not None:
        r = positive(radius, "radius")
    elif altitude is not None:
        if surface_radius is None:
            raise ToolboxError("With central_mass, give the radius, not the altitude.")
        r = surface_radius + positive(altitude, "altitude", allow_zero=True)
    else:
        r = (GM * (positive(period, "period") / (2 * math.pi)) ** 2) ** (1 / 3)
    result = {"radius (m)": r}
    if surface_radius is not None:
        result["altitude (km)"] = (r - surface_radius) / 1000
        if r < surface_radius:
            result["note"] = "this orbit is inside the body - not possible"
    t = 2 * math.pi * math.sqrt(r ** 3 / GM)
    result.update({"speed (m/s)": math.sqrt(GM / r), "period (s)": t, "period (hours)": t / 3600,
                   "escape speed there (m/s)": math.sqrt(2 * GM / r), "energy per kg (J/kg)": -GM / (2 * r)})
    return tidy(result)


@physics_operation("high", "Astronomy", 'kepler_third_law(semi_major_axis=1.524)')
def kepler_third_law(period=None, semi_major_axis=None, central_mass=1.0):
    """
    Kepler's third law in solar-system units: T² = a³ / M, with T in years, a in astronomical units and M in
    solar masses. Give the period or the semi-major axis.

    Inputs:
        period (float | None):          Years.
        semi_major_axis (float | None): au.
        central_mass (float):           Solar masses (default 1, the Sun).

    Returns:
        dict: {"period (years)", "period (days)", "semi-major axis (au)", "semi-major axis (million km)"}.
    """
    mass = positive(central_mass, "central_mass")
    if (period is None) == (semi_major_axis is None):
        raise ToolboxError("Give the period or the semi-major axis (one of them).")
    if period is not None:
        t = positive(period, "period")
        a = (t * t * mass) ** (1 / 3)
    else:
        a = positive(semi_major_axis, "semi_major_axis")
        t = math.sqrt(a ** 3 / mass)
    return tidy({"period (years)": t, "period (days)": t * 365.25, "semi-major axis (au)": a,
                 "semi-major axis (million km)": a * ASTRONOMY["AU"][0] / 1e9})


@physics_operation("high", "Mechanics", 'escape_velocity("moon")')
def escape_velocity(body="earth", mass=None, radius=None):
    """
    Escape speed from the surface: v = √(2 G M / R).

    Inputs:
        body (str):             A body from the fact sheet (default "earth").
        mass (float | None):    Your own mass, kg (with radius).
        radius (float | None):  Your own radius, m.

    Returns:
        dict: {"escape speed (m/s)", "escape speed (km/s)"}.
    """
    if mass is not None or radius is not None:
        if mass is None or radius is None:
            raise ToolboxError("Give both mass and radius, or a body.")
        m, r = positive(mass, "mass"), positive(radius, "radius")
    else:
        m, r, _ = _body(body)
    v = math.sqrt(2 * value("G") * m / r)
    return tidy({"escape speed (m/s)": v, "escape speed (km/s)": v / 1000})
