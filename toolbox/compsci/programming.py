"""
toolbox/compsci/programming.py

Programming, programming languages and software engineering (the study roadmap's high-school and university
stages). Each group name below is a roadmap group of the calculator's stage:

High school
    Programming:                  python_code_check (static checks: syntax, structure, complexity, common
                                  mistakes), recursion_trace (call trees of classic recursive functions)
    Object-oriented programming:  class_hierarchy (classes, inheritance, overriding, Python's C3 method order)
University
    Programming:                  struct_layout (C struct sizes, alignment and padding)
    Programming languages:        expression_parser (tokens, shunting-yard, postfix, prefix, syntax tree),
                                  first_follow_sets (FIRST and FOLLOW sets, the LL(1) table and its conflicts)
    Software engineering:         cocomo_estimate (Boehm's basic COCOMO), semantic_version (SemVer 2.0 order,
                                  bumps and ranges such as ^1.2.0)

Code given to python_code_check and class_hierarchy is only parsed with Python's ast module - it is never run.
"""

import ast
import builtins
import re

from ..errors import ToolboxError
from ._base import cs_operation, integer, limited_text, number, pick, positive, text, tidy

# ---------------------------------------------------------------------------- python_code_check

BUILTIN_NAMES = set(dir(builtins)) | {"__name__", "__file__", "__doc__", "__builtins__", "__spec__"}
BRANCHES = (ast.If, ast.For, ast.AsyncFor, ast.While, ast.ExceptHandler, ast.IfExp, ast.Assert, ast.comprehension,
            ast.match_case)


def _complexity(node):
    """
    McCabe cyclomatic complexity of a function: 1 + the number of decision points.

    Inputs:
        node (ast.AST): The function's node.

    Returns:
        int: The complexity.
    """
    count = 1
    for child in ast.walk(node):
        if isinstance(child, BRANCHES):
            count += 1
            if isinstance(child, ast.comprehension):
                count += len(child.ifs)
        elif isinstance(child, ast.BoolOp):
            count += len(child.values) - 1
    return count


def _depth(node, level=0):
    """
    The deepest nesting of blocks (if, for, while, with, try, def) inside a node.

    Inputs:
        node (ast.AST): The node.
        level (int):    The current depth.

    Returns:
        int: The deepest level.
    """
    blocks = (ast.If, ast.For, ast.AsyncFor, ast.While, ast.With, ast.AsyncWith, ast.Try, ast.FunctionDef,
              ast.AsyncFunctionDef, ast.ClassDef, ast.Match)
    deepest = level
    for child in ast.iter_child_nodes(node):
        deepest = max(deepest, _depth(child, level + 1 if isinstance(child, blocks) else level))
    return deepest


def _bound_names(tree):
    """
    Every name the program defines anywhere: assignments, parameters, imports, functions, classes, loop and with
    targets, exception names, comprehension variables and global/nonlocal declarations.

    Inputs:
        tree (ast.AST): The parsed program.

    Returns:
        set[str]: The names.
    """
    names = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Name) and isinstance(node.ctx, (ast.Store, ast.Del)):
            names.add(node.id)
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            names.add(node.name)
        elif isinstance(node, ast.arg):
            names.add(node.arg)
        elif isinstance(node, (ast.Import, ast.ImportFrom)):
            for alias in node.names:
                names.add((alias.asname or alias.name).split(".")[0])
        elif isinstance(node, ast.ExceptHandler) and node.name:
            names.add(node.name)
        elif isinstance(node, (ast.Global, ast.Nonlocal)):
            names.update(node.names)
        elif isinstance(node, (ast.MatchAs, ast.MatchStar)) and node.name:
            names.add(node.name)
    return names


