"""
toolbox/physics/waves_optics.py

Oscillations, waves, sound and light (the "Light", "Sound", "Oscillations and waves" and "Optics" groups of the
study roadmap, middle and high school).

Waves:    wave_speed, simple_harmonic_motion, spring_mass_period, pendulum_period, damped_driven_oscillator,
          string_harmonics, pipe_harmonics, speed_of_sound, beats, doppler_sound, sound_level, echo_distance
Optics:   mirror_equation, thin_lens, lensmaker, lens_combination, snells_law, apparent_depth,
          prism_deviation, optical_instrument, double_slit, single_slit, diffraction_grating, thin_film,
          malus_law, brewster_angle, resolving_power, electromagnetic_spectrum

Sign convention for mirrors and lenses: the "real is positive" convention used in most school books -
distances to real objects and real images are positive, virtual images negative; a concave mirror and a
converging (convex) lens have a positive focal length. All results are in SI units; angles in degrees.
"""

import math

from ..errors import ToolboxError
from ._base import integer, number, physics_operation, pick, positive, solve_missing, tidy
from .constants import value

G_EARTH = 9.81


# ---------------------------------------------------------------------------- waves and oscillations

@physics_operation("middle", "Sound", 'wave_speed(frequency=440, wavelength=0.78)')
def wave_speed(speed=None, frequency=None, wavelength=None):
    """
    The wave equation v = f λ; give any two and get the third (and the period 1/f).

    Inputs:
        speed (float | None):      m/s.
        frequency (float | None):  Hz.
        wavelength (float | None): m.

    Returns:
        dict: {"solved_for", "speed (m/s)", "frequency (Hz)", "wavelength (m)", "period (s)"}.
    """
    result = solve_missing({"speed": speed, "frequency": frequency, "wavelength": wavelength},
                           lambda s: s["speed"] - s["frequency"] * s["wavelength"],
                           {"speed": "m/s", "frequency": "Hz", "wavelength": "m"})
    result["period (s)"] = tidy(1 / result["frequency (Hz)"])
    return result


@physics_operation("high", "Oscillations and waves", 'simple_harmonic_motion(0.1, frequency=2, time=0.1)')
def simple_harmonic_motion(amplitude, frequency=None, angular_frequency=None, period=None, time=0.0, phase=0.0,
                           mass=None):
    """
    Simple harmonic motion x = A cos(ω t + φ): displacement, velocity and acceleration at a time, the maximum
    speed A ω and acceleration A ω², and (with the mass) the energy ½ m ω² A².

    Inputs:
        amplitude (float):                 m.
        frequency / angular_frequency / period (float | None): Give one (Hz, rad/s or s).
        time (float):                      s (default 0).
        phase (float):                     Starting phase φ in degrees (default 0: starts at +A).
        mass (float | None):               kg, for the energies.

    Returns:
        dict: {"displacement (m)", "velocity (m/s)", "acceleration (m/s²)", "maximum speed (m/s)",
        "maximum acceleration (m/s²)", "period (s)", "total energy (J)", "kinetic energy (J)",
        "potential energy (J)"}.
    """
    a = positive(amplitude, "amplitude")
    if sum(x is not None for x in (frequency, angular_frequency, period)) != 1:
        raise ToolboxError("Give exactly one of frequency, angular_frequency or period.")
    if frequency is not None:
        w = 2 * math.pi * positive(frequency, "frequency")
    elif period is not None:
        w = 2 * math.pi / positive(period, "period")
    else:
        w = positive(angular_frequency, "angular_frequency")
    t, phi = number(time, "time"), math.radians(number(phase, "phase"))
    x = a * math.cos(w * t + phi)
    v = -a * w * math.sin(w * t + phi)
    result = {"displacement (m)": x, "velocity (m/s)": v, "acceleration (m/s²)": -w * w * x,
              "maximum speed (m/s)": a * w, "maximum acceleration (m/s²)": a * w * w, "period (s)": 2 * math.pi / w}
    if mass is not None:
        m = positive(mass, "mass")
        result.update({"total energy (J)": 0.5 * m * w * w * a * a, "kinetic energy (J)": 0.5 * m * v * v,
                       "potential energy (J)": 0.5 * m * w * w * x * x})
    return tidy({k: (0.0 if isinstance(v_, float) and abs(v_) < 1e-12 * max(1.0, a * w * w) else v_)
                 for k, v_ in result.items()})


