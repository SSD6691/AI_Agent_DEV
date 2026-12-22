"""
toolbox/physics/thermal.py

Properties of matter, heat and thermodynamics (the "Heat", "Matter" and "Thermal physics" groups of the study
roadmap, middle and high school).

Matter:    hookes_law, elastic_deformation, buoyancy, continuity_bernoulli, torricelli_efflux,
           stokes_terminal_velocity, capillary_rise, reynolds_number, poiseuille_flow
Heat:      heat_energy, calorimetry_mixture, thermal_expansion, heat_conduction, newton_cooling, radiated_power,
           wien_peak
Gases:     ideal_gas, gas_law_change, kinetic_theory_speeds
Thermo:    thermodynamic_process, carnot_engine

Material data (specific heats, latent heats, conductivities, expansion coefficients) are textbook values at
room temperature, e.g. from the Engineering ToolBox and the CRC Handbook; every operation also takes your own
value. All results are in SI units; temperatures are in kelvin unless an input name says °C.
"""

import math

from ..errors import ToolboxError
from ._base import number, number_list, physics_operation, pick, positive, solve_missing, text, tidy
from .constants import value

G_EARTH = 9.81

SPECIFIC_HEAT = {"water": 4186, "ice": 2100, "steam": 2010, "aluminium": 900, "copper": 385, "iron": 450,
                 "steel": 490, "lead": 128, "glass": 840, "brass": 380, "silver": 235, "gold": 129,
                 "concrete": 880, "wood": 1700, "air": 1005, "ethanol": 2440, "mercury": 140, "oil": 1970}
LATENT_FUSION = {"water": 3.34e5, "lead": 2.45e4, "copper": 2.05e5, "aluminium": 3.97e5, "iron": 2.47e5}
LATENT_VAPORISATION = {"water": 2.26e6, "ethanol": 8.46e5, "mercury": 2.96e5}
CONDUCTIVITY = {"copper": 401, "aluminium": 237, "iron": 80, "steel": 50, "brass": 109, "silver": 429, "gold": 318,
                "glass": 0.8, "brick": 0.6, "concrete": 1.4, "wood": 0.12, "water": 0.6, "air": 0.026,
                "polystyrene": 0.033, "fibreglass": 0.04, "ice": 2.2}
LINEAR_EXPANSION = {"steel": 12e-6, "iron": 12e-6, "aluminium": 23e-6, "copper": 17e-6, "brass": 19e-6,
                    "glass": 9e-6, "pyrex": 3.3e-6, "concrete": 12e-6, "invar": 1.2e-6, "gold": 14e-6}
YOUNGS_MODULUS = {"steel": 200e9, "iron": 210e9, "aluminium": 69e9, "copper": 117e9, "brass": 100e9,
                  "glass": 70e9, "rubber": 0.05e9, "nylon": 3e9, "wood": 11e9, "bone": 18e9, "titanium": 116e9}


def _material(table, name, kind):
    """
    A material value from one of the tables.

    Inputs:
        table (dict): The table.
        name (str):   The material.
        kind (str):   What the value is, for the error message.

    Returns:
        float: The value.

    Raises:
        ToolboxError: If the material is not in the table.
    """
    key = text(name, "material").lower()
    if key not in table:
        raise ToolboxError(f"No {kind} for '{name}'. Known: {', '.join(table)} - or give your own value.")
    return table[key]


# ---------------------------------------------------------------------------- matter

@physics_operation("high", "Matter", 'hookes_law(spring_constant=200, extension=0.05)')
def hookes_law(force=None, spring_constant=None, extension=None):
    """
    Hooke's law F = k x (up to the limit of proportionality); give any two and get the third, plus the energy
    stored ½ k x².

    Inputs:
        force (float | None):           N.
        spring_constant (float | None): N/m.
        extension (float | None):       m.

    Returns:
        dict: {"solved_for", "force (N)", "spring_constant (N/m)", "extension (m)", "energy stored (J)"}.
    """
    result = solve_missing({"force": force, "spring_constant": spring_constant, "extension": extension},
                           lambda s: s["force"] - s["spring_constant"] * s["extension"],
                           {"force": "N", "spring_constant": "N/m", "extension": "m"})
    k, x = result["spring_constant (N/m)"], result["extension (m)"]
    result["energy stored (J)"] = tidy(0.5 * k * x * x)
    return result