@cs_operation("high", "Programming", 'python_code_check("def area(r):\\n    return 3.14 * r * r\\n\\nprint(area(2))")')
def python_code_check(code):
    """
    Check a Python program without running it: syntax errors with the line and a hint, its functions (parameters,
    docstring, recursion, cyclomatic complexity), classes, imports, loops and nesting depth, and common mistakes -
    names used but never defined, unused imports, bare except, mutable default arguments, comparing with == None
    and built-in names such as list or str reused as variables.

    Inputs:
        code (str): The program (up to 50,000 characters).

    Returns:
        dict: {"valid", "error" (for a syntax error), "lines", "functions", "classes", "imports", "loops",
        "max nesting", "warnings"}.
    """
    source = limited_text(code, "code", 50_000, strip=False)
    try:
        tree = ast.parse(source)
    except SyntaxError as error:
        hint = ("check for a missing colon, bracket or quote on this line or the one before"
                if "never closed" in str(error.msg) or "expected" in str(error.msg) else
                "check the indentation: use 4 spaces per level" if isinstance(error, IndentationError) else
                "read the line carefully: the problem is at or just before the marked position")
        return {"valid": False, "error": {"type": type(error).__name__, "message": error.msg, "line": error.lineno,
                                           "column": error.offset, "text": (error.text or "").rstrip(), "hint": hint}}
    except (ValueError, RecursionError, MemoryError) as error:
        raise ToolboxError(f"The code cannot be read: {type(error).__name__}: {error}")
    warnings, functions, classes, imports = [], [], [], []
    bound = _bound_names(tree)
    used_names = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load)}
    attribute_roots = {n.value.id for n in ast.walk(tree) if isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name)}
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            calls_itself = any(isinstance(c, ast.Call) and isinstance(c.func, ast.Name) and c.func.id == node.name
                               for c in ast.walk(node))
            params = [a.arg for a in node.args.posonlyargs + node.args.args + node.args.kwonlyargs]
            if node.args.vararg:
                params.append("*" + node.args.vararg.arg)
            if node.args.kwarg:
                params.append("**" + node.args.kwarg.arg)
            functions.append({"name": node.name, "line": node.lineno, "parameters": params,
                              "docstring": ast.get_docstring(node) is not None, "recursive": calls_itself,
                              "returns a value": any(isinstance(r, ast.Return) and r.value is not None
                                                     for r in ast.walk(node)),
                              "cyclomatic complexity": _complexity(node)})
            for default in node.args.defaults + node.args.kw_defaults:
                if isinstance(default, (ast.List, ast.Dict, ast.Set)):
                    warnings.append(f"line {node.lineno}: {node.name}() has a mutable default argument - it is "
                                    "shared between calls; use None and create it inside")
            if _complexity(node) > 10:
                warnings.append(f"line {node.lineno}: {node.name}() is complex (complexity {_complexity(node)} > 10) "
                                "- consider splitting it")
        elif isinstance(node, ast.ClassDef):
            classes.append({"name": node.name, "line": node.lineno,
                            "bases": [ast.unparse(b) for b in node.bases],
                            "methods": [m.name for m in node.body if isinstance(m, (ast.FunctionDef, ast.AsyncFunctionDef))]})
        elif isinstance(node, ast.Import):
            imports += [a.name for a in node.names]
        elif isinstance(node, ast.ImportFrom):
            imports += [f"{node.module or '.'}.{a.name}" for a in node.names]
        elif isinstance(node, ast.ExceptHandler) and node.type is None:
            warnings.append(f"line {node.lineno}: bare 'except:' also catches Ctrl+C and typos - name the error")
        elif isinstance(node, ast.Compare):
            for op, right in zip(node.ops, node.comparators):
                if isinstance(op, (ast.Eq, ast.NotEq)) and isinstance(right, ast.Constant) and right.value is None:
                    warnings.append(f"line {node.lineno}: compare with None using 'is' / 'is not', not == / !=")
        elif isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store) and node.id in BUILTIN_NAMES \
                and not node.id.startswith("__"):
            warnings.append(f"line {node.lineno}: '{node.id}' hides the built-in {node.id}()")
    for name in sorted(used_names - bound - BUILTIN_NAMES):
        line = next(n.lineno for n in ast.walk(tree) if isinstance(n, ast.Name) and n.id == name)
        warnings.append(f"line {line}: '{name}' is used but never defined (NameError when that line runs)")
    for node in ast.walk(tree):
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            for alias in node.names:
                name = (alias.asname or alias.name).split(".")[0]
                if alias.name != "*" and name not in used_names | attribute_roots:
                    warnings.append(f"line {node.lineno}: '{name}' is imported but never used")
    loops = sum(isinstance(n, (ast.For, ast.While, ast.AsyncFor)) for n in ast.walk(tree))
    return {"valid": True, "lines": len(source.splitlines()), "functions": functions, "classes": classes,
            "imports": imports, "loops": loops, "max nesting": _depth(tree),
            "warnings": sorted(set(warnings), key=lambda w: int(re.match(r"line (\d+)", w).group(1)))}


# ---------------------------------------------------------------------------- recursion_trace