@physics_operation("high", "Oscillations and waves", 'spring_mass_period(0.5, 20)')
def spring_mass_period(mass, spring_constant):
    """
    A mass on a spring oscillates with period T = 2π √(m / k), whatever the amplitude.

    Inputs:
        mass (float):            kg.
        spring_constant (float): N/m.

    Returns:
        dict: {"period (s)", "frequency (Hz)", "angular frequency (rad/s)"}.
    """
    w = math.sqrt(positive(spring_constant, "spring_constant") / positive(mass, "mass"))
    return tidy({"period (s)": 2 * math.pi / w, "frequency (Hz)": w / (2 * math.pi), "angular frequency (rad/s)": w})


@physics_operation("high", "Oscillations and waves", 'pendulum_period(1, amplitude=30)')
def pendulum_period(length, g=G_EARTH, amplitude=None):
    """
    A simple pendulum: T = 2π √(L / g) for small swings; with the amplitude, the exact period
    T = 4 √(L/g) K(sin(θ₀/2)) using the complete elliptic integral K.

    Inputs:
        length (float):            m.
        g (float):                 m/s² (default 9.81).
        amplitude (float | None):  Largest angle, degrees (below 180).

    Returns:
        dict: {"small-angle period (s)", "exact period (s)", "difference (%)", "frequency (Hz)"}.
    """
    l_, gg = positive(length, "length"), positive(g, "g")
    small = 2 * math.pi * math.sqrt(l_ / gg)
    result = {"small-angle period (s)": small, "frequency (Hz)": 1 / small}
    if amplitude is not None:
        theta = number(amplitude, "amplitude")
        if not 0 < theta < 180:
            raise ToolboxError("'amplitude' must be between 0 and 180 degrees.")
        from scipy.special import ellipk
        k = math.sin(math.radians(theta) / 2)
        exact = 4 * math.sqrt(l_ / gg) * float(ellipk(k * k))
        result.update({"exact period (s)": exact, "difference (%)": (exact / small - 1) * 100,
                       "frequency (Hz)": 1 / exact})
    return tidy(result)


@physics_operation("high", "Oscillations and waves", 'damped_driven_oscillator(1, 100, 0.5, 2, 9)')
def damped_driven_oscillator(mass, spring_constant, damping, force_amplitude, driving_frequency):
    """
    A damped spring driven by F₀ cos(ω t): steady amplitude F₀ / √((k - m ω²)² + (b ω)²), phase lag, the natural
    frequency, the quality factor Q = m ω₀ / b and the resonance peak - the physics of resonance.

    Inputs:
        mass (float):              kg.
        spring_constant (float):   N/m.
        damping (float):           b in N s/m (force = -b v).
        force_amplitude (float):   F₀ in N.
        driving_frequency (float): ω in rad/s.

    Returns:
        dict: {"amplitude (m)", "phase lag (°)", "natural angular frequency (rad/s)", "quality factor",
        "damping", "resonance angular frequency (rad/s)", "amplitude at resonance (m)"}.
    """
    m, k = positive(mass, "mass"), positive(spring_constant, "spring_constant")
    b, f0 = positive(damping, "damping", allow_zero=True), positive(force_amplitude, "force_amplitude")
    w = positive(driving_frequency, "driving_frequency")
    w0 = math.sqrt(k / m)
    denominator = math.hypot(k - m * w * w, b * w)
    amplitude = math.inf if denominator == 0 else f0 / denominator
    lag = math.degrees(math.atan2(b * w, k - m * w * w))
    zeta = b / (2 * math.sqrt(k * m))
    kind = "undamped" if b == 0 else ("underdamped" if zeta < 1 else ("critically damped" if zeta == 1 else "overdamped"))
    result = {"amplitude (m)": amplitude, "phase lag (°)": lag, "natural angular frequency (rad/s)": w0,
              "quality factor": math.inf if b == 0 else m * w0 / b, "damping": kind}
    if zeta < 1 / math.sqrt(2):
        w_r = w0 * math.sqrt(1 - 2 * zeta * zeta)
        result["resonance angular frequency (rad/s)"] = w_r
        result["amplitude at resonance (m)"] = math.inf if b == 0 else f0 / math.hypot(k - m * w_r ** 2, b * w_r)
    return tidy(result)