@physics_operation("high", "Matter", 'elastic_deformation(force=1000, area=1e-6, length=2, material="steel")')
def elastic_deformation(force, area, length, youngs_modulus=None, material=None):
    """
    Stretching a wire or rod: stress = F / A, strain = stress / E, extension = strain × L, energy = ½ F ΔL.

    Inputs:
        force (float):                 N.
        area (float):                  Cross-section, m².
        length (float):                Original length, m.
        youngs_modulus (float | None): E in Pa (or give material).
        material (str | None):         steel, iron, aluminium, copper, brass, glass, rubber, nylon, wood, bone,
                                       titanium.

    Returns:
        dict: {"stress (Pa)", "strain", "extension (m)", "energy stored (J)", "Young's modulus (Pa)"}.
    """
    f, a, l0 = positive(force, "force"), positive(area, "area"), positive(length, "length")
    e = positive(youngs_modulus, "youngs_modulus") if youngs_modulus is not None else \
        _material(YOUNGS_MODULUS, material or "", "Young's modulus")
    stress = f / a
    strain = stress / e
    return tidy({"stress (Pa)": stress, "strain": strain, "extension (m)": strain * l0,
                 "energy stored (J)": 0.5 * f * strain * l0, "Young's modulus (Pa)": e})


@physics_operation("high", "Matter", 'buoyancy(volume=0.002, density=800)')
def buoyancy(volume, density=None, mass=None, fluid_density=1000, g=G_EARTH):
    """
    Archimedes' principle: the upthrust equals the weight of fluid displaced. Gives the upthrust when fully
    under, the apparent weight, and whether (and how deep) the object floats.

    Inputs:
        volume (float):         The object's volume, m³.
        density (float | None): The object's density, kg/m³ (or give mass).
        mass (float | None):    The object's mass, kg.
        fluid_density (float):  kg/m³ (default water, 1000).
        g (float):              m/s² (default 9.81).

    Returns:
        dict: {"weight (N)", "upthrust when fully under (N)", "apparent weight when under (N)", "floats",
        "fraction submerged when floating"}.
    """
    v = positive(volume, "volume")
    if (density is None) == (mass is None):
        raise ToolboxError("Give the object's density or its mass (one of them).")
    m = positive(mass, "mass") if mass is not None else positive(density, "density") * v
    rho_f, gg = positive(fluid_density, "fluid_density"), positive(g, "g")
    weight, up = m * gg, rho_f * v * gg
    floats = weight < up
    return tidy({"weight (N)": weight, "upthrust when fully under (N)": up,
                 "apparent weight when under (N)": weight - up, "floats": floats,
                 "fraction submerged when floating": (weight / up) if floats else 1.0})


@physics_operation("high", "Matter", 'continuity_bernoulli(area_1=0.01, speed_1=2, area_2=0.005, pressure_1=200000)')
def continuity_bernoulli(area_1, speed_1, area_2, pressure_1=None, height_1=0.0, height_2=0.0, density=1000,
                         g=G_EARTH):
    """
    Flow of an ideal fluid in a pipe: continuity A₁v₁ = A₂v₂ and Bernoulli's equation
    p₁ + ½ρv₁² + ρgh₁ = p₂ + ½ρv₂² + ρgh₂.

    Inputs:
        area_1, area_2 (float):     Cross-sections, m².
        speed_1 (float):            m/s at section 1.
        pressure_1 (float | None):  Pa at section 1 (for p₂).
        height_1, height_2 (float): m (default 0).
        density (float):            kg/m³ (default water).
        g (float):                  m/s².

    Returns:
        dict: {"speed_2 (m/s)", "flow rate (m³/s)", "pressure_2 (Pa)", "pressure drop (Pa)"}.
    """
    a1, a2, v1 = positive(area_1, "area_1"), positive(area_2, "area_2"), positive(speed_1, "speed_1", allow_zero=True)
    rho, gg = positive(density, "density"), positive(g, "g")
    h1, h2 = number(height_1, "height_1"), number(height_2, "height_2")
    v2 = a1 * v1 / a2
    result = {"speed_2 (m/s)": v2, "flow rate (m³/s)": a1 * v1}
    drop = 0.5 * rho * (v2 ** 2 - v1 ** 2) + rho * gg * (h2 - h1)
    result["pressure drop (Pa)"] = drop
    if pressure_1 is not None:
        p2 = number(pressure_1, "pressure_1") - drop
        result["pressure_2 (Pa)"] = p2
        if p2 < 0:
            result["note"] = "a negative pressure means the flow cannot stay like this (cavitation)"
    return tidy(result)


