"""
toolbox/subjects/roadmap/chemistry.py

The chemistry part of the study roadmap: six stages from primary school to PhD research, each with its topic
groups, resources (from the roadmap, plus free resources added from the open internet and marked "web"), a
table of free resources and standard textbooks, and the checkpoint that says when to move on.
"""

from toolbox.subjects.roadmap._build import link, row, stage, web

KHAN = link("Khan Academy science", "https://www.khanacademy.org/science")
NCERT = "https://ncert.nic.in/textbook.php"
PHET = link("PhET simulations", "https://phet.colorado.edu/")
LIBRE = "https://chem.libretexts.org/Bookshelves"

STAGES = [
    stage("primary", """
        Materials: wood, metal, plastic, glass, fabric, why each is used
        States of matter: solids, liquids, gases, melting, freezing, evaporation, condensation
        Mixing: dissolving, filtering, sieving, separating
        Changes: reversible and irreversible changes, burning, rusting, cooking
        Environment: air, water, water cycle, soil, recycling
    """, resources=[KHAN, link("NCERT textbooks", NCERT), PHET],
          checkpoint="you can say whether a change can be reversed and why."),
    stage("middle", """
        Matter: particle model, elements, compounds, mixtures, solutions, solubility
        Separation: filtration, distillation, crystallisation, chromatography
        Atoms and molecules: symbols, formulas, protons, neutrons, electrons, first look at the periodic table
        Reactions: physical and chemical changes, word and balanced equations, conservation of mass, combustion, oxidation, rusting
        Acids and bases: indicators, pH scale, neutralisation, salts
        Materials: metals, non-metals, reactivity, fuels, coal and petroleum, plastics, fibres
        Environment and safety: air and water pollution, greenhouse effect, lab safety
    """, resources=[link("Khan Academy NCERT science", "https://www.khanacademy.org/science/in-science-ncert"),
                    link("NCERT textbooks, classes 6 to 8", NCERT), PHET,
                    web("Ptable (interactive periodic table)", "https://ptable.com/", "properties, orbitals, isotopes"),
                    web("RSC Education", "https://edu.rsc.org/", "Royal Society of Chemistry experiments and resources")],
          checkpoint="you can balance simple chemical equations."),
    stage("high", """
        Quantities: mole concept, stoichiometry, limiting reagent, concentration, empirical formulas
        Atomic structure: quantum numbers, orbitals, electron configuration, periodic trends, isotopes, radioactivity
        Bonding: ionic, covalent, metallic, Lewis structures, VSEPR, hybridisation, molecular orbitals, hydrogen bonding, intermolecular forces
        States and solutions: gas laws, liquids, crystal structures, defects, Raoult's law, colligative properties
        Energy: enthalpy, Hess's law, entropy, Gibbs energy
        Equilibrium: equilibrium constants, Le Chatelier's principle, acids and bases, pH, buffers, solubility product
        Redox and electrochemistry: oxidation numbers, cells, Nernst equation, electrolysis, batteries, corrosion
        Kinetics and surfaces: rate laws, activation energy, catalysis, adsorption, colloids
        Inorganic: hydrogen, s, p, d and f blocks, metallurgy, coordination compounds, qualitative analysis
        Organic basics: nomenclature, isomerism, electronic effects, reaction mechanisms, purification
        Organic families: alkanes, alkenes, alkynes, aromatics, haloalkanes, alcohols, phenols, ethers, aldehydes, ketones, carboxylic acids, esters, amines
        Applied: biomolecules, polymers, medicines, food chemistry, detergents, environmental and green chemistry
        Practical work: titration, salt analysis, preparation of compounds, basic spectroscopy
    """, resources=[link("NCERT textbooks, classes 9 to 12", NCERT), KHAN,
                    link("OpenStax science", "https://openstax.org/subjects/science"),
                    link("LibreTexts introductory chemistry", f"{LIBRE}/Introductory_Chemistry"),
                    web("Chemguide", "https://www.chemguide.co.uk/", "clear explanations, school to first-year university"),
                    web("ChemCollective virtual labs", "https://www.chemcollective.org/", "virtual titrations and lab problems"),
                    web("MolView", "https://molview.org/", "draw a molecule and see it in 3D")],
          checkpoint="you can solve equilibrium problems and draw the mechanism of a simple substitution reaction."),
    stage("university", """
        Physical: thermodynamics, phase diagrams, quantum chemistry, statistical thermodynamics, kinetics, electrochemistry, photochemistry, surfaces and colloids
        Organic: stereochemistry, conformations, substitution, elimination, addition, aromaticity, carbonyl chemistry, enolates, rearrangements, pericyclic and radical reactions, heterocycles, protecting groups, retrosynthesis
        Inorganic: symmetry and group theory, crystal and ligand field theory, main group, transition metals, reaction mechanisms, organometallics, solid state, bioinorganic, lanthanides and actinides
        Analytical: sampling, titrations, gravimetry, chromatography, electroanalysis, atomic spectroscopy, thermal analysis, statistics, quality control
        Spectroscopy: UV-Vis, infrared, Raman, fluorescence, NMR, EPR, Mössbauer, mass spectrometry, X-ray diffraction
        Biochemistry: amino acids, proteins, enzymes, carbohydrates, lipids, nucleic acids, metabolism, bioenergetics
        Applied branches: polymer, industrial, environmental, nuclear, medicinal, food, forensic and materials chemistry
        Skills: laboratory technique, safety, chemical information, computational chemistry basics, math for chemists
    """, table=[
        row("General chemistry", [link("MIT 5.111SC", "https://ocw.mit.edu/courses/5-111sc-principles-of-chemical-science-fall-2014/"),
                                  link("LibreTexts General", f"{LIBRE}/General_Chemistry")], "Atkins and Jones"),
        row("Organic", [link("Master Organic Chemistry", "https://www.masterorganicchemistry.com/"),
                        link("LibreTexts Organic", f"{LIBRE}/Organic_Chemistry"),
                        link("MIT 5.12 handouts", "https://ocw.mit.edu/courses/5-12-organic-chemistry-i-spring-2003/pages/lecture-handouts")],
            "Clayden, Greeves and Warren"),
        row("Physical", [link("LibreTexts Physical", f"{LIBRE}/Physical_and_Theoretical_Chemistry_Textbook_Maps")],
            "Atkins; McQuarrie and Simon"),
        row("Inorganic", [link("LibreTexts Inorganic", f"{LIBRE}/Inorganic_Chemistry")], "Shriver and Atkins; Housecroft and Sharpe"),
        row("Analytical", [link("LibreTexts Analytical", f"{LIBRE}/Analytical_Chemistry")], "Harris; Skoog"),
        row("Biochemistry", [link("LibreTexts Biological", f"{LIBRE}/Biological_Chemistry")], "Lehninger"),
        row("Environmental", [link("LibreTexts Environmental", f"{LIBRE}/Environmental_Chemistry")], "Manahan"),
        row("Spectroscopy", [link("Kwan, NMR notes", "https://ekwan.github.io/notes.html")], "Pavia; Silverstein"),
    ], resources=[link("NPTEL chemistry courses", "https://nptel.ac.in/courses"),
                  web("PubChem", "https://pubchem.ncbi.nlm.nih.gov/", "data on millions of compounds (NIH)"),
                  web("NIST Chemistry WebBook", "https://webbook.nist.gov/chemistry/", "thermochemical and spectral data"),
                  web("IUPAC nomenclature", "https://iupac.org/what-we-do/nomenclature/", "the official naming rules")],
          checkpoint="you can plan a multi-step synthesis and work out an unknown structure from its NMR, IR and mass spectra."),
    stage("masters", """
        Advanced organic: physical organic chemistry, frontier orbital theory, asymmetric synthesis, organometallic coupling, total synthesis strategy, photochemistry
        Advanced inorganic: organometallic mechanisms, catalysis, magnetism, electronic spectra, cluster chemistry, bioinorganic systems, solid-state synthesis
        Advanced physical: molecular quantum mechanics, statistical mechanics, reaction dynamics, molecular spectroscopy, electrochemical kinetics
        Computational: Hartree-Fock, density functional theory, post-Hartree-Fock methods, molecular mechanics, molecular dynamics, Monte Carlo
        Advanced analytical: 2D NMR, tandem mass spectrometry, hyphenated methods, electron microscopy, X-ray crystallography, surface analysis, chemometrics
        Chemical biology: enzyme mechanisms, bioconjugation, nucleic acid chemistry, drug design, pharmacokinetics
        Materials: polymers, nanomaterials, supramolecular chemistry, semiconductors, ceramics
        Sustainability: green chemistry, process chemistry, life-cycle thinking, energy storage
    """, resources=[link("Kwan's notes, based on Harvard Chem 206 (advanced organic)", "https://ekwan.github.io/notes.html"),
                    link("MIT 5.43 (advanced organic)", "https://ocw.mit.edu/courses/5-43-advanced-organic-chemistry-spring-2007/pages/lecture-notes"),
                    link("Myers group handouts, Harvard (complex molecule synthesis)",
                         "https://myers.faculty.chemistry.harvard.edu/pages/chemistry-215-handouts"),
                    link("Sherrill group notes and videos, Georgia Tech (quantum chemistry)", "https://vergil.chemistry.gatech.edu/resources"),
                    web("RCSB Protein Data Bank", "https://www.rcsb.org/", "3D structures of proteins and nucleic acids")],
          books=["Carey and Sundberg (Advanced Organic Chemistry)", "Anslyn and Dougherty (Modern Physical Organic Chemistry)",
                 "Hartwig (Organotransition Metal Chemistry)", "Szabo and Ostlund (Modern Quantum Chemistry)",
                 "Bard and Faulkner (Electrochemical Methods)", "Cotton (Chemical Applications of Group Theory)"],
          checkpoint="you can read a current research paper in your branch and criticise its evidence."),
    stage("phd", """
        Synthesis: total synthesis, C-H activation, organocatalysis, photoredox and electrosynthesis, flow chemistry, skeletal editing, automated synthesis
        Catalysis: homogeneous, heterogeneous, enzyme, single-atom, photo- and electrocatalysis, directed evolution
        Inorganic and organometallic: main group reactivity, metal-metal bonding, small-molecule activation, molecular magnets, f-element chemistry, metalloenzymes
        Theory and computation: coupled cluster, multireference methods, relativistic quantum chemistry, excited states, enhanced sampling, multiscale QM/MM models, machine learning potentials, quantum computing for chemistry
        Physical and spectroscopic: reaction dynamics, ultrafast and single-molecule spectroscopy, cold molecules, advanced and solid-state NMR, cryo-EM, polaritonic chemistry
        Supramolecular and nano: host-guest chemistry, molecular machines, self-assembly, MOFs, COFs, quantum dots, nanoparticles, DNA nanotechnology
        Chemical biology and medicine: bioorthogonal chemistry, proteomics, glycoscience, RNA chemistry, targeted protein degradation, natural products, drug discovery, radiopharmaceuticals
        Energy: batteries, fuel cells, solar cells, water splitting, hydrogen storage, CO2 capture and conversion, nitrogen fixation
        Materials and polymers: controlled polymerisation, conducting and self-healing polymers, recyclable plastics, perovskites, liquid crystals, high-entropy materials
        Surfaces and interfaces: surface science, electrochemical interfaces, thin films, colloids, corrosion
        Analytical: single-cell analysis, imaging mass spectrometry, sensors, microfluidics, metabolomics
        Earth, space and environment: atmospheric chemistry, geochemistry, ocean chemistry, astrochemistry, origins of life, pollutant fate
        Nuclear: radiochemistry, nuclear fuel cycle, waste treatment, superheavy elements
        Other fields: forensic chemistry, agricultural and food chemistry, chemical education research
    """, resources=[link("Organic Chemistry Portal (reactions and research highlights)", "https://www.organic-chemistry.org/"),
                    link("arXiv: physics.chem-ph and cond-mat.mtrl-sci", "https://arxiv.org/category_taxonomy"),
                    web("ChemRxiv", "https://chemrxiv.org/", "the chemistry preprint server")],
          books=["Review journals: Chemical Reviews, Chemical Society Reviews, Accounts of Chemical Research"]),
]
