"""
tests/test_compsci.py

Tests for the computer-science calculators (toolbox/compsci, stages 1-4 of the study roadmap), each against
textbook values worked out by hand or published examples:
  - school: computer parts, the floor robot, patterns, turtle programs (square, hexagon), password tips, storage
    units (1 TB = 931 GiB), the spreadsheet formula reader (SUM, IF, ^ right-associative, #DIV/0!), typing speed,
    URL warnings, the CRAAP test, binary place values, Python error messages, HTML nesting, personal data
  - representation: bases (0.1 in binary never ends), binary arithmetic with carries and overflow, two's
    complement (-37 = 11011011), IEEE 754 (0.1f = 0x3DCCCCCD), UTF-8 bytes, image and sound sizes (CD audio
    1411.2 kbit/s), RLE, LZW (the TOBEORNOT example), a full adder, Karnaugh maps
  - programming: static checks (and that code is never run), recursion counts (fib(5) = 15 calls), the C3 order
    of a diamond, C struct padding, shunting-yard (Wikipedia's example), FIRST/FOLLOW of the expression grammar,
    COCOMO, the SemVer 2.0 precedence chain
  - algorithms: every sort against sorted(), bubble sort's passes, binary search steps, stacks and queues,
    brackets, linked lists, Big-O, Havel-Hakimi, BST deletion, AVL rotations, Floyd's heapify, Weiss's hashing
    examples, union-find, tries, the master theorem (Strassen, Karatsuba), kitten → sitting, LCS, coin change,
    KMP, CLRS max flow 23, amortised doubling
  - theory: the regex engine against Python's re on random patterns and on "evil" patterns, DFA minimisation
    (Hopcroft-Ullman), CYK (baaba), complexity classes
  - systems: the Little Man Computer, Amdahl's law, caches (direct-mapped vs associative), pipeline stalls,
    Silberschatz's scheduling, page-replacement, banker's and disk examples, address translation, IoT battery,
    vector clocks
  - networks: subnets, store-and-forward delay, CSS specificity (Selectors Level 4), HTTP codes, TCP Reno, the
    RFC 1071 checksum, protocols
  - data and AI: SQL (and every way of writing refused), functional dependencies and normal forms, k-NN, the
    perceptron (AND yes, XOR no), A* against Dijkstra, minimax with alpha-beta, ID3 on Quinlan's tennis data, TF-IDF
  - security and society: Caesar cracking, Vigenère, entropy, SHA-256 and HMAC test vectors, WCAG contrast,
    Bresenham, the timeline
  - the registry: subject "cs", every topic a roadmap group of its own stage, every stage 1-4 group covered,
    docstrings with Inputs and Returns, every example runs, the roadmap counts them

Everything runs offline.

How to run (from any folder):  python tests/test_compsci.py
It prints "FAILURES: 0" when everything passes.
"""


def _find_project_root():
    """
    Find the project folder (the one that contains assistant_5.py), so the tests run from anywhere.

    Inputs:
        None (starts from this file's folder and walks up).

    Returns:
        str: The project folder.

    Raises:
        SystemExit: If assistant_5.py cannot be found above this file.
    """
    from pathlib import Path as _Path
    for folder in _Path(__file__).resolve().parents:
        if (folder / "assistant_5.py").is_file():
            return str(folder)
    raise SystemExit("Could not find assistant_5.py above " + str(_Path(__file__).resolve()))


PROJECT_ROOT = _find_project_root()

import math
import os
import random
import re
import sys
import tempfile
import time

sys.path.insert(0, PROJECT_ROOT)
os.chdir(PROJECT_ROOT)
import toolbox.compsci                                    # noqa: F401  (registers the computer-science calculators)
from toolbox import ToolboxError
from toolbox.maths import _core, catalog
from toolbox.subjects import LEVEL_TO_STAGE, roadmap

fails = 0


def check(label, got, expected):
    """
    Compare a result with the expected value; print and count a failure when they differ.

    Inputs:
        label (str):       What is checked.
        got (object):      The actual value.
        expected (object): The expected value.

    Returns:
        None.
    """
    global fails
    if got == expected:
        print(f"ok   {label}")
    else:
        fails += 1
        print(f"FAIL {label}: got {got!r}, expected {expected!r}")


def close(label, got, expected, rel=1e-4, abs_tol=0.0):
    """
    Check that a number is close to the expected value.

    Inputs:
        label (str):      What is checked.
        got (float):      The actual number.
        expected (float): The expected number.
        rel (float):      Relative tolerance (default 1e-4).
        abs_tol (float):  Absolute tolerance.

    Returns:
        None.
    """
    try:
        ok = math.isclose(float(got), float(expected), rel_tol=rel, abs_tol=abs_tol)
    except (TypeError, ValueError):
        ok = False
    check(label, True if ok else got, True if ok else expected)


def raises(label, function, *args, **kwargs):
    """
    Check that a call raises ToolboxError.

    Inputs:
        label (str):         What is checked.
        function (callable): The call.
        *args, **kwargs:     Its inputs.

    Returns:
        None.
    """
    try:
        function(*args, **kwargs)
    except ToolboxError:
        check(label, "raised", "raised")
        return
    except Exception as error:                      # the wrong error type is a failure too
        check(label, type(error).__name__, "ToolboxError")
        return
    check(label, "no error", "ToolboxError")


def op(name, *args, **kwargs):
    """
    Call a registered operation by name.

    Inputs:
        name (str):       The operation.
        *args, **kwargs:  Its inputs.

    Returns:
        object: Its result.
    """
    return _core.REGISTRY[name]["function"](*args, **kwargs)


