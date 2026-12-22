"""
toolbox/compsci package

Computer-science calculators for the study roadmap, primary school to PhD research (all six stages). They are
registered in the shared operation registry (toolbox/maths/_core.py) with subject "cs", so the same listing,
search, help and compute functions work for them (toolbox.maths.catalog with subject="cs"), and the roadmap counts
them per stage. Importing this package imports every module below, which registers its operations; each
calculator's topic is a roadmap group of its own stage.

Modules:
    _base             the cs decorator and input checks (text and number lists, length limits)
    school            primary and middle school: computer parts, a floor robot, patterns, turtle block programs,
                      password tips, storage units, a spreadsheet formula reader, typing speed, URLs, judging
                      sources, binary numbers, Python error messages, HTML checks, spotting personal data
    representation    number bases, binary arithmetic, two's complement, IEEE 754 floats, Unicode and UTF-8,
                      image and sound file sizes, run-length and LZW compression, logic circuits, Karnaugh maps
    programming       static Python checks (ast, never run), recursion traces, class hierarchies and the C3 method
                      order, C struct layout, an expression parser (shunting-yard), FIRST/FOLLOW and LL(1) tables,
                      COCOMO, semantic versioning
    algorithms        sorting and searching traces, stacks, queues, brackets, linked lists, Big-O growth,
                      Havel-Hakimi, BST, AVL, heaps, hash tables, union-find, tries, the master theorem, edit
                      distance, LCS, coin change, KMP, max flow and min cut, amortised dynamic arrays
    theory            regular expressions on a Thompson NFA (linear time), DFA minimisation, CYK parsing,
                      complexity classes
    systems           the Little Man Computer, CPU performance and Amdahl's law, caches, pipeline hazards, CPU
                      scheduling, page replacement, the banker's algorithm, address translation, disk scheduling,
                      IoT battery life, Lamport and vector clocks
    networks          IP addresses and subnets, transmission and propagation delay, CSS specificity, HTTP status
                      codes, TCP congestion control, the Internet checksum, protocols and ports
    data_ai           SQL on a private read-only in-memory SQLite database, functional dependencies and normal
                      forms, k nearest neighbours, the perceptron, A* search, minimax with alpha-beta, information
                      gain, TF-IDF search
    security_society  Caesar (with cracking) and Vigenère ciphers, password entropy, hashing and HMAC, colour
                      conversion and WCAG contrast, Bresenham lines, a computing timeline
    masters           stage 5: convex hulls, approximation and online algorithms, a neural network learning XOR,
                      Q-learning, naive Bayes, BPE tokenising, transformer sizes, word error rate, quorums,
                      consistent hashing, availability, MESI coherence, the roofline model, fat trees, link budgets,
                      SDN flow tables, Hindley-Milner type inference, lambda calculus, differential privacy,
                      secret sharing, k-anonymity, Bloom filters, PageRank, recommenders, ray tracing, Fitts's law,
                      SUS scores, robot-arm kinematics, sequence alignment
    research          stage 6: small demonstrations of PhD research areas (streaming, causal inference, fairness,
                      scaling laws, motion planning, agent evaluation and prompt-injection screening, tail latency,
                      systolic arrays, satellites, program synthesis, delta debugging, zero-knowledge proofs,
                      homomorphic encryption, learned indexes, vector search, pitch, genome assembly, DNA storage)

Nothing here runs user input as code: programs, formulas, SQL, HTML and regular expressions are read by small
parsers, Python's ast module or a locked-down in-memory database, and every simulation is bounded in size and
steps. Every operation returns JSON-friendly values and raises ToolboxError on bad input.
"""

from . import school, representation, programming, algorithms, theory, systems, networks, data_ai  # noqa: F401
from . import security_society, masters, research                                                     # noqa: F401
