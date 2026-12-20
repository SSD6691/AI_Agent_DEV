"""
toolbox/maths/logic_computability.py

Mathematical logic, set theory and computability (advanced).

    sat_solve          satisfiability (SAT): a logic formula, or a CNF clause
                       list (DIMACS style) solved with the DPLL algorithm
    turing_machine     run a Turing machine step by step on an input tape
    finite_automaton   run a DFA or NFA on input strings (accept / reject)
    pairing_function   Cantor's pairing function N×N → N and its inverse
                       (why N×N is countable)

High-school logic (truth tables, CNF/DNF, equivalence) is in sets_logic.

Every public function is registered with @operation. All functions return
JSON-friendly values and raise ToolboxError on bad input.
"""

import math

from ..errors import ToolboxError
from ._core import integer, operation, sympy, text, time_limited
from .sets_logic import _logic_text, parse_logic


MAX_SAT_VARIABLES = 500
MAX_SAT_CLAUSES = 5000
MAX_TM_STEPS = 100_000
MAX_TRACE = 200


# ---------------------------------------------------------------------------
# SAT
# ---------------------------------------------------------------------------

def _dpll(clauses, assignment, stats):
    """
    DPLL satisfiability search with unit propagation and pure-literal
    elimination.

    Inputs:
        clauses (list[frozenset[int]]): CNF clauses (positive = variable, negative = NOT variable).
        assignment (dict[int, bool]):   Values chosen so far (modified).
        stats (dict):                   Counters {"decisions", "propagations"}.

    Returns:
        bool: True if satisfiable (assignment then holds a model).
    """
    while True:
        # simplify by the current assignment
        simplified = []
        for clause in clauses:
            if any(assignment.get(abs(l)) == (l > 0) for l in clause if abs(l) in assignment):
                continue
            rest = frozenset(l for l in clause if abs(l) not in assignment)
            if not rest:
                return False
            simplified.append(rest)
        clauses = simplified
        if not clauses:
            return True
        unit = next((c for c in clauses if len(c) == 1), None)
        if unit is not None:
            literal = next(iter(unit))
            assignment[abs(literal)] = literal > 0
            stats["propagations"] += 1
            continue
        literals = {l for c in clauses for l in c}
        pure = next((l for l in literals if -l not in literals), None)
        if pure is not None:
            assignment[abs(pure)] = pure > 0
            continue
        break
    counts = {}
    for c in clauses:
        for l in c:
            counts[abs(l)] = counts.get(abs(l), 0) + 1
    variable = max(counts, key=counts.get)
    for value in (True, False):
        stats["decisions"] += 1
        trial = dict(assignment)
        trial[variable] = value
        if _dpll(clauses, trial, stats):
            assignment.clear()
            assignment.update(trial)
            return True
    return False


