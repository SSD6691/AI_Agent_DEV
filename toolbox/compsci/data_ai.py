"""
toolbox/compsci/data_ai.py

Databases, data and artificial intelligence (the study roadmap's high-school and university stages). Each group
name below is a roadmap group of the calculator's stage:

High school
    Databases:     sql_query (run a SELECT on small tables in a private, read-only, in-memory SQLite database)
    Data and AI:   knn_classify (k nearest neighbours), perceptron_train (the first neural network: learns AND,
                   cannot learn XOR)
University
    Databases:     functional_dependencies (attribute closure, candidate keys, minimal cover, 2NF/3NF/BCNF and a
                   3NF decomposition)
    AI:            a_star_search (on a grid, against Dijkstra), minimax (game trees with alpha-beta pruning),
                   information_gain (entropy and ID3's choice of split)
    Data:          tf_idf_search (ranking documents for a query by TF-IDF and cosine similarity)

The maths library already has linear and logistic regression, k-means and classification metrics.
"""

import heapq
import itertools
import math
import re
import sqlite3
from collections import Counter

from ..errors import ToolboxError
from ._base import cs_operation, integer, limited_text, number, number_list, pick, positive, text, text_list, tidy

# ---------------------------------------------------------------------------- SQL

IDENTIFIER = re.compile(r"[A-Za-z_][A-Za-z0-9_]{0,63}")
ALLOWED_ACTIONS = {sqlite3.SQLITE_SELECT, sqlite3.SQLITE_READ, sqlite3.SQLITE_FUNCTION,
                   getattr(sqlite3, "SQLITE_RECURSIVE", 33)}
BLOCKED_FUNCTIONS = {"load_extension", "randomblob", "zeroblob", "readfile", "writefile", "edit", "fts3_tokenizer"}


@cs_operation("high", "Databases",
              'sql_query("SELECT name, mark FROM pupils WHERE mark >= 60 ORDER BY mark DESC", '
              '{"pupils": [{"name": "Asha", "mark": 72}, {"name": "Ben", "mark": 55}, {"name": "Chen", "mark": 64}]})')
