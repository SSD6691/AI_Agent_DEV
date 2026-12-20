"""
toolbox/maths/discrete.py

Discrete mathematics (university): graph theory, recurrences and
generating functions.

    Graphs        graph_info (degrees, adjacency matrix, components, bipartite,
                  Euler path/circuit, tree, cycle), shortest_path (Dijkstra),
                  minimum_spanning_tree (Kruskal), graph_traversal (BFS/DFS),
                  topological_sort, graph_colouring, hamiltonian_path
    Recurrences   solve_recurrence (closed form of aₙ from a recurrence),
                  recurrence_terms
    Generating    generating_function_coefficients

Graphs are given as a list of edges: [["A", "B"], ["B", "C"]], or with
weights [["A", "B", 4], ...]. Set directed=True for directed graphs.

Every public function is registered with @operation. All functions return
JSON-friendly values and raise ToolboxError on bad input.
"""

import heapq
from collections import defaultdict, deque

from ..errors import ToolboxError
from ._core import (integer, operation, parse_equation, parse_expression, pretty, symbol, sympy, sympy_number,
                    text, time_limited)


MAX_NODES = 500
MAX_EDGES = 5000


def _graph(edges, directed=False, nodes=None):
    """
    Build an adjacency structure from an edge list.

    Inputs:
        edges (list[list]): [[u, v], ...] or [[u, v, weight], ...].
        directed (bool):    True for a directed graph.
        nodes (list | None): Extra isolated nodes to include.

    Returns:
        tuple[list[str], dict, list[tuple]]: (sorted nodes, adjacency {u: {v: weight}}, edges (u, v, w))

    Raises:
        ToolboxError: If the edge list is malformed or too big.
    """
    if not isinstance(edges, (list, tuple)) or len(edges) > MAX_EDGES:
        raise ToolboxError(f"'edges' must be a list of up to {MAX_EDGES} edges like ['A', 'B'] or ['A', 'B', 5].")
    adjacency = defaultdict(dict)
    clean_edges = []
    for i, e in enumerate(edges):
        if not isinstance(e, (list, tuple)) or len(e) not in (2, 3):
            raise ToolboxError(f"edges[{i}] must be [u, v] or [u, v, weight].")
        u, v = str(e[0]), str(e[1])
        w = e[2] if len(e) == 3 else 1
        if isinstance(w, bool) or not isinstance(w, (int, float)):
            raise ToolboxError(f"edges[{i}] weight must be a number.")
        adjacency[u][v] = min(w, adjacency[u].get(v, w))
        if not directed:
            adjacency[v][u] = min(w, adjacency[v].get(u, w))
        else:
            adjacency.setdefault(v, {})
        clean_edges.append((u, v, w))
    for n in nodes or []:
        adjacency.setdefault(str(n), {})
    all_nodes = sorted(adjacency, key=lambda s: (len(s), s))
    if len(all_nodes) > MAX_NODES:
        raise ToolboxError(f"Graphs are limited to {MAX_NODES} nodes.")
    return all_nodes, adjacency, clean_edges


def _components(nodes, adjacency):
    """
    Connected components of an undirected graph (or weak components of a directed one).

    Inputs:
        nodes (list[str]): All nodes.
        adjacency (dict):  Adjacency structure.

    Returns:
        list[list[str]]: The components.
    """
    undirected = defaultdict(set)
    for u in nodes:
        for v in adjacency[u]:
            undirected[u].add(v)
            undirected[v].add(u)
    seen, components = set(), []
    for start in nodes:
        if start in seen:
            continue
        stack, part = [start], []
        seen.add(start)
        while stack:
            u = stack.pop()
            part.append(u)
            for v in undirected[u]:
                if v not in seen:
                    seen.add(v)
                    stack.append(v)
        components.append(sorted(part, key=lambda s: (len(s), s)))
    return components