@operation("advanced", "Logic: satisfiability (SAT)", "sat_solve('(p or q) and (not p or r) and (not q or not r)')")
@time_limited(30)
def sat_solve(formula=None, clauses=None, all_solutions=False):
    """
    Satisfiability: is there an assignment of True/False to the variables
    that makes the formula true?

    Give EITHER a formula (up to 10 variables, words or symbols:
    not/and/or/xor/->/<->) OR a CNF clause list in DIMACS style, where
    [[1, -2], [2, 3]] means (x1 ∨ ¬x2) ∧ (x2 ∨ x3) (up to 500 variables,
    solved with DPLL).

    Inputs:
        formula (str | None):       e.g. "(p or q) and (not p or r)".
        clauses (list[list[int]] | None): CNF clauses of non-zero integers.
        all_solutions (bool):       True to list every satisfying assignment
                                    (formula mode, at most 1024).

    Returns:
        dict: {"satisfiable": bool, "model": {"p": True, ...} | None,
               "all_models": [...] (if asked), "model_count": int (formula mode)}
    """
    sp = sympy()
    if (formula is None) == (clauses is None):
        raise ToolboxError("Give either 'formula' or 'clauses' (not both).")
    if formula is not None:
        from sympy.logic.inference import satisfiable
        expression, variables = parse_logic(text(formula, "formula"))
        cnf = sp.to_cnf(expression, simplify=len(variables) <= 8)
        models = []
        for model in satisfiable(expression, all_models=True):
            if model is False:
                break
            models.append({v.name: bool(model.get(v, False)) for v in variables})
            if len(models) >= 1024:
                break
        result = {"formula": _logic_text(expression), "cnf": _logic_text(cnf), "satisfiable": bool(models),
                  "model": models[0] if models else None, "model_count": len(models)}
        if all_solutions:
            result["all_models"] = models
        if not models:
            result["note"] = "Unsatisfiable: the formula is a contradiction."
        return result

    if not isinstance(clauses, (list, tuple)) or not 1 <= len(clauses) <= MAX_SAT_CLAUSES:
        raise ToolboxError(f"'clauses' must be a list of 1 to {MAX_SAT_CLAUSES} clauses, e.g. [[1, -2], [2, 3]].")
    cnf = []
    for i, clause in enumerate(clauses):
        if not isinstance(clause, (list, tuple)) or not clause:
            raise ToolboxError(f"Clause {i + 1} must be a non-empty list of non-zero integers.")
        for l in clause:
            integer(l, f"clauses[{i}]", -MAX_SAT_VARIABLES, MAX_SAT_VARIABLES)
            if l == 0:
                raise ToolboxError("0 is not allowed in a clause (variables are numbered from 1).")
        cnf.append(frozenset(clause))
    variables = sorted({abs(l) for c in cnf for l in c})
    stats = {"decisions": 0, "propagations": 0}
    assignment = {}
    ok = _dpll(cnf, assignment, stats)
    model = {f"x{v}": assignment.get(v, True) for v in variables} if ok else None
    if ok:   # double-check the model
        ok = all(any(model[f"x{abs(l)}"] == (l > 0) for l in c) for c in cnf)
    return {"satisfiable": ok, "model": model, "variables": len(variables), "clauses": len(cnf),
            "search": stats, **({} if ok else {"note": "Unsatisfiable: no assignment satisfies every clause."})}


# ---------------------------------------------------------------------------
# Machines
# ---------------------------------------------------------------------------

@operation("advanced", "Computability: Turing machines",
           "turing_machine({'q0,1': 'q0,1,R', 'q0,_': 'q1,_,L', 'q1,1': 'q1,0,L', 'q1,0': 'qa,1,L', "
           "'q1,_': 'qa,1,L'}, '1011', accept_states=['qa'])")
