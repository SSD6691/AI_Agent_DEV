"""
toolbox/chemistry/school.py

Primary- and middle-school chemistry (the "Materials", "States of matter", "Mixing", "Changes", "Environment",
"Matter", "Separation", "Acids and bases" and "Materials" groups of the study roadmap) and the tests of
qualitative analysis.

    material_properties(material)       what wood, metal, plastic, glass ... are like and what they are used for
    state_of_matter(substance, temperature)   solid, liquid or gas at a temperature (melting and boiling points)
    separation_method(mixture)          which technique separates a mixture (filtering, distillation ...)
    will_it_dissolve(substance, mass)   does it dissolve, and how much before the water is saturated?
    classify_change(change)             reversible or irreversible, physical or chemical
    recycling_code(code)                the plastic resin codes 1-7
    ph_scale(pH)                        acidic / neutral / alkaline, [H⁺], and what common indicators show
    neutralisation(acid, base)          the salt formed and the balanced equation
    reactivity_series(metal, other)     where a metal sits; does it displace the other one?
    fuel_energy(fuel, mass)             energy and CO₂ from burning a fuel
    ion_test(ion)                       flame tests and precipitate tests for cations and anions

Melting and boiling points are at 1 atm (CRC Handbook); heats of combustion are higher heating values.
"""

from ..errors import ToolboxError
from ._base import chemistry_operation, number, positive, text, tidy

MATERIALS = {
    "wood": ("hard, strong for its weight, insulates heat, floats, burns, can rot", "furniture, buildings, paper, tools"),
    "metal": ("hard, strong, shiny, conducts heat and electricity, can be bent or drawn into wire (malleable, ductile)",
              "pans, wires, cars, bridges, coins"),
    "plastic": ("light, waterproof, does not rust, insulates, easily shaped; most do not break down in nature",
                "bottles, bags, toys, pipes, wire coatings"),
    "glass": ("transparent, hard, waterproof, brittle (breaks easily), does not react with most chemicals",
              "windows, bottles, lenses, laboratory glassware"),
    "fabric": ("soft, flexible, can be woven; cotton and wool absorb water, nylon and polyester dry fast",
               "clothes, curtains, bags, ropes"),
    "rubber": ("stretchy (elastic), waterproof, grips, insulates electricity", "tyres, balls, gloves, erasers"),
    "paper": ("light, flexible, absorbs ink and water, tears and burns easily", "books, packaging, tissues"),
    "ceramic": ("hard, heat-resistant, waterproof when glazed, brittle", "plates, tiles, bricks, spark plugs"),
    "stone": ("hard, heavy, strong when squeezed, lasts a long time", "buildings, statues, roads"),
}

# substance -> (melting point °C, boiling point °C) at 1 atm
TRANSITIONS = {
    "water": (0.0, 100.0), "ethanol": (-114.1, 78.37), "mercury": (-38.83, 356.7), "iron": (1538, 2862),
    "copper": (1085, 2562), "aluminium": (660.3, 2470), "gold": (1064, 2970), "lead": (327.5, 1749),
    "oxygen": (-218.8, -183.0), "nitrogen": (-210.0, -195.8), "carbon dioxide": (None, -78.5),
    "sodium chloride": (801, 1465), "wax": (60, 370), "butter": (32, None), "chocolate": (34, None),
    "helium": (None, -268.9), "ammonia": (-77.7, -33.3), "methane": (-182.5, -161.5), "sulfur": (115.2, 444.6),
    "iodine": (113.7, 184.3), "tin": (231.9, 2602), "zinc": (419.5, 907), "silver": (961.8, 2162),
    "tungsten": (3422, 5555), "acetone": (-94.7, 56.1), "benzene": (5.5, 80.1), "olive oil": (-6, 300),
}

