"""
toolbox/chemistry/organic_bio.py

Organic chemistry and biochemistry (the "Organic basics", "Organic families" and "Applied" groups of the
high-school roadmap, and "Organic", "Biochemistry", "Applied branches" and "Skills" at university).

    homologous_series(family, carbons)   name, formula, condensed formula and molar mass of a straight-chain
                                         alkane, alkene, alkyne, alcohol, aldehyde, ketone, carboxylic acid, amine
                                         or chloroalkane
    alkane_isomers(carbons)              how many structural isomers an alkane has (1 to 20 carbons)
    degree_of_unsaturation(formula)      rings + π bonds from a molecular formula
    functional_group_test(group)         the laboratory test for a functional group
    smiles_formula(smiles)               molecular formula, mass, rings and functional groups from a SMILES string
                                         (a small reader of the organic subset; no external libraries)
    amino_acid_info(name)                the 20 standard amino acids
    peptide_properties(sequence)         formula, mass, charge at a pH and isoelectric point of a peptide
    dna_tools(sequence)                  complement, GC content, melting temperature, mRNA and protein
    michaelis_menten(vmax, km, substrate, inhibitor ...)   enzyme rate, with competitive / non-competitive inhibition
    enzyme_kinetics_fit(substrate, rates)  Vmax and Km from measured rates (non-linear least squares)
    polymer_molar_masses(chains)         number- and weight-average molar mass and dispersity

Amino-acid data: formulas of the free amino acids and pKa values of the side chains (Lehninger); pI values
(CRC Handbook). The codon table is the standard genetic code.
"""

import math
import re
from collections import Counter

from ..errors import ToolboxError
from ._base import chemistry_operation, integer, number, number_list, positive, text, tidy
from .formula import formula_mass, parse_formula, pretty

PREFIX = ["meth", "eth", "prop", "but", "pent", "hex", "hept", "oct", "non", "dec", "undec", "dodec", "tridec",
          "tetradec", "pentadec", "hexadec", "heptadec", "octadec", "nonadec", "icos"]
ALKANE_ISOMERS = [1, 1, 1, 2, 3, 5, 9, 18, 35, 75, 159, 355, 802, 1858, 4347, 10359, 24894, 60523, 148284, 366319]

FUNCTIONAL_TESTS = {
    "alkene": "bromine water turns from orange to colourless (addition across C=C); also decolourises acidified KMnO4",
    "alkyne": "decolourises bromine water; terminal alkynes give a precipitate with ammoniacal silver nitrate",
    "alcohol": "sodium metal fizzes (H2); Lucas test: tertiary turns cloudy at once, secondary in about 5 minutes, "
               "primary not at room temperature; acidified dichromate turns orange to green for primary and secondary",
    "phenol": "neutral iron(III) chloride gives a violet colour; bromine water gives a white precipitate",
    "aldehyde": "Tollens' reagent gives a silver mirror; Fehling's or Benedict's solution gives a brick-red precipitate",
    "ketone": "2,4-DNP gives an orange precipitate (aldehydes too) but Tollens' gives no mirror; methyl ketones give a "
              "yellow iodoform precipitate with iodine and NaOH",
    "carboxylic acid": "sodium hydrogencarbonate fizzes (CO2 turns limewater milky); turns blue litmus red",
    "ester": "a sweet, fruity smell; hydrolysed by warm NaOH",
    "amine": "turns damp red litmus blue; a fishy smell; primary aliphatic amines give N2 bubbles with nitrous acid",
    "haloalkane": "warm with NaOH, acidify with HNO3, add AgNO3: white (Cl), cream (Br) or yellow (I) precipitate",
    "amide": "warm with NaOH: ammonia is given off",
    "starch": "iodine solution turns blue-black", "reducing sugar": "Benedict's solution turns brick red on warming",
    "protein": "biuret reagent turns from blue to purple", "fat": "a translucent spot on paper; emulsion test with ethanol",
}
FAMILIES = ("alkane", "alkene", "alkyne", "alcohol", "aldehyde", "ketone", "carboxylic acid", "amine", "chloroalkane")

