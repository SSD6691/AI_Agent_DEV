"""
toolbox/compsci/theory.py

Theory of computation (the study roadmap's university stage, group "Theory of computation"):

    regex_match       regular expressions compiled to a Thompson NFA and simulated - always linear in the text, so
                      no pattern can hang it (no catastrophic backtracking); full match, first match or all matches
    dfa_minimise      the smallest DFA equivalent to a given one (unreachable states removed, then Moore's
                      partition refinement)
    cyk_parse         the Cocke-Younger-Kasami algorithm: does a grammar in Chomsky normal form generate a word,
                      with the table and a parse tree
    complexity_class  what P, NP, NP-complete, PSPACE, BQP ... mean, how they relate, and where famous problems sit

The maths library already runs finite automata (finite_automaton) and Turing machines (turing_machine).
"""

import itertools
import re

from ..errors import ToolboxError
from ._base import cs_operation, integer, limited_text, pick, text

# ---------------------------------------------------------------------------- regular expressions

MAX_STATES = 20_000
CLASS_ESCAPES = {"d": (lambda c: c.isdigit()), "w": (lambda c: c.isalnum() or c == "_"), "s": (lambda c: c.isspace())}


class _NFA:
    """
    A Thompson NFA: states are numbers; each has epsilon moves and at most one character move.

    Inputs (constructor):
        None.

    Output:
        An object that grows as fragments are added.
    """

    def __init__(self):
        """
        Start with no states.

        Inputs:
            None.

        Returns:
            None.
        """
        self.eps = []           # state -> list of states reached by epsilon
        self.move = []          # state -> (test function, description, next state) or None
        self.anchor = []        # state -> ("^" or "$", next state) or None: a zero-width test of the position

    def state(self):
        """
        Add a state.

        Inputs:
            None.

        Returns:
            int: Its number.

        Raises:
            ToolboxError: If the NFA grows too large (a pattern such as (a{1000}){1000}).
        """
        if len(self.eps) >= MAX_STATES:
            raise ToolboxError(f"The pattern is too large (more than {MAX_STATES:,} NFA states).")
        self.eps.append([])
        self.move.append(None)
        self.anchor.append(None)
        return len(self.eps) - 1


