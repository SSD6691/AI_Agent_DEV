"""
toolbox/chemistry/structure.py

Structure and bonding (the "Bonding" and "Inorganic" groups of the high-school roadmap, and "Organic",
"Inorganic" and "Physical" at university).

    bond_type(element_1, element_2)        ionic, polar covalent, non-polar covalent or metallic, from ΔEN
    vsepr_shape(formula)                   VSEPR: electron domains, lone pairs, shape, angle, hybridisation,
                                           point group, polarity and intermolecular forces of an ABₙ molecule or ion
    molecular_orbital_diagram(species)     MO filling of first- and second-row diatomics: bond order, magnetism
    crystal_field(metal, oxidation_state, geometry, ligand)   d-electron arrangement, high or low spin, CFSE,
                                           spin-only magnetic moment
    eighteen_electron_rule(metal, ligands, charge)   electron count of an organometallic complex
    huckel_pi_system(atoms, cyclic, charge)   Hückel MO energies of a conjugated chain or ring, delocalisation,
                                           aromaticity
    woodward_hoffmann(reaction, electrons, conditions)   allowed modes of pericyclic reactions
    aromaticity(pi_electrons, cyclic, planar, conjugated)   Hückel's 4n + 2 rule

VSEPR counts lone pairs on the central atom A as E = (valence electrons of A - charge - Σ bonds to the
terminal atoms) / 2, taking single bonds to H and halogens, double bonds to O and S, triple bonds to N - the same
result as drawing the Lewis structure for these molecules.
"""

import math

from ..errors import ToolboxError
from ._base import chemistry_operation, integer, number, pick, text, tidy
from .elements import ELECTRONEGATIVITY, SYMBOLS, category, lookup, position
from .formula import parse_formula, pretty_text

# (steric number, lone pairs) -> (shape, ideal angle, hybridisation, point group with identical ligands, symmetric)
SHAPES = {
    (1, 0): ("linear (diatomic)", "180", "s or sp", "C∞v", False),
    (2, 0): ("linear", "180°", "sp", "D∞h", True), (2, 1): ("linear", "180°", "sp", "C∞v", False),
    (3, 0): ("trigonal planar", "120°", "sp²", "D3h", True), (3, 1): ("bent", "< 120° (about 117°)", "sp²", "C2v", False),
    (4, 0): ("tetrahedral", "109.5°", "sp³", "Td", True), (4, 1): ("trigonal pyramidal", "< 109.5° (about 107°)", "sp³", "C3v", False),
    (4, 2): ("bent", "< 109.5° (about 104.5°)", "sp³", "C2v", False),
    (5, 0): ("trigonal bipyramidal", "90° and 120°", "sp³d", "D3h", True), (5, 1): ("seesaw", "< 90° and < 120°", "sp³d", "C2v", False),
    (5, 2): ("T-shaped", "< 90°", "sp³d", "C2v", False), (5, 3): ("linear", "180°", "sp³d", "D∞h", True),
    (6, 0): ("octahedral", "90°", "sp³d²", "Oh", True), (6, 1): ("square pyramidal", "< 90°", "sp³d²", "C4v", False),
    (6, 2): ("square planar", "90°", "sp³d²", "D4h", True),
    (7, 0): ("pentagonal bipyramidal", "72° and 90°", "sp³d³", "D5h", True),
    (7, 1): ("pentagonal pyramidal", "< 72° and < 90°", "sp³d³", "C5v", False),
}
TERMINAL_BONDS = {"H": 1, "F": 1, "Cl": 1, "Br": 1, "I": 1, "O": 2, "S": 2, "Se": 2, "N": 3}
OXYACID_CENTRES = {"S", "P", "N", "Cl", "Br", "I", "Se", "As", "Si", "B", "Te"}


