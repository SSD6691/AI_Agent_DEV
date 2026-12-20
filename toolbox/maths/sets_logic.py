"""
toolbox/maths/sets_logic.py

Sets, relations, functions and mathematical reasoning (high school).

    Sets        set_operations, power_set, cartesian_product, set_complement,
                venn_two, venn_three
    Relations   relation_properties (reflexive, symmetric, transitive,
                equivalence classes, partial order)
    Functions   function_properties (one-one, onto, bijective, inverse),
                compose_functions, inverse_function, domain_and_range
    Logic       truth_table, classify_formula (tautology / contradiction /
                contingency), are_equivalent, simplify_logic_formula,
                to_normal_form (CNF / DNF), conditional_forms, check_quantifier

Logic formulas are written in words or symbols and read by a small safe
parser in this file (never Python's eval()):
    not / ~ / ¬        and / & / ∧        or / | / ∨        xor
    implies / -> / ⇒   iff / <-> / ⇔      True / False      brackets
Precedence (strongest first): not, and, xor, or, implies, iff.
"implies" groups to the right: p -> q -> r means p -> (q -> r).

Every public function is registered with @operation. All functions return
JSON-friendly values and raise ToolboxError on bad input.
"""

import itertools
import re

from ..errors import ToolboxError
from ._core import (brief, integer, operation, parse_equation, parse_expression, parse_relation, pick_variable,
                    pretty, set_to_text, symbol, sympy, text, time_limited)


MAX_SET_SIZE = 1000
MAX_POWER_SET = 12        # 2^12 = 4096 subsets
MAX_PRODUCT = 10_000
MAX_LOGIC_VARIABLES = 10  # 2^10 = 1024 truth-table rows


# ---------------------------------------------------------------------------
# Sets
# ---------------------------------------------------------------------------

def _as_set(values, name):
    """
    Check and convert a list of elements into a Python set.

    Inputs:
        values (list): The elements (numbers or text).
        name (str):    Name for error messages.

    Returns:
        set: The elements.

    Raises:
        ToolboxError: If it is not a list of simple elements or is too big.
    """
    if not isinstance(values, (list, tuple, set)):
        raise ToolboxError(f"'{name}' must be a list of elements, e.g. [1, 2, 3].")
    if len(values) > MAX_SET_SIZE:
        raise ToolboxError(f"'{name}' can have at most {MAX_SET_SIZE} elements.")
    for v in values:
        if isinstance(v, (list, dict, set)):
            raise ToolboxError(f"Elements of '{name}' must be numbers or text, not {type(v).__name__}.")
    return set(values)


def _sorted(items):
    """
    Sort set elements for display (numbers before text when mixed).

    Inputs:
        items (iterable): Set elements.

    Returns:
        list: The elements in a stable order.
    """
    return sorted(items, key=lambda v: (isinstance(v, str), v if not isinstance(v, str) else 0, str(v)))


@operation("high", "Sets", "set_operations([1, 2, 3, 4], [3, 4, 5])")
def set_operations(a, b):
    """
    All the standard operations on two sets.

    Inputs:
        a (list): Elements of set A.
        b (list): Elements of set B.

    Returns:
        dict: {"union", "intersection", "a_minus_b", "b_minus_a",
               "symmetric_difference", "a_subset_of_b", "b_subset_of_a",
               "disjoint", "equal", "size_a", "size_b", "size_union"}
    """
    A, B = _as_set(a, "a"), _as_set(b, "b")
    return {"union": _sorted(A | B), "intersection": _sorted(A & B), "a_minus_b": _sorted(A - B),
            "b_minus_a": _sorted(B - A), "symmetric_difference": _sorted(A ^ B),
            "a_subset_of_b": A <= B, "b_subset_of_a": B <= A, "disjoint": not (A & B), "equal": A == B,
            "size_a": len(A), "size_b": len(B), "size_union": len(A | B)}