def sql_query(query, tables):
    """
    Run an SQL SELECT query on tables you give, in a private in-memory SQLite database that is thrown away
    afterwards. Only reading is allowed - no INSERT, UPDATE, DELETE, CREATE, PRAGMA or ATTACH - and the query is
    stopped if it runs too long, so it is a safe place to practise SELECT, WHERE, JOIN, GROUP BY, HAVING,
    ORDER BY, subqueries and common table expressions.

    Inputs:
        query (str):   One SELECT (or WITH ... SELECT) statement.
        tables (dict): Table name -> list of rows as dicts ({"name": "Asha", "mark": 72}) or
                       {"columns": [...], "rows": [[...], ...]}.

    Returns:
        dict: {"columns", "rows" (up to 500), "row count", "truncated"}.
    """
    sql = limited_text(query, "query", 10_000)
    if not re.match(r"\s*(SELECT|WITH|VALUES)\b", sql, re.I):
        raise ToolboxError("Only SELECT queries (also WITH ... SELECT) can be run here.")
    if not isinstance(tables, dict) or not tables or len(tables) > 20:
        raise ToolboxError("'tables' must be a dictionary of 1 to 20 tables.")
    connection = sqlite3.connect(":memory:")
    try:
        if hasattr(connection, "setlimit"):
            connection.setlimit(sqlite3.SQLITE_LIMIT_LENGTH, 1_000_000)
            connection.setlimit(sqlite3.SQLITE_LIMIT_ATTACHED, 0)
        total_rows = 0
        for name, table in tables.items():
            if not IDENTIFIER.fullmatch(str(name)):
                raise ToolboxError(f"Table name {name!r} must be a simple name (letters, digits, _).")
            if isinstance(table, dict):
                columns = [str(c) for c in table.get("columns", [])]
                rows = [list(r) for r in table.get("rows", [])]
            elif isinstance(table, (list, tuple)):
                columns = []
                for row in table:
                    if not isinstance(row, dict):
                        raise ToolboxError(f"Rows of {name} must be dictionaries, or give columns and rows.")
                    columns += [c for c in row if c not in columns]
                rows = [[row.get(c) for c in columns] for row in table]
            else:
                raise ToolboxError(f"Table {name} must be a list of rows.")
            if not columns:
                raise ToolboxError(f"Table {name} has no columns.")
            for c in columns:
                if not IDENTIFIER.fullmatch(c):
                    raise ToolboxError(f"Column name {c!r} in {name} must be a simple name.")
            total_rows += len(rows)
            if total_rows > 50_000:
                raise ToolboxError("The tables have too many rows (50,000 at most in all).")
            for row in rows:
                if len(row) != len(columns):
                    raise ToolboxError(f"A row of {name} has {len(row)} values for {len(columns)} columns.")
                for value in row:
                    if value is not None and not isinstance(value, (int, float, str)) or isinstance(value, bool):
                        raise ToolboxError(f"Values must be numbers, text or None (got {value!r} in {name}).")
            connection.execute(f'CREATE TABLE "{name}" ({", ".join(chr(34) + c + chr(34) for c in columns)})')
            connection.executemany(f'INSERT INTO "{name}" VALUES ({", ".join("?" * len(columns))})', rows)

        def authorise(action, first, second, database, trigger):
            """
            SQLite's authoriser: allow only reading and plain functions.

            Inputs:
                action (int): What the statement wants to do.
                first, second, database, trigger: Details SQLite passes (the function name for functions).

            Returns:
                int: SQLITE_OK or SQLITE_DENY.
            """
            if action not in ALLOWED_ACTIONS:
                return sqlite3.SQLITE_DENY
            if action == sqlite3.SQLITE_FUNCTION and str(second).lower() in BLOCKED_FUNCTIONS:
                return sqlite3.SQLITE_DENY
            return sqlite3.SQLITE_OK

        steps = {"count": 0}

        def progress():
            """
            Called every 1000 SQLite instructions: stop a query that runs too long.

            Inputs:
                None.

            Returns:
                int: Non-zero to stop the query.
            """
            steps["count"] += 1
            return steps["count"] > 20_000                # about 20 million instructions

        connection.set_authorizer(authorise)
        connection.set_progress_handler(progress, 1000)
        try:
            cursor = connection.execute(sql)
            rows = cursor.fetchmany(501)
        except sqlite3.DatabaseError as error:
            message = str(error)
            if "interrupted" in message:
                message = "the query ran too long and was stopped"
            elif "not authorized" in message:
                message = "only reading (SELECT) is allowed"
            raise ToolboxError(f"SQL error: {message}")
        except sqlite3.Warning as error:
            raise ToolboxError(f"SQL error: {error} (run one statement at a time)")
        columns = [d[0] for d in cursor.description or []]
    finally:
        connection.close()
    return {"columns": columns, "rows": [list(r) for r in rows[:500]], "row count": min(len(rows), 500),
            "truncated": len(rows) > 500}


# ---------------------------------------------------------------------------- functional dependencies

def _attribute_set(value, universe=None):
    """
    Read a set of attributes: "AB", "A,B", "A B", "emp_id, name" or a list.

    Inputs:
        value (str | list): The attributes.
        universe (list | None): Known attributes (single letters are split only when every attribute is one letter).

    Returns:
        frozenset[str]: The attributes.
    """
    if isinstance(value, (list, tuple)):
        return frozenset(text(v, "attribute") for v in value)
    raw = text(value, "attributes")
    if re.search(r"[,\s]", raw):
        return frozenset(a for a in re.split(r"[,\s]+", raw) if a)
    if universe is None or all(len(u) == 1 for u in universe):
        return frozenset(raw)
    return frozenset([raw])