@physics_operation("high", "Matter", 'torricelli_efflux(5)')
def torricelli_efflux(depth, hole_height=None, g=G_EARTH):
    """
    Torricelli's law: water leaves a hole a depth h below the surface at v = √(2 g h); with the hole's height
    above the ground the jet lands 2√(h × height) away.

    Inputs:
        depth (float):               m from the surface down to the hole.
        hole_height (float | None):  m from the hole down to the ground.
        g (float):                   m/s².

    Returns:
        dict: {"speed (m/s)", "landing distance (m)"}.
    """
    h, gg = positive(depth, "depth"), positive(g, "g")
    result = {"speed (m/s)": math.sqrt(2 * gg * h)}
    if hole_height is not None:
        result["landing distance (m)"] = 2 * math.sqrt(h * positive(hole_height, "hole_height", allow_zero=True))
    return tidy(result)


@physics_operation("high", "Matter", 'stokes_terminal_velocity(1e-3, 7800, fluid_density=1260, viscosity=1.41)')
def stokes_terminal_velocity(radius, density, fluid_density=1000, viscosity=1.0e-3, g=G_EARTH):
    """
    Terminal speed of a small sphere falling through a viscous fluid (Stokes' law, F = 6πηrv):
    v = 2 r² (ρ - σ) g / (9 η). Valid only when the Reynolds number is small (checked).

    Inputs:
        radius (float):        m.
        density (float):       The sphere's density, kg/m³.
        fluid_density (float): kg/m³ (default water).
        viscosity (float):     Pa s (default water, 1.0e-3; glycerine is about 1.41).
        g (float):             m/s².

    Returns:
        dict: {"terminal speed (m/s)", "Reynolds number", "stokes law valid"}.
    """
    r, rho, sigma = positive(radius, "radius"), positive(density, "density"), positive(fluid_density, "fluid_density")
    eta, gg = positive(viscosity, "viscosity"), positive(g, "g")
    v = 2 * r * r * (rho - sigma) * gg / (9 * eta)
    re = sigma * abs(v) * 2 * r / eta
    return tidy({"terminal speed (m/s)": v, "Reynolds number": re, "stokes law valid": re < 1,
                 "direction": "falls" if v > 0 else "rises"})


@physics_operation("high", "Matter", 'capillary_rise(0.25e-3)')
def capillary_rise(radius, surface_tension=0.0728, contact_angle=0.0, density=1000, g=G_EARTH):
    """
    Height a liquid climbs (or sinks, for mercury) in a narrow tube: h = 2 γ cos θ / (ρ g r).

    Inputs:
        radius (float):          Tube radius, m.
        surface_tension (float): N/m (default water at 20 °C, 0.0728).
        contact_angle (float):   Degrees (0 for clean glass and water; mercury about 140).
        density (float):         kg/m³.
        g (float):               m/s².

    Returns:
        dict: {"height (m)", "rises"}.
    """
    r, gamma = positive(radius, "radius"), positive(surface_tension, "surface_tension")
    h = 2 * gamma * math.cos(math.radians(number(contact_angle, "contact_angle"))) / (positive(density, "density")
                                                                                       * positive(g, "g") * r)
    return tidy({"height (m)": h, "rises": h > 0})


@physics_operation("university", "Other core areas", 'reynolds_number(1000, 2, 0.05, 1.0e-3)')
def reynolds_number(density, speed, length, viscosity):
    """
    Reynolds number Re = ρ v L / η: below about 2000 pipe flow is smooth (laminar), above about 4000 turbulent.

    Inputs:
        density (float):   kg/m³.
        speed (float):     m/s.
        length (float):    The size (pipe diameter), m.
        viscosity (float): Pa s.

    Returns:
        dict: {"Reynolds number", "flow (in a pipe)"}.
    """
    re = positive(density, "density") * positive(speed, "speed") * positive(length, "length") / positive(viscosity, "viscosity")
    flow = "laminar" if re < 2000 else ("turbulent" if re > 4000 else "transitional")
    return tidy({"Reynolds number": re, "flow (in a pipe)": flow})


