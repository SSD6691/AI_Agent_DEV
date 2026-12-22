"""
toolbox/chemistry/elements.py

The periodic table: all 118 elements with their place (period, group, block), category, ground-state electron
configuration, standard atomic weight, electronegativity, first ionisation energy, covalent radius, density,
isotopes and state at room temperature.

Data sources:
    - names and symbols: IUPAC (British spellings: aluminium, caesium, sulfur);
    - atomic weights, densities, covalent radii and isotope abundances: the `periodictable` package (NIST and IUPAC
      data; https://periodictable.readthedocs.io). If it is not installed, typed-in IUPAC 2021 abridged atomic
      weights are used for the first 56 elements and a few common heavy ones;
    - Pauling electronegativities: CRC Handbook / WebElements values;
    - first ionisation energies: the NIST Atomic Spectra Database (rounded to 0.001 eV);
    - electron configurations: the Madelung (aufbau) order with the 20 known exceptions (Cr, Cu, Nb, Mo, Ru, Rh,
      Pd, Ag, La, Ce, Gd, Pt, Au, Ac, Th, Pa, U, Np, Cm, Lr).

Operations (subject "chemistry"):
    element_info(element)               everything about one element
    atom_particles(element, mass_number, charge)   protons, neutrons, electrons
    elements_in(group / period / block / category) a list of elements
    electron_configuration(element, charge)        full and noble-gas forms, orbital boxes, unpaired electrons
    periodic_trends(elements)           compare electronegativity, ionisation energy and radius
    average_atomic_mass(isotopes)       from isotope masses and abundances
    isotopes_of(element)                natural isotopes and abundances
"""

import math
import re
from functools import lru_cache

from ..errors import ToolboxError
from ._base import chemistry_operation, integer, number, number_list, text, tidy

SYMBOLS = ("H He Li Be B C N O F Ne Na Mg Al Si P S Cl Ar K Ca Sc Ti V Cr Mn Fe Co Ni Cu Zn Ga Ge As Se Br Kr "
           "Rb Sr Y Zr Nb Mo Tc Ru Rh Pd Ag Cd In Sn Sb Te I Xe Cs Ba La Ce Pr Nd Pm Sm Eu Gd Tb Dy Ho Er Tm Yb "
           "Lu Hf Ta W Re Os Ir Pt Au Hg Tl Pb Bi Po At Rn Fr Ra Ac Th Pa U Np Pu Am Cm Bk Cf Es Fm Md No Lr Rf "
           "Db Sg Bh Hs Mt Ds Rg Cn Nh Fl Mc Lv Ts Og").split()
NAMES = ("Hydrogen Helium Lithium Beryllium Boron Carbon Nitrogen Oxygen Fluorine Neon Sodium Magnesium Aluminium "
         "Silicon Phosphorus Sulfur Chlorine Argon Potassium Calcium Scandium Titanium Vanadium Chromium Manganese "
         "Iron Cobalt Nickel Copper Zinc Gallium Germanium Arsenic Selenium Bromine Krypton Rubidium Strontium "
         "Yttrium Zirconium Niobium Molybdenum Technetium Ruthenium Rhodium Palladium Silver Cadmium Indium Tin "
         "Antimony Tellurium Iodine Xenon Caesium Barium Lanthanum Cerium Praseodymium Neodymium Promethium "
         "Samarium Europium Gadolinium Terbium Dysprosium Holmium Erbium Thulium Ytterbium Lutetium Hafnium "
         "Tantalum Tungsten Rhenium Osmium Iridium Platinum Gold Mercury Thallium Lead Bismuth Polonium Astatine "
         "Radon Francium Radium Actinium Thorium Protactinium Uranium Neptunium Plutonium Americium Curium "
         "Berkelium Californium Einsteinium Fermium Mendelevium Nobelium Lawrencium Rutherfordium Dubnium "
         "Seaborgium Bohrium Hassium Meitnerium Darmstadtium Roentgenium Copernicium Nihonium Flerovium Moscovium "
         "Livermorium Tennessine Oganesson").split()
ALIASES = {"aluminum": "Al", "cesium": "Cs", "sulphur": "S"}