SEPARATION = {
    "insoluble solid in liquid": ("filtration", "e.g. sand and water: the sand stays on the filter paper"),
    "soluble solid in liquid (keep the solid)": ("evaporation or crystallisation",
                                                 "e.g. salt from seawater: heat to drive off the water"),
    "soluble solid in liquid (keep the liquid)": ("simple distillation", "e.g. pure water from seawater"),
    "two miscible liquids": ("fractional distillation", "e.g. ethanol and water, or crude oil into fractions"),
    "two immiscible liquids": ("separating funnel (decanting)", "e.g. oil and water: run off the lower layer"),
    "different sized solids": ("sieving", "e.g. rice and flour"),
    "magnetic and non-magnetic solids": ("magnet", "e.g. iron filings and sulfur"),
    "coloured substances in a solution": ("chromatography", "e.g. the dyes in ink; compare Rf values"),
    "solid that sublimes": ("sublimation", "e.g. iodine or ammonium chloride from salt"),
    "light and heavy solids in a liquid": ("centrifuging or sedimentation and decanting", "e.g. cream from milk"),
}
SEPARATION_WORDS = [("sand", "insoluble solid in liquid"), ("chalk", "insoluble solid in liquid"),
                    ("salt", "soluble solid in liquid (keep the solid)"), ("sugar", "soluble solid in liquid (keep the solid)"),
                    ("seawater", "soluble solid in liquid (keep the liquid)"), ("pure water", "soluble solid in liquid (keep the liquid)"),
                    ("ethanol", "two miscible liquids"), ("alcohol", "two miscible liquids"), ("crude oil", "two miscible liquids"),
                    ("oil", "two immiscible liquids"), ("iron", "magnetic and non-magnetic solids"),
                    ("ink", "coloured substances in a solution"), ("dye", "coloured substances in a solution"),
                    ("iodine", "solid that sublimes"), ("ammonium chloride", "solid that sublimes"),
                    ("rice", "different sized solids"), ("flour", "different sized solids"), ("milk", "light and heavy solids in a liquid"),
                    ("blood", "light and heavy solids in a liquid")]

CHANGES = {
    "melting": (True, "physical"), "freezing": (True, "physical"), "boiling": (True, "physical"),
    "evaporation": (True, "physical"), "condensation": (True, "physical"), "dissolving": (True, "physical"),
    "sublimation": (True, "physical"), "stretching a rubber band": (True, "physical"), "magnetising": (True, "physical"),
    "burning": (False, "chemical"), "rusting": (False, "chemical"), "cooking an egg": (False, "chemical"),
    "baking a cake": (False, "chemical"), "digesting food": (False, "chemical"), "souring milk": (False, "chemical"),
    "ripening fruit": (False, "chemical"), "photosynthesis": (False, "chemical"), "respiration": (False, "chemical"),
    "fireworks": (False, "chemical"), "tearing paper": (False, "physical"), "breaking glass": (False, "physical"),
    "setting concrete": (False, "chemical"), "electrolysis of water": (False, "chemical"), "neutralisation": (False, "chemical"),
}

RECYCLING = {1: ("PET or PETE (polyethylene terephthalate)", "drink bottles, food trays", "widely recycled"),
             2: ("HDPE (high-density polyethylene)", "milk jugs, shampoo bottles", "widely recycled"),
             3: ("PVC (polyvinyl chloride)", "pipes, window frames, cables", "rarely recycled"),
             4: ("LDPE (low-density polyethylene)", "plastic bags, cling film, squeeze bottles", "sometimes recycled"),
             5: ("PP (polypropylene)", "yoghurt pots, bottle caps, microwave containers", "often recycled"),
             6: ("PS (polystyrene)", "foam cups, packaging, takeaway boxes", "rarely recycled"),
             7: ("other plastics (polycarbonate, acrylic, nylon, PLA ...)", "water-cooler bottles, CDs, bioplastics",
                 "hard to recycle")}

