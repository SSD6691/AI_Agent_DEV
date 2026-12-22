"""
toolbox/maths package

The engine behind toolbox/calculator.py. Each module covers one area of
mathematics; importing this package imports them all, which registers every
public operation in _core.REGISTRY.

Modules (all phases: primary school to graduate level and AI/ML):
    _core             shared helpers, safe symbolic parser, operation registry
    basic             the original calculator (arithmetic, trig, stats, Fourier, evaluate)
    arithmetic        numbers, Roman numerals, long division, BODMAS, roots, scientific notation
    fractions_ratios  fractions, decimals, percentages, ratio and proportion
    commercial        profit and loss, interest, loans, speed-distance-time, work and time
    measurement       unit conversion, durations, clock times, money
    geometry          angles, 2D/3D shapes, mensuration, triangles, Pythagoras, circles
    coordinate        points, lines, section formula, triangle centres, circles,
                      conic sections, 3D lines and planes
    number_theory     factors, primes, HCF; modular arithmetic, CRT, totient,
                      large-prime tests, Diophantine and Pell equations
    statistics_ext    data handling, charts, spread; confidence intervals,
                      hypothesis tests, correlation, regression
    probability       probability rules, Bayes, distributions (15 kinds), MLE fitting
    algebra           expressions, equations of every kind, inequalities, polynomials,
                      factorisation, quadratics, simultaneous equations, surds, logarithms
    sequences         patterns, AP/GP/HP, series sums, binomial theorem, induction checks
    sets_logic        sets, Venn diagrams, relations, functions, truth tables, logic
    trigonometry      exact ratios, identities, equations, solving triangles, heights and distances
    complex_numbers   complex arithmetic, polar form, De Moivre, roots of unity
    combinatorics     permutations, combinations, partitions, Stirling/Catalan/Bell numbers
    linear_algebra    vectors, matrices, row reduction, eigenvalues, diagonalisation,
                      Gram-Schmidt, LU/QR/Cholesky/SVD decompositions
    calculus          limits, derivatives, integrals; multivariable and vector calculus,
                      Green/Stokes/Gauss checks, Taylor series
    differential_eq   ODEs, systems of ODEs, numeric solvers, heat/wave/Laplace PDEs,
                      advection and Crank-Nicolson schemes
    optimisation      linear programming (2D and n variables), simplex tableaux, integer and
                      nonlinear programming, gradient descent, convexity, transportation,
                      assignment, knapsack
    analysis          sequence limits, convergence tests, Riemann sums, metrics, epsilon-delta
    complex_analysis  Cauchy-Riemann, singularities, residues, contour integrals, Laurent, Mobius
    abstract_algebra  groups, permutations, rings, finite fields, Galois groups
    discrete          graph theory, recurrences, generating functions
    numerical         root finding, interpolation, numerical integration/differentiation, errors
    transforms        Laplace (and solving ODEs with it), Z, Fourier series and transform, convolution
    cryptography      Legendre/Jacobi symbols, prime counting, continued fractions, RSA, Diffie-Hellman
    stochastic        Markov chains, random walks, Poisson process, Brownian motion, Itô's lemma,
                      Black-Scholes, queues
    game_theory       Nash equilibria, zero-sum games, dominance, Shapley value
    logic_computability  SAT (DPLL), Turing machines, finite automata, Cantor pairing
    dynamical_systems fixed points, logistic map, Lyapunov exponents, phase plane, Euler-Lagrange
    information_coding entropy, KL divergence, mutual information, channel capacity, Huffman,
                      Hamming, CRC, Latin squares, block designs
    geometry_advanced Euler characteristic, curves and surfaces, Christoffel symbols, tensors,
                      Lp norms, inner products of functions
    ml_maths          activations, softmax, losses, attention, gradients, optimisers, similarity,
                      covariance, scaling, PCA, logistic regression, k-means, metrics, ROC/AUC
    school_extras     estimation, calendar, transformations, tessellations, factor theorem, parametric curves
                      (implicit equation by Gröbner elimination), loci, polar areas
    university_extras Jordan form, power-series ODE solutions, Sturm-Liouville eigenvalues, posets, non-parametric
                      tests, quadratic reciprocity, projective coordinates and cross-ratio, finite topologies,
                      Sylow counts
    graduate_extras   p-adic numbers, elliptic curves over F_p, simplicial homology, Lie brackets and structure
                      constants, measure of interval unions, Lebesgue integrals of simple functions, Kaplan-Meier,
                      autocorrelation, AR fitting, treatment effects, 1-D finite elements
    research_demos    random-matrix spectra (semicircle law), percolation (Monte Carlo, process pool),
                      0-dimensional persistent homology
    catalog           list_operations, find_operations, describe_operation, compute, coverage

Use it through the front door:  from toolbox import calculator
"""

from . import (basic, arithmetic, fractions_ratios, commercial, measurement, geometry, coordinate,  # noqa: F401
               number_theory, statistics_ext, probability, algebra, sequences, sets_logic,
               trigonometry, complex_numbers, combinatorics,
               linear_algebra, calculus, differential_eq, optimisation, analysis, complex_analysis,
               abstract_algebra, discrete, numerical,
               transforms, cryptography, stochastic, game_theory, logic_computability, dynamical_systems,
               information_coding, geometry_advanced, ml_maths,
               school_extras, university_extras, graduate_extras, research_demos)
from .catalog import compute, coverage, describe_operation, find_operations, list_operations  # noqa: F401