@operation("high", "Sets", "power_set(['a', 'b', 'c'])")
def power_set(a):
    """
    The power set: every subset of a set.

    Inputs:
        a (list): Elements of the set (at most 12).

    Returns:
        dict: {"subsets": [[], ["a"], ["b"], ["a", "b"], ...], "count": 8}
    """
    A = _sorted(_as_set(a, "a"))
    if len(A) > MAX_POWER_SET:
        raise ToolboxError(f"Power sets are limited to sets of {MAX_POWER_SET} elements (4096 subsets).")
    subsets = [list(c) for r in range(len(A) + 1) for c in itertools.combinations(A, r)]
    return {"subsets": subsets, "count": len(subsets)}


@operation("high", "Sets", "cartesian_product([1, 2], ['x', 'y'])")
def cartesian_product(a, b):
    """
    Cartesian product A × B: every ordered pair (a, b).

    Inputs:
        a (list): Elements of A.
        b (list): Elements of B.

    Returns:
        dict: {"pairs": [[1, "x"], [1, "y"], ...], "count": 4}
    """
    A, B = _sorted(_as_set(a, "a")), _sorted(_as_set(b, "b"))
    if len(A) * len(B) > MAX_PRODUCT:
        raise ToolboxError(f"The product would have more than {MAX_PRODUCT:,} pairs.")
    pairs = [[x, y] for x in A for y in B]
    return {"pairs": pairs, "count": len(pairs)}


@operation("high", "Sets", "set_complement([2, 4], [1, 2, 3, 4, 5])")
def set_complement(a, universal):
    """
    Complement of A within the universal set U: everything in U not in A.

    Inputs:
        a (list):         Elements of A.
        universal (list): Elements of U (must contain A).

    Returns:
        list: Elements of A′.
    """
    A, U = _as_set(a, "a"), _as_set(universal, "universal")
    if not A <= U:
        raise ToolboxError("A must be a subset of the universal set.")
    return _sorted(U - A)


@operation("high", "Sets", "venn_two(n_a=40, n_b=30, n_a_and_b=10, total=100)")
def venn_two(n_a, n_b, n_a_and_b, total=None):
    """
    Two-set Venn diagram counts: n(A ∪ B) = n(A) + n(B) − n(A ∩ B).

    Inputs:
        n_a (int):           Number in A.
        n_b (int):           Number in B.
        n_a_and_b (int):     Number in both.
        total (int | None):  Size of the universal set (to find "neither").

    Returns:
        dict: {"only_a", "only_b", "both", "a_or_b", "neither" (None if no total)}
    """
    for name, v in (("n_a", n_a), ("n_b", n_b), ("n_a_and_b", n_a_and_b)):
        integer(v, name, 0)
    if n_a_and_b > min(n_a, n_b):
        raise ToolboxError("n(A ∩ B) cannot be bigger than n(A) or n(B).")
    union = n_a + n_b - n_a_and_b
    neither = None
    if total is not None:
        integer(total, "total", union)
        neither = total - union
    return {"only_a": n_a - n_a_and_b, "only_b": n_b - n_a_and_b, "both": n_a_and_b, "a_or_b": union,
            "neither": neither}


