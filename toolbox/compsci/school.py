"""
toolbox/compsci/school.py

Computer science for primary and middle school (the study roadmap's stages 1 and 2). Each group name below is a
roadmap group of that stage:

Primary
    Using a computer:        computer_part
    Thinking in steps:       robot_instructions, pattern_rule
    First code:              block_program (repeat loops and turtle moves, like Scratch or Logo)
    Staying safe:            password_check
Middle
    Computer basics:         storage_units
    Productivity:            spreadsheet_formula (a safe formula reader: SUM, AVERAGE, IF ...), typing_speed
    Internet:                url_parts, source_check
    Computational thinking:  binary_number
    Programming:             python_error, html_check
    Awareness:               personal_data_check

Programs, formulas and HTML are read by small parsers here; nothing is ever run as code.
"""

import re
import urllib.parse

from ..errors import ToolboxError
from ._base import cs_operation, integer, limited_text, number, pick, positive, text, tidy

# ---------------------------------------------------------------------------- primary: using a computer

PARTS = {
    "cpu": ("processing", "the processor: it follows the program's instructions, billions of them every second",
            "the 'brain' of the computer"),
    "memory": ("memory", "RAM holds the programs and data in use right now; it is fast but forgets when the power "
               "goes off", "like a desk you work on"),
    "storage": ("storage", "a hard disk, SSD or memory card keeps files even when the computer is off",
                "like a cupboard you keep things in"),
    "keyboard": ("input", "types letters, numbers and commands", "you press keys to tell the computer things"),
    "mouse": ("input", "points, clicks and drags on the screen", "moves the pointer"),
    "touchscreen": ("input and output", "shows pictures and feels where you touch", "phones and tablets"),
    "microphone": ("input", "turns sound into data", "for voice and video calls"),
    "camera": ("input", "turns light into a picture", "webcams and phone cameras"),
    "scanner": ("input", "turns a paper page into a picture", "copies drawings and documents"),
    "monitor": ("output", "shows text, pictures and video", "the screen"),
    "printer": ("output", "puts text and pictures on paper", "for homework and photos"),
    "speakers": ("output", "turn data into sound", "music and voices"),
    "headphones": ("output", "turn data into sound just for you", "private listening"),
    "gpu": ("processing", "the graphics processor draws pictures, games and video very fast",
            "also used to train AI models"),
    "motherboard": ("connection", "the main circuit board that connects every part", "like the roads of a town"),
    "router": ("network", "connects your devices to each other and to the internet", "sends data to the right place"),
    "usb stick": ("storage", "a small, portable store for files", "carry files between computers"),
    "power supply": ("power", "turns mains electricity into the low voltages the parts need", "keeps it running"),
}
PART_ALIASES = {"processor": "cpu", "central processing unit": "cpu", "ram": "memory", "hard disk": "storage",
                "hard drive": "storage", "ssd": "storage", "disk": "storage", "screen": "monitor", "display": "monitor",
                "webcam": "camera", "mic": "microphone", "speaker": "speakers", "graphics card": "gpu",
                "pen drive": "usb stick", "flash drive": "usb stick", "wifi": "router", "wi-fi": "router",
                "touch screen": "touchscreen", "psu": "power supply"}


@cs_operation("primary", "Using a computer", 'computer_part("keyboard")')
def computer_part(part=None):
    """
    What a part of a computer does and whether it is an input, output, storage or processing device. Without a
    part, every part grouped by kind.

    Inputs:
        part (str | None): For example keyboard, mouse, monitor, printer, CPU, RAM, SSD, router, webcam.

    Returns:
        dict: {"part", "kind", "what it does", "think of it as"} or {"input": [...], "output": [...], ...}.
    """
    if part is None:
        groups = {}
        for name, (kind, _, _) in PARTS.items():
            groups.setdefault(kind, []).append(name)
        return groups
    key = text(part, "part").lower()
    key = PART_ALIASES.get(key, key)
    if key not in PARTS:
        raise ToolboxError(f"I don't know the part '{part}'. Try one of: {', '.join(sorted(PARTS))}.")
    kind, does, like = PARTS[key]
    return {"part": key, "kind": kind, "what it does": does, "think of it as": like}


# ---------------------------------------------------------------------------- primary: thinking in steps

HEADINGS = ["north", "east", "south", "west"]
STEP = {"north": (0, 1), "east": (1, 0), "south": (0, -1), "west": (-1, 0)}


@cs_operation("primary", "Thinking in steps", 'robot_instructions("F F R F F", grid=5)')
def robot_instructions(program, grid=5, start=(0, 0), facing="north", obstacles=None):
    """
    Follow a floor robot's instructions on a square grid, step by step: F (forward), B (back), L (turn left),
    R (turn right), with an optional count such as F3. The robot stops if it would leave the grid or hit an
    obstacle - a first lesson in sequences and debugging.

    Inputs:
        program (str):           Instructions separated by spaces or commas, e.g. "F F R F2 L B".
        grid (int):              The grid is grid x grid squares, numbered from (0, 0) at the bottom left (2-50).
        start (list[int]):       The starting square (x, y).
        facing (str):            north, east, south or west.
        obstacles (list | None): Squares the robot cannot enter, e.g. [[1, 2], [3, 3]].

    Returns:
        dict: {"end", "facing", "path" (squares visited), "steps", "stopped" (None or why it stopped)}.
    """
    size = integer(grid, "grid", minimum=2, maximum=50)
    position = [integer(v, "start", 0, size - 1) for v in start]
    if len(position) != 2:
        raise ToolboxError("'start' must be two numbers, e.g. [0, 0].")
    heading = pick(HEADINGS, facing, "facing")
    blocked = {tuple(integer(v, "obstacles", 0, size - 1) for v in square) for square in (obstacles or [])}
    tokens = [t for t in re.split(r"[\s,]+", text(program, "program").upper()) if t]
    if len(tokens) > 1000:
        raise ToolboxError("Use at most 1000 instructions.")
    path, steps, stopped = [tuple(position)], 0, None
    for token in tokens:
        match = re.fullmatch(r"(F|B|L|R|FORWARD|BACK|LEFT|RIGHT)(\d*)", token)
        if not match:
            raise ToolboxError(f"Unknown instruction '{token}'. Use F, B, L or R (optionally with a count, like F3).")
        command, count = match.group(1)[0], int(match.group(2) or 1)
        for _ in range(min(count, 100)):
            steps += 1
            if command in "LR":
                turn = -1 if command == "L" else 1
                heading = HEADINGS[(HEADINGS.index(heading) + turn) % 4]
                continue
            dx, dy = STEP[heading]
            sign = 1 if command == "F" else -1
            new = (position[0] + sign * dx, position[1] + sign * dy)
            if not (0 <= new[0] < size and 0 <= new[1] < size):
                stopped = f"step {steps}: the robot would leave the grid at {new}"
                break
            if new in blocked:
                stopped = f"step {steps}: square {new} is blocked"
                break
            position = list(new)
            path.append(new)
        if stopped:
            break
    return {"end": list(position), "facing": heading, "path": [list(p) for p in path], "steps": steps,
            "stopped": stopped}