class _RegexParser:
    """
    A recursive-descent parser that builds Thompson NFA fragments (start, end) from a pattern.

    Inputs (constructor):
        pattern (str): The regular expression.
        nfa (_NFA):    The NFA to add states to.

    Output:
        An object whose parse() returns the whole pattern's fragment.
    """

    def __init__(self, pattern, nfa):
        """
        Remember the pattern.

        Inputs:
            pattern (str): The regular expression.
            nfa (_NFA):    The automaton being built.

        Returns:
            None.
        """
        self.p, self.i, self.nfa = pattern, 0, nfa

    def peek(self):
        """
        The next pattern character.

        Inputs:
            None.

        Returns:
            str | None: The character.
        """
        return self.p[self.i] if self.i < len(self.p) else None

    def take(self):
        """
        Use the next pattern character.

        Inputs:
            None.

        Returns:
            str: The character.
        """
        ch = self.peek()
        if ch is None:
            raise ToolboxError("The pattern ends too early.")
        self.i += 1
        return ch

    def parse(self):
        """
        Parse the whole pattern.

        Inputs:
            None.

        Returns:
            tuple: (start state, end state).
        """
        fragment = self.alternation()
        if self.peek() is not None:
            raise ToolboxError(f"Unexpected '{self.peek()}' at position {self.i} (an unmatched ')'?).")
        return fragment

    def alternation(self):
        """
        a|b|c.

        Inputs:
            None.

        Returns:
            tuple: The fragment.
        """
        options = [self.sequence()]
        while self.peek() == "|":
            self.take()
            options.append(self.sequence())
        if len(options) == 1:
            return options[0]
        start, end = self.nfa.state(), self.nfa.state()
        for s, e in options:
            self.nfa.eps[start].append(s)
            self.nfa.eps[e].append(end)
        return start, end

    def sequence(self):
        """
        Items one after another.

        Inputs:
            None.

        Returns:
            tuple: The fragment.
        """
        parts = []
        while self.peek() is not None and self.peek() not in "|)":
            parts.append(self.repeat())
        if not parts:
            s = self.nfa.state()
            return s, s
        for (_, e), (s, _) in zip(parts, parts[1:]):
            self.nfa.eps[e].append(s)
        return parts[0][0], parts[-1][1]

    def repeat(self):
        """
        An atom with an optional quantifier: *, +, ?, {m}, {m,}, {m,n} (a trailing ? for laziness is accepted and
        ignored - every match found is the leftmost-longest one).

        Inputs:
            None.

        Returns:
            tuple: The fragment.
        """
        start_index = self.i
        atom = self.atom()
        atom_text = self.p[start_index:self.i]
        ch = self.peek()
        if ch in ("*", "+", "?"):
            self.take()
            self.quantifier_suffix()
            return self.quantify(atom, {"*": (0, None), "+": (1, None), "?": (0, 1)}[ch], atom_text)
        if ch == "{":
            match = re.match(r"\{(\d+)(,(\d*))?\}", self.p[self.i:])
            if match:
                self.i += match.end()
                low = int(match.group(1))
                high = low if match.group(2) is None else (int(match.group(3)) if match.group(3) else None)
                if high is not None and high < low:
                    raise ToolboxError(f"In {{{low},{high}}} the maximum is smaller than the minimum.")
                if max(low, high or 0) > 1000:
                    raise ToolboxError("Repeat counts above 1000 are not supported.")
                self.quantifier_suffix()
                return self.quantify(atom, (low, high), atom_text)
        return atom

    def quantifier_suffix(self):
        """
        Read what may follow a quantifier: ? (lazy - accepted, but matches are leftmost-longest anyway); a + would
        make it possessive, which a backtracking-free engine does not need and does not support.

        Inputs:
            None.

        Returns:
            None.

        Raises:
            ToolboxError: For a possessive quantifier (*+, ++, ?+, {m,n}+).
        """
        if self.peek() == "?":
            self.take()
        elif self.peek() == "+":
            raise ToolboxError("Possessive quantifiers (*+, ++, ?+, {m,n}+) are not supported - and not needed: "
                               "this engine never backtracks.")

    def quantify(self, atom, bounds, atom_text):
        """
        Build a repeated fragment; counted repeats copy the atom by re-parsing its text.

        Inputs:
            atom (tuple):      The atom's first copy.
            bounds (tuple):    (minimum, maximum or None for unlimited).
            atom_text (str):   The atom's pattern text, to build more copies.

        Returns:
            tuple: The fragment.
        """
        low, high = bounds

        def copy():
            """
            A fresh copy of the atom.

            Inputs:
                None.

            Returns:
                tuple: The fragment.
            """
            return _RegexParser(atom_text, self.nfa).repeat_free_atom()

        def star(fragment):
            """
            Zero or more of a fragment.

            Inputs:
                fragment (tuple): The fragment.

            Returns:
                tuple: The new fragment.
            """
            s, e = fragment
            start, end = self.nfa.state(), self.nfa.state()
            self.nfa.eps[start] += [s, end]
            self.nfa.eps[e] += [s, end]
            return start, end

        def optional(fragment):
            """
            Zero or one of a fragment.

            Inputs:
                fragment (tuple): The fragment.

            Returns:
                tuple: The new fragment.
            """
            s, e = fragment
            start = self.nfa.state()
            self.nfa.eps[start] += [s, e]
            return start, e

        pieces, first = [], atom
        for k in range(low):
            pieces.append(first if k == 0 else copy())
        if high is None:
            pieces.append(star(first if low == 0 else copy()))
        else:
            for k in range(high - low):
                pieces.append(optional(first if (low == 0 and k == 0) else copy()))
        if not pieces:
            s = self.nfa.state()
            return s, s
        for (_, e), (s, _) in zip(pieces, pieces[1:]):
            self.nfa.eps[e].append(s)
        return pieces[0][0], pieces[-1][1]

    def repeat_free_atom(self):
        """
        Parse just one atom (used to copy an atom for counted repeats).

        Inputs:
            None.

        Returns:
            tuple: The fragment.
        """
        return self.atom()

    def char_fragment(self, test, description):
        """
        A fragment that matches one character passing a test.

        Inputs:
            test (callable):    The character test.
            description (str):  What it matches, for display.

        Returns:
            tuple: The fragment.
        """
        s, e = self.nfa.state(), self.nfa.state()
        self.nfa.move[s] = (test, description, e)
        return s, e

    def escape(self, inside_class=False):
        """
        Read an escape after a backslash.

        Inputs:
            inside_class (bool): Inside [...].

        Returns:
            tuple: (test function, description).
        """
        ch = self.take()
        if ch.lower() in CLASS_ESCAPES:
            base = CLASS_ESCAPES[ch.lower()]
            return ((lambda c, b=base: not b(c)) if ch.isupper() else base), "\\" + ch
        literal = {"n": "\n", "t": "\t", "r": "\r", "f": "\f", "v": "\v", "0": "\0"}.get(ch, ch)
        if ch.isalnum() and ch not in "ntrfv0":
            raise ToolboxError(f"The escape \\{ch} is not supported (use \\d \\w \\s \\D \\W \\S \\n \\t or escape "
                               "punctuation).")
        return (lambda c, x=literal: c == x), repr(literal)

    def atom(self):
        """
        One character, '.', a class [...], an escape or a group (...).

        Inputs:
            None.

        Returns:
            tuple: The fragment.
        """
        ch = self.take()
        if ch == "(":
            if self.p.startswith("?:", self.i):
                self.i += 2
            elif self.peek() == "?":
                raise ToolboxError("Only plain (...) and non-capturing (?:...) groups are supported.")
            fragment = self.alternation()
            if self.peek() != ")":
                raise ToolboxError("A '(' in the pattern is never closed.")
            self.take()
            return fragment
        if ch == ".":
            return self.char_fragment(lambda c: c != "\n", "any character")
        if ch == "[":
            return self.char_class()
        if ch == "\\":
            return self.char_fragment(*self.escape())
        if ch in "*+?{":
            if ch == "{" and not re.match(r"\d+(,\d*)?\}", self.p[self.i:]):
                return self.char_fragment(lambda c: c == "{", "'{'")
            raise ToolboxError(f"'{ch}' at position {self.i - 1} has nothing to repeat.")
        if ch in "^$":                                   # zero-width: start or end of the text
            s, e = self.nfa.state(), self.nfa.state()
            self.nfa.anchor[s] = (ch, e)
            return s, e
        return self.char_fragment(lambda c, x=ch: c == x, repr(ch))

    def char_class(self):
        """
        A character class such as [a-z0-9_] or [^"\\n].

        Inputs:
            None.

        Returns:
            tuple: The fragment.
        """
        negate = self.peek() == "^"
        if negate:
            self.take()
        tests, first = [], True
        while True:
            ch = self.take()
            if ch == "]" and not first:
                break
            first = False
            if ch == "\\":
                test, _ = self.escape(inside_class=True)
                tests.append(test)
                continue
            if self.peek() == "-" and self.i + 1 < len(self.p) and self.p[self.i + 1] != "]":
                self.take()
                end = self.take()
                if end == "\\":
                    end = self.take()
                if ord(end) < ord(ch):
                    raise ToolboxError(f"The range {ch}-{end} is backwards.")
                tests.append(lambda c, a=ch, b=end: a <= c <= b)
            else:
                tests.append(lambda c, x=ch: c == x)
        return self.char_fragment((lambda c: not any(t(c) for t in tests)) if negate else
                                  (lambda c: any(t(c) for t in tests)), "a class")