def test_school():
    """
    Primary and middle school calculators.

    Inputs:
        None.

    Returns:
        None.
    """
    check("RAM is memory", op("computer_part", "RAM")["kind"], "memory")
    check("a keyboard is an input device", op("computer_part", "keyboard")["kind"], "input")
    robot = op("robot_instructions", "F F R F F", grid=5)
    check("robot: F F R F F ends at (2, 2) facing east", (robot["end"], robot["facing"]), ([2, 2], "east"))
    check("robot stops at the edge", "leave the grid" in op("robot_instructions", "F9", grid=5)["stopped"], True)
    check("robot stops at an obstacle", "blocked" in op("robot_instructions", "F F", obstacles=[[0, 2]])["stopped"], True)
    check("repeating pattern", op("pattern_rule", ["red", "blue", "blue", "red", "blue", "blue"])["next"],
          ["red", "blue", "blue"])
    check("add 3", op("pattern_rule", [2, 5, 8])["next"], [11, 14, 17])
    check("multiply by 2", op("pattern_rule", [3, 6, 12])["next"], [24, 48, 96])
    square = op("block_program", "repeat 4 [forward 50 right 90]")
    check("turtle square: closed, 200 drawn, back at the start", (square["shape"], square["distance drawn"], square["end"]),
          ("square", 200.0, [0.0, 0.0]))
    check("turtle hexagon", op("block_program", "repeat 6 [fd 40 lt 60]")["shape"], "regular hexagon")
    check("nested loops expand", op("block_program", "repeat 2 [repeat 3 [fd 10 rt 120]]")["steps run"], 12)
    raises("an unclosed loop", op, "block_program", "repeat 4 [forward 10")
    check("password1 is weak", op("password_check", "password1")["verdict"], "weak")
    check("a long passphrase is strong", op("password_check", "Purple-Tiger-Jumps-42")["verdict"], "strong")
    close("1 TB is about 931 GiB", op("storage_units", 1, "TB")["in every unit"]["GiB"], 931.3225746, 1e-8)
    check("250 photos of 4 MB on 1 GB", op("storage_units", 1, "GB", item_size=4, item_unit="MB")["how many fit"], 250)
    check("8 bits in a byte", op("storage_units", 1, "byte")["in every unit"]["bit"], 8.0)
    cells = {"A1": 4, "A2": 6, "A3": 8, "B2": 61, "C1": "Asha"}
    check("SUM/COUNT = 6", op("spreadsheet_formula", "=SUM(A1:A3)/COUNT(A1:A3)", cells)["value"], 6)
    check("IF pass", op("spreadsheet_formula", '=IF(B2>=50, "pass", "fail")', cells)["value"], "pass")
    check("^ is right-associative: 2^3^2 = 512", op("spreadsheet_formula", "=2^3^2")["value"], 512)
    check("& joins text", op("spreadsheet_formula", '=C1&" scored "&B2', cells)["value"], "Asha scored 61")
    check("percent and ROUND", op("spreadsheet_formula", "=ROUND(AVERAGE(A1:A3), 1) + 50%", cells)["value"], 6.5)
    raises("#DIV/0!", op, "spreadsheet_formula", "=A1/0", cells)
    raises("a formula can't run code", op, "spreadsheet_formula", "=__import__('os')")
    check("typing: 250 chars in a minute = 50 WPM", op("typing_speed", 60, characters=250, errors=5)["gross WPM"], 50.0)
    check("one missed letter is one error", op("typing_speed", 30, target="hello world", typed="helo world")["errors"], 1)
    url = op("url_parts", "https://www.example.org/search?q=robots&lang=en#results")
    check("URL parts", (url["host"], url["port"], url["path"], url["query"], url["secure"]),
          ("www.example.org", 443, "/search", {"q": "robots", "lang": "en"}, True))
    check("a trick URL is flagged", len(op("url_parts", "http://paypal.com@192.168.0.1/login")["warnings"]), 3)
    check("CRAAP: 18/25 use with care", op("source_check", {"currency": 4, "relevance": 5, "authority": 2,
                                                            "accuracy": 3, "purpose": 4})["total"], 18)
    binary = op("binary_number", 45)
    check("45 = 00101101 = 32 + 8 + 4 + 1", (binary["binary"], binary["place values used"]), ("00101101", [32, 8, 4, 1]))
    check("11111111 = 255", op("binary_number", "11111111")["denary"], 255)
    error = op("python_error", 'Traceback (most recent call last):\n  File "a.py", line 3, in <module>\n'
                               "    print(scroe)\nNameError: name 'scroe' is not defined")
    check("NameError explained with its line", (error["error"], error["line"], "scroe" in error["detail"]), ("NameError", 3, True))
    html = op("html_check", "<html><body><h1>Hi</h1><p>Hello <b>world</p><img src=a.png></body></html>")
    check("HTML: unclosed <b>, missing alt, title and lang", (html["ok"], len(html["problems"])), (False, 4))
    check("good HTML passes", op("html_check", '<html lang="en"><head><title>T</title></head><body><h1>A</h1>'
                                                '<img src="a.png" alt="a"><br></body></html>')["ok"], True)
    found = op("personal_data_check", "Hi, I'm Sam from Green Park School, call me on 07700 900123, "
                                      "card 4111 1111 1111 1111")
    check("personal data: school, phone and card (no double counting)", sorted(f["kind"] for f in found["found"]),
          ["payment card number", "phone number", "school name"])
    check("harmless text is fine", op("personal_data_check", "I like robots and pizza.")["safe to share"], True)


def test_representation():
    """
    Data representation and logic.

    Inputs:
        None.

    Returns:
        None.
    """
    check("2AF hex = 1010101111 binary = 687", (op("base_convert", "2AF", 16, 2)["result"],
                                                 op("base_convert", "2AF", 16, 2)["denary"]), ("1010101111", "687"))
    point_one = op("base_convert", "0.1", 10, 2, places=10)
    check("0.1 in binary never ends", (point_one["result"], point_one["exact"]), ("0.0001100110", False))
    check("-1011.101 binary = -11.625", op("base_convert", "-1011.101", 2, 10)["result"], "-11.625")
    added = op("binary_arithmetic", "01101101", "01010110", "add")
    check("109 + 86 = 195: signed overflow in 8 bits", (added["result"], added["unsigned"], added["signed overflow"]),
          ("11000011", 195, True))
    check("5 - 8 = -3 by two's complement", op("binary_arithmetic", "00000101", "00001000", "subtract")["signed"], -3)
    check("6 × 3 = 18", op("binary_arithmetic", "00000110", "00000011", "multiply")["unsigned"], 18)
    check("arithmetic shift right: -106 >> 2 = -27",
          op("binary_arithmetic", "10010110", operation="arithmetic_shift_right", shift=2)["signed"], -27)
    twos = op("twos_complement", -37)
    check("-37 in 8 bits", (twos["two's complement"], twos["ones' complement"], twos["sign and magnitude"]),
          ("11011011", "11011010", "10100101"))
    check("11011011 read back", op("twos_complement", "11011011")["as two's complement"], -37)
    raises("128 does not fit in 8 signed bits", op, "twos_complement", 128)
    tenth = op("floating_point", 0.1)
    check("0.1 as a float32", (tenth["hex"], tenth["exponent"], tenth["stored value"]),
          ("0x3DCCCCCD", -4, "0.100000001490116119384765625"))
    check("0.1 as a float64", op("floating_point", 0.1, "double")["hex"], "0x3FB999999999999A")
    check("-6.75 = -1.1011 × 2^2", op("floating_point", -6.75)["formula"], "-1.1011 (binary) × 2^2")
    check("1e-45 is subnormal in float32", op("floating_point", 1e-45)["kind"].startswith("subnormal"), True)
    check("0x3F800000 is 1", op("floating_point", "0x3F800000")["stored value"], "1")
    text_bytes = op("character_encoding", "Aé₹😀")
    check("UTF-8 bytes of A é ₹ 😀", [c["utf-8"] for c in text_bytes["characters"]], ["41", "C3 A9", "E2 82 B9", "F0 9F 98 80"])
    check("UTF-8 10, UTF-16 10, UTF-32 16 bytes", (text_bytes["bytes"]["UTF-8"], text_bytes["bytes"]["UTF-16"],
                                                   text_bytes["bytes"]["UTF-32"]), (10, 10, 16))
    close("1920 × 1080 × 24 bits = 6.2208 MB", op("image_file_size", 1920, 1080, bit_depth=24)["MB"], 6.2208)
    check("200 colours need 8 bits", op("image_file_size", 100, 100, colours=200)["bit depth"], 8)
    cd = op("sound_file_size", 44100, 16, 180, channels=2)
    check("CD audio: 1411.2 kbit/s, 22.05 kHz limit", (cd["bit rate (kbit/s)"], cd["highest frequency (Hz)"]), (1411.2, 22050.0))
    check("RLE", op("run_length_encoding", "WWWWWWWWWWWWBWWWWWWWWWWWWBBB")["encoded"], "12W1B12W3B")
    check("RLE decode", op("run_length_encoding", "3A2B1C", decode=True)["decoded"], "AAABBC")
    lzw = op("lzw_compress", "TOBEORNOTTOBEORTOBEORNOT")
    check("LZW: the classic 16 codes", lzw["codes"], [84, 79, 66, 69, 79, 82, 78, 79, 84, 256, 258, 260, 265, 259, 261, 263])
    check("LZW decodes back", lzw["decodes correctly"], True)
    adder = op("logic_circuit", {"X": "A XOR B", "S": "X XOR Cin", "Cout": "(A AND B) OR (Cin AND X)"},
               inputs={"A": 1, "B": 1, "Cin": 1})
    check("full adder: 1 + 1 + 1 = 11, five gates", (adder["result"], adder["gates (as written)"]),
          ({"X": 0, "S": 1, "Cout": 1}, 5))
    check("full adder truth table: 8 rows", len(adder["truth table"]), 8)
    raises("a feedback loop is refused", op, "logic_circuit", {"Q": "NOT P", "P": "Q AND A"})
    kmap = op("karnaugh_map", [1, 3, 5, 7, 13, 15], variables=4)
    check("K-map: BD + A'D", (kmap["minimal sum of products"], kmap["map"]["cells"][0]), ("B D + A' D", [0, 1, 1, 0]))
    check("K-map: A'C' + AC", op("karnaugh_map", [0, 2, 5, 7], variables=3)["minimal sum of products"], "A' C' + A C")
    check("don't cares make it 1", op("karnaugh_map", [1, 2, 3], variables=2, dont_cares=[0])["minimal sum of products"], "1")