@chemistry_operation("high", "Bonding", 'bond_type("Na", "Cl")')
def bond_type(element_1, element_2):
    """
    The kind of bond between two elements, from the electronegativity difference ΔEN (Pauling): two metals bond
    metallically; ΔEN < 0.4 non-polar covalent, 0.4-1.7 polar covalent, > 1.7 mostly ionic; with Pauling's percent
    ionic character 100(1 - e^(-ΔEN²/4)).

    Inputs:
        element_1, element_2 (str): Elements, e.g. "Na" and "Cl".

    Returns:
        dict: {"electronegativities", "difference", "bond", "percent ionic character", "partial negative end"}.
    """
    z1, z2 = lookup(element_1), lookup(element_2)
    s1, s2 = SYMBOLS[z1 - 1], SYMBOLS[z2 - 1]
    e1, e2 = ELECTRONEGATIVITY.get(s1), ELECTRONEGATIVITY.get(s2)
    if e1 is None or e2 is None:
        raise ToolboxError("No electronegativity for one of these elements (e.g. a noble gas).")
    metal = lambda z: category(z) not in ("nonmetal", "halogen", "noble gas", "metalloid")   # noqa: E731
    diff = abs(e1 - e2)
    if metal(z1) and metal(z2):
        kind = "metallic"
    elif diff < 0.4:
        kind = "non-polar covalent"
    elif diff <= 1.7:
        kind = "polar covalent"
    else:
        kind = "ionic"
    return tidy({"electronegativities": {s1: e1, s2: e2}, "difference": diff, "bond": kind,
                 "percent ionic character": 100 * (1 - math.exp(-diff * diff / 4)),
                 "partial negative end": (s1 if e1 > e2 else s2) if diff else None}, 4)


def _valence_electrons(sym):
    """
    Valence electrons of a main-group element (the group's last digit; 2 for He, 8 for the other noble gases).

    Inputs:
        sym (str): The symbol.

    Returns:
        int: The count.
    """
    z = lookup(sym)
    period, group, block = position(z)
    if group is None or block in ("d", "f"):
        raise ToolboxError(f"VSEPR here handles main-group central atoms; {sym} is a {block}-block element.")
    if z == 2:
        return 2
    return group if group <= 2 else group - 10


@chemistry_operation("high", "Bonding", 'vsepr_shape("SF4")')
def vsepr_shape(formula):
    """
    Molecular shape by VSEPR for a molecule or ion with one central atom (CH4, NH3, H2O, CO2, SF6, XeF4, ClF3,
    I3-, NO3-, SO4^2-, CH2O, HCN ...): electron domains, lone pairs, shape and bond angle, hybridisation, point group,
    polarity and the main intermolecular forces.

    Inputs:
        formula (str): The molecule or ion (write polyatomic ions with ^ where a number touches the sign:
                       I3^-, N3^-; SO4^2-).

    Returns:
        dict: {"central atom", "valence electrons", "bonding domains", "lone pairs", "steric number", "electron
        geometry", "shape", "bond angle", "hybridisation", "point group", "polar", "intermolecular forces"}.
    """
    parsed = parse_formula(formula)
    counts, charge = parsed.counts, parsed.charge
    atoms = sum(counts.values())
    if atoms == 1:
        raise ToolboxError("A single atom or ion has no molecular shape. For ions such as triiodide write the charge "
                           "with ^ (I3^-), because I3- reads as the I³⁻ ion.")
    if atoms == 2:
        (a, b) = list(counts.elements())
        polar = a != b and abs((ELECTRONEGATIVITY.get(a) or 0) - (ELECTRONEGATIVITY.get(b) or 0)) >= 0.4
        return {"formula": pretty_text(formula), "shape": "linear (diatomic)", "bond angle": "-",
                "point group": "D∞h" if a == b else "C∞v", "polar": polar,
                "intermolecular forces": ["dipole-dipole", "London dispersion"] if polar else ["London dispersion"]}
    singles = [el for el, n in counts.items() if n == 1 and el != "H"]
    if not singles and len(counts) == 1 and atoms == 3:
        singles = list(counts)                         # O3, I3-, N3-: one of the three atoms is the centre
    if not singles:
        raise ToolboxError("VSEPR here needs one central atom appearing once (e.g. CH4, SO4^2-), not chains such as C2H6.")
    central = min(singles, key=lambda el: (ELECTRONEGATIVITY.get(el) or 0.0) if el not in ("F",) else 9)
    terminals = []
    for el, n in counts.items():
        terminals += [el] * (n - (1 if el == central else 0))
    if "H" in terminals and "O" in terminals and central in OXYACID_CENTRES:
        raise ToolboxError("In oxyacids the H atoms sit on oxygen, not on the central atom; ask about the ion "
                           "(e.g. SO4^2- instead of H2SO4).")
    for el in terminals:
        if el not in TERMINAL_BONDS:
            raise ToolboxError(f"{el} as an outer atom is not handled (outer atoms here: H, halogens, O, S, Se, N).")
    v = _valence_electrons(central)
    bonds = sum(TERMINAL_BONDS[el] for el in terminals)
    lone_twice = v - charge - bonds
    if lone_twice < 0:
        raise ToolboxError("The bonds need more electrons than the central atom has - is the central atom right?")
    radical = lone_twice % 2 == 1
    lone = (lone_twice + 1) // 2
    n = len(terminals)
    steric = n + lone
    if (steric, lone) not in SHAPES:
        raise ToolboxError(f"{steric} electron domains with {lone} lone pairs is outside the VSEPR table.")
    shape, angle, hybrid, point, symmetric = SHAPES[(steric, lone)]
    electron_geometry = SHAPES[(steric, 0)][0] if (steric, 0) in SHAPES else shape
    same = len(set(terminals)) == 1
    if not same:
        point = {"tetrahedral": "C3v or C2v", "trigonal planar": "C2v", "linear": "C∞v", "octahedral": "C4v or lower",
                 "trigonal bipyramidal": "C2v or lower"}.get(shape, point + " (lower with different outer atoms)")
    polar = not (symmetric and same)
    if charge:
        forces = ["ion-dipole (in water)", "ionic attraction to counter-ions"]
    else:
        forces = ["London dispersion"]
        if polar:
            forces.insert(0, "dipole-dipole")
        if "H" in terminals and central in ("N", "O", "F"):
            forces.insert(0, "hydrogen bonding")
    return {"formula": pretty_text(formula), "central atom": central, "valence electrons": v - charge + sum(
        _valence_electrons(t) for t in terminals), "bonding domains": n, "lone pairs": lone, "steric number": steric,
        "electron geometry": electron_geometry, "shape": shape, "bond angle": angle, "hybridisation": hybrid,
        "point group": point, "polar": polar, "intermolecular forces": forces,
        "note": "an odd electron count: one domain holds a single unpaired electron (a radical)" if radical else None}