# one-letter -> (three-letter, name, formula of the free amino acid, side-chain class, pI)
AMINO_ACIDS = {
    "G": ("Gly", "glycine", "C2H5NO2", "non-polar", 5.97), "A": ("Ala", "alanine", "C3H7NO2", "non-polar", 6.00),
    "S": ("Ser", "serine", "C3H7NO3", "polar", 5.68), "P": ("Pro", "proline", "C5H9NO2", "non-polar", 6.30),
    "V": ("Val", "valine", "C5H11NO2", "non-polar", 5.96), "T": ("Thr", "threonine", "C4H9NO3", "polar", 5.60),
    "C": ("Cys", "cysteine", "C3H7NO2S", "polar", 5.07), "L": ("Leu", "leucine", "C6H13NO2", "non-polar", 5.98),
    "I": ("Ile", "isoleucine", "C6H13NO2", "non-polar", 6.02), "N": ("Asn", "asparagine", "C4H8N2O3", "polar", 5.41),
    "D": ("Asp", "aspartic acid", "C4H7NO4", "acidic", 2.77), "Q": ("Gln", "glutamine", "C5H10N2O3", "polar", 5.65),
    "K": ("Lys", "lysine", "C6H14N2O2", "basic", 9.74), "E": ("Glu", "glutamic acid", "C5H9NO4", "acidic", 3.22),
    "M": ("Met", "methionine", "C5H11NO2S", "non-polar", 5.74), "H": ("His", "histidine", "C6H9N3O2", "basic", 7.59),
    "F": ("Phe", "phenylalanine", "C9H11NO2", "non-polar (aromatic)", 5.48),
    "R": ("Arg", "arginine", "C6H14N4O2", "basic", 10.76), "Y": ("Tyr", "tyrosine", "C9H11NO3", "polar (aromatic)", 5.66),
    "W": ("Trp", "tryptophan", "C11H12N2O2", "non-polar (aromatic)", 5.89),
}
# ionisable groups for the net-charge calculation: (pKa, charge when protonated)
PKA_TERMINI = {"N": (9.69, 1), "C": (2.34, 0)}
PKA_SIDE = {"D": (3.65, 0), "E": (4.25, 0), "C": (8.18, 0), "Y": (10.07, 0), "H": (6.00, 1), "K": (10.53, 1), "R": (12.48, 1)}

BASES = "TCAG"
CODON_AA = "FFLLSSSSYY**CC*WLLLLPPPPHHQQRRRRIIIMTTTTNNKKSSRRVVVVAAAADDEEGGGG"
CODONS = {a + b + c: CODON_AA[16 * i + 4 * j + k] for i, a in enumerate(BASES) for j, b in enumerate(BASES)
          for k, c in enumerate(BASES)}


@chemistry_operation("high", "Organic families", 'homologous_series("alcohol", 3)')
def homologous_series(family, carbons):
    """
    The straight-chain member of a homologous series with a given number of carbons: IUPAC name, molecular
    formula, general formula, condensed structure and molar mass (each member differs by CH₂).

    Inputs:
        family (str):   alkane, alkene, alkyne, alcohol, aldehyde, ketone, carboxylic acid, amine or chloroalkane.
        carbons (int):  1-20 (2+ for alkenes and alkynes, 3+ for ketones).

    Returns:
        dict: {"name", "molecular formula", "general formula", "condensed formula", "molar mass (g/mol)"}.
    """
    fam = text(family, "family").lower().strip().rstrip("s")
    fam = {"carboxylic acid": "carboxylic acid", "acid": "carboxylic acid", "halogenoalkane": "chloroalkane",
           "haloalkane": "chloroalkane"}.get(fam, fam)
    if fam not in FAMILIES:
        raise ToolboxError(f"Unknown family '{family}'. Choose one of: {', '.join(FAMILIES)}.")
    n = integer(carbons, "carbons", minimum=1, maximum=20)
    if fam in ("alkene", "alkyne") and n < 2:
        raise ToolboxError(f"An {fam} needs at least 2 carbons.")
    if fam == "ketone" and n < 3:
        raise ToolboxError("A ketone needs at least 3 carbons.")
    stem = PREFIX[n - 1]
    if fam == "alkane":
        name, counts, general = f"{stem}ane", {"C": n, "H": 2 * n + 2}, "CₙH₂ₙ₊₂"
        condensed = "CH4" if n == 1 else "CH3" + "CH2" * (n - 2) + "CH3"
    elif fam == "alkene":
        name = f"{stem}-1-ene" if n > 3 else f"{stem}ene"
        counts, general = {"C": n, "H": 2 * n}, "CₙH₂ₙ"
        condensed = "CH2=CH" + "CH2" * max(0, n - 3) + ("CH3" if n > 2 else "2")
    elif fam == "alkyne":
        name = f"{stem}-1-yne" if n > 3 else f"{stem}yne"
        counts, general = {"C": n, "H": 2 * n - 2}, "CₙH₂ₙ₋₂"
        condensed = "HC≡C" + "CH2" * max(0, n - 3) + ("CH3" if n > 2 else "H")
    elif fam == "alcohol":
        name = f"{stem}an-1-ol" if n > 2 else f"{stem}anol"
        counts, general = {"C": n, "H": 2 * n + 2, "O": 1}, "CₙH₂ₙ₊₁OH"
        condensed = ("CH3" + "CH2" * (n - 1) if n > 1 else "CH3") + "OH"
    elif fam == "aldehyde":
        name, counts, general = f"{stem}anal", {"C": n, "H": 2 * n, "O": 1}, "CₙH₂ₙO (R-CHO)"
        condensed = ("CH3" + "CH2" * (n - 2) if n > 1 else "H") + "CHO"
    elif fam == "ketone":
        name = f"{stem}an-2-one" if n > 4 else f"{stem}anone"
        counts, general = {"C": n, "H": 2 * n, "O": 1}, "CₙH₂ₙO (R-CO-R')"
        condensed = "CH3CO" + "CH2" * (n - 3) + "CH3"
    elif fam == "carboxylic acid":
        name = f"{stem}anoic acid"
        counts, general = {"C": n, "H": 2 * n, "O": 2}, "CₙH₂ₙO₂ (R-COOH)"
        condensed = ("CH3" + "CH2" * (n - 2) if n > 1 else "H") + "COOH"
    elif fam == "amine":
        name = f"{stem}an-1-amine" if n > 2 else f"{stem}anamine"
        counts, general = {"C": n, "H": 2 * n + 3, "N": 1}, "CₙH₂ₙ₊₁NH₂"
        condensed = ("CH3" + "CH2" * (n - 1) if n > 1 else "CH3") + "NH2"
    else:
        name = f"1-chloro{stem}ane" if n > 2 else f"chloro{stem}ane"
        counts, general = {"C": n, "H": 2 * n + 1, "Cl": 1}, "CₙH₂ₙ₊₁Cl"
        condensed = ("CH3" + "CH2" * (n - 1) if n > 1 else "CH3") + "Cl"
    return tidy({"name": name, "molecular formula": pretty(counts), "general formula": general,
                 "condensed formula": condensed, "molar mass (g/mol)": formula_mass(counts)}, 7)