@physics_operation("high", "Oscillations and waves", 'string_harmonics(0.65, tension=70, linear_density=0.0006)')
def string_harmonics(length, tension, linear_density, harmonics=5):
    """
    Standing waves on a string fixed at both ends (guitar, sitar, violin): wave speed √(T/μ), harmonics
    fₙ = n v / 2L.

    Inputs:
        length (float):          Vibrating length, m.
        tension (float):         N.
        linear_density (float):  Mass per length, kg/m.
        harmonics (int):         How many harmonics to list (1-20).

    Returns:
        dict: {"wave speed (m/s)", "fundamental (Hz)", "harmonics (Hz)"}.
    """
    l_ = positive(length, "length")
    v = math.sqrt(positive(tension, "tension") / positive(linear_density, "linear_density"))
    n = integer(harmonics, "harmonics", minimum=1, maximum=20)
    return tidy({"wave speed (m/s)": v, "fundamental (Hz)": v / (2 * l_),
                 "harmonics (Hz)": [k * v / (2 * l_) for k in range(1, n + 1)]})


@physics_operation("high", "Oscillations and waves", 'pipe_harmonics(0.5, "closed")')
def pipe_harmonics(length, ends="open", speed=343.0, harmonics=5, end_correction=0.0):
    """
    Standing sound waves in a pipe: open at both ends fₙ = n v / 2L (all harmonics); closed at one end
    fₙ = n v / 4L (odd harmonics only).

    Inputs:
        length (float):         m.
        ends (str):             "open" (both ends) or "closed" (one end).
        speed (float):          Speed of sound, m/s (default 343, air at 20 °C).
        harmonics (int):        How many to list (1-20).
        end_correction (float): Added length per open end, m (about 0.6 × radius; default 0).

    Returns:
        dict: {"fundamental (Hz)", "harmonics (Hz)", "which harmonics"}.
    """
    kind = pick(("open", "closed"), ends, "ends")
    v, n = positive(speed, "speed"), integer(harmonics, "harmonics", minimum=1, maximum=20)
    e = positive(end_correction, "end_correction", allow_zero=True)
    if kind == "open":
        effective = positive(length, "length") + 2 * e
        freqs = [k * v / (2 * effective) for k in range(1, n + 1)]
        which = "all harmonics"
    else:
        effective = positive(length, "length") + e
        freqs = [(2 * k - 1) * v / (4 * effective) for k in range(1, n + 1)]
        which = "odd harmonics only (1st, 3rd, 5th, ...)"
    return tidy({"fundamental (Hz)": freqs[0], "harmonics (Hz)": freqs, "which harmonics": which})


@physics_operation("high", "Oscillations and waves", 'speed_of_sound(25)')
def speed_of_sound(temperature=20.0, gamma=1.4, molar_mass=0.028964):
    """
    Speed of sound in a gas v = √(γ R T / M) - in air about 331 + 0.6 × (°C) m/s.

    Inputs:
        temperature (float): °C (default 20).
        gamma (float):       Cp/Cv (default air, 1.4).
        molar_mass (float):  kg/mol (default dry air, 0.028964).

    Returns:
        dict: {"speed (m/s)", "rule of thumb (m/s)"}.
    """
    t = number(temperature, "temperature") + 273.15
    if t <= 0:
        raise ToolboxError("The temperature is below absolute zero.")
    v = math.sqrt(positive(gamma, "gamma") * value("R") * t / positive(molar_mass, "molar_mass"))
    return tidy({"speed (m/s)": v, "rule of thumb (m/s)": 331.3 + 0.606 * (t - 273.15)})


@physics_operation("high", "Oscillations and waves", 'beats(440, 444)')
def beats(frequency_1, frequency_2):
    """
    Two notes close in pitch give beats: the loudness rises and falls |f₁ - f₂| times a second.

    Inputs:
        frequency_1, frequency_2 (float): Hz.

    Returns:
        dict: {"beat frequency (Hz)", "beat period (s)", "heard pitch (Hz)"}.
    """
    f1, f2 = positive(frequency_1, "frequency_1"), positive(frequency_2, "frequency_2")
    beat = abs(f1 - f2)
    return tidy({"beat frequency (Hz)": beat, "beat period (s)": math.inf if beat == 0 else 1 / beat,
                 "heard pitch (Hz)": (f1 + f2) / 2})


@physics_operation("high", "Oscillations and waves", 'doppler_sound(500, source_speed=30, approaching=True)')
def doppler_sound(frequency, source_speed=0.0, observer_speed=0.0, approaching=True, speed=343.0):
    """
    The Doppler effect for sound: f' = f (v + v_o) / (v - v_s) when source and observer approach each other
    (signs flip when they move apart). Speeds are along the line joining them.

    Inputs:
        frequency (float):       The emitted frequency, Hz.
        source_speed (float):    m/s (≥ 0).
        observer_speed (float):  m/s (≥ 0).
        approaching (bool):      True if they move towards each other, False if apart.
        speed (float):           Speed of sound, m/s (default 343).

    Returns:
        dict: {"heard frequency (Hz)", "change (Hz)", "wavelength in front of the source (m)"}.
    """
    f, v = positive(frequency, "frequency"), positive(speed, "speed")
    vs = positive(source_speed, "source_speed", allow_zero=True)
    vo = positive(observer_speed, "observer_speed", allow_zero=True)
    sign = 1 if approaching else -1
    if sign == 1 and vs >= v:
        raise ToolboxError("A source at or above the speed of sound makes a shock wave (sonic boom), not a Doppler shift.")
    heard = f * (v + sign * vo) / (v - sign * vs)
    return tidy({"heard frequency (Hz)": max(heard, 0.0), "change (Hz)": heard - f,
                 "wavelength in front of the source (m)": (v - sign * vs) / f})