def _closure(attrs, fds):
    """
    The closure X⁺ of a set of attributes under functional dependencies.

    Inputs:
        attrs (frozenset): X.
        fds (list):        (left, right) pairs of frozensets.

    Returns:
        frozenset: X⁺.
    """
    result = set(attrs)
    changed = True
    while changed:
        changed = False
        for left, right in fds:
            if left <= result and not right <= result:
                result |= right
                changed = True
    return frozenset(result)


@cs_operation("university", "Databases", 'functional_dependencies("ABCDE", ["A -> B", "B -> C", "CD -> E"])')
def functional_dependencies(attributes, dependencies, closure_of=None):
    """
    Database normalisation from functional dependencies: attribute closures, every candidate key, the prime
    attributes, a minimal (canonical) cover, the highest normal form the relation is in (1NF, 2NF, 3NF or BCNF)
    with the dependencies that break the next one, and a lossless, dependency-preserving 3NF decomposition.

    Inputs:
        attributes (str | list):  The relation's attributes: "ABCDE" (one letter each) or ["emp_id", "name", ...].
        dependencies (list[str]): For example ["A -> B", "B C -> D"] or ["emp_id -> name, dept"].
        closure_of (str | list | None): Attributes whose closure to show.

    Returns:
        dict: {"candidate keys", "prime attributes", "minimal cover", "normal form", "violations",
        "3NF decomposition", "closure"}.
    """
    universe = sorted(_attribute_set(attributes))     # "ABCDE" -> one letter each; "id, name" or a list -> names
    if not universe or len(universe) > 20:
        raise ToolboxError("Give between 1 and 20 attributes.")
    full = frozenset(universe)
    fds = []
    for raw in text_list(dependencies, "dependencies", 1, 200):
        if "->" not in raw and "→" not in raw:
            raise ToolboxError(f"Write each dependency as 'X -> Y', got {raw!r}.")
        left, right = re.split(r"->|→", raw, maxsplit=1)
        lhs, rhs = _attribute_set(left.strip(), universe), _attribute_set(right.strip(), universe)
        unknown = (lhs | rhs) - full
        if unknown:
            raise ToolboxError(f"{raw!r} uses attributes not in the relation: {', '.join(sorted(unknown))}.")
        fds.append((lhs, rhs))
    show = lambda s: "".join(sorted(s)) if all(len(a) == 1 for a in universe) else ", ".join(sorted(s))
    # candidate keys: attributes never on a right side must be in every key
    on_right = frozenset().union(*(r - l for l, r in fds))
    core = full - on_right
    keys = []
    others = sorted(full - core)
    for size in range(0, len(others) + 1):
        for extra in itertools.combinations(others, size):
            candidate = core | frozenset(extra)
            if any(k <= candidate for k in keys):
                continue
            if _closure(candidate, fds) == full:
                keys.append(candidate)
        if len(keys) > 50:
            break
    prime = frozenset().union(*keys) if keys else frozenset()
    # minimal cover: single attributes on the right, no extraneous left attributes, no redundant dependencies
    cover = [(l, frozenset([a])) for l, r in fds for a in sorted(r - l)]
    reduced = []
    for left, right in cover:
        current = set(left)
        for a in sorted(left):
            if len(current) > 1 and right <= _closure(frozenset(current - {a}), cover):
                current.discard(a)
        reduced.append((frozenset(current), right))
    reduced = list(dict.fromkeys(reduced))
    minimal = list(reduced)
    for fd in list(reduced):
        rest = [g for g in minimal if g != fd]
        if fd[1] <= _closure(fd[0], rest):
            minimal = rest
    is_superkey = lambda x: _closure(x, fds) == full
    violations = {"2NF": [], "3NF": [], "BCNF": []}
    for left, right in minimal:
        a = next(iter(right))
        if not is_superkey(left):
            violations["BCNF"].append(f"{show(left)} -> {a}: {show(left)} is not a superkey")
            if a not in prime:
                violations["3NF"].append(f"{show(left)} -> {a}: {a} is not prime and {show(left)} is not a superkey")
                if any(left < k for k in keys):
                    violations["2NF"].append(f"{show(left)} -> {a}: {a} depends on part of a key")
    form = "BCNF" if not violations["BCNF"] else "3NF" if not violations["3NF"] else "2NF" if not violations["2NF"] \
        else "1NF"
    # 3NF synthesis: one relation per left side of the minimal cover, plus a key if none contains one
    groups = {}
    for left, right in minimal:
        groups.setdefault(left, set(left)).update(right)
    schemas = [frozenset(s) for s in groups.values()]
    schemas = [s for s in schemas if not any(s < t for t in schemas)]
    if keys and not any(k <= s for k in keys for s in schemas):
        schemas.append(keys[0])
    result = {"attributes": show(full), "candidate keys": [show(k) for k in keys],
              "prime attributes": show(prime), "minimal cover": [f"{show(l)} -> {show(r)}" for l, r in minimal],
              "normal form": form,
              "violations": {k: v for k, v in violations.items() if v},
              "3NF decomposition": [show(s) for s in schemas] if form not in ("3NF", "BCNF") else "already in 3NF"}
    if closure_of is not None:
        x = _attribute_set(closure_of, universe)
        result["closure"] = {"of": show(x), "is": show(_closure(x, fds)), "superkey": is_superkey(x)}
    return result