def _leftmost_longest(nfa, start, end, subject, position, full=False):
    """
    The leftmost-longest match at or after a position, in one pass over the text: every live NFA thread carries
    the position its match started at (the earliest start wins a state), so the work is O(text × states) - linear
    in the text however the pattern is written. ^ and $ are checked as zero-width tests while following
    epsilon moves.

    Inputs:
        nfa (_NFA):       The automaton.
        start, end (int): Its start and accepting states.
        subject (str):    The text.
        position (int):   Where to start looking.
        full (bool):      The match must start at position and run to the end of the text.

    Returns:
        tuple | None: (start, end) of the match, or None.
    """
    length = len(subject)

    def add(threads, state, begin, at):
        """
        Add a state and everything reachable from it without reading a character (epsilon moves, and ^ / $
        when they hold at this position), keeping the earliest match start for each state.

        Inputs:
            threads (dict): State -> match start, updated in place.
            state (int):    The state.
            begin (int):    Where this thread's match started.
            at (int):       The current position in the text.

        Returns:
            None.
        """
        if threads.get(state, begin + 1) <= begin:
            return
        threads[state] = begin
        stack = [state]
        while stack:
            current = stack.pop()
            following = list(nfa.eps[current])
            anchor = nfa.anchor[current]
            if anchor and ((anchor[0] == "^" and at == 0) or (anchor[0] == "$" and at == length)):
                following.append(anchor[1])
            for nxt in following:
                if threads.get(nxt, begin + 1) > begin:
                    threads[nxt] = begin
                    stack.append(nxt)

    threads, best = {}, None
    i = position
    while True:
        if best is None and (not full or i == position):
            add(threads, start, i, i)                    # a match may also start here
        if end in threads and (not full or i == length):
            candidate = (threads[end], i)
            if best is None or candidate[0] < best[0] or (candidate[0] == best[0] and candidate[1] > best[1]):
                best = candidate
        if best is not None:                             # later starts can never beat the leftmost match
            threads = {q: b for q, b in threads.items() if b <= best[0]}
        if i >= length or not threads and (best is not None or full):
            break
        ch, following = subject[i], {}
        for q, b in sorted(threads.items(), key=lambda item: item[1]):
            move = nfa.move[q]
            if move is not None and move[0](ch):
                add(following, move[2], b, i + 1)
        threads = following
        i += 1
    return best