@chemistry_operation("high", "Organic basics", 'alkane_isomers(6)')
def alkane_isomers(carbons):
    """
    The number of structural (constitutional) isomers of the alkane CₙH₂ₙ₊₂ - 2 for butane, 3 for pentane, 5 for
    hexane, 75 for decane, 366 319 for icosane (OEIS A000602).

    Inputs:
        carbons (int): 1-20.

    Returns:
        dict: {"alkane", "formula", "structural isomers"}.
    """
    n = integer(carbons, "carbons", minimum=1, maximum=20)
    return {"alkane": f"{PREFIX[n - 1]}ane", "formula": pretty({"C": n, "H": 2 * n + 2}), "structural isomers": ALKANE_ISOMERS[n - 1]}


@chemistry_operation("high", "Organic basics", 'degree_of_unsaturation("C6H6")')
def degree_of_unsaturation(formula):
    """
    Degree of unsaturation (double-bond equivalents) from a molecular formula: DBE = C - H/2 - X/2 + N/2 + 1, each
    ring or double bond counting 1 and a triple bond 2 (benzene: 4 = one ring + three C=C). O and S do not count.

    Inputs:
        formula (str): For example "C6H6", "C2H4O2", "C5H5N".

    Returns:
        dict: {"formula", "degree of unsaturation", "meaning"}.
    """
    counts = parse_formula(formula).counts
    c = counts.get("C", 0) + counts.get("Si", 0)
    h = counts.get("H", 0) + sum(counts.get(x, 0) for x in ("F", "Cl", "Br", "I"))
    nn = counts.get("N", 0) + counts.get("P", 0)
    if not c:
        raise ToolboxError("This formula has no carbon; DBE is for organic molecules.")
    dbe = c - h / 2 + nn / 2 + 1
    if dbe < 0 or dbe != int(dbe):
        meaning = "not a valid neutral molecule (a negative or half value - check the formula, or it is an ion or radical)"
    elif dbe == 0:
        meaning = "saturated, no rings"
    elif dbe >= 4 and c >= 6:
        meaning = f"{dbe:g} rings or π bonds - possibly a benzene ring (4)"
    else:
        meaning = "1 ring or π bond" if dbe == 1 else f"{dbe:g} rings or π bonds"
    return tidy({"formula": pretty(counts), "degree of unsaturation": dbe, "meaning": meaning})