@physics_operation("university", "Other core areas", 'poiseuille_flow(0.001, 1, 1000, 1.0e-3)')
def poiseuille_flow(radius, length, pressure_difference, viscosity):
    """
    Laminar flow through a pipe (Hagen-Poiseuille): Q = π r⁴ Δp / (8 η L). Halving the radius cuts the flow 16
    times.

    Inputs:
        radius (float):              m.
        length (float):              m.
        pressure_difference (float): Pa.
        viscosity (float):           Pa s.

    Returns:
        dict: {"flow rate (m³/s)", "mean speed (m/s)", "maximum speed (m/s)"}.
    """
    r, l_ = positive(radius, "radius"), positive(length, "length")
    dp, eta = positive(pressure_difference, "pressure_difference"), positive(viscosity, "viscosity")
    q = math.pi * r ** 4 * dp / (8 * eta * l_)
    mean = q / (math.pi * r * r)
    return tidy({"flow rate (m³/s)": q, "mean speed (m/s)": mean, "maximum speed (m/s)": 2 * mean})


# ---------------------------------------------------------------------------- heat

@physics_operation("middle", "Heat", 'heat_energy(2, 20, 100, material="water")')
def heat_energy(mass, start, end, material="water", specific_heat=None, phase_change=None, latent_heat=None):
    """
    Heat to warm (or released on cooling) Q = m c ΔT, plus m L for a change of state (melting or boiling).

    Inputs:
        mass (float):                kg.
        start, end (float):          Temperatures, °C.
        material (str):              For the specific heat (water, ice, steam, aluminium, copper, iron, ...).
        specific_heat (float | None): J/(kg K), your own value.
        phase_change (str | None):   "melting" or "boiling" (adds the latent heat once).
        latent_heat (float | None):  J/kg, your own value.

    Returns:
        dict: {"heat for the temperature change (J)", "latent heat (J)", "total heat (J)", "specific heat used"}.
    """
    m = positive(mass, "mass")
    t0, t1 = number(start, "start"), number(end, "end")
    c = positive(specific_heat, "specific_heat") if specific_heat is not None else \
        _material(SPECIFIC_HEAT, material, "specific heat")
    sensible = m * c * (t1 - t0)
    latent = 0.0
    if phase_change is not None:
        kind = pick(("melting", "boiling"), phase_change, "phase_change")
        if latent_heat is not None:
            big_l = positive(latent_heat, "latent_heat")
        else:
            big_l = _material(LATENT_FUSION if kind == "melting" else LATENT_VAPORISATION, material, "latent heat")
        latent = m * big_l * (1 if t1 >= t0 else -1)
    return tidy({"heat for the temperature change (J)": sensible, "latent heat (J)": latent,
                 "total heat (J)": sensible + latent, "specific heat used (J/(kg K))": c,
                 "note": "positive = heat taken in, negative = heat given out"})