@cs_operation("university", "Theory of computation", 'regex_match("(a|b)*abb", "babaabb")')
def regex_match(pattern, subject, mode="full"):
    """
    Match a regular expression by turning it into a Thompson NFA and simulating every possible state at once -
    the way grep and RE2 work - so the time is linear in the text and no pattern can hang (unlike backtracking
    engines on patterns such as (a+)+b). Supports literals, ., [classes], \\d \\w \\s, groups, |, * + ? and
    {m,n} (lazy forms accepted), and ^ / $ anywhere (start / end of the text). Matches are POSIX
    leftmost-longest, so "a|ab" finds "ab" where Python's re finds "a".

    Inputs:
        pattern (str): The regular expression, e.g. "[A-Za-z_]\\w*" or "(a|b)*abb".
        subject (str): The text (up to 100,000 characters).
        mode (str):    full (the whole text must match), search (the first, leftmost-longest match) or all
                       (every non-overlapping match, up to 200).

    Returns:
        dict: {"matches" (full), "match" and "span" (search), "all" (all), "NFA states"}.
    """
    source = pattern if isinstance(pattern, str) else text(pattern, "pattern")
    if len(source) > 2000:
        raise ToolboxError("The pattern is too long (2000 characters at most).")
    if not isinstance(subject, str) or len(subject) > 100_000:
        raise ToolboxError("'subject' must be text of at most 100,000 characters.")
    kind = pick(["full", "search", "all"], mode, "mode")
    nfa = _NFA()
    start, end = _RegexParser(source, nfa).parse()
    result = {"pattern": source, "NFA states": len(nfa.eps)}
    if kind == "full":
        result["matches"] = _leftmost_longest(nfa, start, end, subject, 0, full=True) is not None
        return result
    found, position = [], 0
    while position <= len(subject):
        match = _leftmost_longest(nfa, start, end, subject, position)
        if match is None:
            break
        begin, stop = match
        found.append({"span": [begin, stop], "text": subject[begin:stop]})
        if kind == "search" or len(found) >= 200:
            break
        position = stop if stop > begin else stop + 1       # an empty match moves on by one character
    if kind == "search":
        result["match"] = found[0]["text"] if found else None
        result["span"] = found[0]["span"] if found else None
    else:
        result["all"] = found
        result["count"] = len(found)
    return result


# ---------------------------------------------------------------------------- DFA minimisation

@cs_operation("university", "Theory of computation",
              'dfa_minimise({"A": {"0": "B", "1": "C"}, "B": {"0": "A", "1": "D"}, "C": {"0": "E", "1": "F"}, '
              '"D": {"0": "E", "1": "F"}, "E": {"0": "E", "1": "F"}, "F": {"0": "F", "1": "F"}}, "A", ["C", "D", "E"])')
