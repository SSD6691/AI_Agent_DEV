"""
toolbox/subjects/roadmap/math.py

The mathematics part of the study roadmap: six stages from primary school to PhD research, each with its topic
groups, resources (from the roadmap, plus free resources added from the open internet and marked "web"), a
table of free resources and standard textbooks, and the checkpoint that says when to move on.
"""

from toolbox.subjects.roadmap._build import link, row, stage, web

KHAN = link("Khan Academy math", "https://www.khanacademy.org/math")
NCERT = "https://ncert.nic.in/textbook.php"
OPENSTAX = "https://openstax.org/new-subjects/math-books"
AIM = "https://textbooks.aimath.org/textbooks/approved-textbooks"

STAGES = [
    stage("primary", """
        Numbers: counting, place value, comparing, ordering, rounding, estimation, even and odd, number line, Roman numerals
        Operations: addition, subtraction, multiplication tables, division, remainders, order of operations, mental math
        Parts of a whole: fractions, decimals, percentages, simple ratio
        Number properties: factors, multiples, primes, HCF, LCM, divisibility rules
        Measurement: length, mass, capacity, time, calendar, money, temperature, unit conversion
        Shapes and space: 2D and 3D shapes, nets, symmetry, angles, position and direction, perimeter, area, volume
        Data and patterns: tally charts, pictographs, bar graphs, number patterns, word problems
    """, resources=[KHAN, link("NCERT textbooks, classes 1 to 5", NCERT), link("PhET simulations", "https://phet.colorado.edu/"),
                    web("Maths Is Fun", "https://www.mathsisfun.com/", "friendly explanations and puzzles for children"),
                    web("DIKSHA", "https://diksha.gov.in/", "India's national school learning platform (NCERT content)")],
          checkpoint="you can work with fractions, decimals and percentages without help."),
    stage("middle", """
        Numbers: integers, rational numbers, exponents, square and cube roots, scientific notation, approximation
        Algebra: variables, expressions, identities, simple factorisation, linear equations and inequalities
        Commercial and practical math: ratio, proportion, percentages, profit and loss, discount, tax, simple and compound interest, speed, time and distance, work and time
        Geometry: lines, angles, triangles, congruence, quadrilaterals, polygons, circles, constructions, Pythagoras' theorem, transformations, tessellations
        Mensuration: surface area and volume of cubes, cuboids, prisms, cylinders, cones and spheres
        Graphs: coordinate plane, linear graphs, slope
        Data and chance: mean, median, mode, range, pie charts, histograms, basic probability
        Sets: basic sets and Venn diagrams
    """, resources=[KHAN, link("NCERT textbooks, classes 6 to 8", NCERT),
                    link("Prealgebra 2e and Elementary Algebra 2e (OpenStax math)", OPENSTAX),
                    web("GeoGebra", "https://www.geogebra.org/", "free interactive geometry and graphs"),
                    web("Desmos graphing calculator", "https://www.desmos.com/calculator", "plot any graph in the browser")],
          checkpoint="you can turn a word problem into an equation and solve it."),
    stage("high", """
        Number systems: real numbers, irrationals, surds, logarithms, complex numbers
        Algebra: polynomials, factor and remainder theorems, quadratics, simultaneous equations, inequalities, partial fractions, AP, GP and other series, binomial theorem, mathematical induction
        Functions: sets, relations, domain and range, composite and inverse functions, exponential and logarithmic functions, graph transformations
        Trigonometry: ratios, radians, identities, equations, sine and cosine rules, heights and distances, inverse functions
        Geometry: similarity, circle theorems, formal proof, loci
        Coordinate geometry: straight lines, circles, parabola, ellipse, hyperbola, parametric and polar coordinates, lines and planes in 3D
        Vectors and matrices: dot and cross products, matrix operations, determinants, inverses, linear systems
        Counting and probability: permutations, combinations, conditional probability, Bayes' theorem, random variables, binomial and normal distributions
        Statistics: variance, standard deviation, sampling, correlation, regression, introductory hypothesis tests
        Calculus: limits, continuity, derivatives, tangents, rates, maxima and minima, integrals, area, volume, simple differential equations
        Other: linear programming, logic and reasoning, financial math, basic numerical methods, olympiad problem solving
    """, resources=[KHAN, link("NCERT textbooks, classes 9 to 12", NCERT),
                    link("Algebra and Trigonometry 2e, Precalculus 2e and Statistics (OpenStax math)", OPENSTAX),
                    web("Paul's Online Math Notes", "https://tutorial.math.lamar.edu/", "clear notes and practice problems, algebra to calculus"),
                    web("3Blue1Brown", "https://www.3blue1brown.com/", "visual intuition: calculus, linear algebra"),
                    web("Art of Problem Solving", "https://artofproblemsolving.com/", "olympiad problems and community"),
                    web("SWAYAM", "https://swayam.gov.in/", "free courses from Indian universities")],
          books=["Problem-Solving Strategies by Arthur Engel (for harder problems)"],
          checkpoint="you can differentiate and integrate standard functions and explain what the answer means."),
    stage("university", """
        Proof and foundations: logic, sets, relations, functions, cardinality, proof techniques
        Calculus: sequences and series, Taylor series, partial derivatives, multiple integrals, gradient, divergence, curl, the theorems of Green, Stokes and Gauss
        Linear algebra: vector spaces, linear maps, rank, eigenvalues, diagonalisation, inner products, spectral theorem, singular value decomposition, Jordan form
        Differential equations: first and second order ODEs, systems, series solutions, Laplace transforms, stability, the heat, wave and Laplace equations, boundary value problems, Sturm-Liouville theory
        Real analysis: completeness, sequences, series, continuity, uniform convergence, Riemann integration, metric spaces, compactness
        Complex analysis: analytic functions, contour integrals, Cauchy's theorem, residues, conformal maps
        Abstract algebra: groups, rings, fields, Sylow theorems, modules, Galois theory
        Discrete math: combinatorics, generating functions, recurrences, graph theory, Boolean algebra, posets
        Probability: random variables, joint distributions, expectation, limit theorems, Markov chains
        Statistics: estimation, confidence intervals, hypothesis testing, regression, analysis of variance, Bayesian and non-parametric methods, experimental design
        Numerical methods: root finding, interpolation, integration, linear solvers, ODE solvers, error analysis
        Number theory: congruences, primes, quadratic reciprocity, arithmetic functions, continued fractions, Diophantine equations
        Geometry and topology: Euclidean, affine, projective and non-Euclidean geometry, curves and surfaces, point-set topology
        Applied math: optimisation, operations research, game theory, mathematical modelling, vector and tensor methods, history of mathematics
    """, table=[
        row("Calculus", [link("MIT 18.01SC", "https://ocw.mit.edu/courses/mathematics/18-01sc-single-variable-calculus-fall-2010/index.htm"),
                         link("CLP Calculus", f"{AIM}/clp-calculus/")], "Spivak, Calculus"),
        row("Proofs", [link("Book of Proof", f"{AIM}/hammack/")], "Velleman, How to Prove It"),
        row("Linear algebra", [link("MIT 18.06SC", "https://ocw.mit.edu/courses/mathematics/18-06sc-linear-algebra-fall-2011/"),
                               link("Linear Algebra Done Right", f"{AIM}/axler/")], "Strang, Introduction to Linear Algebra"),
        row("Differential equations", [link("Notes on Diffy Qs", f"{AIM}/lebl-de/")], "Boyce and DiPrima"),
        row("Real analysis", [link("MIT 18.100A", "https://ocw.mit.edu/courses/18-100a-real-analysis-fall-2020/"),
                              link("Lebl, Basic Analysis", f"{AIM}/lebl-ra/")], "Rudin, Principles of Mathematical Analysis"),
        row("Complex analysis", [link("A First Course in Complex Analysis", f"{AIM}/beck-marchesi-pixton-sabalka/")],
            "Stein and Shakarchi"),
        row("Abstract algebra", [link("Judson, Abstract Algebra", f"{AIM}/judson/")], "Dummit and Foote"),
        row("Discrete math", [link("Discrete Mathematics: An Open Introduction", f"{AIM}/levin/")], "Rosen"),
        row("Probability", [link("Harvard Stat 110", "https://stat110.hsites.harvard.edu/"),
                            link("Grinstead and Snell", f"{AIM}/grinstead-snell/")], "Blitzstein and Hwang"),
        row("Statistics", [link("OpenIntro Statistics", f"{AIM}/diez-barr-cetinkaya-rundel")], "Casella and Berger"),
        row("Number theory", [link("Stein, Elementary Number Theory", f"{AIM}/stein/")], "Hardy and Wright"),
        row("Numerical methods", [link("Tea Time Numerical Analysis", f"{AIM}/brin/")], "Burden and Faires"),
    ], resources=[link("American Institute of Mathematics list of free textbooks", AIM),
                  link("NPTEL (IIT and IISc lecture courses)", "https://nptel.ac.in/courses"),
                  web("Wolfram MathWorld", "https://mathworld.wolfram.com/", "encyclopedia of definitions and formulas"),
                  web("ProofWiki", "https://proofwiki.org/", "proofs of standard theorems"),
                  web("Mathematics Stack Exchange", "https://math.stackexchange.com/", "questions and answers")],
          checkpoint="you can write a correct epsilon-delta proof and prove a result about groups or vector spaces on your own."),
    stage("masters", """
        Analysis: measure theory, Lebesgue integration, Lp spaces, functional analysis, Hilbert and Banach spaces, distributions, Sobolev spaces, Fourier and harmonic analysis, integral transforms
        Algebra: commutative algebra, homological algebra, representation theory, Lie groups and Lie algebras, category theory, advanced Galois theory
        Topology: fundamental group, covering spaces, homology, cohomology, homotopy theory
        Geometry: smooth manifolds, differential forms, Riemannian geometry, Riemann surfaces, introductory algebraic geometry
        Number theory: algebraic number fields, zeta and L-functions, p-adic numbers, elliptic curves, modular forms
        Probability: measure-theoretic probability, martingales, Brownian motion, stochastic calculus, stochastic differential equations
        Statistics: asymptotic theory, multivariate analysis, time series, survival analysis, causal inference, computational statistics
        Applied math: PDE theory, asymptotic and perturbation methods, calculus of variations, optimal control, convex and nonlinear optimisation, numerical PDEs, finite elements, inverse problems
        Dynamics: dynamical systems, chaos, bifurcations, ergodic theory
        Logic and discrete math: model theory, computability, axiomatic set theory, proof theory, extremal and probabilistic combinatorics, spectral graph theory, coding theory, information theory, cryptography
        Applications: mathematical physics, mathematical biology, financial math, fluid and solid mechanics
    """, resources=[link("An Infinitely Large Napkin by Evan Chen (overview of the whole stage)", "https://web.evanchen.cc/napkin.html"),
                    link("MIT 18.102 notes (functional analysis)", "https://ocw.mit.edu/courses/18-102-introduction-to-functional-analysis-spring-2021/pages/lecture-notes-and-readings/"),
                    link("Hatcher's Algebraic Topology", "https://pi.math.cornell.edu/~hatcher/AT/ATpage.html"),
                    link("MIT 18.335J (numerical methods)", "https://ocw.mit.edu/courses/mathematics/18-335j-introduction-to-numerical-methods-spring-2019/index.htm"),
                    web("nLab", "https://ncatlab.org/nlab/show/HomePage", "category theory and higher structures"),
                    web("MathOverflow", "https://mathoverflow.net/", "research-level questions and answers")],
          books=["Folland (Real Analysis)", "Lang (Algebra)", "Lee (Introduction to Smooth Manifolds)",
                 "Evans (Partial Differential Equations)", "Durrett (Probability)", "Boyd and Vandenberghe (Convex Optimization)"],
          checkpoint="you can pass a qualifying-exam paper in analysis, algebra and topology, or the equivalent in applied math."),
    stage("phd", """
        Logic and foundations: large cardinals, forcing, descriptive set theory, reverse mathematics, homotopy type theory, formalised mathematics
        Algebra: group theory, geometric group theory, noncommutative rings, non-associative algebras, universal algebra, lattices and ordered structures, quantum groups, cluster algebras, K-theory, higher categories
        Algebraic geometry: schemes, stacks, moduli spaces, birational geometry, Hodge theory, derived and tropical geometry, motives, mirror symmetry
        Number theory: Langlands program, arithmetic geometry, Iwasawa theory, automorphic forms, analytic number theory, additive combinatorics, transcendence, perfectoid spaces
        Topology: stable homotopy, knot theory, low-dimensional topology, 4-manifolds, surgery theory, Floer homology, topological data analysis
        Geometry: geometric analysis, Ricci flow, symplectic, contact, complex and Kähler geometry, metric geometry, convex and discrete geometry, geometric measure theory, global analysis, index theory
        Analysis: operator algebras, noncommutative geometry, operator and spectral theory, several complex variables, potential theory, abstract harmonic analysis, microlocal analysis, special functions, approximation theory, integral, difference and functional equations
        PDEs: regularity theory, dispersive equations, Navier-Stokes, free boundary problems, homogenisation, optimal transport
        Probability: random matrices, percolation, interacting particle systems, Schramm-Loewner evolution, rough paths, stochastic PDEs, large deviations, concentration of measure
        Dynamics: smooth ergodic theory, holomorphic dynamics, Hamiltonian systems, KAM theory, homogeneous dynamics, integrable systems
        Combinatorics: extremal, algebraic, enumerative and topological combinatorics, Ramsey theory, matroids, graph limits, design theory
        Statistics and data: high-dimensional statistics, non-parametric theory, Bayesian computation, statistical learning theory, mathematics of deep learning, compressed sensing
        Applied and computational: uncertainty quantification, multiscale methods, structure-preserving integrators, randomised linear algebra, control theory, mean-field games, stochastic and combinatorial optimisation, mathematical finance, epidemiological models
        Mathematical physics: rigorous quantum field theory, conformal and topological field theory, vertex algebras, rigorous statistical mechanics, mathematical relativity
        Other fields: history and philosophy of mathematics, mathematics education
    """, resources=[link("The Stacks project (algebraic geometry reference)", "https://stacks.math.columbia.edu/"),
                    link("Terence Tao's books page", "https://teorth.github.io/tao-web/#books"),
                    link("arXiv: new papers under math and stat", "https://arxiv.org/category_taxonomy"),
                    web("LMFDB", "https://www.lmfdb.org/", "database of L-functions, modular forms and elliptic curves"),
                    web("Lean and Mathlib", "https://leanprover-community.github.io/", "formalised mathematics"),
                    web("zbMATH Open", "https://zbmath.org/", "open index of the mathematical literature"),
                    web("OEIS", "https://oeis.org/", "the On-Line Encyclopedia of Integer Sequences")],
          books=["Hartshorne (Algebraic Geometry)", "Neukirch (Algebraic Number Theory)", "Jech (Set Theory)",
                 "Villani (Optimal Transport)"]),
]
