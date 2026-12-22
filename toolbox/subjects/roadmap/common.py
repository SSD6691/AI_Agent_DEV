"""
toolbox/subjects/roadmap/common.py

The parts of the study roadmap that belong to no single subject: how to use it, the one-line overview of every
stage, which subjects depend on which (what to learn first), how complete the lists are, the shortcut for
building AI agents, and how to work at research level.
"""

from toolbox.subjects.roadmap._build import link, web

HOW_TO_USE = ("Study one stage at a time across the subjects, and let math run slightly ahead, because physics, "
              "chemistry and computer science all borrow from it. Each stage lists its topics, the resources to "
              "learn them from, and a checkpoint that tells you when to move on.")

OVERVIEW = {
    "primary": {"math": "Arithmetic, shapes, measurement", "physics": "Everyday forces, light, sound",
                "chemistry": "Materials and their changes", "cs": "Using a computer, Scratch"},
    "middle": {"math": "Algebra basics, geometry, data", "physics": "Motion, energy, heat, circuits",
               "chemistry": "Atoms, mixtures, acids and bases", "cs": "First Python programs"},
    "high": {"math": "Functions, trigonometry, calculus", "physics": "Mechanics, electricity, waves, modern physics",
             "chemistry": "Moles, bonding, equilibrium, organic basics", "cs": "Programming, SQL, logic, networks"},
    "university": {"math": "Linear algebra, analysis, algebra, probability",
                   "physics": "Classical, electromagnetic, quantum, statistical",
                   "chemistry": "Physical, organic, inorganic, analytical", "cs": "Algorithms, systems, theory, AI"},
    "masters": {"math": "Measure theory, topology, functional analysis",
                "physics": "Field theory, relativity, many-body physics",
                "chemistry": "Advanced synthesis, spectroscopy, computation",
                "cs": "Advanced theory, systems, machine learning"},
    "phd": {"math": "One research area", "physics": "One research area", "chemistry": "One research area",
            "cs": "One research area"},
}

DEPENDENCIES = [
    {"learn": "algebra and trigonometry", "before": "high school mechanics", "subjects": ["math", "physics"]},
    {"learn": "single-variable calculus", "before": "university physics and physical chemistry",
     "subjects": ["math", "physics", "chemistry"]},
    {"learn": "linear algebra and differential equations", "before": "quantum mechanics, for both physics and chemistry",
     "subjects": ["math", "physics", "chemistry"]},
    {"learn": "proofs and discrete math", "before": "algorithms and theory of computation", "subjects": ["math", "cs"]},
    {"learn": "linear algebra, multivariable calculus and probability", "before": "machine learning",
     "subjects": ["math", "cs"]},
    {"learn": "differential geometry", "before": "general relativity (alongside it)", "subjects": ["math", "physics"]},
    {"learn": "group theory", "before": "particle physics and spectroscopy (alongside them)",
     "subjects": ["math", "physics", "chemistry"]},
]

SCOPE = ("Stages 1 to 4 are meant to be covered broadly. Nobody covers all of stages 5 and 6: a master's student "
         "picks a few courses, and a PhD student picks one narrow problem.")

COMPLETENESS = ("The research-level lists were compared with the Mathematics Subject Classification, the arXiv "
                "category list and the CS2023 knowledge areas. New research topics appear constantly, so no list of "
                "this kind is ever final.")
COMPLETENESS_LINKS = [link("Mathematics Subject Classification", "https://en.wikipedia.org/wiki/Mathematics_Subject_Classification"),
                      link("arXiv category list", "https://arxiv.org/category_taxonomy"),
                      link("CS2023 knowledge areas", "https://csed.acm.org/knowledge-areas/")]

ABOUT_RESOURCES = ("Linked resources are free to read or watch unless marked otherwise. Books named without a link are "
                   "standard textbooks that you would normally buy or borrow from a library. Resources marked 'web' "
                   "were added from the open internet to the original roadmap; every link is checked by "
                   "tests/live/live_roadmap_links.py.")

AGENT_SHORTCUT = [
    {"step": "Python, Git and the shell", "resources": [link("CS50x", "https://cs50.harvard.edu/x/2026/"),
                                                        link("MIT Missing Semester", "https://missing.csail.mit.edu/")]},
    {"step": "Data structures, databases, networking and APIs from computer science stage 4", "resources": []},
    {"step": "Linear algebra, probability and calculus",
     "resources": [link("Mathematics for Machine Learning",
                        "https://textbooks.aimath.org/textbooks/approved-textbooks/deisenroth-faisal-ong/")]},
    {"step": "Language models", "resources": [link("Stanford CS224N", "https://web.stanford.edu/class/cs224n/")]},
    {"step": "Agent design", "resources": [link("Building effective agents",
                                                "https://www.anthropic.com/engineering/building-effective-agents"),
                                           link("Model Context Protocol (connecting tools)", "https://modelcontextprotocol.io/"),
                                           web("Hugging Face agents course", "https://huggingface.co/learn",
                                               "hands-on agents with open models")]},
    {"step": "Retrieval, evaluation, security and cloud deployment, learned by shipping a real agent", "resources": []},
]

RESEARCH_ADVICE = [
    {"title": "Pick a narrow area", "text": "Read two or three recent review articles and note the questions they leave open."},
    {"title": "Read papers in three passes", "text": "Skim for the claim, read for the method, then check the details of "
                                                    "the few that matter."},
    {"title": "Follow new work", "text": "Check the arXiv listing for your field each week and follow papers that cite "
                                        "your key references."},
    {"title": "Reproduce a result", "text": "Rework a proof, rerun a simulation or repeat an experiment before trying "
                                           "something new."},
    {"title": "Join the community", "text": "Go to seminars, write to authors with specific questions, and find a "
                                           "supervisor whose recent papers you enjoy reading."},
    {"title": "Learn the craft", "text": "Practise scientific writing, LaTeX, statistics, coding, research ethics, peer "
                                        "review and giving talks."},
]