# ---------------------------------------------------------------------------- basic machine learning

@cs_operation("high", "Data and AI", 'knn_classify([[1, 1], [2, 1], [4, 4], [5, 5]], ["red", "red", "blue", "blue"], [3, 3.5], k=3)')
def knn_classify(points, labels, query, k=3, metric="euclidean"):
    """
    Classify a new point by its k nearest neighbours: measure the distance to every known example, take the k
    closest and let them vote. The simplest machine-learning method - no training, just remembering.

    Inputs:
        points (list[list[float]]): Known examples, each a list of features.
        labels (list):              Their classes.
        query (list[float]):        The new point.
        k (int):                    How many neighbours vote (odd numbers avoid ties for two classes).
        metric (str):               euclidean or manhattan.

    Returns:
        dict: {"prediction", "votes", "neighbours": [{"point", "label", "distance"}]}.
    """
    if not isinstance(points, (list, tuple)) or not points or len(points) > 100_000:
        raise ToolboxError("'points' must be a list of 1 to 100,000 examples.")
    if not isinstance(labels, (list, tuple)) or len(labels) != len(points):
        raise ToolboxError("Give exactly one label per point.")
    target = number_list(query, "query", 1, 1000)
    rows = [number_list(p, f"points[{i}]", len(target), len(target)) for i, p in enumerate(points)]
    neighbours = integer(k, "k", 1, len(rows))
    kind = pick(["euclidean", "manhattan"], metric, "metric")
    distance = (lambda p: math.dist(p, target)) if kind == "euclidean" else \
        (lambda p: sum(abs(a - b) for a, b in zip(p, target)))
    nearest = sorted(((distance(p), i) for i, p in enumerate(rows)))[:neighbours]
    votes = Counter(str(labels[i]) for _, i in nearest)
    top = max(votes.values())
    winners = [label for label, v in votes.items() if v == top]
    prediction = winners[0] if len(winners) == 1 else next(str(labels[i]) for _, i in nearest if str(labels[i]) in winners)
    return tidy({"prediction": prediction, "votes": dict(votes), "tie broken by nearest": len(winners) > 1,
                 "neighbours": [{"point": rows[i], "label": labels[i], "distance": d} for d, i in nearest]}, 6)


