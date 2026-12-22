"""
toolbox/subjects/roadmap/physics.py

The physics part of the study roadmap: six stages from primary school to PhD research, each with its topic
groups, resources (from the roadmap, plus free resources added from the open internet and marked "web"), a
table of free resources and standard textbooks, and the checkpoint that says when to move on.
"""

from toolbox.subjects.roadmap._build import link, row, stage, web

KHAN = link("Khan Academy science", "https://www.khanacademy.org/science")
NCERT = "https://ncert.nic.in/textbook.php"
PHET = link("PhET simulations", "https://phet.colorado.edu/")
TONG = "https://davidtong.org/teaching"

STAGES = [
    stage("primary", """
        Forces and motion: pushes and pulls, friction, magnets, gravity, floating and sinking
        Energy: sources of energy, heat and temperature, simple circuits, electrical safety
        Light and sound: light sources, shadows, reflection, vibrations, loud and soft, high and low
        Earth and space: day and night, seasons, phases of the moon, eclipses, planets, weather
        Measurement: length, mass, time, temperature, fair tests
    """, resources=[KHAN, link("NCERT textbooks", NCERT), PHET,
                    web("DIKSHA", "https://diksha.gov.in/", "India's national school learning platform")],
          checkpoint="you can plan a simple fair test and explain what it showed."),
    stage("middle", """
        Measurement: SI units, volume, density, reading instruments
        Motion and forces: speed, distance-time graphs, balanced and unbalanced forces, friction, pressure, simple machines, moments
        Energy: forms, conservation, work, power, efficiency, renewable and non-renewable sources
        Heat: conduction, convection, radiation, expansion, changes of state, particle model
        Light: reflection, refraction, mirrors, lenses, the eye, colour, dispersion
        Sound: pitch, loudness, frequency, echo, ultrasound
        Electricity and magnetism: current, voltage, resistance, series and parallel circuits, static charge, electromagnets
        Space: solar system, stars, galaxies, satellites
    """, resources=[KHAN, link("Khan Academy NCERT science", "https://www.khanacademy.org/science/in-science-ncert"),
                    link("NCERT textbooks, classes 6 to 8", NCERT), PHET,
                    web("The Physics Classroom", "https://www.physicsclassroom.com/", "tutorials and practice, school level"),
                    web("Falstad circuit simulator", "https://www.falstad.com/circuit/", "build and watch circuits")],
          checkpoint="you can read a distance-time graph and work out current in a simple circuit."),
    stage("high", """
        Foundations: units, dimensions, errors, significant figures, vectors
        Mechanics: kinematics, projectiles, Newton's laws, friction, circular motion, work, energy, momentum, collisions, centre of mass, rotation, torque, gravitation, orbits
        Matter: elasticity, fluids, buoyancy, Bernoulli's principle, viscosity, surface tension
        Thermal physics: calorimetry, thermal expansion, heat transfer, kinetic theory, gas laws, laws of thermodynamics, heat engines
        Oscillations and waves: simple harmonic motion, resonance, standing waves, beats, Doppler effect
        Electricity: Coulomb's law, field, potential, Gauss's law, capacitors, Ohm's law, Kirchhoff's laws, bridges, meters
        Magnetism: magnetic force, Biot-Savart and Ampère's laws, magnetic materials, induction, AC circuits, transformers, electromagnetic waves
        Optics: reflection, refraction, lenses, instruments, interference, diffraction, polarisation
        Modern physics: photoelectric effect, matter waves, atomic models, X-rays, nuclei, radioactivity, fission, fusion, introductory special relativity, elementary particles
        Electronics: diodes, transistors, logic gates, communication systems
        Astronomy: stars, the expanding universe, Kepler's laws
        Practical work: experiments, graphs, uncertainty analysis
    """, resources=[link("NCERT textbooks, classes 9 to 12", NCERT), KHAN,
                    link("OpenStax science", "https://openstax.org/subjects/science"),
                    web("HyperPhysics", "http://hyperphysics.phy-astr.gsu.edu/hbase/hframe.html", "concept maps of all of physics"),
                    web("SWAYAM", "https://swayam.gov.in/", "free courses from Indian universities")],
          books=["Concepts of Physics by H. C. Verma (problem practice)"],
          checkpoint="you can solve multi-step mechanics and circuit problems using calculus."),
    stage("university", """
        Mathematical physics: vector calculus, differential equations, complex analysis, linear algebra, tensors, special functions, Fourier methods, Green's functions, group theory basics
        Classical mechanics: central forces, rigid bodies, non-inertial frames, Lagrangian and Hamiltonian mechanics, small oscillations, canonical transformations
        Relativity: Lorentz transformations, spacetime, four-vectors, relativistic dynamics
        Electromagnetism: electrostatics, magnetostatics, Maxwell's equations, boundary problems, waves, radiation, waveguides, relativistic form
        Quantum mechanics: Schrödinger equation, operators, harmonic oscillator, hydrogen atom, spin, angular momentum, identical particles, perturbation theory, variational method, scattering
        Thermal and statistical physics: ensembles, partition functions, Bose-Einstein and Fermi-Dirac statistics, phase transitions, transport
        Waves and optics: Fourier optics, coherence, lasers, fibre optics, holography
        Atomic and molecular physics: fine structure, Zeeman and Stark effects, molecular spectra, selection rules
        Solid state: crystals, reciprocal lattice, phonons, band theory, semiconductors, magnetism, superconductivity
        Nuclear and particle physics: nuclear models, decays, reactions, accelerators, detectors, quarks, leptons, symmetries, Standard Model basics
        Other core areas: fluid mechanics, astrophysics, cosmology basics, analogue and digital electronics, acoustics, computational physics, laboratory methods, data analysis
    """, table=[
        row("Whole core, for intuition", [link("The Feynman Lectures", "https://www.feynmanlectures.caltech.edu/")],
            "Halliday, Resnick and Walker"),
        row("Introductory mechanics", [link("MIT 8.01SC", "https://ocw.mit.edu/courses/8-01sc-classical-mechanics-fall-2016/resources/lecture-videos/")],
            "Kleppner and Kolenkow"),
        row("Advanced mechanics", [link("Tong, Classical Dynamics", f"{TONG}/classical-dynamics/")], "Taylor; Goldstein"),
        row("Electromagnetism", [link("Tong, Electromagnetism", f"{TONG}/electromagnetism/")],
            "Griffiths, Introduction to Electrodynamics"),
        row("Quantum mechanics", [link("MIT 8.04", "https://ocw.mit.edu/courses/8-04-quantum-physics-i-spring-2016/pages/video-lectures/"),
                                  link("Tong, Quantum Mechanics", f"{TONG}/quantum-mechanics/")],
            "Griffiths, Introduction to Quantum Mechanics"),
        row("Statistical physics", [link("Tong, Statistical Physics", f"{TONG}/statistical-physics/")], "Schroeder, Thermal Physics"),
        row("Solid state", [link("Tong, Solid State Physics", f"{TONG}/solid-state-physics/")], "Kittel; Ashcroft and Mermin"),
        row("Fluids", [link("Tong, Fluid Mechanics", f"{TONG}/fluid-mechanics/")], "Kundu and Cohen"),
        row("Particle physics", [link("Tong, Particle Physics", f"{TONG}/particle-physics/")],
            "Griffiths, Introduction to Elementary Particles"),
        row("Cosmology", [link("Tong, Cosmology", f"{TONG}/cosmology/")], "Ryden"),
        row("Mathematical methods", [link("Tong, Vector Calculus", f"{TONG}/vector-calculus/")], "Boas; Arfken and Weber"),
    ], resources=[link("The Theoretical Minimum by Leonard Susskind (a gentler video route)", "https://theoreticalminimum.com/courses"),
                  link("NPTEL physics courses", "https://nptel.ac.in/courses"),
                  web("OpenStax University Physics", "https://openstax.org/details/books/university-physics-volume-1",
                      "free calculus-based textbook (3 volumes)"),
                  web("LibreTexts Physics", "https://phys.libretexts.org/", "open textbooks for every core course"),
                  web("MIT 8.02 Electricity and Magnetism", "https://ocw.mit.edu/courses/8-02-physics-ii-electricity-and-magnetism-spring-2007/",
                      "lectures and problem sets"),
                  web("NIST fundamental constants", "https://physics.nist.gov/cuu/Constants/", "CODATA values of the constants")],
          checkpoint="you can solve the hydrogen atom and derive electromagnetic waves from Maxwell's equations."),
    stage("masters", """
        Advanced quantum mechanics: path integrals, relativistic wave equations, second quantisation, scattering theory, density matrices
        Quantum field theory: canonical and path integral quantisation, Feynman diagrams, QED, renormalisation, non-abelian gauge theory, QCD, electroweak theory, Higgs mechanism
        General relativity: curved spacetime, Einstein's equations, black holes, gravitational waves, cosmology
        Advanced statistical physics: critical phenomena, renormalisation group, field theory methods, kinetic theory, non-equilibrium processes
        Condensed matter: many-body theory, Fermi liquids, BCS theory, magnetism, quantum Hall effect, topological insulators
        Atomic, molecular and optical physics: quantum optics, laser cooling, light-matter interaction, nonlinear optics
        Quantum information: qubits, entanglement, algorithms, error correction, open quantum systems
        Astrophysics: stellar structure, galactic dynamics, radiative processes, high-energy astrophysics
        Plasma physics: magnetohydrodynamics, waves, instabilities, confinement
        Nuclear and particle physics: nuclear structure, reactions, phenomenology, detector physics
        Methods: group theory, differential geometry, nonlinear dynamics, chaos, Monte Carlo, density functional theory, numerical simulation
        Applied fields: biophysics, medical physics, geophysics, materials physics, photonics, semiconductor devices
    """, table=[
        row("Quantum field theory", [link("Tong, Quantum Field Theory", f"{TONG}/quantum-field-theory/")],
            "Peskin and Schroeder; Schwartz"),
        row("Standard Model", [link("Tong, The Standard Model", f"{TONG}/standard-model/")], "Halzen and Martin"),
        row("General relativity", [link("MIT 8.962", "https://ocw.mit.edu/courses/8-962-general-relativity-spring-2020/video_galleries/"),
                                   link("Tong, General Relativity", f"{TONG}/general-relativity/")], "Carroll; Wald"),
        row("Statistical mechanics", [link("MIT 8.333", "https://ocw.mit.edu/courses/8-333-statistical-mechanics-i-statistical-mechanics-of-particles-fall-2013/"),
                                      link("Tong, Statistical Field Theory", f"{TONG}/statistical-field-theory/")],
            "Pathria; Kardar"),
        row("Quantum information", [link("Preskill, Caltech Ph219", "https://preskill.caltech.edu/ph219/")], "Nielsen and Chuang"),
        row("Quantum mechanics", [link("Tong, Topics in Quantum Mechanics", f"{TONG}/topics-in-quantum-mechanics/")], "Sakurai"),
        row("Electrodynamics", [link("Tong, Electromagnetism", f"{TONG}/electromagnetism/")], "Jackson"),
    ], resources=[link("Gerard 't Hooft, How to become a good theoretical physicist",
                       "https://webspace.science.uu.nl/~hooft101/theorist.html"),
                  web("MIT 8.05 Quantum Physics II", "https://ocw.mit.edu/courses/8-05-quantum-physics-ii-fall-2013/",
                      "the next step after 8.04"),
                  web("PIRSA (Perimeter Institute lectures)", "https://pirsa.org/", "recorded graduate courses and talks")],
          checkpoint="you can calculate a one-loop correction, or the equivalent standard calculation in your own field."),
    stage("phd", """
        High-energy theory: supersymmetry, grand unification, effective field theory, scattering amplitudes, lattice gauge theory, conformal field theory, string theory, holography, quantum gravity
        High-energy experiment: collider physics, neutrino experiments, flavour physics, dark matter detection, accelerator physics, detector development
        Gravity and cosmology: black hole thermodynamics, numerical relativity, gravitational-wave astronomy, inflation, dark energy, cosmic microwave background, large-scale structure, loop quantum gravity
        Astrophysics: stellar evolution, supernovae, compact objects, galaxy formation, exoplanets, planetary science, solar and space physics, cosmic rays, multi-messenger astronomy, instrumentation
        Condensed matter: strongly correlated electrons, unconventional superconductivity, topological phases, spin liquids, 2D and moiré materials, spintronics, mesoscopic physics, disordered systems, ultrafast dynamics
        Atomic, molecular and optical: ultracold gases, quantum simulation, precision measurement, atomic clocks, attosecond science, cavity QED, atomic clusters, metamaterials, photonics
        Quantum science: fault-tolerant computing, quantum error correction, communication, sensing, foundations of quantum mechanics
        Nuclear physics: quark-gluon plasma, exotic nuclei, nuclear astrophysics, hadron structure, ab initio nuclear theory
        Statistical and nonlinear physics: stochastic thermodynamics, glasses, active matter, turbulence, pattern formation, solitons, complex networks, integrable systems, self-organisation
        Plasma and fusion: tokamaks, stellarators, inertial confinement, laser-plasma acceleration, astrophysical plasmas
        Soft and living matter: polymers, colloids, liquid crystals, membranes, molecular motors, neural and cellular physics
        Earth and environment: seismology, geomagnetism, atmospheric physics, ocean physics, climate physics
        Applied and interdisciplinary: nanophysics, medical imaging, radiation therapy, energy materials, computational physics, machine learning for physics, econophysics
        Other fields: mathematical physics, history and philosophy of physics, physics education research
    """, resources=[link("The Review of Particle Physics (particle data)", "https://pdg.lbl.gov/pdg.html"),
                    link("Tong, Gauge Theory", f"{TONG}/gauge-theory/"), link("Tong, String Theory", f"{TONG}/string-theory/"),
                    link("Tong, The Quantum Hall Effect", f"{TONG}/quantum-hall-effect/"),
                    link("Tong, Supersymmetric Field Theory", f"{TONG}/supersymmetric-field-theory/"),
                    link("arXiv: astro-ph, cond-mat, gr-qc, hep, nucl, nlin, physics and quant-ph", "https://arxiv.org/category_taxonomy"),
                    web("INSPIRE-HEP", "https://inspirehep.net/", "the high-energy physics literature database"),
                    web("NASA ADS / SciX", "https://ui.adsabs.harvard.edu/", "the astronomy and physics literature database")],
          books=["Review journals: Reviews of Modern Physics, Reports on Progress in Physics, Living Reviews in Relativity"]),
]