def test_programming():
    """
    Programming, languages and software engineering.

    Inputs:
        None.

    Returns:
        None.
    """
    report = op("python_code_check", "import os, sys\ndef f(x, items=[]):\n    try:\n        if x == None:\n"
                                     "            list = 3\n    except:\n        pass\n    return totl\n")
    joined = " ".join(report["warnings"])
    check("code check finds the six classic mistakes",
          [w in joined for w in ("'os' is imported", "mutable default", "is not", "hides the built-in", "bare",
                                 "'totl' is used")], [True] * 6)
    check("a syntax error has its line", op("python_code_check", "def f(:\n  pass")["error"]["line"], 1)
    marker = os.path.join(tempfile.gettempdir(), f"compsci_never_run_{os.getpid()}.txt")
    op("python_code_check", f"open({marker!r}, 'w').write('ran')\nimport shutil")
    op("class_hierarchy", f"class A:\n    open({marker!r}, 'w')\n")
    check("checked code is never run", os.path.exists(marker), False)
    fib = op("recursion_trace", "fibonacci", 5)
    check("naive fib(5): 15 calls, depth 5", (fib["result"], fib["calls"], fib["max depth"]), (5, 15, 5))
    check("memoised fib(5): 9 calls", op("recursion_trace", "fibonacci", 5, memoise=True)["calls"], 9)
    check("Hanoi with 3 discs: 7 moves", op("recursion_trace", "hanoi", 3)["result"], 7)
    check("gcd(1071, 462) = 21", op("recursion_trace", "gcd", 1071, second=462)["result"], 21)
    diamond = op("class_hierarchy", "class A:\n    def who(self): pass\nclass B(A):\n    def who(self): pass\n"
                                    "class C(A):\n    def go(self):\n        self.x = 1\nclass D(B, C):\n    pass\n")
    check("C3 order of a diamond", diamond["classes"]["D"]["mro"], ["D", "B", "C", "A", "object"])
    check("D inherits who from B and go from C", diamond["classes"]["D"]["inherits"], {"who": "B", "go": "C"})
    raises("an inconsistent order is refused", op, "class_hierarchy", "class X: pass\nclass Y(X): pass\nclass Z(X, Y): pass")
    layout = op("struct_layout", "char a; int b; char c; double d;")
    check("struct: 24 bytes, 10 of padding, 16 reordered", (layout["size"], layout["padding bytes"], layout["better size"]),
          (24, 10, 16))
    check("64-bit Windows long is 4 bytes", op("struct_layout", "char a; long b; char *p;", model="llp64")["size"], 16)
    check("packed struct", op("struct_layout", "char a; int b;", packed=True)["size"], 5)
    expression = op("expression_parser", "3 + 4 * 2 / (1 - 5) ^ 2 ^ 3")
    check("shunting-yard (Wikipedia's example)", expression["postfix"], "3 4 2 * 1 5 - 2 3 ^ ^ / +")
    close("its value", expression["value"], 3.0001220703125)
    check("-2^2 = -4 and 2^-1 = 0.5", (op("expression_parser", "-2^2")["value"], op("expression_parser", "2^-1")["value"]),
          (-4.0, 0.5))
    check("variables", op("expression_parser", "-a * (b + 2) ^ 2", {"a": 3, "b": 1})["value"], -27.0)
    grammar = op("first_follow_sets", "E -> T E'\nE' -> + T E' | ε\nT -> F T'\nT' -> * F T' | ε\nF -> ( E ) | id")
    check("FIRST(E) and FOLLOW(F)", (grammar["first"]["E"], grammar["follow"]["F"]), (["(", "id"], ["$", ")", "*", "+"]))
    check("the expression grammar is LL(1)", grammar["LL(1)"], True)
    check("S -> a S | a is not LL(1)", op("first_follow_sets", "S -> a S | a")["LL(1)"], False)
    cocomo = op("cocomo_estimate", 32, "organic")
    check("COCOMO 32 KLOC organic: 91.3 PM, 13.9 months", (cocomo["effort (person-months)"], cocomo["schedule (months)"]),
          (91.33, 13.9))
    chain = ["1.0.0-alpha", "1.0.0-alpha.1", "1.0.0-alpha.beta", "1.0.0-beta", "1.0.0-beta.2", "1.0.0-beta.11",
             "1.0.0-rc.1", "1.0.0"]
    check("the SemVer 2.0 precedence chain", all(op("semantic_version", a, b)["comparison"] == f"{a} < {b}"
                                                 for a, b in zip(chain, chain[1:])), True)
    check("build metadata is ignored", op("semantic_version", "1.2.3+b5", "1.2.3+b9")["comparison"].endswith("(same precedence)"),
          True)
    check("bumps", (op("semantic_version", "1.4.2", bump="minor")["bumped"],
                    op("semantic_version", "2.0.0-rc.1", bump="major")["bumped"]), ("1.5.0", "2.0.0"))
    ranges = [("1.9.0", "^1.2.0", True), ("2.0.0", "^1.2.0", False), ("0.2.9", "^0.2.3", True), ("0.3.0", "^0.2.3", False),
              ("1.2.9", "~1.2.3", True), ("1.3.0", "~1.2.3", False), ("1.5.0", "1.x", True),
              ("1.5.0", ">=1.0.0 <2.0.0", True), ("3.0.0", "^1.0.0 || ^3.0.0", True)]
    check("version ranges", [op("semantic_version", v, constraint=c)["satisfies"] for v, c, _ in ranges],
          [ok for *_, ok in ranges])