@cs_operation("high", "Data and AI", 'perceptron_train([[0, 0], [0, 1], [1, 0], [1, 1]], [0, 0, 0, 1])')
def perceptron_train(inputs, targets, learning_rate=0.1, epochs=100):
    """
    Train a perceptron - one artificial neuron with a step activation - by Rosenblatt's rule: after each wrong
    answer, nudge the weights towards the right one. It learns any linearly separable rule (AND, OR) and never
    learns XOR, which is why neural networks need hidden layers.

    Inputs:
        inputs (list[list[float]]): Training examples.
        targets (list[int]):        The right outputs, 0 or 1.
        learning_rate (float):      Size of each correction.
        epochs (int):               Passes over the data at most (1-10,000).

    Returns:
        dict: {"weights", "bias", "converged", "epochs used", "errors per epoch", "predictions"}.
    """
    if not isinstance(inputs, (list, tuple)) or not inputs or len(inputs) > 10_000:
        raise ToolboxError("'inputs' must be a list of 1 to 10,000 examples.")
    width = len(inputs[0]) if isinstance(inputs[0], (list, tuple)) else 0
    rows = [number_list(x, f"inputs[{i}]", width, width) for i, x in enumerate(inputs)]
    goals = [integer(t, "target", 0, 1) for t in targets] if isinstance(targets, (list, tuple)) else None
    if goals is None or len(goals) != len(rows):
        raise ToolboxError("Give one target (0 or 1) per example.")
    rate = positive(learning_rate, "learning_rate")
    limit = integer(epochs, "epochs", 1, 10_000)
    weights, bias, history = [0.0] * width, 0.0, []
    predict = lambda x: 1 if sum(w * v for w, v in zip(weights, x)) + bias > 0 else 0
    converged = False
    for _ in range(limit):
        errors = 0
        for x, goal in zip(rows, goals):
            error = goal - predict(x)
            if error:
                errors += 1
                weights = [w + rate * error * v for w, v in zip(weights, x)]
                bias += rate * error
        history.append(errors)
        if errors == 0:
            converged = True
            break
    return tidy({"weights": weights, "bias": bias, "converged": converged, "epochs used": len(history),
                 "errors per epoch": history[:100], "predictions": [predict(x) for x in rows],
                 "note": None if converged else "did not converge: the classes may not be linearly separable "
                                                "(like XOR) - a single perceptron cannot learn that"}, 6)


# ---------------------------------------------------------------------------- search and games