# indicator -> (pH range of the colour change, colour below, colour above)
INDICATORS = {"litmus": (5.0, 8.0, "red", "blue"), "phenolphthalein": (8.2, 10.0, "colourless", "pink"),
              "methyl orange": (3.1, 4.4, "red", "yellow"), "bromothymol blue": (6.0, 7.6, "yellow", "blue"),
              "methyl red": (4.4, 6.2, "red", "yellow")}
UNIVERSAL = [(3, "red"), (5, "orange"), (6.5, "yellow"), (7.5, "green"), (9, "blue"), (11, "indigo"), (15, "violet")]

ACIDS = {"HCl": ("hydrochloric acid", "Cl", 1, "chloride"), "HNO3": ("nitric acid", "NO3", 1, "nitrate"),
         "H2SO4": ("sulfuric acid", "SO4", 2, "sulfate"), "H3PO4": ("phosphoric acid", "PO4", 3, "phosphate"),
         "CH3COOH": ("ethanoic (acetic) acid", "CH3COO", 1, "ethanoate"), "H2CO3": ("carbonic acid", "CO3", 2, "carbonate"),
         "HBr": ("hydrobromic acid", "Br", 1, "bromide"), "HF": ("hydrofluoric acid", "F", 1, "fluoride")}
BASES = {"NaOH": ("sodium hydroxide", "Na", 1, "sodium"), "KOH": ("potassium hydroxide", "K", 1, "potassium"),
         "LiOH": ("lithium hydroxide", "Li", 1, "lithium"), "Ca(OH)2": ("calcium hydroxide", "Ca", 2, "calcium"),
         "Mg(OH)2": ("magnesium hydroxide", "Mg", 2, "magnesium"), "Ba(OH)2": ("barium hydroxide", "Ba", 2, "barium"),
         "Al(OH)3": ("aluminium hydroxide", "Al", 3, "aluminium"), "NH3": ("ammonia", "NH4", 1, "ammonium"),
         "Na2CO3": ("sodium carbonate", "Na", 1, "sodium"), "CaCO3": ("calcium carbonate", "Ca", 2, "calcium"),
         "CuO": ("copper(II) oxide", "Cu", 2, "copper(II)"), "MgO": ("magnesium oxide", "Mg", 2, "magnesium")}
BASE_ALIASES = {"sodium hydroxide": "NaOH", "potassium hydroxide": "KOH", "calcium hydroxide": "Ca(OH)2",
                "magnesium hydroxide": "Mg(OH)2", "ammonia": "NH3", "lime water": "Ca(OH)2", "limewater": "Ca(OH)2",
                "sodium carbonate": "Na2CO3", "calcium carbonate": "CaCO3", "copper oxide": "CuO",
                "magnesium oxide": "MgO", "barium hydroxide": "Ba(OH)2", "aluminium hydroxide": "Al(OH)3"}
ACID_ALIASES = {"hydrochloric acid": "HCl", "nitric acid": "HNO3", "sulfuric acid": "H2SO4", "sulphuric acid": "H2SO4",
                "phosphoric acid": "H3PO4", "acetic acid": "CH3COOH", "ethanoic acid": "CH3COOH", "vinegar": "CH3COOH",
                "carbonic acid": "H2CO3", "hydrobromic acid": "HBr", "hydrofluoric acid": "HF"}

SERIES = ["K", "Na", "Li", "Ca", "Mg", "Al", "C", "Zn", "Fe", "Sn", "Pb", "H", "Cu", "Hg", "Ag", "Au", "Pt"]
SERIES_NAMES = {"potassium": "K", "sodium": "Na", "lithium": "Li", "calcium": "Ca", "magnesium": "Mg", "aluminium": "Al",
                "aluminum": "Al", "carbon": "C", "zinc": "Zn", "iron": "Fe", "tin": "Sn", "lead": "Pb", "hydrogen": "H",
                "copper": "Cu", "mercury": "Hg", "silver": "Ag", "gold": "Au", "platinum": "Pt"}

