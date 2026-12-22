"""
toolbox/maths/research_demos.py

Small, honest demonstrations of three PhD research areas from the study roadmap - they compute real things, but
they are windows into the fields, not research tools:

    random_matrix_spectrum   eigenvalues of random symmetric (GOE) matrices against Wigner's semicircle law
    percolation              site percolation on a square grid: the chance that open sites connect top to bottom
                             (Monte Carlo; big runs are spread over separate processes)
    persistent_homology_h0   the 0-dimensional persistence barcode (when connected pieces merge) of a point cloud

Every public function is registered with @operation; all return JSON-friendly values and raise ToolboxError on
bad input. Random results are repeatable with a seed.
"""

import math

from ..errors import ToolboxError
from ._core import clean, integer, number, operation

PROCESS_MIN_CELLS = 2_000_000          # percolation runs this big (size² × trials) use separate processes


@operation("phd", "Random matrix theory", "random_matrix_spectrum(size=200, samples=5, seed=1)")
def random_matrix_spectrum(size=200, samples=5, seed=None, bins=10):
    """
    Eigenvalues of random symmetric Gaussian (GOE) matrices, scaled so that Wigner's semicircle law predicts
    density ρ(x) = √(4 - x²) / (2π) on [-2, 2]; the histogram of the simulated eigenvalues is compared with it.

    Inputs:
        size (int):        Matrix size n (10-1000).
        samples (int):     How many random matrices (1-50).
        seed (int | None): Random seed (repeatable results).
        bins (int):        Histogram bins on [-2.5, 2.5] (5-50).

    Returns:
        dict: {"histogram": [{"x", "simulated", "semicircle"}], "max_abs_difference", "edges": [min, max]}.
    """
    import numpy as np
    n = integer(size, "size", minimum=10, maximum=1000)
    m = integer(samples, "samples", minimum=1, maximum=50)
    b = integer(bins, "bins", minimum=5, maximum=50)
    rng = np.random.default_rng(None if seed is None else integer(seed, "seed"))
    values = []
    for _ in range(m):
        a = rng.normal(size=(n, n))
        h = (a + a.T) / math.sqrt(2 * n)
        values.append(np.linalg.eigvalsh(h))
    eig = np.concatenate(values)
    counts, edges = np.histogram(eig, bins=b, range=(-2.5, 2.5), density=True)
    rows = []
    for count, left, right in zip(counts, edges[:-1], edges[1:]):
        mid = (left + right) / 2
        rows.append({"x": clean(float(mid), 4), "simulated": clean(float(count), 4),
                     "semicircle": clean(math.sqrt(max(0.0, 4 - mid * mid)) / (2 * math.pi), 4)})
    return {"histogram": rows, "max_abs_difference": clean(max(abs(r["simulated"] - r["semicircle"]) for r in rows), 4),
            "edges": [clean(float(eig.min()), 4), clean(float(eig.max()), 4)]}


def _percolates(job):
    """
    Run percolation trials (top-level so that it can run in a separate process).

    Inputs:
        job (tuple): (grid size, open probability, trials, seed).

    Returns:
        int: How many trials connected top to bottom.
    """
    import numpy as np
    from scipy import ndimage
    size, p, trials, seed = job
    rng = np.random.default_rng(seed)
    hits = 0
    for _ in range(trials):
        grid = rng.random((size, size)) < p
        labels, _count = ndimage.label(grid)
        top = set(labels[0][labels[0] > 0].tolist())
        if top and top & set(labels[-1][labels[-1] > 0].tolist()):
            hits += 1
    return hits


@operation("phd", "Percolation", "percolation(size=50, probability=0.6, trials=200, seed=1)")
def percolation(size=50, probability=0.5927, trials=200, seed=None):
    """
    Site percolation on a square grid: each site is open with a probability; the result is the share of random
    grids in which open sites connect the top row to the bottom row. Near the critical probability (about
    0.5927) the share jumps from almost 0 to almost 1 as the grid grows. Big runs use separate processes.

    Inputs:
        size (int):          Grid side (5-400).
        probability (float): Chance that a site is open (0-1).
        trials (int):        Random grids (10-20000).
        seed (int | None):   Random seed (repeatable results).

    Returns:
        dict: {"probability", "size", "trials", "percolation_share", "std_error", "critical_probability", "processes"}.
    """
    from toolbox import parallel
    n = integer(size, "size", minimum=5, maximum=400)
    p = number(probability, "probability")
    if not 0 <= p <= 1:
        raise ToolboxError("probability must be between 0 and 1.")
    t = integer(trials, "trials", minimum=10, maximum=20_000)
    base = 0 if seed is None else integer(seed, "seed")
    use_processes = n * n * t >= PROCESS_MIN_CELLS
    parts = parallel.worker_count(8) if use_processes else 1
    chunks = [t // parts + (1 if i < t % parts else 0) for i in range(parts)]
    jobs = [(n, p, c, None if seed is None else base * 1000 + i) for i, c in enumerate(chunks) if c]
    try:
        results = parallel.map_processes(_percolates, jobs) if use_processes else [("ok", _percolates(jobs[0]))]
    except Exception:                                  # no process pool here (some hosts): one process
        results = [("ok", _percolates(job)) for job in jobs]
    if any(status != "ok" for status, _ in results):
        raise ToolboxError("A percolation run failed.")
    hits = sum(value for _, value in results)
    share = hits / t
    return {"probability": clean(p), "size": n, "trials": t, "percolation_share": clean(share, 4),
            "std_error": clean(math.sqrt(share * (1 - share) / t), 4), "critical_probability": 0.5927,
            "processes": len(jobs) if use_processes else 1}


@operation("phd", "Topological data analysis", "persistent_homology_h0([[0, 0], [0, 1], [5, 5], [5, 6.5]])")
def persistent_homology_h0(points):
    """
    The 0-dimensional persistence barcode of a point cloud (Vietoris-Rips filtration): every point starts as its
    own piece at scale 0, and a piece "dies" at the distance where it merges with another (Kruskal's algorithm
    with union-find). Long bars are real clusters; short bars are noise.

    Inputs:
        points (list[list[float]]): 2 to 500 points of the same dimension.

    Returns:
        dict: {"bars": [[birth, death]], "clusters_by_gap", "note"} - one bar never dies (death null).
    """
    if not isinstance(points, (list, tuple)) or not 2 <= len(points) <= 500:
        raise ToolboxError("Give 2 to 500 points.")
    pts = [[number(v, "points") for v in p] for p in points]
    if len({len(p) for p in pts}) != 1:
        raise ToolboxError("All points need the same number of coordinates.")
    edges = sorted((math.dist(pts[i], pts[j]), i, j) for i in range(len(pts)) for j in range(i + 1, len(pts)))
    parent = list(range(len(pts)))

    def find(i):
        """Find a piece's representative (with path halving). Inputs: index. Returns: index."""
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    deaths = []
    for distance, i, j in edges:
        a, b = find(i), find(j)
        if a != b:
            parent[b] = a
            deaths.append(distance)
    bars = [[0, clean(d, 6)] for d in deaths] + [[0, None]]
    gaps = sorted(deaths, reverse=True)
    biggest_jump = max(range(len(gaps) - 1), key=lambda k: gaps[k] - gaps[k + 1]) if len(gaps) > 1 else 0
    return {"bars": bars, "clusters_by_gap": biggest_jump + 2 if len(gaps) > 1 else 1,
            "note": "the number of clusters is read off where the bar lengths jump most"}