# Pauling electronegativity (None: not measured, e.g. He, Ne, Ar)
ELECTRONEGATIVITY = dict(zip(SYMBOLS, [
    2.20, None, 0.98, 1.57, 2.04, 2.55, 3.04, 3.44, 3.98, None, 0.93, 1.31, 1.61, 1.90, 2.19, 2.58, 3.16, None,
    0.82, 1.00, 1.36, 1.54, 1.63, 1.66, 1.55, 1.83, 1.88, 1.91, 1.90, 1.65, 1.81, 2.01, 2.18, 2.55, 2.96, 3.00,
    0.82, 0.95, 1.22, 1.33, 1.6, 2.16, 1.9, 2.2, 2.28, 2.20, 1.93, 1.69, 1.78, 1.96, 2.05, 2.1, 2.66, 2.60,
    0.79, 0.89, 1.10, 1.12, 1.13, 1.14, 1.13, 1.17, 1.2, 1.2, 1.1, 1.22, 1.23, 1.24, 1.25, 1.1, 1.27,
    1.3, 1.5, 2.36, 1.9, 2.2, 2.20, 2.28, 2.54, 2.00, 1.62, 2.33, 2.02, 2.0, 2.2, 2.2,
    0.7, 0.9, 1.1, 1.3, 1.5, 1.38, 1.36, 1.28, 1.3, 1.3, 1.3, 1.3, 1.3, 1.3, 1.3, 1.3, 1.3]))

# first ionisation energy in eV (NIST ASD), for the elements where it is well measured
IONISATION = {
    "H": 13.598, "He": 24.587, "Li": 5.392, "Be": 9.323, "B": 8.298, "C": 11.260, "N": 14.534, "O": 13.618,
    "F": 17.423, "Ne": 21.565, "Na": 5.139, "Mg": 7.646, "Al": 5.986, "Si": 8.152, "P": 10.487, "S": 10.360,
    "Cl": 12.968, "Ar": 15.760, "K": 4.341, "Ca": 6.113, "Sc": 6.561, "Ti": 6.828, "V": 6.746, "Cr": 6.767,
    "Mn": 7.434, "Fe": 7.902, "Co": 7.881, "Ni": 7.640, "Cu": 7.726, "Zn": 9.394, "Ga": 5.999, "Ge": 7.900,
    "As": 9.789, "Se": 9.752, "Br": 11.814, "Kr": 14.000, "Rb": 4.177, "Sr": 5.695, "Y": 6.217, "Zr": 6.634,
    "Nb": 6.759, "Mo": 7.092, "Ru": 7.360, "Rh": 7.459, "Pd": 8.337, "Ag": 7.576, "Cd": 8.994, "In": 5.786,
    "Sn": 7.344, "Sb": 8.608, "Te": 9.010, "I": 10.451, "Xe": 12.130, "Cs": 3.894, "Ba": 5.212, "La": 5.577,
    "Ce": 5.539, "Hf": 6.825, "Ta": 7.550, "W": 7.864, "Re": 7.834, "Os": 8.438, "Ir": 8.967, "Pt": 8.959,
    "Au": 9.226, "Hg": 10.438, "Tl": 6.108, "Pb": 7.417, "Bi": 7.286, "Po": 8.414, "Rn": 10.749, "Fr": 4.073,
    "Ra": 5.278, "Ac": 5.380, "Th": 6.307, "U": 6.194, "Pu": 6.026,
}

# typed-in IUPAC 2021 abridged standard atomic weights, used only without the periodictable package
FALLBACK_MASS = dict(zip(SYMBOLS[:56], [
    1.008, 4.0026, 6.94, 9.0122, 10.81, 12.011, 14.007, 15.999, 18.998, 20.180, 22.990, 24.305, 26.982, 28.085,
    30.974, 32.06, 35.45, 39.95, 39.098, 40.078, 44.956, 47.867, 50.942, 51.996, 54.938, 55.845, 58.933, 58.693,
    63.546, 65.38, 69.723, 72.630, 74.922, 78.971, 79.904, 83.798, 85.468, 87.62, 88.906, 91.224, 92.906, 95.95,
    97.0, 101.07, 102.91, 106.42, 107.87, 112.41, 114.82, 118.71, 121.76, 127.60, 126.90, 131.29, 132.91,
    137.33]))