@physics_operation("high", "Thermal physics", 'calorimetry_mixture([[0.2, 4186, 80], [0.3, 4186, 20]])')
def calorimetry_mixture(bodies, ice_mass=0.0, ice_temperature=0.0):
    """
    Final temperature when bodies at different temperatures are mixed with no heat lost (heat lost by the hot =
    heat gained by the cold). Ice at or below 0 °C can be added; it melts if there is enough heat.

    Inputs:
        bodies (list[[mass, specific_heat, temperature]]): kg, J/(kg K), °C - water, a calorimeter cup, metal ...
        ice_mass (float):          kg of ice added (default 0).
        ice_temperature (float):   °C of that ice (≤ 0, default 0).

    Returns:
        dict: {"final temperature (°C)", "ice melted (kg)", "ice left (kg)", "water frozen (kg)"} - bodies with
        water's specific heat (4186) count as water, which freezes if the ice is cold enough.
    """
    if not isinstance(bodies, (list, tuple)) or not bodies:
        raise ToolboxError("'bodies' must be a list of [mass, specific_heat, temperature].")
    rows = []
    for i, body in enumerate(bodies):
        m, c, t = number_list(body, f"bodies[{i}]", minimum=3, maximum=3)
        rows.append((positive(m, f"bodies[{i}] mass"), positive(c, f"bodies[{i}] specific heat"), t))
    ice = positive(ice_mass, "ice_mass", allow_zero=True)
    t_ice = number(ice_temperature, "ice_temperature")
    if t_ice > 0:
        raise ToolboxError("'ice_temperature' must be 0 °C or below.")
    capacity = sum(m * c for m, c, _ in rows)
    content = sum(m * c * t for m, c, t in rows)
    if ice == 0:
        return tidy({"final temperature (°C)": content / capacity, "ice melted (kg)": 0.0, "ice left (kg)": 0.0,
                     "water frozen (kg)": 0.0})
    c_ice, c_water, lf = SPECIFIC_HEAT["ice"], SPECIFIC_HEAT["water"], LATENT_FUSION["water"]
    to_zero = content - 0 * capacity                      # heat the bodies give out cooling to 0 °C
    warm_ice = ice * c_ice * (0 - t_ice)
    melt_all = warm_ice + ice * lf
    if to_zero >= melt_all:                               # all ice melts; then everything shares the rest
        final = (to_zero - melt_all) / (capacity + ice * c_water)
        return tidy({"final temperature (°C)": final, "ice melted (kg)": ice, "ice left (kg)": 0.0,
                     "water frozen (kg)": 0.0})
    if to_zero >= warm_ice:                               # stays at 0 °C with some ice melted
        melted = (to_zero - warm_ice) / lf
        return tidy({"final temperature (°C)": 0.0, "ice melted (kg)": melted, "ice left (kg)": ice - melted,
                     "water frozen (kg)": 0.0})
    # The bodies cannot even warm the ice to 0 °C. Bodies with water's specific heat are water: they freeze,
    # giving out latent heat, before anything goes below 0 °C.
    water = sum(m for m, c, _ in rows if c == c_water)
    deficit = warm_ice - to_zero
    if deficit <= water * lf:
        return tidy({"final temperature (°C)": 0.0, "ice melted (kg)": 0.0, "ice left (kg)": ice,
                     "water frozen (kg)": deficit / lf})
    # Everything freezes and ends below 0 °C: heat balance with the water now ice.
    others = [(m, c, t) for m, c, t in rows if c != c_water]
    capacity_below = ice * c_ice + water * c_ice + sum(m * c for m, c, _ in others)
    final = (ice * c_ice * t_ice + sum(m * c * t + m * lf for m, c, t in rows if c == c_water)
             + sum(m * c * t for m, c, t in others)) / capacity_below
    return tidy({"final temperature (°C)": final, "ice melted (kg)": 0.0, "ice left (kg)": ice,
                 "water frozen (kg)": water})


@physics_operation("high", "Thermal physics", 'thermal_expansion(10, 40, material="steel")')
def thermal_expansion(size, temperature_change, coefficient=None, material=None, kind="linear"):
    """
    Thermal expansion: ΔL = α L ΔT (linear), ΔA = 2α A ΔT (area), ΔV = 3α V ΔT (volume, or use your own β).

    Inputs:
        size (float):                 The original length (m), area (m²) or volume (m³).
        temperature_change (float):   K (or °C difference).
        coefficient (float | None):   α per K for linear and area; β for volume (default: from material).
        material (str | None):        steel, iron, aluminium, copper, brass, glass, pyrex, concrete, invar, gold.
        kind (str):                   "linear", "area" or "volume".

    Returns:
        dict: {"change", "new size", "coefficient used (1/K)"}.
    """
    s0, dt = positive(size, "size"), number(temperature_change, "temperature_change")
    k = pick(("linear", "area", "volume"), kind)
    if coefficient is not None:
        coeff = number(coefficient, "coefficient")
        factor = 2 if k == "area" else 1
    else:
        coeff = _material(LINEAR_EXPANSION, material or "", "expansion coefficient")
        factor = {"linear": 1, "area": 2, "volume": 3}[k]
    change = factor * coeff * s0 * dt
    return tidy({"change": change, "new size": s0 + change, "coefficient used (1/K)": coeff * factor})


@physics_operation("high", "Thermal physics", 'heat_conduction(area=2, temperature_difference=20, '
                                              'layers=[[0.1, "brick"], [0.05, "polystyrene"]])')
