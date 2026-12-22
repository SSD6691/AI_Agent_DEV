"""
toolbox/chemistry package

Chemistry calculators for the study roadmap, primary school to PhD research (all six stages). They are
registered in the shared operation registry (toolbox/maths/_core.py) with subject "chemistry", so the same
listing, search, help and compute functions work for them (toolbox.maths.catalog with subject="chemistry").
Importing this package imports every module below, which registers its operations.

Modules:
    _base         the chemistry decorator; shared helpers come from toolbox/science.py
    elements      the periodic table (all 118 elements), electron configurations, trends, isotopes
    formula       a safe formula reader (brackets, hydrates, charges), molar mass, the mole, empirical formulas
    equations     balancing (incl. redox in acid or base), stoichiometry, limiting reagent, atom economy,
                  oxidation numbers, nuclear decay
    school        materials, states of matter, separation, changes, recycling, pH and indicators, neutralisation,
                  the reactivity series, fuels, tests for ions and gases
    physical      solutions and colligative properties, real gases, thermochemistry and Hess's law, equilibrium,
                  acids and bases (pH, buffers, titration curves, Ksp), electrochemistry, kinetics, vapour pressure
    structure     bond type, VSEPR shapes and point groups, MO diagrams, crystal field, 18-electron rule, Hückel,
                  Woodward-Hoffmann, aromaticity
    organic_bio   homologous series, isomers, unsaturation, functional-group tests, SMILES, amino acids, peptides,
                  DNA, enzyme kinetics, polymers
    analytical    titrations, Beer-Lambert, calibration, chromatography, gravimetry, Q test, IR and NMR tables,
                  NMR splitting, isotope patterns, water hardness
    masters       stage 5: Hammett, ee, isotope effects, term symbols, Wade's rules, Eyring, partition functions,
                  Butler-Volmer, Marcus, STO-3G Hartree-Fock (H2, HeH+), Lennard-Jones MD, exact mass, d spacings,
                  pharmacokinetics, Flory-Huggins, green metrics, battery capacity
    research      stage 6: small demonstrations of PhD research areas (flow reactors, energetic span, metal-metal
                  bonds, CBS extrapolation, BET, radiotracers, GWP, burnup ...)
    safety        the chemistry safety guardrail (screen() refuses making or using weapons or drugs and intent to
                  harm; the chat engine calls it before any model) and laboratory safety data

Every operation returns JSON-friendly values and raises ToolboxError on bad input; formulas, equations and
SMILES are read by small parsers that never run code.
"""

from . import elements, formula, equations, school, physical, structure, organic_bio, analytical  # noqa: F401
from . import masters, research, safety                                                             # noqa: F401
