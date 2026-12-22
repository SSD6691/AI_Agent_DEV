"""
toolbox/physics package

Physics calculators for the study roadmap, from primary school to PhD research (all six stages). They are
registered in the shared operation registry (toolbox/maths/_core.py) with subject "physics", so the same
listing, search, help and compute functions work for them (toolbox.maths.catalog with subject="physics").
Importing this package imports every module below, which registers its operations.

Modules:
    _base                 shared helpers: the decorator, significant-figure rounding, "solve for the missing one"
    constants             CODATA 2022 constants (NIST, via SciPy), IAU astronomical values, NASA planet data
    units                 a safe unit reader, unit conversion (incl. °C/°F), dimensions, dimensional analysis
    mechanics             forces, motion, energy, rotation, gravitation (primary to high school)
    thermal               matter (elasticity, fluids), heat, gases, thermodynamics
    waves_optics          oscillations, waves, sound, geometric and wave optics
    electricity           circuits (incl. a Kirchhoff solver), electrostatics, magnetism, AC
    modern                photons, atoms, nuclei, relativity, particles, electronics, astronomy, lab work
    university_classical  Lagrangian/Hamiltonian mechanics, relativity, electromagnetism, optics, simulations
    university_quantum    quantum mechanics, statistical physics, atomic, solid-state and nuclear physics
    masters               master's level: advanced QM, QFT, general relativity, critical phenomena, condensed
                          matter, quantum optics and information (a circuit simulator), astrophysics, plasmas
    research              PhD research demos: unification, neutrino oscillation, Ising Monte Carlo (process pool),
                          topological chains, quantum error correction, turbulence, flocking, climate, solar cells
    sweep                 parameter_sweep: run any calculator over many values in parallel threads

Every operation returns JSON-friendly values (SI units, named in each result key) and raises ToolboxError on
bad input; formulas are read by the maths library's safe parser, which never runs code.
"""

from . import constants, units, mechanics, thermal, waves_optics, electricity, modern  # noqa: F401
from . import university_classical, university_quantum, masters, research, sweep      # noqa: F401
from .constants import CODATA_EDITION, value                                          # noqa: F401