# fuel -> (higher heating value MJ/kg, kg CO2 per kg of fuel)
FUELS = {"hydrogen": (141.8, 0.0), "methane": (55.5, 2.74), "natural gas": (52.2, 2.75), "lpg": (49.6, 3.00),
         "petrol": (46.4, 3.09), "gasoline": (46.4, 3.09), "kerosene": (46.2, 3.15), "diesel": (45.6, 3.16),
         "coal": (27.0, 2.42), "ethanol": (29.7, 1.91), "methanol": (22.7, 1.37), "wood": (16.0, 1.65),
         "biogas": (23.0, 1.40), "charcoal": (29.5, 3.30)}

ION_TESTS = {
    "Li+": "flame test: crimson red", "Na+": "flame test: bright yellow-orange",
    "K+": "flame test: lilac", "Ca2+": "flame test: orange-red (brick red); NaOH gives a white precipitate that "
                                      "does not dissolve in excess",
    "Sr2+": "flame test: crimson", "Ba2+": "flame test: apple green", "Cu2+": "flame test: blue-green; NaOH gives a "
                                                                            "blue precipitate",
    "Fe2+": "NaOH gives a green precipitate (turns brown in air)", "Fe3+": "NaOH gives a red-brown precipitate",
    "Zn2+": "NaOH gives a white precipitate that dissolves in excess", "Al3+": "NaOH gives a white precipitate that "
                                                                             "dissolves in excess (not in excess NH3)",
    "Mg2+": "NaOH gives a white precipitate that does not dissolve in excess", "NH4+": "warm with NaOH: ammonia gas "
                                                                                    "turns damp red litmus blue",
    "Pb2+": "KI gives a bright yellow precipitate", "Ag+": "HCl or NaCl gives a white precipitate (AgCl)",
    "Cl-": "add HNO3 then AgNO3: white precipitate (dissolves in dilute ammonia)",
    "Br-": "add HNO3 then AgNO3: cream precipitate (dissolves in concentrated ammonia)",
    "I-": "add HNO3 then AgNO3: yellow precipitate (does not dissolve in ammonia)",
    "SO4^2-": "add HCl then BaCl2: white precipitate (BaSO4)",
    "CO3^2-": "add dilute acid: fizzes; the gas (CO2) turns limewater milky",
    "NO3-": "warm with NaOH and aluminium foil: ammonia gas turns damp red litmus blue",
    "OH-": "turns red litmus blue; phenolphthalein turns pink",
    "H2": "a lit splint gives a squeaky pop", "O2": "relights a glowing splint", "CO2": "turns limewater milky",
    "Cl2": "bleaches damp litmus paper", "NH3": "turns damp red litmus blue", "H2O": "turns anhydrous copper(II) "
                                                                              "sulfate from white to blue",
}
ION_ALIASES = {"SO42-": "SO4^2-", "CO32-": "CO3^2-", "sulfate": "SO4^2-", "carbonate": "CO3^2-", "chloride": "Cl-",
               "bromide": "Br-", "iodide": "I-", "nitrate": "NO3-", "hydroxide": "OH-", "ammonium": "NH4+",
               "lithium": "Li+", "sodium": "Na+", "potassium": "K+", "calcium": "Ca2+", "barium": "Ba2+",
               "copper": "Cu2+", "iron(ii)": "Fe2+", "iron(iii)": "Fe3+", "zinc": "Zn2+", "aluminium": "Al3+",
               "magnesium": "Mg2+", "lead": "Pb2+", "silver": "Ag+", "strontium": "Sr2+", "hydrogen": "H2",
               "oxygen": "O2", "carbon dioxide": "CO2", "chlorine": "Cl2", "ammonia": "NH3", "water": "H2O"}


