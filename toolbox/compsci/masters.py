"""
toolbox/compsci/masters.py

Master's-level computer science (the study roadmap's stage 5). Each group name below is a roadmap group:

Theory:                       convex_hull, vertex_cover_approximation, ski_rental
Machine learning:             mlp_train (backpropagation learns XOR), q_learning, naive_bayes_classify
Language, vision and speech:  bpe_tokenise, transformer_size (parameters, FLOPs, KV cache), word_error_rate
Systems:                      quorum_systems (crash and Byzantine fault tolerance, R + W > N),
                              consistent_hashing, availability_nines
Architecture:                 mesi_coherence, roofline_model
Networks:                     fat_tree_topology, wireless_link_budget, sdn_flow_match
Languages and verification:   type_inference (Hindley-Milner), lambda_reduce (untyped lambda calculus)
Security:                     laplace_mechanism (differential privacy), shamir_secret_sharing, k_anonymity
Data:                         bloom_filter, pagerank, recommend_items (collaborative filtering)
Interaction and graphics:     ray_trace_sphere, fitts_law, sus_score
Applied:                      two_link_arm (robot kinematics), sequence_alignment (Needleman-Wunsch, Smith-Waterman)

The maths library already has attention, softmax, optimisers, gradient descent, PCA, Nash equilibria and Shapley
values, and the physics library a quantum-circuit simulator; these calculators add the computer-science side.
Everything random takes a seed, and every simulation is bounded in size.
"""

import hashlib
import ipaddress
import itertools
import math
import re
from collections import Counter

from ..errors import ToolboxError
from ._base import cs_operation, int_list, integer, limited_text, number, number_list, pick, positive, text, \
    text_list, tidy

# ---------------------------------------------------------------------------- theory

def _points(values, name="points", minimum=1):
    """
    Read a list of 2-D points.

    Inputs:
        values (list): [[x, y], ...].
        name (str):    Name used in error messages.
        minimum (int): Fewest points allowed.

    Returns:
        list[tuple[float, float]]: The points.
    """
    if not isinstance(values, (list, tuple)) or not minimum <= len(values) <= 100_000:
        raise ToolboxError(f"'{name}' must be a list of at least {minimum} points [x, y].")
    return [tuple(number_list(p, f"{name}[{i}]", 2, 2)) for i, p in enumerate(values)]


@cs_operation("masters", "Theory", 'convex_hull([[0, 0], [2, 0], [1, 1], [2, 2], [0, 2], [1, 3]])')
def convex_hull(points):
    """
    The convex hull of points in the plane (the smallest convex polygon around them) by Andrew's monotone chain
    algorithm in O(n log n), with its area (shoelace formula), its perimeter and which points lie inside.

    Inputs:
        points (list[list[float]]): The points [[x, y], ...].

    Returns:
        dict: {"hull" (anticlockwise from the lowest-left point), "area", "perimeter", "inside"}.
    """
    pts = sorted(set(_points(points, minimum=1)))
    if len(pts) <= 2:
        return {"hull": [list(p) for p in pts], "area": 0.0, "perimeter": 2 * math.dist(*pts) if len(pts) == 2 else 0.0,
                "inside": []}

    def cross(o, a, b):
        """
        The z-component of (a - o) × (b - o): positive for a left turn.

        Inputs:
            o, a, b (tuple): Points.

        Returns:
            float: The cross product.
        """
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    lower, upper = [], []
    for p in pts:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], p) <= 0:
            lower.pop()
        lower.append(p)
    for p in reversed(pts):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], p) <= 0:
            upper.pop()
        upper.append(p)
    hull = lower[:-1] + upper[:-1]
    area = abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(hull, hull[1:] + hull[:1]))) / 2
    perimeter = sum(math.dist(a, b) for a, b in zip(hull, hull[1:] + hull[:1]))
    on_hull = set(hull)
    return tidy({"hull": [list(p) for p in hull], "vertices": len(hull), "area": area, "perimeter": perimeter,
                 "inside": [list(p) for p in pts if p not in on_hull][:1000]})


def _edges(edges, name="edges"):
    """
    Read an undirected edge list.

    Inputs:
        edges (list): [[u, v], ...] with any node names.
        name (str):   Name used in error messages.

    Returns:
        list[tuple[str, str]]: The edges, without loops or repeats.
    """
    if not isinstance(edges, (list, tuple)) or not edges or len(edges) > 10_000:
        raise ToolboxError(f"'{name}' must be a list of 1 to 10,000 edges [u, v].")
    out = []
    for item in edges:
        if not isinstance(item, (list, tuple)) or len(item) != 2:
            raise ToolboxError("Each edge must be [u, v].")
        u, v = str(item[0]), str(item[1])
        if u != v and (u, v) not in out and (v, u) not in out:
            out.append((u, v))
    return out


@cs_operation("masters", "Theory", 'vertex_cover_approximation([[1, 2], [1, 3], [2, 3], [3, 4], [4, 5], [5, 6]])')
def vertex_cover_approximation(edges):
    """
    A vertex cover (vertices touching every edge) by the classic 2-approximation - take both ends of the edges of
    a maximal matching - compared with the true minimum found by exhaustive search on small graphs, showing the
    guarantee: never more than twice the optimum, for an NP-hard problem.

    Inputs:
        edges (list): Undirected edges [[u, v], ...].

    Returns:
        dict: {"approximate cover", "size", "optimal cover", "optimal size", "ratio"}.
    """
    graph = _edges(edges)
    cover, matching = set(), []
    for u, v in graph:
        if u not in cover and v not in cover:
            cover |= {u, v}
            matching.append([u, v])
    nodes = sorted({x for e in graph for x in e})
    result = {"approximate cover": sorted(cover), "size": len(cover), "matching used": matching}
    if len(nodes) <= 22:
        for size in range(0, len(nodes) + 1):
            best = next((c for c in itertools.combinations(nodes, size)
                         if all(u in c or v in c for u, v in graph)), None)
            if best is not None:
                result.update({"optimal cover": list(best), "optimal size": size,
                               "ratio": len(cover) / size if size else 1.0})
                break
    else:
        result["optimal cover"] = "too many vertices to search exhaustively (at most 22)"
    result["guarantee"] = "at most 2 × optimal (each matching edge needs at least one of its ends in any cover)"
    return tidy(result, 6)


@cs_operation("masters", "Theory", 'ski_rental(10, days=4)')
def ski_rental(buy_cost, rent_cost=1, days=None):
    """
    The ski-rental problem, the model of online decisions without knowing the future: rent each day or buy once.
    The break-even strategy (rent until the rent paid would reach the price, then buy) never pays more than
    (2 - rent/price) times what someone who knew the number of days would pay; randomised strategies reach
    e/(e - 1) ≈ 1.58.

    Inputs:
        buy_cost (float):   The price of buying.
        rent_cost (float):  The price of renting for one day.
        days (int | None):  How many days you actually ski (to compare the costs).

    Returns:
        dict: {"buy on day", "competitive ratio", "online cost", "optimal cost", "ratio this time"}.
    """
    price = positive(buy_cost, "buy_cost")
    rent = positive(rent_cost, "rent_cost")
    if rent >= price:
        return {"buy on day": 1, "competitive ratio": 1.0, "note": "renting costs as much as buying: buy at once"}
    buy_day = math.ceil(price / rent)                    # rent for buy_day - 1 days, then buy
    ratio = (((buy_day - 1) * rent) + price) / min(buy_day * rent, price)
    result = {"buy on day": buy_day, "competitive ratio": ratio, "randomised ratio": math.e / (math.e - 1)}
    if days is not None:
        d = integer(days, "days", 0, 10 ** 9)
        online = d * rent if d < buy_day else (buy_day - 1) * rent + price
        optimal = min(d * rent, price)
        result.update({"days": d, "online cost": online, "optimal cost": optimal,
                       "ratio this time": online / optimal if optimal else 1.0})
    return tidy(result, 6)


# ---------------------------------------------------------------------------- machine learning