@chemistry_operation("high", "Organic basics", 'functional_group_test("aldehyde")')
def functional_group_test(group):
    """
    The laboratory test that identifies a functional group (bromine water for alkenes, Tollens' for aldehydes,
    NaHCO₃ for acids, iron(III) chloride for phenols ...) and food tests (starch, sugars, proteins, fats).

    Inputs:
        group (str): alkene, alkyne, alcohol, phenol, aldehyde, ketone, carboxylic acid, ester, amine, haloalkane,
                     amide, starch, reducing sugar, protein, fat.

    Returns:
        dict: {"group", "test"}.
    """
    key = text(group, "group").lower().strip()
    key = {"acid": "carboxylic acid", "alcohols": "alcohol", "sugar": "reducing sugar", "glucose": "reducing sugar",
           "lipid": "fat", "halogenoalkane": "haloalkane"}.get(key, key.rstrip("s") if key not in FUNCTIONAL_TESTS else key)
    if key not in FUNCTIONAL_TESTS:
        raise ToolboxError(f"Unknown group '{group}'. Known: {', '.join(FUNCTIONAL_TESTS)}.")
    return {"group": key, "test": FUNCTIONAL_TESTS[key]}


# ---------------------------------------------------------------------------- SMILES

ORGANIC = {"B": 3, "C": 4, "N": 3, "O": 2, "P": 3, "S": 2, "F": 1, "Cl": 1, "Br": 1, "I": 1}
AROMATIC = {"b": "B", "c": "C", "n": "N", "o": "O", "p": "P", "s": "S"}
SMILES_TOKEN = re.compile(r"Cl|Br|\[[^\]]+\]|[BCNOPSFI]|[bcnops]|[=#:$/\\\-]|\(|\)|%\d\d|\d|\.")


def _parse_smiles(smiles):
    """
    Read a SMILES string into atoms and bonds (organic subset, brackets, branches, rings, charges, isotopes).

    Inputs:
        smiles (str): For example "CCO", "c1ccccc1", "CC(=O)O", "[NH4+]".

    Returns:
        tuple[list[dict], list[tuple]]: atoms {"el", "aromatic", "h" (explicit or None), "charge"} and bonds
        (i, j, order) with aromatic bonds as 1.5.
    """
    source = text(smiles, "smiles").strip()
    if len(source) > 400:
        raise ToolboxError("That SMILES is too long (at most 400 characters).")
    atoms, bonds, stack, rings = [], [], [], {}
    previous, pending = None, None
    position_ = 0
    for match in SMILES_TOKEN.finditer(source):
        if match.start() != position_:
            raise ToolboxError(f"Cannot read '{source[position_:match.start()]}' in the SMILES.")
        position_ = match.end()
        tok = match.group()
        if tok in "=#:$-/\\":
            pending = {"=": 2, "#": 3, "$": 4, ":": 1.5}.get(tok, 1)
            continue
        if tok == "(":
            stack.append(previous)
            continue
        if tok == ")":
            if not stack:
                raise ToolboxError("Unbalanced brackets in the SMILES.")
            previous = stack.pop()
            continue
        if tok == ".":
            previous = None
            continue
        if tok.isdigit() or tok.startswith("%"):
            label = tok.lstrip("%")
            if previous is None:
                raise ToolboxError("A ring number must follow an atom.")
            if label in rings:
                other, order = rings.pop(label)
                order = pending or order
                if order is None:
                    order = 1.5 if atoms[other]["aromatic"] and atoms[previous]["aromatic"] else 1
                bonds.append((other, previous, order))
            else:
                rings[label] = (previous, pending)
            pending = None
            continue
        if tok.startswith("["):
            inner = re.fullmatch(r"\[(\d*)([A-Z][a-z]?|[bcnops])(@*)(H\d?)?([+-]\d*|\++|-+)?(?::\d+)?\]", tok)
            if not inner:
                raise ToolboxError(f"Cannot read the atom {tok}.")
            el = inner.group(2)
            aromatic = el in AROMATIC
            el = AROMATIC.get(el, el)
            h = inner.group(4)
            hcount = 0 if not h else (int(h[1:]) if len(h) > 1 else 1)
            ch = inner.group(5) or ""
            charge = 0 if not ch else ((1 if ch[0] == "+" else -1) * (int(ch[1:]) if ch[1:].isdigit() else len(ch)))
            atom = {"el": el, "aromatic": aromatic, "h": hcount, "charge": charge}
        else:
            aromatic = tok in AROMATIC
            atom = {"el": AROMATIC.get(tok, tok), "aromatic": aromatic, "h": None, "charge": 0}
        from .elements import SYMBOLS
        if atom["el"] not in SYMBOLS:
            raise ToolboxError(f"Unknown element {atom['el']} in the SMILES.")
        atoms.append(atom)
        index = len(atoms) - 1
        if previous is not None:
            order = pending if pending is not None else (1.5 if atoms[previous]["aromatic"] and aromatic else 1)
            bonds.append((previous, index, order))
        previous, pending = index, None
    if position_ != len(source):
        raise ToolboxError(f"Cannot read '{source[position_:]}' in the SMILES.")
    if stack:
        raise ToolboxError("Unbalanced brackets in the SMILES.")
    if rings:
        raise ToolboxError("A ring in the SMILES is not closed.")
    if not atoms:
        raise ToolboxError("The SMILES has no atoms.")
    return atoms, bonds