FALLBACK_MASS.update({"La": 138.91, "Ce": 140.12, "W": 183.84, "Pt": 195.08, "Au": 196.97, "Hg": 200.59,
                      "Pb": 207.2, "Bi": 208.98, "Rn": 222.0, "Ra": 226.0, "Th": 232.04, "U": 238.03, "Pu": 244.0})

GASES = {"H", "N", "O", "F", "Cl", "He", "Ne", "Ar", "Kr", "Xe", "Rn"}
LIQUIDS = {"Br", "Hg"}
METALLOIDS = {"B", "Si", "Ge", "As", "Sb", "Te"}
OTHER_NONMETALS = {"H", "C", "N", "O", "P", "S", "Se"}
HALOGENS = {"F", "Cl", "Br", "I", "At", "Ts"}
NOBLE = {"He", "Ne", "Ar", "Kr", "Xe", "Rn", "Og"}

MADELUNG = ["1s", "2s", "2p", "3s", "3p", "4s", "3d", "4p", "5s", "4d", "5p", "6s", "4f", "5d", "6p", "7s", "5f",
            "6d", "7p"]
CAPACITY = {"s": 2, "p": 6, "d": 10, "f": 14}
NOBLE_CORES = [(2, "He"), (10, "Ne"), (18, "Ar"), (36, "Kr"), (54, "Xe"), (86, "Rn")]
# ground states that break the simple aufbau order (written after the noble-gas core)
EXCEPTIONS = {
    "Cr": "3d5 4s1", "Cu": "3d10 4s1", "Nb": "4d4 5s1", "Mo": "4d5 5s1", "Ru": "4d7 5s1", "Rh": "4d8 5s1",
    "Pd": "4d10", "Ag": "4d10 5s1", "La": "5d1 6s2", "Ce": "4f1 5d1 6s2", "Gd": "4f7 5d1 6s2",
    "Pt": "4f14 5d9 6s1", "Au": "4f14 5d10 6s1", "Ac": "6d1 7s2", "Th": "6d2 7s2", "Pa": "5f2 6d1 7s2",
    "U": "5f3 6d1 7s2", "Np": "5f4 6d1 7s2", "Cm": "5f7 6d1 7s2", "Lr": "5f14 7s2 7p1",
}
SUPER = str.maketrans("0123456789", "⁰¹²³⁴⁵⁶⁷⁸⁹")


@lru_cache(maxsize=1)
def _periodictable():
    """
    The periodictable package, if installed.

    Inputs:
        None.

    Returns:
        module | None: The package, or None.
    """
    try:
        import periodictable
        return periodictable
    except ImportError:                          # the typed-in fallback is used
        return None


def lookup(element):
    """
    Find an element by symbol, name or atomic number.

    Inputs:
        element (str | int): "Fe", "iron", 26 or "26".

    Returns:
        int: The atomic number Z.

    Raises:
        ToolboxError: If nothing matches.
    """
    if isinstance(element, bool):
        raise ToolboxError(f"Unknown element {element!r}.")
    if isinstance(element, int):
        if 1 <= element <= 118:
            return element
        raise ToolboxError("The atomic number must be from 1 to 118.")
    word = text(element, "element").strip()
    if word.isdigit():
        return lookup(int(word))
    if word in SYMBOLS:
        return SYMBOLS.index(word) + 1
    lower = word.lower()
    if lower in ALIASES:
        return SYMBOLS.index(ALIASES[lower]) + 1
    for i, (sym, name) in enumerate(zip(SYMBOLS, NAMES)):
        if lower in (sym.lower(), name.lower()):
            return i + 1
    raise ToolboxError(f"Unknown element '{element}'. Give a symbol (Fe), a name (iron) or an atomic number (26).")


def symbol(z):
    """
    The symbol of atomic number z.

    Inputs:
        z (int): 1-118.

    Returns:
        str: The symbol.
    """
    return SYMBOLS[z - 1]


def atomic_mass(sym):
    """
    The standard atomic weight of an element (g/mol).

    Inputs:
        sym (str): The symbol.

    Returns:
        float: The atomic weight.

    Raises:
        ToolboxError: If no mass is known (only without the periodictable package).
    """
    pt = _periodictable()
    if pt is not None:
        mass = getattr(pt, sym).mass
        if mass:
            return float(mass)
    if sym in FALLBACK_MASS:
        return FALLBACK_MASS[sym]
    raise ToolboxError(f"No atomic mass for {sym} (install the 'periodictable' package for all 118 elements).")