MO_LOW = ["σ2s", "σ*2s", "π2p", "σ2p", "π*2p", "σ*2p"]        # with s-p mixing (B2, C2, N2 and isoelectronic)
MO_HIGH = ["σ2s", "σ*2s", "σ2p", "π2p", "π*2p", "σ*2p"]       # O2, F2, Ne2
MO_CAPACITY = {"σ": 2, "π": 4}


@chemistry_operation("high", "Bonding", 'molecular_orbital_diagram("O2")')
def molecular_orbital_diagram(species):
    """
    Molecular-orbital filling for diatomic molecules and ions of the first two rows (H2, He2+, Li2, B2, C2, N2,
    O2, O2-, F2, CO, NO, CN- ...): bond order = (bonding - antibonding)/2 and magnetism from Hund's rule - why O₂ is
    paramagnetic. Up to 10 valence electrons the π2p level lies below σ2p (s-p mixing).

    Inputs:
        species (str): The diatomic, with a charge if an ion, e.g. "O2", "N2+", "O2-" (superoxide), "O2^2-"
                       (peroxide), "H2+", "CO", "NO".

    Returns:
        dict: {"valence electrons", "configuration", "bond order", "unpaired electrons", "magnetism", "exists"}.
    """
    import re
    from collections import Counter
    raw = text(species, "species").replace(" ", "")
    homo = re.fullmatch(r"([A-Z][a-z]?)2(?:\^?\(?(\d*)([+-])\)?|([+-]+))?", raw)
    if homo:                                            # "O2-", "H2+", "N2+": the diatomic ion, not O²⁻ or H²⁺
        el = homo.group(1)
        if homo.group(3):
            charge = (1 if homo.group(3) == "+" else -1) * int(homo.group(2) or 1)
        elif homo.group(4):
            charge = (1 if homo.group(4)[0] == "+" else -1) * len(homo.group(4))
        else:
            charge = 0
        parsed = type("Parsed", (), {"counts": Counter({el: 2}), "charge": charge})()
    else:
        parsed = parse_formula(species)
    atoms = list(parsed.counts.elements())
    if len(atoms) != 2:
        raise ToolboxError("Give a diatomic molecule or ion, e.g. O2, N2+, CO.")
    periods = {position(lookup(a))[0] for a in atoms}
    if periods == {1}:
        electrons = sum(lookup(a) for a in atoms) - parsed.charge
        order, levels = ["σ1s", "σ*1s"], {"σ1s": 0, "σ*1s": 0}
        caps = {"σ1s": 2, "σ*1s": 2}
    elif periods == {2}:
        electrons = sum(_valence_electrons(a) for a in atoms) - parsed.charge
        order = MO_LOW if electrons <= 10 else MO_HIGH
        caps = {o: MO_CAPACITY[o[0]] for o in order}
        levels = {o: 0 for o in order}
    else:
        raise ToolboxError("Both atoms must be from the same row (H/He, or Li to Ne).")
    if not 0 <= electrons <= sum(caps.values()):
        raise ToolboxError("That charge leaves an impossible number of electrons.")
    left = electrons
    for o in order:
        take = min(caps[o], left)
        levels[o] = take
        left -= take
    bonding = sum(v for o, v in levels.items() if "*" not in o)
    anti = sum(v for o, v in levels.items() if "*" in o)
    unpaired = 0
    for o, v in levels.items():
        if caps[o] == 4:
            unpaired += v if v <= 2 else 4 - v
        else:
            unpaired += v % 2
    bo = (bonding - anti) / 2
    config = " ".join(f"({o}){v}" for o, v in levels.items() if v)
    from .formula import pretty
    return tidy({"species": pretty(parsed.counts, parsed.charge), "valence electrons": electrons, "configuration": config,
                 "bond order": bo, "unpaired electrons": unpaired,
                 "magnetism": "paramagnetic" if unpaired else "diamagnetic", "exists": bo > 0}, 4)