def test_algorithms():
    """
    Algorithms and data structures.

    Inputs:
        None.

    Returns:
        None.
    """
    bubble = op("sorting_trace", [5, 1, 4, 2, 8], "bubble")
    check("bubble sort: 3 passes, 9 comparisons, 4 swaps", (bubble["passes"], bubble["comparisons"], bubble["swaps"]),
          ([[1, 4, 2, 5, 8], [1, 2, 4, 5, 8], [1, 2, 4, 5, 8]], 9, 4))
    random.seed(3)
    data = [random.randint(-50, 50) for _ in range(300)]
    check("every sort sorts", {k: op("sorting_trace", data, k)["sorted"] == sorted(data)
                               for k in ("bubble", "selection", "insertion", "merge", "quick", "heap", "counting")},
          {k: True for k in ("bubble", "selection", "insertion", "merge", "quick", "heap", "counting")})
    check("quicksort's worst case: n(n-1)/2 comparisons", op("sorting_trace", list(range(500)), "quick")["comparisons"], 124750)
    search = op("search_trace", [2, 5, 8, 12, 16, 23, 38, 56, 72, 91], 23)
    check("binary search finds 23 in 3 looks", (search["index"], search["comparisons"], [s["mid"] for s in search["steps"]]),
          (5, 3, [4, 7, 5]))
    check("a million items: at most 20 looks", op("search_trace", list(range(1_000_000)), -1)["comparisons"], 19)
    raises("binary search needs sorted input", op, "search_trace", [3, 1, 2], 2)
    stack = op("stack_queue", ["push 3", "push 7", "pop", "push 1", "peek", "pop", "pop", "pop"], "stack")
    check("stack: LIFO and underflow", (stack["outputs"], stack["steps"][-1]["result"]), ([7, 1, 3], "underflow - it is empty"))
    check("queue: FIFO", op("stack_queue", ["enqueue 1", "enqueue 2", "dequeue"], "queue")["outputs"], [1])
    check("priority queue: smallest first", op("stack_queue", ["push 5", "push 1", "push 3", "pop"], "priority_queue")["outputs"], [1])
    check("balanced brackets", (op("balanced_brackets", "{[()()]}")["balanced"], op("balanced_brackets", "(]")["balanced"]),
          (True, False))
    linked = op("linked_list", ["append 3", "append 5", "prepend 1", "insert 2 4", "delete 3", "reverse"])
    check("linked list", linked["final"], [5, 4, 1])
    growth = {row["class"]: row["steps"] for row in op("big_o_growth", 1000)["classes"]}
    check("Big-O at n = 1000", (growth["O(n)"], growth["O(n²)"], growth["O(2ⁿ)"]), (1000, 1000000, "about 10^301"))
    check("Havel-Hakimi: [3, 3, 2, 2, 2] is graphical with 6 edges",
          (op("havel_hakimi", [3, 3, 2, 2, 2])["graphical"], op("havel_hakimi", [3, 3, 2, 2, 2])["edges"]), (True, 6))
    check("[3, 3, 3, 1] is not", op("havel_hakimi", [3, 3, 3, 1])["graphical"], False)
    tree = op("binary_search_tree", [50, 30, 70, 20, 40, 60, 80], search=60, delete=30)
    check("BST traversals", (tree["traversals"]["pre-order"], tree["traversals"]["post-order"]),
          ([50, 30, 20, 40, 70, 60, 80], [20, 40, 30, 60, 80, 70, 50]))
    check("BST search path and deletion", (tree["search path"], tree["after delete"]["traversals"]["pre-order"]),
          ([50, 70, 60], [50, 40, 20, 70, 60, 80]))
    deep = op("binary_search_tree", list(range(5000)), delete=2500)
    check("a 5000-deep BST works", (deep["height"], 2500 in deep["after delete"]["traversals"]["in-order"]), (4999, False))
    avl = op("avl_tree", [10, 20, 30, 40, 50, 25])
    check("AVL rotations RR, RR, RL", [r["case"] for r in avl["rotations"]], ["RR", "RR", "RL"])
    check("AVL level order", avl["traversals"]["level-order"], [30, 20, 40, 10, 25, 50])
    check("1024 sorted keys: AVL height 10, plain BST 1023",
          (op("avl_tree", list(range(1, 1025)))["height"], op("avl_tree", list(range(1, 1025)))["plain BST height"]), (10, 1023))
    heap = op("binary_heap", [9, 4, 7, 1, 8, 2], "min", operations=["extract", "insert 0"])
    check("Floyd's heapify", heap["by heapify"], [1, 4, 2, 9, 8, 7])
    check("extract then insert", ([s["result"] for s in heap["steps"]], heap["array"]), ([1, None], [0, 4, 2, 9, 8, 7]))
    check("linear probing", op("hash_table", [22, 1, 13, 11, 24, 33, 18, 42, 31], size=10)["slots"],
          [None, 1, 22, 13, 11, 24, 33, 42, 18, 31])
    check("quadratic probing (Weiss)", op("hash_table", [89, 18, 49, 58, 69], size=10, method="quadratic")["slots"],
          [49, None, 58, 69, None, None, None, None, 18, 89])
    check("double hashing, R = 7 (Weiss)", op("hash_table", [89, 18, 49, 58, 69], size=10, method="double",
                                               second_prime=7)["slots"], [69, None, None, 58, None, None, 49, None, 18, 89])
    sets = op("union_find", 6, ["union 0 1", "union 2 3", "union 1 3", "connected 0 2", "connected 4 5"])
    check("union-find", (sets["sets"], [s["result"] for s in sets["steps"][3:]]), ([[0, 1, 2, 3], [4], [5]], [True, False]))
    words = op("trie", ["car", "card", "care", "cat", "dog"], prefix="car")
    check("trie: 10 nodes, completions", (words["nodes"], words["completions"]), (10, ["car", "card", "care"]))
    theorems = [((2, 2, 1), "Θ(n log n)"), ((1, 2, 0), "Θ(log n)"), ((7, 2, 2), "Θ(n^2.807)"), ((3, 2, 1), "Θ(n^1.585)"),
                ((8, 2, 2), "Θ(n³)"), ((4, 2, 3), "Θ(n³)")]
    check("master theorem: merge sort, binary search, Strassen, Karatsuba ...",
          [op("master_theorem", *args)["solution"] for args, _ in theorems], [s for _, s in theorems])
    edits = op("edit_distance", "kitten", "sitting")
    check("kitten → sitting: 3 edits", (edits["distance"], len(edits["edits"])), (3, 3))
    check("a swap is one edit with transpositions", op("edit_distance", "ca", "ac", transpositions=True)["distance"], 1)
    check("LCS of ABCBDAB and BDCABA has length 4", op("longest_common_subsequence", "ABCBDAB", "BDCABA")["length"], 4)
    coins = op("coin_change", 6, [1, 3, 4])
    check("coins {1, 3, 4} for 6: 3 + 3, greedy uses 3 coins", (coins["coins used"], coins["greedy"], coins["greedy optimal"]),
          ([3, 3], [4, 1, 1], False))
    kmp = op("string_search", "ABABDABACDABABCABAB", "ABABCABAB")
    check("KMP failure table and match", (kmp["failure table"], kmp["matches"]), ([0, 0, 1, 2, 0, 1, 2, 3, 4], [10]))
    clrs = [["s", "v1", 16], ["s", "v2", 13], ["v2", "v1", 4], ["v1", "v3", 12], ["v3", "v2", 9], ["v2", "v4", 14],
            ["v4", "v3", 7], ["v3", "t", 20], ["v4", "t", 4]]
    flow = op("max_flow", clrs, "s", "t")
    check("CLRS network: max flow 23 = min cut", (flow["max flow"], flow["cut capacity"]), (23, 23))
    array = op("dynamic_array_amortised", 1000)
    check("doubling: 1023 copies, about 2 per append", (array["copies"], array["final capacity"]), (1023, 1024))
    close("adding 10 slots: 50.6 per append", op("dynamic_array_amortised", 1000, increment=10)["amortised cost per append"], 50.6)