def _implicit_h(atoms, bonds):
    """
    Add implicit hydrogens to organic-subset atoms (default valence minus bonds; aromatic atoms use one valence
    for the π system).

    Inputs:
        atoms (list[dict]): Parsed atoms.
        bonds (list[tuple]): Parsed bonds.

    Returns:
        list[int]: Hydrogen count of each atom.
    """
    used = [0.0] * len(atoms)
    for i, j, order in bonds:
        o = 1 if order == 1.5 else order
        used[i] += o
        used[j] += o
    counts = []
    for k, atom in enumerate(atoms):
        if atom["h"] is not None:
            counts.append(atom["h"])
            continue
        valence = ORGANIC.get(atom["el"])
        if valence is None:
            counts.append(0)
            continue
        if atom["el"] in ("N", "P") and used[k] > 3:
            valence = 5
        if atom["el"] == "S" and used[k] > 2:
            valence = 4 if used[k] <= 4 else 6
        h = valence - used[k] - (1 if atom["aromatic"] else 0)
        counts.append(max(int(round(h)), 0))
    return counts


@chemistry_operation("university", "Skills", 'smiles_formula("CC(=O)Oc1ccccc1C(=O)O")')
def smiles_formula(smiles):
    """
    Read a SMILES string (the line notation for molecules used by chemistry databases) and give the molecular
    formula, molar mass, degree of unsaturation, rings, aromatic atoms and the functional groups found. Aspirin:
    CC(=O)Oc1ccccc1C(=O)O → C₉H₈O₄, 180.16 g/mol. Reads the organic subset (B C N O P S F Cl Br I), aromatic
    lowercase atoms, [bracket atoms] with H counts and charges, branches, ring numbers and bond symbols.

    Inputs:
        smiles (str): For example "CCO" (ethanol), "c1ccccc1" (benzene), "CC(=O)O" (acetic acid).

    Returns:
        dict: {"formula", "molar mass (g/mol)", "atoms (heavy)", "bonds", "rings", "aromatic atoms",
        "degree of unsaturation", "functional groups", "charge"}.
    """
    atoms, bonds = _parse_smiles(smiles)
    hs = _implicit_h(atoms, bonds)
    counts = Counter()
    for atom, h in zip(atoms, hs):
        counts[atom["el"]] += 1
        if h:
            counts["H"] += h
    charge = sum(a["charge"] for a in atoms)
    components = len(atoms)
    parent = list(range(len(atoms)))

    def find(x):
        """
        Union-find root (to count molecules and rings).

        Inputs:
            x (int): An atom.

        Returns:
            int: Its root.
        """
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for i, j, _ in bonds:
        ri, rj = find(i), find(j)
        if ri != rj:
            parent[ri] = rj
            components -= 1
    rings = len(bonds) - len(atoms) + components
    neighbours = {k: [] for k in range(len(atoms))}
    for i, j, order in bonds:
        neighbours[i].append((j, order))
        neighbours[j].append((i, order))
    groups = set()
    for k, atom in enumerate(atoms):
        el, h = atom["el"], hs[k]
        nb = neighbours[k]
        if el == "O":
            double_c = [j for j, o in nb if o == 2 and atoms[j]["el"] == "C"]
            single = [j for j, o in nb if o == 1]
            if double_c:
                c = double_c[0]
                others = [(j, o) for j, o in neighbours[c] if j != k]
                o_single = [j for j, o in others if o == 1 and atoms[j]["el"] == "O"]
                n_single = [j for j, o in others if o == 1 and atoms[j]["el"] == "N"]
                if o_single:
                    groups.add("carboxylic acid" if any(hs[j] for j in o_single) else "ester")
                elif n_single:
                    groups.add("amide")
                else:
                    carbons = sum(1 for j, _ in others if atoms[j]["el"] == "C")
                    halides = [j for j, o in others if atoms[j]["el"] in ("F", "Cl", "Br", "I")]
                    if hs[c]:
                        groups.add("aldehyde")
                    elif carbons >= 2:
                        groups.add("ketone")
                    elif halides:
                        groups.add("acyl halide")
            elif h and single and atoms[single[0]]["el"] == "C" and not any(
                    o == 2 and atoms[j]["el"] == "O" for j, o in neighbours[single[0]]):
                groups.add("phenol" if atoms[single[0]]["aromatic"] else "alcohol")
            elif len(single) == 2 and all(atoms[j]["el"] == "C" for j in single) and not any(
                    o == 2 for j in single for _, o in neighbours[j] if atoms[_]["el"] == "O"):
                groups.add("ether")
        elif el == "N" and not atom["aromatic"]:
            if any(o == 3 for _, o in nb):
                groups.add("nitrile")
            elif any(o == 2 and atoms[j]["el"] == "O" for j, o in nb) or atom["charge"] > 0 and any(atoms[j]["el"] == "O" for j, _ in nb):
                groups.add("nitro")
            elif nb and not any(atoms[j]["el"] == "C" and any(o2 == 2 and atoms[x]["el"] == "O" for x, o2 in neighbours[j])
                                for j, _ in nb) and any(atoms[j]["el"] == "C" for j, _ in nb):
                groups.add("amine")
        elif el in ("F", "Cl", "Br", "I"):
            on_carbonyl = any(any(o2 == 2 and atoms[x]["el"] == "O" for x, o2 in neighbours[j]) for j, _ in nb)
            if not on_carbonyl:
                groups.add("haloalkane" if not any(atoms[j]["aromatic"] for j, _ in nb) else "aryl halide")
        elif el == "C":
            for j, o in nb:
                if atoms[j]["el"] == "C" and o == 2:
                    groups.add("alkene")
                if atoms[j]["el"] == "C" and o == 3:
                    groups.add("alkyne")
    if any(a["aromatic"] for a in atoms):
        groups.add("aromatic ring")
    c = counts.get("C", 0)
    dbe = c - (counts.get("H", 0) + sum(counts.get(x, 0) for x in ("F", "Cl", "Br", "I"))) / 2 + counts.get("N", 0) / 2 + 1 if c else None
    order = ["C", "H"] + sorted(k for k in counts if k not in ("C", "H"))
    return tidy({"formula": pretty(counts, charge, [k for k in order if k in counts]), "molar mass (g/mol)": formula_mass(counts),
                 "atoms (heavy)": len(atoms), "bonds": len(bonds), "rings": rings, "molecules": components,
                 "aromatic atoms": sum(1 for a in atoms if a["aromatic"]), "degree of unsaturation": dbe,
                 "functional groups": sorted(groups), "charge": charge}, 7)