def position(z):
    """
    Period, group (1-18, None for the f-block) and block of an element in the 18-column table (La-Yb and Ac-No in
    the f-block; Lu and Lr in group 3, the IUPAC arrangement).

    Inputs:
        z (int): Atomic number.

    Returns:
        tuple[int, int | None, str]: (period, group, block).
    """
    starts = [1, 3, 11, 19, 37, 55, 87, 119]
    period = next(p for p in range(1, 8) if starts[p - 1] <= z < starts[p])
    k = z - starts[period - 1]                     # 0-based position in the period
    if period == 1:
        return 1, (1 if z == 1 else 18), "s"
    if period in (2, 3):
        return period, (k + 1 if k < 2 else k + 11), ("s" if k < 2 else "p")
    if period in (4, 5):
        group = k + 1
        return period, group, ("s" if k < 2 else ("d" if k < 12 else "p"))
    # periods 6 and 7: 2 s, 14 f, 10 d (from Lu/Lr), 6 p
    if k < 2:
        return period, k + 1, "s"
    if k < 16:
        return period, None, "f"
    return period, k - 13, ("d" if k < 26 else "p")


def category(z):
    """
    The usual category of an element (alkali metal, halogen, lanthanide, ...).

    Inputs:
        z (int): Atomic number.

    Returns:
        str: The category.
    """
    sym = symbol(z)
    period, group, block = position(z)
    if sym in NOBLE:
        return "noble gas"
    if sym in HALOGENS:
        return "halogen"
    if sym in METALLOIDS:
        return "metalloid"
    if sym in OTHER_NONMETALS:
        return "nonmetal"
    if group == 1:
        return "alkali metal"
    if group == 2:
        return "alkaline earth metal"
    if 57 <= z <= 70 or z == 71:
        return "lanthanide"
    if 89 <= z <= 103:
        return "actinide"
    if block == "d":
        return "transition metal"
    return "post-transition metal"


def configuration(z):
    """
    The ground-state electron configuration as a list of (subshell, electrons).

    Inputs:
        z (int): Atomic number (or the electron count of an ion, see electron_configuration).

    Returns:
        list[tuple[str, int]]: Subshells in Madelung order.
    """
    sym = symbol(z) if 1 <= z <= 118 else None
    if sym in EXCEPTIONS:
        core_z, core = max((c for c in NOBLE_CORES if c[0] < z), key=lambda c: c[0])
        result = configuration(core_z)
        for part in EXCEPTIONS[sym].split():
            result.append((part[:2], int(part[2:])))
        order = {s: i for i, s in enumerate(MADELUNG)}
        return sorted(result, key=lambda p: order[p[0]])
    left, result = z, []
    for sub in MADELUNG:
        if left <= 0:
            break
        take = min(CAPACITY[sub[1]], left)
        result.append((sub, take))
        left -= take
    return result


def _config_text(parts, short_from=0):
    """
    Write a configuration like 1s² 2s² 2p⁶, optionally after a noble-gas core.

    Inputs:
        parts (list[tuple]): (subshell, electrons).
        short_from (int):    Electrons in the core to abbreviate (0 = none).

    Returns:
        str: The text.
    """
    core = next((sym for n, sym in NOBLE_CORES if n == short_from), None)
    core_subshells = {sub for sub, _ in configuration(short_from)} if core else set()
    shown = [f"{sub}{str(count).translate(SUPER)}" for sub, count in parts if sub not in core_subshells]
    return " ".join(([f"[{core}]"] if core else []) + shown)