@operation("university", "Graph theory", "graph_info([['A','B'],['B','C'],['C','A'],['C','D']])")
def graph_info(edges, directed=False, nodes=None):
    """
    Everything basic about a graph: nodes, edges, degrees, adjacency matrix,
    connected components, whether it is a tree, bipartite (with the two
    sides), has a cycle, and has an Euler path or circuit.

    Inputs:
        edges (list[list]):   [[u, v], ...] or [[u, v, weight], ...].
        directed (bool):      True for a directed graph. Default False.
        nodes (list | None):  Extra isolated nodes.

    Returns:
        dict: {"nodes", "edge_count", "degrees", "adjacency_matrix", "components",
               "connected", "is_tree", "bipartite", "bipartition", "has_cycle",
               "euler_circuit", "euler_path"}
    """
    names, adjacency, edge_list = _graph(edges, directed, nodes)
    components = _components(names, adjacency)
    connected = len(components) == 1
    edge_count = len(edge_list)
    if directed:
        out_deg = {u: len(adjacency[u]) for u in names}
        in_deg = {u: sum(1 for w in names if u in adjacency[w]) for u in names}
        degrees = {u: {"in": in_deg[u], "out": out_deg[u]} for u in names}
    else:
        degrees = {u: len(adjacency[u]) + (1 if u in adjacency[u] else 0) for u in names}
    matrix = [[1 if v in adjacency[u] else 0 for v in names] for u in names] if len(names) <= 50 else None

    colour, bipartite = {}, True
    for start in names:
        if start in colour:
            continue
        colour[start] = 0
        queue = deque([start])
        while queue and bipartite:
            u = queue.popleft()
            for v in set(adjacency[u]) | {w for w in names if u in adjacency[w]}:
                if v not in colour:
                    colour[v] = 1 - colour[u]
                    queue.append(v)
                elif colour[v] == colour[u]:
                    bipartite = False
    has_cycle = (_directed_has_cycle(names, adjacency) if directed
                 else edge_count > len(names) - len(components))
    result = {"nodes": names, "edge_count": edge_count, "degrees": degrees, "adjacency_matrix": matrix,
              "components": components, "connected": connected, "has_cycle": has_cycle,
              "is_tree": (not directed) and connected and edge_count == len(names) - 1,
              "bipartite": bipartite,
              "bipartition": [[u for u in names if colour[u] == 0], [u for u in names if colour[u] == 1]] if bipartite else None}
    if not directed:
        odd = [u for u in names if degrees[u] % 2 == 1]
        nontrivial = [c for c in components if len(c) > 1 or any(c[0] in adjacency[c[0]] for _ in [0])]
        ok = len(nontrivial) <= 1
        result["euler_circuit"] = ok and edge_count > 0 and not odd
        result["euler_path"] = ok and edge_count > 0 and len(odd) in (0, 2)
        result["odd_degree_nodes"] = odd
    return result


def _directed_has_cycle(nodes, adjacency):
    """
    Detect a cycle in a directed graph (depth-first search colouring).

    Inputs:
        nodes (list[str]): Nodes.
        adjacency (dict):  Adjacency.

    Returns:
        bool: True if there is a directed cycle.
    """
    state = {u: 0 for u in nodes}  # 0 new, 1 in progress, 2 done
    for start in nodes:
        if state[start]:
            continue
        stack = [(start, iter(adjacency[start]))]
        state[start] = 1
        while stack:
            u, it = stack[-1]
            nxt = next(it, None)
            if nxt is None:
                state[u] = 2
                stack.pop()
            elif state[nxt] == 1:
                return True
            elif state[nxt] == 0:
                state[nxt] = 1
                stack.append((nxt, iter(adjacency[nxt])))
    return False


@operation("university", "Graph theory", "shortest_path([['A','B',4],['A','C',2],['C','B',1],['B','D',5]], 'A', 'D')")
def shortest_path(edges, start, end=None, directed=False):
    """
    Shortest paths by Dijkstra's algorithm (non-negative weights; unweighted
    edges count as 1).

    Inputs:
        edges (list[list]): Weighted or unweighted edges.
        start (str):        Start node.
        end (str | None):   Target node. Default: distances to every node.
        directed (bool):    True for a directed graph.

    Returns:
        dict: {"distance": 8, "path": ["A", "C", "B", "D"]} for one target, or
              {"distances": {...}, "paths": {...}} for all nodes.
    """
    names, adjacency, edge_list = _graph(edges, directed)
    start = str(start)
    if start not in adjacency:
        raise ToolboxError(f"Node '{start}' is not in the graph.")
    if any(w < 0 for _, _, w in edge_list):
        raise ToolboxError("Dijkstra's algorithm needs non-negative weights.")
    distance = {start: 0}
    previous = {}
    heap = [(0, start)]
    while heap:
        d, u = heapq.heappop(heap)
        if d > distance.get(u, float("inf")):
            continue
        for v, w in adjacency[u].items():
            if d + w < distance.get(v, float("inf")):
                distance[v], previous[v] = d + w, u
                heapq.heappush(heap, (d + w, v))

    def path_to(node):
        """
        Rebuild the shortest path to a node from the 'previous' links.

        Inputs:
            node (str): The destination.

        Returns:
            list[str]: Nodes from start to destination.
        """
        path = [node]
        while path[-1] != start:
            path.append(previous[path[-1]])
        return path[::-1]

    if end is not None:
        end = str(end)
        if end not in adjacency:
            raise ToolboxError(f"Node '{end}' is not in the graph.")
        if end not in distance:
            return {"distance": None, "path": None, "note": f"'{end}' cannot be reached from '{start}'."}
        return {"distance": distance[end], "path": path_to(end)}
    return {"distances": distance, "paths": {n: path_to(n) for n in distance}}


