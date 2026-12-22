"""
toolbox/chemistry/formula.py

Chemical formulas: a small, safe reader (it never runs code) and the "Quantities" group of the study roadmap.

Formulas the reader understands:
    H2O, Ca(OH)2, Al2(SO4)3, K4[Fe(CN)6]          brackets () and [] nest
    CuSO4.5H2O, CuSO4·5H2O, CuSO4*5H2O            hydrates (a number in front multiplies that part)
    SO4^2-, SO4{2-}, Fe+3, Fe3+, NH4+, MnO4-, e-   charges at the end: a number before the sign is the charge for
                                                  one-element ions (Fe3+ is Fe³⁺, O2- is oxide) and for common
                                                  ions typed run together (SO42-, PO43-); otherwise write SO4^2-
    H2O(l), NaCl(aq), CO2(g), C(s)                 a state at the end is kept separately
    Ph and other abbreviations are not read; write the atoms out.

Helpers for the other chemistry modules:
    parse_formula(text)  -> Formula(counts, charge, state, text)
    formula_mass(counts) -> g/mol
    pretty(counts, charge) -> "SO₄²⁻"; pretty_text("Ca(OH)2") -> "Ca(OH)₂" (as typed)

Operations:
    molar_mass(formula)                          mass, and the percentage of each element
    mole_conversions(formula, mass / moles / particles / gas volume)
    empirical_formula(composition, molar_mass)   empirical and molecular formulas from % or grams
    combustion_analysis(sample, CO2, H2O, molar_mass)   C, H, O content from burning a compound
"""

import math
import re
from collections import Counter, namedtuple
from fractions import Fraction

from ..errors import ToolboxError
from ._base import chemistry_operation, number, positive, text, tidy
from .elements import SYMBOLS, atomic_mass, lookup

Formula = namedtuple("Formula", "counts charge state text")

MAX_FORMULA = 200
STATE = re.compile(r"\((s|l|g|aq|cr)\)$", re.IGNORECASE)
SUB = str.maketrans("0123456789", "₀₁₂₃₄₅₆₇₈₉")
SUP = str.maketrans("0123456789+-", "⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻")
# polyatomic ions often typed with the charge run on to the last count
PLAIN_IONS = {"SO42-": ("SO4", -2), "SO32-": ("SO3", -2), "CO32-": ("CO3", -2), "PO43-": ("PO4", -3),
              "HPO42-": ("HPO4", -2), "CrO42-": ("CrO4", -2), "Cr2O72-": ("Cr2O7", -2), "C2O42-": ("C2O4", -2),
              "S2O32-": ("S2O3", -2), "SiO32-": ("SiO3", -2), "MnO42-": ("MnO4", -2), "AsO43-": ("AsO4", -3),
              "BO33-": ("BO3", -3), "S4O62-": ("S4O6", -2), "O22-": ("O2", -2)}
UNICODE_DIGITS = str.maketrans("₀₁₂₃₄₅₆₇₈₉⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻", "01234567890123456789+-")


def _split_charge(source):
    """
    Take the charge off the end of a formula.

    Inputs:
        source (str): The formula without its state.

    Returns:
        tuple[str, int]: (formula, charge).
    """
    for pattern in (r"\^\(?(\d*)([+-])\)?$", r"\{(\d*)([+-])\}$", r"\s+(\d*)([+-])$"):
        match = re.search(pattern, source)
        if match:
            size = int(match.group(1) or 1)
            return source[:match.start()], size if match.group(2) == "+" else -size
    match = re.search(r"([+-])(\d+)$", source)              # Fe+3
    if match and source[:match.start()]:
        size = int(match.group(2))
        return source[:match.start()], size if match.group(1) == "+" else -size
    if source in PLAIN_IONS:                                # SO42-, PO43- ... typed without ^
        return PLAIN_IONS[source]
    match = re.search(r"(\d*)([+-]+)$", source)             # Fe3+, O2-, NH4+, MnO4-, e-, Fe++
    if match:
        signs, digits = match.group(2), match.group(1)
        if len(set(signs)) != 1:
            raise ToolboxError(f"Cannot read the charge in '{source}'.")
        sign = 1 if signs[0] == "+" else -1
        before = source[:match.start()]
        if digits and len(signs) == 1 and re.fullmatch(r"[A-Z][a-z]?", before):
            return before, sign * int(digits)                # a single-element ion: Fe3+ is Fe³⁺
        return source[:match.start(2)], sign * len(signs)    # NH4+ is NH₄⁺; Fe++ is Fe²⁺
    return source, 0