@physics_operation("high", "Oscillations and waves", 'sound_level(intensity=1e-5)')
def sound_level(intensity=None, decibels=None, distance=None, new_distance=None, sources=1):
    """
    Loudness in decibels, β = 10 log₁₀(I / I₀) with I₀ = 10⁻¹² W/m² (threshold of hearing). Optionally the level
    at another distance (inverse-square law: -6 dB per doubling) and for several equal sources (+10 log₁₀ n).

    Inputs:
        intensity (float | None): W/m² (or give decibels).
        decibels (float | None):  dB.
        distance (float | None):  m where that level is measured.
        new_distance (float | None): m where you want the level.
        sources (int):            Number of equal sources (default 1).

    Returns:
        dict: {"intensity (W/m²)", "level (dB)", "level at the new distance (dB)", "description"}.
    """
    if (intensity is None) == (decibels is None):
        raise ToolboxError("Give the intensity or the level in decibels (one of them).")
    i0 = 1e-12
    i = positive(intensity, "intensity") if intensity is not None else i0 * 10 ** (number(decibels, "decibels") / 10)
    i *= integer(sources, "sources", minimum=1, maximum=1_000_000)
    level = 10 * math.log10(i / i0)
    result = {"intensity (W/m²)": i, "level (dB)": level}
    if distance is not None and new_distance is not None:
        ratio = positive(distance, "distance") / positive(new_distance, "new_distance")
        result["level at the new distance (dB)"] = level + 20 * math.log10(ratio)
    labels = [(0, "threshold of hearing"), (30, "a whisper"), (60, "normal talk"), (85, "busy traffic - hearing "
              "damage with long exposure"), (110, "a rock concert"), (130, "threshold of pain")]
    result["description"] = [name for limit, name in labels if level >= limit][-1] if level >= 0 else "inaudible"
    return tidy(result)


@physics_operation("middle", "Sound", 'echo_distance(1.5)')
def echo_distance(time, speed=343.0):
    """
    Distance to a wall (or the sea bed for sonar) from an echo: the sound goes there and back, so
    d = v t / 2.

    Inputs:
        time (float):  Seconds until the echo is heard.
        speed (float): Speed of sound, m/s (default 343 in air; about 1500 in sea water).

    Returns:
        dict: {"distance (m)"}.
    """
    return tidy({"distance (m)": positive(speed, "speed") * positive(time, "time") / 2})


# ---------------------------------------------------------------------------- geometric optics

def _image(object_distance, focal_length, mirror):
    """
    Solve 1/u + 1/v = 1/f (real-is-positive) and describe the image.

    Inputs:
        object_distance (float): u, m (> 0 for a real object).
        focal_length (float):    f, m (+ concave mirror / converging lens).
        mirror (bool):           True for a mirror (real images in front), False for a lens (behind).

    Returns:
        dict: The image distance, magnification and description.
    """
    u, f = positive(object_distance, "object_distance"), number(focal_length, "focal_length")
    if f == 0:
        raise ToolboxError("'focal_length' must not be zero.")
    if math.isclose(u, f, rel_tol=1e-12):
        return {"image distance (m)": "∞", "magnification": "∞",
                "image": "at infinity (the object is at the focal point)"}
    v = 1 / (1 / f - 1 / u)
    m = -v / u
    real = v > 0
    where = ("in front of the mirror" if mirror else "on the other side of the lens") if real else \
        ("behind the mirror" if mirror else "on the same side as the object")
    nature = f"{'real' if real else 'virtual'}, {'inverted' if m < 0 else 'upright'}, " \
             f"{'magnified' if abs(m) > 1 + 1e-12 else ('same size' if abs(abs(m) - 1) <= 1e-12 else 'diminished')}"
    return tidy({"image distance (m)": v, "magnification": m, "image": f"{nature}, {where}",
                 "power (dioptres)": 1 / f})