def test_theory():
    """
    Regular expressions, automata, grammars and complexity.

    Inputs:
        None.

    Returns:
        None.
    """
    check("(a|b)*abb", (op("regex_match", "(a|b)*abb", "babaabb")["matches"], op("regex_match", "(a|b)*abb", "babaab")["matches"]),
          (True, False))
    check("search for an identifier", op("regex_match", r"[A-Za-z_]\w*", "  my_var2 = 3", "search")["match"], "my_var2")
    check("all numbers", [m["text"] for m in op("regex_match", r"\d+", "a1b22c333", "all")["all"]], ["1", "22", "333"])
    check("leftmost-longest: a|ab finds ab", op("regex_match", "a|ab", "ab", "search")["match"], "ab")
    check("anchors inside alternatives", op("regex_match", "^ab|cd$", "xcd", "search")["span"], [1, 3])
    for pattern, subject in (("(a+)+b", "a" * 20000 + "c"), ("(x+x+)+y", "x" * 5000)):
        started = time.time()
        op("regex_match", pattern, subject, "search")
        check(f"evil pattern {pattern} finishes quickly", time.time() - started < 5, True)
    raises("possessive quantifiers are refused", op, "regex_match", "a*+", "a")
    random.seed(11)
    atoms = ["a", "b", ".", "[ab]", "[^a]", "(a|b)", "(ab)", "a{2}", "b{1,2}", r"\d", "[a-c]", r"\w", "(?:ab|b)", r"\s"]

    def pattern(depth=0):
        """
        A random regular expression for the differential test.

        Inputs:
            depth (int): Nesting depth.

        Returns:
            str: The pattern.
        """
        out = ""
        for _ in range(random.randint(1, 3)):
            atom = random.choice(atoms) if depth > 1 or random.random() < 0.6 else "(" + pattern(depth + 1) + ")"
            out += atom + random.choice(["", "", "*", "+", "?", "{1,2}", "*?", "??"])
        if random.random() < 0.2 and depth < 2:
            out += "|" + pattern(depth + 1)
        return out

    mismatches = cases = 0
    for _ in range(300):
        p = pattern()
        p = ("^" if random.random() < 0.15 else "") + p + ("$" if random.random() < 0.15 else "")
        try:
            re.compile(p)
            op("regex_match", p, "")
        except (re.error, ToolboxError):              # not valid for one of the two engines (e.g. a{2}{1,2})
            continue
        started = time.time()
        re.fullmatch(p, "ab1c_ xa")
        re.search(p, "zz ab1c_ x")
        if time.time() - started > 0.01:              # Python's own backtracking re is slow on this one: skip it
            continue
        for _ in range(4):
            s = "".join(random.choice("ab1c_ x") for _ in range(random.randint(0, 8)))
            cases += 1
            full = op("regex_match", p, s)["matches"]
            span = op("regex_match", p, s, "search")["span"]
            reference = re.search(p, s)
            if full != (re.fullmatch(p, s) is not None) or (span is None) != (reference is None) or \
                    (span and span[0] != reference.start()):
                mismatches += 1
    check(f"regex engine agrees with Python's re ({cases} random cases)", (cases > 500, mismatches), (True, 0))
    hu = {"A": {"0": "B", "1": "F"}, "B": {"0": "G", "1": "C"}, "C": {"0": "A", "1": "C"}, "D": {"0": "C", "1": "G"},
          "E": {"0": "H", "1": "F"}, "F": {"0": "C", "1": "G"}, "G": {"0": "G", "1": "E"}, "H": {"0": "G", "1": "C"}}
    minimal = op("dfa_minimise", hu, "A", ["C"])
    check("Hopcroft-Ullman DFA: 5 states, D unreachable", (minimal["states after"], minimal["unreachable"], minimal["groups"]),
          (5, ["D"], [["A", "E"], ["B", "H"], ["C"], ["F"], ["G"]]))
    check("a missing move gets a dead state", op("dfa_minimise", {"q0": {"a": "q1"}, "q1": {"b": "q0"}}, "q0", ["q0"])["dead state added"], True)
    cyk = op("cyk_parse", "S -> A B | B C\nA -> B A | a\nB -> C C | b\nC -> A B | a", "baaba")
    check("CYK accepts baaba", (cyk["accepted"], cyk["table"][4]), (True, [["A", "C", "S"]]))
    check("CYK rejects abba", op("cyk_parse", "S -> A B | B C\nA -> B A | a\nB -> C C | b\nC -> A B | a", "abba")["accepted"], False)
    raises("non-CNF grammars are refused", op, "cyk_parse", "S -> a S b | ε", "ab")
    check("knapsack is weakly NP-complete", op("complexity_class", "knapsack")["class"], "NP-complete (weakly)")
    check("the halting problem is undecidable", op("complexity_class", "halting")["class"].startswith("undecidable"), True)