@cs_operation("university", "AI", 'a_star_search(["S..#....", ".#.#.##.", ".#...#..", "...#.#G."])')
def a_star_search(grid, start=None, goal=None, diagonal=False):
    """
    Find the shortest path across a grid map with A* search, which expands the most promising squares first using
    a heuristic (Manhattan distance, or octile distance with diagonal moves) - and compare how many squares it
    explores with Dijkstra's algorithm (A* with no heuristic). Digits 1-9 make squares cost more to enter.

    Inputs:
        grid (list[str]): Rows of the map: "." free, "#" wall, "1"-"9" a costlier square, "S" start, "G" goal.
        start (list[int] | None): [row, column] if the map has no S.
        goal (list[int] | None):  [row, column] if the map has no G.
        diagonal (bool):          Allow diagonal moves (cost √2, no corner cutting).

    Returns:
        dict: {"found", "cost", "path", "expanded (A*)", "expanded (Dijkstra)", "drawing"}.
    """
    from ._base import text_list as _rows
    rows = [r for r in _rows(grid, "grid", 1, 500)]
    width = max(len(r) for r in rows)
    if width > 500:
        raise ToolboxError("The grid can be at most 500 squares wide.")
    cells = [r.ljust(width, "#") for r in rows]
    find = lambda ch: next(([i, row.index(ch)] for i, row in enumerate(cells) if ch in row), None)
    s = list(start) if start is not None else find("S")
    g = list(goal) if goal is not None else find("G")
    if s is None or g is None:
        raise ToolboxError("Mark the start with S and the goal with G, or give start and goal.")
    s, g = tuple(integer(v, "start") for v in s), tuple(integer(v, "goal") for v in g)
    for name, (r, c) in (("start", s), ("goal", g)):
        if not (0 <= r < len(cells) and 0 <= c < width) or cells[r][c] == "#":
            raise ToolboxError(f"The {name} {list((r, c))} is outside the map or in a wall.")
    moves = [(0, 1, 1), (1, 0, 1), (0, -1, 1), (-1, 0, 1)]
    if diagonal:
        moves += [(1, 1, math.sqrt(2)), (1, -1, math.sqrt(2)), (-1, 1, math.sqrt(2)), (-1, -1, math.sqrt(2))]

    def cost_to_enter(r, c):
        """
        The cost of stepping onto a square.

        Inputs:
            r, c (int): The square.

        Returns:
            float: 1 for a free square, the digit for 1-9.
        """
        ch = cells[r][c]
        return int(ch) if ch.isdigit() and ch != "0" else 1

    def heuristic(r, c):
        """
        An admissible estimate of the cost left (it never overestimates, so A* finds an optimal path).

        Inputs:
            r, c (int): The square.

        Returns:
            float: The estimate.
        """
        dr, dc = abs(r - g[0]), abs(c - g[1])
        return (dr + dc) if not diagonal else (max(dr, dc) + (math.sqrt(2) - 1) * min(dr, dc))

    def search(use_heuristic):
        """
        A* (or Dijkstra without the heuristic).

        Inputs:
            use_heuristic (bool): Use the heuristic.

        Returns:
            tuple: (cost or None, path, expanded count).
        """
        best = {s: 0.0}
        parent = {s: None}
        # heap entries: (f = g + h, -g, g, square); among equal f the deeper square (larger g) goes first, the
        # usual tie-break that stops A* from spreading out breadth-first on open maps
        heap = [(heuristic(*s) if use_heuristic else 0.0, 0.0, 0.0, s)]
        closed = set()
        while heap:
            _, _, cost, node = heapq.heappop(heap)
            if node in closed:
                continue
            closed.add(node)
            if node == g:
                path = []
                while node is not None:
                    path.append(list(node))
                    node = parent[node]
                return cost, path[::-1], len(closed)
            r, c = node
            for dr, dc, step in moves:
                nr, nc = r + dr, c + dc
                if not (0 <= nr < len(cells) and 0 <= nc < width) or cells[nr][nc] == "#":
                    continue
                if dr and dc and (cells[r][nc] == "#" or cells[nr][c] == "#"):
                    continue                                   # no squeezing between two walls diagonally
                new = cost + step * cost_to_enter(nr, nc)
                if new < best.get((nr, nc), float("inf")) - 1e-12:
                    best[(nr, nc)] = new
                    parent[(nr, nc)] = node
                    heapq.heappush(heap, (new + (heuristic(nr, nc) if use_heuristic else 0.0), -new, new, (nr, nc)))
        return None, [], len(closed)

    cost, path, expanded = search(True)
    _, _, dijkstra = search(False)
    drawing = [list(row) for row in cells]
    for r, c in path[1:-1]:
        drawing[r][c] = "*"
    return tidy({"found": cost is not None, "cost": cost, "steps": max(0, len(path) - 1), "path": path,
                 "expanded (A*)": expanded, "expanded (Dijkstra)": dijkstra,
                 "drawing": ["".join(row) for row in drawing]}, 6)