def parse_formula(formula):
    """
    Read a chemical formula into element counts, charge and state (never runs code).

    Inputs:
        formula (str): For example "Ca(OH)2", "CuSO4.5H2O", "SO4^2-", "Fe3+", "H2O(l)", "e-".

    Returns:
        Formula: (counts: Counter of symbols, charge: int, state: str | None, text: str).

    Raises:
        ToolboxError: If the text is not a formula (unknown element, unbalanced brackets ...).
    """
    source = text(formula, "formula").translate(UNICODE_DIGITS).strip()
    if len(source) > MAX_FORMULA:
        raise ToolboxError(f"That formula is too long (at most {MAX_FORMULA} characters).")
    state = None
    match = STATE.search(source)
    if match:
        state = match.group(1).lower()
        source = source[:match.start()].strip()
    body, charge = _split_charge(source)
    body = body.strip()
    if body in ("e", ""):
        if body == "e" and charge == -1:
            return Formula(Counter(), -1, state, formula)
        raise ToolboxError(f"'{formula}' is not a formula.")
    counts = Counter()
    for part in re.split(r"[.·*•]", body):
        part = part.strip()
        if not part:
            raise ToolboxError(f"Cannot read '{formula}': an empty part around a dot.")
        lead = re.match(r"^(\d+)", part)
        times = int(lead.group(1)) if lead else 1
        inner = part[lead.end():] if lead else part
        for key, value in _parse_group(inner, formula).items():
            counts[key] += value * times
    if not counts:
        raise ToolboxError(f"'{formula}' has no elements.")
    return Formula(counts, charge, state, formula)


def _parse_group(source, original):
    """
    Read one formula part with nested brackets.

    Inputs:
        source (str):   The part, e.g. "Al2(SO4)3".
        original (str): The whole formula, for error messages.

    Returns:
        Counter: Element counts.
    """
    stack = [Counter()]
    i = 0
    closers = {")": "(", "]": "["}
    opened = []
    while i < len(source):
        ch = source[i]
        if ch in "([":
            stack.append(Counter())
            opened.append(ch)
            i += 1
        elif ch in ")]":
            if not opened or opened[-1] != closers[ch]:
                raise ToolboxError(f"Unbalanced brackets in '{original}'.")
            opened.pop()
            group = stack.pop()
            i += 1
            match = re.match(r"\d+", source[i:])
            times = int(match.group()) if match else 1
            i += match.end() if match else 0
            for key, value in group.items():
                stack[-1][key] += value * times
        elif ch.isupper():
            match = re.match(r"[A-Z][a-z]?", source[i:])
            sym = match.group()
            if sym not in SYMBOLS and sym[0] in SYMBOLS and len(sym) == 2:
                sym = sym[0]                          # "Co" is cobalt but "CO" is carbon + oxygen; "Ca" etc. fine
            if sym not in SYMBOLS:
                raise ToolboxError(f"Unknown element '{sym}' in '{original}'.")
            i += len(sym)
            match = re.match(r"\d+", source[i:])
            count = int(match.group()) if match else 1
            i += match.end() if match else 0
            if count == 0:
                raise ToolboxError(f"A count of zero in '{original}'.")
            stack[-1][sym] += count
        elif ch.isspace():
            i += 1
        else:
            raise ToolboxError(f"Cannot read '{ch}' in '{original}' (write elements with a capital first letter).")
    if opened:
        raise ToolboxError(f"Unbalanced brackets in '{original}'.")
    return stack[0]


def formula_mass(counts):
    """
    Molar mass of a set of element counts.

    Inputs:
        counts (dict): Symbol -> count.

    Returns:
        float: g/mol.
    """
    return sum(atomic_mass(sym) * n for sym, n in counts.items())


def hill_order(counts):
    """
    Symbols in Hill order (C first, then H, then the rest alphabetically; plain alphabetical without carbon).

    Inputs:
        counts (dict): Symbol -> count.

    Returns:
        list[str]: Symbols.
    """
    keys = list(counts)
    if "C" in counts:
        return ["C"] + (["H"] if "H" in counts else []) + sorted(k for k in keys if k not in ("C", "H"))
    return sorted(keys)