def dfa_minimise(transitions, start, accepting):
    """
    Minimise a deterministic finite automaton: drop states that cannot be reached, then merge states that no
    input string can tell apart (Moore's partition refinement). Missing moves go to an added dead state. The
    result is the unique smallest DFA for the same language.

    Inputs:
        transitions (dict): State -> {symbol: next state}, e.g. {"q0": {"a": "q1", "b": "q0"}, ...}.
        start (str):        The start state.
        accepting (list):   The accepting states.

    Returns:
        dict: {"states before", "states after", "unreachable", "groups", "transitions", "start", "accepting"}.
    """
    if not isinstance(transitions, dict) or not transitions or len(transitions) > 2000:
        raise ToolboxError("'transitions' must be a dictionary of 1 to 2000 states.")
    delta = {str(q): {str(a): str(r) for a, r in moves.items()} for q, moves in transitions.items()
             if isinstance(moves, dict)}
    if len(delta) != len(transitions):
        raise ToolboxError("Each state's moves must be a dictionary such as {\"a\": \"q1\"}.")
    alphabet = sorted({a for moves in delta.values() for a in moves})
    states = set(delta) | {r for moves in delta.values() for r in moves.values()}
    finals = {str(f) for f in accepting}
    begin = str(start)
    if begin not in states:
        raise ToolboxError(f"The start state {begin!r} is not in the automaton.")
    dead = "∅"
    if any(a not in delta.get(q, {}) for q in states for a in alphabet):
        states.add(dead)
        for q in states:
            delta.setdefault(q, {})
            for a in alphabet:
                delta[q].setdefault(a, dead)
    reachable, stack = {begin}, [begin]
    while stack:
        q = stack.pop()
        for a in alphabet:
            r = delta[q][a]
            if r not in reachable:
                reachable.add(r)
                stack.append(r)
    unreachable = sorted(states - reachable)
    partition = [b for b in ({q for q in reachable if q in finals}, {q for q in reachable if q not in finals}) if b]
    while True:
        index = {q: i for i, block in enumerate(partition) for q in block}
        refined = []
        for block in partition:
            groups = {}
            for q in sorted(block):
                groups.setdefault(tuple(index[delta[q][a]] for a in alphabet), set()).add(q)
            refined.extend(groups.values())
        if len(refined) == len(partition):
            break
        partition = refined
    partition.sort(key=lambda b: (begin not in b, sorted(b)))
    name = {q: "{" + ",".join(sorted(block)) + "}" if len(block) > 1 else next(iter(block))
            for block in partition for q in block}
    minimal = {}
    for block in partition:
        q = sorted(block)[0]
        minimal[name[q]] = {a: name[delta[q][a]] for a in alphabet}
    return {"alphabet": alphabet, "states before": len(states) - (dead in states and dead not in transitions),
            "states after": len(partition), "unreachable": unreachable,
            "groups": [sorted(b) for b in partition], "transitions": minimal, "start": name[begin],
            "accepting": sorted({name[q] for q in reachable if q in finals}),
            "dead state added": dead in states}


# ---------------------------------------------------------------------------- CYK

@cs_operation("university", "Theory of computation",
              'cyk_parse("S -> A B | B C\\nA -> B A | a\\nB -> C C | b\\nC -> A B | a", "baaba")')
