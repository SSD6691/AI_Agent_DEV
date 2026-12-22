"""
toolbox/chemistry/equations.py

Chemical equations: balancing, amounts, oxidation numbers and nuclear decays (the "Reactions", "Quantities",
"Redox and electrochemistry", "Atomic structure" and "Applied" groups of the study roadmap).

Equations are written with "->", "→", "=" or "<=>" between the sides and " + " (with spaces) between
species, so that charges such as Fe3+ stay readable: "Fe3+ + e- -> Fe2+". Coefficients typed in front are
ignored when balancing (the balancer finds its own).

    parse_equation_sides(text)   -> (reactant formulas, product formulas)
    balance(reactants, products) -> whole-number coefficients (the null space of the element and charge matrix,
                                    exact rational arithmetic with SymPy)

Operations:
    balance_equation(equation)                     balanced equation, atom and charge check, mass check
    balance_redox(equation, medium)                adds H₂O and H⁺ (acidic) or OH⁻ (basic) where needed
    reaction_amounts(equation, substance, mass / moles)   every reactant and product in moles and grams
    limiting_reagent(equation, amounts, actual_yield)     limiting reagent, excess left, theoretical yield
    atom_economy(equation, product)                green chemistry: share of reactant mass in the product
    oxidation_numbers(formula)                     oxidation states from the usual rules
    nuclear_decay(nuclide, mode)                   alpha, beta, positron, electron capture, gamma, n, p decay
"""

import math
import re
from fractions import Fraction

from ..errors import ToolboxError
from ._base import chemistry_operation, positive, sympy, text, tidy
from .elements import ELECTRONEGATIVITY, SYMBOLS, lookup, position
from .formula import formula_mass, parse_formula, pretty_text

ARROWS = re.compile(r"\s*(?:<=>|<->|⇌|⟶|→|->|=>|=)\s*")
MAX_SPECIES = 20


def parse_equation_sides(equation):
    """
    Split an equation into reactant and product formulas (coefficients in front are dropped).

    Inputs:
        equation (str): For example "Fe + O2 -> Fe2O3" or "2 H2 + O2 = 2 H2O".

    Returns:
        tuple[list[str], list[str]]: (reactants, products).

    Raises:
        ToolboxError: If there is not exactly one arrow or a side is empty.
    """
    source = text(equation, "equation")
    if len(source) > 500:
        raise ToolboxError("That equation is too long (at most 500 characters).")
    sides = ARROWS.split(source)
    if len(sides) != 2:
        raise ToolboxError("Write the equation with one arrow between the sides, e.g. \"H2 + O2 -> H2O\".")
    result = []
    for side in sides:
        terms = [t.strip() for t in re.split(r"\s\+\s", f" {side.strip()} ") if t.strip()]
        if not terms:
            raise ToolboxError("Each side of the equation needs at least one substance.")
        cleaned = []
        for term in terms:
            match = re.match(r"^(\d+(?:/\d+)?)\s*(?=[A-Z(\[e])", term)
            cleaned.append(term[match.end():].strip() if match else term)
        result.append(cleaned)
    if len(result[0]) + len(result[1]) > MAX_SPECIES:
        raise ToolboxError(f"At most {MAX_SPECIES} substances in one equation.")
    return result[0], result[1]