@operation("high", "Sets", "venn_three(50, 40, 30, 15, 10, 12, 5, total=100)")
def venn_three(n_a, n_b, n_c, n_ab, n_bc, n_ac, n_abc, total=None):
    """
    Three-set Venn diagram counts by inclusion–exclusion:
    n(A∪B∪C) = n(A) + n(B) + n(C) − n(A∩B) − n(B∩C) − n(A∩C) + n(A∩B∩C).

    Inputs:
        n_a, n_b, n_c (int):     Numbers in A, B and C.
        n_ab, n_bc, n_ac (int):  Numbers in each pair (including those in all three).
        n_abc (int):             Number in all three.
        total (int | None):      Size of the universal set.

    Returns:
        dict: {"only_a", "only_b", "only_c", "only_a_and_b", "only_b_and_c",
               "only_a_and_c", "all_three", "union", "neither"}

    Raises:
        ToolboxError: If the numbers are inconsistent (a region would be negative).
    """
    values = dict(n_a=n_a, n_b=n_b, n_c=n_c, n_ab=n_ab, n_bc=n_bc, n_ac=n_ac, n_abc=n_abc)
    for name, v in values.items():
        integer(v, name, 0)
    regions = {
        "only_a_and_b": n_ab - n_abc, "only_b_and_c": n_bc - n_abc, "only_a_and_c": n_ac - n_abc,
        "all_three": n_abc,
    }
    regions["only_a"] = n_a - n_ab - n_ac + n_abc
    regions["only_b"] = n_b - n_ab - n_bc + n_abc
    regions["only_c"] = n_c - n_bc - n_ac + n_abc
    negative = [k for k, v in regions.items() if v < 0]
    if negative:
        raise ToolboxError(f"These counts are inconsistent: region(s) {', '.join(negative)} would be negative.")
    union = n_a + n_b + n_c - n_ab - n_bc - n_ac + n_abc
    neither = None
    if total is not None:
        integer(total, "total", union)
        neither = total - union
    return {**regions, "union": union, "neither": neither}


# ---------------------------------------------------------------------------
# Relations and functions
# ---------------------------------------------------------------------------

def _pairs(pairs, name="pairs"):
    """
    Check a list of ordered pairs.

    Inputs:
        pairs (list[list]): e.g. [[1, 2], [2, 3]].
        name (str):         Name for error messages.

    Returns:
        set[tuple]: The pairs as tuples.
    """
    if not isinstance(pairs, (list, tuple)) or len(pairs) > MAX_PRODUCT:
        raise ToolboxError(f"'{name}' must be a list of [a, b] pairs (at most {MAX_PRODUCT:,}).")
    result = set()
    for i, p in enumerate(pairs):
        if not isinstance(p, (list, tuple)) or len(p) != 2:
            raise ToolboxError(f"{name}[{i}] must be a pair [a, b].")
        if any(isinstance(v, (list, dict, set)) for v in p):
            raise ToolboxError(f"{name}[{i}] must contain numbers or text.")
        result.add(tuple(p))
    return result


@operation("high", "Relations and functions", "relation_properties([[1,1],[2,2],[3,3],[1,2],[2,1]], [1,2,3])")
def relation_properties(pairs, domain):
    """
    Properties of a relation R on a set: reflexive, symmetric, antisymmetric,
    transitive, equivalence relation (with its classes), partial order.

    Inputs:
        pairs (list[list]): The relation as ordered pairs [a, b] meaning a R b.
        domain (list):      The set the relation is on.

    Returns:
        dict: {"reflexive", "symmetric", "antisymmetric", "transitive",
               "equivalence_relation", "partial_order", "equivalence_classes" (or None),
               "counterexamples": {...}}
    """
    R = _pairs(pairs)
    D = _as_set(domain, "domain")
    if any(a not in D or b not in D for a, b in R):
        raise ToolboxError("Every element in the pairs must be in the domain.")
    counter = {}
    reflexive = all((a, a) in R for a in D)
    if not reflexive:
        counter["reflexive"] = f"({next(a for a in _sorted(D) if (a, a) not in R)}, same) missing"
    symmetric = all((b, a) in R for a, b in R)
    if not symmetric:
        a, b = next(p for p in R if (p[1], p[0]) not in R)
        counter["symmetric"] = f"({a}, {b}) is in R but ({b}, {a}) is not"
    antisymmetric = all(a == b or (b, a) not in R for a, b in R)
    transitive = True
    for a, b in R:
        for c, d in R:
            if b == c and (a, d) not in R:
                transitive = False
                counter["transitive"] = f"({a}, {b}) and ({b}, {d}) are in R but ({a}, {d}) is not"
                break
        if not transitive:
            break
    equivalence = reflexive and symmetric and transitive
    classes = None
    if equivalence:
        seen, classes = set(), []
        for a in _sorted(D):
            if a not in seen:
                cls = _sorted({b for b in D if (a, b) in R})
                seen.update(cls)
                classes.append(cls)
    return {"reflexive": reflexive, "symmetric": symmetric, "antisymmetric": antisymmetric,
            "transitive": transitive, "equivalence_relation": equivalence,
            "partial_order": reflexive and antisymmetric and transitive,
            "equivalence_classes": classes, "counterexamples": counter}