@physics_operation("high", "Optics", 'mirror_equation(0.3, 0.2)')
def mirror_equation(object_distance, focal_length):
    """
    Image in a curved mirror: 1/u + 1/v = 1/f with real distances positive (concave mirror f > 0, convex
    mirror f < 0); f = R / 2.

    Inputs:
        object_distance (float): m from the mirror.
        focal_length (float):    m (+ concave, - convex).

    Returns:
        dict: {"image distance (m)", "magnification", "image"} - a negative distance means behind the mirror.
    """
    return _image(object_distance, focal_length, mirror=True)


@physics_operation("high", "Optics", 'thin_lens(0.3, 0.1)')
def thin_lens(object_distance, focal_length):
    """
    Image formed by a thin lens: 1/u + 1/v = 1/f with real distances positive (converging lens f > 0,
    diverging f < 0) and the lens power 1/f in dioptres.

    Inputs:
        object_distance (float): m from the lens.
        focal_length (float):    m (+ convex / converging, - concave / diverging).

    Returns:
        dict: {"image distance (m)", "magnification", "image", "power (dioptres)"}.
    """
    return _image(object_distance, focal_length, mirror=False)


@physics_operation("high", "Optics", 'lensmaker(1.5, 0.2, -0.2)')
def lensmaker(refractive_index, radius_1, radius_2, surrounding_index=1.0):
    """
    The lensmaker's equation 1/f = (n/n₀ - 1)(1/R₁ - 1/R₂) (R positive when the centre of curvature is on the
    far side; a biconvex lens has R₁ > 0, R₂ < 0). Use a very large R for a flat face.

    Inputs:
        refractive_index (float):  n of the glass.
        radius_1, radius_2 (float): m.
        surrounding_index (float): n₀ (1 for air, 1.33 for water).

    Returns:
        dict: {"focal length (m)", "power (dioptres)", "type"}.
    """
    n, n0 = positive(refractive_index, "refractive_index"), positive(surrounding_index, "surrounding_index")
    r1, r2 = number(radius_1, "radius_1"), number(radius_2, "radius_2")
    if r1 == 0 or r2 == 0:
        raise ToolboxError("A radius cannot be zero (use a very large number for a flat face).")
    power = (n / n0 - 1) * (1 / r1 - 1 / r2)
    if power == 0:
        return {"focal length (m)": "∞", "power (dioptres)": 0.0, "type": "no focusing"}
    return tidy({"focal length (m)": 1 / power, "power (dioptres)": power,
                 "type": "converging" if power > 0 else "diverging"})


@physics_operation("high", "Optics", 'lens_combination([0.2, -0.5])')
def lens_combination(focal_lengths, separation=0.0):
    """
    Thin lenses together: powers add, P = P₁ + P₂ + ...; for two lenses a distance d apart,
    1/f = 1/f₁ + 1/f₂ - d/(f₁ f₂).

    Inputs:
        focal_lengths (list[float]): m (+ converging, - diverging).
        separation (float):          m between two lenses (default 0 - in contact).

    Returns:
        dict: {"power (dioptres)", "focal length (m)"}.
    """
    if not isinstance(focal_lengths, (list, tuple)) or not focal_lengths:
        raise ToolboxError("'focal_lengths' must be a list of focal lengths.")
    fs = [number(f, f"focal_lengths[{i}]") for i, f in enumerate(focal_lengths)]
    if any(f == 0 for f in fs):
        raise ToolboxError("A focal length cannot be zero.")
    d = positive(separation, "separation", allow_zero=True)
    if d and len(fs) != 2:
        raise ToolboxError("A separation works for exactly two lenses.")
    power = sum(1 / f for f in fs) - (d / (fs[0] * fs[1]) if d else 0)
    return tidy({"power (dioptres)": power, "focal length (m)": "∞" if power == 0 else 1 / power})


@physics_operation("high", "Optics", 'snells_law(1.0, 1.5, 30)')
def snells_law(n1, n2, angle):
    """
    Refraction at a boundary, Snell's law n₁ sin θ₁ = n₂ sin θ₂, with the critical angle and total internal
    reflection when light goes into a less dense medium.

    Inputs:
        n1 (float):    Refractive index of the first medium (air 1.00, water 1.33, glass 1.5, diamond 2.42).
        n2 (float):    Refractive index of the second medium.
        angle (float): Angle of incidence from the normal, degrees (0-90).

    Returns:
        dict: {"angle of refraction (°)", "critical angle (°)", "total internal reflection", "bends"}.
    """
    a, b = positive(n1, "n1"), positive(n2, "n2")
    theta = number(angle, "angle")
    if not 0 <= theta <= 90:
        raise ToolboxError("'angle' must be between 0 and 90 degrees.")
    critical = math.degrees(math.asin(b / a)) if b < a else None
    s = a * math.sin(math.radians(theta)) / b
    if s > 1:
        return tidy({"angle of refraction (°)": None, "critical angle (°)": critical,
                     "total internal reflection": True, "bends": "all the light is reflected back"})
    out = math.degrees(math.asin(s))
    bends = "no bending (along the normal)" if theta == 0 or a == b else \
        ("towards the normal" if b > a else "away from the normal")
    return tidy({"angle of refraction (°)": out, "critical angle (°)": critical, "total internal reflection": False,
                 "bends": bends})