def cyk_parse(grammar, word):
    """
    Decide whether a context-free grammar in Chomsky normal form (every rule A -> B C or A -> a) generates a word,
    with the Cocke-Younger-Kasami dynamic-programming table (O(n³)) and one parse tree when it does.

    Inputs:
        grammar (str | dict): CNF rules such as "S -> A B | a", one nonterminal per line; the first rule's left
                              side is the start symbol ("S -> ε" is allowed for the empty word).
        word (str):           The word: separate symbols with spaces, or write single-character terminals
                              together ("baaba").

    Returns:
        dict: {"accepted", "table" (bottom row first), "parse tree"}.
    """
    from .programming import _read_grammar
    rules, order = _read_grammar(grammar)
    begin = order[0]
    binary, unary, empty = [], [], False
    for a, alternatives in rules.items():
        for alt in alternatives:
            if len(alt) == 2 and all(s in rules for s in alt):
                binary.append((a, alt[0], alt[1]))
            elif len(alt) == 1 and alt[0] not in rules:
                unary.append((a, alt[0]))
            elif not alt and a == begin:
                empty = True
            else:
                raise ToolboxError(f"{a} -> {' '.join(alt) or 'ε'} is not in Chomsky normal form (A -> B C or A -> a).")
    raw = word if isinstance(word, str) else text(word, "word")
    terminals = {t for _, t in unary}
    symbols = raw.split() if (" " in raw.strip() or any(len(t) > 1 for t in terminals)) else list(raw.strip())
    n = len(symbols)
    if n > 200:
        raise ToolboxError("Words can have at most 200 symbols.")
    if n == 0:
        return {"accepted": empty, "table": [], "parse tree": f"({begin} ε)" if empty else None}
    table = [[{} for _ in range(n)] for _ in range(n)]     # table[length-1][start] -> {nonterminal: back-pointer}
    for i, s in enumerate(symbols):
        for a, t in unary:
            if t == s:
                table[0][i][a] = ("leaf", s)
    for length in range(2, n + 1):
        for i in range(n - length + 1):
            cell = table[length - 1][i]
            for split in range(1, length):
                left, right = table[split - 1][i], table[length - split - 1][i + split]
                for a, b, c in binary:
                    if a not in cell and b in left and c in right:
                        cell[a] = (split, b, c)

    def build(length, i, symbol, depth=0):
        """
        Rebuild a parse tree from the back-pointers.

        Inputs:
            length (int): The span length.
            i (int):      The span start.
            symbol (str): The nonterminal.
            depth (int):  Recursion depth (spans shrink, so it is at most n).

        Returns:
            str: The tree in bracket form, e.g. "(S (A a) (B b))".
        """
        pointer = table[length - 1][i][symbol]
        if pointer[0] == "leaf":
            return f"({symbol} {pointer[1]})"
        split, b, c = pointer
        return f"({symbol} {build(split, i, b, depth + 1)} {build(length - split, i + split, c, depth + 1)})"

    accepted = begin in table[n - 1][0]
    shown = [[sorted(table[length][i]) for i in range(n - length)] for length in range(n)]
    return {"word": symbols, "accepted": accepted, "start": begin, "table": shown,
            "parse tree": build(n, 0, begin) if accepted else None}


# ---------------------------------------------------------------------------- complexity classes

CLASSES = {
    "P": "problems a deterministic computer solves in polynomial time (sorting, shortest paths, primality)",
    "NP": "problems whose 'yes' answers can be checked in polynomial time given a certificate (a solution)",
    "NP-complete": "the hardest problems in NP: every NP problem reduces to them in polynomial time; a fast "
                   "algorithm for one would give P = NP",
    "NP-hard": "at least as hard as every NP problem (need not be in NP themselves, e.g. optimisation versions)",
    "co-NP": "problems whose 'no' answers have short certificates (e.g. 'this formula is unsatisfiable')",
    "PSPACE": "problems solvable with polynomial memory, however long it takes (e.g. generalised games)",
    "EXPTIME": "problems solvable in exponential time; P ≠ EXPTIME is proved (time hierarchy theorem)",
    "L": "problems solvable with logarithmic memory",
    "NL": "nondeterministic logarithmic space (e.g. is there a path from s to t in a directed graph?)",
    "BPP": "problems solvable in polynomial time by a randomised algorithm that errs with probability under 1/3",
    "BQP": "problems a quantum computer solves in polynomial time with bounded error (e.g. factoring, Shor 1994)",
    "RE": "recursively enumerable: a Turing machine halts on every 'yes' instance (but may run forever on 'no')",
    "decidable": "a Turing machine always halts with the right yes/no answer",
    "undecidable": "no algorithm can always answer correctly (the halting problem, Turing 1936)",
}
PROBLEMS = {
    "sat": ("NP-complete", "Boolean satisfiability - the first NP-complete problem (Cook-Levin theorem, 1971)"),
    "3-sat": ("NP-complete", "SAT with three literals per clause (Karp 1972)"),
    "2-sat": ("P (NL-complete)", "solvable in linear time through strongly connected components"),
    "travelling salesman": ("NP-hard (decision version NP-complete)", "is there a tour shorter than k?"),
    "hamiltonian cycle": ("NP-complete", "a cycle through every vertex exactly once"),
    "euler circuit": ("P", "every vertex has even degree (and the graph is connected)"),
    "vertex cover": ("NP-complete", "k vertices touching every edge"),
    "clique": ("NP-complete", "k vertices all joined to each other"),
    "independent set": ("NP-complete", "k vertices with no edges between them"),
    "graph colouring": ("NP-complete for 3 or more colours", "2-colouring (is it bipartite?) is in P"),
    "knapsack": ("NP-complete (weakly)", "dynamic programming solves it in pseudo-polynomial time O(n·W)"),
    "subset sum": ("NP-complete (weakly)", "is there a subset adding up to exactly t?"),
    "partition": ("NP-complete (weakly)", "split numbers into two equal-sum halves"),
    "sudoku": ("NP-complete (n² × n² grids)", "a 9 × 9 puzzle is a small fixed instance"),
    "sorting": ("P", "Θ(n log n) comparisons are necessary and sufficient"),
    "shortest path": ("P", "Dijkstra, Bellman-Ford"),
    "longest path": ("NP-hard", "unlike the shortest path"),
    "minimum spanning tree": ("P", "Kruskal, Prim"),
    "maximum flow": ("P", "Edmonds-Karp, push-relabel"),
    "linear programming": ("P", "the ellipsoid (1979) and interior-point (1984) methods; simplex is fast in practice"),
    "integer programming": ("NP-hard", "the decision version is NP-complete"),
    "primality": ("P", "the AKS algorithm (2002); randomised tests (Miller-Rabin) are faster in practice"),
    "factoring": ("NP ∩ co-NP, in BQP", "no known polynomial classical algorithm; Shor's algorithm on a quantum "
                  "computer; RSA relies on it being hard"),
    "graph isomorphism": ("NP, not known to be NP-complete", "quasi-polynomial time (Babai 2015)"),
    "halting problem": ("undecidable (RE-complete)", "Turing 1936: no program can decide whether every program halts"),
    "generalised chess": ("EXPTIME-complete", "on an n × n board (Fraenkel and Lichtenstein 1981)"),
    "generalised go": ("EXPTIME-complete (Japanese ko rules)", "PSPACE-hard in general"),
    "tetris": ("NP-complete", "the offline version (Demaine et al. 2003)"),
    "matrix multiplication": ("P", "O(n^2.371...) is the best known exponent; Strassen gave O(n^2.807)"),
    "regular expression matching": ("P", "linear time with an NFA; backreferences make it NP-hard"),
}
RELATIONS = ("L ⊆ NL ⊆ P ⊆ NP ⊆ PSPACE ⊆ EXPTIME; P ⊆ BPP ⊆ BQP ⊆ PSPACE; NL ≠ PSPACE and P ≠ EXPTIME are "
             "proved; P = NP? is open (a Clay Millennium Prize problem); decidable ⊊ RE.")