@operation("high", "Relations and functions", "function_properties([[1,'a'],[2,'b'],[3,'c']], [1,2,3], ['a','b','c'])")
def function_properties(pairs, domain, codomain):
    """
    Check whether a set of pairs is a function from a domain to a codomain,
    and whether it is one-one (injective), onto (surjective) or bijective.

    Inputs:
        pairs (list[list]): Ordered pairs [x, f(x)].
        domain (list):      The domain.
        codomain (list):    The codomain.

    Returns:
        dict: {"is_function", "one_one", "onto", "bijective", "range",
               "inverse" (pairs, only if bijective), "reason"}
    """
    F = _pairs(pairs)
    D, C = _as_set(domain, "domain"), _as_set(codomain, "codomain")
    images = {}
    for x, y in F:
        images.setdefault(x, set()).add(y)
    reason = ""
    if any(x not in D or y not in C for x, y in F):
        reason = "some pairs use values outside the domain or codomain"
    elif set(images) != D:
        reason = f"{_sorted(D - set(images))} have no image"
    elif any(len(v) > 1 for v in images.values()):
        reason = "an element has more than one image"
    if reason:
        return {"is_function": False, "one_one": None, "onto": None, "bijective": None, "range": None,
                "inverse": None, "reason": reason}
    values = [next(iter(v)) for v in images.values()]
    one_one = len(set(values)) == len(values)
    onto = set(values) == C
    return {"is_function": True, "one_one": one_one, "onto": onto, "bijective": one_one and onto,
            "range": _sorted(set(values)),
            "inverse": [[y, x] for x, y in sorted(F, key=str)] if one_one and onto else None,
            "reason": "every domain element has exactly one image"}


@operation("high", "Relations and functions", "compose_functions('x^2 + 1', '2x - 3')")
def compose_functions(f, g, variable="x"):
    """
    Composite functions (f∘g)(x) = f(g(x)) and (g∘f)(x) = g(f(x)).

    Inputs:
        f (str):        f(x), e.g. "x^2 + 1".
        g (str):        g(x), e.g. "2x - 3".
        variable (str): The variable. Default "x".

    Returns:
        dict: {"f_of_g": "4x^2 - 12x + 10", "g_of_f": "2x^2 - 1"}
    """
    sp = sympy()
    x = symbol(variable)
    F, G = parse_expression(f), parse_expression(g)
    return {"f_of_g": pretty(sp.expand(F.subs(x, G))), "g_of_f": pretty(sp.expand(G.subs(x, F)))}


@operation("high", "Relations and functions", "inverse_function('(2x + 3)/(x - 1)')")
@time_limited()
def inverse_function(expression, variable="x"):
    """
    Inverse of a function y = f(x), found by swapping x and y and solving.

    Inputs:
        expression (str): f(x), e.g. "(2x + 3)/(x - 1)" or "x^3 + 2".
        variable (str):   The variable. Default "x".

    Returns:
        dict: {"inverse": "(x + 3)/(x - 2)", "branches": [...]}  - several
              branches when f is not one-one (e.g. x^2 gives ±sqrt(x)).

    Raises:
        ToolboxError: If no inverse can be found.
    """
    sp = sympy()
    x = symbol(variable)
    y = sp.Symbol("y_inverse_helper")
    f = parse_expression(expression)
    solutions = sp.solve(sp.Eq(y, f), x)
    if not solutions:
        raise ToolboxError("Could not find an inverse for this function.")
    branches = [pretty(sp.simplify(s.subs(y, x))) for s in solutions]
    return {"inverse": branches[0], "branches": branches,
            "note": "f is not one-one, so each branch is an inverse on part of the domain." if len(branches) > 1 else ""}