SPECTROCHEMICAL = ["I-", "Br-", "S2-", "SCN-", "Cl-", "NO3-", "F-", "OH-", "C2O4", "H2O", "NCS-", "CH3CN", "py",
                   "NH3", "en", "bipy", "phen", "NO2-", "PPh3", "CN-", "CO"]
STRONG_FROM = SPECTROCHEMICAL.index("en")


@chemistry_operation("high", "Inorganic", 'crystal_field("Fe", 2, ligand="CN-")')
def crystal_field(metal, oxidation_state, geometry="octahedral", ligand=None, field=None):
    """
    Crystal-field theory for a d-block ion: the d-electron count (group - oxidation state), how they fill t₂g and
    e_g (high spin with weak-field ligands, low spin with strong ones), the crystal-field stabilisation energy in
    units of Δ, unpaired electrons and the spin-only magnetic moment √(n(n+2)) μ_B. [Fe(CN)₆]⁴⁻: low spin d⁶,
    diamagnetic; [Fe(H₂O)₆]²⁺: high spin, 4 unpaired.

    Inputs:
        metal (str):            A d-block metal, e.g. "Fe", "Co", "Cu".
        oxidation_state (int):  Its oxidation state.
        geometry (str):         "octahedral", "tetrahedral" or "square planar".
        ligand (str | None):    A ligand from the spectrochemical series (I-, Br-, Cl-, F-, OH-, H2O, NH3, en,
                                bipy, phen, NO2-, PPh3, CN-, CO) to decide the spin.
        field (str | None):     Or say "strong" or "weak" directly.

    Returns:
        dict: {"d electrons", "configuration", "spin", "unpaired electrons", "CFSE (Δ units)",
        "spin-only moment (BM)", "magnetism"}.
    """
    z = lookup(metal)
    sym = SYMBOLS[z - 1]
    period, group, block = position(z)
    if block != "d":
        raise ToolboxError(f"{sym} is not a d-block metal.")
    ox = integer(oxidation_state, "oxidation_state", minimum=0, maximum=8)
    d = group - ox
    if not 0 <= d <= 10:
        raise ToolboxError(f"{sym} in oxidation state {ox} would have {d} d electrons - not possible.")
    shape = pick(("octahedral", "tetrahedral", "square_planar"), geometry, "geometry")
    if field is not None:
        strong = pick(("strong", "weak"), field, "field") == "strong"
    elif ligand is not None:
        key = text(ligand, "ligand").replace(" ", "")
        if key not in SPECTROCHEMICAL:
            raise ToolboxError(f"Unknown ligand '{ligand}'. Known: {', '.join(SPECTROCHEMICAL)}.")
        index = SPECTROCHEMICAL.index(key)
        strong = index >= STRONG_FROM or period > 4 or (ox >= 3 and index >= SPECTROCHEMICAL.index("H2O"))
    else:
        strong = period > 4                         # 4d and 5d metals are nearly always low spin
    if shape == "octahedral":
        if strong:
            t2g = min(d, 6)
            eg = d - t2g
        else:
            t2g = min(d, 3) + max(0, min(d - 5, 3))
            eg = d - t2g
        pairs_t = max(0, t2g - 3)
        pairs_e = max(0, eg - 2)
        unpaired = (t2g - 2 * pairs_t) + (eg - 2 * pairs_e)
        cfse = round(-0.4 * t2g + 0.6 * eg, 10)
        config = f"t₂g{_sup(t2g)} e_g{_sup(eg)}"
        spin = "low spin" if strong and 4 <= d <= 7 else ("high spin" if 4 <= d <= 7 else "only one arrangement")
    elif shape == "tetrahedral":
        e = min(d, 2) + max(0, min(d - 5, 2))
        t2 = d - e
        unpaired = (e - 2 * max(0, e - 2)) + (t2 - 2 * max(0, t2 - 3))
        cfse = round(-0.6 * e + 0.4 * t2, 10)
        config = f"e{_sup(e)} t₂{_sup(t2)}"
        spin = "high spin (tetrahedral splitting Δt ≈ 4/9 Δo is too small to pair electrons)"
    else:
        if d != 8:
            raise ToolboxError("Square-planar complexes here are the usual d⁸ case (Ni²⁺, Pd²⁺, Pt²⁺, Au³⁺).")
        unpaired, cfse, config, spin = 0, None, "d⁸ with the top dx²-y² orbital empty", "low spin (diamagnetic)"
    moment = math.sqrt(unpaired * (unpaired + 2))
    roman = ["0", "I", "II", "III", "IV", "V", "VI", "VII", "VIII"][ox]
    return tidy({"metal ion": f"{sym}({roman})", "d electrons": d, "configuration": config, "spin": spin,
                 "unpaired electrons": unpaired, "CFSE (Δ units)": cfse, "spin-only moment (BM)": moment,
                 "magnetism": "paramagnetic" if unpaired else "diamagnetic"}, 4)