def heat_conduction(area, temperature_difference, layers):
    """
    Steady heat flow through a wall of one or more layers in series: P = A ΔT / Σ(L / k) - each layer adds a
    thermal resistance L / (k A).

    Inputs:
        area (float):                   m².
        temperature_difference (float): K between the two faces.
        layers (list[[thickness, k or material]]): Thickness in m and conductivity in W/(m K) or a material name
                                        (copper, aluminium, iron, glass, brick, concrete, wood, air, polystyrene,
                                        fibreglass, ...).

    Returns:
        dict: {"heat flow (W)", "U-value (W/(m² K))", "temperature drop per layer (K)"}.
    """
    a, dt = positive(area, "area"), number(temperature_difference, "temperature_difference")
    if not isinstance(layers, (list, tuple)) or not layers:
        raise ToolboxError("'layers' must be a list of [thickness, conductivity or material].")
    resistances = []
    for i, layer in enumerate(layers):
        if not isinstance(layer, (list, tuple)) or len(layer) != 2:
            raise ToolboxError(f"'layers[{i}]' must be [thickness, conductivity or material].")
        thickness = positive(layer[0], f"layers[{i}] thickness")
        k = _material(CONDUCTIVITY, layer[1], "conductivity") if isinstance(layer[1], str) else \
            positive(layer[1], f"layers[{i}] conductivity")
        resistances.append(thickness / (k * a))
    total = sum(resistances)
    power = dt / total
    return tidy({"heat flow (W)": power, "U-value (W/(m² K))": 1 / (total * a),
                 "temperature drop per layer (K)": [power * r for r in resistances]})


@physics_operation("high", "Thermal physics", 'newton_cooling(90, 20, 0.05, time=10)')
def newton_cooling(start, surroundings, rate_constant, time=None, target=None):
    """
    Newton's law of cooling: T(t) = T_s + (T₀ - T_s) e^(-k t). Give a time (for the temperature) or a target
    temperature (for the time it takes).

    Inputs:
        start (float):          °C at t = 0.
        surroundings (float):   °C of the room.
        rate_constant (float):  k per minute (or per second - the time is in the same unit).
        time (float | None):    The time.
        target (float | None):  A temperature between the start and the surroundings.

    Returns:
        dict: {"temperature", "time"}.
    """
    t0, ts, k = number(start, "start"), number(surroundings, "surroundings"), positive(rate_constant, "rate_constant")
    if (time is None) == (target is None):
        raise ToolboxError("Give a time or a target temperature (one of them).")
    if time is not None:
        t = positive(time, "time", allow_zero=True)
        return tidy({"temperature": ts + (t0 - ts) * math.exp(-k * t), "time": t})
    goal = number(target, "target")
    ratio = (goal - ts) / (t0 - ts) if t0 != ts else -1
    if not 0 < ratio <= 1:
        raise ToolboxError("The target must lie between the start and the surroundings.")
    return tidy({"temperature": goal, "time": -math.log(ratio) / k})


@physics_operation("high", "Thermal physics", 'radiated_power(1, 400, emissivity=0.9, surroundings=300)')
def radiated_power(area, temperature, emissivity=1.0, surroundings=None):
    """
    Thermal radiation (Stefan-Boltzmann law): P = ε σ A T⁴; with the surroundings' temperature, the net loss
    ε σ A (T⁴ - T_s⁴).

    Inputs:
        area (float):                 m².
        temperature (float):          K.
        emissivity (float):           0-1 (1 = black body).
        surroundings (float | None):  K.

    Returns:
        dict: {"power emitted (W)", "net power lost (W)", "peak wavelength (m)"}.
    """
    a, t = positive(area, "area"), positive(temperature, "temperature")
    e = number(emissivity, "emissivity")
    if not 0 < e <= 1:
        raise ToolboxError("'emissivity' must be between 0 and 1.")
    sigma = value("sigma")
    result = {"power emitted (W)": e * sigma * a * t ** 4, "peak wavelength (m)": value("b_wien") / t}
    if surroundings is not None:
        result["net power lost (W)"] = e * sigma * a * (t ** 4 - positive(surroundings, "surroundings") ** 4)
    return tidy(result)


@physics_operation("high", "Thermal physics", 'wien_peak(temperature=5772)')
def wien_peak(temperature=None, wavelength=None):
    """
    Wien's displacement law λ_max T = b (b = 2.898 × 10⁻³ m K): give a temperature for the peak wavelength, or a
    peak wavelength for the temperature (how astronomers read a star's colour).

    Inputs:
        temperature (float | None): K.
        wavelength (float | None):  m.

    Returns:
        dict: {"temperature (K)", "peak wavelength (m)", "peak wavelength (nm)", "band"}.
    """
    b = value("b_wien")
    if (temperature is None) == (wavelength is None):
        raise ToolboxError("Give the temperature or the peak wavelength (one of them).")
    t = positive(temperature, "temperature") if temperature is not None else b / positive(wavelength, "wavelength")
    lam = b / t
    band = "ultraviolet" if lam < 380e-9 else ("visible" if lam <= 750e-9 else "infrared")
    return tidy({"temperature (K)": t, "peak wavelength (m)": lam, "peak wavelength (nm)": lam * 1e9, "band": band})