@operation("high", "Relations and functions", "domain_and_range('sqrt(x - 2)')")
@time_limited()
def domain_and_range(expression, variable="x"):
    """
    Domain (where a real function is defined) and range (its possible values).

    Inputs:
        expression (str): f(x), e.g. "sqrt(x - 2)", "1/(x^2 - 4)", "log(x)".
        variable (str):   The variable. Default "x".

    Returns:
        dict: {"domain": "[2, ∞)", "range": "[0, ∞)"}
    """
    sp = sympy()
    from sympy.calculus.util import continuous_domain, function_range
    x = sp.Symbol(text(variable, "variable"), real=True)
    f = parse_expression(expression).subs(sp.Symbol(variable), x)
    domain = continuous_domain(f, x, sp.S.Reals)
    try:
        value_range = set_to_text(function_range(f, x, domain))
    except (NotImplementedError, ValueError):
        value_range = "could not be determined automatically"
    return {"domain": set_to_text(domain), "range": value_range}


# ---------------------------------------------------------------------------
# Logic
# ---------------------------------------------------------------------------

_LOGIC_TOKEN = re.compile(r"\s*(<->|<=>|->|=>|⇔|⇒|→|↔|¬|∧|∨|~|&|\||\(|\)|[A-Za-z][A-Za-z0-9_]*)")
_WORD_OPERATORS = {"not": "not", "and": "and", "or": "or", "xor": "xor", "implies": "implies",
                   "iff": "iff", "then": "implies"}
_SYMBOL_OPERATORS = {"~": "not", "¬": "not", "&": "and", "∧": "and", "|": "or", "∨": "or",
                     "->": "implies", "=>": "implies", "⇒": "implies", "→": "implies",
                     "<->": "iff", "<=>": "iff", "⇔": "iff", "↔": "iff"}


def _tokenise_logic(formula):
    """
    Split a logic formula into tokens.

    Inputs:
        formula (str): e.g. "p and not q -> r".

    Returns:
        list[str]: Tokens, with every operator normalised to a word
                   (not, and, or, xor, implies, iff), brackets, and names.

    Raises:
        ToolboxError: If the formula has characters that are not allowed.
    """
    raw = text(formula, "formula")
    if len(raw) > 500:
        raise ToolboxError("The formula is too long (max 500 characters).")
    tokens, position = [], 0
    while position < len(raw):
        match = _LOGIC_TOKEN.match(raw, position)
        if not match:
            if raw[position:].strip() == "":
                break
            raise ToolboxError(f"Unexpected character '{raw[position]}' in the logic formula.")
        token = match.group(1)
        position = match.end()
        lower = token.lower()
        if token in _SYMBOL_OPERATORS:
            tokens.append(_SYMBOL_OPERATORS[token])
        elif lower in _WORD_OPERATORS:
            tokens.append(_WORD_OPERATORS[lower])
        elif lower in ("if",):
            continue  # "if p then q" -> p implies q
        else:
            tokens.append(token)
    return tokens