def pretty_text(formula):
    """
    Write a formula as typed, with subscripts and a superscript charge: "Ca(OH)2" -> "Ca(OH)₂",
    "CuSO4.5H2O" -> "CuSO₄·5H₂O", "SO4^2-" -> "SO₄²⁻".

    Inputs:
        formula (str): The formula.

    Returns:
        str: The pretty formula.
    """
    parsed = parse_formula(formula)
    source = text(formula, "formula").translate(UNICODE_DIGITS).strip()
    source = STATE.sub("", source).strip()
    body, _ = _split_charge(source)
    parts = []
    for part in re.split(r"[.·*•]", body.strip()):
        lead = re.match(r"^\s*(\d+)", part)
        head = lead.group(1) if lead else ""
        rest = part[lead.end():] if lead else part
        parts.append(head + re.sub(r"(?<=[A-Za-z)\]])(\d+)", lambda m: m.group(1).translate(SUB), rest.strip()))
    shown = "·".join(parts)
    if parsed.charge:
        shown += (str(abs(parsed.charge)) if abs(parsed.charge) > 1 else "").translate(SUP) + ("⁺" if parsed.charge > 0 else "⁻")
    return shown + (f"({parsed.state})" if parsed.state else "")


def pretty(counts, charge=0, order=None):
    """
    Write a formula with subscripts and a superscript charge, e.g. SO₄²⁻.

    Inputs:
        counts (dict):         Symbol -> count.
        charge (int):          Charge.
        order (list | None):   Symbol order (default: the order the counts were made in).

    Returns:
        str: The formula.
    """
    keys = order or list(counts)
    body = "".join(f"{k}{str(counts[k]).translate(SUB) if counts[k] != 1 else ''}" for k in keys if counts.get(k))
    if not body and charge == -1:
        return "e⁻"
    if charge:
        body += (str(abs(charge)) if abs(charge) > 1 else "").translate(SUP) + ("⁺" if charge > 0 else "⁻")
    return body


@chemistry_operation("high", "Quantities", 'molar_mass("Ca(OH)2")')
def molar_mass(formula):
    """
    Molar mass of a compound (sum of atomic weights) and its percentage composition by mass.

    Inputs:
        formula (str): For example "H2O", "Ca(OH)2", "CuSO4.5H2O", "C6H12O6".

    Returns:
        dict: {"formula", "molar mass (g/mol)", "composition": [{"element", "atoms", "mass (g/mol)", "percent"}],
        "atoms in total"}.
    """
    parsed = parse_formula(formula)
    total = formula_mass(parsed.counts)
    order = list(dict.fromkeys(sym for sym in re.findall(r"[A-Z][a-z]?", parsed.text) if sym in parsed.counts))
    composition = [{"element": sym, "atoms": parsed.counts[sym], "mass (g/mol)": atomic_mass(sym) * parsed.counts[sym],
                    "percent": atomic_mass(sym) * parsed.counts[sym] / total * 100} for sym in order]
    return tidy({"formula": pretty_text(formula), "molar mass (g/mol)": total,
                 "composition": composition, "atoms in total": sum(parsed.counts.values())}, 7)


@chemistry_operation("high", "Quantities", 'mole_conversions("CO2", mass=11)')
def mole_conversions(formula, mass=None, moles=None, particles=None, gas_volume=None, molar_volume=22.711):
    """
    The mole concept: convert between mass (g), amount (mol), number of particles (N_A = 6.022 × 10²³ per mol)
    and, for a gas, volume (22.711 L/mol at STP, 0 °C and 1 bar; use 22.414 for 1 atm or 24.465 at 25 °C).
    Give one of them.

    Inputs:
        formula (str):            The substance.
        mass (float | None):      g.
        moles (float | None):     mol.
        particles (float | None): Molecules (or formula units).
        gas_volume (float | None): L.
        molar_volume (float):     L/mol (default 22.711).

    Returns:
        dict: {"formula", "molar mass (g/mol)", "mass (g)", "moles (mol)", "particles", "atoms", "gas volume (L)"}.
    """
    from ..physics.constants import value
    parsed = parse_formula(formula)
    m = formula_mass(parsed.counts)
    na = value("N_A")
    given = {k: v for k, v in (("mass", mass), ("moles", moles), ("particles", particles), ("gas_volume", gas_volume))
             if v is not None}
    if len(given) != 1:
        raise ToolboxError("Give exactly one of mass, moles, particles or gas_volume.")
    (kind, amount), = given.items()
    amount = positive(amount, kind, allow_zero=True)
    vm = positive(molar_volume, "molar_volume")
    n = {"mass": amount / m, "moles": amount, "particles": amount / na, "gas_volume": amount / vm}[kind]
    return tidy({"formula": pretty_text(formula), "molar mass (g/mol)": m, "mass (g)": n * m,
                 "moles (mol)": n, "particles": n * na, "atoms": n * na * sum(parsed.counts.values()),
                 "gas volume (L)": n * vm}, 7)


