"""
toolbox/chemistry/research.py

Small, honest demonstrations of PhD research areas in chemistry (the study roadmap's stage 6). They compute real
things with the formulas used in research papers, but they are windows into the fields, not research tools. Each
group name below is a roadmap group:

Synthesis:                          flow_reactor
Catalysis:                          energetic_span
Inorganic and organometallic:       metal_metal_bond
Theory and computation:             cbs_extrapolation
Physical and spectroscopic:         pulse_time_bandwidth
Supramolecular and nano:            host_guest_binding
Chemical biology and medicine:      radiotracer_decay
Energy:                             electrochemical_energy_conversion
Materials and polymers:             living_polymerisation
Surfaces and interfaces:            bet_surface_area
Analytical:                         microfluidic_flow
Earth, space and environment:       global_warming_potential
Nuclear:                            fuel_burnup

Data: GWP100 values from the IPCC Sixth Assessment Report (2021); radionuclide half-lives from NNDC/ENSDF; the
N₂ cross-section 0.162 nm² for BET.
"""

import math

from ..errors import ToolboxError
from ._base import chemistry_operation, integer, number, number_list, pick, positive, text, tidy

R = 8.314462618
F = 96485.33212
KB = 1.380649e-23
H = 6.62607015e-34
NA = 6.02214076e23


@chemistry_operation("phd", "Synthesis", 'flow_reactor(10, 1, 0.2)')
def flow_reactor(volume, flow_rate, rate_constant):
    """
    Flow chemistry: residence time τ = V / Q, and the conversion of a first-order reaction in an ideal plug-flow
    reactor (1 - e^(-kτ)) and in a stirred-tank reactor (kτ / (1 + kτ)) of the same volume - why tubular flow reactors
    reach high conversion.

    Inputs:
        volume (float):        Reactor volume, mL.
        flow_rate (float):     mL/min.
        rate_constant (float): k, 1/min.

    Returns:
        dict: {"residence time (min)", "plug-flow conversion", "stirred-tank conversion", "Damköhler number"}.
    """
    tau = positive(volume, "volume") / positive(flow_rate, "flow_rate")
    da = positive(rate_constant, "rate_constant") * tau
    return tidy({"residence time (min)": tau, "plug-flow conversion": 1 - math.exp(-da),
                 "stirred-tank conversion": da / (1 + da), "Damköhler number": da}, 6)


@chemistry_operation("phd", "Catalysis", 'energetic_span([0, -5, -12], [15, 18, 10], reaction_energy=-20)')
def energetic_span(intermediates, transition_states, reaction_energy, temperature=298.15):
    """
    The energetic span model of a catalytic cycle (Kozuch and Shaik): the turnover frequency is set by the
    TOF-determining intermediate and transition state, δE = T - I if the TS comes after the intermediate, otherwise
    T - I + ΔG_r; TOF = (k_B T / h) e^(-δE/RT).

    Inputs:
        intermediates (list[float]):     Gibbs energies of the cycle's intermediates, kJ/mol, in order.
        transition_states (list[float]): Gibbs energies of the transition state after each intermediate, kJ/mol.
        reaction_energy (float):         ΔG_r of one turnover, kJ/mol (negative).
        temperature (float):             K.

    Returns:
        dict: {"energetic span (kJ/mol)", "TOF-determining intermediate", "TOF-determining transition state", "TOF (1/s)"}.
    """
    ints = number_list(intermediates, "intermediates", minimum=1, maximum=50)
    tss = number_list(transition_states, "transition_states", minimum=len(ints), maximum=len(ints))
    dg = number(reaction_energy, "reaction_energy")
    t = positive(temperature, "temperature")
    best = None
    for i, gi in enumerate(ints):
        for j, gt in enumerate(tss):
            span = gt - gi if j >= i else gt - gi + dg
            if best is None or span > best[0]:
                best = (span, i, j)
    span, i, j = best
    return tidy({"energetic span (kJ/mol)": span, "TOF-determining intermediate": i + 1,
                 "TOF-determining transition state": j + 1, "TOF (1/s)": KB * t / H * math.exp(-span * 1000 / (R * t))}, 6)


MM_ORBITALS = [("σ", 2, 1), ("π", 4, 1), ("δ", 2, 1), ("δ*", 2, -1), ("π*", 4, -1), ("σ*", 2, -1)]