@time_limited(20)
def turing_machine(rules, tape, start_state="q0", accept_states=None, reject_states=None, blank="_",
                   max_steps=10_000):
    """
    Run a (deterministic, single-tape) Turing machine.

    Inputs:
        rules (dict | list): Transition rules. Either a dict
                             {"state,read": "next_state,write,move"} or a list of
                             [state, read, next_state, write, move]; move is L, R or S (stay).
        tape (str):          Initial tape contents (head starts on the first symbol).
        start_state (str):   Starting state. Default "q0".
        accept_states (list | None): Halting states meaning "accept".
        reject_states (list | None): Halting states meaning "reject".
        blank (str):         Blank symbol (one character). Default "_".
        max_steps (int):     Step limit (1 to 100 000), since a machine may never halt.

    Returns:
        dict: {"halted": bool, "result": "accept" | "reject" | "halted (no rule)" |
               "step limit reached", "steps", "final_tape", "final_state", "head_position",
               "trace": [{"step", "state", "tape" (with [head]), ...}] (first 200)}
    """
    integer(max_steps, "max_steps", 1, MAX_TM_STEPS)
    if not isinstance(blank, str) or len(blank) != 1:
        raise ToolboxError("'blank' must be a single character.")
    if not isinstance(tape, str) or len(tape) > 10_000:
        raise ToolboxError("'tape' must be text of up to 10 000 symbols.")
    table = {}
    items = list(rules.items()) if isinstance(rules, dict) else rules
    if not isinstance(items, list) or not 1 <= len(items) <= 2000:
        raise ToolboxError("'rules' must be a dict or list of 1 to 2000 transition rules.")
    for i, item in enumerate(items):
        try:
            if isinstance(rules, dict):
                state, read = [p.strip() for p in str(item[0]).split(",")]
                nxt, write, move = [p.strip() for p in str(item[1]).split(",")]
            else:
                state, read, nxt, write, move = [str(p).strip() for p in item]
        except (ValueError, TypeError):
            raise ToolboxError(f"Rule {i + 1} must look like 'state,read' -> 'next,write,move' "
                               "or [state, read, next, write, move].")
        move = move.upper()
        if len(read) != 1 or len(write) != 1 or move not in ("L", "R", "S"):
            raise ToolboxError(f"Rule {i + 1}: read/write must be single symbols and move L, R or S.")
        if (state, read) in table:
            raise ToolboxError(f"Two rules for state '{state}' reading '{read}': the machine must be deterministic.")
        table[(state, read)] = (nxt, write, move)
    accept = {str(s) for s in (accept_states or [])}
    reject = {str(s) for s in (reject_states or [])}
    cells = {i: ch for i, ch in enumerate(tape)}
    head, state, steps = 0, str(start_state), 0

    def picture():
        """
        Draw the visited part of the tape with the head in [brackets].

        Inputs:
            None (uses the machine's current cells and head).

        Returns:
            str: e.g. "10[1]1".
        """
        lo = min(min(cells, default=0), head)
        hi = max(max(cells, default=0), head)
        out = ""
        for i in range(lo, hi + 1):
            symbol_here = cells.get(i, blank)
            out += f"[{symbol_here}]" if i == head else symbol_here
        return out

    trace = [{"step": 0, "state": state, "tape": picture()}]
    result = None
    while steps < max_steps:
        if state in accept:
            result = "accept"
            break
        if state in reject:
            result = "reject"
            break
        key = (state, cells.get(head, blank))
        if key not in table:
            result = "halted (no rule)"
            break
        state, write, move = table[key]
        if write == blank:
            cells.pop(head, None)
        else:
            cells[head] = write
        head += {"L": -1, "R": 1, "S": 0}[move]
        steps += 1
        if len(trace) < MAX_TRACE:
            trace.append({"step": steps, "state": state, "tape": picture()})
        if len(cells) > 1_000_000:
            raise ToolboxError("The tape grew beyond 1 000 000 cells.")
    else:
        result = "accept" if state in accept else ("reject" if state in reject else "step limit reached")
    final = "".join(cells.get(i, blank) for i in range(min(cells, default=0), max(cells, default=-1) + 1))
    return {"halted": result != "step limit reached", "result": result, "steps": steps, "final_state": state,
            "final_tape": final.strip(blank) if final else "", "head_position": head, "trace": trace,
            **({"note": "The machine had not halted when the step limit was reached (it may run forever: "
                        "the halting problem is undecidable in general)."} if result == "step limit reached" else {})}


@operation("advanced", "Computability: finite automata",
           "finite_automaton({'q0,0': 'q0', 'q0,1': 'q1', 'q1,0': 'q1', 'q1,1': 'q0'}, 'q0', ['q0'], ['0110', '111'])")