def balance(reactants, products, free=()):
    """
    Balance an equation exactly: find whole numbers so every element and the total charge are conserved.

    Inputs:
        reactants (list[str]): Formulas on the left.
        products (list[str]):  Formulas on the right.
        free (tuple[str]):     Extra species that may end up on either side (H2O, H+, OH- for redox).

    Returns:
        tuple[list[int], list[int], dict]: (reactant coefficients, product coefficients, {free species: signed
        coefficient - positive on the left}).

    Raises:
        ToolboxError: If the equation cannot be balanced, or has more than one independent balance.
    """
    sp = sympy()
    parsed = [parse_formula(f) for f in reactants + products + list(free)]
    elements = sorted({el for p in parsed for el in p.counts})
    signs = [1] * len(reactants) + [-1] * len(products) + [1] * len(free)
    rows = [[sign * p.counts.get(el, 0) for p, sign in zip(parsed, signs)] for el in elements]
    if any(p.charge for p in parsed):
        rows.append([sign * p.charge for p, sign in zip(parsed, signs)])
    matrix = sp.Matrix(rows)
    space = matrix.nullspace()
    if not space:
        missing = sorted({el for p in parsed[:len(reactants)] for el in p.counts} ^
                         {el for p in parsed[len(reactants):len(reactants) + len(products)] for el in p.counts})
        hint = f" ({', '.join(missing)} appear on one side only)" if missing and not free else ""
        raise ToolboxError(f"This equation cannot be balanced{hint} - check the formulas.")
    if len(space) > 1:
        raise ToolboxError("This equation has more than one independent way to balance (it mixes several "
                           "reactions); give the products more precisely.")
    vec = space[0]
    lcm = sp.ilcm(*[sp.fraction(sp.nsimplify(x))[1] for x in vec])
    whole = [int(x * lcm) for x in vec]
    gcd = math.gcd(*whole) or 1
    whole = [w // gcd for w in whole]
    main = whole[:len(reactants) + len(products)]
    if all(w <= 0 for w in main):
        whole = [-w for w in whole]
        main = whole[:len(reactants) + len(products)]
    if any(w <= 0 for w in main):
        raise ToolboxError("No balance with every substance taking part (a coefficient came out zero or on the "
                           "wrong side) - check the formulas and which side they are on.")
    extras = dict(zip(free, whole[len(main):]))
    return main[:len(reactants)], main[len(reactants):], extras


def _equation_text(reactants, rc, products, pc):
    """
    Write a balanced equation, e.g. "4 Fe + 3 O₂ → 2 Fe₂O₃".

    Inputs:
        reactants, products (list[str]): Formulas.
        rc, pc (list[int]):              Coefficients.

    Returns:
        str: The equation.
    """
    side = lambda fs, cs: " + ".join(f"{c} {pretty_text(f)}" if c != 1 else pretty_text(f) for f, c in zip(fs, cs))  # noqa: E731
    return f"{side(reactants, rc)} → {side(products, pc)}"


def _checks(reactants, rc, products, pc):
    """
    Atom counts and masses on each side of a balanced equation.

    Inputs:
        reactants, products (list[str]): Formulas.
        rc, pc (list[int]):              Coefficients.

    Returns:
        dict: {"atoms": {element: [left, right]}, "charge": [left, right], "mass (g)": [left, right]}.
    """
    left, right = {}, {}
    charge = [0, 0]
    mass = [0.0, 0.0]
    for side_index, (forms, coefs, tally) in enumerate(((reactants, rc, left), (products, pc, right))):
        for f, c in zip(forms, coefs):
            p = parse_formula(f)
            for el, n in p.counts.items():
                tally[el] = tally.get(el, 0) + n * c
            charge[side_index] += p.charge * c
            mass[side_index] += formula_mass(p.counts) * c
    atoms = {el: [left.get(el, 0), right.get(el, 0)] for el in sorted(set(left) | set(right))}
    return {"atoms": atoms, "charge": charge, "mass (g)": mass}


@chemistry_operation("middle", "Reactions", 'balance_equation("Fe + O2 -> Fe2O3")')
def balance_equation(equation):
    """
    Balance a chemical equation (conservation of mass: the same atoms, and the same total charge, on both
    sides), with a check of the atoms and of the masses per mole of reaction.

    Inputs:
        equation (str): For example "Fe + O2 -> Fe2O3", "C3H8 + O2 -> CO2 + H2O", "Cu + Ag+ -> Cu2+ + Ag".

    Returns:
        dict: {"balanced", "coefficients", "atoms", "charge", "mass (g)", "mass conserved"}.
    """
    reactants, products = parse_equation_sides(equation)
    rc, pc, _ = balance(reactants, products)
    checks = _checks(reactants, rc, products, pc)
    return tidy({"balanced": _equation_text(reactants, rc, products, pc),
                 "coefficients": {**dict(zip(reactants, rc)), **{f"{k} (product)" if k in reactants else k: v
                                                                 for k, v in zip(products, pc)}},
                 **checks, "mass conserved": math.isclose(checks["mass (g)"][0], checks["mass (g)"][1], rel_tol=1e-9)}, 8)


@chemistry_operation("high", "Redox and electrochemistry", 'balance_redox("MnO4- + Fe2+ -> Mn2+ + Fe3+", "acidic")')
def balance_redox(equation, medium="acidic"):
    """
    Balance a redox equation in solution: H₂O and H⁺ (acidic) or OH⁻ (basic) are added to whichever side needs
    them, then the atoms and the charge are balanced together (the half-equation method gives the same result).

    Inputs:
        equation (str): Ions with charges, e.g. "MnO4- + Fe2+ -> Mn2+ + Fe3+" or "Cr2O7^2- + I- -> Cr3+ + I2".
        medium (str):   "acidic" or "basic".

    Returns:
        dict: {"balanced", "medium", "electrons transferred", "atoms", "charge"}.
    """
    kind = text(medium, "medium").lower()
    if kind not in ("acidic", "basic", "acid", "base", "alkaline", "neutral"):
        raise ToolboxError("'medium' must be acidic or basic.")
    reactants, products = parse_equation_sides(equation)
    ion = "OH-" if kind in ("basic", "base", "alkaline") else "H+"
    present = {f.replace(" ", "") for f in reactants + products}
    free = tuple(x for x in ("H2O", ion) if x not in present)
    rc, pc, extras = balance(reactants, products, free)
    r, p = list(reactants), list(products)
    for species, coef in extras.items():
        if coef > 0:
            r.append(species)
            rc.append(coef)
        elif coef < 0:
            p.append(species)
            pc.append(-coef)
    checks = _checks(r, rc, p, pc)
    electrons = _electrons_moved(r, rc, p, pc)
    return tidy({"balanced": _equation_text(r, rc, p, pc), "medium": "basic" if ion == "OH-" else "acidic",
                 "electrons transferred": electrons, "atoms": checks["atoms"], "charge": checks["charge"]}, 8)


def _electrons_moved(reactants, rc, products, pc):
    """
    Electrons transferred in a balanced redox equation (the total rise in oxidation number).

    Inputs:
        reactants, products (list[str]): Formulas.
        rc, pc (list[int]):              Coefficients.

    Returns:
        int | float | None: The number of electrons, or None if it cannot be worked out.
    """
    try:
        def total(forms, coefs):
            """
            Sum of oxidation number × atoms for each element.

            Inputs:
                forms (list[str]): Formulas.
                coefs (list[int]): Coefficients.

            Returns:
                dict: element -> total oxidation number.
            """
            tally = {}
            for f, c in zip(forms, coefs):
                states = _oxidation_states(parse_formula(f))
                counts = parse_formula(f).counts
                for el, ox in states.items():
                    tally[el] = tally.get(el, 0) + Fraction(ox) * counts[el] * c
            return tally
        before, after = total(reactants, rc), total(products, pc)
        rise = sum(max(after.get(el, 0) - before.get(el, 0), 0) for el in set(before) | set(after))
        return int(rise) if rise.denominator == 1 else float(rise)
    except ToolboxError:
        return None


def _amounts(equation):
    """
    Balance an equation and return everything needed for amount calculations.

    Inputs:
        equation (str): The equation (balanced or not).

    Returns:
        tuple: (species list, coefficients list, molar masses list, number of reactants, balanced text).
    """
    reactants, products = parse_equation_sides(equation)
    rc, pc, _ = balance(reactants, products)
    species = reactants + products
    masses = [formula_mass(parse_formula(f).counts) for f in species]
    return species, rc + pc, masses, len(reactants), _equation_text(reactants, rc, products, pc)


def _find(species, name):
    """
    Index of a substance in the equation (formulas compared by their atoms and charge).

    Inputs:
        species (list[str]): Formulas in the equation.
        name (str):          The formula asked about.

    Returns:
        int: Its index.
    """
    wanted = parse_formula(name)
    for i, f in enumerate(species):
        p = parse_formula(f)
        if p.counts == wanted.counts and p.charge == wanted.charge:
            return i
    raise ToolboxError(f"'{name}' is not in the equation ({', '.join(species)}).")


@chemistry_operation("high", "Quantities", 'reaction_amounts("C3H8 + O2 -> CO2 + H2O", "C3H8", mass=44)')
def reaction_amounts(equation, substance, mass=None, moles=None):
    """
    Stoichiometry: from the amount of one substance, the moles and grams of every other substance in the
    balanced equation (mole ratio = ratio of coefficients).

    Inputs:
        equation (str):         The reaction (balanced for you).
        substance (str):        The substance whose amount you know.
        mass (float | None):    Its mass, g.
        moles (float | None):   Or its amount, mol.

    Returns:
        dict: {"balanced", "amounts": [{"substance", "role", "moles (mol)", "mass (g)"}]}.
    """
    species, coefs, masses, n_react, balanced = _amounts(equation)
    i = _find(species, substance)
    if (mass is None) == (moles is None):
        raise ToolboxError("Give the mass or the moles of the substance (one of them).")
    n = positive(moles, "moles") if moles is not None else positive(mass, "mass") / masses[i]
    extent = n / coefs[i]
    rows = [{"substance": pretty_text(f), "role": "reactant" if k < n_react else "product", "moles (mol)": extent * c,
             "mass (g)": extent * c * m} for k, (f, c, m) in enumerate(zip(species, coefs, masses))]
    return tidy({"balanced": balanced, "amounts": rows}, 7)


@chemistry_operation("high", "Quantities", 'limiting_reagent("N2 + H2 -> NH3", {"N2": 28, "H2": 10})')
def limiting_reagent(equation, amounts, actual_yield=None, product=None, unit="g"):
    """
    The limiting reagent - the reactant that runs out first - and what is left of the others, the theoretical
    yield of every product and (with the mass actually obtained) the percentage yield.

    Inputs:
        equation (str):              The reaction (balanced for you).
        amounts (dict):              Reactant -> amount, e.g. {"N2": 28, "H2": 10}.
        actual_yield (float | None): Mass (or moles) of a product actually obtained.
        product (str | None):        Which product actual_yield is for (default the first product).
        unit (str):                  "g" (default) or "mol" for the amounts and actual_yield.

    Returns:
        dict: {"balanced", "limiting reagent", "reactants": [{"substance", "given (mol)", "used (mol)",
        "left (mol)", "left (g)"}], "theoretical yield": [{"substance", "moles (mol)", "mass (g)"}],
        "percentage yield"}.
    """
    species, coefs, masses, n_react, balanced = _amounts(equation)
    if not isinstance(amounts, dict) or not amounts:
        raise ToolboxError("'amounts' must map reactants to amounts, e.g. {\"N2\": 28, \"H2\": 10}.")
    in_moles = text(unit, "unit").lower() in ("mol", "mole", "moles")
    given = {}
    for name, amount in amounts.items():
        i = _find(species, name)
        if i >= n_react:
            raise ToolboxError(f"'{name}' is a product, not a reactant.")
        a = positive(amount, f"amounts[{name}]")
        given[i] = a if in_moles else a / masses[i]
    extent = min(given[i] / coefs[i] for i in given)
    limiting = min(given, key=lambda i: given[i] / coefs[i])
    reactants = [{"substance": pretty_text(species[i]), "given (mol)": given[i], "used (mol)": extent * coefs[i],
                  "left (mol)": given[i] - extent * coefs[i], "left (g)": (given[i] - extent * coefs[i]) * masses[i]}
                 for i in sorted(given)]
    yields = [{"substance": pretty_text(species[k]), "moles (mol)": extent * coefs[k], "mass (g)": extent * coefs[k] * masses[k]}
              for k in range(n_react, len(species))]
    result = {"balanced": balanced, "limiting reagent": pretty_text(species[limiting]), "reactants": reactants,
              "theoretical yield": yields}
    if len(given) < n_react:
        result["note"] = "only the reactants you gave were compared; the others are assumed to be in excess"
    if actual_yield is not None:
        k = _find(species, product) if product else n_react
        theory = extent * coefs[k] * (1 if in_moles else masses[k])
        result["percentage yield"] = positive(actual_yield, "actual_yield") / theory * 100
    return tidy(result, 7)


@chemistry_operation("high", "Applied", 'atom_economy("C2H4 + H2O -> C2H5OH", "C2H5OH")')
def atom_economy(equation, product):
    """
    Atom economy (green chemistry): the percentage of the reactants' mass that ends up in the wanted product,
    100 × (coefficient × M of product) / Σ(coefficient × M of reactants). Additions reach 100%; substitutions and
    eliminations waste atoms.

    Inputs:
        equation (str): The reaction (balanced for you).
        product (str):  The wanted product.

    Returns:
        dict: {"balanced", "atom economy (%)", "waste mass per mole of product (g)"}.
    """
    species, coefs, masses, n_react, balanced = _amounts(equation)
    k = _find(species, product)
    if k < n_react:
        raise ToolboxError(f"'{product}' is a reactant, not a product.")
    reactant_mass = sum(c * m for c, m in zip(coefs[:n_react], masses[:n_react]))
    wanted = coefs[k] * masses[k]
    return tidy({"balanced": balanced, "atom economy (%)": wanted / reactant_mass * 100,
                 "waste mass per mole of product (g)": (reactant_mass - wanted) / coefs[k]}, 6)


# ---------------------------------------------------------------------------- oxidation numbers

FIXED = {"F": -1}
GROUP_FIXED = {1: 1, 2: 2}
TYPICAL_NEGATIVE = {"F": -1, "Cl": -1, "Br": -1, "I": -1, "O": -2, "S": -2, "Se": -2, "Te": -2, "N": -3, "P": -3,
                    "As": -3, "C": -4, "Si": -4, "H": -1, "B": -3}


def _oxidation_states(parsed):
    """
    Oxidation numbers by the usual rules: F is -1; group 1 metals +1 and group 2 +2; Al +3; H +1 with non-metals
    and -1 in metal hydrides; then the more electronegative remaining elements take their usual negative state
    until one element is left, whose state makes the charges add up. Results can be averages (Fe in Fe₃O₄: 8/3).

    Inputs:
        parsed (Formula): A parsed formula.

    Returns:
        dict: element -> oxidation number (Fraction).
    """
    counts, charge = parsed.counts, parsed.charge
    if len(counts) == 1:
        (el, n), = counts.items()
        return {el: Fraction(charge, n)}
    states = {}
    metals_only_with_h = all(position(lookup(el))[1] in (1, 2) or el in ("Al", "B") for el in counts if el != "H")
    for el in counts:
        group = position(lookup(el))[1]
        if el == "F":
            states[el] = Fraction(-1)
        elif el != "H" and group in GROUP_FIXED:
            states[el] = Fraction(GROUP_FIXED[group])
        elif el == "Al":
            states[el] = Fraction(3)
        elif el == "H":
            states[el] = Fraction(-1) if metals_only_with_h else Fraction(1)
    left = [el for el in counts if el not in states]
    left.sort(key=lambda el: -(ELECTRONEGATIVITY.get(el) or 0))
    while len(left) > 1:
        el = left.pop(0)
        if el not in TYPICAL_NEGATIVE:
            raise ToolboxError("Too many elements without a fixed rule to work out every oxidation number.")
        states[el] = Fraction(TYPICAL_NEGATIVE[el])
    if left:
        el = left[0]
        rest = sum(states[e] * counts[e] for e in states)
        states[el] = (Fraction(charge) - rest) / counts[el]
    total = sum(states[e] * counts[e] for e in counts)
    if total != charge:
        raise ToolboxError("These rules cannot make the oxidation numbers add up to the charge for this formula.")
    return states


@chemistry_operation("high", "Redox and electrochemistry", 'oxidation_numbers("KMnO4")')
def oxidation_numbers(formula):
    """
    Oxidation numbers of the elements in a formula (they add up to the charge). The rules: F = -1; group 1 = +1,
    group 2 = +2, Al = +3; H = +1 (-1 in metal hydrides); then O = -2, halogens -1 ... for the more
    electronegative elements, and the last element takes what is needed. Averages appear when atoms of one element
    differ (Fe₃O₄: +8/3; S₂O₃²⁻: +2); peroxides come out right (H₂O₂: O = -1).

    Inputs:
        formula (str): For example "KMnO4", "Cr2O7^2-", "H2O2", "NaH", "Fe3O4".

    Returns:
        dict: {"formula", "oxidation numbers": {element: value}, "averaged"}.
    """
    parsed = parse_formula(formula)
    states = _oxidation_states(parsed)
    shown = {el: (int(v) if v.denominator == 1 else f"{v.numerator}/{v.denominator}") for el, v in states.items()}
    return {"formula": pretty_text(formula), "oxidation numbers": shown,
            "averaged": any(v.denominator != 1 for v in states.values()),
            "note": "values come from the usual rules; groups such as cyanide or two different N atoms (NH₄NO₃) "
                    "give averages"}


# ---------------------------------------------------------------------------- nuclear decay

DECAY_MODES = {"alpha": (-2, -4, "He-4 (α)"), "beta-": (1, 0, "e⁻ + antineutrino (β⁻)"),
               "beta+": (-1, 0, "e⁺ + neutrino (β⁺)"), "electron capture": (-1, 0, "neutrino (after capturing an e⁻)"),
               "gamma": (0, 0, "γ photon"), "neutron": (0, -1, "n"), "proton": (-1, -1, "p")}
MODE_ALIASES = {"a": "alpha", "α": "alpha", "beta": "beta-", "b-": "beta-", "β-": "beta-", "β": "beta-",
                "positron": "beta+", "b+": "beta+", "β+": "beta+", "ec": "electron capture", "g": "gamma", "γ": "gamma",
                "n": "neutron", "p": "proton"}


@chemistry_operation("high", "Atomic structure", 'nuclear_decay("U-238", "alpha")')
def nuclear_decay(nuclide, mode):
    """
    The product of a radioactive decay, balancing mass number A and atomic number Z: alpha (A - 4, Z - 2), beta⁻
    (Z + 1), positron and electron capture (Z - 1), gamma (no change), neutron or proton emission.

    Inputs:
        nuclide (str): For example "U-238", "238U", "C-14", "K-40".
        mode (str):    "alpha", "beta-", "beta+", "electron capture", "gamma", "neutron" or "proton".

    Returns:
        dict: {"parent", "daughter", "equation", "Z", "A"}.
    """
    raw = text(nuclide, "nuclide").replace(" ", "")
    match = re.fullmatch(r"([A-Za-z]{1,2})-?(\d{1,3})", raw) or re.fullmatch(r"(\d{1,3})-?([A-Za-z]{1,2})", raw)
    if not match:
        raise ToolboxError("Write the nuclide as symbol and mass number, e.g. \"U-238\" or \"238U\".")
    a_, b_ = match.groups()
    sym, a = (a_, int(b_)) if a_.isalpha() else (b_, int(a_))
    z = lookup(sym.capitalize())
    if a < z:
        raise ToolboxError("The mass number cannot be smaller than the atomic number.")
    key = text(mode, "mode").lower().strip()
    key = MODE_ALIASES.get(key, key)
    if key not in DECAY_MODES:
        raise ToolboxError(f"Unknown decay mode '{mode}'. Choose one of: {', '.join(DECAY_MODES)}.")
    dz, da, emitted = DECAY_MODES[key]
    z2, a2 = z + dz, a + da
    if z2 < 1 or a2 < z2:
        raise ToolboxError("That decay is not possible for this nuclide.")
    parent, daughter = f"{SYMBOLS[z - 1]}-{a}", f"{SYMBOLS[z2 - 1]}-{a2}"
    return {"parent": parent, "daughter": daughter, "equation": f"{parent} → {daughter} + {emitted}",
            "Z": [z, z2], "A": [a, a2]}