class _LogicParser:
    """
    Recursive-descent parser turning logic tokens into a SymPy Boolean
    expression. Precedence (weakest to strongest): iff, implies (right
    associative), or, xor, and, not.

    Inputs:
        tokens (list[str]): Output of _tokenise_logic().

    Output:
        .parse() returns the SymPy expression; .variables holds the symbols.
    """

    def __init__(self, tokens):
        """
        Start parsing a token list.

        Inputs:
            tokens (list[str]): Tokens from _tokenise_logic().

        Returns:
            None.
        """
        self.tokens = tokens
        self.position = 0
        self.variables = {}

    def peek(self):
        """
        Look at the next token without consuming it.

        Inputs:
            None.

        Returns:
            str | None: The next token (None at the end).
        """
        return self.tokens[self.position] if self.position < len(self.tokens) else None

    def take(self, expected=None):
        """
        Consume the next token.

        Inputs:
            expected (str | None): If given, the token must equal this.

        Returns:
            str: The token.
        """
        token = self.peek()
        if token is None or (expected and token != expected):
            raise ToolboxError(f"Logic formula error: expected '{expected or 'more'}' "
                               f"but found '{token or 'the end'}'.")
        self.position += 1
        return token

    def parse(self):
        """
        Parse the whole token list.

        Inputs:
            None (uses the tokens given to the parser).

        Returns:
            sympy.Basic: The Boolean expression.
        """
        if not self.tokens:
            raise ToolboxError("The logic formula is empty.")
        result = self.iff()
        if self.peek() is not None:
            raise ToolboxError(f"Logic formula error: unexpected '{self.peek()}'.")
        return result

    def iff(self):
        """
        Parse 'a iff b' (lowest precedence).

        Inputs:
            None (reads the next tokens).

        Returns:
            sympy.Basic: The parsed expression.
        """
        left = self.implies()
        while self.peek() == "iff":
            self.take()
            left = sympy().Equivalent(left, self.implies())
        return left

    def implies(self):
        """
        Parse 'a implies b' (right associative).

        Inputs:
            None (reads the next tokens).

        Returns:
            sympy.Basic: The parsed expression.
        """
        left = self.disjunction()
        if self.peek() == "implies":
            self.take()
            return sympy().Implies(left, self.implies())
        return left

    def disjunction(self):
        """
        Parse 'a or b'.

        Inputs:
            None (reads the next tokens).

        Returns:
            sympy.Basic: The parsed expression.
        """
        left = self.exclusive()
        while self.peek() == "or":
            self.take()
            left = sympy().Or(left, self.exclusive())
        return left

    def exclusive(self):
        """
        Parse 'a xor b'.

        Inputs:
            None (reads the next tokens).

        Returns:
            sympy.Basic: The parsed expression.
        """
        left = self.conjunction()
        while self.peek() == "xor":
            self.take()
            left = sympy().Xor(left, self.conjunction())
        return left

    def conjunction(self):
        """
        Parse 'a and b'.

        Inputs:
            None (reads the next tokens).

        Returns:
            sympy.Basic: The parsed expression.
        """
        left = self.negation()
        while self.peek() == "and":
            self.take()
            left = sympy().And(left, self.negation())
        return left

    def negation(self):
        """
        Parse 'not a', brackets, True/False and variable names (highest precedence).

        Inputs:
            None (reads the next tokens).

        Returns:
            sympy.Basic: The parsed expression.
        """
        sp = sympy()
        token = self.peek()
        if token == "not":
            self.take()
            return sp.Not(self.negation())
        if token == "(":
            self.take()
            inner = self.iff()
            self.take(")")
            return inner
        if token is None or token in ("and", "or", "xor", "implies", "iff", ")"):
            raise ToolboxError(f"Logic formula error: expected a statement but found '{token or 'the end'}'.")
        self.take()
        if token.lower() in ("true", "t"):
            return sp.true
        if token.lower() in ("false", "f"):
            return sp.false
        if token not in self.variables:
            if len(self.variables) >= MAX_LOGIC_VARIABLES:
                raise ToolboxError(f"At most {MAX_LOGIC_VARIABLES} different variables are allowed.")
            self.variables[token] = sp.Symbol(token)
        return self.variables[token]


def parse_logic(formula):
    """
    Safely parse a logic formula.

    Inputs:
        formula (str): e.g. "(p -> q) and p -> q".

    Returns:
        tuple[sympy.Basic, list[sympy.Symbol]]: (expression, variables in name order)
    """
    parser = _LogicParser(_tokenise_logic(formula))
    expression = parser.parse()
    return expression, sorted(parser.variables.values(), key=lambda s: s.name)