@chemistry_operation("phd", "Inorganic and organometallic", 'metal_metal_bond(4, 4)')
def metal_metal_bond(d_electrons_1, d_electrons_2):
    """
    Metal-metal multiple bonds: the d electrons of two metals fill σ, π (2), δ, δ*, π* and σ* orbitals; the bond order
    is (bonding - antibonding)/2. [Re₂Cl₈]²⁻ (two Re(III), d⁴ each) has σ²π⁴δ² - the famous quadruple bond (Cotton).

    Inputs:
        d_electrons_1, d_electrons_2 (int): d-electron count of each metal (0-10).

    Returns:
        dict: {"configuration", "bond order", "unpaired electrons"}.
    """
    total = integer(d_electrons_1, "d_electrons_1", minimum=0, maximum=10) + integer(d_electrons_2, "d_electrons_2", minimum=0, maximum=10)
    left, parts, order, unpaired = total, [], 0, 0
    for name, cap, sign in MM_ORBITALS:
        take = min(cap, left)
        left -= take
        if take:
            parts.append(f"{name}{take}")
        order += sign * take
        unpaired += (take if take <= cap // 2 else cap - take) if cap == 4 else take % 2
    return {"d electrons": total, "configuration": " ".join(parts) or "empty", "bond order": order / 2,
            "unpaired electrons": unpaired}


@chemistry_operation("phd", "Theory and computation", 'cbs_extrapolation(-76.3328, -76.3418, 3, 4)')
def cbs_extrapolation(energy_x, energy_y, cardinal_x, cardinal_y):
    """
    Complete-basis-set extrapolation of correlation (or total) energies from two Dunning basis sets cc-pVXZ and
    cc-pVYZ, assuming E(X) = E_CBS + A X⁻³: E_CBS = (X³E_X - Y³E_Y)/(X³ - Y³) (Helgaker 1997).

    Inputs:
        energy_x, energy_y (float):   Energies with the two basis sets (hartree).
        cardinal_x, cardinal_y (int): Their cardinal numbers (D = 2, T = 3, Q = 4, 5, 6).

    Returns:
        dict: {"CBS energy (hartree)", "change from the larger basis (millihartree)"}.
    """
    ex, ey = number(energy_x, "energy_x"), number(energy_y, "energy_y")
    x, y = integer(cardinal_x, "cardinal_x", minimum=2, maximum=7), integer(cardinal_y, "cardinal_y", minimum=2, maximum=7)
    if x == y:
        raise ToolboxError("The two basis sets must differ.")
    cbs = (x ** 3 * ex - y ** 3 * ey) / (x ** 3 - y ** 3)
    larger = ey if y > x else ex
    return tidy({"CBS energy (hartree)": cbs, "change from the larger basis (millihartree)": (cbs - larger) * 1000}, 8)


@chemistry_operation("phd", "Physical and spectroscopic", 'pulse_time_bandwidth(bandwidth_nm=35, wavelength_nm=800)')
def pulse_time_bandwidth(bandwidth_nm=None, wavelength_nm=None, bandwidth_hz=None, shape="gaussian"):
    """
    Ultrafast spectroscopy: the shortest (transform-limited) pulse a spectrum allows, Δt Δν = K with K = 0.441 for a
    Gaussian and 0.315 for a sech² pulse; Δν = cΔλ/λ². 35 nm of bandwidth at 800 nm supports about 27 fs.

    Inputs:
        bandwidth_nm (float | None):  Spectral width (FWHM), nm (with wavelength_nm).
        wavelength_nm (float | None): Centre wavelength, nm.
        bandwidth_hz (float | None):  Or the width in Hz.
        shape (str):                  "gaussian" or "sech2".

    Returns:
        dict: {"bandwidth (Hz)", "shortest pulse (fs)"}.
    """
    k = {"gaussian": 0.441, "sech2": 0.315}[pick(("gaussian", "sech2"), shape, "shape")]
    if bandwidth_hz is not None:
        dnu = positive(bandwidth_hz, "bandwidth_hz")
    elif bandwidth_nm is not None and wavelength_nm is not None:
        lam = positive(wavelength_nm, "wavelength_nm") * 1e-9
        dnu = 2.99792458e8 * positive(bandwidth_nm, "bandwidth_nm") * 1e-9 / lam ** 2
    else:
        raise ToolboxError("Give bandwidth_hz, or bandwidth_nm and wavelength_nm.")
    return tidy({"bandwidth (Hz)": dnu, "shortest pulse (fs)": k / dnu * 1e15}, 6)


@chemistry_operation("phd", "Supramolecular and nano", 'host_guest_binding(1e4, 1e-3, 1e-3)')
def host_guest_binding(association_constant, host, guest):
    """
    A 1:1 host-guest complex H + G ⇌ HG, solved exactly (the quadratic used to fit NMR and ITC titrations):
    [HG] = ((H₀ + G₀ + K_d) - √((H₀ + G₀ + K_d)² - 4H₀G₀))/2 with K_d = 1/K_a.

    Inputs:
        association_constant (float): K_a, 1/M.
        host (float):                 Total host, M.
        guest (float):                Total guest, M.

    Returns:
        dict: {"complex (M)", "free host (M)", "free guest (M)", "fraction of host bound", "binding free energy (kJ/mol)"}.
    """
    ka, h0, g0 = positive(association_constant, "association_constant"), positive(host, "host"), positive(guest, "guest")
    kd = 1 / ka
    s = h0 + g0 + kd
    hg = (s - math.sqrt(s * s - 4 * h0 * g0)) / 2
    return tidy({"complex (M)": hg, "free host (M)": h0 - hg, "free guest (M)": g0 - hg, "fraction of host bound": hg / h0,
                 "binding free energy (kJ/mol)": -R * 298.15 * math.log(ka) / 1000}, 6)


RADIOTRACERS = {"F-18": 109.77 / 60, "C-11": 20.36 / 60, "Ga-68": 67.71 / 60, "Tc-99m": 6.0067, "I-123": 13.22,
                "I-131": 8.0252 * 24, "Lu-177": 6.647 * 24, "Y-90": 64.05, "Rb-82": 1.2575 / 60, "Zr-89": 78.41}


@chemistry_operation("phd", "Chemical biology and medicine", 'radiotracer_decay("F-18", 370, 2)')
def radiotracer_decay(nuclide, activity, hours):
    """
    Radiopharmaceutical chemistry works against the clock: the activity left after a synthesis or transport,
    A = A₀ (½)^(t/t½), for medical isotopes (F-18 for PET: 110 min; Tc-99m for SPECT: 6 h; Lu-177 for therapy).

    Inputs:
        nuclide (str):    F-18, C-11, Ga-68, Tc-99m, I-123, I-131, Lu-177, Y-90, Rb-82, Zr-89.
        activity (float): Starting activity (MBq or any unit).
        hours (float):    Time elapsed, h.

    Returns:
        dict: {"half-life (h)", "activity left", "fraction left"}.
    """
    key = text(nuclide, "nuclide").replace(" ", "")
    match = next((k for k in RADIOTRACERS if k.lower() == key.lower()), None)
    if match is None:
        raise ToolboxError(f"Unknown medical radionuclide '{nuclide}'. Known: {', '.join(RADIOTRACERS)}.")
    half = RADIOTRACERS[match]
    frac = 0.5 ** (positive(hours, "hours", allow_zero=True) / half)
    return tidy({"nuclide": match, "half-life (h)": half, "activity left": positive(activity, "activity") * frac,
                 "fraction left": frac}, 6)


@chemistry_operation("phd", "Energy", 'electrochemical_energy_conversion("electrolyser", 1.8, current_density=1.0)')
def electrochemical_energy_conversion(device, voltage, current_density=None):
    """
    Water electrolysers and hydrogen fuel cells: the thermodynamic voltage is 1.229 V (ΔG) and the thermoneutral
    voltage 1.481 V (ΔH, higher heating value). An electrolyser at V volts is 1.481/V efficient (HHV) and uses
    26.6 × V kWh per kg of H₂; a fuel cell at V volts is V/1.481 efficient.

    Inputs:
        device (str):                    "electrolyser" or "fuel cell".
        voltage (float):                 Cell voltage, V.
        current_density (float | None):  A/cm², for the power density.

    Returns:
        dict: {"efficiency (HHV, %)", "energy per kg H2 (kWh)", "power density (W/cm²)", "hydrogen rate (mg/(s cm²))"}.
    """
    kind = pick(("electrolyser", "fuel_cell"), device, "device")
    v = positive(voltage, "voltage")
    per_kg = 2 * F * v / 2.01588e-3 / 3.6e6
    if kind == "electrolyser":
        if v < 1.229:
            raise ToolboxError("Below 1.229 V water cannot be split.")
        eff = 1.481 / v * 100
    else:
        if v > 1.229:
            raise ToolboxError("A fuel cell cannot give more than 1.229 V.")
        eff = v / 1.481 * 100
    result = {"efficiency (HHV, %)": eff, ("energy per kg H2 (kWh)" if kind == "electrolyser" else "electricity per kg H2 (kWh)"): per_kg}
    if current_density is not None:
        j = positive(current_density, "current_density")
        result.update({"power density (W/cm²)": j * v, "hydrogen rate (mg/(s cm²))": j / (2 * F) * 2.01588 * 1000})
    return tidy(result, 6)


@chemistry_operation("phd", "Materials and polymers", 'living_polymerisation(200, 1, 0.9, 100.12)')
def living_polymerisation(monomer, initiator, conversion, monomer_mass, end_group_mass=0.0):
    """
    Controlled ("living") polymerisation such as ATRP, RAFT or anionic: every chain grows at once, so the degree of
    polymerisation is DPn = conversion × [M]₀/[I]₀, Mn = DPn × M_monomer + end groups, and the dispersity is close
    to Poisson, Đ ≈ 1 + 1/DPn.

    Inputs:
        monomer (float):        [M]₀ (mol or mol/L).
        initiator (float):      [I]₀ (same unit).
        conversion (float):     Fraction of monomer used, 0-1.
        monomer_mass (float):   g/mol (methyl methacrylate 100.12, styrene 104.15).
        end_group_mass (float): g/mol of the chain ends.

    Returns:
        dict: {"degree of polymerisation", "Mn (g/mol)", "dispersity (Poisson)"}.
    """
    m0, i0 = positive(monomer, "monomer"), positive(initiator, "initiator")
    p = number(conversion, "conversion")
    if not 0 < p <= 1:
        raise ToolboxError("'conversion' must be above 0 and at most 1.")
    dp = p * m0 / i0
    return tidy({"degree of polymerisation": dp, "Mn (g/mol)": dp * positive(monomer_mass, "monomer_mass") +
                 positive(end_group_mass, "end_group_mass", allow_zero=True), "dispersity (Poisson)": 1 + 1 / dp}, 6)


@chemistry_operation("phd", "Surfaces and interfaces", 'bet_surface_area([0.05, 0.10, 0.15, 0.20, 0.25, 0.30], '
                                                       '[2.10, 2.50, 2.80, 3.06, 3.31, 3.57])')
def bet_surface_area(relative_pressures, uptakes, cross_section=0.162):
    """
    BET analysis of a nitrogen adsorption isotherm: fit x/(n(1 - x)) = 1/(n_m C) + (C - 1)x/(n_m C) for x = p/p₀ in
    0.05-0.30, giving the monolayer capacity n_m, the constant C and the surface area n_m N_A σ (σ = 0.162 nm² for N₂)
    - how porous materials such as MOFs are compared.

    Inputs:
        relative_pressures (list[float]): p/p₀ values (0.05-0.35 recommended).
        uptakes (list[float]):            Amount adsorbed, mmol/g.
        cross_section (float):            Adsorbate cross-section, nm².

    Returns:
        dict: {"monolayer capacity (mmol/g)", "BET constant C", "surface area (m²/g)", "R squared"}.
    """
    x, n = number_list(relative_pressures, "relative_pressures", minimum=3), number_list(uptakes, "uptakes", minimum=3)
    if len(x) != len(n) or any(not 0 < v < 1 for v in x) or any(v <= 0 for v in n):
        raise ToolboxError("Give matching lists: p/p₀ between 0 and 1 and positive uptakes.")
    y = [xi / (ni * (1 - xi)) for xi, ni in zip(x, n)]
    k = len(x)
    mx, my = sum(x) / k, sum(y) / k
    sxx = sum((a - mx) ** 2 for a in x)
    slope = sum((a - mx) * (b - my) for a, b in zip(x, y)) / sxx
    intercept = my - slope * mx
    if intercept <= 0 or slope <= 0:
        raise ToolboxError("The BET plot gives a negative intercept or slope - use points in the 0.05-0.30 range.")
    nm = 1 / (slope + intercept)
    c = slope / intercept + 1
    ss_tot = sum((b - my) ** 2 for b in y)
    ss_res = sum((b - (slope * a + intercept)) ** 2 for a, b in zip(x, y))
    area = nm * 1e-3 * NA * positive(cross_section, "cross_section") * 1e-18
    return tidy({"monolayer capacity (mmol/g)": nm, "BET constant C": c, "surface area (m²/g)": area,
                 "R squared": 1 - ss_res / ss_tot if ss_tot else 1.0}, 6)


@chemistry_operation("phd", "Analytical", 'microfluidic_flow(100e-6, 50e-6, 1e-3)')
def microfluidic_flow(width, height, velocity, viscosity=1.0e-3, density=1000.0, diffusivity=1.0e-9):
    """
    Lab-on-a-chip analysis: flow in a microchannel is laminar (tiny Reynolds number), so streams mix only by
    diffusion - the Péclet number Pe = vw/D and the diffusion mixing time w²/2D tell you how long the channel must be.

    Inputs:
        width, height (float): Channel size, m.
        velocity (float):      Mean speed, m/s.
        viscosity (float):     Pa s (water 1e-3).
        density (float):       kg/m³.
        diffusivity (float):   D of the analyte, m²/s (small molecules about 1e-9).

    Returns:
        dict: {"hydraulic diameter (m)", "Reynolds number", "flow", "Péclet number", "mixing time (s)",
        "mixing length (m)"}.
    """
    w, h, v = positive(width, "width"), positive(height, "height"), positive(velocity, "velocity")
    eta, rho, d = positive(viscosity, "viscosity"), positive(density, "density"), positive(diffusivity, "diffusivity")
    dh = 2 * w * h / (w + h)
    re = rho * v * dh / eta
    t_mix = w * w / (2 * d)
    return tidy({"hydraulic diameter (m)": dh, "Reynolds number": re, "flow": "laminar" if re < 2000 else "turbulent",
                 "Péclet number": v * w / d, "mixing time (s)": t_mix, "mixing length (m)": v * t_mix}, 6)


GWP100 = {"CO2": 1.0, "CH4 (fossil)": 29.8, "CH4": 27.0, "N2O": 273.0, "SF6": 25200.0, "NF3": 17400.0,
          "HFC-134a": 1530.0, "HFC-23": 14600.0, "HFC-32": 771.0, "CF4": 7380.0, "C2F6": 12400.0}


@chemistry_operation("phd", "Earth, space and environment", 'global_warming_potential("CH4", 1000)')
def global_warming_potential(gas, mass):
    """
    Greenhouse-gas emissions as CO₂ equivalents: mass × GWP₁₀₀, the warming over 100 years compared with the same
    mass of CO₂ (IPCC AR6 values: methane 27 - 29.8 if fossil, N₂O 273, SF₆ 25 200).

    Inputs:
        gas (str):    CO2, CH4, CH4 (fossil), N2O, SF6, NF3, HFC-134a, HFC-23, HFC-32, CF4, C2F6.
        mass (float): Mass emitted (any unit; the answer is in the same unit of CO₂).

    Returns:
        dict: {"gas", "GWP100", "CO2 equivalent"}.
    """
    key = text(gas, "gas").replace(" ", "")
    match = next((k for k in GWP100 if k.replace(" ", "").lower() == key.lower()), None)
    if match is None:
        raise ToolboxError(f"No GWP for '{gas}'. Known: {', '.join(GWP100)}.")
    return tidy({"gas": match, "GWP100": GWP100[match], "CO2 equivalent": positive(mass, "mass") * GWP100[match],
                 "source": "IPCC AR6 (2021), 100-year horizon"}, 6)


@chemistry_operation("phd", "Nuclear", 'fuel_burnup(3000, 365, 80)')
def fuel_burnup(thermal_power_mw, days, heavy_metal_tonnes):
    """
    Nuclear fuel burnup: the energy taken from the fuel per mass of heavy metal, MW days per kg (a light-water reactor
    reaches 40-60 MWd/kgHM); with about 200 MeV per fission, the number of fissions and the mass of heavy metal
    fissioned (about 1 g per MW day).

    Inputs:
        thermal_power_mw (float):   Reactor thermal power, MW.
        days (float):               Days at full power.
        heavy_metal_tonnes (float): Tonnes of uranium (heavy metal) in the core.

    Returns:
        dict: {"burnup (MWd/kgHM)", "energy (J)", "fissions", "mass fissioned (kg)"}.
    """
    p, d, m = positive(thermal_power_mw, "thermal_power_mw"), positive(days, "days"), positive(heavy_metal_tonnes, "heavy_metal_tonnes")
    energy = p * 1e6 * d * 86400
    fissions = energy / (200e6 * 1.602176634e-19)
    return tidy({"burnup (MWd/kgHM)": p * d / (m * 1000), "energy (J)": energy, "fissions": fissions,
                 "mass fissioned (kg)": fissions * 235.0439 * 1.66053906892e-27}, 6)