@cs_operation("university", "AI", 'minimax([[3, 12, 8], [2, 4, 6], [14, 5, 2]])')
def minimax(tree, maximising=True, alpha_beta=True):
    """
    The minimax value of a game tree - each player assumes the other plays perfectly - and the best first move,
    with alpha-beta pruning, which skips branches that cannot change the decision: the same answer, often with
    far fewer positions examined.

    Inputs:
        tree (list): Nested lists; numbers are the scores of final positions, e.g. [[3, 12, 8], [2, 4, 6]].
        maximising (bool): Whether the player to move at the root maximises.
        alpha_beta (bool): Also report what alpha-beta pruning skips.

    Returns:
        dict: {"value", "best move", "leaves", "leaves examined (alpha-beta)", "pruned"}.
    """
    if not isinstance(tree, (list, tuple)) or not tree:
        raise ToolboxError("'tree' must be a nested list of scores.")
    count = {"nodes": 0}

    def check(node, depth):
        """
        Validate the tree and count its nodes.

        Inputs:
            node (list | float): A subtree.
            depth (int):         Its depth.

        Returns:
            None.
        """
        count["nodes"] += 1
        if count["nodes"] > 200_000 or depth > 50:
            raise ToolboxError("The tree is too large (200,000 nodes, depth 50 at most).")
        if isinstance(node, (list, tuple)):
            if not node:
                raise ToolboxError("A branch of the tree is empty.")
            for child in node:
                check(child, depth + 1)
        else:
            number(node, "score")

    check(tree, 0)

    def plain(node, maxing):
        """
        Minimax without pruning.

        Inputs:
            node (list | float): A subtree.
            maxing (bool):       Whose turn it is.

        Returns:
            tuple: (value, leaves visited).
        """
        if not isinstance(node, (list, tuple)):
            return node, 1
        results = [plain(child, not maxing) for child in node]
        values = [v for v, _ in results]
        return (max(values) if maxing else min(values)), sum(n for _, n in results)

    examined, pruned_at = {"leaves": 0}, []

    def pruned(node, maxing, alpha, beta, path):
        """
        Minimax with alpha-beta pruning.

        Inputs:
            node (list | float): A subtree.
            maxing (bool):       Whose turn it is.
            alpha (float):       The best score the maximiser is sure of.
            beta (float):        The best score the minimiser is sure of.
            path (list[int]):    Moves from the root (for the report).

        Returns:
            float: The value.
        """
        if not isinstance(node, (list, tuple)):
            examined["leaves"] += 1
            return node
        value = -math.inf if maxing else math.inf
        for index, child in enumerate(node):
            score = pruned(child, not maxing, alpha, beta, path + [index])
            if maxing:
                value, alpha = max(value, score), max(alpha, score)
            else:
                value, beta = min(value, score), min(beta, score)
            if alpha >= beta:
                if index + 1 < len(node) and len(pruned_at) < 100:
                    pruned_at.append({"at": path or "root", "skipped moves": list(range(index + 1, len(node)))})
                break
        return value

    value, leaves = plain(tree, bool(maximising))
    child_values = [plain(child, not maximising)[0] for child in tree]
    best = (max if maximising else min)(range(len(child_values)), key=lambda i: child_values[i])
    result = {"value": value, "best move": best, "move values": child_values, "leaves": leaves}
    if alpha_beta:
        ab_value = pruned(tree, bool(maximising), -math.inf, math.inf, [])
        result.update({"alpha-beta value": ab_value, "leaves examined (alpha-beta)": examined["leaves"],
                       "pruned": pruned_at})
    return tidy(result)


def _entropy(labels):
    """
    Shannon entropy (in bits) of a list of class labels.

    Inputs:
        labels (list): The labels.

    Returns:
        float: The entropy.
    """
    counts, n = Counter(labels), len(labels)
    return -sum(c / n * math.log2(c / n) for c in counts.values()) if n else 0.0


@cs_operation("university", "AI", 'information_gain([{"outlook": "sunny", "play": "no"}, {"outlook": "rain", "play": "yes"}, '
              '{"outlook": "overcast", "play": "yes"}, {"outlook": "sunny", "play": "no"}], "play")')