# ---------------------------------------------------------------------------- biochemistry

def _amino(code):
    """
    Find an amino acid by one-letter code, three-letter code or name.

    Inputs:
        code (str): "W", "Trp" or "tryptophan".

    Returns:
        str: The one-letter code.
    """
    word = text(code, "amino acid").strip()
    if len(word) == 1 and word.upper() in AMINO_ACIDS:
        return word.upper()
    for one, (three, name, *_ ) in AMINO_ACIDS.items():
        if word.lower() in (three.lower(), name.lower()):
            return one
    raise ToolboxError(f"Unknown amino acid '{code}'.")


@chemistry_operation("university", "Biochemistry", 'amino_acid_info("Trp")')
def amino_acid_info(name):
    """
    One of the 20 standard amino acids: codes, formula, molar mass, side-chain class, isoelectric point and the
    codons that encode it.

    Inputs:
        name (str): One-letter code ("W"), three-letter code ("Trp") or name ("tryptophan").

    Returns:
        dict: {"one-letter", "three-letter", "name", "formula", "molar mass (g/mol)", "side chain", "pI", "codons"}.
    """
    one = _amino(name)
    three, full, formula, kind, pi = AMINO_ACIDS[one]
    return tidy({"one-letter": one, "three-letter": three, "name": full, "formula": pretty(parse_formula(formula).counts),
                 "molar mass (g/mol)": formula_mass(parse_formula(formula).counts), "side chain": kind, "pI": pi,
                 "codons": sorted(c.replace("T", "U") for c, a in CODONS.items() if a == one)}, 7)


def _peptide_charge(seq, ph):
    """
    Net charge of a peptide at a pH (Henderson-Hasselbalch for each ionisable group).

    Inputs:
        seq (str): One-letter sequence.
        ph (float): The pH.

    Returns:
        float: The net charge.
    """
    groups = [PKA_TERMINI["N"], PKA_TERMINI["C"]] + [PKA_SIDE[a] for a in seq if a in PKA_SIDE]
    total = 0.0
    for pka, protonated_charge in groups:
        fraction_protonated = 1 / (1 + 10 ** (ph - pka))
        total += fraction_protonated * protonated_charge + (1 - fraction_protonated) * (protonated_charge - 1)
    return total