@physics_operation("high", "Optics", 'apparent_depth(2, 1.33)')
def apparent_depth(real_depth, refractive_index):
    """
    A pool looks shallower than it is: apparent depth = real depth / n (looking straight down).

    Inputs:
        real_depth (float):       m.
        refractive_index (float): n of the liquid (water 1.33).

    Returns:
        dict: {"apparent depth (m)", "raised by (m)"}.
    """
    d, n = positive(real_depth, "real_depth"), positive(refractive_index, "refractive_index")
    return tidy({"apparent depth (m)": d / n, "raised by (m)": d - d / n})


@physics_operation("high", "Optics", 'prism_deviation(60, refractive_index=1.5)')
def prism_deviation(apex_angle, refractive_index=None, minimum_deviation=None):
    """
    A prism at minimum deviation: n = sin((A + δ_m)/2) / sin(A/2). Give n for δ_m, or δ_m for n.

    Inputs:
        apex_angle (float):                 A, degrees.
        refractive_index (float | None):    n.
        minimum_deviation (float | None):   δ_m, degrees.

    Returns:
        dict: {"refractive index", "minimum deviation (°)", "angle of incidence at minimum deviation (°)"}.
    """
    a = number(apex_angle, "apex_angle")
    if not 0 < a < 180:
        raise ToolboxError("'apex_angle' must be between 0 and 180 degrees.")
    if (refractive_index is None) == (minimum_deviation is None):
        raise ToolboxError("Give the refractive index or the minimum deviation (one of them).")
    half = math.radians(a / 2)
    if refractive_index is not None:
        n = positive(refractive_index, "refractive_index")
        s = n * math.sin(half)
        if s > 1:
            raise ToolboxError("No ray gets through: the light is totally internally reflected inside this prism.")
        delta = 2 * math.degrees(math.asin(s)) - a
    else:
        delta = positive(minimum_deviation, "minimum_deviation")
        n = math.sin(math.radians((a + delta) / 2)) / math.sin(half)
    return tidy({"refractive index": n, "minimum deviation (°)": delta,
                 "angle of incidence at minimum deviation (°)": (a + delta) / 2})


@physics_operation("high", "Optics", 'optical_instrument("telescope", 1.0, 0.05)')
def optical_instrument(instrument, objective_focal_length, eyepiece_focal_length, tube_length=None,
                       near_point=0.25):
    """
    Magnifying power of an astronomical telescope (normal adjustment, M = f_o / f_e, length f_o + f_e) or a
    compound microscope (M ≈ (L / f_o)(D / f_e), with tube length L and near point D = 25 cm).

    Inputs:
        instrument (str):               "telescope" or "microscope".
        objective_focal_length (float): m.
        eyepiece_focal_length (float):  m.
        tube_length (float | None):     m (microscope; default 0.16).
        near_point (float):             m (default 0.25).

    Returns:
        dict: {"magnifying power", "length (m)"}.
    """
    kind = pick(("telescope", "microscope"), instrument, "instrument")
    fo, fe = positive(objective_focal_length, "objective_focal_length"), positive(eyepiece_focal_length,
                                                                                  "eyepiece_focal_length")
    if kind == "telescope":
        return tidy({"magnifying power": fo / fe, "length (m)": fo + fe})
    length = 0.16 if tube_length is None else positive(tube_length, "tube_length")
    return tidy({"magnifying power": (length / fo) * (positive(near_point, "near_point") / fe), "length (m)": length})


# ---------------------------------------------------------------------------- wave optics