def _small_whole_ratio(values, tolerance=0.08, largest=8):
    """
    Turn mole ratios into the smallest whole numbers (multiplying by 2, 3 ... when a ratio ends in .5, .33 ...).

    Inputs:
        values (list[float]): Mole amounts.
        tolerance (float):    How close to a whole number counts as whole.
        largest (int):        Largest multiplier tried.

    Returns:
        list[int]: The whole-number ratio.

    Raises:
        ToolboxError: If no small whole-number ratio fits.
    """
    smallest = min(values)
    ratios = [v / smallest for v in values]
    for k in range(1, largest + 1):
        scaled = [r * k for r in ratios]
        if all(abs(s - round(s)) <= tolerance * max(1, k / 2) for s in scaled):
            return [int(round(s)) for s in scaled]
    raise ToolboxError("No small whole-number ratio fits these data (check them).")


@chemistry_operation("high", "Quantities", 'empirical_formula({"C": 40.0, "H": 6.71, "O": 53.3}, molar_mass=180.16)')
def empirical_formula(composition, molar_mass=None):
    """
    Empirical formula from a composition (percentages or grams of each element): moles = mass / atomic weight,
    divided by the smallest, scaled to whole numbers. With the molar mass, the molecular formula too
    (glucose: CH₂O → C₆H₁₂O₆).

    Inputs:
        composition (dict): Element -> % by mass or grams, e.g. {"C": 40.0, "H": 6.71, "O": 53.3}.
        molar_mass (float | None): The compound's molar mass, g/mol.

    Returns:
        dict: {"moles", "ratio", "empirical formula", "empirical mass (g/mol)", "molecular formula", "multiplier"}.
    """
    if not isinstance(composition, dict) or not composition:
        raise ToolboxError("'composition' must map elements to percentages or grams, e.g. {\"C\": 40, \"H\": 6.7}.")
    symbols, moles = [], []
    for key, amount in composition.items():
        sym = SYMBOLS[lookup(key) - 1]
        a = positive(amount, f"composition[{key}]")
        symbols.append(sym)
        moles.append(a / atomic_mass(sym))
    ratio = _small_whole_ratio(moles)
    counts = dict(zip(symbols, ratio))
    emp_mass = formula_mass(counts)
    result = {"moles": dict(zip(symbols, moles)), "ratio": counts, "empirical formula": pretty(counts, order=symbols),
              "empirical mass (g/mol)": emp_mass}
    if molar_mass is not None:
        mult = positive(molar_mass, "molar_mass") / emp_mass
        whole = round(mult)
        if whole < 1 or abs(mult - whole) > 0.05 * whole:
            raise ToolboxError(f"The molar mass is {mult:.3g} times the empirical mass - not a whole number; check it.")
        result.update({"multiplier": whole, "molecular formula": pretty({k: v * whole for k, v in counts.items()}, order=symbols)})
    return tidy(result, 6)


@chemistry_operation("high", "Quantities", 'combustion_analysis(0.2, 0.293, 0.12)')
def combustion_analysis(sample_mass, co2_mass, h2o_mass, molar_mass=None):
    """
    Combustion analysis of a compound of C, H (and O): all its carbon ends up in CO₂ and its hydrogen in H₂O;
    oxygen is what is left of the sample's mass. Gives the empirical (and molecular) formula.

    Inputs:
        sample_mass (float):        g of compound burned.
        co2_mass (float):           g of CO₂ collected.
        h2o_mass (float):           g of H₂O collected.
        molar_mass (float | None):  g/mol of the compound.

    Returns:
        dict: {"carbon (g)", "hydrogen (g)", "oxygen (g)", "empirical formula", "molecular formula"}.
    """
    sample, co2, h2o = positive(sample_mass, "sample_mass"), positive(co2_mass, "co2_mass"), positive(h2o_mass, "h2o_mass")
    c = co2 * atomic_mass("C") / formula_mass({"C": 1, "O": 2})
    h = h2o * 2 * atomic_mass("H") / formula_mass({"H": 2, "O": 1})
    o = sample - c - h
    if o < -0.01 * sample:
        raise ToolboxError("The carbon and hydrogen weigh more than the sample - check the masses.")
    parts = {"C": c, "H": h}
    if o > 0.005 * sample:
        parts["O"] = o
    result = empirical_formula(parts, molar_mass)
    return tidy({"carbon (g)": c, "hydrogen (g)": h, "oxygen (g)": max(o, 0.0), "empirical formula": result["empirical formula"],
                 "molecular formula": result.get("molecular formula")}, 6)