@chemistry_operation("university", "Biochemistry", 'peptide_properties("GAVLK")')
def peptide_properties(sequence, ph=7.0):
    """
    Properties of a peptide or protein from its one-letter sequence: molecular formula and mass (amino acids joined
    with the loss of one water per peptide bond), net charge at a pH and the isoelectric point (where the charge is
    zero, found by bisection).

    Inputs:
        sequence (str): One-letter codes, e.g. "GAVLK" (1-5000 residues).
        ph (float):     pH for the net charge (default 7).

    Returns:
        dict: {"length", "formula", "molar mass (g/mol)", "net charge at pH", "isoelectric point", "composition"}.
    """
    seq = re.sub(r"\s", "", text(sequence, "sequence")).upper()
    bad = sorted(set(seq) - set(AMINO_ACIDS))
    if bad:
        raise ToolboxError(f"Unknown residue letters: {', '.join(bad)}.")
    if len(seq) > 5000:
        raise ToolboxError("At most 5000 residues.")
    counts = Counter()
    for a in seq:
        counts.update(parse_formula(AMINO_ACIDS[a][2]).counts)
    counts["H"] -= 2 * (len(seq) - 1)
    counts["O"] -= len(seq) - 1
    p = number(ph, "ph")
    lo, hi = 0.0, 14.0
    for _ in range(60):
        mid = (lo + hi) / 2
        if _peptide_charge(seq, mid) > 0:
            lo = mid
        else:
            hi = mid
    order = ["C", "H", "N", "O", "S"]
    return tidy({"length": len(seq), "formula": pretty(counts, order=[k for k in order if counts.get(k)]),
                 "molar mass (g/mol)": formula_mass(counts), "net charge at pH": _peptide_charge(seq, p),
                 "isoelectric point": (lo + hi) / 2, "composition": dict(Counter(seq).most_common())}, 6)


@chemistry_operation("university", "Biochemistry", 'dna_tools("ATGGCCATTGTAATGGGCCGCTGA")')
def dna_tools(sequence):
    """
    Working with a DNA sequence: the complementary and reverse-complement strands, GC content, a melting
    temperature (Wallace rule 2(A+T) + 4(G+C) below 14 bases, otherwise 64.9 + 41(GC - 16.4)/N), the mRNA it is
    transcribed into, and the protein translated from the first ATG (standard genetic code, stopping at a stop
    codon).

    Inputs:
        sequence (str): A, C, G, T (U is read as T), 1-100 000 bases.

    Returns:
        dict: {"length", "complement", "reverse complement", "GC content (%)", "melting temperature (°C)", "mRNA",
        "protein", "molecular weight single strand (g/mol)"}.
    """
    seq = re.sub(r"\s", "", text(sequence, "sequence")).upper().replace("U", "T")
    if set(seq) - set("ACGT"):
        raise ToolboxError("A DNA sequence uses only A, C, G and T.")
    if len(seq) > 100_000:
        raise ToolboxError("At most 100 000 bases.")
    pair = str.maketrans("ACGT", "TGCA")
    gc = seq.count("G") + seq.count("C")
    n = len(seq)
    tm = 2 * (n - gc) + 4 * gc if n < 14 else 64.9 + 41 * (gc - 16.4) / n
    start = seq.find("ATG")
    protein = ""
    if start >= 0:
        for i in range(start, len(seq) - 2, 3):
            aa = CODONS[seq[i:i + 3]]
            if aa == "*":
                break
            protein += aa
    mw = seq.count("A") * 313.21 + seq.count("T") * 304.2 + seq.count("C") * 289.18 + seq.count("G") * 329.21 - 61.96
    show = lambda s: s if len(s) <= 300 else s[:300] + "..."                # noqa: E731
    return tidy({"length": n, "complement": show(seq.translate(pair)), "reverse complement": show(seq.translate(pair)[::-1]),
                 "GC content (%)": gc / n * 100, "melting temperature (°C)": tm, "mRNA": show(seq.replace("T", "U")),
                 "protein": show(protein) or "(no ATG start codon)", "molecular weight single strand (g/mol)": mw}, 6)