@operation("university", "Graph theory", "minimum_spanning_tree([['A','B',4],['A','C',2],['B','C',1],['C','D',5]])")
def minimum_spanning_tree(edges):
    """
    Minimum spanning tree (or forest) of an undirected weighted graph by
    Kruskal's algorithm: connect all nodes with the least total weight.

    Inputs:
        edges (list[list]): [[u, v, weight], ...].

    Returns:
        dict: {"edges": [["B", "C", 1], ...], "total_weight": 8, "spanning_tree": True}
    """
    names, _, edge_list = _graph(edges, directed=False)
    parent = {n: n for n in names}

    def find(x):
        """
        Union-find: the representative of x's set (with path compression).

        Inputs:
            x (str): A node.

        Returns:
            str: Its set's representative.
        """
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    chosen = []
    for u, v, w in sorted(edge_list, key=lambda e: e[2]):
        ru, rv = find(u), find(v)
        if ru != rv:
            parent[ru] = rv
            chosen.append([u, v, w])
    return {"edges": chosen, "total_weight": sum(e[2] for e in chosen), "spanning_tree": len(chosen) == len(names) - 1}


@operation("university", "Graph theory", "graph_traversal([['A','B'],['A','C'],['B','D']], 'A', 'bfs')")
def graph_traversal(edges, start, method="bfs", directed=False):
    """
    Visit order of breadth-first (BFS) or depth-first (DFS) search from a
    start node (neighbours visited in name order).

    Inputs:
        edges (list[list]): The edges.
        start (str):        Start node.
        method (str):       "bfs" (default) or "dfs".
        directed (bool):    True for a directed graph.

    Returns:
        dict: {"order": ["A", "B", "C", "D"], "method": "bfs"}
    """
    _, adjacency, _ = _graph(edges, directed)
    start = str(start)
    if start not in adjacency:
        raise ToolboxError(f"Node '{start}' is not in the graph.")
    if method not in ("bfs", "dfs"):
        raise ToolboxError("'method' must be 'bfs' or 'dfs'.")
    order, seen = [], {start}
    container = deque([start])
    while container:
        u = container.popleft() if method == "bfs" else container.pop()
        if method == "dfs" and u in order:
            continue
        order.append(u)
        neighbours = sorted(adjacency[u], key=lambda s: (len(s), s))
        if method == "dfs":
            for v in reversed(neighbours):
                if v not in order:
                    container.append(v)
        else:
            for v in neighbours:
                if v not in seen:
                    seen.add(v)
                    container.append(v)
    return {"order": order, "method": method}


@operation("university", "Graph theory", "topological_sort([['shop','cook'],['cook','eat'],['wake','shop']])")
def topological_sort(edges):
    """
    Topological order of a directed acyclic graph: an order where every
    edge u → v has u before v (e.g. an order to do dependent tasks).

    Inputs:
        edges (list[list]): Directed edges [u, v] meaning u must come before v.

    Returns:
        dict: {"order": ["wake", "shop", "cook", "eat"]}

    Raises:
        ToolboxError: If the graph has a cycle (no order exists).
    """
    names, adjacency, _ = _graph(edges, directed=True)
    indegree = {u: 0 for u in names}
    for u in names:
        for v in adjacency[u]:
            indegree[v] += 1
    ready = sorted((u for u in names if indegree[u] == 0), key=lambda s: (len(s), s))
    order = []
    while ready:
        u = ready.pop(0)
        order.append(u)
        for v in sorted(adjacency[u], key=lambda s: (len(s), s)):
            indegree[v] -= 1
            if indegree[v] == 0:
                ready.append(v)
    if len(order) != len(names):
        raise ToolboxError("The graph has a cycle, so no topological order exists.")
    return {"order": order}