@cs_operation("masters", "Machine learning", 'mlp_train(hidden=4, epochs=4000, seed=1)')
def mlp_train(inputs=None, targets=None, hidden=4, epochs=5000, learning_rate=0.5, seed=0):
    """
    Train a small neural network - one hidden layer of sigmoid neurons - by backpropagation and gradient descent
    on the cross-entropy loss. With no data it learns XOR, which a single perceptron cannot: the hidden layer
    learns features that make the problem linearly separable.

    Inputs:
        inputs (list[list[float]] | None):  Training examples (default: the four XOR inputs).
        targets (list[float] | None):       Targets between 0 and 1 (default: XOR).
        hidden (int):                       Hidden neurons (1-64).
        epochs (int):                       Training passes (1-100,000).
        learning_rate (float):              The step size.
        seed (int):                         The random seed for the starting weights.

    Returns:
        dict: {"predictions", "rounded", "accuracy", "final loss", "loss curve" (every tenth of training)}.
    """
    import numpy as np
    if inputs is None:
        inputs, targets = [[0, 0], [0, 1], [1, 0], [1, 1]], [0, 1, 1, 0]
    if not isinstance(inputs, (list, tuple)) or not inputs or len(inputs) > 10_000:
        raise ToolboxError("'inputs' must be a list of 1 to 10,000 examples.")
    width = len(inputs[0]) if isinstance(inputs[0], (list, tuple)) else 0
    x = np.array([number_list(r, "input", width, width) for r in inputs], dtype=float)
    y = np.array(number_list(targets, "targets", len(x), len(x)), dtype=float).reshape(-1, 1)
    if ((y < 0) | (y > 1)).any():
        raise ToolboxError("Targets must be between 0 and 1.")
    h = integer(hidden, "hidden", 1, 64)
    passes = integer(epochs, "epochs", 1, 100_000)
    rate = positive(learning_rate, "learning_rate")
    rng = np.random.default_rng(integer(seed, "seed", 0))
    w1, b1 = rng.normal(0, 1, (width, h)), np.zeros(h)
    w2, b2 = rng.normal(0, 1, (h, 1)), np.zeros(1)
    sigmoid = lambda z: 1 / (1 + np.exp(-np.clip(z, -60, 60)))
    curve = []
    for epoch in range(passes):
        hidden_out = sigmoid(x @ w1 + b1)
        output = sigmoid(hidden_out @ w2 + b2)
        loss = float(-np.mean(y * np.log(output + 1e-12) + (1 - y) * np.log(1 - output + 1e-12)))
        if epoch % max(1, passes // 10) == 0:
            curve.append({"epoch": epoch, "loss": loss})
        d_out = (output - y) / len(x)                        # cross-entropy with a sigmoid output
        d_hidden = (d_out @ w2.T) * hidden_out * (1 - hidden_out)
        w2 -= rate * hidden_out.T @ d_out
        b2 -= rate * d_out.sum(axis=0)
        w1 -= rate * x.T @ d_hidden
        b1 -= rate * d_hidden.sum(axis=0)
    output = sigmoid(sigmoid(x @ w1 + b1) @ w2 + b2).ravel()
    rounded = (output > 0.5).astype(int)
    accuracy = float((rounded == (y.ravel() > 0.5)).mean())
    final = float(-np.mean(y.ravel() * np.log(output + 1e-12) + (1 - y.ravel()) * np.log(1 - output + 1e-12)))
    return tidy({"predictions": output.tolist(), "rounded": rounded.tolist(), "accuracy": accuracy,
                 "final loss": final, "loss curve": curve, "parameters": width * h + h + h + 1}, 5)


@cs_operation("masters", "Machine learning", 'q_learning(["S...", ".#.X", "...G"], episodes=500, seed=0)')
def q_learning(grid, episodes=500, alpha=0.5, gamma=0.9, epsilon=0.1, seed=0):
    """
    Reinforcement learning on a grid world with tabular Q-learning: an agent starting at S tries moves, gets -1
    per step, +10 at the goal G and -10 in a pit X, and updates Q(s, a) ← Q + α (r + γ max Q(s', ·) - Q) while
    exploring ε-greedily. Shows the learned policy as arrows and the greedy path, against the true shortest path.

    Inputs:
        grid (list[str]): Rows: "." free, "#" wall, "S" start, "G" goal, "X" pit (up to 12 × 12).
        episodes (int):   Training episodes (1-20,000).
        alpha (float):    Learning rate (0-1).
        gamma (float):    Discount factor (0-1).
        epsilon (float):  Exploration rate (0-1).
        seed (int):       Random seed.

    Returns:
        dict: {"policy" (arrows), "greedy path", "path length", "shortest possible", "reached goal"}.
    """
    import random
    rows = text_list(grid, "grid", 1, 12)
    width = max(len(r) for r in rows)
    if width > 12:
        raise ToolboxError("The grid can be at most 12 × 12.")
    cells = [r.ljust(width, "#") for r in rows]
    where = {ch: [(r, c) for r in range(len(cells)) for c in range(width) if cells[r][c] == ch] for ch in "SG"}
    if len(where["S"]) != 1 or len(where["G"]) != 1:
        raise ToolboxError("Mark exactly one start S and one goal G.")
    start, goal = where["S"][0], where["G"][0]
    count = integer(episodes, "episodes", 1, 20_000)
    a, g, e = (number(v, n) for v, n in ((alpha, "alpha"), (gamma, "gamma"), (epsilon, "epsilon")))
    if not (0 < a <= 1 and 0 <= g <= 1 and 0 <= e <= 1):
        raise ToolboxError("alpha must be in (0, 1], gamma and epsilon in [0, 1].")
    rng = random.Random(integer(seed, "seed", 0))
    moves = {"↑": (-1, 0), "→": (0, 1), "↓": (1, 0), "←": (0, -1)}
    q = {}

    def step(state, move):
        """
        Take one move in the grid world.

        Inputs:
            state (tuple): (row, column).
            move (str):    An arrow.

        Returns:
            tuple: (next state, reward, finished).
        """
        dr, dc = moves[move]
        r, c = state[0] + dr, state[1] + dc
        if not (0 <= r < len(cells) and 0 <= c < width) or cells[r][c] == "#":
            r, c = state                                 # bumping a wall wastes the step
        if cells[r][c] == "G":
            return (r, c), 10.0, True
        if cells[r][c] == "X":
            return (r, c), -10.0, True
        return (r, c), -1.0, False

    def best(state):
        """
        The best known move from a state (ties broken in a fixed order).

        Inputs:
            state (tuple): The state.

        Returns:
            str: The arrow.
        """
        return max(moves, key=lambda m: q.get((state, m), 0.0))

    for _ in range(count):
        state = start
        for _ in range(4 * len(cells) * width):
            move = rng.choice(list(moves)) if rng.random() < e else best(state)
            nxt, reward, done = step(state, move)
            target = reward if done else reward + g * max(q.get((nxt, m), 0.0) for m in moves)
            q[(state, move)] = q.get((state, move), 0.0) + a * (target - q.get((state, move), 0.0))
            state = nxt
            if done:
                break
    policy = []
    for r in range(len(cells)):
        policy.append("".join(cells[r][c] if cells[r][c] in "#GX" else best((r, c)) for c in range(width)))
    state, path, seen = start, [list(start)], {start}
    reached = False
    for _ in range(len(cells) * width):
        state, _, done = step(state, best(state))
        path.append(list(state))
        if done:
            reached = cells[state[0]][state[1]] == "G"
            break
        if state in seen:
            break
        seen.add(state)
    # the true shortest path by breadth-first search, for comparison
    from collections import deque
    queue, dist = deque([start]), {start: 0}
    while queue:
        s = queue.popleft()
        if s == goal:
            break
        for dr, dc in moves.values():
            r, c = s[0] + dr, s[1] + dc
            if 0 <= r < len(cells) and 0 <= c < width and cells[r][c] not in "#X" and (r, c) not in dist:
                dist[(r, c)] = dist[s] + 1
                queue.append((r, c))
    return {"policy": policy, "greedy path": path, "path length": len(path) - 1, "reached goal": reached,
            "shortest possible": dist.get(goal), "episodes": count}


@cs_operation("masters", "Machine learning",
              'naive_bayes_classify(["win money now", "cheap pills offer", "meeting at noon", "lunch tomorrow"], '
              '["spam", "spam", "ham", "ham"], "cheap money offer")')
def naive_bayes_classify(documents, labels, message, smoothing=1.0):
    """
    Classify a text with multinomial naive Bayes, the probabilistic model behind early spam filters: P(class) ×
    Π P(word | class), with Laplace smoothing so unseen words do not zero everything, computed in log space.
    Gives the probability of each class and the words that pushed the decision most.

    Inputs:
        documents (list[str]): Training texts.
        labels (list[str]):    Their classes.
        message (str):         The text to classify.
        smoothing (float):     The Laplace (additive) smoothing count.

    Returns:
        dict: {"prediction", "probabilities", "evidence" (most telling words)}.
    """
    docs = text_list(documents, "documents", 1, 50_000)
    if not isinstance(labels, (list, tuple)) or len(labels) != len(docs):
        raise ToolboxError("Give one label per document.")
    k = positive(smoothing, "smoothing")
    words = lambda t: re.findall(r"[a-z0-9']+", t.lower())
    classes = sorted({str(lab) for lab in labels})
    counts = {c: Counter() for c in classes}
    priors = Counter(str(lab) for lab in labels)
    for doc, lab in zip(docs, labels):
        counts[str(lab)].update(words(doc))
    vocabulary = set().union(*counts.values())
    tokens = [w for w in words(limited_text(message, "message", 20_000))]
    scores = {}
    for c in classes:
        total = sum(counts[c].values())
        scores[c] = math.log(priors[c] / len(docs)) + sum(
            math.log((counts[c][w] + k) / (total + k * (len(vocabulary) + 1))) for w in tokens)
    top = max(scores.values())
    exp = {c: math.exp(s - top) for c, s in scores.items()}
    norm = sum(exp.values())
    prediction = max(scores, key=scores.get)
    evidence = []
    if len(classes) >= 2:
        rival = max((c for c in classes if c != prediction), key=scores.get)
        for w in set(tokens):
            share = lambda c: (counts[c][w] + k) / (sum(counts[c].values()) + k * (len(vocabulary) + 1))
            evidence.append((math.log(share(prediction) / share(rival)), w))
        evidence.sort(reverse=True)
    return tidy({"prediction": prediction, "probabilities": {c: exp[c] / norm for c in classes},
                 "evidence": [{"word": w, "log odds for " + prediction: s} for s, w in evidence[:5]],
                 "unknown words": sorted(set(tokens) - vocabulary)}, 6)


# ---------------------------------------------------------------------------- language, vision and speech

@cs_operation("masters", "Language, vision and speech",
              'bpe_tokenise("low low low low low lower lower newest newest newest newest newest newest widest widest widest", merges=10, text_to_split="lowest")')
def bpe_tokenise(corpus, merges=10, text_to_split=None):
    """
    Byte-pair encoding, the tokeniser of GPT-style language models: start from characters (with an end-of-word
    mark _), repeatedly merge the most frequent adjacent pair into a new token, and record the merges; then
    split new text with the learned merges. Rare words fall apart into known pieces instead of being unknown.

    Inputs:
        corpus (str):          Training text.
        merges (int):          How many merges to learn (1-5000).
        text_to_split (str | None): A text to tokenise with the learned merges.

    Returns:
        dict: {"merges", "vocabulary size", "tokens" (of the text)}.
    """
    source = limited_text(corpus, "corpus", 500_000)
    limit = integer(merges, "merges", 1, 5000)
    frequencies = Counter(source.split())
    vocab = {tuple(word) + ("_",): n for word, n in frequencies.items()}
    learned = []
    for _ in range(limit):
        pairs = Counter()
        for symbols, n in vocab.items():
            for pair in zip(symbols, symbols[1:]):
                pairs[pair] += n
        if not pairs:
            break
        best = max(pairs, key=pairs.get)             # the most frequent pair; ties go to the pair seen first
        count = pairs[best]
        learned.append({"pair": list(best), "new token": "".join(best), "count": count})
        merged = {}
        for symbols, n in vocab.items():
            out, i = [], 0
            while i < len(symbols):
                if i + 1 < len(symbols) and (symbols[i], symbols[i + 1]) == best:
                    out.append(symbols[i] + symbols[i + 1])
                    i += 2
                else:
                    out.append(symbols[i])
                    i += 1
            merged[tuple(out)] = merged.get(tuple(out), 0) + n
        vocab = merged
    alphabet = {ch for word in frequencies for ch in word} | {"_"}
    result = {"merges": learned, "vocabulary size": len(alphabet) + len(learned),
              "corpus as tokens": {" ".join(s): n for s, n in list(vocab.items())[:50]}}
    sample = text_to_split
    if sample is not None:
        tokens = []
        for word in limited_text(sample, "text", 20_000).split():
            symbols = list(word) + ["_"]
            for m in learned:
                a, b = m["pair"]
                out, i = [], 0
                while i < len(symbols):
                    if i + 1 < len(symbols) and symbols[i] == a and symbols[i + 1] == b:
                        out.append(a + b)
                        i += 2
                    else:
                        out.append(symbols[i])
                        i += 1
                symbols = out
            tokens.extend(symbols)
        result["tokens"] = tokens
    return result


@cs_operation("masters", "Language, vision and speech", 'transformer_size(12, 768, 50257, 1024)')
def transformer_size(layers, d_model, vocab, context, ffn_multiplier=4, kv_heads_fraction=1.0, batch=1,
                     bytes_per_value=2, learned_positions=True):
    """
    The size of a decoder-only transformer (a GPT-style language model): parameters (attention 4d², feed-forward
    2·m·d², embeddings), memory for the weights, compute per token (about 2 × parameters forward, 6 × to train)
    and the KV cache that grows with the context - why long contexts are memory-hungry.

    Inputs:
        layers (int):              Transformer blocks.
        d_model (int):             Hidden width.
        vocab (int):               Vocabulary size.
        context (int):             Context length in tokens.
        ffn_multiplier (float):    Feed-forward width ÷ d_model (4 in GPT-2).
        kv_heads_fraction (float): Key/value heads ÷ query heads (1 = multi-head; smaller = grouped-query).
        batch (int):               Sequences held in the KV cache at once.
        bytes_per_value (float):   2 for 16-bit, 1 for 8-bit, 0.5 for 4-bit weights.
        learned_positions (bool):  Count a learned position embedding (GPT-2) or not (rotary).

    Returns:
        dict: {"parameters", "per layer", "embeddings", "weights (GB)", "FLOPs per token", "KV cache (GB)"}.
    """
    n_layers = integer(layers, "layers", 1, 1000)
    d = integer(d_model, "d_model", 1, 1_000_000)
    v = integer(vocab, "vocab", 1, 10_000_000)
    ctx = integer(context, "context", 1, 100_000_000)
    m = positive(ffn_multiplier, "ffn_multiplier")
    kv = positive(kv_heads_fraction, "kv_heads_fraction")
    b = integer(batch, "batch", 1, 100_000)
    width = positive(bytes_per_value, "bytes_per_value")
    attention = (2 + 2 * kv) * d * d                      # Q and output full width; K and V scaled for GQA
    feed_forward = 2 * m * d * d
    norms = 4 * d
    per_layer = round(attention + feed_forward + norms)
    embeddings = v * d + (ctx * d if learned_positions else 0)
    total = round(n_layers * per_layer + embeddings + 2 * d)    # the final layer norm adds 2d
    kv_cache = 2 * n_layers * ctx * d * kv * b * width
    return tidy({"parameters": total, "parameters (millions)": total / 1e6, "per layer": per_layer,
                 "embeddings": embeddings, "weights (GB)": total * width / 1e9,
                 "FLOPs per token (forward)": 2 * total, "FLOPs per token (training)": 6 * total,
                 "KV cache (GB)": kv_cache / 1e9}, 6)


@cs_operation("masters", "Language, vision and speech", 'word_error_rate("the cat sat on the mat", "the cat sit on mat")')
def word_error_rate(reference, hypothesis):
    """
    The word error rate of speech recognition (or machine translation): the fewest word substitutions, deletions
    and insertions turning the reference into the system's output, divided by the number of reference words -
    plus the character error rate.

    Inputs:
        reference (str):  What was really said.
        hypothesis (str): What the system heard.

    Returns:
        dict: {"WER", "substitutions", "deletions", "insertions", "reference words", "CER"}.
    """
    ref = limited_text(reference, "reference", 50_000).split()
    hyp = hypothesis.split() if isinstance(hypothesis, str) else text(hypothesis, "hypothesis").split()
    if len(ref) * max(1, len(hyp)) > 4_000_000:
        raise ToolboxError("The texts are too long to compare.")

    def align(a, b):
        """
        Levenshtein alignment counting each kind of edit.

        Inputs:
            a, b (list): The reference and hypothesis units.

        Returns:
            tuple: (substitutions, deletions, insertions).
        """
        rows = [[(j, 0, 0, j) for j in range(len(b) + 1)]]      # (cost, subs, dels, ins)
        for i in range(1, len(a) + 1):
            row = [(i, 0, i, 0)]
            for j in range(1, len(b) + 1):
                diag, up, left = rows[i - 1][j - 1], rows[i - 1][j], row[j - 1]
                options = [(diag[0] + (a[i - 1] != b[j - 1]), diag[1] + (a[i - 1] != b[j - 1]), diag[2], diag[3]),
                           (up[0] + 1, up[1], up[2] + 1, up[3]), (left[0] + 1, left[1], left[2], left[3] + 1)]
                row.append(min(options))
            rows.append(row)
        _, s, d, ins = rows[-1][-1]
        return s, d, ins

    s, d, ins = align(ref, hyp)
    chars_ref, chars_hyp = list(" ".join(ref)), list(" ".join(hyp))
    cer = None
    if len(chars_ref) * max(1, len(chars_hyp)) <= 4_000_000:
        cs, cd, ci = align(chars_ref, chars_hyp)
        cer = (cs + cd + ci) / len(chars_ref)
    return tidy({"WER": (s + d + ins) / len(ref), "substitutions": s, "deletions": d, "insertions": ins,
                 "reference words": len(ref), "CER": cer}, 6)


# ---------------------------------------------------------------------------- systems

@cs_operation("masters", "Systems", 'quorum_systems(5, read=2, write=4)')
def quorum_systems(nodes, read=None, write=None, byzantine=False):
    """
    Fault tolerance of replicated systems: how many crashed nodes a majority-based consensus protocol (Paxos,
    Raft) survives - f = ⌊(n - 1)/2⌋, or ⌊(n - 1)/3⌋ for Byzantine (lying) nodes as in PBFT - and, for read and
    write quorums R and W, whether reads always see the latest write (R + W > N) and how many failures each
    operation tolerates.

    Inputs:
        nodes (int):        Replicas N.
        read (int | None):  Read quorum R.
        write (int | None): Write quorum W.
        byzantine (bool):   Nodes may act maliciously.

    Returns:
        dict: {"tolerates", "majority", "strong consistency", "read survives", "write survives", "notes"}.
    """
    n = integer(nodes, "nodes", 1, 100_000)
    f = (n - 1) // 3 if byzantine else (n - 1) // 2
    result = {"nodes": n, "fault model": "Byzantine" if byzantine else "crash",
              "tolerates": f, "quorum needed": (2 * f + 1) if byzantine else n // 2 + 1,
              "nodes needed for f failures": "3f + 1" if byzantine else "2f + 1"}
    if read is not None or write is not None:
        r = integer(read if read is not None else n // 2 + 1, "read", 1, n)
        w = integer(write if write is not None else n // 2 + 1, "write", 1, n)
        result.update({"read quorum": r, "write quorum": w, "strong consistency": r + w > n,
                       "no conflicting writes": 2 * w > n, "read survives": n - r, "write survives": n - w,
                       "note": ("every read quorum overlaps every write quorum, so a read sees the latest write"
                                if r + w > n else "R + W ≤ N: a read may miss the latest write (eventual consistency)")})
    return result


def _ring_position(label):
    """
    A position on a 32-bit hash ring (from MD5, used for spreading, not for security).

    Inputs:
        label (str): A node or key name.

    Returns:
        int: The position.
    """
    return int.from_bytes(hashlib.md5(label.encode("utf-8")).digest()[:4], "big")


@cs_operation("masters", "Systems", 'consistent_hashing(["A", "B", "C"], ["k1", "k2", "k3", "k4", "k5", "k6", "k7", "k8"], virtual_nodes=10, add_node="D")')
def consistent_hashing(nodes, keys, virtual_nodes=1, add_node=None, remove_node=None):
    """
    Consistent hashing, as used by distributed caches and databases (Dynamo, Cassandra): nodes and keys are hashed
    onto a ring and each key belongs to the next node clockwise, so adding or removing a node moves only about
    1/N of the keys - against nearly all of them with "hash mod N". Virtual nodes even out the load.

    Inputs:
        nodes (list[str]):   Node names.
        keys (list[str]):    Key names.
        virtual_nodes (int): Points per node on the ring (1-1000).
        add_node (str | None):    A node to add.
        remove_node (str | None): A node to remove.

    Returns:
        dict: {"assignment", "load", "moved" (fraction of keys moved by the change), "moved with mod N"}.
    """
    servers = text_list(nodes, "nodes", 1, 1000)
    items = [str(k) for k in text_list(keys, "keys", 1, 100_000)]
    copies = integer(virtual_nodes, "virtual_nodes", 1, 1000)

    def assign(members):
        """
        Map every key to its node on the ring.

        Inputs:
            members (list[str]): The nodes.

        Returns:
            dict: key -> node.
        """
        ring = sorted((_ring_position(f"{m}#{i}"), m) for m in members for i in range(copies))
        positions = [p for p, _ in ring]
        import bisect
        out = {}
        for k in items:
            index = bisect.bisect(positions, _ring_position(k)) % len(ring)
            out[k] = ring[index][1]
        return out

    before = assign(servers)
    load = Counter(before.values())
    result = {"assignment": dict(list(before.items())[:200]),
              "load": {m: load.get(m, 0) for m in servers},
              "ideal load": len(items) / len(servers)}
    if add_node is not None or remove_node is not None:
        after_nodes = list(servers)
        if add_node is not None:
            after_nodes.append(text(add_node, "add_node"))
        if remove_node is not None:
            if remove_node not in after_nodes:
                raise ToolboxError(f"{remove_node!r} is not a node.")
            after_nodes.remove(remove_node)
        after = assign(after_nodes)
        moved = sum(before[k] != after[k] for k in items)
        mod_before = {k: servers[_ring_position(k) % len(servers)] for k in items}
        mod_after = {k: after_nodes[_ring_position(k) % len(after_nodes)] for k in items}
        result.update({"moved": moved / len(items), "keys moved": moved,
                       "moved with mod N": sum(mod_before[k] != mod_after[k] for k in items) / len(items),
                       "load after": dict(Counter(after.values()))})
    return tidy(result, 6)


@cs_operation("masters", "Systems", 'availability_nines([0.999, 0.999], "parallel")')
def availability_nines(availability, arrangement="single"):
    """
    System availability: combine components in series (all needed: multiply availabilities) or in parallel
    (redundant: fails only if all fail), and turn the result into "nines" and downtime per year, month and week -
    the language of service-level objectives.

    Inputs:
        availability (float | list[float]): One availability (0.9995) or several components'.
        arrangement (str):  single, series or parallel.

    Returns:
        dict: {"availability", "nines", "downtime per year", "downtime per month", "downtime per week"}.
    """
    values = [availability] if isinstance(availability, (int, float)) and not isinstance(availability, bool) else \
        number_list(availability, "availability", 1, 1000)
    for v in values:
        if not 0 <= v <= 1:
            raise ToolboxError("Availabilities are fractions between 0 and 1 (0.999 = 99.9%).")
    kind = pick(["single", "series", "parallel"], arrangement, "arrangement")
    if kind == "parallel":
        total = 1 - math.prod(1 - v for v in values)
    else:
        total = math.prod(values)
    nines = -math.log10(1 - total) if total < 1 else math.inf

    def duration(seconds):
        """
        A duration in readable units.

        Inputs:
            seconds (float): Seconds.

        Returns:
            str: For example "8.77 hours".
        """
        for unit, size in (("days", 86400), ("hours", 3600), ("minutes", 60), ("seconds", 1)):
            if seconds >= size:
                return f"{seconds / size:.3g} {unit}"
        return f"{seconds:.3g} seconds"

    year = 365.25 * 86400
    return tidy({"availability": total, "percent": 100 * total, "nines": nines,
                 "downtime per year": duration((1 - total) * year), "downtime per month": duration((1 - total) * year / 12),
                 "downtime per week": duration((1 - total) * 7 * 86400)}, 8)


# ---------------------------------------------------------------------------- architecture

@cs_operation("masters", "Architecture", 'mesi_coherence(["P0 read X", "P1 read X", "P0 write X", "P1 read X", "P1 write X"])')
def mesi_coherence(operations, cores=None):
    """
    The MESI cache-coherence protocol on a shared bus: each core's copy of a line is Modified, Exclusive, Shared
    or Invalid; reads and writes change the states and cause bus transactions (BusRd, BusRdX, BusUpgr) and
    write-backs, so every core always sees the latest value.

    Inputs:
        operations (list[str]): "P0 read X", "P1 write Y" ... in order.
        cores (int | None):     Number of cores (default: the highest core named + 1).

    Returns:
        dict: {"steps": [{"operation", "states", "bus", "write-back"}], "bus transactions", "final"}.
    """
    if not isinstance(operations, (list, tuple)) or not operations or len(operations) > 2000:
        raise ToolboxError("'operations' must be a list of 1 to 2000 operations such as \"P0 read X\".")
    parsed = []
    for raw in operations:
        match = re.fullmatch(r"\s*P(\d+)\s+(read|write|r|w)\s+(\w+)\s*", text(raw, "operation"), re.I)
        if not match:
            raise ToolboxError(f"I can't read '{raw}'. Write e.g. 'P0 read X' or 'P1 write X'.")
        parsed.append((int(match.group(1)), match.group(2).lower()[0], match.group(3)))
    n = integer(cores, "cores", 1, 64) if cores is not None else max(p for p, _, _ in parsed) + 1
    if any(p >= n for p, _, _ in parsed):
        raise ToolboxError("A core number is beyond the number of cores.")
    state, steps, bus_count = {}, [], Counter()
    for (core, kind, line), raw in zip(parsed, operations):
        states = state.setdefault(line, ["I"] * n)
        mine, others = states[core], [i for i in range(n) if i != core]
        bus, write_back = None, None
        if kind == "r":
            if mine == "I":
                holders = [i for i in others if states[i] != "I"]
                bus = "BusRd"
                for i in holders:
                    if states[i] == "M":
                        write_back = f"P{i} writes the line back"
                    states[i] = "S"
                states[core] = "S" if holders else "E"
        else:
            if mine == "M":
                pass
            elif mine == "E":
                states[core] = "M"                       # silent upgrade: nobody else has it
            else:
                bus = "BusUpgr" if mine == "S" else "BusRdX"
                for i in others:
                    if states[i] == "M":
                        write_back = f"P{i} writes the line back"
                    states[i] = "I"
                states[core] = "M"
        if bus:
            bus_count[bus] += 1
        steps.append({"operation": raw, "line": line, "states": {f"P{i}": s for i, s in enumerate(states)},
                      "bus": bus, "write-back": write_back})
    return {"steps": steps, "bus transactions": dict(bus_count),
            "final": {line: {f"P{i}": s for i, s in enumerate(st)} for line, st in state.items()}}


@cs_operation("masters", "Architecture", 'roofline_model(19500, 1555, intensity=10)')
def roofline_model(peak_gflops, bandwidth_gbs, intensity=None, flops=None, bytes_moved=None):
    """
    The roofline model of a processor or accelerator: a kernel doing I floating-point operations per byte moved
    from memory can reach at most min(peak, I × bandwidth). Below the ridge point it is memory-bound (faster
    memory or data reuse helps), above it compute-bound.

    Inputs:
        peak_gflops (float):   Peak compute in GFLOP/s.
        bandwidth_gbs (float): Memory bandwidth in GB/s.
        intensity (float | None): Arithmetic intensity in FLOP/byte, or give flops and bytes_moved.
        flops (float | None):     Operations the kernel does.
        bytes_moved (float | None): Bytes it moves to and from memory.

    Returns:
        dict: {"ridge point (FLOP/byte)", "attainable (GFLOP/s)", "bound", "fraction of peak"}.
    """
    peak = positive(peak_gflops, "peak_gflops")
    bandwidth = positive(bandwidth_gbs, "bandwidth_gbs")
    if intensity is None:
        if flops is None or bytes_moved is None:
            raise ToolboxError("Give the intensity, or both flops and bytes_moved.")
        intensity = positive(flops, "flops") / positive(bytes_moved, "bytes_moved")
    i = positive(intensity, "intensity")
    attainable = min(peak, i * bandwidth)
    ridge = peak / bandwidth
    return tidy({"intensity (FLOP/byte)": i, "ridge point (FLOP/byte)": ridge, "attainable (GFLOP/s)": attainable,
                 "bound": "memory-bound" if i < ridge else "compute-bound", "fraction of peak": attainable / peak,
                 "examples": {"vector add (a+b)": 1 / 12, "dense n×n matrix multiply": "about n/12 for 32-bit values"}}, 6)


# ---------------------------------------------------------------------------- networks

@cs_operation("masters", "Networks", 'fat_tree_topology(4)')
def fat_tree_topology(k, link_gbps=10):
    """
    A k-ary fat-tree data-centre network (Al-Fares et al. 2008), built from identical k-port switches: k pods of
    k/2 edge and k/2 aggregation switches, (k/2)² core switches, k³/4 hosts, full bisection bandwidth, and the
    number of equal-cost paths between hosts in different pods.

    Inputs:
        k (int):           Ports per switch (even, 2-256).
        link_gbps (float): Speed of every link.

    Returns:
        dict: {"hosts", "edge switches", "aggregation switches", "core switches", "switches", "links",
        "paths between pods", "bisection bandwidth (Gbit/s)"}.
    """
    ports = integer(k, "k", 2, 256)
    if ports % 2:
        raise ToolboxError("A fat tree needs an even number of ports per switch.")
    speed = positive(link_gbps, "link_gbps")
    half = ports // 2
    hosts = ports ** 3 // 4
    edge = aggregation = ports * half
    core = half * half
    links = hosts + edge * half + aggregation * half                # host-edge, edge-agg, agg-core
    return tidy({"k": ports, "pods": ports, "hosts": hosts, "edge switches": edge, "aggregation switches": aggregation,
                 "core switches": core, "switches": edge + aggregation + core, "links": links,
                 "paths between pods": core, "bisection bandwidth (Gbit/s)": hosts / 2 * speed})


@cs_operation("masters", "Networks", 'wireless_link_budget(20, 2400, 0.1, sensitivity_dbm=-80)')
def wireless_link_budget(tx_power_dbm, frequency_mhz, distance_km, tx_gain_dbi=0.0, rx_gain_dbi=0.0, losses_db=0.0,
                         sensitivity_dbm=None):
    """
    A wireless link budget: free-space path loss (FSPL = 20 log₁₀ d + 20 log₁₀ f + 32.44 dB, d in km, f in MHz),
    the power that arrives, and the margin above the receiver's sensitivity - with the rule of thumb that every
    doubling of distance costs 6 dB.

    Inputs:
        tx_power_dbm (float):  Transmit power in dBm (20 dBm = 100 mW).
        frequency_mhz (float): Frequency in MHz (2400 for 2.4 GHz Wi-Fi).
        distance_km (float):   Distance in km.
        tx_gain_dbi, rx_gain_dbi (float): Antenna gains.
        losses_db (float):     Cables, walls and other losses.
        sensitivity_dbm (float | None): The weakest signal the receiver can use.

    Returns:
        dict: {"path loss (dB)", "received (dBm)", "received (mW)", "margin (dB)", "link works"}.
    """
    power = number(tx_power_dbm, "tx_power_dbm")
    f = positive(frequency_mhz, "frequency_mhz")
    d = positive(distance_km, "distance_km")
    loss = 20 * math.log10(d) + 20 * math.log10(f) + 32.44
    received = power + number(tx_gain_dbi, "tx_gain_dbi") + number(rx_gain_dbi, "rx_gain_dbi") - loss - \
        positive(losses_db, "losses_db", allow_zero=True)
    result = {"path loss (dB)": loss, "received (dBm)": received, "received (mW)": 10 ** (received / 10)}
    if sensitivity_dbm is not None:
        margin = received - number(sensitivity_dbm, "sensitivity_dbm")
        result.update({"margin (dB)": margin, "link works": margin >= 0,
                       "range at 0 dB margin (km)": d * 10 ** (margin / 20)})
    return tidy(result, 6)


@cs_operation("masters", "Networks",
              'sdn_flow_match([{"priority": 10, "match": {"dst_ip": "10.0.0.0/8", "dst_port": 22}, "action": "drop"}, '
              '{"priority": 1, "match": {}, "action": "forward:1"}], {"dst_ip": "10.1.2.3", "dst_port": 22})')
def sdn_flow_match(rules, packet):
    """
    Match a packet against a software-defined-networking flow table (OpenFlow style): every rule has a priority, a
    match on header fields (exact values, IP prefixes, port ranges; missing fields are wildcards) and an action;
    the highest-priority matching rule wins.

    Inputs:
        rules (list[dict]): [{"priority", "match": {field: value}, "action"}]; values can be "10.0.0.0/8" or
                            [low, high] port ranges.
        packet (dict):      Header fields, e.g. {"src_ip", "dst_ip", "protocol", "dst_port"}.

    Returns:
        dict: {"action", "rule", "all matches"}.
    """
    if not isinstance(rules, (list, tuple)) or not rules or len(rules) > 10_000:
        raise ToolboxError("'rules' must be a list of 1 to 10,000 rules.")
    if not isinstance(packet, dict):
        raise ToolboxError("'packet' must be a dictionary of header fields.")

    def field_matches(want, have):
        """
        Whether one header field matches a rule's condition.

        Inputs:
            want (object): The rule's value (exact, prefix or [low, high]).
            have (object): The packet's value.

        Returns:
            bool: True if it matches.
        """
        if have is None:
            return False
        if isinstance(want, (list, tuple)) and len(want) == 2:
            return number(want[0], "range") <= number(have, "port") <= number(want[1], "range")
        if isinstance(want, str) and "/" in want:
            try:
                return ipaddress.ip_address(str(have)) in ipaddress.ip_network(want, strict=False)
            except ValueError:
                return False
        return str(want).lower() == str(have).lower()

    matches = []
    for index, rule in enumerate(rules):
        if not isinstance(rule, dict) or "action" not in rule:
            raise ToolboxError(f"Rule {index} must have an action.")
        conditions = rule.get("match", {}) or {}
        if all(field_matches(v, packet.get(k)) for k, v in conditions.items()):
            matches.append((number(rule.get("priority", 0), "priority"), -index, rule))
    if not matches:
        return {"action": "table miss (send to the controller)", "rule": None, "all matches": []}
    matches.sort(key=lambda m: (m[0], m[1]), reverse=True)
    return {"action": matches[0][2]["action"], "rule": matches[0][2],
            "all matches": [m[2] for m in matches][:50]}


# ---------------------------------------------------------------------------- languages and verification

class _TypeVar:
    """
    A type variable for Hindley-Milner inference, bound by unification.

    Inputs (constructor):
        number (int): Its identity.

    Output:
        An object that may later point at another type.
    """

    def __init__(self, number_):
        """
        Make an unbound variable.

        Inputs:
            number_ (int): Its identity.

        Returns:
            None.
        """
        self.number, self.bound = number_, None


def _prune(t):
    """
    Follow type-variable bindings to the representative type.

    Inputs:
        t (object): A type: _TypeVar, ("int",), ("bool",) or ("->", a, b).

    Returns:
        object: The representative.
    """
    while isinstance(t, _TypeVar) and t.bound is not None:
        t = t.bound
    return t


def _occurs(v, t):
    """
    Whether a type variable occurs inside a type (an infinite type would follow).

    Inputs:
        v (_TypeVar): The variable.
        t (object):   The type.

    Returns:
        bool: True if it occurs.
    """
    t = _prune(t)
    if t is v:
        return True
    return isinstance(t, tuple) and any(_occurs(v, part) for part in t[1:])


def _unify(a, b):
    """
    Make two types equal by binding variables (Robinson unification with the occurs check).

    Inputs:
        a, b (object): Types.

    Returns:
        None.

    Raises:
        ToolboxError: If they cannot be unified.
    """
    a, b = _prune(a), _prune(b)
    if isinstance(a, _TypeVar):
        if a is not b:
            if _occurs(a, b):
                raise ToolboxError("Type error: the expression would need an infinite type (as in \\x. x x).")
            a.bound = b
        return
    if isinstance(b, _TypeVar):
        _unify(b, a)
        return
    if a[0] != b[0] or len(a) != len(b):
        raise ToolboxError(f"Type error: {_show_type(a)} does not match {_show_type(b)}.")
    for x, y in zip(a[1:], b[1:]):
        _unify(x, y)


def _show_type(t, names=None):
    """
    Write a type with 'a, 'b ... for its variables.

    Inputs:
        t (object):          The type.
        names (dict | None): Variable numbers already named.

    Returns:
        str: For example "('a -> 'b) -> 'a -> 'b".
    """
    names = {} if names is None else names
    t = _prune(t)
    if isinstance(t, _TypeVar):
        if t.number not in names:
            names[t.number] = "'" + "abcdefghijklmnopqrstuvwxyz"[len(names) % 26] + ("" if len(names) < 26 else str(len(names) // 26))
        return names[t.number]
    if t[0] == "->":
        left = _show_type(t[1], names)
        if isinstance(_prune(t[1]), tuple) and _prune(t[1])[0] == "->":
            left = f"({left})"
        return f"{left} -> {_show_type(t[2], names)}"
    return t[0]


def _ml_tokens(source):
    """
    Split a mini-ML expression into tokens.

    Inputs:
        source (str): The expression.

    Returns:
        list[str]: The tokens.
    """
    tokens = re.findall(r"->|==|<=|\\|λ|[A-Za-z_][A-Za-z0-9_']*|\d+|[().=+\-*<]|\S", source)
    return ["\\" if t in ("λ", "fun") else t for t in tokens]


def _ml_parse(tokens):
    """
    Parse mini-ML: \\x. e (or fun x -> e), let x = e in e, if e then e else e, application by juxtaposition,
    integers, true/false and the operators + - * == <.

    Inputs:
        tokens (list[str]): From _ml_tokens.

    Returns:
        tuple: The syntax tree.
    """
    position = 0
    keywords = {"let", "in", "if", "then", "else", "true", "false"}

    def peek():
        """
        The next token.

        Inputs:
            None.

        Returns:
            str | None: The token.
        """
        return tokens[position] if position < len(tokens) else None

    def take(expected=None):
        """
        Use the next token.

        Inputs:
            expected (str | None): A token that must come next.

        Returns:
            str: The token.
        """
        nonlocal position
        token = peek()
        if token is None or (expected is not None and token != expected):
            raise ToolboxError(f"Expected '{expected}'" + (f" but found '{token}'." if token else " at the end."))
        position += 1
        return token

    def expression():
        """
        A full expression (lambda, let, if or a comparison).

        Inputs:
            None.

        Returns:
            tuple: The tree.
        """
        token = peek()
        if token == "\\":
            take()
            name = take()
            if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_']*", name) or name in keywords:
                raise ToolboxError(f"'{name}' cannot be a parameter name.")
            if peek() in (".", "->"):
                take()
            else:
                raise ToolboxError("Write a function as \\x. body (or fun x -> body).")
            return ("lam", name, expression())
        if token == "let":
            take()
            name = take()
            take("=")
            bound = expression()
            take("in")
            return ("let", name, bound, expression())
        if token == "if":
            take()
            test = expression()
            take("then")
            yes = expression()
            take("else")
            return ("if", test, yes, expression())
        return comparison()

    def comparison():
        """
        == and <.

        Inputs:
            None.

        Returns:
            tuple: The tree.
        """
        left = additive()
        while peek() in ("==", "<"):
            op = take()
            left = ("op", op, left, additive())
        return left

    def additive():
        """
        + and -.

        Inputs:
            None.

        Returns:
            tuple: The tree.
        """
        left = multiplicative()
        while peek() in ("+", "-"):
            op = take()
            left = ("op", op, left, multiplicative())
        return left

    def multiplicative():
        """
        *.

        Inputs:
            None.

        Returns:
            tuple: The tree.
        """
        left = application()
        while peek() == "*":
            take()
            left = ("op", "*", left, application())
        return left

    def application():
        """
        Function application by juxtaposition (left-associative).

        Inputs:
            None.

        Returns:
            tuple: The tree.
        """
        node = atom()
        while peek() is not None and (peek() == "(" or peek() == "\\" or
                                      (re.fullmatch(r"[A-Za-z_0-9][A-Za-z0-9_']*", peek()) and
                                       peek() not in ("in", "then", "else", "let", "if"))):
            node = ("app", node, atom() if peek() != "\\" else expression())
        return node

    def atom():
        """
        A variable, number, boolean or bracketed expression.

        Inputs:
            None.

        Returns:
            tuple: The tree.
        """
        token = take()
        if token == "(":
            node = expression()
            take(")")
            return node
        if token.isdigit():
            return ("int", int(token))
        if token in ("true", "false"):
            return ("bool", token == "true")
        if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_']*", token) and token not in keywords:
            return ("var", token)
        raise ToolboxError(f"Unexpected '{token}'.")

    tree = expression()
    if position != len(tokens):
        raise ToolboxError(f"Unexpected '{tokens[position]}' after the expression.")
    return tree


@cs_operation("masters", "Languages and verification", 'type_inference("\\\\f. \\\\x. f (f x)")')
def type_inference(expression):
    """
    Infer the most general type of a small functional program with the Hindley-Milner algorithm (as in ML,
    OCaml and Haskell): no type annotations, unification with the occurs check, and let-polymorphism (a let-bound
    function can be used at several types). Reports type errors such as applying a number or \\x. x x.

    Inputs:
        expression (str): Mini-ML: \\x. e (or λx. e, fun x -> e), application f x, let x = e in e,
                          if e then e else e, integers, true, false, + - * (int), == and < (int → bool).

    Returns:
        dict: {"expression", "type"}.
    """
    tree = _ml_parse(_ml_tokens(limited_text(expression, "expression", 5000)))
    counter = itertools.count()
    fresh = lambda: _TypeVar(next(counter))
    INT, BOOL = ("int",), ("bool",)

    def generalise(t, env):
        """
        Quantify the type variables not free in the environment (let-polymorphism).

        Inputs:
            t (object):  The type.
            env (dict):  The environment.

        Returns:
            tuple: ("scheme", variables, type).
        """
        def free(x, out):
            """
            Collect the free type variables of a type.

            Inputs:
                x (object): The type.
                out (set):  Collected variables.

            Returns:
                set: The variables.
            """
            x = _prune(x)
            if isinstance(x, _TypeVar):
                out.add(x)
            elif isinstance(x, tuple):
                for part in x[1:]:
                    free(part, out)
            return out
        env_free = set()
        for scheme in env.values():
            env_free |= free(scheme[2], set()) - set(scheme[1])
        return ("scheme", list(free(t, set()) - env_free), t)

    def instantiate(scheme):
        """
        Give a type scheme fresh variables.

        Inputs:
            scheme (tuple): ("scheme", variables, type).

        Returns:
            object: The type.
        """
        mapping = {v: fresh() for v in scheme[1]}

        def copy(x):
            """
            Copy a type, replacing quantified variables.

            Inputs:
                x (object): The type.

            Returns:
                object: The copy.
            """
            x = _prune(x)
            if isinstance(x, _TypeVar):
                return mapping.get(x, x)
            return (x[0],) + tuple(copy(p) for p in x[1:])
        return copy(scheme[2])

    def infer(node, env, depth=0):
        """
        Algorithm W.

        Inputs:
            node (tuple): The syntax tree.
            env (dict):   Variable -> type scheme.
            depth (int):  Recursion depth.

        Returns:
            object: The node's type.
        """
        if depth > 500:
            raise ToolboxError("The expression is nested too deeply.")
        kind = node[0]
        if kind == "int":
            return INT
        if kind == "bool":
            return BOOL
        if kind == "var":
            if node[1] not in env:
                raise ToolboxError(f"Unbound variable '{node[1]}'.")
            return instantiate(env[node[1]])
        if kind == "lam":
            argument = fresh()
            body = infer(node[2], {**env, node[1]: ("scheme", [], argument)}, depth + 1)
            return ("->", argument, body)
        if kind == "app":
            function, argument, result = infer(node[1], env, depth + 1), infer(node[2], env, depth + 1), fresh()
            _unify(function, ("->", argument, result))
            return result
        if kind == "let":
            bound = infer(node[2], env, depth + 1)
            return infer(node[3], {**env, node[1]: generalise(bound, env)}, depth + 1)
        if kind == "if":
            _unify(infer(node[1], env, depth + 1), BOOL)
            yes, no = infer(node[2], env, depth + 1), infer(node[3], env, depth + 1)
            _unify(yes, no)
            return yes
        left, right = infer(node[2], env, depth + 1), infer(node[3], env, depth + 1)
        _unify(left, INT)
        _unify(right, INT)
        return BOOL if node[1] in ("==", "<") else INT

    return {"expression": expression.strip(), "type": _show_type(infer(tree, {}))}


def _lambda_parse(source, macros):
    """
    Parse an untyped lambda-calculus term: \\x. body (or λx y. body), application by juxtaposition, brackets,
    names, digits as Church numerals and upper-case macro names.

    Inputs:
        source (str):  The term.
        macros (dict): Name -> term source.

    Returns:
        tuple: ("var", x), ("lam", x, body) or ("app", f, a).
    """
    tokens = re.findall(r"\\|λ|\.|\(|\)|[A-Za-z_][A-Za-z0-9_']*|\d+|\S", source)
    position = 0

    def term():
        """
        A term (a lambda or an application chain).

        Inputs:
            None.

        Returns:
            tuple: The term.
        """
        nonlocal position
        if position < len(tokens) and tokens[position] in ("\\", "λ"):
            position += 1
            names = []
            while position < len(tokens) and tokens[position] != ".":
                names.append(tokens[position])
                position += 1
            if not names or position >= len(tokens):
                raise ToolboxError("Write abstractions as \\x. body or \\x y. body.")
            position += 1
            body = term()
            for name in reversed(names):
                body = ("lam", name, body)
            return body
        node = atom()
        while position < len(tokens) and tokens[position] != ")":
            node = ("app", node, atom() if tokens[position] not in ("\\", "λ") else term())
        return node

    def atom():
        """
        A name, numeral, macro or bracketed term.

        Inputs:
            None.

        Returns:
            tuple: The term.
        """
        nonlocal position
        if position >= len(tokens):
            raise ToolboxError("The term ends too early.")
        token = tokens[position]
        position += 1
        if token == "(":
            node = term()
            if position >= len(tokens) or tokens[position] != ")":
                raise ToolboxError("A '(' is never closed.")
            position += 1
            return node
        if token.isdigit():
            n = int(token)
            if n > 1000:
                raise ToolboxError("Church numerals above 1000 are not supported.")
            body = ("var", "x")
            for _ in range(n):
                body = ("app", ("var", "f"), body)
            return ("lam", "f", ("lam", "x", body))
        if token in macros:
            return _lambda_parse(macros[token], macros)
        if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_']*", token):
            return ("var", token)
        raise ToolboxError(f"Unexpected '{token}' in the term.")

    node = term()
    if position != len(tokens):
        raise ToolboxError(f"Unexpected '{tokens[position]}'.")
    return node


LAMBDA_MACROS = {"I": "\\x. x", "K": "\\x y. x", "S": "\\x y z. x z (y z)", "TRUE": "\\t f. t", "FALSE": "\\t f. f",
                 "AND": "\\p q. p q p", "OR": "\\p q. p p q", "NOT": "\\p. p FALSE TRUE", "SUCC": "\\n f x. f (n f x)",
                 "PLUS": "\\m n f x. m f (n f x)", "MULT": "\\m n f. m (n f)", "POW": "\\b e. e b",
                 "PRED": "\\n f x. n (\\g h. h (g f)) (\\u. x) (\\u. u)", "ISZERO": "\\n. n (\\x. FALSE) TRUE",
                 "OMEGA": "(\\x. x x) (\\x. x x)", "Y": "\\f. (\\x. f (x x)) (\\x. f (x x))"}


def _free_vars(t):
    """
    The free variables of a term.

    Inputs:
        t (tuple): The term.

    Returns:
        set[str]: The free variables.
    """
    if t[0] == "var":
        return {t[1]}
    if t[0] == "lam":
        return _free_vars(t[2]) - {t[1]}
    return _free_vars(t[1]) | _free_vars(t[2])


def _substitute(t, name, value, counter):
    """
    Capture-avoiding substitution t[name := value].

    Inputs:
        t (tuple):      The term.
        name (str):     The variable to replace.
        value (tuple):  Its replacement.
        counter (list): A one-item list used to make fresh names.

    Returns:
        tuple: The new term.
    """
    if t[0] == "var":
        return value if t[1] == name else t
    if t[0] == "app":
        return ("app", _substitute(t[1], name, value, counter), _substitute(t[2], name, value, counter))
    bound, body = t[1], t[2]
    if bound == name:
        return t
    if bound in _free_vars(value):                      # rename the binder so it does not capture
        counter[0] += 1
        fresh = f"{bound}{counter[0]}"
        body = _substitute(body, bound, ("var", fresh), counter)
        bound = fresh
    return ("lam", bound, _substitute(body, name, value, counter))


def _reduce_once(t, counter):
    """
    One normal-order (leftmost-outermost) beta reduction.

    Inputs:
        t (tuple):      The term.
        counter (list): For fresh names.

    Returns:
        tuple | None: The reduced term, or None if t is in normal form.
    """
    if t[0] == "app":
        if t[1][0] == "lam":
            return _substitute(t[1][2], t[1][1], t[2], counter)
        left = _reduce_once(t[1], counter)
        if left is not None:
            return ("app", left, t[2])
        right = _reduce_once(t[2], counter)
        return None if right is None else ("app", t[1], right)
    if t[0] == "lam":
        body = _reduce_once(t[2], counter)
        return None if body is None else ("lam", t[1], body)
    return None


def _show_term(t):
    """
    Write a lambda term with the fewest brackets.

    Inputs:
        t (tuple): The term.

    Returns:
        str: For example "\\f. \\x. f (f x)".
    """
    if t[0] == "var":
        return t[1]
    if t[0] == "lam":
        return f"\\{t[1]}. {_show_term(t[2])}"
    left = _show_term(t[1])
    if t[1][0] == "lam":
        left = f"({left})"
    right = _show_term(t[2])
    if t[2][0] != "var":
        right = f"({right})"
    return f"{left} {right}"


def _size(t):
    """
    The number of nodes in a term.

    Inputs:
        t (tuple): The term.

    Returns:
        int: The size.
    """
    if t[0] == "var":
        return 1
    if t[0] == "lam":
        return 1 + _size(t[2])
    return 1 + _size(t[1]) + _size(t[2])


@cs_operation("masters", "Languages and verification", 'lambda_reduce("PLUS 2 3")')
def lambda_reduce(term, max_steps=2000):
    """
    Evaluate an untyped lambda-calculus term by normal-order beta reduction (capture-avoiding substitution),
    step by step, to its normal form - and read the result back as a Church numeral or boolean. Built-in
    definitions: I, K, S, TRUE, FALSE, AND, OR, NOT, SUCC, PLUS, MULT, POW, PRED, ISZERO, Y and OMEGA (which never
    stops); digits are Church numerals.

    Inputs:
        term (str):      For example "MULT 2 3", "AND TRUE FALSE" or "(\\x. x x) (\\y. y)".
        max_steps (int): Stop after this many reductions (1-100,000).

    Returns:
        dict: {"normal form", "steps", "reached normal form", "as number", "as boolean", "trace"}.
    """
    t = _lambda_parse(limited_text(term, "term", 5000), LAMBDA_MACROS)
    limit = integer(max_steps, "max_steps", 1, 100_000)
    counter, trace, steps = [0], [], 0
    finished = False
    while steps < limit:
        if _size(t) > 200_000:
            break
        nxt = _reduce_once(t, counter)
        if nxt is None:
            finished = True
            break
        t = nxt
        steps += 1
        if len(trace) < 30:
            shown = _show_term(t)
            trace.append(shown if len(shown) <= 300 else shown[:297] + "...")

    def church(x):
        """
        Read a term as a Church numeral, if it is one.

        Inputs:
            x (tuple): The term.

        Returns:
            int | None: The number.
        """
        if x[0] != "lam" or x[2][0] != "lam":
            return None
        f, v, body, n = x[1], x[2][1], x[2][2], 0
        while body[0] == "app" and body[1] == ("var", f):
            body, n = body[2], n + 1
        return n if body == ("var", v) and f != v else None

    boolean = None
    if t[0] == "lam" and t[2][0] == "lam" and t[2][2][0] == "var" and t[1] != t[2][1]:
        boolean = True if t[2][2][1] == t[1] else (False if t[2][2][1] == t[2][1] else None)
    shown = _show_term(t)
    return {"normal form": shown if len(shown) <= 2000 else shown[:1997] + "...", "steps": steps,
            "reached normal form": finished, "as number": church(t) if finished else None,
            "as boolean": boolean if finished else None, "trace": trace,
            "note": None if finished else f"no normal form within {limit} steps (it may loop forever, like OMEGA)"}


# ---------------------------------------------------------------------------- security and privacy

@cs_operation("masters", "Security", 'laplace_mechanism(1200, sensitivity=1, epsilon=0.5, seed=1)')
def laplace_mechanism(true_value, sensitivity, epsilon, queries=1, seed=None):
    """
    Differential privacy with the Laplace mechanism: add noise drawn from Laplace(0, Δ/ε) to a query's answer, so
    the result hardly changes whether or not any one person's data is included. Smaller ε means more privacy
    and more noise; answering k queries spends k × ε of the privacy budget (sequential composition).

    Inputs:
        true_value (float):  The exact answer (e.g. a count).
        sensitivity (float): Δ, how much one person can change it (1 for a count).
        epsilon (float):     The privacy loss per query (e.g. 0.1-1).
        queries (int):       How many such answers are released.
        seed (int | None):   Random seed for the noise.

    Returns:
        dict: {"noisy answer", "noise scale", "expected error", "95% of errors within", "total epsilon"}.
    """
    import random
    value = number(true_value, "true_value")
    delta = positive(sensitivity, "sensitivity")
    eps = positive(epsilon, "epsilon")
    k = integer(queries, "queries", 1, 1_000_000)
    rng = random.Random(seed)
    scale = delta / eps
    u = rng.random() - 0.5
    noise = -scale * math.copysign(1, u) * math.log(1 - 2 * abs(u))
    return tidy({"noisy answer": value + noise, "noise": noise, "noise scale": scale, "expected error": scale,
                 "95% of errors within": scale * math.log(20), "total epsilon": k * eps,
                 "meaning": f"the output's probability changes by at most a factor e^{eps:g} = {math.exp(eps):.3g} "
                            "when one person's data changes"}, 6)


def _next_prime(n):
    """
    The smallest prime at least n (trial division; used only for small fields).

    Inputs:
        n (int): The lower bound.

    Returns:
        int: The prime.
    """
    candidate = max(2, n)
    while any(candidate % d == 0 for d in range(2, int(candidate ** 0.5) + 1)):
        candidate += 1
    return candidate


@cs_operation("masters", "Security", 'shamir_secret_sharing(1234, threshold=3, shares=5, prime=1613, seed=7)')
def shamir_secret_sharing(secret, threshold, shares, prime=None, seed=None, combine=None):
    """
    Shamir's secret sharing: hide a secret as the constant term of a random polynomial of degree k - 1 over a
    prime field and give each person one point; any k shares rebuild it by Lagrange interpolation, while k - 1
    shares reveal nothing at all. Splits a secret, rebuilds it, or combines given shares.

    Inputs:
        secret (int):            The secret (a whole number ≥ 0).
        threshold (int):         k, shares needed to rebuild it (1-50).
        shares (int):            n, shares to make (k to 100).
        prime (int | None):      The field's prime (more than the secret and n; default 2^61 - 1).
        seed (int | None):       Random seed for the polynomial.
        combine (list | None):   Shares [[x, y], ...] to rebuild from instead of splitting.

    Returns:
        dict: {"shares", "rebuilt from the first k", "with fewer than k"} or {"secret"} when combining.
    """
    import random
    p = integer(prime, "prime", 3) if prime is not None else 2 ** 61 - 1
    if prime is not None and _next_prime(p) != p:
        raise ToolboxError(f"{p} is not prime.")

    def lagrange_at_zero(points):
        """
        The value at x = 0 of the polynomial through some points, modulo p.

        Inputs:
            points (list): [(x, y), ...].

        Returns:
            int: f(0).
        """
        total = 0
        for i, (xi, yi) in enumerate(points):
            num = den = 1
            for j, (xj, _) in enumerate(points):
                if i != j:
                    num = num * (-xj) % p
                    den = den * (xi - xj) % p
            total = (total + yi * num * pow(den, -1, p)) % p
        return total

    if combine is not None:
        points = [(integer(s[0], "x", 1), integer(s[1], "y", 0)) for s in combine]
        if len({x for x, _ in points}) != len(points):
            raise ToolboxError("Each share must have a different x.")
        return {"secret": lagrange_at_zero(points), "shares used": len(points), "prime": p}
    value = integer(secret, "secret", 0)
    k = integer(threshold, "threshold", 1, 50)
    n = integer(shares, "shares", k, 100)
    if value >= p or n >= p:
        raise ToolboxError(f"The prime {p} must be larger than the secret and the number of shares.")
    rng = random.Random(seed)
    coefficients = [value] + [rng.randrange(1, p) for _ in range(k - 1)]
    made = [[x, sum(c * pow(x, e, p) for e, c in enumerate(coefficients)) % p] for x in range(1, n + 1)]
    result = {"threshold": k, "prime": p, "shares": made,
              "rebuilt from the first k": lagrange_at_zero([tuple(s) for s in made[:k]]),
              "rebuilt from the last k": lagrange_at_zero([tuple(s) for s in made[-k:]])}
    if k > 1:
        result["with fewer than k"] = ("every possible secret is equally consistent with k - 1 shares, so they "
                                       "reveal nothing")
    return result


@cs_operation("masters", "Security",
              'k_anonymity([{"age": "20-29", "zip": "130**", "disease": "flu"}, {"age": "20-29", "zip": "130**", "disease": "cancer"}, '
              '{"age": "30-39", "zip": "148**", "disease": "flu"}], ["age", "zip"], sensitive="disease")')
def k_anonymity(rows, quasi_identifiers, sensitive=None):
    """
    How anonymous a released table is: k-anonymity (every combination of quasi-identifiers such as age band and
    postcode is shared by at least k people), l-diversity (each such group has at least l different sensitive
    values) and which groups put people at risk of re-identification.

    Inputs:
        rows (list[dict]):              The records.
        quasi_identifiers (list[str]):  Columns an attacker could link to other data.
        sensitive (str | None):         The secret column (for l-diversity).

    Returns:
        dict: {"k", "l", "groups", "risky groups"}.
    """
    if not isinstance(rows, (list, tuple)) or not rows or len(rows) > 100_000 or not all(isinstance(r, dict) for r in rows):
        raise ToolboxError("'rows' must be a list of 1 to 100,000 records (dictionaries).")
    columns = text_list(quasi_identifiers, "quasi_identifiers", 1, 50)
    groups = {}
    for r in rows:
        groups.setdefault(tuple(str(r.get(c)) for c in columns), []).append(r)
    k = min(len(g) for g in groups.values())
    result = {"records": len(rows), "groups": len(groups), "k": k,
              "group sizes": {" | ".join(key): len(g) for key, g in list(groups.items())[:100]},
              "risky groups": [" | ".join(key) for key, g in groups.items() if len(g) < 2][:100]}
    if sensitive is not None:
        column = text(sensitive, "sensitive")
        diversity = {key: len({str(r.get(column)) for r in g}) for key, g in groups.items()}
        result["l"] = min(diversity.values())
        result["homogeneous groups"] = [" | ".join(key) for key, d in diversity.items() if d == 1][:100]
    result["note"] = ("k = 1 means someone is unique and can be re-identified; even with k > 1, a group whose "
                      "sensitive values are all the same leaks them (hence l-diversity)")
    return result


# ---------------------------------------------------------------------------- data

@cs_operation("masters", "Data", 'bloom_filter(["apple", "banana", "cherry"], false_positive_rate=0.01, queries=["apple", "grape"])')
def bloom_filter(items, bits=None, hashes=None, false_positive_rate=None, queries=None):
    """
    A Bloom filter, the space-saving set used by databases and caches: k hash functions set k bits per item;
    a query answers "definitely not in the set" or "probably in it". Sizes it for a target false-positive rate
    (m = -n ln p / (ln 2)², k = (m/n) ln 2) and answers queries.

    Inputs:
        items (list[str]):            Items to add.
        bits (int | None):            m, the number of bits (or give false_positive_rate).
        hashes (int | None):          k, the number of hash functions (default: the best for m and n).
        false_positive_rate (float | None): Target rate, to choose m and k.
        queries (list[str] | None):   Items to look up.

    Returns:
        dict: {"bits", "hashes", "bits set", "false positive rate", "answers"}.
    """
    members = [str(x) for x in text_list(items, "items", 1, 1_000_000)]
    n = len(members)
    if bits is None:
        if false_positive_rate is None:
            false_positive_rate = 0.01
        p = number(false_positive_rate, "false_positive_rate")
        if not 0 < p < 1:
            raise ToolboxError("'false_positive_rate' must be between 0 and 1.")
        m = math.ceil(-n * math.log(p) / math.log(2) ** 2)
    else:
        m = integer(bits, "bits", 1, 100_000_000)
    k = integer(hashes, "hashes", 1, 100) if hashes is not None else max(1, round(m / n * math.log(2)))
    array = bytearray(m)

    def positions(item):
        """
        The k bit positions of an item (double hashing from SHA-256).

        Inputs:
            item (str): The item.

        Returns:
            list[int]: The positions.
        """
        digest = hashlib.sha256(item.encode("utf-8")).digest()
        h1, h2 = int.from_bytes(digest[:8], "big"), int.from_bytes(digest[8:16], "big") | 1
        return [(h1 + i * h2) % m for i in range(k)]

    for item in members:
        for position in positions(item):
            array[position] = 1
    result = {"items": n, "bits": m, "hashes": k, "bits set": sum(array), "bytes": math.ceil(m / 8),
              "bits per item": m / n, "false positive rate": (1 - math.exp(-k * n / m)) ** k}
    if queries is not None:
        result["answers"] = {str(q): ("probably in the set" if all(array[i] for i in positions(str(q))) else
                                      "definitely not in the set") for q in text_list(queries, "queries", 1, 10_000)}
    return tidy(result, 6)


@cs_operation("masters", "Data", 'pagerank([["A", "B"], ["A", "C"], ["B", "C"], ["C", "A"]])')
def pagerank(edges, damping=0.85, iterations=100, tolerance=1e-10):
    """
    PageRank, Google's original ranking: a page is important if important pages link to it. Computed by power
    iteration of the random-surfer model - follow a link with probability d, jump anywhere with 1 - d; pages
    with no links spread their rank evenly.

    Inputs:
        edges (list): Directed links [[from, to], ...].
        damping (float): d (default 0.85).
        iterations (int): Most iterations (1-10,000).
        tolerance (float): Stop when ranks change less than this.

    Returns:
        dict: {"ranks" (highest first), "iterations"}.
    """
    if not isinstance(edges, (list, tuple)) or not edges or len(edges) > 200_000:
        raise ToolboxError("'edges' must be a list of 1 to 200,000 links [from, to].")
    links = {}
    for item in edges:
        if not isinstance(item, (list, tuple)) or len(item) != 2:
            raise ToolboxError("Each link must be [from, to].")
        u, v = str(item[0]), str(item[1])
        links.setdefault(u, set()).add(v)
        links.setdefault(v, set())
    d = number(damping, "damping")
    if not 0 <= d < 1:
        raise ToolboxError("'damping' must be at least 0 and less than 1.")
    limit = integer(iterations, "iterations", 1, 10_000)
    tol = positive(tolerance, "tolerance")
    nodes = sorted(links)
    n = len(nodes)
    rank = {v: 1 / n for v in nodes}
    used = 0
    for used in range(1, limit + 1):
        dangling = sum(rank[v] for v in nodes if not links[v])
        new = {v: (1 - d) / n + d * dangling / n for v in nodes}
        for u in nodes:
            if links[u]:
                share = d * rank[u] / len(links[u])
                for v in links[u]:
                    new[v] += share
        change = sum(abs(new[v] - rank[v]) for v in nodes)
        rank = new
        if change < tol:
            break
    ordered = sorted(rank.items(), key=lambda item: (-item[1], item[0]))
    return tidy({"ranks": dict(ordered[:1000]), "iterations": used, "pages": n}, 6)


@cs_operation("masters", "Data",
              'recommend_items({"ann": {"A": 5, "B": 3, "C": 4}, "bob": {"A": 4, "B": 3, "C": 5, "D": 4}, '
              '"cat": {"A": 1, "B": 5, "D": 2}}, "ann")')
def recommend_items(ratings, user, neighbours=2, top=3):
    """
    User-based collaborative filtering, the classic recommender: find the users whose ratings correlate most with
    yours (Pearson correlation on the items you both rated), then predict your rating of items you have not
    rated from theirs, weighted by similarity and corrected for each user's average.

    Inputs:
        ratings (dict): User -> {item: rating}.
        user (str):     Whom to recommend for.
        neighbours (int): How many similar users to use.
        top (int):      How many recommendations.

    Returns:
        dict: {"similar users", "recommendations": [{"item", "predicted rating"}]}.
    """
    if not isinstance(ratings, dict) or len(ratings) < 2 or len(ratings) > 10_000:
        raise ToolboxError("'ratings' must map 2 to 10,000 users to their ratings.")
    table = {str(u): {str(i): number(r, "rating") for i, r in items.items()} for u, items in ratings.items()
             if isinstance(items, dict)}
    me = text(user, "user")
    if me not in table:
        raise ToolboxError(f"No ratings for {me!r}.")
    mean = {u: sum(r.values()) / len(r) for u, r in table.items() if r}

    def pearson(a, b):
        """
        The Pearson correlation of two users over the items both rated.

        Inputs:
            a, b (str): Users.

        Returns:
            float: Between -1 and 1 (0 when it cannot be measured).
        """
        common = set(table[a]) & set(table[b])
        if len(common) < 2:
            return 0.0
        ma = sum(table[a][i] for i in common) / len(common)
        mb = sum(table[b][i] for i in common) / len(common)
        num = sum((table[a][i] - ma) * (table[b][i] - mb) for i in common)
        den = math.sqrt(sum((table[a][i] - ma) ** 2 for i in common) * sum((table[b][i] - mb) ** 2 for i in common))
        return num / den if den else 0.0

    similar = sorted(((pearson(me, u), u) for u in table if u != me), reverse=True)
    chosen = [(s, u) for s, u in similar[:integer(neighbours, "neighbours", 1, 1000)] if s > 0]
    unseen = sorted({i for u in table for i in table[u]} - set(table[me]))
    predictions = []
    for item in unseen:
        votes = [(s, table[u][item] - mean[u]) for s, u in chosen if item in table[u]]
        weight = sum(abs(s) for s, _ in votes)
        if weight:
            predictions.append((mean[me] + sum(s * dev for s, dev in votes) / weight, item))
    predictions.sort(reverse=True)
    return tidy({"user": me, "similar users": [{"user": u, "similarity": s} for s, u in similar[:10]],
                 "recommendations": [{"item": i, "predicted rating": p} for p, i in predictions[:integer(top, "top", 1, 1000)]]}, 6)


# ---------------------------------------------------------------------------- interaction and graphics

@cs_operation("masters", "Interaction and graphics", 'ray_trace_sphere([0, 0, 0], [0, 0, -1], [0, 0, -5], 1, light=[5, 5, 0])')
def ray_trace_sphere(origin, direction, center, radius, light=None):
    """
    The heart of a ray tracer: where a ray hits a sphere (solving |o + t d - c|² = r²), the surface normal there,
    the reflected ray, and the diffuse (Lambertian) brightness max(0, n · l) from a point light.

    Inputs:
        origin (list[float]):    The ray's start [x, y, z].
        direction (list[float]): Its direction (need not be unit length).
        center (list[float]):    The sphere's centre.
        radius (float):          Its radius.
        light (list[float] | None): A point light's position.

    Returns:
        dict: {"hit", "distance", "point", "normal", "reflected direction", "brightness"}.
    """
    o, c = number_list(origin, "origin", 3, 3), number_list(center, "center", 3, 3)
    d = number_list(direction, "direction", 3, 3)
    length = math.sqrt(sum(v * v for v in d))
    if length == 0:
        raise ToolboxError("The direction must not be zero.")
    d = [v / length for v in d]
    r = positive(radius, "radius")
    oc = [a - b for a, b in zip(o, c)]
    b = 2 * sum(x * y for x, y in zip(oc, d))
    cc = sum(x * x for x in oc) - r * r
    disc = b * b - 4 * cc
    if disc < 0:
        return {"hit": False, "reason": "the ray misses the sphere"}
    roots = sorted(((-b - math.sqrt(disc)) / 2, (-b + math.sqrt(disc)) / 2))
    t = next((x for x in roots if x > 1e-9), None)
    if t is None:
        return {"hit": False, "reason": "the sphere is behind the ray"}
    point = [a + t * v for a, v in zip(o, d)]
    normal = [(p - q) / r for p, q in zip(point, c)]
    if cc < 0:
        normal = [-v for v in normal]                   # the ray starts inside: the normal faces inwards
    dot = sum(x * y for x, y in zip(d, normal))
    reflected = [x - 2 * dot * n for x, n in zip(d, normal)]
    result = {"hit": True, "distance": t, "point": point, "normal": normal, "reflected direction": reflected,
              "inside": cc < 0}
    if light is not None:
        to_light = [a - b for a, b in zip(number_list(light, "light", 3, 3), point)]
        dist = math.sqrt(sum(v * v for v in to_light)) or 1
        result["brightness"] = max(0.0, sum(n * v / dist for n, v in zip(normal, to_light)))
    return tidy(result, 6)


@cs_operation("masters", "Interaction and graphics", 'fitts_law(300, 30)')
def fitts_law(distance, width, a=0.1, b=0.15):
    """
    Fitts's law for pointing at a target (mouse, touch, eye gaze): the index of difficulty ID = log₂(D/W + 1)
    bits (Shannon formulation) and the movement time MT = a + b × ID - why big, close buttons are faster and why
    screen edges are easy targets.

    Inputs:
        distance (float): D, distance to the target's centre.
        width (float):    W, the target's size along the movement.
        a (float):        Device constant in seconds (measured by experiment; default 0.1).
        b (float):        Seconds per bit (default 0.15).

    Returns:
        dict: {"index of difficulty (bits)", "movement time (s)", "throughput (bits/s)"}.
    """
    d = positive(distance, "distance")
    w = positive(width, "width")
    index = math.log2(d / w + 1)
    time = number(a, "a") + positive(b, "b") * index
    return tidy({"index of difficulty (bits)": index, "movement time (s)": time,
                 "throughput (bits/s)": index / time if time > 0 else None,
                 "twice as wide": number(a, "a") + b * math.log2(d / (2 * w) + 1)}, 6)


@cs_operation("masters", "Interaction and graphics", 'sus_score([4, 2, 5, 1, 4, 2, 5, 1, 4, 2])')
def sus_score(answers):
    """
    The System Usability Scale score from a participant's ten answers (1 = strongly disagree to 5 = strongly
    agree): odd items score answer - 1, even (negatively worded) items 5 - answer, total × 2.5 gives 0-100;
    68 is average, and the score is graded on the Sauro-Lewis curve.

    Inputs:
        answers (list[int]): Ten answers, 1-5, in questionnaire order (or a list of such lists for several people).

    Returns:
        dict: {"score", "grade", "compared with average"} (and "scores" for several participants).
    """
    sets = answers if answers and isinstance(answers[0], (list, tuple)) else [answers]
    scores = []
    for one in sets:
        values = int_list(one, "answers", 10, 10, 1, 5)
        scores.append(2.5 * sum((v - 1) if i % 2 == 0 else (5 - v) for i, v in enumerate(values)))
    score = sum(scores) / len(scores)
    grade = ("A+" if score >= 84.1 else "A" if score >= 80.8 else "A-" if score >= 78.9 else "B+" if score >= 77.2
             else "B" if score >= 74.1 else "B-" if score >= 72.6 else "C+" if score >= 71.1 else "C" if score >= 65
             else "C-" if score >= 62.7 else "D" if score >= 51.7 else "F")
    result = {"score": score, "grade": grade, "compared with average": "above average (68)" if score > 68 else
              "below average (68)" if score < 68 else "average"}
    if len(scores) > 1:
        result["scores"] = scores
    return tidy(result, 6)


# ---------------------------------------------------------------------------- applied

@cs_operation("masters", "Applied", 'two_link_arm(1.0, 0.8, target=[1.2, 0.6])')
def two_link_arm(length1, length2, angles=None, target=None):
    """
    Kinematics of a two-link robot arm in the plane: forward kinematics (where the hand is for given joint
    angles) and inverse kinematics (the joint angles that put the hand at a target - an elbow-up and an
    elbow-down solution - or that it is out of reach).

    Inputs:
        length1, length2 (float): The two link lengths.
        angles (list[float] | None): Joint angles [θ1, θ2] in degrees (θ2 relative to the first link).
        target (list[float] | None): A hand position [x, y] to reach.

    Returns:
        dict: {"hand", "elbow"} for forward; {"reachable", "solutions"} for inverse.
    """
    l1, l2 = positive(length1, "length1"), positive(length2, "length2")
    result = {"reach": [abs(l1 - l2), l1 + l2]}
    if angles is not None:
        t1, t2 = (math.radians(a) for a in number_list(angles, "angles", 2, 2))
        elbow = [l1 * math.cos(t1), l1 * math.sin(t1)]
        hand = [elbow[0] + l2 * math.cos(t1 + t2), elbow[1] + l2 * math.sin(t1 + t2)]
        result.update({"elbow": elbow, "hand": hand})
    if target is not None:
        x, y = number_list(target, "target", 2, 2)
        r2 = x * x + y * y
        c2 = (r2 - l1 * l1 - l2 * l2) / (2 * l1 * l2)
        if abs(c2) > 1 + 1e-12:
            result.update({"reachable": False, "distance": math.sqrt(r2)})
        else:
            c2 = max(-1.0, min(1.0, c2))
            solutions = []
            for sign, name in ((1, "elbow down"), (-1, "elbow up")):
                t2 = sign * math.acos(c2)
                t1 = math.atan2(y, x) - math.atan2(l2 * math.sin(t2), l1 + l2 * math.cos(t2))
                solutions.append({"name": name, "angles (degrees)": [math.degrees(t1), math.degrees(t2)]})
            result.update({"reachable": True, "solutions": solutions})
    if angles is None and target is None:
        raise ToolboxError("Give joint angles (forward kinematics) or a target (inverse kinematics).")
    return tidy(result, 6)


@cs_operation("masters", "Applied", 'sequence_alignment("GATTACA", "GCATGCU")')
def sequence_alignment(first, second, match=1, mismatch=-1, gap=-1, local=False):
    """
    Align two DNA or protein sequences by dynamic programming: globally with Needleman-Wunsch (end to end) or
    locally with Smith-Waterman (the best-matching region), with match, mismatch and gap scores - the basis of
    BLAST-style sequence search in computational biology.

    Inputs:
        first, second (str): The sequences (up to 2000 letters each).
        match (float):       Score for equal letters.
        mismatch (float):    Score for different letters.
        gap (float):         Score for a gap (usually negative).
        local (bool):        Smith-Waterman instead of Needleman-Wunsch.

    Returns:
        dict: {"score", "alignment" (three lines), "identity (%)"}.
    """
    a, b = text(first, "first").upper(), text(second, "second").upper()
    if len(a) > 2000 or len(b) > 2000:
        raise ToolboxError("Sequences can be at most 2000 letters.")
    mt, mm, gp = number(match, "match"), number(mismatch, "mismatch"), number(gap, "gap")
    n, m = len(a), len(b)
    score = [[0.0] * (m + 1) for _ in range(n + 1)]
    if not local:
        for i in range(1, n + 1):
            score[i][0] = i * gp
        for j in range(1, m + 1):
            score[0][j] = j * gp
    best, best_at = 0.0, (0, 0)
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            value = max(score[i - 1][j - 1] + (mt if a[i - 1] == b[j - 1] else mm), score[i - 1][j] + gp,
                        score[i][j - 1] + gp)
            if local:
                value = max(0.0, value)
                if value > best:
                    best, best_at = value, (i, j)
            score[i][j] = value
    i, j = best_at if local else (n, m)
    top, mid, bottom = [], [], []
    while i > 0 or j > 0:
        if local and score[i][j] == 0:
            break
        if i > 0 and j > 0 and score[i][j] == score[i - 1][j - 1] + (mt if a[i - 1] == b[j - 1] else mm):
            top.append(a[i - 1]), bottom.append(b[j - 1]), mid.append("|" if a[i - 1] == b[j - 1] else ".")
            i, j = i - 1, j - 1
        elif i > 0 and score[i][j] == score[i - 1][j] + gp:
            top.append(a[i - 1]), bottom.append("-"), mid.append(" ")
            i -= 1
        else:
            top.append("-"), bottom.append(b[j - 1]), mid.append(" ")
            j -= 1
    aligned = ["".join(reversed(x)) for x in (top, mid, bottom)]
    identity = aligned[1].count("|") / len(aligned[1]) * 100 if aligned[1] else 0.0
    return tidy({"method": "Smith-Waterman (local)" if local else "Needleman-Wunsch (global)",
                 "score": best if local else score[n][m], "alignment": aligned, "identity (%)": identity}, 6)