@physics_operation("high", "Optics", 'double_slit(600e-9, 0.2e-3, 1.5)')
def double_slit(wavelength, slit_separation, screen_distance, order=1):
    """
    Young's double slit: bright fringes at d sin θ = m λ, spacing Δy = λ D / d on a distant screen.

    Inputs:
        wavelength (float):      m.
        slit_separation (float): d, m.
        screen_distance (float): D, m.
        order (int):             m for the angle and position (default 1).

    Returns:
        dict: {"fringe spacing (m)", "angle of order m (°)", "position of order m (m)", "orders visible"}.
    """
    lam, d, big_d = positive(wavelength, "wavelength"), positive(slit_separation, "slit_separation"), \
        positive(screen_distance, "screen_distance")
    m = integer(order, "order", minimum=0, maximum=100_000)
    s = m * lam / d
    if s > 1:
        raise ToolboxError(f"Order {m} does not exist for these slits (the highest is {int(d / lam)}).")
    theta = math.asin(s)
    return tidy({"fringe spacing (m)": lam * big_d / d, "angle of order m (°)": math.degrees(theta),
                 "position of order m (m)": big_d * math.tan(theta), "orders visible": int(d / lam)})


@physics_operation("high", "Optics", 'single_slit(500e-9, 0.1e-3, 2)')
def single_slit(wavelength, slit_width, screen_distance):
    """
    Diffraction at a single slit: dark fringes at a sin θ = m λ, so the central bright band is 2 λ D / a wide.

    Inputs:
        wavelength (float):      m.
        slit_width (float):      a, m.
        screen_distance (float): D, m.

    Returns:
        dict: {"first minimum angle (°)", "central maximum width (m)"}.
    """
    lam, a, big_d = positive(wavelength, "wavelength"), positive(slit_width, "slit_width"), \
        positive(screen_distance, "screen_distance")
    if lam > a:
        return tidy({"first minimum angle (°)": None, "central maximum width (m)": None,
                     "note": "the slit is narrower than the wavelength: the light spreads into the whole half-space"})
    theta = math.asin(lam / a)
    return tidy({"first minimum angle (°)": math.degrees(theta), "central maximum width (m)": 2 * big_d * math.tan(theta)})


@physics_operation("high", "Optics", 'diffraction_grating(589e-9, lines_per_mm=600)')
def diffraction_grating(wavelength, lines_per_mm=None, spacing=None):
    """
    A diffraction grating: d sin θ = n λ for each order n; d = 1 / (lines per metre).

    Inputs:
        wavelength (float):           m.
        lines_per_mm (float | None):  Lines per millimetre (or give spacing).
        spacing (float | None):       d, m.

    Returns:
        dict: {"line spacing (m)", "orders": [{"order", "angle (°)"}], "highest order"}.
    """
    lam = positive(wavelength, "wavelength")
    if (lines_per_mm is None) == (spacing is None):
        raise ToolboxError("Give lines_per_mm or spacing (one of them).")
    d = 1e-3 / positive(lines_per_mm, "lines_per_mm") if lines_per_mm is not None else positive(spacing, "spacing")
    top = int(d / lam)
    orders = [{"order": n, "angle (°)": math.degrees(math.asin(n * lam / d))} for n in range(0, min(top, 50) + 1)]
    return tidy({"line spacing (m)": d, "orders": orders, "highest order": top})


@physics_operation("high", "Optics", 'thin_film(1.33, 500e-9)')
def thin_film(film_index, thickness, below_index=1.0, above_index=1.0, angle=0.0):
    """
    Colours of a soap film or oil slick: the wavelengths reflected strongly (constructive interference) by a thin
    film, allowing for the half-wave phase change on reflection from a denser medium.

    Inputs:
        film_index (float):   n of the film.
        thickness (float):    m.
        below_index (float):  n below the film (default air, 1.0; glass 1.5).
        above_index (float):  n above (default air).
        angle (float):        Angle of refraction inside the film, degrees (default 0, looking straight down).

    Returns:
        dict: {"strongly reflected visible wavelengths (nm)", "weakly reflected visible wavelengths (nm)",
        "phase flips"}.
    """
    n, t = positive(film_index, "film_index"), positive(thickness, "thickness")
    n_below, n_above = positive(below_index, "below_index"), positive(above_index, "above_index")
    path = 2 * n * t * math.cos(math.radians(number(angle, "angle")))
    flips = (n > n_above) + (n_below > n)
    half_shift = flips % 2 == 1
    bright, dark = [], []
    for m in range(0, 200):
        lam_bright = path / (m + 0.5) if half_shift else (path / m if m else None)
        lam_dark = path / m if half_shift and m else (path / (m + 0.5) if not half_shift else None)
        for lam, bucket in ((lam_bright, bright), (lam_dark, dark)):
            if lam and 380e-9 <= lam <= 750e-9:
                bucket.append(lam * 1e9)
    return tidy({"strongly reflected visible wavelengths (nm)": sorted(bright),
                 "weakly reflected visible wavelengths (nm)": sorted(dark), "phase flips": int(flips)})