@operation("university", "Graph theory", "graph_colouring([['A','B'],['B','C'],['C','A'],['C','D']])")
def graph_colouring(edges, exact=True):
    """
    Colour the nodes so that no edge joins two nodes of the same colour.
    With exact=True (graphs up to 12 nodes) the chromatic number is found by
    search; otherwise a greedy colouring (largest degree first) is used.

    Inputs:
        edges (list[list]): Undirected edges.
        exact (bool):       True for the minimum number of colours (≤ 12 nodes).

    Returns:
        dict: {"colours_used": 3, "colouring": {"A": 1, "B": 2, ...}, "chromatic_number": 3 | None}
    """
    names, adjacency, _ = _graph(edges, directed=False)
    if any(u in adjacency[u] for u in names):
        raise ToolboxError("A graph with a self-loop cannot be properly coloured.")
    order = sorted(names, key=lambda u: -len(adjacency[u]))
    if exact and len(names) <= 12:
        for k in range(1, len(names) + 1):
            colouring = {}

            def assign(i):
                """
                Backtracking: try to colour vertices i, i+1, ... with at most k colours.

                Inputs:
                    i (int): Position in the colouring order.

                Returns:
                    bool: True if the rest can be coloured.
                """
                if i == len(order):
                    return True
                u = order[i]
                for c in range(1, k + 1):
                    if all(colouring.get(v) != c for v in adjacency[u]):
                        colouring[u] = c
                        if assign(i + 1):
                            return True
                        del colouring[u]
                return False

            if assign(0):
                return {"colours_used": k, "colouring": colouring, "chromatic_number": k}
    colouring = {}
    for u in order:
        used = {colouring[v] for v in adjacency[u] if v in colouring}
        colouring[u] = next(c for c in range(1, len(names) + 2) if c not in used)
    return {"colours_used": max(colouring.values(), default=0), "colouring": colouring, "chromatic_number": None,
            "note": "Greedy colouring: an upper bound on the chromatic number."}


@operation("university", "Graph theory", "hamiltonian_path([['A','B'],['B','C'],['C','D'],['D','A']])")
@time_limited(20)
def hamiltonian_path(edges, cycle=False, directed=False):
    """
    Find a Hamiltonian path (visits every node exactly once), or a
    Hamiltonian cycle (also returns to the start), by backtracking search.
    Limited to 15 nodes (the problem is NP-complete).

    Inputs:
        edges (list[list]): The edges.
        cycle (bool):       True to look for a cycle. Default False.
        directed (bool):    True for a directed graph.

    Returns:
        dict: {"found": True, "path": ["A", "B", "C", "D"]}
    """
    names, adjacency, _ = _graph(edges, directed)
    if len(names) > 15:
        raise ToolboxError("Hamiltonian search is limited to 15 nodes.")

    def search(path, visited):
        """
        Backtracking search for a Hamiltonian path (or cycle) extending 'path'.

        Inputs:
            path (list[str]):  Nodes visited so far, in order.
            visited (set[str]): The same nodes as a set.

        Returns:
            list[str] | None: A complete path, or None if this branch fails.
        """
        if len(path) == len(names):
            return path if (not cycle or path[0] in adjacency[path[-1]]) else None
        for v in sorted(adjacency[path[-1]], key=lambda s: (len(s), s)):
            if v not in visited:
                found = search(path + [v], visited | {v})
                if found:
                    return found
        return None

    for start in names:
        found = search([start], {start})
        if found:
            return {"found": True, "path": found + ([found[0]] if cycle else [])}
        if cycle:
            break
    return {"found": False, "path": None}