def _sup(n):
    """
    A small whole number as superscript digits.

    Inputs:
        n (int): The number.

    Returns:
        str: The superscript.
    """
    return str(n).translate(str.maketrans("0123456789", "⁰¹²³⁴⁵⁶⁷⁸⁹"))


# neutral (covalent) counting: electrons each ligand gives
LIGAND_ELECTRONS = {"CO": 2, "PPh3": 2, "PMe3": 2, "PR3": 2, "PF3": 2, "NH3": 2, "H2O": 2, "py": 2, "CH3CN": 2, "N2": 2,
                    "C2H4": 2, "THF": 2, "CS": 2, "Cl": 1, "Br": 1, "I": 1, "F": 1, "H": 1, "CH3": 1, "alkyl": 1,
                    "OH": 1, "CN": 1, "SR": 1, "Cp": 5, "C5H5": 5, "C6H6": 6, "allyl": 3, "NO": 3, "en": 4, "bipy": 4,
                    "butadiene": 4, "COD": 4}
X_TYPE = {"Cl", "Br", "I", "F", "H", "CH3", "alkyl", "OH", "CN", "SR", "Cp", "C5H5", "allyl", "NO"}


@chemistry_operation("university", "Inorganic", 'eighteen_electron_rule("Fe", {"CO": 5})')
def eighteen_electron_rule(metal, ligands, charge=0):
    """
    Electron count of an organometallic complex by the neutral (covalent) method: metal group number + electrons
    from each ligand - overall charge. Stable low-valent complexes usually reach 18 (Fe(CO)₅, Ni(CO)₄, ferrocene);
    square-planar d⁸ complexes stop at 16.

    Inputs:
        metal (str):     A d-block metal.
        ligands (dict):  Ligand -> how many, e.g. {"CO": 5} or {"Cp": 2}; ligands: CO, PPh3, PMe3, NH3, H2O, py,
                         CH3CN, N2, C2H4, Cl, Br, I, F, H, CH3, OH, CN, Cp, C6H6, allyl, NO (linear), en, bipy.
        charge (int):    Overall charge of the complex.

    Returns:
        dict: {"electron count", "metal electrons", "ligand electrons", "oxidation state", "d electrons",
        "follows 18-electron rule"}.
    """
    z = lookup(metal)
    sym = SYMBOLS[z - 1]
    period, group, block = position(z)
    if block != "d":
        raise ToolboxError(f"{sym} is not a d-block metal.")
    if not isinstance(ligands, dict) or not ligands:
        raise ToolboxError("'ligands' must map ligands to counts, e.g. {\"CO\": 5}.")
    q = integer(charge, "charge", minimum=-6, maximum=6)
    from_ligands, x_count = 0, 0
    for name, n in ligands.items():
        key = text(name, "ligand").replace(" ", "")
        if key not in LIGAND_ELECTRONS:
            raise ToolboxError(f"Unknown ligand '{name}'. Known: {', '.join(LIGAND_ELECTRONS)}.")
        count = integer(n, f"ligands[{name}]", minimum=1, maximum=12)
        from_ligands += LIGAND_ELECTRONS[key] * count
        if key in X_TYPE:
            x_count += count
    total = group + from_ligands - q
    ox = x_count + q
    return {"complex": f"{sym} + " + ", ".join(f"{n} {k}" for k, n in ligands.items()), "electron count": total,
            "metal electrons": group, "ligand electrons": from_ligands, "oxidation state": ox, "d electrons": group - ox,
            "follows 18-electron rule": total == 18, "note": "16 electrons is normal for square-planar d⁸ (e.g. Pt(II))"
            if total == 16 else None}