@cs_operation("primary", "Thinking in steps", 'pattern_rule(["red", "blue", "blue", "red", "blue", "blue"])')
def pattern_rule(items, count=3):
    """
    Find the rule of a pattern and continue it: a repeating pattern (red, blue, blue, ...), or numbers that go up
    or down by the same amount (2, 5, 8 ...) or are multiplied by the same number (3, 6, 12 ...).

    Inputs:
        items (list): The pattern so far (at least 3 items: words or numbers).
        count (int):  How many more items to give (1-50).

    Returns:
        dict: {"rule", "next"} - and "repeating unit" for a repeating pattern.
    """
    if not isinstance(items, (list, tuple)) or len(items) < 3:
        raise ToolboxError("'items' must be a list of at least 3 items.")
    if len(items) > 1000:
        raise ToolboxError("'items' can have at most 1000 items.")
    more = integer(count, "count", minimum=1, maximum=50)
    values = list(items)
    numeric = all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in values)
    if numeric:
        differences = [b - a for a, b in zip(values, values[1:])]
        if all(abs(d - differences[0]) < 1e-12 for d in differences):
            step = differences[0]
            nxt = [values[-1] + step * (i + 1) for i in range(more)]
            return tidy({"rule": f"add {step}" if step >= 0 else f"subtract {-step}", "next": nxt})
        if all(v != 0 for v in values[:-1]):
            ratios = [b / a for a, b in zip(values, values[1:])]
            if all(abs(r - ratios[0]) < 1e-12 for r in ratios):
                ratio = ratios[0]
                if float(ratio).is_integer() and all(isinstance(v, int) for v in values):
                    ratio = int(ratio)                # whole-number patterns stay whole numbers
                nxt = [values[-1] * ratio ** (i + 1) for i in range(more)]
                return tidy({"rule": f"multiply by {tidy(ratio)}", "next": nxt})
    keys = [str(v).strip().lower() for v in values]
    for period in range(1, len(keys) // 2 + 1):
        if all(keys[i] == keys[i % period] for i in range(len(keys))):
            unit = values[:period]
            nxt = [unit[(len(values) + i) % period] for i in range(more)]
            return {"rule": f"repeat a unit of {period}", "repeating unit": unit, "next": nxt}
    raise ToolboxError("I can't find a rule: the pattern does not repeat (at least twice) and the numbers do not go "
                       "up, down or multiply by the same amount.")


# ---------------------------------------------------------------------------- primary: first code

SHAPES = {3: "triangle", 4: "square", 5: "pentagon", 6: "hexagon", 7: "heptagon", 8: "octagon", 9: "nonagon",
          10: "decagon", 12: "dodecagon"}


def _turtle_tokens(program):
    """
    Split a block program into words and brackets.

    Inputs:
        program (str): For example "repeat 4 [forward 50 right 90]".

    Returns:
        list[str]: The tokens, lower case.
    """
    return re.findall(r"\[|\]|[a-z]+|-?\d+(?:\.\d+)?", program.lower())


@cs_operation("primary", "First code", 'block_program("repeat 4 [forward 50 right 90]")')
def block_program(program):
    """
    Run a turtle program made of blocks, like Scratch's pen or Logo: forward/back n, right/left n degrees, and
    repeat n [ ... ] loops (which can be nested). Gives where the turtle ends, how far it drew, how many steps the
    loops expanded to, and the shape when it draws a regular polygon.

    Inputs:
        program (str): For example "repeat 6 [forward 40 left 60]" (also fd, bk, rt, lt).

    Returns:
        dict: {"steps run", "distance drawn", "end", "heading (degrees)", "closed shape", "shape"}.
    """
    import math
    tokens = _turtle_tokens(limited_text(program, "program", 5000))
    position, events = 0, []                          # events: ("move", d) or ("turn", degrees clockwise)

    def block(depth):
        """
        Read blocks until the end of the program or a closing bracket.

        Inputs:
            depth (int): How deep in repeat loops we are.

        Returns:
            list: The moves and turns, loops expanded.
        """
        nonlocal position
        out = []
        while position < len(tokens):
            word = tokens[position]
            position += 1
            if word == "]":
                if depth == 0:
                    raise ToolboxError("A ']' has no matching 'repeat n ['.")
                return out
            if word in ("forward", "fd", "back", "bk", "backward", "right", "rt", "left", "lt", "repeat"):
                if position >= len(tokens):
                    raise ToolboxError(f"'{word}' needs a number after it.")
                try:
                    amount = float(tokens[position])
                except ValueError:
                    raise ToolboxError(f"'{word}' needs a number after it, got '{tokens[position]}'.")
                position += 1
                if word == "repeat":
                    if position >= len(tokens) or tokens[position] != "[":
                        raise ToolboxError("Write loops as: repeat 4 [ ... ].")
                    position += 1
                    inner = block(depth + 1)
                    times = int(amount)
                    if times < 0 or len(inner) * times + len(out) > 100_000:
                        raise ToolboxError("The loops expand to too many steps (the limit is 100,000).")
                    out.extend(inner * times)
                elif word in ("forward", "fd"):
                    out.append(("move", amount))
                elif word in ("back", "bk", "backward"):
                    out.append(("move", -amount))
                elif word in ("right", "rt"):
                    out.append(("turn", amount))
                else:
                    out.append(("turn", -amount))
            else:
                raise ToolboxError(f"Unknown block '{word}'. Use forward, back, right, left or repeat.")
        if depth:
            raise ToolboxError("A 'repeat n [' is missing its closing ']'.")
        return out

    events = block(0)
    x = y = 0.0
    heading = 0.0                                     # 0 = up (north), clockwise degrees
    drawn, sides, turns = 0.0, [], []
    for kind, amount in events:
        if kind == "move":
            x += amount * math.sin(math.radians(heading))
            y += amount * math.cos(math.radians(heading))
            drawn += abs(amount)
            sides.append(amount)
        else:
            heading = (heading + amount) % 360
            turns.append(amount)
    closed = bool(sides) and math.hypot(x, y) < 1e-6
    shape = None
    if closed and sides and all(abs(s - sides[0]) < 1e-9 for s in sides) and turns \
            and all(abs(t - turns[0]) < 1e-9 for t in turns) and len(turns) == len(sides):
        n = len(sides)
        if abs(abs(turns[0]) * n - 360) < 1e-6:
            shape = {3: "equilateral triangle", 4: "square"}.get(n, f"regular {SHAPES.get(n, f'{n}-sided polygon')}")
    end = [0.0 if abs(v) < 1e-9 else round(v, 6) for v in (x, y)]        # hide floating-point dust
    return tidy({"steps run": len(events), "distance drawn": drawn, "end": end,
                 "heading (degrees)": round(heading, 6) % 360, "closed shape": closed, "shape": shape}, 8)


# ---------------------------------------------------------------------------- primary: staying safe

COMMON_PASSWORDS = {"123456", "password", "123456789", "12345678", "12345", "qwerty", "abc123", "football",
                    "1234567", "monkey", "111111", "letmein", "1234", "1234567890", "dragon", "baseball", "sunshine",
                    "iloveyou", "trustno1", "princess", "admin", "welcome", "666666", "password1", "qwerty123",
                    "starwars", "123123", "superman", "hello", "freedom", "whatever", "shadow", "master", "login"}


@cs_operation("primary", "Staying safe", 'password_check("Purple-Tiger-Jumps-42")')
def password_check(password):
    """
    How strong a password is, in plain words, with tips to make it stronger. The password is only checked, never
    kept. Long passphrases of random words are the easiest strong passwords to remember.

    Inputs:
        password (str): The password to check.

    Returns:
        dict: {"length", "has", "verdict" (weak / okay / strong), "tips"}.
    """
    if not isinstance(password, str) or not password:
        raise ToolboxError("'password' must be non-empty text.")
    has = {"lower-case letters": bool(re.search(r"[a-z]", password)),
           "capital letters": bool(re.search(r"[A-Z]", password)),
           "numbers": bool(re.search(r"\d", password)),
           "symbols": bool(re.search(r"[^A-Za-z0-9]", password))}
    tips = []
    common = password.lower() in COMMON_PASSWORDS or password.lower().rstrip("0123456789!") in COMMON_PASSWORDS
    if common:
        tips.append("This is one of the most common passwords - anyone could guess it.")
    if len(password) < 12:
        tips.append("Make it longer: at least 12 characters, or three or four random words.")
    if sum(has.values()) < 3:
        tips.append("Mix capital letters, numbers or symbols in.")
    if re.search(r"(.)\1\1", password):
        tips.append("Avoid the same character three times in a row.")
    if re.search(r"(?:0123|1234|2345|3456|4567|5678|6789|abcd|qwer|asdf)", password.lower()):
        tips.append("Avoid keyboard runs and counting (1234, qwerty).")
    tips.append("Never share it, and use a different password for every account.")
    score = (len(password) >= 12) + (len(password) >= 16) + (sum(has.values()) >= 3)
    verdict = "weak" if common or len(password) < 8 else ("strong" if score >= 2 else "okay")
    return {"length": len(password), "has": has, "verdict": verdict, "tips": tips}


# ---------------------------------------------------------------------------- middle: computer basics

STORAGE_UNITS = {"bit": 1 / 8, "byte": 1, "B": 1, "KB": 1e3, "MB": 1e6, "GB": 1e9, "TB": 1e12, "PB": 1e15,
                 "KiB": 1024, "MiB": 1024 ** 2, "GiB": 1024 ** 3, "TiB": 1024 ** 4, "PiB": 1024 ** 5}


def _storage_unit(unit, name):
    """
    Read a storage unit name (case of the prefix letter is forgiven: kb, Mb ...; "b" alone is a byte).

    Inputs:
        unit (str): The unit, e.g. "MB", "GiB", "bit", "bytes".
        name (str): Name used in error messages.

    Returns:
        str: The unit's key in STORAGE_UNITS.
    """
    raw = text(unit, name).strip()
    key = {"bits": "bit", "bytes": "byte", "b": "byte"}.get(raw.lower(), raw)
    if key in STORAGE_UNITS:
        return key
    for candidate in STORAGE_UNITS:
        if candidate.lower() == key.lower():
            return candidate
    raise ToolboxError(f"Unknown unit '{unit}'. Use bit, byte, KB, MB, GB, TB, PB (1000s) or KiB, MiB, GiB, TiB, "
                       "PiB (1024s).")


@cs_operation("middle", "Computer basics", 'storage_units(1, "GB", item_size=4, item_unit="MB")')
def storage_units(amount, unit, item_size=None, item_unit=None):
    """
    Convert an amount of data between bits, bytes, kilobytes, megabytes, gigabytes and terabytes - in both the
    decimal units disk makers use (1 KB = 1000 bytes) and the binary units computers use (1 KiB = 1024 bytes) -
    and, optionally, work out how many files of a given size fit.

    Inputs:
        amount (float):           The amount of data.
        unit (str):               Its unit: bit, byte, KB, MB, GB, TB, PB, KiB, MiB, GiB, TiB or PiB.
        item_size (float | None): The size of one file (for "how many fit").
        item_unit (str | None):   Its unit (default: the same as unit).

    Returns:
        dict: {"bytes", "in every unit": {...}, "how many fit" (when an item size is given), "note"}.
    """
    size = positive(amount, "amount", allow_zero=True)
    key = _storage_unit(unit, "unit")
    total = size * STORAGE_UNITS[key]
    result = {"bytes": total, "in every unit": {u: total / STORAGE_UNITS[u] for u in
                                                 ("bit", "byte", "KB", "MB", "GB", "TB", "KiB", "MiB", "GiB", "TiB")}}
    if item_size is not None:
        item = positive(item_size, "item_size") * STORAGE_UNITS[_storage_unit(item_unit or key, "item_unit")]
        result["how many fit"] = int(total // item)
    result["note"] = ("A '1 TB' disk shows as about 931 GiB in Windows: the maker counts 1000s, the computer 1024s.")
    return tidy(result)


# ---------------------------------------------------------------------------- middle: productivity

class _Formula:
    """
    A small, safe reader for spreadsheet formulas (recursive descent; it never runs code).

    Inputs (constructor):
        source (str): The formula, e.g. "=SUM(A1:A3)*2".
        cells (dict): Cell values by reference, e.g. {"A1": 5}.

    Output:
        An object whose value() returns the formula's result.
    """

    TOKEN = re.compile(r"\s*(?:(\d+(?:\.\d*)?|\.\d+)|([A-Za-z]{1,3}\d{1,5}:[A-Za-z]{1,3}\d{1,5})|([A-Za-z]{1,3}\d{1,5})"
                       r"|([A-Za-z]+)(?=\s*\()|(\"[^\"]*\")|(<=|>=|<>|[-+*/^(),<>=&%]))")

    def __init__(self, source, cells):
        """
        Split the formula into tokens.

        Inputs:
            source (str): The formula (a leading "=" is optional).
            cells (dict): Cell values by reference.

        Returns:
            None.
        """
        self.cells = {str(k).upper(): v for k, v in cells.items()}
        self.used = []
        body = source[1:] if source.startswith("=") else source
        self.tokens, index = [], 0
        while index < len(body):
            if body[index:].strip() == "":
                break
            match = self.TOKEN.match(body, index)
            if not match:
                raise ToolboxError(f"I can't read the formula near '{body[index:index + 10]}'.")
            kind = match.lastindex
            self.tokens.append((("num", "range", "cell", "func", "str", "op")[kind - 1], match.group(kind)))
            index = match.end()
        self.position = 0

    def peek(self):
        """
        The next token without using it.

        Inputs:
            None.

        Returns:
            tuple | None: (kind, text) or None at the end.
        """
        return self.tokens[self.position] if self.position < len(self.tokens) else None

    def take(self, expected=None):
        """
        Use the next token, checking it when expected is given.

        Inputs:
            expected (str | None): The operator text that must come next.

        Returns:
            tuple: (kind, text).
        """
        token = self.peek()
        if token is None or (expected is not None and token[1] != expected):
            raise ToolboxError(f"The formula expects '{expected}'" + (f" but found '{token[1]}'." if token else " at the end."))
        self.position += 1
        return token

    def cell(self, ref):
        """
        A cell's value (an empty cell counts as 0).

        Inputs:
            ref (str): For example "B2".

        Returns:
            float | str: The value.
        """
        ref = ref.upper()
        self.used.append(ref)
        value = self.cells.get(ref, 0)
        if isinstance(value, str) and value.startswith("="):
            raise ToolboxError(f"Cell {ref} holds a formula; give its value instead.")
        return value

    def cell_range(self, ref):
        """
        The values of a rectangular range such as A1:B3.

        Inputs:
            ref (str): The range.

        Returns:
            list: The values, row by row.
        """
        start, end = ref.upper().split(":")
        (c1, r1), (c2, r2) = [re.fullmatch(r"([A-Z]+)(\d+)", part).groups() for part in (start, end)]

        def column_number(letters):
            """
            Column letters as a number (A = 1, Z = 26, AA = 27).

            Inputs:
                letters (str): The column letters.

            Returns:
                int: The column number.
            """
            n = 0
            for ch in letters:
                n = n * 26 + ord(ch) - 64
            return n

        def column_letters(n):
            """
            A column number as letters.

            Inputs:
                n (int): The column number (1 or more).

            Returns:
                str: The letters.
            """
            out = ""
            while n:
                n, rem = divmod(n - 1, 26)
                out = chr(65 + rem) + out
            return out

        a, b = sorted((column_number(c1), column_number(c2)))
        top, bottom = sorted((int(r1), int(r2)))
        if (b - a + 1) * (bottom - top + 1) > 10_000:
            raise ToolboxError("That range is too big (the limit is 10,000 cells).")
        return [self.cell(f"{column_letters(c)}{r}") for r in range(top, bottom + 1) for c in range(a, b + 1)]

    def value(self):
        """
        Evaluate the whole formula.

        Inputs:
            None.

        Returns:
            float | str | bool: The result.
        """
        result = self.comparison()
        if self.peek() is not None:
            raise ToolboxError(f"Unexpected '{self.peek()[1]}' in the formula.")
        return result

    def comparison(self):
        """
        A comparison (=, <>, <, >, <=, >=) or a joined text (&).

        Inputs:
            None.

        Returns:
            object: The value.
        """
        left = self.additive()
        while self.peek() and self.peek()[1] in ("=", "<>", "<", ">", "<=", ">=", "&"):
            op = self.take()[1]
            right = self.additive()
            if op == "&":
                left = f"{_show(left)}{_show(right)}"
                continue
            left = {"=": left == right, "<>": left != right, "<": left < right, ">": left > right,
                    "<=": left <= right, ">=": left >= right}[op]
        return left

    def additive(self):
        """
        Sums and differences.

        Inputs:
            None.

        Returns:
            float: The value.
        """
        left = self.term()
        while self.peek() and self.peek()[1] in "+-" and self.peek()[0] == "op":
            op = self.take()[1]
            right = self.term()
            left = _num(left) + _num(right) if op == "+" else _num(left) - _num(right)
        return left

    def term(self):
        """
        Products and quotients.

        Inputs:
            None.

        Returns:
            float: The value.
        """
        left = self.power()
        while self.peek() and self.peek()[1] in ("*", "/"):
            op = self.take()[1]
            right = self.power()
            if op == "/" and _num(right) == 0:
                raise ToolboxError("#DIV/0! - the formula divides by zero.")
            left = _num(left) * _num(right) if op == "*" else _num(left) / _num(right)
        return left

    def power(self):
        """
        Powers (^, read right to left).

        Inputs:
            None.

        Returns:
            float: The value.
        """
        base = self.unary()
        if self.peek() and self.peek()[1] == "^":
            self.take()
            exponent = self.power()
            if abs(_num(exponent)) > 1000:
                raise ToolboxError("That power is too large.")
            return _num(base) ** _num(exponent)
        return base

    def unary(self):
        """
        A signed value or a percentage.

        Inputs:
            None.

        Returns:
            float: The value.
        """
        if self.peek() and self.peek()[1] in ("-", "+") and self.peek()[0] == "op":
            sign = self.take()[1]
            value = self.unary()
            return -_num(value) if sign == "-" else _num(value)
        value = self.atom()
        if self.peek() and self.peek()[1] == "%":
            self.take()
            value = _num(value) / 100
        return value

    def atom(self):
        """
        A number, text, cell, bracketed formula or function call.

        Inputs:
            None.

        Returns:
            object: The value.
        """
        token = self.peek()
        if token is None:
            raise ToolboxError("The formula ends too early.")
        kind, word = token
        if kind == "num":
            self.take()
            return float(word)
        if kind == "str":
            self.take()
            return word[1:-1]
        if kind == "cell":
            self.take()
            return self.cell(word)
        if kind == "range":
            raise ToolboxError(f"A range such as {word} must be inside a function, e.g. SUM({word}).")
        if word == "(":
            self.take()
            value = self.comparison()
            self.take(")")
            return value
        if kind == "func":
            return self.function()
        raise ToolboxError(f"Unexpected '{word}' in the formula.")

    def function(self):
        """
        A function call: SUM, AVERAGE, MIN, MAX, COUNT, ROUND, ABS, SQRT, IF, AND, OR, NOT, LEN, UPPER, LOWER.

        Inputs:
            None.

        Returns:
            object: The value.
        """
        name = self.take()[1].upper()
        self.take("(")
        args = []
        if self.peek() and self.peek()[1] != ")":
            while True:
                if self.peek()[0] == "range":
                    args.append(self.cell_range(self.take()[1]))
                else:
                    args.append(self.comparison())
                if self.peek() and self.peek()[1] == ",":
                    self.take()
                    continue
                break
        self.take(")")
        flat = [v for a in args for v in (a if isinstance(a, list) else [a])]
        numbers = [v for v in flat if isinstance(v, (int, float)) and not isinstance(v, bool)]
        if name == "SUM":
            return sum(numbers)
        if name == "AVERAGE":
            if not numbers:
                raise ToolboxError("#DIV/0! - AVERAGE of no numbers.")
            return sum(numbers) / len(numbers)
        if name in ("MIN", "MAX"):
            return (min if name == "MIN" else max)(numbers) if numbers else 0
        if name == "COUNT":
            return len(numbers)
        if name == "COUNTA":
            return len([v for v in flat if v not in ("", None)])
        if name == "ROUND":
            digits = int(_num(args[1])) if len(args) > 1 else 0
            return round(_num(args[0]), digits)
        if name in ("ABS", "SQRT"):
            x = _num(args[0])
            if name == "SQRT" and x < 0:
                raise ToolboxError("#NUM! - SQRT of a negative number.")
            return abs(x) if name == "ABS" else x ** 0.5
        if name == "IF":
            if len(args) not in (2, 3):
                raise ToolboxError("IF needs a test, a value if true and (optionally) a value if false.")
            return args[1] if args[0] else (args[2] if len(args) == 3 else False)
        if name in ("AND", "OR"):
            return all(bool(v) for v in flat) if name == "AND" else any(bool(v) for v in flat)
        if name == "NOT":
            return not args[0]
        if name in ("LEN", "UPPER", "LOWER"):
            word = _show(args[0])
            return len(word) if name == "LEN" else (word.upper() if name == "UPPER" else word.lower())
        raise ToolboxError(f"Unknown function {name}. Supported: SUM, AVERAGE, MIN, MAX, COUNT, COUNTA, ROUND, ABS, "
                           "SQRT, IF, AND, OR, NOT, LEN, UPPER, LOWER.")


def _num(value):
    """
    A value as a number (TRUE = 1, FALSE = 0, empty = 0), as spreadsheets do.

    Inputs:
        value (object): The value.

    Returns:
        float: The number.

    Raises:
        ToolboxError: For text that is not a number (#VALUE!).
    """
    if isinstance(value, bool):
        return 1.0 if value else 0.0
    if isinstance(value, (int, float)):
        return value
    if value in ("", None):
        return 0.0
    try:
        return float(value)
    except (TypeError, ValueError):
        raise ToolboxError(f"#VALUE! - '{value}' is text, not a number.")


def _show(value):
    """
    A value as spreadsheet text (1.0 -> "1", True -> "TRUE").

    Inputs:
        value (object): The value.

    Returns:
        str: The text.
    """
    if isinstance(value, bool):
        return "TRUE" if value else "FALSE"
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value)


@cs_operation("middle", "Productivity", 'spreadsheet_formula("=SUM(A1:A3)/COUNT(A1:A3)", {"A1": 4, "A2": 6, "A3": 8})')
def spreadsheet_formula(formula, cells=None):
    """
    Work out a spreadsheet formula, as Excel, Google Sheets or LibreOffice would: numbers, cells (A1), ranges
    (A1:B3), + - * / ^ and %, comparisons, & to join text, and SUM, AVERAGE, MIN, MAX, COUNT, COUNTA, ROUND, ABS,
    SQRT, IF, AND, OR, NOT, LEN, UPPER, LOWER. The formula is read by a small parser, never run as code.

    Inputs:
        formula (str):      For example "=IF(B2>=50, \"pass\", \"fail\")".
        cells (dict | None): Cell values, e.g. {"A1": 4, "B2": 61, "C1": "Asha"} (empty cells count as 0).

    Returns:
        dict: {"formula", "value", "cells used"}.
    """
    source = limited_text(formula, "formula", 2000)
    if cells is not None and not isinstance(cells, dict):
        raise ToolboxError("'cells' must be a dictionary such as {\"A1\": 5}.")
    reader = _Formula(source, cells or {})
    value = reader.value()
    if isinstance(value, float) and value.is_integer() and abs(value) < 1e15:
        value = int(value)
    return {"formula": source, "value": tidy(value) if isinstance(value, float) else value,
            "cells used": sorted(set(reader.used), key=lambda r: (re.sub(r"\d", "", r), int(re.sub(r"\D", "", r))))}


@cs_operation("middle", "Productivity", 'typing_speed(60, characters=250, errors=5)')
def typing_speed(seconds, characters=None, errors=0, target=None, typed=None):
    """
    Typing speed in words per minute (a "word" is 5 characters) and accuracy. Give the characters typed and the
    errors, or the text you were meant to type and what you typed, and the errors are counted for you.

    Inputs:
        seconds (float):         How long the typing took.
        characters (int | None): Characters typed (spaces count).
        errors (int):            Uncorrected mistakes.
        target (str | None):     The text you were copying.
        typed (str | None):      What you actually typed.

    Returns:
        dict: {"gross WPM", "net WPM", "accuracy (%)", "characters", "errors"}.
    """
    time = positive(seconds, "seconds")
    if target is not None or typed is not None:
        goal, got = limited_text(target, "target", 20_000), limited_text(typed, "typed", 20_000)
        if len(goal) * len(got) > 4_000_000:
            raise ToolboxError("The texts are too long to compare (about 2,000 characters each at most).")
        # errors = the fewest single-character insertions, deletions and substitutions (Levenshtein distance),
        # so one missed letter counts once instead of shifting every later letter
        previous = list(range(len(got) + 1))
        for i, a in enumerate(goal, 1):
            current = [i]
            for j, b in enumerate(got, 1):
                current.append(min(previous[j] + 1, current[j - 1] + 1, previous[j - 1] + (a != b)))
            previous = current
        errors = previous[-1]
        characters = len(got)
    chars = integer(characters, "characters", minimum=1)
    mistakes = integer(errors, "errors", minimum=0)
    minutes = time / 60
    gross = chars / 5 / minutes
    return tidy({"gross WPM": gross, "net WPM": max(0.0, gross - mistakes / minutes),
                 "accuracy (%)": max(0.0, 100 * (chars - mistakes) / chars), "characters": chars, "errors": mistakes}, 4)


# ---------------------------------------------------------------------------- middle: internet

@cs_operation("middle", "Internet", 'url_parts("https://www.example.org/search?q=robots&lang=en#results")')
def url_parts(url):
    """
    Take a web address (URL) apart - scheme, domain, top-level domain, port, path, query and fragment - and point
    out warning signs of a fake or unsafe link (no HTTPS, an IP address or an @ in the address, look-alike
    letters, very many subdomains).

    Inputs:
        url (str): The address, e.g. "https://www.example.org/page?id=3".

    Returns:
        dict: {"scheme", "host", "top-level domain", "port", "path", "query", "fragment", "secure", "warnings"}.
    """
    raw = limited_text(url, "url", 4000)
    parts = urllib.parse.urlsplit(raw if "://" in raw else "http://" + raw)
    host = parts.hostname or ""
    if not host:
        raise ToolboxError("That does not look like a web address.")
    try:
        port = parts.port
    except ValueError:
        raise ToolboxError("The port in that address is not a number from 0 to 65535.")
    default_port = {"http": 80, "https": 443, "ftp": 21}.get(parts.scheme)
    warnings = []
    if parts.scheme != "https":
        warnings.append("not HTTPS: what you send is not encrypted")
    if re.fullmatch(r"[\d.]+|\[[0-9a-f:]+\]", host) or ":" in host:
        warnings.append("the host is a bare IP address, not a name")
    if "@" in parts.netloc:
        warnings.append("the address contains '@': everything before it is ignored, a common trick")
    if "xn--" in host:
        warnings.append("the domain uses look-alike (international) letters - check it carefully")
    if host.count(".") >= 4:
        warnings.append("many subdomains: the real site is the part just before the top-level domain")
    labels = host.split(".")
    return {"scheme": parts.scheme, "host": host, "top-level domain": labels[-1] if len(labels) > 1 else None,
            "registered domain": ".".join(labels[-2:]) if len(labels) > 1 else host,
            "port": port or default_port, "path": parts.path or "/",
            "query": dict(urllib.parse.parse_qsl(parts.query)), "fragment": parts.fragment or None,
            "secure": parts.scheme == "https", "warnings": warnings}


SOURCE_QUESTIONS = {
    "currency": "Is it recent, or updated? (1 = very old, 5 = up to date)",
    "relevance": "Does it answer your actual question? (1 = not really, 5 = exactly)",
    "authority": "Is the author or site an expert you can name and check? (1 = anonymous, 5 = recognised expert)",
    "accuracy": "Can you check its facts in other good sources? Does it cite evidence? (1 = no, 5 = yes)",
    "purpose": "Is it written to inform, rather than to sell, persuade or get clicks? (1 = selling, 5 = informing)",
}


@cs_operation("middle", "Internet", 'source_check({"currency": 4, "relevance": 5, "authority": 2, "accuracy": 3, "purpose": 4})')
def source_check(scores=None):
    """
    Judge a website or article with the CRAAP test - currency, relevance, authority, accuracy and purpose - each
    scored 1 to 5. Without scores, the five questions to ask.

    Inputs:
        scores (dict | None): {"currency", "relevance", "authority", "accuracy", "purpose"}, each 1-5.

    Returns:
        dict: {"total" (out of 25), "verdict", "weakest"} or the questions.
    """
    if scores is None:
        return {"questions": SOURCE_QUESTIONS}
    if not isinstance(scores, dict):
        raise ToolboxError("'scores' must be a dictionary of the five scores.")
    missing = [k for k in SOURCE_QUESTIONS if k not in scores]
    if missing:
        raise ToolboxError(f"Give a score (1-5) for: {', '.join(missing)}.")
    values = {k: integer(scores[k], k, minimum=1, maximum=5) for k in SOURCE_QUESTIONS}
    total = sum(values.values())
    verdict = ("reliable - good to use" if total >= 20 and min(values.values()) >= 3 else
               "use with care - check it against other sources" if total >= 13 else "not reliable - find a better source")
    low = min(values.values())
    return {"total": total, "out of": 25, "verdict": verdict,
            "weakest": [k for k, v in values.items() if v == low], "ask yourself": [SOURCE_QUESTIONS[k] for k, v in
                                                                                   values.items() if v == low]}


# ---------------------------------------------------------------------------- middle: computational thinking

@cs_operation("middle", "Computational thinking", 'binary_number(45)')
def binary_number(value):
    """
    Change a whole number into binary, or binary into a normal (denary) number, showing the place values
    (128, 64, 32, 16, 8, 4, 2, 1) so the working is clear.

    Inputs:
        value (int | str): A whole number 0-4294967295, or binary digits as text such as "101101".

    Returns:
        dict: {"denary", "binary", "place values used", "working"}.
    """
    if isinstance(value, str):
        digits = value.strip().replace(" ", "")
        if digits.lower().startswith("0b"):
            digits = digits[2:]
        if not digits or set(digits) - {"0", "1"} or len(digits) > 32:
            raise ToolboxError("Binary must be 1 to 32 digits of 0 and 1, e.g. \"101101\".")
        n = int(digits, 2)
    else:
        n = integer(value, "value", minimum=0, maximum=2 ** 32 - 1)
    width = max(8, -(-n.bit_length() // 4) * 4)
    binary = format(n, "b").zfill(width)
    places = [2 ** p for p in range(width - 1, -1, -1)]
    used = [p for p, bit in zip(places, binary) if bit == "1"]
    working = " + ".join(str(p) for p in used) + f" = {n}" if used else "0"
    return {"denary": n, "binary": binary, "place values used": used, "working": working,
            "bits needed": max(1, n.bit_length())}


# ---------------------------------------------------------------------------- middle: programming

PYTHON_ERRORS = {
    "SyntaxError": ("Python cannot read the line - the grammar is wrong.",
                    "Look for a missing colon after if/for/def, a missing bracket or quote, or = where == is meant."),
    "IndentationError": ("The spaces at the start of a line are wrong.",
                         "Lines inside if/for/def must be indented the same amount (4 spaces), and nothing else."),
    "TabError": ("Tabs and spaces are mixed for indentation.", "Use 4 spaces everywhere; turn tabs into spaces."),
    "NameError": ("A name is used that Python does not know.",
                  "Check the spelling and capitals, and that the variable is given a value (or imported) before use."),
    "TypeError": ("A value of the wrong type was used, e.g. adding text to a number.",
                  "Convert first: str(n) to join with text, int(text) to do maths; check how many arguments you pass."),
    "ValueError": ("The type is right but the value is not, e.g. int(\"hello\").",
                   "Check the input before converting it, or use try/except."),
    "IndexError": ("A list position does not exist.", "Lists start at 0, so the last item is len(items) - 1."),
    "KeyError": ("A dictionary has no such key.", "Check the key's spelling, or use d.get(key) to avoid the error."),
    "ZeroDivisionError": ("Something was divided by zero.", "Check the divisor is not 0 before dividing."),
    "AttributeError": ("The value has no such method or attribute.",
                       "Check the spelling and the value's type (print(type(x))); None has no attributes."),
    "ModuleNotFoundError": ("The module to import is not installed or misspelt.",
                            "Check the name, or install it with pip install <name>."),
    "ImportError": ("Something could not be imported from a module.", "Check the name exists in that module."),
    "FileNotFoundError": ("The file does not exist where Python looked.",
                          "Check the name and the folder; the path is relative to where the program runs."),
    "RecursionError": ("A function called itself too many times.",
                       "Make sure the recursion has a base case that is always reached."),
    "UnboundLocalError": ("A variable is used inside a function before it is given a value there.",
                          "Give it a value first, or pass it in as a parameter."),
    "OverflowError": ("A number became too large.", "Use smaller numbers or integers (which have no limit)."),
    "AssertionError": ("An assert statement found its condition false.", "Your test caught a bug: check the values."),
    "KeyboardInterrupt": ("The program was stopped with Ctrl+C.", "Nothing is wrong - you stopped it."),
    "StopIteration": ("next() was called when nothing was left.", "Use a for loop, or give next() a default."),
    "PermissionError": ("The program is not allowed to open that file.", "Close the file in other programs, or check "
                        "the folder's permissions."),
}


@cs_operation("middle", "Programming", 'python_error("NameError: name \'scroe\' is not defined")')
def python_error(message):
    """
    Explain a Python error message in plain words and say how to fix it. Paste the last line of the error, or the
    whole traceback (the line number is found too).

    Inputs:
        message (str): For example "TypeError: can only concatenate str (not \"int\") to str".

    Returns:
        dict: {"error", "meaning", "how to fix", "line", "detail"}.
    """
    raw = limited_text(message, "message", 20_000)
    found = None
    for line in reversed(raw.splitlines()):
        match = re.match(r"\s*(?:[\w.]+\.)?([A-Z]\w*(?:Error|Exception|Interrupt|Iteration))\b:?\s*(.*)", line)
        if match:
            found = match
            break
    if not found:
        raise ToolboxError("I can't find an error name such as NameError or TypeError in that message.")
    name, detail = found.group(1), found.group(2).strip()
    lines = re.findall(r'line (\d+)', raw)
    meaning, fix = PYTHON_ERRORS.get(name, ("An error Python raised.", "Read the message and the line it points at."))
    specific = None
    match = re.search(r"name '(\w+)' is not defined", detail)
    if match:
        specific = f"'{match.group(1)}' is used but never defined - a typo, or a missing assignment or import?"
    match = re.search(r"can only concatenate str \(not \"(\w+)\"\) to str", detail)
    if match:
        specific = f"You joined text and a {match.group(1)}; wrap the {match.group(1)} in str(...) or use an f-string."
    match = re.search(r"'(\w+)' object has no attribute '(\w+)'", detail)
    if match:
        specific = f"A {match.group(1)} has no '{match.group(2)}'. Is the value the type you expect?"
    if "expected ':'" in detail:
        specific = "Add a colon (:) at the end of the if, for, while, def or class line."
    if "invalid literal for int()" in detail:
        specific = "The text is not a whole number, so int() cannot convert it."
    return {"error": name, "meaning": meaning, "how to fix": fix, "line": int(lines[-1]) if lines else None,
            "detail": specific or detail or None}


VOID_TAGS = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}


@cs_operation("middle", "Programming", 'html_check("<html><body><h1>Hi</h1><p>Hello <b>world</p></body></html>")')
def html_check(html):
    """
    Check a simple web page's HTML: tags that are never closed, closed in the wrong order or closed but never
    opened, images without alt text, a missing title or language, and the page's heading outline.

    Inputs:
        html (str): The HTML source.

    Returns:
        dict: {"ok", "problems", "tags", "headings"}.
    """
    source = limited_text(html, "html", 200_000)
    source = re.sub(r"<!--.*?-->", "", source, flags=re.S)
    stack, problems, counts, headings = [], [], {}, []
    for match in re.finditer(r"<(/?)([a-zA-Z][a-zA-Z0-9-]*)([^>]*)>", source):
        closing, tag, attributes = match.group(1) == "/", match.group(2).lower(), match.group(3)
        line = source.count("\n", 0, match.start()) + 1
        if not closing:
            counts[tag] = counts.get(tag, 0) + 1
            if tag == "img" and not re.search(r"\balt\s*=", attributes, re.I):
                problems.append(f"line {line}: <img> has no alt text (screen readers need it)")
            if re.fullmatch(r"h[1-6]", tag):
                end = re.search(fr"</{tag}\s*>", source[match.end():], re.I)
                inner = source[match.end():match.end() + end.start()] if end else ""
                headings.append({"level": int(tag[1]), "text": re.sub(r"<[^>]+>", "", inner).strip()})
            if tag in VOID_TAGS or attributes.rstrip().endswith("/"):
                continue
            stack.append((tag, line))
        else:
            if tag in VOID_TAGS:
                problems.append(f"line {line}: </{tag}> - <{tag}> never needs closing")
                continue
            if not any(t == tag for t, _ in stack):
                problems.append(f"line {line}: </{tag}> closes a tag that is not open")
                continue
            while stack and stack[-1][0] != tag:
                unclosed, at = stack.pop()
                problems.append(f"line {at}: <{unclosed}> is not closed before </{tag}> (line {line})")
            stack.pop()
    for tag, at in stack:
        problems.append(f"line {at}: <{tag}> is never closed")
    if "html" in counts:
        if "title" not in counts:
            problems.append("the page has no <title>")
        if not re.search(r"<html[^>]*\blang\s*=", source, re.I):
            problems.append("<html> has no lang attribute (e.g. lang=\"en\")")
    levels = [h["level"] for h in headings]
    for a, b in zip(levels, levels[1:]):
        if b > a + 1:
            problems.append(f"heading levels jump from h{a} to h{b}")
            break
    return {"ok": not problems, "problems": problems, "tags": counts, "headings": headings}


# ---------------------------------------------------------------------------- middle: awareness

def _luhn_ok(digits):
    """
    The Luhn check used by payment-card numbers.

    Inputs:
        digits (str): The digits only.

    Returns:
        bool: True if the check digit is right.
    """
    total = 0
    for index, ch in enumerate(reversed(digits)):
        d = int(ch)
        if index % 2:
            d = d * 2 - 9 if d > 4 else d * 2
        total += d
    return total % 10 == 0


PERSONAL_PATTERNS = [
    ("email address", re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b")),
    ("phone number", re.compile(r"(?<![\w])(?:\+\d{1,3}[ -]?)?(?:\(?\d{2,5}\)?[ -]?)?\d{3,5}[ -]?\d{3,5}\b")),
    ("street address", re.compile(r"\b\d{1,5}\s+(?:[A-Z][a-z]+\s){1,3}(?:Street|St|Road|Rd|Lane|Ln|Avenue|Ave|Drive|"
                                  r"Dr|Close|Way|Nagar|Marg|Colony)\b")),
    ("postcode or PIN code", re.compile(r"\b(?:[A-Z]{1,2}\d[A-Z\d]? ?\d[A-Z]{2}|\d{3} ?\d{3})\b")),
    ("date of birth", re.compile(r"\b(?:born|birthday|dob|date of birth)\b[^.\n]{0,25}\d", re.I)),
    ("password", re.compile(r"\b(?:password|passcode|pin)\s*(?:is|:|=)\s*\S+", re.I)),
    ("school name", re.compile(r"\b(?:[A-Z][a-z]+\s){1,4}(?:School|Academy|Vidyalaya|College)\b")),
]


@cs_operation("middle", "Awareness", 'personal_data_check("Hi, I\'m Sam from Green Park School, call me on 07700 900123")')
def personal_data_check(text_to_check):
    """
    Spot personal details in a message before it is posted or shared online - email addresses, phone numbers,
    home addresses and postcodes, dates of birth, passwords, school names and card numbers - with advice. The
    text is only scanned, never stored.

    Inputs:
        text_to_check (str): The message or post.

    Returns:
        dict: {"safe to share", "found": [{"kind", "where"}], "advice"}.
    """
    words = limited_text(text_to_check, "text_to_check", 50_000)
    candidates = []                                   # (start, end, kind, snippet), most specific kinds first
    for match in re.finditer(r"\b(?:\d[ -]?){13,19}\b", words):
        digits = re.sub(r"\D", "", match.group(0))
        if _luhn_ok(digits):
            candidates.append((match.start(), match.end(), "payment card number", digits))
    for kind, pattern in PERSONAL_PATTERNS:
        for match in pattern.finditer(words):
            snippet = match.group(0)
            if kind == "phone number" and len(re.sub(r"\D", "", snippet)) < 8:
                continue
            candidates.append((match.start(), match.end(), kind, snippet))
    found, taken = [], []
    for start, end, kind, snippet in candidates:      # a card is not also a phone number; a phone not a postcode
        if any(start < b and a < end for a, b in taken):
            continue
        taken.append((start, end))
        found.append({"kind": kind, "where": f"characters {start}-{end}",
                      "hidden": snippet[:2] + "•" * max(0, len(snippet) - 2)})
    found.sort(key=lambda item: int(item["where"].split()[1].split("-")[0]))
    advice = ("Looks fine to share." if not found else
              "Remove these before posting. Strangers can use a name, school and address together to find someone; "
              "never share passwords or card numbers at all, and ask a trusted adult if you are unsure.")
    return {"safe to share": not found, "found": found, "advice": advice}