@operation("university", "Recurrences and generating functions", "solve_recurrence('a(n) = a(n-1) + a(n-2)', {'a(0)': 0, 'a(1)': 1})")
@time_limited(20)
def solve_recurrence(recurrence, initial_conditions=None, sequence="a", index="n"):
    """
    Closed form of a linear recurrence relation, e.g. Fibonacci
    a(n) = a(n−1) + a(n−2) gives Binet's formula.

    Inputs:
        recurrence (str):          e.g. "a(n) = 2a(n-1) + 3" or "a(n) = a(n-1) + a(n-2)".
        initial_conditions (dict | None): e.g. {"a(0)": 0, "a(1)": 1}.
        sequence (str):            Sequence name. Default "a".
        index (str):               Index name. Default "n".

    Returns:
        dict: {"closed_form": "a(n) = ...", "first_terms": [0, 1, 1, 2, ...] (with initial conditions)}
    """
    import re as regex
    sp = sympy()
    n = sp.Symbol(text(index, "index"), integer=True)
    a = sp.Function(text(sequence, "sequence"))
    raw = text(recurrence, "recurrence")
    # Replace a(n - k) with helper names the safe parser accepts, then substitute back
    shifts = {}

    def replace(match):
        """
        Turn a written term such as a(n-1) into its helper symbol name.

        Inputs:
            match (re.Match): The matched term.

        Returns:
            str: The replacement text.
        """
        inner = match.group(1).replace(" ", "")
        if inner == index:
            k = 0
        else:
            found = regex.fullmatch(rf"{regex.escape(index)}([+-]\d+)", inner)
            if not found:
                raise ToolboxError(f"Use terms like {sequence}({index}-1); could not read '{match.group(0)}'.")
            k = int(found.group(1))
        name = f"term{'m' if k < 0 else 'p'}{abs(k)}"
        shifts[name] = k
        return name

    rewritten = regex.sub(rf"(?<![A-Za-z_]){regex.escape(sequence)}\(([^()]*)\)", replace, raw)
    lhs, rhs_expr = parse_equation(rewritten)
    mapping = {sp.Symbol(name): a(n + k) for name, k in shifts.items()}
    equation = (lhs - rhs_expr).subs(mapping)
    ics = None
    if initial_conditions:
        ics = {}
        for key, value in initial_conditions.items():
            found = regex.fullmatch(rf"\s*{regex.escape(sequence)}\((\-?\d+)\)\s*", str(key))
            if not found:
                raise ToolboxError(f"Initial condition '{key}' must look like {sequence}(0).")
            ics[a(int(found.group(1)))] = sympy_number(value, str(key))
    solution = sp.rsolve(equation, a(n), ics)
    if solution is None:
        raise ToolboxError("No closed form was found for this recurrence.")
    solution = sp.simplify(solution)
    result = {"closed_form": f"{sequence}({index}) = {pretty(solution)}"}
    if ics:
        start = min(int(str(k)[len(sequence) + 1:-1]) for k in initial_conditions)
        result["first_terms"] = [str(sp.simplify(solution.subs(n, start + i))) for i in range(10)]
    return result


@operation("university", "Recurrences and generating functions", "recurrence_terms([1, 1], 'a1 + a2', 10)")
def recurrence_terms(initial_terms, rule, count=10):
    """
    Generate terms of a recurrence directly: each new term is computed from
    the previous ones, where a1 is the previous term, a2 the one before, etc.,
    and n is the index of the new term (starting after the initial terms).

    Inputs:
        initial_terms (list[number]): Starting terms, e.g. [1, 1].
        rule (str):                   New term in terms of a1, a2, ..., n,
                                      e.g. "a1 + a2" (Fibonacci) or "2*a1 + n".
        count (int):                  Total number of terms wanted (1 to 1000).

    Returns:
        dict: {"terms": [1, 1, 2, 3, 5, 8, ...]}
    """
    from .basic import evaluate
    from ._core import number_list, prepare_text
    terms = list(number_list(initial_terms, "initial_terms", maximum=20))
    integer(count, "count", 1, 1000)
    formula = prepare_text(text(rule, "rule"))
    while len(terms) < count:
        variables = {f"a{k}": terms[-k] for k in range(1, len(initial_terms) + 1)}
        variables["n"] = len(terms)
        value = evaluate(formula, variables)
        if isinstance(value, dict) or abs(value) > 1e300:
            raise ToolboxError("The terms became too large or complex.")
        terms.append(value)
    return {"terms": terms[:count]}


@operation("university", "Recurrences and generating functions", "generating_function_coefficients('1/(1 - x - x^2)', 10)")
@time_limited()
def generating_function_coefficients(expression, count=10, variable="x"):
    """
    Coefficients of a generating function's power series: the sequence it
    "generates" (e.g. 1/(1 − x − x²) generates the Fibonacci numbers).

    Inputs:
        expression (str): The generating function, e.g. "1/(1 - x)^2".
        count (int):      How many coefficients (1 to 100). Default 10.
        variable (str):   The variable. Default "x".

    Returns:
        dict: {"coefficients": ["1", "1", "2", "3", "5", ...]}
    """
    sp = sympy()
    x = symbol(variable)
    f = parse_expression(expression)
    integer(count, "count", 1, 100)
    series = sp.series(f, x, 0, count).removeO()
    return {"coefficients": [str(sp.simplify(series.coeff(x, k))) for k in range(count)]}