def _key(table, value, name, aliases=None):
    """
    Find a key in a lookup table, ignoring case and spaces.

    Inputs:
        table (dict):         The table.
        value (str):          What was asked for.
        name (str):           Name used in error messages.
        aliases (dict|None):  Other spellings.

    Returns:
        object: The matching key.
    """
    word = text(value, name).strip()
    low = word.lower()
    if aliases and low in aliases:
        return aliases[low]
    for key in table:
        if str(key).lower() == low or str(key).lower().replace(" ", "") == low.replace(" ", ""):
            return key
    raise ToolboxError(f"Unknown {name} '{value}'. Known: {', '.join(map(str, table))}.")


@chemistry_operation("primary", "Materials", 'material_properties("plastic")')
def material_properties(material):
    """
    What a common material is like and what it is used for - why we choose metal for pans and glass for windows.

    Inputs:
        material (str): wood, metal, plastic, glass, fabric, rubber, paper, ceramic or stone.

    Returns:
        dict: {"material", "properties", "uses"}.
    """
    key = _key(MATERIALS, material, "material")
    props, uses = MATERIALS[key]
    return {"material": key, "properties": props, "uses": uses}


@chemistry_operation("primary", "States of matter", 'state_of_matter("water", 25)')
def state_of_matter(substance, temperature, melting_point=None, boiling_point=None):
    """
    Solid, liquid or gas at a temperature (at normal air pressure): solid below the melting point, liquid between,
    gas above the boiling point. Carbon dioxide goes straight from solid to gas (sublimes) at -78.5 °C.

    Inputs:
        substance (str):              A substance from the table (water, ethanol, iron, oxygen, wax ...) or any
                                      name if you give the points.
        temperature (float):          °C.
        melting_point (float | None): °C, your own value.
        boiling_point (float | None): °C, your own value.

    Returns:
        dict: {"substance", "state", "melting point (°C)", "boiling point (°C)"}.
    """
    t = number(temperature, "temperature")
    if t < -273.15:
        raise ToolboxError("Nothing is colder than -273.15 °C (absolute zero).")
    if melting_point is not None or boiling_point is not None:
        mp, bp = melting_point, boiling_point
        name = text(substance, "substance")
    else:
        name = _key(TRANSITIONS, substance, "substance")
        mp, bp = TRANSITIONS[name]
    if mp is None and bp is not None:
        state = "solid" if t < bp else "gas"
        if name in ("carbon dioxide", "helium"):
            state = ("solid (dry ice)" if t < bp else "gas") if name == "carbon dioxide" else ("liquid" if t < bp else "gas")
    elif bp is None:
        state = "solid" if t < mp else "liquid (it breaks down before boiling)"
    else:
        state = "solid" if t < mp else ("liquid" if t < bp else "gas")
    return {"substance": name, "state": state, "melting point (°C)": mp, "boiling point (°C)": bp}


# substance -> grams that dissolve in 100 mL of water at 20 °C (CRC Handbook; 0 = insoluble, None = mixes freely)
SOLUBILITY = {"salt": 35.9, "sodium chloride": 35.9, "sugar": 203.9, "sucrose": 203.9, "baking soda": 9.6,
              "sodium bicarbonate": 9.6, "copper sulfate": 32.0, "potassium nitrate": 31.6, "chalk": 0.0013,
              "calcium carbonate": 0.0013, "sand": 0.0, "flour": 0.0, "pepper": 0.0, "oil": 0.0, "wax": 0.0,
              "iron filings": 0.0, "alum": 14.0, "citric acid": 147.0, "ethanol": None, "vinegar": None, "honey": None,
              "instant coffee": 50.0, "glucose": 90.9, "epsom salt": 35.1, "magnesium sulfate": 35.1}


