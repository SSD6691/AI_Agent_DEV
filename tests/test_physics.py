"""
tests/test_physics.py

Tests for the physics calculators (toolbox/physics, all six stages of the study roadmap):
  - constants: CODATA 2022 values (exact SI constants), lookup by key, symbol and plain name, IAU and NASA data
  - units: conversions (incl. °C/°F and compound units such as J/(mol K)), dimensions, the dimensional check of
    an equation, Rayleigh's method (pendulum period, drag with a Reynolds-number group), refused nonsense
  - mechanics, matter and heat, waves and optics, electricity and magnetism, modern physics, electronics,
    astronomy and practical work - each against textbook values worked out by hand
  - university: Lagrangian and Hamiltonian mechanics, normal modes, orbits, relativity, electromagnetism,
    optics, simulations (drag, Verlet orbit), quantum mechanics (box, oscillator, numerical Schrödinger,
    wells, tunnelling, spin, Clebsch-Gordan), statistical physics, atomic, solid-state and nuclear physics
  - master's: density matrices, QFT running couplings and cross sections, GR tests (GPS, light bending, Mercury,
    gravitational waves, ΛCDM distances, Kerr), critical phenomena, BCS, quantum Hall, SSH, a quantum-circuit
    simulator (Bell, GHZ, CHSH, Grover), astrophysics (Lane-Emden), plasmas, the nuclear shell model, chaos
  - PhD demos: unification, neutrino oscillation, Hawking evaporation, inflation, exoplanet transits, Ising Monte
    Carlo (incl. the process pool and T_c), Hubbard and Kitaev models, quantum error correction, QKD, Kuramoto,
    Vicsek, turbulence, solitons, tokamaks, DNA elasticity, climate, earthquakes, Shockley-Queisser
  - the registry: every physics operation has a docstring, a full-sentence summary, a roadmap topic and a level
    that maps to a stage; names do not clash with maths; parameter_sweep runs in threads; bad input gives a
    clear ToolboxError

Everything runs offline.

How to run (from any folder):  python tests/test_physics.py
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
import sys

sys.path.insert(0, PROJECT_ROOT)
os.chdir(PROJECT_ROOT)
import toolbox.physics                                    # noqa: F401  (registers the physics calculators)
from toolbox import ToolboxError
from toolbox.maths import _core, catalog
from toolbox.physics import constants
from toolbox.subjects import LEVEL_TO_STAGE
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


def close(label, got, expected, rel=1e-6, abs_tol=0.0):
    """
    Check that a number is close to the expected value (relative tolerance).

    Inputs:
        label (str):      What is checked.
        got (float):      The actual number.
        expected (float): The expected number.
        rel (float):      Relative tolerance (default 1e-6).
        abs_tol (float):  Absolute tolerance (default 0).

    Returns:
        None.
    """
    try:
        ok = math.isclose(float(got), float(expected), rel_tol=rel, abs_tol=abs_tol)
    except (TypeError, ValueError):
        ok = False
    check(label, True if ok else got, True if ok else expected)


def raises(label, function, *args, **kwargs):
    """
    Check that a call raises ToolboxError.

    Inputs:
        label (str):         What is checked.
        function (callable): The call.
        *args, **kwargs:     Its inputs.

    Returns:
        None.
    """
    try:
        function(*args, **kwargs)
    except ToolboxError:
        check(label, "raised", "raised")
        return
    except Exception as error:                      # the wrong error type is a failure too
        check(label, type(error).__name__, "ToolboxError")
        return
    check(label, "no error", "ToolboxError")


def op(name, *args, **kwargs):
    """
    Call a registered operation by name.

    Inputs:
        name (str):       The operation.
        *args, **kwargs:  Its inputs.

    Returns:
        object: Its result.
    """
    return _core.REGISTRY[name]["function"](*args, **kwargs)


def main():
    """
    Run every check in this file.

    Inputs:
        None.

    Returns:
        int: The number of failed checks.
    """
    global fails
    try:
        # ------------------------------------------------------------- constants
        check("c is exact", (constants.value("c"), op("physical_constant", "c")["exact"]), (299792458.0, True))
        check("h is the 2019 SI value", constants.value("h"), 6.62607015e-34)
        check("e is exact", constants.value("e"), 1.602176634e-19)
        check("find by plain name", op("physical_constant", "speed of light")["symbol"], "c")
        check("g and G are different", (op("physical_constant", "g")["value"], op("physical_constant", "G")["value"]),
              (9.80665, 6.6743e-11))
        check("G is measured", op("physical_constant", "G")["exact"], False)
        check("electron mass keeps its digits", op("physical_constant", "electron mass")["value"], 9.1093837139e-31)
        check("the source is named", op("physical_constant", "h")["source"], "CODATA 2022 (NIST)")
        close("a parsec", op("physical_constant", "pc")["value"], 3.0856775814913673e16)
        check("search the constants", [r["key"] for r in op("list_physical_constants", "magneton")], ["mu_B", "mu_N"])
        raises("unknown constant", op, "physical_constant", "flubber constant")
        check("Mars gravity", op("planet_data", "mars")["surface gravity (m/s²)"], 3.7)

        # ------------------------------------------------------------- units and dimensions
        check("72 km/h = 20 m/s", op("convert_quantity", 72, "km/h", "m/s")["value"], 20.0)
        check("1 kWh = 3.6 MJ", op("convert_quantity", 1, "kWh", "MJ")["value"], 3.6)
        check("100 °C = 212 °F", op("convert_quantity", 100, "°C", "°F")["value"], 212.0)
        check("-40 °F = -40 °C", op("convert_quantity", -40, "°F", "°C")["value"], -40.0)
        check("0 K in °C", op("convert_quantity", 0, "K", "°C")["value"], -273.15)
        check("g/cm³ to kg/m³", op("convert_quantity", 1, "g/cm^3", "kg/m3")["value"], 1000.0)
        check("superscripts and powers", op("convert_quantity", 5, "W m⁻² K⁻¹", "W/m^2/K")["value"], 5.0)
        check("J/kg K reads as J/(kg K)", op("unit_dimensions", "J/kg K")["dimension"], "L² T⁻² Θ⁻¹")
        check("1 MeV in J", op("convert_quantity", 1, "MeV", "J")["value"], 1.602176634e-13)
        check("kΩ prefix", op("convert_quantity", 1, "kΩ", "ohm")["value"], 1000.0)
        check("newton in base units", op("unit_dimensions", "N")["si_base_units"], "kg m s⁻²")
        check("J/(mol K) is the gas constant's unit", op("unit_dimensions", "J/(mol K)")["quantity"],
              "molar heat capacity or gas constant")
        check("V/m is an electric field", op("unit_dimensions", "V/m")["quantity"], "electric field")
        raises("kg cannot become seconds", op, "convert_quantity", 1, "kg", "s")
        raises("unknown unit", op, "convert_quantity", 1, "florps", "m")
        raises("below absolute zero", op, "convert_quantity", -300, "°C", "K")
        units = {"v": "m/s", "u": "m/s", "a": "m/s^2", "s": "m"}
        check("v² = u² + 2as is consistent", op("check_dimensions", "v**2 = u**2 + 2*a*s", units)["consistent"], True)
        check("v = u + as is not", op("check_dimensions", "v = u + a*s", units)["consistent"], False)
        check("T = 2π√(l/g) is consistent",
              op("check_dimensions", "T = 2*pi*sqrt(l/g)", {"T": "s", "l": "m", "g": "m/s^2"})["consistent"], True)
        check("sin of a length is wrong", op("check_dimensions", "y = sin(x)", {"y": "m", "x": "m"})["consistent"], False)
        pendulum = op("dimensional_analysis", "s", {"l": "m", "g": "m/s^2", "m": "kg"})
        check("Rayleigh: T ∝ √(l/g), no mass", (pendulum["powers"], pendulum["unique"]),
              ({"l": "1/2", "g": "-1/2", "m": "0"}, True))
        drag = op("dimensional_analysis", "N", {"rho": "kg/m^3", "v": "m/s", "d": "m", "mu": "Pa s"})
        check("drag force has one π group (Reynolds number)", (len(drag["dimensionless_groups"]), drag["unique"]), (1, False))

        # ------------------------------------------------------------- primary and middle school
        check("60 kg weighs 96 N on the Moon", op("weight_on_planet", 60, "moon")["weight (N)"], 96.0)
        check("wood floats with 5/6 under", op("float_or_sink", mass=0.5, volume=0.0006)["result"], "floats")
        check("steel sinks", op("float_or_sink", 7800)["result"], "sinks")
        close("shadow at 30° elevation", op("shadow_length", 2, 30)["shadow length (m)"], 2 * math.sqrt(3), 1e-3)
        check("full moon on 13 January 2025", op("moon_phase", "2025-01-13")["phase"], "full moon")
        close("12 hours at the equator at the equinox", op("day_length", 0, "2025-03-20")["daylight (hours)"], 12.1, 0.01)
        close("London midsummer ≈ 16.6 h", op("day_length", 51.5, "2025-06-21")["daylight (hours)"], 16.64, 0.01)
        check("polar night at 80° N in December", op("day_length", 80, "2025-12-21")["daylight (hours)"], 0.0)
        check("density of aluminium", op("density_mass_volume", mass=2.7, volume=0.001)["density (kg/m³)"], 2700.0)
        check("pressure 600 N on 0.02 m²", op("pressure_force_area", force=600, area=0.02)["pressure (Pa)"], 30000.0)
        check("10 m of water ≈ 1 atm extra", op("liquid_pressure", 10)["gauge pressure (Pa)"], 98100.0)
        check("see-saw balances with 40 N", op("moments_balance", [[20, 0.5]], [[None, 0.25]])["value"], 40.0)
        machine = op("simple_machine", load=600, effort=250, load_distance=1, effort_distance=3)
        check("pulley MA, VR, efficiency", (machine["mechanical advantage"], machine["velocity ratio"],
                                            machine["efficiency (%)"]), (2.4, 3.0, 80.0))
        check("work at 60°", op("work_done", 50, 10, 60)["work (J)"], 250.0)
        check("no work at 90°", op("work_done", 50, 10, 90)["work (J)"], 0.0)
        check("power 1200 J in a minute", op("power_work_time", work=1200, time=60)["power (W)"], 20.0)
        close("speed from energy", op("mechanical_energy", 2, 0, 5)["speed at height 0 (m/s)"], math.sqrt(2 * 9.81 * 5))
        check("graph: stopped in the middle", op("distance_time_graph", [[0, 0], [10, 50], [20, 50], [30, 120]])
              ["segments"][1]["motion"], "stopped")
        check("ohm's law", op("ohms_law", voltage=12, current=0.5)["resistance (Ω)"], 24.0)
        check("series and parallel", op("resistor_network", "100 + (220 || 330)")["total resistance (Ω)"], 232.0)
        check("k suffix", op("resistor_network", "(1k || 1k) + 2.2k")["total resistance (Ω)"], 2700.0)
        raises("unclosed bracket", op, "resistor_network", "(1 + 2")
        check("yellow violet red gold = 4.7 kΩ ±5%", (lambda r: (r["resistance (Ω)"], r["tolerance (%)"]))(
            op("resistor_colour_code", ["yellow", "violet", "red", "gold"])), (4700, 5))
        check("2 kW heater, 1.5 h a day, 30 days", op("electricity_cost", 2000, 1.5, 8, days=30)["energy (kWh)"], 90.0)
        check("echo 1.5 s", op("echo_distance", 1.5)["distance (m)"], 257.25)
        check("green light", op("electromagnetic_spectrum", wavelength=500e-9)["colour"], "green")
        check("FM radio is radio", op("electromagnetic_spectrum", frequency=100e6)["band"], "radio waves")

        # ------------------------------------------------------------- high school mechanics
        drop = op("suvat", u=0, a=9.81, s=20)["solutions"][0]
        close("drop 20 m: t = √(2s/g)", drop["t (s)"], math.sqrt(40 / 9.81))
        up = op("suvat", u=20, a=-9.81, s=15)
        check("a ball passes 15 m twice", up["count"], 2)
        check("braking: a = -5", op("suvat", u=10, v=0, t=2)["solutions"][0]["a (m/s²)"], -5.0)
        raises("suvat needs three values", op, "suvat", u=1, v=2)
        throw = op("projectile", 20, 45)
        close("range v²/g at 45°", throw["range (m)"], 400 / 9.81)
        close("max height v²/4g", throw["maximum height (m)"], 400 / (4 * 9.81))
        close("horizontal launch from 20 m", op("projectile", 10, 0, 20)["time of flight (s)"], math.sqrt(40 / 9.81))
        slope = op("inclined_plane", 5, 30, 0.4, 0.3)
        close("block slides with g(sin30 - 0.3 cos30)", slope["acceleration (m/s²)"],
              9.81 * (0.5 - 0.3 * math.cos(math.radians(30))))
        check("block holds at 10° with μ = 0.4", op("inclined_plane", 5, 10, 0.4)["slides"], False)
        close("10 N east + 10 N north", op("resultant_force", [[10, 0], [10, 90]])["resultant (N)"], math.sqrt(200))
        check("F = ma", op("newtons_second_law", mass=1200, acceleration=2.5)["force (N)"], 3000.0)
        close("Atwood 3 kg and 5 kg", op("atwood_machine", 3, 5)["acceleration (m/s²)"], 9.81 / 4)
        close("table pulley with friction", op("table_pulley", 4, 2, 0.2)["acceleration (m/s²)"], (2 - 0.8) * 9.81 / 6)
        check("circular motion", op("circular_motion", 0.5, 2, speed=4)["centripetal force (N)"], 4.0)
        close("banked curve design speed", op("banked_road", 50, 15)["design speed (m/s)"],
              math.sqrt(50 * 9.81 * math.tan(math.radians(15))))
        close("vertical circle √(5gr)", op("vertical_circle", 1.2)["minimum speed at the bottom (m/s)"], math.sqrt(5 * 9.81 * 1.2))
        elastic = op("collision_1d", 2, 3, 1, -1)
        check("elastic collision keeps KE", (elastic["velocity_1 after (m/s)"], elastic["velocity_2 after (m/s)"],
                                             elastic["kinetic energy lost (J)"]), (0.3333333333, 4.333333333, 0.0))
        check("sticky collision", op("collision_1d", 2, 3, 1, -1, 0)["velocity_1 after (m/s)"], 1.666666667)
        check("cars sticking together", op("collision_2d_inelastic", 1000, [20, 0], 1500, [0, 15])["velocity after (m/s)"],
              [8.0, 9.0])
        check("bat on ball: average force", op("impulse_momentum", 0.15, 30, -20, 0.01)["average force (N)"], -750.0)
        check("centre of mass", op("centre_of_mass", [2, 3, 5], [[0, 0], [4, 0], [0, 3]])["centre of mass (m)"], [1.2, 1.5])
        check("solid sphere 2/5 mr²", op("moment_of_inertia", "solid_sphere", 2, 0.1)["moment of inertia (kg m²)"], 0.008)
        close("parallel axis: rod about its end", op("moment_of_inertia", "rod_centre", 1, 2, 1)["moment of inertia (kg m²)"],
              4 / 3)
        close("rolling sphere: a = 5/7 g sin θ", op("rolling_motion", "solid_sphere", 30)["acceleration (m/s²)"],
              5 / 7 * 9.81 * 0.5)
        check("τ = Iα", op("rotational_dynamics", torque=12, inertia=3)["angular_acceleration (rad/s²)"], 4.0)
        check("skater spins up", op("angular_momentum_change", 4, 2, 1.6)["angular velocity after (rad/s)"], 5.0)
        close("Earth-Moon force ≈ 2 × 10²⁰ N", op("gravitational_force", 5.97e24, 7.35e22, 3.84e8)["force (N)"], 1.986e20, 1e-3)
        close("geostationary radius ≈ 42 164 km", op("orbit", period=86164.1)["radius (m)"], 4.2164e7, 1e-3)
        close("ISS orbit ≈ 92 min", op("orbit", altitude=400000)["period (s)"] / 60, 92.4, 2e-3)
        close("Mars: 1.88 years", op("kepler_third_law", semi_major_axis=1.524)["period (years)"], 1.881, 1e-3)
        close("Earth escape ≈ 11.2 km/s", op("escape_velocity", "earth")["escape speed (km/s)"], 11.18, 1e-3)

        # ------------------------------------------------------------- matter, heat, gases
        check("Hooke's law", op("hookes_law", spring_constant=200, extension=0.05)["force (N)"], 10.0)
        check("steel wire stretches 1 cm", op("elastic_deformation", 1000, 1e-6, 2, material="steel")["extension (m)"], 0.01)
        check("80% of an 800 kg/m³ block under water", op("buoyancy", 0.002, density=800)["fraction submerged when floating"], 0.8)
        bern = op("continuity_bernoulli", 0.01, 2, 0.005, pressure_1=200000)
        check("pipe narrows: speed doubles, pressure drops", (bern["speed_2 (m/s)"], bern["pressure_2 (Pa)"]), (4.0, 194000.0))
        close("Torricelli √(2gh)", op("torricelli_efflux", 5)["speed (m/s)"], math.sqrt(2 * 9.81 * 5))
        check("Stokes law valid for a ball bearing in glycerine",
              op("stokes_terminal_velocity", 1e-3, 7800, fluid_density=1260, viscosity=1.41)["stokes law valid"], True)
        close("capillary rise ≈ 5.9 cm in a 0.25 mm tube", op("capillary_rise", 0.25e-3)["height (m)"], 0.05937, 1e-3)
        check("turbulent pipe flow", op("reynolds_number", 1000, 2, 0.05, 1e-3)["flow (in a pipe)"], "turbulent")
        check("heat 2 kg of water 20 → 100 °C", op("heat_energy", 2, 20, 100, "water")["total heat (J)"], 669760.0)
        check("melting 1 kg of ice", op("heat_energy", 1, 0, 0, "water", phase_change="melting")["latent heat (J)"], 334000.0)
        check("mixing hot and cold water", op("calorimetry_mixture", [[0.2, 4186, 80], [0.3, 4186, 20]])["final temperature (°C)"],
              44.0)
        close("ice melts completely", op("calorimetry_mixture", [[0.5, 4186, 30]], ice_mass=0.1)["final temperature (°C)"],
              (0.5 * 4186 * 30 - 0.1 * 334000) / (0.6 * 4186))
        cold = op("calorimetry_mixture", [[0.1, 4186, 10]], ice_mass=0.5, ice_temperature=-10)
        check("cold ice freezes some water, stays at 0 °C", (cold["final temperature (°C)"], cold["water frozen (kg)"] > 0),
              (0.0, True))
        check("steel rail expands 4.8 mm", op("thermal_expansion", 10, 40, material="steel")["change"], 0.0048)
        close("two-layer wall", op("heat_conduction", 2, 20, [[0.1, "brick"], [0.05, "polystyrene"]])["heat flow (W)"],
              20 / (0.1 / (0.6 * 2) + 0.05 / (0.033 * 2)))
        close("cooling to 55 °C takes ln2/k", op("newton_cooling", 90, 20, 0.05, target=55)["time"], math.log(2) / 0.05)
        close("the Sun peaks near 502 nm", op("wien_peak", temperature=5772)["peak wavelength (nm)"], 502.04, 1e-4)
        close("molar volume at STP", op("ideal_gas", moles=1, temperature=273.15, pressure=101325)["volume (m³)"], 0.022413969545)
        check("combined gas law", op("gas_law_change", 100000, 2, 300, volume_2=1, temperature_2=450)["pressure_2"], 300000.0)
        close("O₂ rms speed at 300 K", op("kinetic_theory_speeds", 0.032, 300)["rms speed (m/s)"], 483.57, 1e-4)
        iso = op("thermodynamic_process", "isothermal", 1, 300, 0.01, final_volume=0.02)
        close("isothermal work nRT ln 2", iso["work by gas (J)"], 8.314462618 * 300 * math.log(2))
        adia = op("thermodynamic_process", "adiabatic", 1, 300, 0.01, final_volume=0.02, gamma=5 / 3)
        close("adiabatic T V^(γ-1) constant", adia["final state"]["temperature (K)"], 300 * 0.5 ** (2 / 3))
        check("adiabatic: no heat", adia["heat in (J)"], 0.0)
        check("Carnot 500 K / 300 K", op("carnot_engine", 500, 300, 1000)["efficiency (%)"], 40.0)
        raises("Carnot needs hot > cold", op, "carnot_engine", 300, 500)

        # ------------------------------------------------------------- waves and optics
        check("v = fλ", op("wave_speed", frequency=440, wavelength=0.78)["speed (m/s)"], 343.2)
        close("spring period", op("spring_mass_period", 0.5, 20)["period (s)"], 2 * math.pi * math.sqrt(0.5 / 20))
        pend = op("pendulum_period", 1, amplitude=30)
        close("30° swing is 1.74% slower", pend["difference (%)"], 1.7409, 1e-3)
        dd = op("damped_driven_oscillator", 1, 100, 0.5, 2, 9)
        check("Q = mω₀/b", (dd["natural angular frequency (rad/s)"], dd["quality factor"]), (10.0, 20.0))
        close("guitar string fundamental", op("string_harmonics", 0.65, 70, 0.0006)["fundamental (Hz)"],
              math.sqrt(70 / 0.0006) / 1.3)
        check("closed pipe: odd harmonics", op("pipe_harmonics", 0.5, "closed")["harmonics (Hz)"][:3], [171.5, 514.5, 857.5])
        check("beats 440 and 444", op("beats", 440, 444)["beat frequency (Hz)"], 4)
        close("ambulance approaching", op("doppler_sound", 500, source_speed=30)["heard frequency (Hz)"], 500 * 343 / 313)
        raises("supersonic source", op, "doppler_sound", 500, source_speed=400)
        sound = op("sound_level", intensity=1e-5, distance=1, new_distance=2)
        check("70 dB, 6 dB less at double distance", (sound["level (dB)"], round(sound["level at the new distance (dB)"], 2)),
              (70.0, 63.98))
        concave = op("mirror_equation", 0.3, 0.2)
        check("concave mirror, object beyond F", (concave["image distance (m)"], concave["magnification"]), (0.6, -2.0))
        check("object inside F: virtual", op("mirror_equation", 0.1, 0.2)["image"].startswith("virtual"), True)
        check("convex lens", op("thin_lens", 0.3, 0.1)["image distance (m)"], 0.15)
        check("diverging lens", op("thin_lens", 0.3, -0.1)["image distance (m)"], -0.075)
        check("lensmaker biconvex", op("lensmaker", 1.5, 0.2, -0.2)["focal length (m)"], 0.2)
        check("lenses in contact", op("lens_combination", [0.2, -0.5])["power (dioptres)"], 3.0)
        close("air to glass at 30°", op("snells_law", 1.0, 1.5, 30)["angle of refraction (°)"], math.degrees(math.asin(1 / 3)))
        tir = op("snells_law", 1.5, 1.0, 60)
        check("total internal reflection in glass", (tir["total internal reflection"], round(tir["critical angle (°)"], 2)),
              (True, 41.81))
        close("prism n = 1.5 at 60°", op("prism_deviation", 60, refractive_index=1.5)["minimum deviation (°)"], 37.1808, 1e-5)
        check("telescope magnification", op("optical_instrument", "telescope", 1.0, 0.05)["magnifying power"], 20.0)
        check("double slit fringe spacing", op("double_slit", 600e-9, 0.2e-3, 1.5)["fringe spacing (m)"], 0.0045)
        check("grating orders", op("diffraction_grating", 589e-9, lines_per_mm=600)["highest order"], 2)
        check("Malus: 60° passes a quarter", op("malus_law", 100, 60)["transmitted intensity"], 25.0)
        close("Brewster for glass", op("brewster_angle", 1.5)["Brewster angle (°)"], 56.3099, 1e-5)
        check("soap film colour", 532.0 in op("thin_film", 1.33, 500e-9)["strongly reflected visible wavelengths (nm)"], True)

        # ------------------------------------------------------------- electricity and magnetism
        circuit = op("circuit_solver", [[1, 0, 100], [1, 2, 200], [2, 0, 300]], sources=[[1, 0, 10]])
        check("divider node voltages", circuit["node voltages (V)"], {"0": 0.0, "1": 10.0, "2": 6.0})
        close("battery current = 0.1 + 0.02 A", circuit["source currents (A)"][0]["current out of + (A)"], 0.12)
        mixed = op("circuit_solver", [[1, 2, 2], [2, 0, 4]], sources=[[1, 0, 12]], current_sources=[[0, 2, 1]])
        close("superposition with a current source", mixed["node voltages (V)"]["2"], 28 / 3)
        raises("a floating circuit", op, "circuit_solver", [[1, 2, 5], [3, 4, 5]], sources=[[1, 0, 1]])
        check("Wheatstone bridge balances", op("wheatstone_bridge", 100, 200, 50, 100)["balanced"], True)
        cell = op("internal_resistance", 12, 0.5, 5.5)
        check("cell with internal resistance", (cell["current (A)"], cell["terminal voltage (V)"],
                                                cell["maximum power possible (W)"]), (2.0, 11.0, 72.0))
        close("copper wire resistance", op("resistivity_wire", 2, 0.5e-3, material="copper")["resistance (Ω)"],
              1.68e-8 * 2 / (math.pi * 0.25e-3 ** 2))
        close("Coulomb force", op("coulomb_force", 2e-6, -3e-6, 0.05)["force (N)"], 21.570, 1e-4)
        dipole = op("electric_field_potential", [[1e-9, [0, 0]], [-1e-9, [0.1, 0]]], [0.05, 0])
        check("midpoint of a dipole: V = 0", dipole["potential (V)"], 0.0)
        close("parallel plates", op("capacitor", area=0.01, separation=1e-3)["capacitance (F)"], 8.8541878188e-11)
        check("capacitors in series", op("capacitor_network", [2e-6, 3e-6], "series")["total capacitance (F)"], 1.2e-6)
        close("RC charging to 63%", op("rc_circuit", 1000, 100e-6, 9, 0.1)["% of final"], 63.212, 1e-4)
        beam = op("magnetic_force_charge", 1.602e-19, [2e5, 0, 0], [0, 0, 0.5], mass=9.109e-31)
        close("electron in a field: r = mv/qB", beam["radius (m)"], 9.109e-31 * 2e5 / (1.602e-19 * 0.5))
        close("long wire field", op("magnetic_field", "wire", 10, distance=0.05)["field (T)"], 4e-5, 1e-9)
        close("solenoid field", op("magnetic_field", "solenoid", 2, turns=500, length=0.25)["field (T)"], 5.0265e-3, 1e-4)
        check("Faraday EMF", op("faraday_induction", turns=200, flux_change=0.03, time=0.1)["EMF (V)"], 60.0)
        step = op("transformer", 500, 50, 230, primary_current=0.2)
        check("step-down transformer", (step["secondary voltage (V)"], step["secondary current (A)"]), (23.0, 2.0))
        close("RLC resonance", op("ac_circuit", 230, 50, 100, 0.5, 20e-6)["resonant frequency (Hz)"],
              1 / (2 * math.pi * math.sqrt(0.5 * 20e-6)))

        # ------------------------------------------------------------- modern physics and electronics
        close("green photon ≈ 2.48 eV", op("photon_energy", wavelength=500e-9)["energy (eV)"], 2.4797, 1e-4)
        check("red light frees no electrons from sodium", op("photoelectric_effect", 700e-9, metal="sodium")["electrons emitted"],
              False)
        close("violet light on sodium", op("photoelectric_effect", 400e-9, metal="sodium")["stopping potential (V)"], 0.7396, 1e-3)
        close("electron through 100 V ≈ 0.123 nm", op("de_broglie_wavelength", particle="electron", voltage=100)["wavelength (m)"],
              1.2264e-10, 1e-3)
        close("Bohr radius", op("bohr_atom", 1)["radius (m)"], 5.29177210544e-11)
        close("H-alpha 656.5 nm (vacuum)", op("hydrogen_transition", 3, 2)["wavelength (nm)"], 656.47, 1e-4)
        check("Lyman alpha is ultraviolet", op("hydrogen_transition", 2, 1)["series"], "Lyman (ultraviolet)")
        close("Cu K-alpha ≈ 8 keV (Moseley)", op("xray_tube", 30000, target_z=29)["K-alpha energy (keV)"], 8.0, 0.01)
        check("two half-lives of carbon-14", op("radioactive_decay", half_life=5730, time=11460, amount=100)["remaining"], 25.0)
        check("radiocarbon dating", op("radioactive_decay", half_life=5730, remaining=25, amount=100)["time"], 11460.0)
        close("1 g of radium ≈ 1 curie", op("radioactive_decay", half_life=1600 * 3.156e7, time=0, amount=1,
                                            molar_mass=226)["activity (Bq)"], 3.66e10, 0.01)
        close("Fe-56: 8.79 MeV per nucleon", op("nuclear_binding_energy", "Fe-56")["binding energy per nucleon (MeV)"], 8.790, 1e-3)
        close("He-4: 28.3 MeV", op("nuclear_binding_energy", "He4")["binding energy (MeV)"], 28.296, 1e-4)
        fission = op("nuclear_reaction_energy", ["U-235", "n"], ["Ba-141", "Kr-92", "3 n"])
        check("U-235 fission releases ≈ 173 MeV", (round(fission["Q (MeV)"]), fission["A balances"], fission["Z balances"]),
              (173, True, True))
        close("D-T fusion 17.59 MeV", op("nuclear_reaction_energy", ["H-2", "H-3"], ["He-4", "n"])["Q (MeV)"], 17.589, 1e-4)
        rel = op("special_relativity", 0.8, mass=1, proper_time=1, proper_length=1)
        check("γ at 0.8c", (rel["gamma"], rel["contracted length (m)"]), (1.666666667, 0.6))
        check("muon facts", op("particle_info", "muon")["mass (MeV/c²)"], 105.6583755)
        check("beta decay is allowed", op("conservation_check", "n -> p + e- + antinu_e")["allowed"], True)
        check("beta decay without the antineutrino is not", op("conservation_check", "n -> p + e-")["allowed"], False)
        check("a free proton cannot decay to a neutron", op("conservation_check", "p -> n + e+ + nu_e")["allowed"], False)
        check("pion production conserves everything", op("conservation_check", "p + p -> p + p + pi0")["allowed"], True)
        check("NAND truth table", op("logic_gate", "nand")["truth table"], [[0, 0, 1], [0, 1, 1], [1, 0, 1], [1, 1, 0]])
        check("XOR of 1, 1", op("logic_gate", "xor", [1, 1])["output"], 0)
        close("thermal voltage at 300 K", op("diode_current", 0.65)["thermal voltage (V)"], 0.025852, 1e-4)
        check("transistor gain", op("transistor_amplifier", 100, 20e-6, 2000, 1000)["voltage gain"], -200.0)
        check("AM sidebands", op("amplitude_modulation", 10, 5, 1e6, 5e3)["sidebands (Hz)"], [995000.0, 1005000.0])
        close("Proxima Centauri 4.24 ly", op("parallax_distance", 0.7687)["distance (light years)"], 4.243, 1e-3)
        close("the Sun's luminosity from R and T", op("stellar_luminosity", 1, 5772)["luminosity (solar)"], 1.0, 1e-4)
        close("Hubble time ≈ 14.5 Gyr", op("hubble_law", redshift=0.05)["Hubble time (billion years)"], 14.507, 1e-3)
        check("lab result", op("measurement_summary", [9.78, 9.82, 9.81, 9.79, 9.85])["result"], "9.810 ± 0.012")
        close("percentage error", op("percent_error", 9.72, 9.81)["percentage error"], 0.9174311927)
        check("perfect line", op("weighted_linear_fit", [1, 2, 3, 4], [2, 4, 6, 8])["gradient"], 2.0)
        sweep = op("parameter_sweep", "projectile", "angle", [15, 30, 45, 60, 75], {"speed": 20}, "range (m)")
        check("sweep finds 45° best", sweep["best"]["value"], 45)
        check("sweep keeps the order", [r["value"] for r in sweep["rows"]], [15, 30, 45, 60, 75])
        bad = op("parameter_sweep", "projectile", "angle", [45, 200], {"speed": 20}, "range (m)")
        check("a bad value is reported, not fatal", "error" in bad["rows"][1], True)
        raises("sweep of an unknown operation", op, "parameter_sweep", "warp_drive", "x", [1])

        # ------------------------------------------------------------- university: classical
        pend_eq = op("equations_of_motion", "m*l**2*theta_dot**2/2 + m*g*l*cos(theta)", ["theta"])
        check("pendulum from its Lagrangian", pend_eq["accelerations"], {"theta_ddot": "-g*sin(theta)/l"})
        ham = op("hamiltonian_from_lagrangian", "m*x_dot**2/2 - k*x**2/2", ["x"])
        check("Hamilton's equations of an oscillator", ham["hamilton's equations"], ["x_dot = p_x/m", "p_x_dot = -k*x"])
        check("{x, p} = 1", op("poisson_bracket", "x", "p_x", ["x"], ["p_x"])["bracket"], "1")
        check("L_z is conserved for a free particle",
              op("poisson_bracket", "x*p_y - y*p_x", "p_x**2+p_y**2", ["x", "y"], ["p_x", "p_y"])["zero"], True)
        modes = op("normal_modes", [[1, 0], [0, 1]], [[2, -1], [-1, 2]])
        check("two coupled masses: ω = 1 and √3", (modes["angular frequencies (rad/s)"], modes["mode shapes"]),
              ([1.0, 1.732050808], [[1.0, 1.0], [1.0, -1.0]]))
        orbit_shape = op("central_force_orbit", 1, 1, -0.25, 1)
        check("Kepler ellipse e = 1/√2, a = 2", (orbit_shape["shape"], orbit_shape["semi-major axis"]), ("ellipse", 2.0))
        check("E = -mk²/2L² is a circle", op("central_force_orbit", 1, 1, -0.5, 1)["shape"], "circle")
        check("positive energy escapes", op("central_force_orbit", 1, 1, 0.5, 1)["shape"], "hyperbola")
        check("inertia tensor of three unit masses", op("inertia_tensor", [1, 1, 1], [[1, 0, 0], [0, 1, 0], [0, 0, 1]])
              ["principal moments (kg m²)"], [2.0, 2.0, 2.0])
        check("relativistic velocity addition", op("velocity_addition", 0.6, 0.7)["result (fraction of c)"], 0.9154929577)
        close("Lorentz transform x'", op("lorentz_transform", 1e-6, 100, 0.6)["x' (m)"], 1.25 * (100 - 0.6 * 299792458e-6))
        check("antiproton threshold 6 m_p", op("threshold_energy", 938.272, 938.272, 4 * 938.272)["threshold kinetic energy (MeV)"],
              5629.632)
        check("E = -∇V", op("field_from_potential", "x**2 - y**2")["field"], ["-2*x", "2*y", "0"])
        check("Coulomb potential obeys Laplace away from 0",
              op("field_from_potential", "1/sqrt(x**2+y**2+z**2)")["laplacian"], "0")
        close("sunlight E₀ ≈ 1013 V/m", op("em_wave", intensity=1361)["E amplitude (V/m)"], 1012.65, 1e-4)
        close("WR-90 TE10 cut-off 6.56 GHz", op("waveguide_modes", 0.02286, 0.01016)["modes"][0]["cut-off (Hz)"], 6.5571e9, 1e-4)
        close("copper skin depth at 50 Hz ≈ 9.2 mm", op("skin_depth", 1.68e-8, 50)["skin depth (m)"], 9.2255e-3, 1e-4)
        check("image in a plane", op("image_charge", "plane", 1e-9, 0.1)["image charge (C)"], -1e-9)
        check("fibre is multimode at V = 4", op("fibre_optics", 1.48, 1.46, 4.1e-6, 1.55e-6)["single mode"], False)
        close("Sun's Schwarzschild radius ≈ 2.95 km", op("schwarzschild_radius", solar_masses=1)["Schwarzschild radius (m)"],
              2953.25, 1e-4)
        check("CMB temperature at z = 1100", op("cosmology_basics", redshift=1100)["temperature of the CMB then (K)"], 3000.7755)
        drag = op("projectile_with_drag", 50, None, 0.145, 0.35, 0.0042)
        check("with drag the best angle is below 45°", drag["best angle (°)"] < 45, True)
        no_drag = op("projectile_with_drag", 20, 45, 1, 0, 0.01)
        close("without drag the simulation matches the formula", no_drag["range (m)"], 400 / 9.81, 1e-3)
        sim = op("orbit_simulation", [6.771e6, 0], [0, 7672.4], 5546, steps=20000)
        check("Verlet keeps energy to 1e-9", sim["relative energy drift"] < 1e-9, True)

        # ------------------------------------------------------------- university: quantum and the many
        close("electron in a 1 nm box: 0.376 eV", op("particle_in_box", 1e-9)["levels"][0]["energy (eV)"], 0.37603, 1e-4)
        check("3-D box: second level threefold", op("particle_in_box", 1e-9, levels=2, dimensions=3)["levels"][1]["degeneracy"], 3)
        check("hydrogen n = 3", (op("hydrogen_levels", 3)["degeneracy (with spin)"], op("hydrogen_levels", 3)["subshells"]),
              (18, ["3s", "3p", "3d"]))
        gauss = op("wavefunction_statistics", "exp(-x**2/2)", "-inf", "inf")
        check("Gaussian is a minimum-uncertainty state", round(gauss["delta x × delta p"], 6), 0.5)
        box_state = op("wavefunction_statistics", "sin(pi*x)", 0, 1)
        close("box ground state ⟨p²⟩ = π²", box_state["<p^2>"], math.pi ** 2, 1e-6)
        sho = op("schrodinger_1d", "x**2/2", -8, 8)
        check("numerical oscillator levels", [round(e, 3) for e in sho["energies"][:3]], [0.5, 1.5, 2.5])
        check("node counts 0, 1, 2", sho["nodes"][:3], [0, 1, 2])
        well = op("finite_square_well", 10, 1)
        check("finite well: ground state below the infinite-well value", well["bound states"][0]["energy above the bottom (eV)"]
              < 0.3760, True)
        check("finite well alternates even, odd", [s["parity"] for s in well["bound states"]][:2], ["even", "odd"])
        close("tunnelling through 0.5 nm", op("barrier_tunnelling", 5, 10, 0.5)["transmission"], 4.2353e-5, 1e-3)
        check("spin up measured along x", op("spin_half_measurement", [1, 0], "x")["probability +ħ/2"], 0.5)
        check("(|↑⟩ + i|↓⟩)/√2 is +y", op("spin_half_measurement", ["1/sqrt(2)", "I/sqrt(2)"], "y")["probability +ħ/2"], 1.0)
        check("triplet M = 0 coefficient", op("clebsch_gordan", "1/2", "1/2", "1/2", "-1/2", 1, 0)["coefficient"], "sqrt(2)/2")
        check("1 ⊗ 1 gives J = 2, 1, 0", op("clebsch_gordan", 1, 1, 1, -1)["allowed J"], ["2", "1", "0"])
        check("perturbation 0.1x in a box shifts by 0.05",
              op("first_order_perturbation", "sqrt(2)*sin(pi*x)", "0.1*x", 0, 1)["first-order energy shift"], 0.05)
        two = op("partition_function", [0, 0.01], 300, [1, 3])
        close("partition-function probabilities add to 1", sum(two["probabilities"]), 1.0)
        close("copper Fermi energy 7.03 eV", op("fermi_gas", metal="copper")["Fermi energy (eV)"], 7.0328, 1e-4)
        close("43.8% of sunlight is visible", op("planck_radiation", 5772, band=[380e-9, 750e-9])["fraction in band"], 0.4377, 1e-3)
        close("Debye → Dulong-Petit when hot", op("heat_capacity_models", 3000, 343)["Debye / 3R"], 0.99935, 1e-4)
        close("all speeds: probability 1", op("maxwell_speed_probability", 0.028, 300, 0, 1e5)["probability"], 1.0)
        check("Landé g of 2P3/2 is 4/3", op("zeeman_effect", 1, "1/2", "3/2", 1.0)["Lande g"], 1.333333333)
        close("2s½ fine-structure shift", op("hydrogen_fine_structure", 2, "1/2")["fine-structure shift (eV)"], -5.6603e-5, 1e-4)
        close("CO rotational constant 1.93 cm⁻¹", op("rotational_spectrum", [12, 16], 1.128e-10)["B (cm⁻¹)"], 1.9321, 1e-4)
        close("CO vibration 2170 cm⁻¹", op("vibrational_levels", 1902, [12, 16])["fundamental (cm⁻¹)"], 2169.7, 1e-4)
        close("Cu (111) at 2θ = 43.3°", op("bragg_diffraction", 1.5406e-10, lattice_constant=3.615e-10, miller=[1, 1, 1])["2θ (°)"],
              43.317, 1e-4)
        close("copper density from its lattice", op("crystal_lattice", "fcc", 3.615e-10, 63.546)["density (kg/m³)"], 8934.5, 1e-4)
        check("reciprocal of a unit cube", op("reciprocal_lattice", [1, 0, 0], [0, 1, 0], [0, 0, 1])["b1"], [6.283185307, 0.0, 0.0])
        check("tight-binding band width 4t", op("tight_binding_1d", 1.0, 3e-10)["band width (eV)"], 4.0)
        doped = op("semiconductor_carriers", 1.12, 300, donors=1e22)
        check("donors make silicon n-type", (doped["type"], doped["electrons (1/m³)"]), ("n-type", 1e22))
        check("Hall effect sees electrons", op("hall_effect", 0.1, 1.0, 1e-4, -7.4e-8)["carriers"], "electrons (negative)")
        close("liquid drop for Fe-56 ≈ 8.85 MeV/A", op("semi_empirical_mass", 26, 56)["per nucleon (MeV)"], 8.846, 1e-3)
        check("Bateman chain", op("decay_chain", [1, 0.5], [100, 0], 2)["amounts"], [25.0, 18.75])
        close("cyclotron frequency qB/2πm", op("cyclotron", 1.5, 0.5)["frequency (Hz)"], 22.868e6, 1e-4)

        # ------------------------------------------------------------- master's
        mixed = op("density_matrix", matrix=[[0.5, 0], [0, 0.5]])
        check("maximally mixed qubit: purity ½, 1 bit", (mixed["purity"], mixed["entropy (bits)"]), (0.5, 1.0))
        check("|+⟩ points along x on the Bloch sphere", op("density_matrix", state=["1/sqrt(2)", "1/sqrt(2)"])["Bloch vector"],
              [1.0, 0.0, 0.0])
        check("coherent light is Poissonian", op("coherent_state", 2)["variance"], 4.0)
        close("alpha on gold at 60° (Rutherford)", op("rutherford_scattering", 2, 79, 5, 60)["cross section (barn/sr)"], 20.705, 1e-4)
        close("π⁺ → μ⁺ν momentum 29.79 MeV/c", op("two_body_decay", 139.57039, 105.6583755, 0)["momentum (MeV/c)"], 29.792, 1e-4)
        check("QED coupling grows with energy", op("qed_running_coupling", 91.1876)["1/alpha(Q) (leptons)"] < 137, True)
        close("α_s(10 GeV) ≈ 0.17 (one loop)", op("qcd_running_coupling", 10)["alpha_s(Q)"], 0.1731, 1e-3)
        close("σ(ee → μμ) at 10 GeV ≈ 0.87 nb", op("ee_to_mumu_cross_section", 10)["cross section (nb)"], 0.8685, 1e-3)
        mand = op("mandelstam_variables", [[10, 0, 0, 10], [10, 0, 0, -10], [10, 10, 0, 0], [10, -10, 0, 0]])
        check("s + t + u = Σm²", (mand["s"], mand["t"], mand["u"], mand["sum"]), (400.0, -200.0, -200.0, 0.0))
        ew = op("electroweak_masses")
        check("W and Z masses from the Higgs mechanism", (round(ew["M_W (GeV)"], 1), round(ew["M_Z (GeV)"], 1)), (80.4, 91.2))
        close("GPS clocks gain 38.5 μs a day", op("clock_rates_in_orbit", 2.656e7)["net (μs/day)"], 38.5, 2e-3)
        close("1.75″ at the Sun's edge", op("light_deflection", solar_masses=1, impact_parameter=6.957e8)["deflection (arcseconds)"],
              1.751, 1e-3)
        close("Mercury: 43″ per century", op("perihelion_precession", 5.7909e10, 0.2056, 87.969)["per century (arcseconds)"], 42.98, 1e-3)
        gw = op("gravitational_wave_binary", 36, 29, 35, distance_mpc=410)
        check("GW150914: chirp mass 28, strain ~1e-21", (round(gw["chirp mass (solar masses)"]), 1e-22 < gw["strain amplitude"] < 1e-20),
              (28, True))
        cosmo = op("cosmological_distances", 1.0)
        check("ΛCDM: age 13.8 Gyr, flat", (round(cosmo["age of the universe (Gyr)"], 1), cosmo["curvature"]), (13.8, "flat"))
        close("luminosity distance to z = 1", cosmo["luminosity distance (Mpc)"], 6802, 2e-3)
        check("Schwarzschild ISCO 6 GM/c², 5.7% efficient", round(op("kerr_black_hole", 10, 0)["disc efficiency"], 4), 0.0572)
        check("near-maximal spin: about 32%", round(op("kerr_black_hole", 10, 0.998)["disc efficiency"], 2), 0.32)
        check("mean field: ordered below zJ", op("ising_mean_field", 1, 4, 3)["ordered"], True)
        check("mean field: disordered above", op("ising_mean_field", 1, 4, 5)["magnetisation"], 0.0)
        close("Onsager T_c", op("ising_2d_exact", 2.0)["critical temperature"], 2 / math.log(1 + math.sqrt(2)))
        for model in ("2d ising", "3d ising", "mean field"):
            law = op("critical_exponents", model)
            close(f"Rushbrooke law for {model}", law["Rushbrooke"][0], law["Rushbrooke"][1], 2e-3)
        check("1-D Ising flows to zero coupling", op("rg_ising_1d", 1.0, 8)["flow"][-1] < 1e-6, True)
        close("BCS: Δ(0) = 1.764 kT_c (niobium 1.41 meV)", op("bcs_gap", 9.25)["gap at 0 K (meV)"], 1.4061, 1e-4)
        check("quantum Hall plateau ν = 2", op("quantum_hall", 10, electron_density=4.836e15)["nearest plateau"], 2)
        close("R_K / 2", op("quantum_hall", 10, filling=2)["Hall resistance on the plateau (Ω)"], 25812.80745 / 2, 1e-8)
        check("SSH: w > v is topological with 2 edge states", (lambda r: (r["phase"], r["edge states"]))(op("ssh_chain", 0.5, 1.0)),
              ("topological", 2))
        check("SSH: w < v is trivial", op("ssh_chain", 1.0, 0.5)["edge states"], 0)
        close("a π-pulse flips the atom", op("rabi_oscillation", 1.0, 0.0, math.pi)["excited probability"], 1.0)
        cool = op("laser_cooling_limits", 6.0666e6, 780.24e-9, 87)
        check("Rb-87 Doppler 146 μK, recoil 362 nK", (round(cool["Doppler limit (K)"] * 1e6), round(cool["recoil temperature (K)"] * 1e9)),
              (146, 362))
        bell = op("quantum_circuit", 2, ["H 0", "CNOT 0 1"])
        check("H then CNOT makes a Bell state", bell["probabilities"], {"00": 0.5, "11": 0.5})
        check("GHZ state", op("quantum_circuit", 3, ["H 0", "CNOT 0 1", "CNOT 1 2"])["probabilities"], {"000": 0.5, "111": 0.5})
        check("RY(π/3) gives 3/4 and 1/4", op("quantum_circuit", 1, ["RY 0 pi/3"])["probabilities"], {"0": 0.75, "1": 0.25})
        check("SWAP moves the excitation", op("quantum_circuit", 2, ["X 1", "SWAP 0 1"])["probabilities"], {"10": 1.0})
        check("shots add up", sum(op("quantum_circuit", 2, ["H 0", "CNOT 0 1"], 500, 3)["counts"].values()), 500)
        raises("unknown gate", op, "quantum_circuit", 1, ["FOO 0"])
        raises("qubit out of range", op, "quantum_circuit", 2, ["CNOT 0 2"])
        check("a Bell pair carries 1 bit of entanglement",
              op("entanglement_entropy", ["1/sqrt(2)", 0, 0, "1/sqrt(2)"], [0])["entropy (bits)"], 1.0)
        check("a product state carries none", op("entanglement_entropy", [1, 0, 0, 0], [0])["entangled"], False)
        chsh = op("chsh_inequality")
        check("CHSH reaches Tsirelson's 2√2", (round(chsh["S"], 6), chsh["violates Bell inequality"]), (round(2 * math.sqrt(2), 6), True))
        grover = op("grover_search", 4, 11)
        check("Grover finds item 11 of 16 in 3 steps", (grover["iterations"], grover["most likely"]), (3, "1011"))
        check("success above 96%", grover["success probability"] > 0.96, True)
        check("fidelity of |0⟩ and |+⟩", op("state_fidelity", [1, 0], ["1/sqrt(2)", "1/sqrt(2)"])["fidelity"], 0.5)
        close("3-bit repetition code: 3p² - 2p³", op("repetition_code", 0.01, 3)["logical error probability"], 3e-4 - 2e-6)
        close("Eddington luminosity ≈ 3.3 × 10⁴ L☉", op("eddington_luminosity", 1)["in solar luminosities"], 32839, 1e-3)
        check("the Sun lives 10 Gyr", op("main_sequence_star", 1)["lifetime (Gyr)"], 10.0)
        close("Milky Way mass inside the Sun's orbit ≈ 9 × 10¹⁰ M☉",
              op("rotation_curve_mass", 220, 8.2)["enclosed mass (solar masses)"], 9.23e10, 2e-3)
        eddington = op("lane_emden", 3)
        check("Lane-Emden n = 3: ξ₁ = 6.897, ρc/ρ̄ = 54.18", (round(eddington["surface xi1"], 3), round(eddington["central / mean density"], 1)),
              (6.897, 54.2))
        close("Lane-Emden n = 1: ξ₁ = π", op("lane_emden", 1)["surface xi1"], math.pi, 1e-5)
        check("fusion plasma is a plasma", op("plasma_parameters", 1e20, 10000, 5)["plasma parameter"] > 1e6, True)
        check("Lawson: 4.5 × 10²¹ ignites", op("lawson_criterion", 1e20, 15, 3)["ignites"], True)
        close("Z lifetime ħ/Γ", op("breit_wigner", 91.1876, 91.1876, 2.4955)["lifetime (s)"], 2.6376e-25, 1e-4)
        check("¹⁷O (9 neutrons): 5/2⁺", (lambda r: (r["spin"], r["parity"]))(op("nuclear_shell_model", 9)), ("5/2", "+"))
        check("²⁰⁹Bi (83 protons): 9/2⁻", (lambda r: (r["spin"], r["parity"]))(op("nuclear_shell_model", 83)), ("9/2", "-"))
        check("magic numbers", [n for n in range(1, 127) if op("nuclear_shell_model", n)["magic"]], [2, 8, 20, 28, 50, 82, 126])
        close("lead-208 radius 7.1 fm", op("nuclear_size", 208, 82)["radius (fm)"], 7.110, 1e-3)
        wild = op("double_pendulum_chaos", 120, 0, 20)
        check("a big double-pendulum swing is chaotic", (wild["chaotic"], wild["energy drift"] < 1e-6), (True, True))
        check("a gentle swing is not", op("double_pendulum_chaos", 5, 0, 20)["chaotic"], False)
        spin = op("spin_matrices", "3/2")
        check("spin-3/2: [Jx, Jy] = iJz, J² = 15/4", (spin["commutator holds"], spin["Casimir"]), (True, 3.75))
        close("half-value layer ln2/μ", op("photon_attenuation", 0.2, 5)["half-value layer (cm)"], math.log(2) / 0.2)
        check("no S waves in a liquid", "note" in op("seismic_wave_speeds", 2.2e9, 0, 1000), True)
        check("MOSFET in saturation", op("mosfet_current", 2.0, 0.7, 1.5, 2e-3)["region"], "saturation")
        check("a 2.5 nm CdSe dot glows green-yellow", 520 < op("quantum_dot_energy", 2.5e-9, 1.74, 0.13, 0.45, 10.6)
              ["emission wavelength (nm)"] < 580, True)

        # ------------------------------------------------------------- PhD research demos
        check("couplings meet with supersymmetry", op("gauge_coupling_unification", 1e16, True)["smallest spread"] < 0.2, True)
        check("…and miss without it", op("gauge_coupling_unification", 1e16)["smallest spread"] > 2, True)
        check("T2K sits at an oscillation maximum", op("neutrino_oscillation", 295, 0.6)["oscillation probability"] > 0.99, True)
        check("7.7 million Higgs bosons in Run 2", op("collider_events", 55, 140)["events produced"], 7700000)
        close("xenon recoil at 220 km/s ≈ 27 keV", op("dark_matter_recoil", 100, 131, 220)["maximum recoil energy (keV)"], 26.66, 1e-3)
        check("1.7 × 10¹¹ kg black hole lasts ~ the age of the universe",
              10e9 < op("hawking_evaporation", 1.7e11)["lifetime (years)"] < 16e9, True)
        infl = op("slow_roll_inflation", 60)
        check("Planck rules out φ², allows Starobinsky", (infl["quadratic"]["allowed"], infl["Starobinsky"]["allowed"]), (False, True))
        earth = op("exoplanet_transit", 1, 1, 365.25, planet_mass_earth=1)
        check("an Earth transit: 84 ppm, 13 h, 9 cm/s", (round(earth["transit depth (ppm)"]), round(earth["transit duration (hours)"]),
                                                       round(earth["radial-velocity amplitude (m/s)"], 2)), (84, 13, 0.09))
        small = op("ising_monte_carlo", 16, [1.5, 3.5], 200, 1)
        check("Ising: ordered when cold, disordered when hot",
              (small["results"][0]["magnetisation"] > 0.9, small["results"][1]["magnetisation"] < 0.3), (True, True))
        check("same seed, same result", op("ising_monte_carlo", 16, [2.0], 100, 5), op("ising_monte_carlo", 16, [2.0], 100, 5))
        big = op("ising_monte_carlo", 128, [1.8, 2.27, 3.2], 1800, 2)
        check("a big Ising run uses the process pool", big["processes"] >= 1, True)
        check("specific heat peaks at T_c", big["peak specific heat at"], 2.27)
        hub = op("hubbard_dimer", 1.0, 8.0)
        close("Hubbard dimer ground state (U - √(U² + 16t²))/2", hub["ground-state energy"], (8 - math.sqrt(64 + 16)) / 2)
        check("Kitaev chain has two Majorana modes when |μ| < 2t", op("kitaev_chain", 0.5, 1.0, 1.0)["Majorana zero modes"], 2)
        check("…and none outside", op("kitaev_chain", 3.0, 1.0, 1.0)["Majorana zero modes"], 0)
        check("optical clock reaches 1e-17", op("atomic_clock_stability", 429228004229873, 1, 10000, 1)["fractional instability"] < 1e-16,
              True)
        check("surface code at p = 0.1%: d = 23 for 1e-12", op("surface_code_logical_error", 0.001, 7)["distance for 1e-12"], 23)
        check("BB84 fails above 11% errors", (op("bb84_key_rate", 0.03)["secure"], op("bb84_key_rate", 0.12)["secure"]), (True, False))
        sync = op("kuramoto_sync", 4.0, 300, seed=1)
        close("Kuramoto r ≈ √(1 - Kc/K)", sync["order parameter"], sync["theory (large N)"], 0.05)
        check("below K_c no synchrony", op("kuramoto_sync", 1.0, 300, seed=1)["synchronised"], False)
        check("low noise: a flock", op("vicsek_flocking", 0.5, 200, steps=150, seed=1)["phase"], "flocking")
        check("high noise: disorder", op("vicsek_flocking", 5.5, 200, steps=150, seed=1)["phase"], "disordered")
        close("Kolmogorov length (ν³/ε)^¼", op("kolmogorov_scales", 1e-3, 1e-6, 0.1)["Kolmogorov length (m)"], (1e-18 / 1e-3) ** 0.25)
        check("soliton peak c/2", op("kdv_soliton", 2.0, 1.0, 0.5)["height u(x, t)"], 1.0)
        close("ITER safety factor ≈ 2.2", op("tokamak_parameters", 6.2, 2.0, 5.3, 15, 1.0e20)["safety factor q"], 2.217, 1e-3)
        check("λ-DNA at 1 pN is 85% stretched", round(op("worm_like_chain", 16e-6, 50e-9, force=1e-12)["relative extension"], 2), 0.85)
        climate = op("climate_energy_balance", co2_ppm=560)
        check("Earth 288 K, 255 K without greenhouse", (round(climate["temperature (K)"]), round(climate["no-greenhouse temperature (K)"])),
              (288, 255))
        close("doubling CO₂: 3.7 W/m²", climate["forcing (W/m²)"], 5.35 * math.log(2))
        close("magnitude 7 ≈ 2 × 10¹⁵ J", op("earthquake_energy", 7.0)["energy (J)"], 10 ** 15.3)
        check("Shockley-Queisser ≈ 30% near 1.3 eV", 0.29 < op("shockley_queisser", 1.34)["efficiency"] < 0.32, True)

        # ------------------------------------------------------------- bad input gives clear errors
        raises("negative mass", op, "weight_on_planet", -3)
        raises("a date that does not exist", op, "moon_phase", "2025-02-30")
        raises("unknown planet", op, "planet_data", "vulcan")
        raises("too many unknowns", op, "ohms_law", voltage=12)
        raises("speed of light", op, "special_relativity", 1.2e9)
        raises("unknown particle", op, "particle_info", "tachyon")
        raises("unbalanced arrow", op, "conservation_check", "n p e")
        raises("unknown nuclide", op, "nuclear_binding_energy", "Xx-999")
        raises("bad Lagrangian", op, "equations_of_motion", "__import__('os')", ["x"])
        raises("Clebsch-Gordan m out of range", op, "clebsch_gordan", "1/2", "3/2", "1/2", "1/2", 1, 1)

        # ------------------------------------------------------------- the registry
        physics = {name: e for name, e in _core.REGISTRY.items() if e["subject"] == "physics"}
        check("about 270 physics calculators", len(physics) >= 260, True)
        check("each has a docstring with Inputs and Returns",
              [n for n, e in physics.items() if "Inputs:" not in (e["function"].__doc__ or "")
               or "Returns:" not in (e["function"].__doc__ or "")], [])
        check("summaries are whole sentences", [n for n, e in physics.items() if not e["summary"].rstrip(".?!")
                                                or len(e["summary"]) < 15], [])
        check("every level maps to a roadmap stage", {n for n, e in physics.items() if e["level"] not in LEVEL_TO_STAGE}, set())
        groups = {g["name"] for s in roadmap.subject("physics")["stages"] for g in s["groups"]}
        check("every topic is a roadmap group name", sorted({e["topic"] for e in physics.values()} - groups), [])
        stages = {LEVEL_TO_STAGE[e["level"]] for e in physics.values()}
        check("all six stages have calculators", stages, {"primary", "middle", "high", "university", "masters", "phd"})
        by_stage = {(s["stage"], g["name"]) for s in roadmap.subject("physics")["stages"] for g in s["groups"]}
        check("each topic is a group of the calculator's own stage",
              [n for n, e in physics.items() if (LEVEL_TO_STAGE[e["level"]], e["topic"]) not in by_stage], [])
        check("catalogue search by subject", "ohms_law" in [o["name"] for o in
                                                         catalog.find_operations("ohm resistance", subject="physics")[:3]], True)
        check("search finds the photoelectric effect", catalog.find_operations("photoelectric", subject="physics")[0]["name"],
              "photoelectric_effect")
        check("maths stays separate", "ohms_law" in {o["name"] for o in catalog.list_operations()}, False)
        check("the roadmap counts physics calculators", len(roadmap.calculators("physics", "university")) > 40, True)
    except Exception as error:                        # an unexpected crash counts as a failure
        import traceback
        traceback.print_exc()
        fails += 1
        print(f"FAIL unexpected error: {type(error).__name__}: {error}")
    print(f"FAILURES: {fails}")
    return fails


if __name__ == "__main__":
    sys.exit(1 if main() else 0)