def _logic_text(expression):
    """
    Write a SymPy Boolean expression with readable symbols.

    Inputs:
        expression (sympy.Basic): The expression.

    Returns:
        str: e.g. "(p ∧ q) → r".
    """
    from sympy.printing.str import StrPrinter
    written = StrPrinter().doprint(expression)
    written = re.sub(r"Implies\(([^,()]+), ([^()]+)\)", r"(\1 → \2)", written)
    written = re.sub(r"Equivalent\(([^,()]+), ([^()]+)\)", r"(\1 ↔ \2)", written)
    return written.replace("&", "∧").replace("|", "∨").replace("~", "¬")


@operation("high", "Mathematical reasoning and logic", "truth_table('p and q -> r')")
def truth_table(formula):
    """
    Truth table of a logic formula.

    Inputs:
        formula (str): e.g. "p and q -> r", "not (p or q) iff (not p and not q)".

    Returns:
        dict: {"variables": ["p", "q", "r"], "rows": [{"p": True, "q": True,
               "r": True, "result": True}, ...], "true_count": 7, "classification": str}
    """
    expression, variables = parse_logic(formula)
    rows = []
    for values in itertools.product([True, False], repeat=len(variables)):
        assignment = dict(zip(variables, values))
        result = bool(expression.subs(assignment)) if variables else bool(expression)
        rows.append({**{v.name: val for v, val in assignment.items()}, "result": result})
    trues = sum(r["result"] for r in rows)
    kind = "tautology" if trues == len(rows) else ("contradiction" if trues == 0 else "contingency")
    return {"variables": [v.name for v in variables], "rows": rows, "true_count": trues, "classification": kind}


@operation("high", "Mathematical reasoning and logic", "classify_formula('p or not p')")
def classify_formula(formula):
    """
    Is a logic formula a tautology (always true), a contradiction (always
    false) or a contingency (sometimes true)?

    Inputs:
        formula (str): The formula.

    Returns:
        dict: {"classification": "tautology", "satisfiable": True,
               "example_making_true": {...} | None, "example_making_false": {...} | None}
    """
    from sympy.logic.inference import satisfiable
    expression, _ = parse_logic(formula)
    make_true = satisfiable(expression)
    make_false = satisfiable(sympy().Not(expression))

    def readable(model):
        """
        Turn a SymPy model into {variable: True/False}.

        Inputs:
            model (dict | False): A satisfying assignment, or False.

        Returns:
            dict | None: The assignment, or None.
        """
        return {str(k): bool(v) for k, v in model.items()} if model else None

    kind = "contradiction" if not make_true else ("tautology" if not make_false else "contingency")
    return {"classification": kind, "satisfiable": bool(make_true),
            "example_making_true": readable(make_true), "example_making_false": readable(make_false)}


@operation("high", "Mathematical reasoning and logic", "are_equivalent('p -> q', 'not q -> not p')")
def are_equivalent(formula1, formula2):
    """
    Check whether two logic formulas are logically equivalent (same truth
    value in every case).

    Inputs:
        formula1 (str): First formula.
        formula2 (str): Second formula.

    Returns:
        dict: {"equivalent": True, "counterexample": None | {...}}
    """
    from sympy.logic.inference import satisfiable
    sp = sympy()
    a, _ = parse_logic(formula1)
    b, _ = parse_logic(formula2)
    difference = satisfiable(sp.Xor(a, b))
    return {"equivalent": not difference,
            "counterexample": {str(k): bool(v) for k, v in difference.items()} if difference else None}


@operation("high", "Mathematical reasoning and logic", "simplify_logic_formula('(p and q) or (p and not q)')")
def simplify_logic_formula(formula):
    """
    Simplify a logic formula to an equivalent shorter one.

    Inputs:
        formula (str): e.g. "(p and q) or (p and not q)".

    Returns:
        dict: {"simplified": "p"}
    """
    from sympy.logic.boolalg import simplify_logic
    expression, variables = parse_logic(formula)
    if len(variables) > 8:
        raise ToolboxError("Simplification is limited to 8 variables.")
    return {"simplified": _logic_text(simplify_logic(expression))}