@chemistry_operation("middle", "Atoms and molecules", 'element_info("Fe")')
def element_info(element):
    """
    Everything about one element: atomic number, symbol, name, period, group, block, category, standard atomic
    weight, electron configuration, valence electrons, electronegativity, first ionisation energy, covalent radius,
    density and state at 25 °C.

    Inputs:
        element (str | int): Symbol, name or atomic number, e.g. "Fe", "iron", 26.

    Returns:
        dict: The element's data.
    """
    z = lookup(element)
    sym = symbol(z)
    period, group, block = position(z)
    parts = sorted(configuration(z), key=lambda p: (int(p[0][0]), "spdf".index(p[0][1])))
    core = max((n for n, _ in NOBLE_CORES if n < z), default=0)
    pt = _periodictable()
    info = {"atomic number": z, "symbol": sym, "name": NAMES[z - 1], "period": period, "group": group, "block": block,
            "category": category(z), "atomic weight (g/mol)": None, "electron configuration": _config_text(parts),
            "short configuration": _config_text(parts, core), "valence electrons": _valence(z),
            "electronegativity (Pauling)": ELECTRONEGATIVITY.get(sym), "first ionisation energy (eV)": IONISATION.get(sym),
            "state at 25 °C": "gas" if sym in GASES else ("liquid" if sym in LIQUIDS else "solid"),
            "metal": category(z) not in ("nonmetal", "halogen", "noble gas", "metalloid")}
    try:
        info["atomic weight (g/mol)"] = atomic_mass(sym)
    except ToolboxError:
        pass
    if pt is not None:
        el = getattr(pt, sym)
        radius = getattr(el, "covalent_radius", None)
        density = getattr(el, "density", None)
        info["covalent radius (pm)"] = radius * 100 if radius else None
        info["density (g/cm³)"] = density if density else None
    if z > 103:
        info["note"] = "superheavy: made a few atoms at a time; properties are predictions"
    return tidy(info, 6)


def _valence(z):
    """
    Valence electrons: s + p electrons of the outer shell for main-group elements; outer s + (n-1)d for the d block.

    Inputs:
        z (int): Atomic number.

    Returns:
        int: The count.
    """
    period, group, block = position(z)
    if group is None:
        return None
    if block in ("s", "p"):
        return group if group <= 2 else (2 if z == 2 else group - 10)
    return group


@chemistry_operation("middle", "Atoms and molecules", 'atom_particles("Cl", 37)')
def atom_particles(element, mass_number=None, charge=0):
    """
    Protons, neutrons and electrons in an atom or ion: protons = Z, neutrons = A - Z, electrons = Z - charge.

    Inputs:
        element (str | int):     The element.
        mass_number (int | None): A (default: the most common isotope's, or the rounded atomic weight).
        charge (int):            Ion charge, e.g. -1 for Cl⁻ (default 0).

    Returns:
        dict: {"symbol", "protons", "neutrons", "electrons", "mass number", "notation"}.
    """
    z = lookup(element)
    sym = symbol(z)
    q = integer(charge, "charge", minimum=-8, maximum=z)
    if mass_number is None:
        a = _most_common_isotope(sym)
    else:
        a = integer(mass_number, "mass_number", minimum=z, maximum=3 * z + 10)
    charge_text = "" if q == 0 else (f"{abs(q) if abs(q) > 1 else ''}{'+' if q > 0 else '-'}")
    return {"symbol": sym, "protons": z, "neutrons": a - z, "electrons": z - q, "mass number": a,
            "notation": f"{sym}-{a}{charge_text}"}


def _most_common_isotope(sym):
    """
    Mass number of the most abundant natural isotope (or the rounded atomic weight).

    Inputs:
        sym (str): The symbol.

    Returns:
        int: A.
    """
    pt = _periodictable()
    if pt is not None:
        best = max(((iso.isotope, iso.abundance) for iso in getattr(pt, sym) if iso.abundance), key=lambda x: x[1],
                   default=None)
        if best:
            return int(best[0])
    try:
        return int(round(atomic_mass(sym)))
    except ToolboxError:
        return 2 * lookup(sym)