@physics_operation("high", "Optics", 'malus_law(100, 60)')
def malus_law(intensity, angle, unpolarised=False):
    """
    Light through a polariser: I = I₀ cos² θ (Malus's law); unpolarised light loses half its intensity at the
    first polariser.

    Inputs:
        intensity (float):   I₀, W/m² (or any unit).
        angle (float):       Between the light's polarisation (or the first polariser) and the analyser, degrees.
        unpolarised (bool):  True if the light starts unpolarised and goes through two polarisers.

    Returns:
        dict: {"transmitted intensity", "fraction"}.
    """
    i0 = positive(intensity, "intensity", allow_zero=True)
    fraction = math.cos(math.radians(number(angle, "angle"))) ** 2 * (0.5 if unpolarised else 1.0)
    fraction = 0.0 if fraction < 1e-15 else fraction
    return tidy({"transmitted intensity": i0 * fraction, "fraction": fraction})


@physics_operation("high", "Optics", 'brewster_angle(1.5)')
def brewster_angle(n2, n1=1.0):
    """
    Brewster's angle tan θ_B = n₂ / n₁: light reflected at this angle is completely polarised (and the reflected
    and refracted rays are at right angles).

    Inputs:
        n2 (float): Refractive index of the reflecting medium.
        n1 (float): Refractive index of the medium the light comes from (default 1).

    Returns:
        dict: {"Brewster angle (°)", "refraction angle (°)"}.
    """
    theta = math.degrees(math.atan(positive(n2, "n2") / positive(n1, "n1")))
    return tidy({"Brewster angle (°)": theta, "refraction angle (°)": 90 - theta})


@physics_operation("high", "Optics", 'resolving_power(550e-9, 0.1)')
def resolving_power(wavelength, aperture, distance=None):
    """
    Rayleigh's criterion for a circular aperture: the smallest angle resolved θ = 1.22 λ / D - why big
    telescopes see finer detail.

    Inputs:
        wavelength (float):       m.
        aperture (float):         Diameter D, m.
        distance (float | None):  m to the object, for the smallest separation resolved there.

    Returns:
        dict: {"smallest angle (rad)", "smallest angle (arcseconds)", "smallest separation (m)"}.
    """
    theta = 1.22 * positive(wavelength, "wavelength") / positive(aperture, "aperture")
    result = {"smallest angle (rad)": theta, "smallest angle (arcseconds)": math.degrees(theta) * 3600}
    if distance is not None:
        result["smallest separation (m)"] = theta * positive(distance, "distance")
    return tidy(result)


SPECTRUM = [(1e-11, "gamma rays"), (1e-8, "X-rays"), (380e-9, "ultraviolet"), (750e-9, "visible light"),
            (1e-3, "infrared"), (1.0, "microwaves"), (math.inf, "radio waves")]
COLOURS = [(450e-9, "violet"), (485e-9, "blue"), (500e-9, "cyan"), (565e-9, "green"), (590e-9, "yellow"),
           (625e-9, "orange"), (750e-9, "red")]


@physics_operation("middle", "Light", 'electromagnetic_spectrum(wavelength=500e-9)')
def electromagnetic_spectrum(wavelength=None, frequency=None, energy_ev=None):
    """
    Where a wave sits in the electromagnetic spectrum, from one of its wavelength, frequency or photon energy
    (c = f λ, E = h f), and its colour if visible.

    Inputs:
        wavelength (float | None): m.
        frequency (float | None):  Hz.
        energy_ev (float | None):  Photon energy, eV.

    Returns:
        dict: {"wavelength (m)", "frequency (Hz)", "photon energy (J)", "photon energy (eV)", "band", "colour"}.
    """
    c, h, e = value("c"), value("h"), value("e")
    if sum(x is not None for x in (wavelength, frequency, energy_ev)) != 1:
        raise ToolboxError("Give exactly one of wavelength, frequency or energy_ev.")
    if wavelength is not None:
        lam = positive(wavelength, "wavelength")
    elif frequency is not None:
        lam = c / positive(frequency, "frequency")
    else:
        lam = h * c / (positive(energy_ev, "energy_ev") * e)
    band = next(name for limit, name in SPECTRUM if lam < limit)
    colour = next((name for limit, name in COLOURS if lam < limit), None) if band == "visible light" else None
    return tidy({"wavelength (m)": lam, "frequency (Hz)": c / lam, "photon energy (J)": h * c / lam,
                 "photon energy (eV)": h * c / lam / e, "band": band, "colour": colour})