@chemistry_operation("university", "Physical", 'huckel_pi_system(6, cyclic=True)')
def huckel_pi_system(atoms, cyclic=False, charge=0):
    """
    Hückel molecular-orbital theory of a conjugated π system: energies E = α + xβ from the eigenvalues x of the
    connection matrix (β < 0, so larger x is more bonding), the filling of the π electrons, total π energy,
    delocalisation energy compared with isolated double bonds, the HOMO-LUMO gap, and aromaticity for rings
    (benzene: delocalisation 2β, aromatic; cyclobutadiene: antiaromatic).

    Inputs:
        atoms (int):    Carbon atoms in the chain or ring (2-30).
        cyclic (bool):  True for a ring.
        charge (int):   Charge of the π system (cyclopentadienyl anion -1, tropylium +1).

    Returns:
        dict: {"energies (α + xβ, x values)", "π electrons", "occupations", "total π energy (β)",
        "delocalisation energy (β)", "HOMO-LUMO gap (|β|)", "aromatic"}.
    """
    import numpy as np
    n = integer(atoms, "atoms", minimum=2, maximum=30)
    q = integer(charge, "charge", minimum=-4, maximum=4)
    if cyclic and n < 3:
        raise ToolboxError("A ring needs at least 3 atoms.")
    m = np.zeros((n, n))
    for i in range(n - 1):
        m[i, i + 1] = m[i + 1, i] = 1
    if cyclic:
        m[0, n - 1] = m[n - 1, 0] = 1
    xs = sorted((0.0 if abs(x) < 1e-9 else x for x in np.linalg.eigvalsh(m).tolist()), reverse=True)
    electrons = n - q
    if not 0 <= electrons <= 2 * n:
        raise ToolboxError("That charge gives an impossible number of π electrons.")
    occ = [0] * n
    left = electrons
    i = 0
    while left > 0 and i < n:
        group = [j for j in range(n) if abs(xs[j] - xs[i]) < 1e-9]
        capacity = 2 * len(group)
        take = min(capacity, left)
        for k, j in enumerate(group):
            occ[j] = take // len(group) + (1 if k < take % len(group) else 0)
        left -= take
        i = group[-1] + 1
    total = sum(o * x for o, x in zip(occ, xs))
    reference = float(electrons - electrons % 2)        # paired electrons in isolated double bonds: 2β per bond
    occupied = [x for o, x in zip(occ, xs) if o]
    homo, lumo = min(occupied) if occupied else None, max([x for o, x in zip(occ, xs) if o == 0], default=None)
    result = {"energies (α + xβ, x values)": xs, "π electrons": electrons, "occupations": occ,
              "total π energy (β)": total, "delocalisation energy (β)": total - reference,
              "HOMO-LUMO gap (|β|)": (homo - lumo) if homo is not None and lumo is not None else None}
    if cyclic:
        unpaired = sum(1 for o in occ if o == 1)
        if electrons % 4 == 2:
            result["aromatic"] = "aromatic (4n + 2 π electrons)"
        elif electrons % 4 == 0:
            result["aromatic"] = "antiaromatic (4n π electrons)" + (" - a diradical in simple Hückel theory" if unpaired else "")
        else:
            result["aromatic"] = "an odd number of π electrons (a radical)"
    return tidy(result, 6)