# ---------------------------------------------------------------------------- gases

@physics_operation("high", "Thermal physics", 'ideal_gas(moles=1, temperature=273.15, pressure=101325)')
def ideal_gas(pressure=None, volume=None, moles=None, temperature=None):
    """
    The ideal gas law p V = n R T; give any three and get the fourth.

    Inputs:
        pressure (float | None):    Pa.
        volume (float | None):      m³.
        moles (float | None):       mol.
        temperature (float | None): K.

    Returns:
        dict: {"solved_for", "pressure (Pa)", "volume (m³)", "moles (mol)", "temperature (K)"}.
    """
    R = value("R")
    return solve_missing({"pressure": pressure, "volume": volume, "moles": moles, "temperature": temperature},
                         lambda s: s["pressure"] * s["volume"] - s["moles"] * R * s["temperature"],
                         {"pressure": "Pa", "volume": "m³", "moles": "mol", "temperature": "K"})


@physics_operation("high", "Thermal physics", 'gas_law_change(100000, 2, 300, volume_2=1, temperature_2=450)')
def gas_law_change(pressure_1, volume_1, temperature_1, pressure_2=None, volume_2=None, temperature_2=None):
    """
    The combined gas law p₁V₁/T₁ = p₂V₂/T₂ for a fixed amount of gas (Boyle's, Charles's and the pressure law are
    special cases); give two of the final values and get the third.

    Inputs:
        pressure_1, volume_1, temperature_1 (float): The starting state (any pressure and volume units; K).
        pressure_2, volume_2, temperature_2 (float | None): Two of the final values.

    Returns:
        dict: {"solved_for", "pressure_2", "volume_2", "temperature_2 (K)"}.
    """
    constant = positive(pressure_1, "pressure_1") * positive(volume_1, "volume_1") / positive(temperature_1, "temperature_1")
    return solve_missing({"pressure_2": pressure_2, "volume_2": volume_2, "temperature_2": temperature_2},
                         lambda s: s["pressure_2"] * s["volume_2"] - constant * s["temperature_2"],
                         {"pressure_2": "", "volume_2": "", "temperature_2": "K"})


@physics_operation("high", "Thermal physics", 'kinetic_theory_speeds(0.032, 300)')
def kinetic_theory_speeds(molar_mass, temperature):
    """
    Molecular speeds in a gas (kinetic theory, Maxwell-Boltzmann): most probable √(2RT/M), mean √(8RT/πM),
    root-mean-square √(3RT/M), and the mean kinetic energy per molecule (3/2) k T.

    Inputs:
        molar_mass (float):  kg/mol (oxygen O₂ is 0.032, nitrogen 0.028, helium 0.004).
        temperature (float): K.

    Returns:
        dict: {"most probable speed (m/s)", "mean speed (m/s)", "rms speed (m/s)",
        "mean kinetic energy per molecule (J)", "... (eV)"}.
    """
    m, t = positive(molar_mass, "molar_mass"), positive(temperature, "temperature")
    R, kb = value("R"), value("k_B")
    energy = 1.5 * kb * t
    return tidy({"most probable speed (m/s)": math.sqrt(2 * R * t / m), "mean speed (m/s)": math.sqrt(8 * R * t / (math.pi * m)),
                 "rms speed (m/s)": math.sqrt(3 * R * t / m), "mean kinetic energy per molecule (J)": energy,
                 "mean kinetic energy per molecule (eV)": energy / value("e")})


# ---------------------------------------------------------------------------- thermodynamics