def test_systems():
    """
    Processors, operating systems, embedded and distributed systems.

    Inputs:
        None.

    Returns:
        None.
    """
    add = op("little_man_computer", "INP\nSTA first\nINP\nADD first\nOUT\nHLT\nfirst DAT", [12, 30])
    check("LMC adds 12 + 30", (add["outputs"], add["machine code"][:5]), ([42], ["901", "306", "901", "106", "902"]))
    countdown = "      INP\nloop  OUT\n      SUB one\n      BRP loop\n      HLT\none   DAT 1"
    check("LMC countdown", op("little_man_computer", countdown, [3])["outputs"], [3, 2, 1, 0])
    check("an endless loop is stopped", op("little_man_computer", "loop BRA loop", max_steps=50)["halted"], False)
    amdahl = op("cpu_performance", 3.0, 1.5, 2e9, parallel_fraction=0.9, cores=8)
    check("1 s; Amdahl 90% on 8 cores = 4.71, at most 10", (amdahl["time (s)"], amdahl["speed-up"], amdahl["maximum speed-up"]),
          (1.0, 4.70588, 10.0))
    check("CPI of a mix", op("cpu_performance", 2.0, {"alu": [0.5, 1], "load": [0.3, 3], "branch": [0.2, 2]}, 1e9)["CPI"], 1.8)
    trace = [0, 8, 0, 6, 8]
    check("direct-mapped vs 2-way vs fully associative (H&P)",
          [op("cache_simulator", trace, cache_bytes=4, block_bytes=1, ways=w)["hits"] for w in (1, 2, 4)], [0, 1, 2])
    cache = op("cache_simulator", [0, 4, 16, 132], cache_bytes=64, block_bytes=16)
    check("tag, index and offset bits", (cache["tag bits"], cache["index bits"], cache["offset bits"]), (26, 2, 4))
    code = ["lw r1, 0(r2)", "add r3, r1, r4", "sub r5, r3, r6", "sw r5, 4(r2)"]
    check("load-use costs one stall with forwarding", (op("pipeline_hazards", code)["stalls"], op("pipeline_hazards", code)["cycles"]),
          (1, 9))
    check("no forwarding: two stalls per dependence", op("pipeline_hazards", code, forwarding=False)["stalls"], 6)
    three = [["P1", 0, 24], ["P2", 0, 3], ["P3", 0, 3]]
    check("Silberschatz: FCFS 17, SJF 3, RR(4) 5.67",
          [round(op("cpu_scheduling", three, a, quantum=4)["average waiting"], 2) for a in ("fcfs", "sjf", "rr")],
          [17.0, 3.0, 5.67])
    check("SRTF average wait 6.5", op("cpu_scheduling", [["P1", 0, 8], ["P2", 1, 4], ["P3", 2, 9], ["P4", 3, 5]], "srtf")["average waiting"], 6.5)
    check("priority average wait 8.2", op("cpu_scheduling", [["P1", 0, 10, 3], ["P2", 0, 1, 1], ["P3", 0, 2, 4], ["P4", 0, 1, 5],
                                                             ["P5", 0, 5, 2]], "priority")["average waiting"], 8.2)
    reference = [7, 0, 1, 2, 0, 3, 0, 4, 2, 3, 0, 3, 2, 1, 2, 0, 1, 7, 0, 1]
    faults = op("page_replacement", reference, 3, "all")["faults"]
    check("page faults: FIFO 15, LRU 12, OPT 9", (faults["fifo"], faults["lru"], faults["opt"]), (15, 12, 9))
    check("Belady's anomaly", op("page_replacement", [1, 2, 3, 4, 1, 2, 5, 1, 2, 3, 4, 5], 3, "all")["belady's anomaly"], True)
    maximum = [[7, 5, 3], [3, 2, 2], [9, 0, 2], [2, 2, 2], [4, 3, 3]]
    allocation = [[0, 1, 0], [2, 0, 0], [3, 0, 2], [2, 1, 1], [0, 0, 2]]
    bank = op("bankers_algorithm", [3, 3, 2], maximum, allocation, request=[1, [1, 0, 2]])
    check("banker's: safe, and P1's request is granted", (bank["safe"], bank["request"]["granted"]), (True, True))
    after = [[0, 1, 0], [3, 0, 2], [3, 0, 2], [2, 1, 1], [0, 0, 2]]
    check("then P0's request (0, 2, 0) is unsafe (Silberschatz)",
          op("bankers_algorithm", [2, 3, 0], maximum, after, request=[0, [0, 2, 0]])["request"]["granted"], False)
    page = op("address_translation", 0x3A7F, 4096, {"0": 5, "1": 9, "2": 1, "3": 7}, tlb_hit_ratio=0.8)
    check("0x3A7F: page 3 → frame 7 → 0x7a7f, EAT 140 ns", (page["page"], page["physical (hex)"], page["effective access time (ns)"]),
          (3, "0x7a7f", 140.0))
    check("a missing page faults", op("address_translation", 20000, 4096, [1, 2, 3])["page fault"], True)
    disk = op("disk_scheduling", [98, 183, 37, 122, 14, 124, 65, 67], 53, "all")["movement"]
    check("disk: FCFS 640, SSTF 236, SCAN 331, C-SCAN 382, LOOK 299, C-LOOK 322",
          [disk[k] for k in ("fcfs", "sstf", "scan", "cscan", "look", "clook")], [640, 236, 331, 382, 299, 322])
    check("SCAN towards 0: 236 (Silberschatz)",
          op("disk_scheduling", [98, 183, 37, 122, 14, 124, 65, 67], 53, "scan", direction="down")["movement"], 236)
    battery = op("iot_battery_life", 2000, active_ma=20, sleep_ma=0.005, active_seconds=2, period_seconds=600)
    close("IoT sensor: 0.0717 mA average, about 2.5 years", battery["average current (mA)"], 0.07165, 1e-4)
    clocks = op("vector_clocks", ["A: send m1 to B", "B: local", "B: receive m1", "B: send m2 to C", "A: local",
                                  "C: receive m2"], compare=[2, 5])
    check("vector clocks", [e["vector"] for e in clocks["events"]],
          [[1, 0, 0], [0, 1, 0], [1, 2, 0], [1, 3, 0], [2, 0, 0], [1, 3, 1]])
    check("concurrent events", clocks["comparison"].endswith("are concurrent (neither could have influenced the other)"), True)