def information_gain(rows, target, attribute=None):
    """
    How much each attribute tells about a target class, as decision-tree learners (ID3, C4.5) measure it: the
    entropy of the target, the information gain of splitting on each attribute, the gain ratio, and the attribute
    ID3 would choose for the root.

    Inputs:
        rows (list[dict]):      Examples, e.g. [{"outlook": "sunny", "windy": "no", "play": "yes"}, ...].
        target (str):           The column to predict.
        attribute (str | None): Only this attribute (default: every other column).

    Returns:
        dict: {"entropy", "gain": {attribute: bits}, "gain ratio", "best", "split"}.
    """
    if not isinstance(rows, (list, tuple)) or not rows or len(rows) > 100_000:
        raise ToolboxError("'rows' must be a list of 1 to 100,000 examples.")
    if not all(isinstance(r, dict) for r in rows):
        raise ToolboxError("Each example must be a dictionary of column -> value.")
    goal = text(target, "target")
    if any(goal not in r for r in rows):
        raise ToolboxError(f"Every example needs a value for '{goal}'.")
    columns = [text(attribute, "attribute")] if attribute is not None else \
        sorted({k for r in rows for k in r if k != goal})
    labels = [str(r[goal]) for r in rows]
    base = _entropy(labels)
    gains, ratios, splits = {}, {}, {}
    for column in columns:
        groups = {}
        for r in rows:
            groups.setdefault(str(r.get(column)), []).append(str(r[goal]))
        remainder = sum(len(g) / len(rows) * _entropy(g) for g in groups.values())
        split_info = _entropy([str(r.get(column)) for r in rows])
        gains[column] = base - remainder
        ratios[column] = (base - remainder) / split_info if split_info else 0.0
        splits[column] = {value: dict(Counter(g)) for value, g in groups.items()}
    best = max(gains, key=gains.get) if gains else None
    return tidy({"entropy": base, "gain": gains, "gain ratio": ratios, "best": best,
                 "split": splits.get(best)}, 6)


# ---------------------------------------------------------------------------- information retrieval

STOP_WORDS = set("a an and are as at be but by for from has have he her his i in is it its of on or she that the "
                 "their them they this to was were will with you your we our not no".split())


@cs_operation("university", "Data", 'tf_idf_search(["the cat sat on the mat", "dogs and cats living together", "the stock market fell"], "cat on a mat")')
def tf_idf_search(documents, query, top=5, stop_words=True):
    """
    Rank documents for a search query by TF-IDF - a word counts more the more often it appears in a document
    (term frequency) and the rarer it is across all documents (inverse document frequency) - and cosine
    similarity between the query and each document: the classic search-engine model.

    Inputs:
        documents (list[str]): The documents (up to 10,000).
        query (str):           The search words.
        top (int):             How many results to return.
        stop_words (bool):     Ignore common words (the, and, of ...).

    Returns:
        dict: {"results": [{"document", "score", "text"}], "query terms", "idf"}.
    """
    docs = text_list(documents, "documents", 1, 10_000)
    words = lambda t: [w for w in re.findall(r"[a-z0-9']+", t.lower()) if not (stop_words and w in STOP_WORDS)]
    tokenised = [words(d) for d in docs]
    q = words(limited_text(query, "query", 2000))
    if not q:
        raise ToolboxError("The query has no searchable words (they are all stop words?).")
    n = len(docs)
    frequency = Counter(w for doc in tokenised for w in set(doc))
    idf = {w: math.log(n / frequency[w]) + 1 for w in frequency}     # +1 so a word in every document still counts

    def vector(tokens):
        """
        The TF-IDF vector of a word list (only words seen in the documents).

        Inputs:
            tokens (list[str]): The words.

        Returns:
            dict: word -> weight.
        """
        counts = Counter(t for t in tokens if t in idf)
        total = sum(counts.values()) or 1
        return {w: c / total * idf[w] for w, c in counts.items()}

    qv = vector(q)
    q_norm = math.sqrt(sum(v * v for v in qv.values()))
    scored = []
    for i, tokens in enumerate(tokenised):
        dv = vector(tokens)
        norm = math.sqrt(sum(v * v for v in dv.values()))
        score = sum(qv[w] * dv.get(w, 0.0) for w in qv) / (q_norm * norm) if q_norm and norm else 0.0
        scored.append((score, i))
    scored.sort(key=lambda item: (-item[0], item[1]))
    limit = integer(top, "top", 1, 1000)
    return tidy({"query terms": q, "unknown terms": [w for w in q if w not in idf],
                 "results": [{"document": i, "score": s, "text": docs[i][:200]} for s, i in scored[:limit] if s > 0],
                 "idf": {w: idf[w] for w in dict.fromkeys(q) if w in idf}}, 6)