@cs_operation("high", "Programming", 'recursion_trace("fibonacci", 5)')
def recursion_trace(function, n, second=None, memoise=False):
    """
    Trace a classic recursive function call by call: the call tree, how many calls it makes, the deepest the
    call stack goes, and the result. Shows why naive Fibonacci is slow and how memoisation fixes it.

    Inputs:
        function (str):      factorial, fibonacci, hanoi (moves for n discs), power (n to the power second, by
                             halving), sum_digits, gcd (Euclid, with second), binary_strings (all n-bit strings).
        n (int):             The argument (kept small so the tree is readable).
        second (int | None): The second argument for power and gcd.
        memoise (bool):      Remember results already worked out (fibonacci).

    Returns:
        dict: {"result", "calls", "max depth", "tree" (first 200 lines), "note"}.
    """
    name = pick(["factorial", "fibonacci", "hanoi", "power", "sum_digits", "gcd", "binary_strings"], function,
                "function")
    limits = {"factorial": 200, "fibonacci": 25 if not memoise else 500, "hanoi": 16, "power": 10 ** 6,
              "sum_digits": 10 ** 30, "gcd": 10 ** 18, "binary_strings": 12}
    k = integer(n, "n", 0, limits[name])
    lines, stats, memo, moves = [], {"calls": 0, "depth": 0}, {}, []

    def note(depth, label):
        """
        Record one call in the tree.

        Inputs:
            depth (int):  How deep the call is.
            label (str):  The call, e.g. "fib(3)".

        Returns:
            None.
        """
        stats["calls"] += 1
        stats["depth"] = max(stats["depth"], depth + 1)
        if stats["calls"] > 200_000:
            raise ToolboxError("That makes more than 200,000 calls; try a smaller n.")
        if len(lines) < 200:
            lines.append("  " * depth + label)

    def fact(x, d):
        """
        x! recursively.

        Inputs:
            x (int): The number.
            d (int): Call depth.

        Returns:
            int: x!.
        """
        note(d, f"factorial({x})")
        return 1 if x <= 1 else x * fact(x - 1, d + 1)

    def fib(x, d):
        """
        The x-th Fibonacci number recursively (optionally memoised).

        Inputs:
            x (int): The index.
            d (int): Call depth.

        Returns:
            int: F(x).
        """
        note(d, f"fib({x})" + (" (remembered)" if memoise and x in memo else ""))
        if memoise and x in memo:
            return memo[x]
        value = x if x < 2 else fib(x - 1, d + 1) + fib(x - 2, d + 1)
        if memoise:
            memo[x] = value
        return value

    def hanoi(discs, source, target, spare, d):
        """
        Move a tower of discs (Towers of Hanoi).

        Inputs:
            discs (int):  Discs to move.
            source, target, spare (str): Peg names.
            d (int):      Call depth.

        Returns:
            None.
        """
        note(d, f"hanoi({discs}, {source}→{target})")
        if discs == 0:
            return
        hanoi(discs - 1, source, spare, target, d + 1)
        moves.append(f"disc {discs}: {source} → {target}")
        hanoi(discs - 1, spare, target, source, d + 1)

    def power(base, exponent, d):
        """
        base ** exponent by repeated halving (fast exponentiation).

        Inputs:
            base (int):     The base.
            exponent (int): The exponent.
            d (int):        Call depth.

        Returns:
            int: The power.
        """
        note(d, f"power({base}, {exponent})")
        if exponent == 0:
            return 1
        half = power(base, exponent // 2, d + 1)
        return half * half * (base if exponent % 2 else 1)

    def digits(x, d):
        """
        The sum of x's digits recursively.

        Inputs:
            x (int): The number.
            d (int): Call depth.

        Returns:
            int: The digit sum.
        """
        note(d, f"sum_digits({x})")
        return x if x < 10 else x % 10 + digits(x // 10, d + 1)

    def gcd(a, b, d):
        """
        Euclid's algorithm recursively.

        Inputs:
            a, b (int): The numbers.
            d (int):    Call depth.

        Returns:
            int: Their greatest common divisor.
        """
        note(d, f"gcd({a}, {b})")
        return a if b == 0 else gcd(b, a % b, d + 1)

    def strings(prefix, left, d, out):
        """
        Every binary string of a length, by choosing each bit in turn (backtracking).

        Inputs:
            prefix (str): The bits chosen so far.
            left (int):   Bits still to choose.
            d (int):      Call depth.
            out (list):   Collects the finished strings.

        Returns:
            None.
        """
        note(d, f"build('{prefix}')")
        if left == 0:
            out.append(prefix)
            return
        strings(prefix + "0", left - 1, d + 1, out)
        strings(prefix + "1", left - 1, d + 1, out)

    extra = {}
    if name == "factorial":
        result = fact(k, 0)
        notes = "one call per number: n + 1 calls, depth n + 1 - linear, O(n)"
    elif name == "fibonacci":
        result = fib(k, 0)
        notes = ("memoised: each value is worked out once, so about 2n calls - O(n)" if memoise else
                 "each call makes two more, so the calls grow like 1.618^n - O(2^n); try memoise=True")
    elif name == "hanoi":
        hanoi(k, "A", "C", "B", 0)
        result = len(moves)
        extra["moves"] = moves[:64]
        notes = f"2^{k} - 1 = {2 ** k - 1} moves are needed - the minimum possible"
    elif name == "power":
        exponent = integer(second, "second", 0, 10 ** 6) if second is not None else 2
        result = power(k, exponent, 0)
        if abs(result) > 10 ** 300:
            result = f"{str(result)[:20]}... ({len(str(result))} digits)"
        notes = "the exponent halves each call, so only about log2(exponent) calls - O(log n)"
    elif name == "sum_digits":
        result = digits(k, 0)
        notes = "one call per digit"
    elif name == "gcd":
        result = gcd(k, integer(second, "second", 0, 10 ** 18) if second is not None else 0, 0)
        notes = "Euclid's algorithm needs at most about 5 × (digits of the smaller number) calls"
    else:
        out = []
        strings("", k, 0, out)
        result = out[:64]
        extra["count"] = len(out)
        notes = f"a binary tree of choices: 2^{k} strings from 2^{k + 1} - 1 calls"
    return {"function": name, "result": result, "calls": stats["calls"], "max depth": stats["depth"],
            "tree": lines, **extra, "note": notes}


# ---------------------------------------------------------------------------- class_hierarchy

def _c3(name, parents, cache):
    """
    Python's C3 linearisation (the method resolution order) of a class.

    Inputs:
        name (str):     The class.
        parents (dict): Class -> list of base class names.
        cache (dict):   Already computed orders.

    Returns:
        list[str]: The order, starting with the class and ending with object.

    Raises:
        ToolboxError: If no consistent order exists (Python would raise TypeError).
    """
    if name in cache:
        return cache[name]
    bases = parents.get(name, [])
    if not bases:
        cache[name] = [name] if name == "object" else [name, "object"]
        return cache[name]
    sequences = [list(_c3(b, parents, cache)) for b in bases] + [list(bases)]
    order = [name]
    while any(sequences):
        sequences = [s for s in sequences if s]
        for seq in sequences:
            head = seq[0]
            if not any(head in other[1:] for other in sequences):
                break
        else:
            raise ToolboxError(f"Cannot create a consistent method resolution order for {name} (bases "
                               f"{', '.join(bases)}) - Python would refuse this class.")
        order.append(head)
        for seq in sequences:
            if seq and seq[0] == head:
                seq.pop(0)
    cache[name] = order
    return order


@cs_operation("high", "Object-oriented programming",
              'class_hierarchy("class Animal:\\n    def speak(self): pass\\nclass Dog(Animal):\\n    def speak(self): pass")')
def class_hierarchy(code):
    """
    The classes in Python code and how they relate: each class's bases, methods, attributes set on self, which
    methods it overrides or inherits, and its method resolution order (C3, the order Python searches for a
    method - also for multiple inheritance). The code is parsed, never run.

    Inputs:
        code (str): Python code with class definitions.

    Returns:
        dict: {"classes": {name: {"bases", "methods", "attributes", "overrides", "inherits", "mro"}}, "tree"}.
    """
    source = limited_text(code, "code", 50_000, strip=False)
    try:
        tree = ast.parse(source)
    except SyntaxError as error:
        raise ToolboxError(f"Syntax error on line {error.lineno}: {error.msg}")
    defined = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef):
            methods = [m.name for m in node.body if isinstance(m, (ast.FunctionDef, ast.AsyncFunctionDef))]
            attributes = sorted({t.attr for m in node.body if isinstance(m, (ast.FunctionDef, ast.AsyncFunctionDef))
                                 for t in ast.walk(m) if isinstance(t, ast.Attribute) and isinstance(t.ctx, ast.Store)
                                 and isinstance(t.value, ast.Name) and t.value.id == "self"})
            class_vars = [t.id for s in node.body if isinstance(s, (ast.Assign, ast.AnnAssign))
                          for t in (s.targets if isinstance(s, ast.Assign) else [s.target]) if isinstance(t, ast.Name)]
            defined[node.name] = {"bases": [ast.unparse(b) for b in node.bases if ast.unparse(b) != "object"],
                                  "methods": methods, "attributes": attributes, "class variables": class_vars,
                                  "line": node.lineno}
    if not defined:
        raise ToolboxError("No class definitions found.")
    parents = {name: info["bases"] for name, info in defined.items()}
    cache, result = {}, {}
    for name, info in defined.items():
        mro = _c3(name, parents, cache)
        inherited, overrides = {}, []
        for method in info["methods"]:
            if any(method in defined.get(c, {}).get("methods", []) for c in mro[1:]) and not method.startswith("__"):
                overrides.append(method)
        for ancestor in mro[1:]:
            for method in defined.get(ancestor, {}).get("methods", []):
                if method not in info["methods"] and method not in inherited:
                    inherited[method] = ancestor
        result[name] = {**info, "overrides": overrides, "inherits": inherited, "mro": mro,
                        "external bases": [b for b in info["bases"] if b not in defined]}
    children = {}
    for name, info in defined.items():
        for base in info["bases"] or ["object"]:
            children.setdefault(base, []).append(name)
    lines = []

    def draw(name, depth, seen):
        """
        Draw the inheritance tree as indented lines.

        Inputs:
            name (str):  The class.
            depth (int): The indentation level.
            seen (set):  Classes already drawn on this path.

        Returns:
            None.
        """
        lines.append("  " * depth + name)
        for child in children.get(name, []):
            if child not in seen:
                draw(child, depth + 1, seen | {child})

    roots = sorted({b for info in defined.values() for b in (info["bases"] or ["object"]) if b not in defined})
    for root in roots:
        draw(root, 0, {root})
    return {"classes": result, "tree": lines}


# ---------------------------------------------------------------------------- struct_layout

C_TYPES = {"char": 1, "signed char": 1, "unsigned char": 1, "bool": 1, "_bool": 1, "int8_t": 1, "uint8_t": 1,
           "short": 2, "unsigned short": 2, "int16_t": 2, "uint16_t": 2, "int": 4, "unsigned": 4, "unsigned int": 4,
           "int32_t": 4, "uint32_t": 4, "float": 4, "long long": 8, "unsigned long long": 8, "int64_t": 8,
           "uint64_t": 8, "double": 8, "long double": 16, "size_t": 8, "pointer": 8}


@cs_operation("university", "Programming", 'struct_layout("char a; int b; char c; double d;")')
def struct_layout(fields, model="lp64", packed=False):
    """
    The memory layout of a C struct: each field's offset and size, the padding the compiler adds so every field
    is aligned, the total size and alignment - and a reordering (largest alignment first) that wastes less space.

    Inputs:
        fields (str | list): C declarations such as "char a; int b[3]; double *p;" or [["char", "a"], ...].
        model (str):         lp64 (Linux and macOS, 64-bit: long is 8 bytes), llp64 (64-bit Windows: long is 4),
                             or ilp32 (32-bit: long and pointers are 4).
        packed (bool):       No padding at all (like __attribute__((packed))).

    Returns:
        dict: {"fields": [{"name", "type", "offset", "size", "padding before"}], "size", "alignment",
        "padding bytes", "better order", "better size"}.
    """
    data_model = pick(["lp64", "llp64", "ilp32"], model, "model")
    sizes = dict(C_TYPES)
    sizes["long"] = sizes["unsigned long"] = 8 if data_model == "lp64" else 4
    pointer = 4 if data_model == "ilp32" else 8
    sizes["pointer"] = sizes["size_t"] = pointer
    if data_model == "ilp32":
        sizes["long double"] = 12
    parsed = []
    if isinstance(fields, str):
        declarations = [d.strip() for d in limited_text(fields, "fields", 5000).split(";") if d.strip()]
        for declaration in declarations:
            match = re.fullmatch(r"((?:const\s+|struct\s+)?[A-Za-z_][\w ]*?)\s*(\*+)?\s*([A-Za-z_]\w*)\s*(?:\[(\d+)\])?",
                                 declaration)
            if not match:
                raise ToolboxError(f"I can't read the declaration '{declaration}'.")
            kind = re.sub(r"\bconst\s+", "", match.group(1)).strip()
            parsed.append((("pointer" if match.group(2) else kind), match.group(3), int(match.group(4) or 1),
                           (kind + " " + match.group(2)) if match.group(2) else kind))
    elif isinstance(fields, (list, tuple)):
        for item in fields:
            if not isinstance(item, (list, tuple)) or len(item) not in (2, 3):
                raise ToolboxError("Each field must be [type, name] or [type, name, array length].")
            count = integer(item[2], "array length", 1, 1_000_000) if len(item) == 3 else 1
            kind = text(item[0], "type")
            parsed.append(("pointer" if kind.endswith("*") else kind, text(item[1], "name"), count, kind))
    else:
        raise ToolboxError("'fields' must be C declarations or a list of [type, name].")
    if not parsed or len(parsed) > 200:
        raise ToolboxError("Give between 1 and 200 fields.")
    for kind, name, _, shown in parsed:
        if kind.lower() not in sizes:
            raise ToolboxError(f"Unknown type '{shown}' for {name}. Known: {', '.join(sorted(set(sizes)))} and any "
                               "pointer (type *).")

    def lay_out(items):
        """
        Place fields in order with natural alignment (or none when packed).

        Inputs:
            items (list): (type, name, count, shown) tuples.

        Returns:
            tuple: (rows, total size, alignment, padding bytes).
        """
        offset, rows, align_max, padding = 0, [], 1, 0
        for kind, name, count, shown in items:
            size = sizes[kind.lower()]
            align = 1 if packed else min(size, 16 if data_model != "ilp32" else 4)
            pad = (-offset) % align
            offset += pad
            padding += pad
            rows.append({"name": name, "type": shown + (f"[{count}]" if count > 1 else ""), "offset": offset,
                         "size": size * count, "padding before": pad})
            offset += size * count
            align_max = max(align_max, align)
        tail = (-offset) % align_max
        if tail:
            rows.append({"name": "(tail padding)", "type": "", "offset": offset, "size": tail, "padding before": 0})
        return rows, offset + tail, align_max, padding + tail

    rows, size, alignment, padding = lay_out(parsed)
    reordered = sorted(parsed, key=lambda f: -min(sizes[f[0].lower()], 16))
    _, better, _, _ = lay_out(reordered)
    return {"model": data_model, "fields": rows, "size": size, "alignment": alignment, "padding bytes": padding,
            "better order": [f[1] for f in reordered], "better size": better, "bytes saved": size - better}


# ---------------------------------------------------------------------------- expression_parser

OPERATORS = {"+": (1, "left"), "-": (1, "left"), "*": (2, "left"), "/": (2, "left"), "%": (2, "left"),
             "neg": (2.5, "right"), "^": (3, "right")}         # -2^2 = -(2^2) = -4, as in maths and Python


@cs_operation("university", "Programming languages", 'expression_parser("3 + 4 * 2 / (1 - 5) ^ 2 ^ 3")')
def expression_parser(expression, values=None):
    """
    How a compiler reads an arithmetic expression: the tokens, Dijkstra's shunting-yard algorithm step by step,
    the postfix (reverse Polish) and prefix forms, the syntax tree, and its value - with variables if values are
    given. Precedence, tightest first: ^ (right-associative), unary minus (so -2^2 = -4), * / %, then + -.

    Inputs:
        expression (str):     For example "a * (b + 2) ^ 2".
        values (dict | None): Variable values, e.g. {"a": 3, "b": 1}.

    Returns:
        dict: {"tokens", "postfix", "prefix", "tree", "value", "steps"}.
    """
    source = limited_text(expression, "expression", 2000)
    tokens = re.findall(r"\d+\.\d*|\.\d+|\d+|[A-Za-z_]\w*|[-+*/%^()]|\S", source)
    bad = [t for t in tokens if not re.fullmatch(r"\d+\.?\d*|\.\d+|[A-Za-z_]\w*|[-+*/%^()]", t)]
    if bad:
        raise ToolboxError(f"Unexpected '{bad[0]}' in the expression.")
    output, stack, steps, previous = [], [], [], None
    for token in tokens:
        if re.fullmatch(r"[\d.]+|[A-Za-z_]\w*", token):
            output.append(token)
            action = f"output {token}"
        elif token == "(":
            stack.append(token)
            action = "push ("
        elif token == ")":
            while stack and stack[-1] != "(":
                output.append(stack.pop())
            if not stack:
                raise ToolboxError("A ')' has no matching '('.")
            stack.pop()
            action = "pop to ("
        else:
            op = "neg" if token == "-" and (previous is None or previous in OPERATORS or previous == "(") else token
            if token == "+" and (previous is None or previous in OPERATORS or previous == "("):
                previous = token
                continue                                  # unary plus changes nothing
            prec, assoc = OPERATORS[op]
            # a prefix operator (unary minus) has no left operand yet, so it pops nothing; a binary one first
            # pops the operators that bind at least as tightly
            while op != "neg" and stack and stack[-1] != "(" and (OPERATORS[stack[-1]][0] > prec or
                                                                  (OPERATORS[stack[-1]][0] == prec and assoc == "left")):
                output.append(stack.pop())
            stack.append(op)
            action = f"push {op}"
            token = op
        previous = token
        if len(steps) < 100:
            steps.append({"token": token, "action": action, "output": " ".join(output), "stack": " ".join(stack)})
    while stack:
        top = stack.pop()
        if top == "(":
            raise ToolboxError("A '(' is never closed.")
        output.append(top)
    # build the tree from postfix
    trees = []
    for token in output:
        if token == "neg":
            if not trees:
                raise ToolboxError("A minus sign has nothing to apply to.")
            trees.append(("neg", trees.pop()))
        elif token in OPERATORS:
            if len(trees) < 2:
                raise ToolboxError(f"The operator {token} is missing an operand.")
            right, left = trees.pop(), trees.pop()
            trees.append((token, left, right))
        else:
            trees.append(token)
    if len(trees) != 1:
        raise ToolboxError("The expression has operands without an operator between them.")
    tree = trees[0]

    def prefix(node):
        """
        The prefix (Polish) form of a tree.

        Inputs:
            node (tuple | str): The tree.

        Returns:
            str: The prefix form.
        """
        if isinstance(node, str):
            return node
        return " ".join([node[0]] + [prefix(child) for child in node[1:]])

    def show(node):
        """
        A tree as nested lists (operator first).

        Inputs:
            node (tuple | str): The tree.

        Returns:
            list | str: The tree.
        """
        return node if isinstance(node, str) else [node[0]] + [show(child) for child in node[1:]]

    variables = values or {}
    if not isinstance(variables, dict):
        raise ToolboxError("'values' must be a dictionary such as {\"x\": 2}.")

    def evaluate(node):
        """
        The value of a tree.

        Inputs:
            node (tuple | str): The tree.

        Returns:
            float: The value.
        """
        if isinstance(node, str):
            if re.fullmatch(r"[\d.]+", node):
                return float(node)
            if node not in variables:
                raise KeyError(node)
            return float(number(variables[node], node))
        if node[0] == "neg":
            return -evaluate(node[1])
        a, b = evaluate(node[1]), evaluate(node[2])
        if node[0] in "/%" and b == 0:
            raise ToolboxError("The expression divides by zero.")
        op = node[0]                                  # work out only this operator (a ** b can overflow)
        if op == "+":
            return a + b
        if op == "-":
            return a - b
        if op == "*":
            return a * b
        if op == "/":
            return a / b
        if op == "%":
            return a % b
        if abs(b) > 10_000:
            raise ToolboxError("That power is too large.")
        return a ** b

    try:
        value = tidy(evaluate(tree))
    except KeyError as missing:
        value = f"give a value for {missing.args[0]}"
    return {"tokens": tokens, "postfix": " ".join(output), "prefix": prefix(tree), "tree": show(tree),
            "value": value, "steps": steps}


# ---------------------------------------------------------------------------- first_follow_sets

EPSILON = "ε"


def _read_grammar(grammar):
    """
    Read a context-free grammar: "A -> x B | ε" lines (-> or →, | between alternatives, ε / epsilon / an empty
    alternative for the empty string), or a dict {nonterminal: ["x B", "ε"]}.

    Inputs:
        grammar (str | dict): The grammar.

    Returns:
        tuple: (rules {A: [[symbols], ...]}, order of nonterminals).
    """
    rules, order = {}, []
    if isinstance(grammar, dict):
        items = [(str(k), v if isinstance(v, (list, tuple)) else str(v).split("|")) for k, v in grammar.items()]
    else:
        items = []
        for line in limited_text(grammar, "grammar", 20_000).splitlines():
            if not line.strip():
                continue
            if not re.search(r"->|→|::=", line):
                raise ToolboxError(f"Each rule needs '->': {line!r}.")
            left, right = re.split(r"->|→|::=", line, maxsplit=1)
            items.append((left.strip(), right.split("|")))
    for left, alternatives in items:
        if not re.fullmatch(r"\S+", left):
            raise ToolboxError(f"The left side of a rule must be one symbol, got {left!r}.")
        if left not in rules:
            rules[left], _ = [], order.append(left)
        for alternative in alternatives:
            symbols = [s for s in str(alternative).split() if s not in ("ε", "epsilon", "eps", "''")]
            rules[left].append(symbols)
    if not rules:
        raise ToolboxError("The grammar has no rules.")
    return rules, order


@cs_operation("university", "Programming languages",
              'first_follow_sets("E -> T E\'\\nE\' -> + T E\' | ε\\nT -> F T\'\\nT\' -> * F T\' | ε\\nF -> ( E ) | id")')
def first_follow_sets(grammar, start=None):
    """
    FIRST and FOLLOW sets of a context-free grammar, the predictive-parsing (LL(1)) table built from them, and
    any conflicts - so you can tell whether a recursive-descent parser can parse it with one token of lookahead.
    Nonterminals are the symbols on the left of a rule; every other symbol is a terminal.

    Inputs:
        grammar (str | dict): Rules such as "S -> a S b | ε", one per line (ε, epsilon or an empty alternative
                              means the empty string).
        start (str | None):   The start symbol (default: the first rule's).

    Returns:
        dict: {"nonterminals", "terminals", "first", "follow", "nullable", "table", "conflicts", "LL(1)"}.
    """
    rules, order = _read_grammar(grammar)
    begin = start if start is not None else order[0]
    if begin not in rules:
        raise ToolboxError(f"The start symbol {begin!r} has no rules.")
    terminals = sorted({s for alts in rules.values() for alt in alts for s in alt if s not in rules})
    first = {a: set() for a in rules}
    nullable = set()

    def first_of(symbols):
        """
        FIRST of a sequence of symbols, and whether it can be empty.

        Inputs:
            symbols (list[str]): The sequence.

        Returns:
            tuple: (set of terminals, can be empty).
        """
        out = set()
        for symbol in symbols:
            if symbol not in rules:
                out.add(symbol)
                return out, False
            out |= first[symbol]
            if symbol not in nullable:
                return out, False
        return out, True

    changed = True
    while changed:
        changed = False
        for a, alternatives in rules.items():
            for alt in alternatives:
                f, empty = first_of(alt)
                if not f <= first[a]:
                    first[a] |= f
                    changed = True
                if empty and a not in nullable:
                    nullable.add(a)
                    changed = True
    follow = {a: set() for a in rules}
    follow[begin].add("$")
    changed = True
    while changed:
        changed = False
        for a, alternatives in rules.items():
            for alt in alternatives:
                for i, symbol in enumerate(alt):
                    if symbol not in rules:
                        continue
                    f, empty = first_of(alt[i + 1:])
                    add = f | (follow[a] if empty else set())
                    if not add <= follow[symbol]:
                        follow[symbol] |= add
                        changed = True
    table, conflicts = {}, []
    for a in order:
        for alt in rules[a]:
            f, empty = first_of(alt)
            lookaheads = f | (follow[a] if empty else set())
            production = f"{a} -> {' '.join(alt) or EPSILON}"
            for t in sorted(lookaheads):
                cell = table.setdefault(a, {})
                if t in cell and cell[t] != production:
                    conflicts.append(f"[{a}, {t}]: {cell[t]}  vs  {production}")
                else:
                    cell[t] = production
    left_recursive = [a for a in rules if any(alt and alt[0] == a for alt in rules[a])]
    result = {"start": begin, "nonterminals": order, "terminals": terminals,
              "first": {a: sorted(first[a]) + ([EPSILON] if a in nullable else []) for a in order},
              "follow": {a: sorted(follow[a]) for a in order}, "nullable": sorted(nullable, key=order.index),
              "table": table, "conflicts": conflicts, "LL(1)": not conflicts}
    if left_recursive:
        result["note"] = (f"left recursion in {', '.join(left_recursive)}: rewrite A -> A x | y as A -> y A', "
                          "A' -> x A' | ε for a recursive-descent parser")
    return result


# ---------------------------------------------------------------------------- software engineering

COCOMO = {"organic": (2.4, 1.05, 2.5, 0.38), "semi_detached": (3.0, 1.12, 2.5, 0.35),
          "embedded": (3.6, 1.20, 2.5, 0.32)}


@cs_operation("university", "Software engineering", 'cocomo_estimate(32, "organic")')
def cocomo_estimate(kloc, mode="organic", monthly_cost=None):
    """
    Boehm's basic COCOMO estimate of a software project from its size: effort in person-months
    (a × KLOC^b), schedule in months (c × effort^d), the average team size and productivity - with the usual
    warning that early estimates can be off by a factor of two or more.

    Inputs:
        kloc (float):               Size in thousands of lines of code.
        mode (str):                 organic (small team, familiar problem), semi_detached, or embedded (tight
                                    hardware or regulatory constraints).
        monthly_cost (float | None): Cost of one person-month, for a budget.

    Returns:
        dict: {"effort (person-months)", "schedule (months)", "team size", "lines per person-month", "cost"}.
    """
    size = positive(kloc, "kloc")
    kind = pick(list(COCOMO), mode, "mode")
    a, b, c, d = COCOMO[kind]
    effort = a * size ** b
    months = c * effort ** d
    result = {"mode": kind, "effort (person-months)": effort, "schedule (months)": months,
              "team size": effort / months, "lines per person-month": 1000 * size / effort,
              "note": "basic COCOMO (Boehm 1981); the range of real outcomes is wide (the cone of uncertainty)"}
    if monthly_cost is not None:
        result["cost"] = effort * positive(monthly_cost, "monthly_cost")
    return tidy(result, 4)


SEMVER = re.compile(r"v?(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)(?:-([0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*))?"
                    r"(?:\+([0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*))?")


def _semver(value, name="version"):
    """
    Read a semantic version such as 1.4.2-rc.1+build.5.

    Inputs:
        value (str): The version.
        name (str):  Name used in error messages.

    Returns:
        tuple: (major, minor, patch, pre-release identifiers (list), build).
    """
    match = SEMVER.fullmatch(text(value, name))
    if not match:
        raise ToolboxError(f"'{value}' is not a semantic version (MAJOR.MINOR.PATCH, e.g. 2.1.0 or 1.0.0-beta.2).")
    pre = match.group(4).split(".") if match.group(4) else []
    for part in pre:
        if part.isdigit() and len(part) > 1 and part.startswith("0"):
            raise ToolboxError(f"Numeric pre-release identifiers must not have leading zeros: {part!r}.")
    return int(match.group(1)), int(match.group(2)), int(match.group(3)), pre, match.group(5)


def _semver_key(version):
    """
    A sort key implementing SemVer precedence (a pre-release sorts before its release; numeric identifiers
    numerically and before alphanumeric ones; the build part is ignored).

    Inputs:
        version (tuple): From _semver.

    Returns:
        tuple: The key.
    """
    major, minor, patch, pre, _ = version
    pre_key = tuple((0, int(p), "") if p.isdigit() else (1, 0, p) for p in pre)
    return (major, minor, patch, 0 if pre else 1, pre_key)


def _semver_text(major, minor, patch):
    """
    Write a release version.

    Inputs:
        major, minor, patch (int): The numbers.

    Returns:
        str: For example "2.0.0".
    """
    return f"{major}.{minor}.{patch}"


def _satisfies(version, constraint):
    """
    Whether a version meets a range such as "^1.2.0", "~1.2.3", ">=1.0.0 <2.0.0", "1.x" or "=1.2.3".

    Inputs:
        version (tuple):  From _semver.
        constraint (str): The range (space-separated parts must all hold; || separates alternatives).

    Returns:
        bool: True if it is in range.
    """
    for alternative in constraint.split("||"):
        ok = True
        for part in alternative.split():
            match = re.fullmatch(r"(\^|~|>=|<=|>|<|=)?v?(\d+|x|\*)(?:\.(\d+|x|\*))?(?:\.(\d+|x|\*))?(-[\w.-]+)?", part)
            if not match:
                raise ToolboxError(f"I can't read the range part {part!r}.")
            op = match.group(1) or "="
            nums = [match.group(i) for i in (2, 3, 4)]
            wild = [n is None or n in ("x", "*") for n in nums]
            low = [0 if w else int(n) for n, w in zip(nums, wild)]
            key = _semver_key(version)
            if op in ("^", "~") or (op == "=" and any(wild)):
                lower = _semver_key(_semver(_semver_text(*low) + (match.group(5) or "")))
                if op == "^":
                    if low[0] > 0 or wild[1]:
                        upper = (low[0] + 1, 0, 0)
                    elif low[1] > 0 or wild[2]:
                        upper = (0, low[1] + 1, 0)
                    else:
                        upper = (0, 0, low[2] + 1)
                elif op == "~":
                    upper = (low[0] + 1, 0, 0) if wild[1] else (low[0], low[1] + 1, 0)
                else:
                    first_wild = wild.index(True)
                    upper = tuple(low[:first_wild - 1]) + (low[first_wild - 1] + 1,) + (0,) * (3 - first_wild) \
                        if first_wild else (10 ** 9, 0, 0)
                ok = ok and lower <= key < (*upper, 0, ())
            else:
                other = _semver_key(_semver(_semver_text(*low) + (match.group(5) or "")))
                ok = ok and {"=": key == other, ">=": key >= other, "<=": key <= other, ">": key > other,
                             "<": key < other}[op]
        if ok:
            return True
    return False


@cs_operation("university", "Software engineering", 'semantic_version("1.0.0-beta.2", "1.0.0-beta.11")')
def semantic_version(version, other=None, bump=None, constraint=None):
    """
    Semantic versioning (SemVer 2.0.0): read a version, compare two by the official precedence rules
    (1.0.0-alpha < 1.0.0-beta.2 < 1.0.0-beta.11 < 1.0.0), bump it for a breaking change, a feature or a fix, or
    check it against a dependency range such as ^1.2.0, ~1.4, >=1.0.0 <2.0.0 or 1.x.

    Inputs:
        version (str):           For example "1.4.2" or "2.0.0-rc.1+build.7".
        other (str | None):      A second version to compare with.
        bump (str | None):       major, minor or patch.
        constraint (str | None): A version range.

    Returns:
        dict: {"major", "minor", "patch", "pre-release", "build", "comparison", "bumped", "satisfies"}.
    """
    v = _semver(version)
    result = {"version": text(version, "version"), "major": v[0], "minor": v[1], "patch": v[2],
              "pre-release": ".".join(v[3]) or None, "build": v[4], "stable API": v[0] >= 1 and not v[3]}
    if other is not None:
        w = _semver(other, "other")
        a, b = _semver_key(v), _semver_key(w)
        result["comparison"] = (f"{version} < {other}" if a < b else f"{version} > {other}" if a > b
                                else f"{version} = {other} (same precedence)")
    if bump is not None:
        part = pick(["major", "minor", "patch"], bump, "bump")
        major, minor, patch = v[:3]
        if v[3]:                                         # bumping a pre-release releases it
            bumped = (_semver_text(major, minor, patch) if part == "patch" or
                      (part == "minor" and patch == 0) or (part == "major" and minor == patch == 0) else None)
        else:
            bumped = None
        if bumped is None:
            bumped = {"major": _semver_text(major + 1, 0, 0), "minor": _semver_text(major, minor + 1, 0),
                      "patch": _semver_text(major, minor, patch + 1)}[part]
        result["bumped"] = bumped
        result["when"] = {"major": "incompatible (breaking) API changes", "minor": "new features, backwards compatible",
                          "patch": "bug fixes only"}[part]
    if constraint is not None:
        result["satisfies"] = _satisfies(v, text(constraint, "constraint"))
    return result