@chemistry_operation("middle", "Atoms and molecules", 'elements_in(group=17)')
def elements_in(group=None, period=None, block=None, category_name=None):
    """
    List the elements of a group (1-18), a period (1-7), a block (s, p, d, f) or a category ("halogen",
    "noble gas", "alkali metal", "transition metal", "lanthanide", ...). Several filters combine.

    Inputs:
        group (int | None):         1-18.
        period (int | None):        1-7.
        block (str | None):         "s", "p", "d" or "f".
        category_name (str | None): A category name.

    Returns:
        dict: {"count", "elements": [{"Z", "symbol", "name"}]}.
    """
    if group is None and period is None and block is None and category_name is None:
        raise ToolboxError("Give a group, period, block or category.")
    g = integer(group, "group", minimum=1, maximum=18) if group is not None else None
    p = integer(period, "period", minimum=1, maximum=7) if period is not None else None
    b = text(block, "block").lower() if block is not None else None
    c = text(category_name, "category_name").lower().strip() if category_name is not None else None
    rows = []
    for z in range(1, 119):
        per, grp, blk = position(z)
        if (g and grp != g) or (p and per != p) or (b and blk != b) or (c and c not in (category(z), category(z) + "s",
                                                                                      category(z) + "es")):
            continue
        rows.append({"Z": z, "symbol": symbol(z), "name": NAMES[z - 1]})
    if not rows:
        raise ToolboxError("No element matches those filters.")
    return {"count": len(rows), "elements": rows}


@chemistry_operation("high", "Atomic structure", 'electron_configuration("Fe", charge=3)')
def electron_configuration(element, charge=0):
    """
    Ground-state electron configuration of an atom or ion: full and noble-gas forms, the orbital-box diagram of
    the outer subshells (Hund's rule), unpaired electrons and the quantum numbers (n, l, mₗ, mₛ) of the last
    electron added. Transition-metal cations lose their outer s electrons first (Fe³⁺ is [Ar] 3d⁵).

    Inputs:
        element (str | int): The element.
        charge (int):        Ion charge (default 0).

    Returns:
        dict: {"species", "electrons", "configuration", "short configuration", "orbital boxes", "unpaired electrons",
        "magnetism", "last electron quantum numbers"}.
    """
    z = lookup(element)
    q = integer(charge, "charge", minimum=-4, maximum=z - 1 if z > 1 else 0)
    if z == 1 and q == 1:
        raise ToolboxError("H⁺ has no electrons.")
    parts = [list(p) for p in configuration(z)]
    if q > 0:                                       # remove from the highest n first (s before d), then p
        for _ in range(q):
            target = max((i for i, (sub, n) in enumerate(parts) if n > 0),
                         key=lambda i: (int(parts[i][0][0]), "spdf".index(parts[i][0][1])))
            parts[target][1] -= 1
        parts = [p for p in parts if p[1] > 0]
    elif q < 0:
        parts = [list(p) for p in configuration(z - q)] if z - q <= 118 else parts
    electrons = z - q
    order = {s: i for i, s in enumerate(MADELUNG)}
    parts.sort(key=lambda p: (int(p[0][0]), "spdf".index(p[0][1])))
    core = max((n for n, _ in NOBLE_CORES if n <= electrons and _is_core(parts, n)), default=0)
    core_subshells = {sub for sub, _ in configuration(core)} if core else set()
    boxes, unpaired = {}, 0
    for sub, n in parts:
        orbitals = CAPACITY[sub[1]] // 2
        up = min(n, orbitals)
        down = n - up
        row = ["↑↓" if i < down else ("↑" if i < up else "_") for i in range(orbitals)]
        unpaired += up - down
        boxes[sub] = " ".join(f"[{b}]" for b in row)
    outer = {k: v for k, v in boxes.items() if k not in core_subshells} or boxes
    last_sub, last_n = max(((sub, n) for sub, n in parts), key=lambda p: order.get(p[0], 0))
    l_value = "spdf".index(last_sub[1])
    orbitals = 2 * l_value + 1
    index = (last_n - 1) % orbitals
    ml = list(range(-l_value, l_value + 1))[index]
    ms = "+1/2" if last_n <= orbitals else "-1/2"
    text_parts = [tuple(p) for p in parts]
    sym = symbol(z)
    species = sym + ("" if q == 0 else (f"{abs(q) if abs(q) > 1 else ''}{'+' if q > 0 else '-'}"))
    return {"species": species, "electrons": electrons, "configuration": _config_text(text_parts),
            "short configuration": _config_text(text_parts, core),
            "orbital boxes": dict(list(outer.items())[-4:]), "unpaired electrons": unpaired,
            "magnetism": "paramagnetic" if unpaired else "diamagnetic",
            "last electron quantum numbers": {"n": int(last_sub[0]), "l": l_value, "m_l": ml, "m_s": ms}}