@chemistry_operation("university", "Organic", 'woodward_hoffmann("cycloaddition", 6, "thermal")')
def woodward_hoffmann(reaction, electrons, conditions="thermal"):
    """
    The Woodward-Hoffmann rules for pericyclic reactions, from the number of electrons involved: electrocyclic
    ring closings (4n thermal → conrotatory, 4n + 2 thermal → disrotatory; light reverses both), cycloadditions
    (4n + 2 such as Diels-Alder: thermally allowed suprafacially; 4n such as [2+2]: photochemically allowed) and
    sigmatropic shifts (suprafacial when 4n + 2 thermal, e.g. a [1,5]-H shift).

    Inputs:
        reaction (str):   "electrocyclic", "cycloaddition" or "sigmatropic".
        electrons (int):  Electrons taking part (e.g. 4 for butadiene closing, 6 for Diels-Alder).
        conditions (str): "thermal" or "photochemical".

    Returns:
        dict: {"electron class", "allowed", "mode", "example"}.
    """
    kind = pick(("electrocyclic", "cycloaddition", "sigmatropic"), reaction, "reaction")
    e = integer(electrons, "electrons", minimum=2, maximum=20)
    if e % 2:
        raise ToolboxError("Pericyclic reactions involve an even number of electrons.")
    heat = pick(("thermal", "photochemical"), conditions, "conditions") == "thermal"
    four_n_plus_2 = e % 4 == 2
    cls = "4n + 2" if four_n_plus_2 else "4n"
    if kind == "electrocyclic":
        mode = "disrotatory" if four_n_plus_2 == heat else "conrotatory"
        return {"electron class": cls, "allowed": True, "mode": mode,
                "example": "hexatriene → cyclohexadiene is disrotatory when heated" if e == 6 else
                "butadiene → cyclobutene is conrotatory when heated" if e == 4 else None}
    if kind == "cycloaddition":
        allowed_supra = four_n_plus_2 == heat
        return {"electron class": cls, "allowed": True, "mode": "suprafacial-suprafacial" if allowed_supra else
                "needs suprafacial-antarafacial (rare) - suprafacial-suprafacial is forbidden",
                "suprafacial-suprafacial allowed": allowed_supra,
                "example": "Diels-Alder [4+2] goes on heating" if e == 6 else ("[2+2] needs light" if e == 4 else None)}
    mode = "suprafacial" if four_n_plus_2 == heat else "antarafacial"
    return {"electron class": cls, "allowed": True, "mode": mode,
            "example": "[1,5]-hydrogen shifts are suprafacial on heating" if e == 6 else None}


@chemistry_operation("university", "Organic", 'aromaticity(6)')
def aromaticity(pi_electrons, cyclic=True, planar=True, conjugated=True):
    """
    Hückel's rule: a cyclic, planar, fully conjugated molecule is aromatic with 4n + 2 π electrons (2, 6, 10, 14 ...)
    and antiaromatic with 4n (4, 8 ...); otherwise it is non-aromatic. Benzene 6, pyridine 6, furan 6,
    cyclopentadienyl anion 6, cyclooctatetraene 8 (it bends to escape antiaromaticity).

    Inputs:
        pi_electrons (int): π electrons in the ring.
        cyclic (bool):      Is it a ring?
        planar (bool):      Is it flat?
        conjugated (bool):  Is every ring atom part of the π system (no sp³ ring atom)?

    Returns:
        dict: {"verdict", "n", "reason"}.
    """
    e = integer(pi_electrons, "pi_electrons", minimum=0, maximum=50)
    if not (cyclic and planar and conjugated):
        missing = [w for w, ok in (("cyclic", cyclic), ("planar", planar), ("fully conjugated", conjugated)) if not ok]
        return {"verdict": "non-aromatic", "n": None, "reason": "not " + ", ".join(missing)}
    if e % 4 == 2:
        return {"verdict": "aromatic", "n": (e - 2) // 4, "reason": f"{e} = 4n + 2 with n = {(e - 2) // 4}"}
    if e % 4 == 0 and e:
        return {"verdict": "antiaromatic", "n": e // 4, "reason": f"{e} = 4n with n = {e // 4}"}
    return {"verdict": "non-aromatic", "n": None, "reason": "an odd number of π electrons (a radical or ion count is off)"}