@chemistry_operation("primary", "Mixing", 'will_it_dissolve("salt", 50, 100)')
def will_it_dissolve(substance, mass, water_volume=100.0, temperature=20.0):
    """
    Does a solid dissolve in water, and how much? Soluble solids dissolve until the solution is saturated (about
    36 g of salt or 204 g of sugar in 100 mL at 20 °C); insoluble ones (sand, chalk) can be filtered out. Most
    solids dissolve more in warmer water.

    Inputs:
        substance (str):       salt, sugar, baking soda, copper sulfate, potassium nitrate, chalk, sand, flour, oil,
                               alum, citric acid, glucose, epsom salt, instant coffee, ethanol, vinegar, honey ...
        mass (float):          g added.
        water_volume (float):  mL of water (default 100).
        temperature (float):   °C (the table is for 20 °C).

    Returns:
        dict: {"substance", "soluble", "dissolved (g)", "left undissolved (g)", "saturated", "how to get it back"}.
    """
    key = _key(SOLUBILITY, substance, "substance")
    m, v = positive(mass, "mass"), positive(water_volume, "water_volume")
    t = number(temperature, "temperature")
    limit = SOLUBILITY[key]
    if limit is None:
        return {"substance": key, "soluble": True, "dissolved (g)": m, "left undissolved (g)": 0.0, "saturated": False,
                "how to get it back": "it is a liquid that mixes with water - use distillation"}
    most = limit * v / 100
    dissolved = min(m, most)
    result = {"substance": key, "soluble": limit > 0.1, "dissolved (g)": dissolved, "left undissolved (g)": m - dissolved,
              "saturated": m >= most and limit > 0,
              "how to get it back": "filter it off (it does not dissolve)" if limit <= 0.1 else
              "evaporate the water (crystallisation)"}
    if abs(t - 20) > 5:
        result["note"] = "the amounts are for 20 °C; warmer water usually dissolves more"
    return tidy(result, 4)


@chemistry_operation("middle", "Separation", 'separation_method("sand and water")')
def separation_method(mixture):
    """
    Which technique separates a mixture, from a description such as "sand and water", "salt from seawater",
    "ink dyes", "oil and water" or "iron and sulfur".

    Inputs:
        mixture (str): The mixture, in words (or one of the kinds in the table).

    Returns:
        dict: {"mixture kind", "method", "how"}.
    """
    words = text(mixture, "mixture").lower()
    for key in SEPARATION:
        if words == key:
            method, how = SEPARATION[key]
            return {"mixture kind": key, "method": method, "how": how}
    for word, kind in SEPARATION_WORDS:
        if word in words:
            if word == "salt" and ("water" in words and ("pure water" in words or "drinking" in words)):
                kind = "soluble solid in liquid (keep the liquid)"
            method, how = SEPARATION[kind]
            return {"mixture kind": kind, "method": method, "how": how}
    raise ToolboxError("I could not tell the kind of mixture. Describe it (e.g. 'sand and water') or use one of: "
                       + "; ".join(SEPARATION))


@chemistry_operation("primary", "Changes", 'classify_change("rusting")')
def classify_change(change):
    """
    Is a change reversible (can be undone) or irreversible, and is it a physical change (no new substance) or a
    chemical change (a new substance forms: burning, rusting, cooking)?

    Inputs:
        change (str): For example "melting", "burning", "rusting", "dissolving", "cooking an egg".

    Returns:
        dict: {"change", "reversible", "kind", "explanation"}.
    """
    key = _key(CHANGES, change, "change")
    reversible, kind = CHANGES[key]
    why = "no new substance forms - only the state or arrangement changes" if kind == "physical" else \
        "a new substance forms, so it cannot easily be undone"
    return {"change": key, "reversible": reversible, "kind": kind, "explanation": why}


@chemistry_operation("primary", "Environment", 'recycling_code(1)')
def recycling_code(code):
    """
    What the number in the recycling triangle on a plastic item means (resin identification codes 1-7).

    Inputs:
        code (int): 1-7.

    Returns:
        dict: {"code", "plastic", "examples", "recycling"}.
    """
    from ._base import integer
    n = integer(code, "code", minimum=1, maximum=7)
    plastic, examples, recycling = RECYCLING[n]
    return {"code": n, "plastic": plastic, "examples": examples, "recycling": recycling}