@chemistry_operation("university", "Biochemistry", 'michaelis_menten(10, 2, 5)')
def michaelis_menten(vmax, km, substrate, inhibitor=0.0, ki=None, inhibition="competitive"):
    """
    Enzyme kinetics: the Michaelis-Menten rate v = Vmax [S] / (Km + [S]) (half the maximum rate when [S] = Km),
    with competitive inhibition (apparent Km rises by 1 + [I]/Ki) or non-competitive inhibition (apparent Vmax
    falls by the same factor).

    Inputs:
        vmax (float):       Vmax.
        km (float):         Km (same unit as [S]).
        substrate (float):  [S].
        inhibitor (float):  [I] (default 0).
        ki (float | None):  Ki of the inhibitor.
        inhibition (str):   "competitive" or "non-competitive".

    Returns:
        dict: {"rate", "fraction of Vmax", "apparent Km", "apparent Vmax"}.
    """
    v, k, s = positive(vmax, "vmax"), positive(km, "km"), positive(substrate, "substrate", allow_zero=True)
    i = positive(inhibitor, "inhibitor", allow_zero=True)
    factor = 1.0
    if i:
        if ki is None:
            raise ToolboxError("With an inhibitor give its Ki.")
        factor = 1 + i / positive(ki, "ki")
    kind = text(inhibition, "inhibition").lower().replace("-", "").replace(" ", "")
    if kind not in ("competitive", "noncompetitive"):
        raise ToolboxError("'inhibition' must be competitive or non-competitive.")
    km_app, v_app = (k * factor, v) if kind == "competitive" else (k, v / factor)
    rate = v_app * s / (km_app + s)
    return tidy({"rate": rate, "fraction of Vmax": rate / v, "apparent Km": km_app, "apparent Vmax": v_app}, 6)


@chemistry_operation("university", "Biochemistry", 'enzyme_kinetics_fit([0.5, 1, 2, 4, 8], [2.0, 3.3, 5.0, 6.7, 8.0])')
def enzyme_kinetics_fit(substrate, rates):
    """
    Fit Vmax and Km to measured initial rates by non-linear least squares on the Michaelis-Menten equation (better
    than the Lineweaver-Burk double-reciprocal plot, whose straight-line values are given too).

    Inputs:
        substrate (list[float]): [S] values (at least 3).
        rates (list[float]):     Initial rates v.

    Returns:
        dict: {"Vmax", "Km", "Vmax error", "Km error", "Lineweaver-Burk Vmax", "Lineweaver-Burk Km"}.
    """
    import numpy as np
    from scipy.optimize import curve_fit
    s, v = number_list(substrate, "substrate", minimum=3), number_list(rates, "rates", minimum=3)
    if len(s) != len(v) or any(x <= 0 for x in s + v):
        raise ToolboxError("Give matching lists of positive substrate concentrations and rates.")
    model = lambda x, vmax, km: vmax * x / (km + x)                      # noqa: E731
    try:
        params, cov = curve_fit(model, np.array(s), np.array(v), p0=[max(v) * 1.2, float(np.median(s))], maxfev=10000)
    except RuntimeError:
        raise ToolboxError("The fit did not converge; check the data.")
    errors = np.sqrt(np.diag(cov)) if np.all(np.isfinite(cov)) else [None, None]
    slope, intercept = np.polyfit(1 / np.array(s), 1 / np.array(v), 1)
    return tidy({"Vmax": float(params[0]), "Km": float(params[1]), "Vmax error": float(errors[0]) if errors[0] is not None else None,
                 "Km error": float(errors[1]) if errors[1] is not None else None,
                 "Lineweaver-Burk Vmax": 1 / intercept if intercept else None,
                 "Lineweaver-Burk Km": slope / intercept if intercept else None}, 6)


@chemistry_operation("university", "Applied branches", 'polymer_molar_masses([[10, 10000], [20, 20000], [10, 50000]])')
def polymer_molar_masses(chains, repeat_unit=None):
    """
    Average molar masses of a polymer sample: number average Mn = Σ nᵢMᵢ / Σ nᵢ, weight average Mw = Σ nᵢMᵢ² / Σ nᵢMᵢ,
    dispersity Đ = Mw/Mn (1 for identical chains), and with the repeat unit the degree of polymerisation Mn / M₀.

    Inputs:
        chains (list[[number, molar mass]]): How many chains (or moles) of each molar mass (g/mol).
        repeat_unit (str | None):            The repeat unit's formula, e.g. "C2H4" for polyethylene.

    Returns:
        dict: {"Mn (g/mol)", "Mw (g/mol)", "dispersity", "degree of polymerisation"}.
    """
    if not isinstance(chains, (list, tuple)) or not chains:
        raise ToolboxError("'chains' must be a list of [number, molar mass].")
    rows = [number_list(c, "chain", minimum=2, maximum=2) for c in chains]
    if any(n < 0 or m <= 0 for n, m in rows) or sum(n for n, _ in rows) == 0:
        raise ToolboxError("Numbers must not be negative and molar masses must be positive.")
    total_n = sum(n for n, _ in rows)
    total_w = sum(n * m for n, m in rows)
    mn = total_w / total_n
    mw = sum(n * m * m for n, m in rows) / total_w
    result = {"Mn (g/mol)": mn, "Mw (g/mol)": mw, "dispersity": mw / mn}
    if repeat_unit is not None:
        result["degree of polymerisation"] = mn / formula_mass(parse_formula(repeat_unit).counts)
    return tidy(result, 6)