@operation("high", "Mathematical reasoning and logic", "to_normal_form('p -> (q and r)', 'cnf')")
def to_normal_form(formula, form="cnf"):
    """
    Conjunctive normal form (an AND of ORs) or disjunctive normal form
    (an OR of ANDs) of a logic formula.

    Inputs:
        formula (str): The formula.
        form (str):    "cnf" or "dnf". Default "cnf".

    Returns:
        dict: {"form": "cnf", "result": "(q ∨ ¬p) ∧ (r ∨ ¬p)"}
    """
    from sympy.logic.boolalg import to_cnf, to_dnf
    expression, variables = parse_logic(formula)
    if form not in ("cnf", "dnf"):
        raise ToolboxError("'form' must be 'cnf' or 'dnf'.")
    if len(variables) > 8:
        raise ToolboxError("Normal forms are limited to 8 variables.")
    converter = to_cnf if form == "cnf" else to_dnf
    return {"form": form, "result": _logic_text(converter(expression, simplify=True))}


@operation("high", "Mathematical reasoning and logic", "conditional_forms('it rains', 'the ground is wet')")
def conditional_forms(hypothesis, conclusion):
    """
    The four related forms of a conditional statement "if p then q".

    Inputs:
        hypothesis (str): p, e.g. "it rains".
        conclusion (str): q, e.g. "the ground is wet".

    Returns:
        dict: {"statement", "converse", "inverse", "contrapositive",
               "equivalent_to_statement": "contrapositive",
               "equivalent_to_converse": "inverse"}
    """
    p, q = text(hypothesis, "hypothesis"), text(conclusion, "conclusion")
    return {"statement": f"If {p}, then {q}.", "converse": f"If {q}, then {p}.",
            "inverse": f"If not ({p}), then not ({q}).", "contrapositive": f"If not ({q}), then not ({p}).",
            "equivalent_to_statement": "contrapositive", "equivalent_to_converse": "inverse"}


@operation("high", "Mathematical reasoning and logic", "check_quantifier('x^2 >= x', [0, 1, 2, 0.5], 'all')")
def check_quantifier(condition, domain, quantifier="all", variable="x"):
    """
    Check "for all x in D, condition" or "there exists x in D such that
    condition" over a finite set of values.

    Inputs:
        condition (str):  An inequality or equation in the variable, e.g.
                          "x^2 >= x" or "x^2 = 4".
        domain (list):    The values to check (numbers, at most 10,000).
        quantifier (str): "all" (∀) or "exists" (∃). Default "all".
        variable (str):   The variable. Default "x".

    Returns:
        dict: {"quantifier": "all", "result": False, "witnesses": [...],
               "counterexamples": [0.5]}
    """
    sp = sympy()
    if quantifier not in ("all", "exists"):
        raise ToolboxError("'quantifier' must be 'all' or 'exists'.")
    if not isinstance(domain, (list, tuple)) or not domain or len(domain) > 10_000:
        raise ToolboxError("'domain' must be a non-empty list of up to 10,000 numbers.")
    x = symbol(variable)
    if any(op in condition for op in ("<", ">", "≤", "≥")):
        relation = parse_relation(condition)
    else:
        relation = sp.Eq(*parse_equation(condition))
    holds, fails = [], []
    for value in domain:
        try:
            truth = bool(relation.subs(x, sp.nsimplify(value)))
        except TypeError:
            raise ToolboxError("The condition must use only the variable and numbers.")
        (holds if truth else fails).append(value)
    result = not fails if quantifier == "all" else bool(holds)
    return {"quantifier": quantifier, "result": result, "witnesses": holds[:50], "counterexamples": fails[:50]}