@chemistry_operation("middle", "Acids and bases", 'ph_scale(3)')
def ph_scale(ph):
    """
    Where a pH sits: acidic below 7, neutral at 7, alkaline above (at 25 °C); [H⁺] = 10⁻ᵖᴴ, and the colours of
    universal indicator, litmus, phenolphthalein, methyl orange, methyl red and bromothymol blue.

    Inputs:
        ph (float): 0-14 (values a little outside are allowed for strong solutions).

    Returns:
        dict: {"pH", "nature", "strength" ("strongly", "mildly" or ""), "[H+] (mol/L)", "[OH-] (mol/L)",
        "indicator colours", "examples"}.
    """
    p = number(ph, "ph")
    if not -2 <= p <= 16:
        raise ToolboxError("'ph' must be between -2 and 16.")
    nature = "acidic" if p < 6.995 else ("neutral" if p <= 7.005 else "alkaline")
    strength = "strongly" if p < 3 or p > 11 else ("mildly" if p < 6.995 or p > 7.005 else "")
    colours = {"universal indicator": next(c for limit, c in UNIVERSAL if p < limit)}
    for name, (low, high, below, above) in INDICATORS.items():
        colours[name] = below if p < low else (above if p > high else f"in between ({below} → {above})")
    examples = [(1, "stomach acid"), (2.5, "lemon juice, vinegar"), (4.5, "tomato juice, black coffee (5)"),
                (6.5, "milk"), (7.5, "pure water, blood (7.4)"), (9, "sea water, baking soda"), (11, "milk of magnesia"),
                (12.5, "ammonia cleaner, limewater"), (17, "oven cleaner, drain cleaner")]
    return tidy({"pH": p, "nature": nature, "strength": strength, "[H+] (mol/L)": 10 ** -p, "[OH-] (mol/L)": 10 ** (p - 14),
                 "indicator colours": colours, "examples": next(e for limit, e in examples if p < limit)}, 4)


@chemistry_operation("middle", "Acids and bases", 'neutralisation("H2SO4", "NaOH")')
def neutralisation(acid, base):
    """
    Neutralisation: acid + base → salt + water (carbonates also give CO₂; ammonia gives an ammonium salt). Names
    the salt and balances the equation.

    Inputs:
        acid (str): HCl, HNO3, H2SO4, H3PO4, CH3COOH, H2CO3, HBr, HF (or the name, e.g. "sulfuric acid").
        base (str): NaOH, KOH, LiOH, Ca(OH)2, Mg(OH)2, Ba(OH)2, Al(OH)3, NH3, Na2CO3, CaCO3, CuO, MgO (or a name).

    Returns:
        dict: {"salt", "salt formula", "equation", "products"}.
    """
    from .equations import balance_equation
    a = _key(ACIDS, acid, "acid", ACID_ALIASES)
    b = _key(BASES, base, "base", BASE_ALIASES)
    acid_name, anion, anion_charge, anion_word = ACIDS[a]
    base_name, cation, cation_charge, cation_word = BASES[b]
    from math import gcd
    k = gcd(anion_charge, cation_charge)
    n_cat, n_an = anion_charge // k, cation_charge // k

    def group(formula, count):
        """
        A formula unit repeated, with brackets for polyatomic groups.

        Inputs:
            formula (str): The ion's formula.
            count (int):   How many.

        Returns:
            str: The text.
        """
        if count == 1:
            return formula
        multi = sum(1 for ch in formula if ch.isupper()) > 1
        return f"({formula}){count}" if multi else f"{formula}{count}"

    salt = group(cation, n_cat) + group(anion, n_an)
    if b == "NH3":
        products = [salt]
    elif b in ("Na2CO3", "CaCO3"):
        products = [salt, "H2O", "CO2"]
    else:
        products = [salt, "H2O"]
    equation = balance_equation(f"{a} + {b} -> {' + '.join(products)}")
    return {"salt": f"{cation_word} {anion_word}", "salt formula": salt, "equation": equation["balanced"],
            "products": products}