def test_networks():
    """
    Networks and the web.

    Inputs:
        None.

    Returns:
        None.
    """
    ip = op("ip_address_info", "192.168.1.130/26")
    check("192.168.1.130/26", (ip["network"], ip["broadcast"], ip["first host"], ip["last host"], ip["usable hosts"], ip["kind"]),
          ("192.168.1.128/26", "192.168.1.191", "192.168.1.129", "192.168.1.190", 62, ["private"]))
    check("a dotted mask works too", op("ip_address_info", "10.4.200.17 255.255.240.0")["network"], "10.4.192.0/20")
    check("5 subnets of a /16 are /19s", op("ip_address_info", "172.16.0.0/16", subnets=5)["subnets"]["new prefix"], 19)
    check("public and loopback", (op("ip_address_info", "8.8.8.8")["kind"], op("ip_address_info", "127.0.0.1")["kind"]),
          (["public"], ["loopback"]))
    delay = op("transmission_time", 1.5e6, 100, distance_km=4000)
    check("1.5 MB at 100 Mbit/s over 4000 km", (delay["transmission (s)"], delay["propagation (s)"]), (0.12, 0.02))
    check("packets pipeline through 3 hops", op("transmission_time", 1e6, 10, hops=3, packet_bytes=1000)["transmission (s)"], 0.8016)
    specificity = [op("css_specificity", s)["selectors"][0]["specificity"] for s in
                   ("#nav .item a:hover", "ul li:nth-child(2n+1)::before", ":is(#a, .b) p", ":where(#a) p",
                    "a:not(.x, #y)", "li:nth-child(2 of .important)")]
    check("CSS specificity (Selectors Level 4)", specificity, [[1, 2, 1], [0, 1, 3], [1, 0, 1], [0, 0, 1], [1, 0, 1], [0, 2, 1]])
    check("equal specificity: the last rule wins", op("css_specificity", ".a, .b")["winner"], ".b")
    check("HTTP 404", op("http_status", 404)["name"], "Not Found")
    reno = op("tcp_congestion", 12, ssthresh=8, losses={"8": "3dup"})
    check("TCP Reno: slow start, avoidance, halving", [r["cwnd"] for r in reno["rounds"]], [1, 2, 4, 8, 9, 10, 11, 12, 6, 7, 8, 9])
    check("Tahoe goes back to 1", op("tcp_congestion", 8, ssthresh=8, losses={"6": "3dup"}, variant="tahoe")["rounds"][6]["cwnd"], 1)
    check("RFC 1071 checksum", op("internet_checksum", "0001 f203 f4f5 f6f7")["checksum"], "220d")
    check("an IPv4 header checksum", op("internet_checksum", "4500 0073 0000 4000 4011 0000 c0a8 0001 c0a8 00c7")["checksum"], "b861")
    check("verifying", op("internet_checksum", "0001 f203 f4f5 f6f7", checksum="220d")["valid"], True)
    check("DNS on port 53", op("network_protocol", "dns")["ports"], [53])
    check("port 443", "https" in op("network_protocol", 443)["protocols"], True)


def test_data_ai():
    """
    Databases, data and AI.

    Inputs:
        None.

    Returns:
        None.
    """
    tables = {"pupils": [{"name": "Asha", "mark": 72, "form": "7A"}, {"name": "Ben", "mark": 55, "form": "7B"},
                         {"name": "Chen", "mark": 64, "form": "7A"}],
              "forms": {"columns": ["form", "tutor"], "rows": [["7A", "Ms Rao"], ["7B", "Mr Lee"]]}}
    check("SELECT ... WHERE ... ORDER BY", op("sql_query", "SELECT name, mark FROM pupils WHERE mark >= 60 ORDER BY mark DESC",
                                              tables)["rows"], [["Asha", 72], ["Chen", 64]])
    check("JOIN and GROUP BY", op("sql_query", "SELECT f.tutor, COUNT(*), AVG(p.mark) FROM pupils p JOIN forms f "
                                               "ON p.form = f.form GROUP BY f.tutor ORDER BY f.tutor", tables)["rows"],
          [["Mr Lee", 1, 55.0], ["Ms Rao", 2, 68.0]])
    check("a recursive CTE", op("sql_query", "WITH RECURSIVE c(x) AS (SELECT 1 UNION ALL SELECT x + 1 FROM c WHERE x < 5) "
                                             "SELECT SUM(x) FROM c", tables)["rows"], [[15]])
    refused = ["DELETE FROM pupils", "SELECT * FROM pupils; DROP TABLE pupils", "SELECT load_extension('x')",
               "WITH RECURSIVE c(x) AS (SELECT 1 UNION ALL SELECT x + 1 FROM c) SELECT COUNT(*) FROM c",
               "SELECT randomblob(100000000)", "ATTACH 'f.db' AS f", "SELECT 1; PRAGMA writable_schema = 1"]
    for sql in refused:
        raises(f"refused: {sql[:40]}", op, "sql_query", sql, tables)
    fd = op("functional_dependencies", "ABCDE", ["A -> B", "B -> C", "CD -> E"])
    check("R(ABCDE): key AD, 1NF, 3NF decomposition", (fd["candidate keys"], fd["normal form"], fd["3NF decomposition"]),
          (["AD"], "1NF", ["AB", "BC", "CDE", "AD"]))
    check("AB -> C, C -> B is 3NF but not BCNF", op("functional_dependencies", "ABC", ["AB -> C", "C -> B"])["normal form"], "3NF")
    check("A -> BCD is BCNF", op("functional_dependencies", "ABCD", ["A -> BCD"])["normal form"], "BCNF")
    check("three candidate keys", op("functional_dependencies", "ABCDEF", ["AB -> C", "C -> D", "D -> A", "A -> E"])["candidate keys"],
          ["ABF", "BCF", "BDF"])
    check("minimal cover", op("functional_dependencies", "ABC", ["A -> BC", "B -> C", "A -> B", "AB -> C"])["minimal cover"],
          ["A -> B", "B -> C"])
    employees = op("functional_dependencies", ["emp_id", "name", "dept", "dept_head"], ["emp_id -> name, dept", "dept -> dept_head"])
    check("a transitive dependency: 2NF", employees["normal form"], "2NF")
    check("k-NN votes blue", op("knn_classify", [[1, 1], [2, 1], [4, 4], [5, 5]], ["red", "red", "blue", "blue"], [3, 3.5])["prediction"],
          "blue")
    check("the perceptron learns AND", op("perceptron_train", [[0, 0], [0, 1], [1, 0], [1, 1]], [0, 0, 0, 1])["predictions"], [0, 0, 0, 1])
    check("... but not XOR", op("perceptron_train", [[0, 0], [0, 1], [1, 0], [1, 1]], [0, 1, 1, 0], epochs=50)["converged"], False)
    grid = ["S" + "." * 19] + ["." * 20] * 18 + ["." * 19 + "G"]
    star = op("a_star_search", grid)
    check("A* on an open grid: cost 38, far fewer squares than Dijkstra",
          (star["cost"], star["expanded (A*)"] < star["expanded (Dijkstra)"] / 5), (38.0, True))
    check("A* around a costly square", op("a_star_search", ["S9G", "..."])["cost"], 4.0)
    check("A* with diagonals", op("a_star_search", ["S...", ".##.", "...G"], diagonal=True)["cost"], 5.0)
    game = op("minimax", [[3, 12, 8], [2, 4, 6], [14, 5, 2]])
    check("minimax (Russell and Norvig): 3, alpha-beta examines 7 of 9 leaves",
          (game["value"], game["best move"], game["leaves examined (alpha-beta)"]), (3, 0, 7))
    columns = ["outlook", "temp", "humidity", "wind", "play"]
    tennis = """sunny hot high weak no|sunny hot high strong no|overcast hot high weak yes|rain mild high weak yes|
                rain cool normal weak yes|rain cool normal strong no|overcast cool normal strong yes|sunny mild high weak no|
                sunny cool normal weak yes|rain mild normal weak yes|sunny mild normal strong yes|overcast mild high strong yes|
                overcast hot normal weak yes|rain mild high strong no"""
    rows = [dict(zip(columns, line.split())) for line in tennis.split("|")]
    gain = op("information_gain", rows, "play")
    check("ID3 on Quinlan's tennis data: outlook first",
          (round(gain["entropy"], 3), round(gain["gain"]["outlook"], 3), round(gain["gain"]["wind"], 3), gain["best"]),
          (0.94, 0.247, 0.048, "outlook"))
    found = op("tf_idf_search", ["the cat sat on the mat", "dogs and cats living together", "the stock market fell"],
               "cat on a mat")
    check("TF-IDF ranks the cat document first", (found["results"][0]["document"], len(found["results"])), (0, 1))