@physics_operation("high", "Thermal physics", 'thermodynamic_process("isothermal", 1, 300, 0.01, final_volume=0.02)')
def thermodynamic_process(process, moles, temperature, volume, final_volume=None, final_pressure=None,
                          final_temperature=None, gamma=1.4):
    """
    Work, heat and internal-energy change for an ideal gas (first law ΔU = Q - W, W = work done BY the gas) in
    an isothermal, isobaric, isochoric or adiabatic (reversible) process.

    Inputs:
        process (str):                    "isothermal", "isobaric", "isochoric" or "adiabatic".
        moles (float):                    mol.
        temperature (float):              Starting temperature, K.
        volume (float):                   Starting volume, m³.
        final_volume (float | None):      m³ (isothermal, isobaric, adiabatic).
        final_pressure (float | None):    Pa (isothermal, isochoric, adiabatic - instead of the volume).
        final_temperature (float | None): K (isobaric, isochoric, adiabatic).
        gamma (float):                    Cp/Cv (1.4 for air, 5/3 for a monatomic gas).

    Returns:
        dict: {"initial state": {p, V, T}, "final state": {p, V, T}, "work by gas (J)", "heat in (J)",
        "internal energy change (J)"}.
    """
    kind = pick(("isothermal", "isobaric", "isochoric", "adiabatic"), process, "process")
    n, t1, v1 = positive(moles, "moles"), positive(temperature, "temperature"), positive(volume, "volume")
    g = number(gamma, "gamma")
    if g <= 1:
        raise ToolboxError("'gamma' must be greater than 1.")
    R = value("R")
    cv = R / (g - 1)
    p1 = n * R * t1 / v1
    finals = {k: v for k, v in (("V", final_volume), ("p", final_pressure), ("T", final_temperature)) if v is not None}
    if len(finals) != 1:
        raise ToolboxError("Give exactly one final value (volume, pressure or temperature).")
    (which, amount), = finals.items()
    amount = positive(amount, f"final {which}")
    if kind == "isothermal":
        if which == "T":
            raise ToolboxError("An isothermal process keeps T; give the final volume or pressure.")
        v2 = amount if which == "V" else n * R * t1 / amount
        t2 = t1
        work = n * R * t1 * math.log(v2 / v1)
    elif kind == "isobaric":
        if which == "p":
            raise ToolboxError("An isobaric process keeps p; give the final volume or temperature.")
        v2 = amount if which == "V" else v1 * amount / t1
        t2 = t1 * v2 / v1
        work = p1 * (v2 - v1)
    elif kind == "isochoric":
        if which == "V":
            raise ToolboxError("An isochoric process keeps V; give the final pressure or temperature.")
        v2 = v1
        t2 = amount if which == "T" else amount * v1 / (n * R)
        work = 0.0
    else:
        if which == "V":
            v2 = amount
        elif which == "T":
            v2 = v1 * (t1 / amount) ** (1 / (g - 1))
        else:
            v2 = v1 * (p1 / amount) ** (1 / g)
        t2 = t1 * (v1 / v2) ** (g - 1)
        work = n * cv * (t1 - t2)
    du = n * cv * (t2 - t1)
    heat = du + work
    p2 = n * R * t2 / v2
    return tidy({"initial state": {"pressure (Pa)": p1, "volume (m³)": v1, "temperature (K)": t1},
                 "final state": {"pressure (Pa)": p2, "volume (m³)": v2, "temperature (K)": t2},
                 "work by gas (J)": work, "heat in (J)": 0.0 if kind == "adiabatic" else heat,
                 "internal energy change (J)": du})


@physics_operation("high", "Thermal physics", 'carnot_engine(500, 300, heat_in=1000)')
def carnot_engine(hot, cold, heat_in=None):
    """
    The best any heat engine can do between two temperatures: efficiency 1 - T_c/T_h; also the best
    refrigerator COP T_c/(T_h - T_c) and heat-pump COP T_h/(T_h - T_c).

    Inputs:
        hot (float):            K of the hot reservoir.
        cold (float):           K of the cold reservoir.
        heat_in (float | None): J taken from the hot reservoir (for the work and the heat rejected).

    Returns:
        dict: {"efficiency (%)", "refrigerator COP", "heat pump COP", "work out (J)", "heat rejected (J)"}.
    """
    th, tc = positive(hot, "hot"), positive(cold, "cold")
    if tc >= th:
        raise ToolboxError("The hot reservoir must be hotter than the cold one (in kelvin).")
    eff = 1 - tc / th
    result = {"efficiency (%)": eff * 100, "refrigerator COP": tc / (th - tc), "heat pump COP": th / (th - tc)}
    if heat_in is not None:
        q = positive(heat_in, "heat_in")
        result.update({"work out (J)": eff * q, "heat rejected (J)": q - eff * q})
    return tidy(result)