@chemistry_operation("middle", "Materials", 'reactivity_series("Zn", "Cu")')
def reactivity_series(metal, other=None):
    """
    The reactivity series K > Na > Li > Ca > Mg > Al > (C) > Zn > Fe > Sn > Pb > (H) > Cu > Hg > Ag > Au > Pt. A more
    reactive metal displaces a less reactive one from its salts; metals above hydrogen react with dilute acids;
    metals below carbon can be extracted from their oxides by heating with carbon.

    Inputs:
        metal (str):         A metal (symbol or name).
        other (str | None):  A second metal, to see whether the first displaces it.

    Returns:
        dict: {"metal", "position", "reacts with dilute acid", "extracted by", "displaces other", "series"}.
    """
    def find(value):
        """
        A metal's place in the series.

        Inputs:
            value (str): Symbol or name.

        Returns:
            str: Its symbol.
        """
        word = text(value, "metal").strip()
        sym = SERIES_NAMES.get(word.lower(), word[:1].upper() + word[1:].lower() if len(word) <= 2 else word)
        if sym not in SERIES:
            raise ToolboxError(f"'{value}' is not in the reactivity series ({', '.join(SERIES)}).")
        return sym

    m = find(metal)
    i = SERIES.index(m)
    extraction = "electrolysis of the molten compound" if i < SERIES.index("C") else (
        "heating the oxide with carbon" if i < SERIES.index("H") else ("heating the oxide or found free (native)"))
    result = {"metal": m, "position": i + 1, "reacts with dilute acid": i < SERIES.index("H"), "extracted by": extraction,
              "series": " > ".join(SERIES)}
    if other is not None:
        o = find(other)
        result["displaces other"] = i < SERIES.index(o)
        result["explanation"] = (f"{m} is more reactive than {o}, so it displaces {o} from its compounds"
                                 if i < SERIES.index(o) else f"{m} is less reactive than {o}: no displacement")
    return result


@chemistry_operation("middle", "Materials", 'fuel_energy("methane", 1)')
def fuel_energy(fuel, mass=1.0):
    """
    Energy released by burning a fuel (higher heating value) and the CO₂ produced - hydrogen gives the most energy
    per kg and no CO₂; coal gives the most CO₂ per unit of energy.

    Inputs:
        fuel (str):    hydrogen, methane, natural gas, lpg, petrol, kerosene, diesel, coal, ethanol, methanol,
                       wood, biogas, charcoal.
        mass (float):  kg burned (default 1).

    Returns:
        dict: {"fuel", "energy (MJ)", "CO2 (kg)", "CO2 per MJ (g)"}.
    """
    key = _key(FUELS, fuel, "fuel")
    m = positive(mass, "mass")
    energy, co2 = FUELS[key]
    return tidy({"fuel": key, "energy (MJ)": energy * m, "CO2 (kg)": co2 * m, "CO2 per MJ (g)": co2 / energy * 1000}, 4)


@chemistry_operation("high", "Practical work", 'ion_test("Cu2+")')
def ion_test(ion):
    """
    How to identify an ion or gas in the laboratory (qualitative analysis): flame tests, precipitates with sodium
    hydroxide, silver nitrate and barium chloride, and the gas tests (pop, glowing splint, limewater ...).

    Inputs:
        ion (str): For example "Cu2+", "Fe3+", "Cl-", "SO4^2-", "NH4+", "CO2", or a name such as "sulfate".

    Returns:
        dict: {"ion", "test"}.
    """
    key = _key(ION_TESTS, ion, "ion", ION_ALIASES)
    return {"ion": key, "test": ION_TESTS[key]}
