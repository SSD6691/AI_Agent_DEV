"""
toolbox/subjects/roadmap/cs.py

The computer science part of the study roadmap: six stages from primary school to PhD research, each with its
topic groups, resources (from the roadmap, plus free resources added from the open internet and marked "web"),
a table of free resources and standard textbooks, and the checkpoint that says when to move on.
"""

from toolbox.subjects.roadmap._build import link, row, stage, web

NCERT = "https://ncert.nic.in/textbook.php"
CS50 = "https://cs50.harvard.edu/x/2026/"

STAGES = [
    stage("primary", """
        Using a computer: parts of a computer, mouse and keyboard, files and folders, drawing and typing
        Thinking in steps: instructions, sequences, patterns, sorting objects, simple puzzles
        First code: block coding, events, loops, simple games and animations
        Staying safe: passwords, kindness online, asking an adult, screen habits
    """, resources=[link("Scratch", "https://scratch.mit.edu/"),
                    web("Code.org", "https://code.org/", "free coding courses and puzzles for children")],
          checkpoint="you can build a small Scratch game with a loop and a condition."),
    stage("middle", """
        Computer basics: hardware, software, input, output, memory, storage, operating systems
        Productivity: documents, spreadsheets with formulas, presentations, touch typing
        Internet: web, email, search, judging sources, online safety, digital citizenship, copyright
        Computational thinking: algorithms, flowcharts, decomposition, debugging, binary numbers
        Programming: first Python programs, variables, conditions, loops, simple HTML and CSS
        Awareness: what artificial intelligence is, robotics kits, data privacy
    """, resources=[link("Khan Academy", "https://www.khanacademy.org/"), link("NCERT textbooks", NCERT),
                    link("CS50x, the Scratch week", CS50),
                    web("Khan Academy computing", "https://www.khanacademy.org/computing", "programming and internet basics"),
                    web("The official Python tutorial", "https://docs.python.org/3/tutorial/", "first Python programs")],
          checkpoint="you can write a short Python program without copying it."),
    stage("high", """
        Data representation: number systems, binary arithmetic, text, image and sound encoding, compression
        Logic: Boolean algebra, truth tables, logic gates
        Programming: functions, strings, lists, tuples, dictionaries, files, exceptions, modules, recursion, testing
        Object-oriented programming: classes, objects, inheritance
        Algorithms and data structures: searching, sorting, stacks, queues, linked lists, basic complexity
        Databases: tables, keys, SQL queries, connecting Python to a database
        Networks and web: topologies, protocols, IP addresses, HTML, CSS, JavaScript basics
        Systems: CPU, memory, fetch-execute cycle, operating system roles
        Data and AI: plotting data, simple statistics, basic machine learning ideas
        Society: cyber security, encryption basics, law, ethics, environmental impact
    """, resources=[link("CS50x, Harvard", CS50), link("NCERT textbooks, classes 11 and 12", NCERT),
                    web("CS50's Introduction to Programming with Python", "https://cs50.harvard.edu/python/", "Python in depth"),
                    web("SQLBolt", "https://sqlbolt.com/", "interactive SQL lessons"),
                    web("freeCodeCamp", "https://www.freecodecamp.org/", "web development and Python certifications")],
          checkpoint="you have built a complete program that stores data in a database."),
    stage("university", """
        Math for CS: logic, proofs, sets, combinatorics, graphs, probability, statistics, linear algebra
        Programming: C, Python, Java or C++, memory management, debugging, Git, shell, build tools
        Data structures: arrays, trees, balanced trees, heaps, hash tables, graphs, tries, disjoint sets
        Algorithms: divide and conquer, greedy, dynamic programming, graph algorithms, network flow, string matching, amortised analysis, NP-completeness
        Theory of computation: automata, grammars, Turing machines, decidability, complexity classes
        Architecture: digital logic, assembly, pipelining, caches, memory hierarchy, parallelism, GPUs
        Operating systems: processes, threads, scheduling, synchronisation, deadlock, virtual memory, file systems, virtualisation
        Networks: OSI and TCP/IP models, routing, congestion control, DNS, HTTP, wireless, network security
        Databases: relational model, SQL, normalisation, transactions, indexing, query processing, NoSQL
        Programming languages: parsing, type systems, code generation, optimisation, functional and logic programming
        Software engineering: requirements, design patterns, architecture, testing, code review, CI/CD, DevOps, project management
        AI: search, planning, knowledge representation, machine learning, deep learning, natural language processing, computer vision, reinforcement learning basics
        Security: cryptography, authentication, web security, secure coding, malware, forensics
        Graphics and interaction: rendering, geometry, animation, human-computer interaction, accessibility
        Platforms: web, mobile, cloud, embedded systems, IoT, game development, robotics
        Distributed and parallel: concurrency, message passing, replication, MapReduce, multicore programming
        Data: data mining, big data tools, visualisation, information retrieval
        Society: ethics, privacy, intellectual property, professional practice, history of computing
    """, table=[
        row("Full degree path", [link("OSSU curriculum", "https://github.com/ossu/computer-science")], "None needed"),
        row("Practical tools", [link("MIT Missing Semester", "https://missing.csail.mit.edu/")], "None needed"),
        row("Math for CS", [link("MIT 6.042J", "https://ocw.mit.edu/courses/6-042j-mathematics-for-computer-science-fall-2010/")], "Rosen"),
        row("Algorithms", [link("MIT 6.006", "https://ocw.mit.edu/courses/6-006-introduction-to-algorithms-spring-2020/")],
            "Cormen, Leiserson, Rivest and Stein"),
        row("Theory of computation", [link("MIT 18.404J", "https://ocw.mit.edu/courses/18-404j-theory-of-computation-fall-2020/")], "Sipser"),
        row("Architecture", [link("Nand to Tetris", "https://www.nand2tetris.org/")], "Patterson and Hennessy; Bryant and O'Hallaron"),
        row("Operating systems", [link("Operating Systems: Three Easy Pieces", "https://pages.cs.wisc.edu/~remzi/OSTEP/")], "Silberschatz"),
        row("Networks", [link("Kurose and Ross online lectures", "https://gaia.cs.umass.edu/kurose_ross/online_lectures.htm")],
            "Kurose and Ross"),
        row("Databases", [link("CMU 15-445", "https://15445.courses.cs.cmu.edu/")], "Silberschatz, Korth and Sudarshan"),
        row("Programming languages", [link("Washington CSE 341", "https://courses.cs.washington.edu/courses/cse341/19sp/#lectures")],
            "Aho, Lam, Sethi and Ullman"),
        row("Web development", [link("Full Stack Open", "https://fullstackopen.com/en/")], "None needed"),
        row("Machine learning", [link("Mathematics for Machine Learning",
                                      "https://textbooks.aimath.org/textbooks/approved-textbooks/deisenroth-faisal-ong/")],
            "Bishop; Murphy"),
    ], resources=[link("NPTEL computer science courses", "https://nptel.ac.in/courses"),
                  web("VisuAlgo", "https://visualgo.net/", "animations of data structures and algorithms"),
                  web("CP-Algorithms", "https://cp-algorithms.com/", "algorithms explained with code"),
                  web("Teach Yourself Computer Science", "https://teachyourselfcs.com/", "a self-study path with the best books"),
                  web("Crafting Interpreters", "https://craftinginterpreters.com/", "build a programming language, free online")],
          checkpoint="you can explain what happens from typing a web address to seeing the page, and prove that a problem is "
                     "NP-complete."),
    stage("masters", """
        Theory: randomised, approximation, online and parameterised algorithms, computational complexity, computational geometry, algorithmic game theory
        Machine learning: statistical learning theory, probabilistic models, kernel methods, optimisation, deep learning, generative models, graph learning, reinforcement learning
        Language, vision and speech: transformers, large language models, multimodal models, speech recognition, 3D vision
        Systems: distributed systems, consensus, fault tolerance, storage, cloud and serverless computing, high-performance computing, performance analysis
        Architecture: out-of-order processors, cache coherence, GPUs, accelerators, chip design
        Networks: software-defined networking, data centres, wireless and mobile networks, measurement
        Languages and verification: semantics, type theory, program analysis, model checking, theorem proving
        Security: modern cryptography, protocols, systems security, privacy, differential privacy
        Data: query optimisation, distributed databases, streaming, information retrieval, recommender systems, knowledge graphs
        Interaction and graphics: physically based rendering, AR and VR, visualisation, user research methods
        Applied: robotics, computational biology, scientific computing, quantum computing, multi-agent systems
    """, table=[
        row("Deep learning", [link("Deep Learning, online book", "https://www.deeplearningbook.org/")], "Goodfellow, Bengio and Courville"),
        row("Reinforcement learning", [link("Reinforcement Learning: An Introduction", "http://incompleteideas.net/book/the-book-2nd.html")],
            "Sutton and Barto"),
        row("Language models", [link("Stanford CS224N", "https://web.stanford.edu/class/cs224n/")], "Jurafsky and Martin"),
        row("Distributed systems", [link("MIT 6.5840", "https://pdos.csail.mit.edu/6.824/schedule.html")],
            "Kleppmann, Designing Data-Intensive Applications"),
        row("Complexity", [link("Computational Complexity: A Modern Approach", "https://theory.cs.princeton.edu/complexity")], "Arora and Barak"),
        row("Cryptography", [link("A Graduate Course in Applied Cryptography", "https://crypto.stanford.edu/~dabo/cryptobook")],
            "Katz and Lindell"),
        row("Verification", [link("Software Foundations", "https://softwarefoundations.cis.upenn.edu/")],
            "Pierce, Types and Programming Languages"),
        row("Game theory", [link("Roughgarden, Algorithmic Game Theory", "https://timroughgarden.org/f13/f13.html")], "Nisan and others"),
        row("Robotics", [link("Modern Robotics", "https://modernrobotics.northwestern.edu/")], "Lynch and Park"),
        row("Quantum computing", [link("Preskill, Caltech Ph219", "https://preskill.caltech.edu/ph219/")], "Nielsen and Chuang"),
    ], resources=[web("Dive into Deep Learning", "https://d2l.ai/", "interactive deep-learning book with code"),
                  web("Hugging Face courses", "https://huggingface.co/learn", "language models, agents and diffusion, hands-on"),
                  web("Neural Networks: Zero to Hero (Karpathy)", "https://karpathy.ai/zero-to-hero.html", "build GPT from scratch"),
                  web("fast.ai", "https://course.fast.ai/", "practical deep learning for coders")],
          checkpoint="you can reproduce the main result of a recent paper in your area."),
    stage("phd", """
        Theory: circuit complexity, fine-grained complexity, derandomisation, interactive proofs, quantum complexity, sublinear and streaming algorithms, mechanism design, learning theory
        AI foundations: reasoning and planning, causal inference, continual and federated learning, neurosymbolic methods, evolutionary computing, interpretability, alignment and AI safety, fairness
        Language and speech: pre-training and scaling, post-training, retrieval, long-context models, evaluation, low-resource languages, speech synthesis, computational linguistics
        Vision and robotics: 3D reconstruction, video understanding, world models, embodied AI, manipulation, motion planning, human-robot interaction
        Agents: tool use, memory, multi-agent coordination, agent evaluation, agent security
        Systems: operating system design, disaggregated and serverless systems, ML systems, reliability, energy efficiency, edge computing, blockchain systems
        Architecture and hardware: domain-specific accelerators, near-memory computing, neuromorphic, photonic and quantum hardware, design automation, reconfigurable computing
        Networks: 5G and 6G, satellite networks, programmable data planes, IoT, internet measurement
        Programming languages: program synthesis, verified compilers, separation logic, gradual types, probabilistic programming, concurrency semantics
        Software engineering: automated testing, program repair, mining repositories, AI-assisted development, empirical studies
        Security and privacy: zero-knowledge proofs, post-quantum cryptography, homomorphic encryption, multiparty computation, hardware security, adversarial machine learning, usable security
        Data management: learned indexes, vector databases, graph databases, data integration, data provenance
        Interaction and media: accessibility, social computing, computational creativity, computer music, multimedia, neural rendering, brain-computer interfaces, digital libraries
        Computational science: bioinformatics, computational chemistry, climate modelling, computational social science, symbolic computation, mathematical software, digital humanities
        Emerging and social: quantum algorithms and software, DNA computing, technology policy, computing education
    """, resources=[link("arXiv: new papers under cs, stat.ML and eess", "https://arxiv.org/category_taxonomy"),
                    web("CSRankings", "https://csrankings.org/", "who publishes where - find groups and supervisors"),
                    web("Rosalind", "https://rosalind.info/", "bioinformatics problems for computational science")],
          books=["Top venues: NeurIPS, ICML, ICLR (machine learning), ACL (language), CVPR (vision), STOC, FOCS (theory), "
                 "SOSP, OSDI (systems), SIGMOD, VLDB (databases), PLDI, POPL (languages), IEEE S&P, CCS (security), CHI "
                 "(interaction)",
                 "Survey journals: ACM Computing Surveys, Foundations and Trends series"]),
]