@cs_operation("university", "Theory of computation", 'complexity_class("knapsack")')
def complexity_class(name=None):
    """
    Complexity classes and famous problems: what P, NP, NP-complete, NP-hard, co-NP, PSPACE, EXPTIME, BPP, BQP
    and the decidable/undecidable divide mean, how the classes contain each other, and where a problem such as
    SAT, travelling salesman, knapsack, factoring or the halting problem sits.

    Inputs:
        name (str | None): A class (e.g. "NP-complete") or a problem (e.g. "graph colouring"); None lists them.

    Returns:
        dict: {"class", "meaning"} or {"problem", "class", "note"}, always with "relations".
    """
    if name is None:
        return {"classes": list(CLASSES), "problems": sorted(PROBLEMS), "relations": RELATIONS}
    key = text(name, "name").strip()
    for cls, meaning in CLASSES.items():
        if cls.lower() == key.lower():
            members = sorted(p for p, (c, _) in PROBLEMS.items() if c.split(" ")[0].lower() == cls.lower())
            return {"class": cls, "meaning": meaning, "examples": members, "relations": RELATIONS}
    lowered = key.lower().replace("-", " ").replace("_", " ")
    aliases = {"tsp": "travelling salesman", "traveling salesman": "travelling salesman", "3sat": "3-sat",
               "3 sat": "3-sat", "2 sat": "2-sat", "2sat": "2-sat", "halting": "halting problem", "chess": "generalised chess",
               "go": "generalised go", "graph coloring": "graph colouring", "max flow": "maximum flow",
               "mst": "minimum spanning tree", "lp": "linear programming", "ilp": "integer programming",
               "prime": "primality", "regex": "regular expression matching"}
    lowered = aliases.get(lowered, lowered)
    for problem, (cls, note) in PROBLEMS.items():
        if problem.replace("-", " ") == lowered or problem == lowered:
            return {"problem": problem, "class": cls, "note": note, "relations": RELATIONS}
    raise ToolboxError(f"I don't know '{name}'. Classes: {', '.join(CLASSES)}. Problems: {', '.join(sorted(PROBLEMS))}.")