def _is_core(parts, n):
    """
    Whether a configuration contains the complete noble-gas core of n electrons.

    Inputs:
        parts (list): (subshell, electrons) pairs.
        n (int):      Core size (2, 10, 18, 36, 54 or 86).

    Returns:
        bool: True if every subshell of that core is full.
    """
    if n == 0:
        return True
    have = {sub: count for sub, count in parts}
    return all(have.get(sub, 0) == count for sub, count in configuration(n))


@chemistry_operation("high", "Atomic structure", 'periodic_trends(["Na", "Mg", "Al", "Si", "P", "S", "Cl"])')
def periodic_trends(elements):
    """
    Compare elements by electronegativity, first ionisation energy and covalent radius, each sorted from highest
    to lowest - across a period electronegativity and ionisation energy rise and radius shrinks; down a group the
    opposite.

    Inputs:
        elements (list[str]): 2-30 elements.

    Returns:
        dict: {"table": [{"symbol", "electronegativity", "ionisation energy (eV)", "covalent radius (pm)"}],
        "most electronegative", "largest", "order by electronegativity", "order by ionisation energy", "order by radius"}.
    """
    if not isinstance(elements, (list, tuple)) or not 2 <= len(elements) <= 30:
        raise ToolboxError("'elements' must be a list of 2-30 elements.")
    rows = []
    for e in elements:
        info = element_info(e)
        rows.append({"symbol": info["symbol"], "electronegativity": info["electronegativity (Pauling)"],
                     "ionisation energy (eV)": info["first ionisation energy (eV)"],
                     "covalent radius (pm)": info.get("covalent radius (pm)")})

    def order(key):
        """
        Symbols sorted by a property, highest first (unknown values left out).

        Inputs:
            key (str): The property.

        Returns:
            list[str]: Symbols.
        """
        known = [r for r in rows if r[key] is not None]
        return [r["symbol"] for r in sorted(known, key=lambda r: -r[key])]

    by_en, by_r = order("electronegativity"), order("covalent radius (pm)")
    return {"table": rows, "order by electronegativity": by_en, "order by ionisation energy": order("ionisation energy (eV)"),
            "order by radius": by_r, "most electronegative": by_en[0] if by_en else None,
            "largest": by_r[0] if by_r else None}


@chemistry_operation("high", "Atomic structure", 'average_atomic_mass([[34.96885, 75.76], [36.96590, 24.24]])')
def average_atomic_mass(isotopes):
    """
    Relative atomic mass from isotopes: the abundance-weighted average Σ mᵢ xᵢ (chlorine: 35.45).

    Inputs:
        isotopes (list[[mass, abundance]]): Isotope masses (u) and abundances (% or fractions).

    Returns:
        dict: {"average mass (u)", "abundances normalised"}.
    """
    if not isinstance(isotopes, (list, tuple)) or not isotopes:
        raise ToolboxError("'isotopes' must be a list of [mass, abundance].")
    rows = [number_list(i, "isotope", minimum=2, maximum=2) for i in isotopes]
    total = sum(a for _, a in rows)
    if total <= 0 or any(a < 0 or m <= 0 for m, a in rows):
        raise ToolboxError("Masses must be positive and abundances not negative.")
    return tidy({"average mass (u)": sum(m * a for m, a in rows) / total,
                 "abundances normalised": [a / total for _, a in rows]}, 8)


@chemistry_operation("high", "Atomic structure", 'isotopes_of("Cl")')
def isotopes_of(element):
    """
    The natural isotopes of an element with their masses and abundances (needs the periodictable package).

    Inputs:
        element (str | int): The element.

    Returns:
        dict: {"element", "isotopes": [{"mass number", "mass (u)", "abundance (%)"}], "radioactive only"}.
    """
    z = lookup(element)
    sym = symbol(z)
    pt = _periodictable()
    if pt is None:
        raise ToolboxError("Isotope data needs the 'periodictable' package.")
    rows = [{"mass number": int(iso.isotope), "mass (u)": float(iso.mass), "abundance (%)": float(iso.abundance)}
            for iso in getattr(pt, sym) if iso.abundance]
    return tidy({"element": sym, "isotopes": rows, "radioactive only": not rows}, 8)