def test_security_society():
    """
    Ciphers, hashing, graphics and history.

    Inputs:
        None.

    Returns:
        None.
    """
    check("Caesar shift 3", op("caesar_cipher", "Meet me at the library at noon", 3)["result"], "Phhw ph dw wkh oleudub dw qrrq")
    for message, key in (("The quick brown fox jumps over the lazy dog while the zebra watches quietly", 17),
                         ("Attack the east wall of the castle at dawn", 11)):
        secret = op("caesar_cipher", message, key)["result"]
        check(f"Caesar cracked (shift {key})", op("caesar_cipher", secret, crack=True)["shift"], key)
    check("Vigenère ATTACK AT DAWN / LEMON", op("vigenere_cipher", "ATTACK AT DAWN", "LEMON")["result"], "LXFOPV EF RNHR")
    check("Vigenère decrypts", op("vigenere_cipher", "LXFOPV EF RNHR", "lemon", decrypt=True)["result"], "ATTACK AT DAWN")
    close("8 random characters of 94: 52.4 bits", op("password_entropy", length=8, pool=94)["entropy (bits)"], 52.437, 1e-4)
    sha = op("hash_digest", "abc")
    check("SHA-256('abc')", sha["digest"], "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad")
    check("the avalanche effect changes about half the bits", 30 < sha["avalanche (%)"] < 70, True)
    check("MD5('abc') and its warning", (op("hash_digest", "abc", "md5")["digest"], op("hash_digest", "abc", "md5")["status"][:6]),
          ("900150983cd24fb0d6963f7d28e17f72", "broken"))
    check("HMAC-SHA256 test vector", op("hash_digest", "The quick brown fox jumps over the lazy dog", key="key")["digest"],
          "f7bc83f430538424b13298e6aa6fb143ef4d59a14946175997479dbc2d1a3cd8")
    check("constant-time compare", op("hash_digest", "abc", compare_with="BA7816BF8F01CFEA414140DE5DAE2223B00361A396177A9CB410FF61F20015AD")["matches"],
          True)
    check("black on white is 21:1", op("colour_convert", "#000000", background="#ffffff")["contrast"]["value"], 21.0)
    grey = op("colour_convert", "#777777", background="white")["contrast"]
    check("#777 on white just fails AA (4.48:1)", (grey["ratio"], grey["normal text AA"], grey["large text AA"]), ("4.48:1", False, True))
    orange = op("colour_convert", "hsl(32, 100%, 50%)")
    check("hsl(32, 100%, 50%) = #ff8800", (orange["hex"], orange["cmyk"]), ("#ff8800", [0, 47, 100, 0]))
    check("Bresenham (0,0)-(6,4)", op("bresenham_line", 0, 0, 6, 4)["pixels"],
          [[0, 0], [1, 1], [2, 1], [3, 2], [4, 3], [5, 3], [6, 4]])
    check("Bresenham in reverse and steep", op("bresenham_line", 3, 3, 0, -2)["count"], 6)
    check("the 1970s in computing", op("computing_history", "1970s")["count"], 6)
    check("Turing 1936", op("computing_history", "turing")["events"][0]["year"], 1936)


def test_registry():
    """
    The registry and the roadmap.

    Inputs:
        None.

    Returns:
        None.
    """
    cs = {name: e for name, e in _core.REGISTRY.items() if e["subject"] == "cs"}
    check("about 90 computer-science calculators", len(cs) >= 88, True)
    check("each has a docstring with Inputs and Returns",
          [n for n, e in cs.items() if "Inputs:" not in (e["function"].__doc__ or "") or "Returns:" not in (e["function"].__doc__ or "")], [])
    check("summaries are sentences", [n for n, e in cs.items() if len(e["summary"]) < 20], [])
    by_stage = {(s["stage"], g["name"]) for s in roadmap.subject("cs")["stages"] for g in s["groups"]}
    check("each topic is a roadmap group of the calculator's own stage",
          [n for n, e in cs.items() if (LEVEL_TO_STAGE[e["level"]], e["topic"]) not in by_stage], [])
    covered = {(LEVEL_TO_STAGE[e["level"]], e["topic"]) for e in cs.values()}
    check("every stage 1-4 group has a calculator",
          sorted(g for g in by_stage if g[0] in ("primary", "middle", "high", "university") and g not in covered), [])
    check("all six stages have calculators (5-6 in tests/test_compsci_advanced.py)",
          {LEVEL_TO_STAGE[e["level"]] for e in cs.values()},
          {"primary", "middle", "high", "university", "masters", "phd"})
    names = {name: e["function"] for name, e in _core.REGISTRY.items()}
    broken = []
    for name, entry in cs.items():
        try:
            eval(entry["example"], {"__builtins__": {}}, names)    # the examples are our own text, not user input
        except Exception as error:                                  # collect every example that fails
            broken.append(f"{name}: {type(error).__name__}: {error}")
    check("every example runs", broken, [])
    check("search in cs", catalog.find_operations("subnet", subject="cs")[0]["name"], "ip_address_info")
    check("maths stays separate", "sorting_trace" in {o["name"] for o in catalog.list_operations()}, False)
    check("the roadmap counts cs calculators", len(roadmap.calculators("cs", "university")) >= 40, True)


def main():
    """
    Run every check in this file.

    Inputs:
        None.

    Returns:
        int: The number of failed checks.
    """
    global fails
    for section in (test_school, test_representation, test_programming, test_algorithms, test_theory, test_systems,
                    test_networks, test_data_ai, test_security_society, test_registry):
        print(f"--- {section.__doc__.strip().splitlines()[0]}")
        try:
            section()
        except Exception as error:                    # an unexpected crash counts as a failure
            import traceback
            traceback.print_exc()
            fails += 1
            print(f"FAIL unexpected error in {section.__name__}: {type(error).__name__}: {error}")
    print(f"FAILURES: {fails}")
    return fails


if __name__ == "__main__":
    sys.exit(1 if main() else 0)