def finite_automaton(transitions, start, accept_states, inputs):
    """
    Run a finite automaton (DFA, or NFA when a state/symbol pair has several
    targets) on input strings.

    Inputs:
        transitions (dict):   {"state,symbol": "next_state"} for a DFA, or
                              {"state,symbol": ["s1", "s2"]} for an NFA; use symbol
                              "ε" (or "eps") for empty moves.
        start (str):          Start state.
        accept_states (list): Accepting states.
        inputs (list[str] | str): One string or a list of strings to test.

    Returns:
        dict: {"type": "DFA" | "NFA", "results": [{"input", "accepted", "path" | "final_states"}]}
    """
    if not isinstance(transitions, dict) or not 1 <= len(transitions) <= 5000:
        raise ToolboxError("'transitions' must be a dict like {'q0,a': 'q1'}.")
    delta, nondeterministic = {}, False
    for key, target in transitions.items():
        parts = [p.strip() for p in str(key).split(",")]
        if len(parts) != 2:
            raise ToolboxError(f"Transition key '{key}' must look like 'state,symbol'.")
        state, sym = parts
        sym = "" if sym in ("ε", "eps", "epsilon", "") else sym
        targets = [str(t).strip() for t in target] if isinstance(target, (list, tuple)) else [str(target).strip()]
        if len(targets) != 1 or sym == "":
            nondeterministic = True
        delta.setdefault((state, sym), set()).update(targets)
    accept = {str(s) for s in accept_states}
    strings = [inputs] if isinstance(inputs, str) else inputs
    if not isinstance(strings, (list, tuple)) or len(strings) > 200:
        raise ToolboxError("'inputs' must be a string or a list of up to 200 strings.")

    def closure(states):
        """
        ε-closure: every state reachable using only empty moves.

        Inputs:
            states (set[str]): Starting states.

        Returns:
            set[str]: The states plus everything reachable by ε-moves.
        """
        stack, seen = list(states), set(states)
        while stack:
            s = stack.pop()
            for t in delta.get((s, ""), ()):
                if t not in seen:
                    seen.add(t)
                    stack.append(t)
        return seen

    results = []
    for word in strings:
        if not isinstance(word, str) or len(word) > 10_000:
            raise ToolboxError("Every input must be text of up to 10 000 symbols.")
        if not nondeterministic:
            state, path, ok = str(start), [str(start)], True
            for ch in word:
                nxt = delta.get((state, ch))
                if not nxt:
                    ok = False
                    break
                state = next(iter(nxt))
                path.append(state)
            results.append({"input": word, "accepted": ok and state in accept,
                            "path": path if len(path) <= 200 else path[:200],
                            **({} if ok else {"note": f"No transition from {state} on '{ch}' (rejected)."})})
        else:
            current = closure({str(start)})
            for ch in word:
                current = closure({t for s in current for t in delta.get((s, ch), ())})
            results.append({"input": word, "accepted": bool(current & accept), "final_states": sorted(current)})
    return {"type": "NFA" if nondeterministic else "DFA", "results": results}


@operation("advanced", "Set theory: countability", "pairing_function(3, 4)")
def pairing_function(x=None, y=None, z=None):
    """
    Cantor's pairing function π(x, y) = (x + y)(x + y + 1)/2 + y, a one-to-one
    correspondence between pairs of natural numbers and natural numbers (it
    proves N × N is countable). Give x and y to pair, or z to unpair.

    Inputs:
        x (int | None): First natural number (≥ 0).
        y (int | None): Second natural number (≥ 0).
        z (int | None): A natural number to decode into (x, y).

    Returns:
        dict: {"pair": [3, 4], "code": 32}
    """
    if z is not None:
        integer(z, "z", 0, 10 ** 30)
        w = (math.isqrt(8 * z + 1) - 1) // 2
        t = w * (w + 1) // 2
        b = z - t
        return {"code": z, "pair": [w - b, b], "formula": "w = ⌊(√(8z+1) - 1)/2⌋, y = z - w(w+1)/2, x = w - y"}
    if x is None or y is None:
        raise ToolboxError("Give x and y to pair them, or z to decode a number.")
    integer(x, "x", 0, 10 ** 15)
    integer(y, "y", 0, 10 ** 15)
    code = (x + y) * (x + y + 1) // 2 + y
    return {"pair": [x, y], "code": code, "formula": f"({x}+{y})({x}+{y}+1)/2 + {y} = {code}"}
