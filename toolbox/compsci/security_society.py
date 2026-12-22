"""
toolbox/compsci/security_society.py

Security, graphics and computing in society (the study roadmap's high-school and university stages). Each
group name below is a roadmap group of the calculator's stage:

High school
    Society:                   caesar_cipher (with frequency-analysis cracking), vigenere_cipher, password_entropy
University
    Security:                  hash_digest (SHA-2, SHA-3, BLAKE2, MD5 and SHA-1 with warnings, HMAC, the avalanche
                               effect)
    Graphics and interaction:  colour_convert (hex, RGB, HSL, HSV, CMYK and the WCAG contrast ratio for
                               accessibility), bresenham_line (drawing a line on a pixel grid)
    Society:                   computing_history (a timeline of computing)

The maths library already has RSA, Diffie-Hellman and modular arithmetic for public-key cryptography.
"""

import colorsys
import hashlib
import hmac
import math
import re

from ..errors import ToolboxError
from ._base import cs_operation, integer, limited_text, number, pick, positive, text, tidy

# English letter frequencies (%), for cracking substitution ciphers by frequency analysis
ENGLISH = {"a": 8.17, "b": 1.49, "c": 2.78, "d": 4.25, "e": 12.70, "f": 2.23, "g": 2.02, "h": 6.09, "i": 6.97,
           "j": 0.15, "k": 0.77, "l": 4.03, "m": 2.41, "n": 6.75, "o": 7.51, "p": 1.93, "q": 0.10, "r": 5.99,
           "s": 6.33, "t": 9.06, "u": 2.76, "v": 0.98, "w": 2.36, "x": 0.15, "y": 1.97, "z": 0.07}


def _shift_text(message, shift):
    """
    Shift every letter of a message along the alphabet, keeping case and leaving other characters alone.

    Inputs:
        message (str): The text.
        shift (int):   How many places (negative to go back).

    Returns:
        str: The shifted text.
    """
    out = []
    for ch in message:
        if "a" <= ch <= "z":
            out.append(chr((ord(ch) - 97 + shift) % 26 + 97))
        elif "A" <= ch <= "Z":
            out.append(chr((ord(ch) - 65 + shift) % 26 + 65))
        else:
            out.append(ch)
    return "".join(out)


COMMON_WORDS = set("the be to of and a in that have i it for not on with he as you do at this but his by from they we "
                   "say her she or an will my one all would there their what so up out if about who get which go me "
                   "when make can like time no just him know take people into year your good some could them see "
                   "other than then now look only come its over think also back after use two how our work first "
                   "well way even new want because any these give day most us is are was were has had been".split())


def _english_words(message):
    """
    How many of a text's words are common English words (a strong sign that a decryption is right).

    Inputs:
        message (str): The text.

    Returns:
        int: The count.
    """
    return sum(1 for w in re.findall(r"[a-z]+", message.lower()) if w in COMMON_WORDS)


def _chi_squared(message):
    """
    How unlike English a text's letter frequencies are (lower is more English-like).

    Inputs:
        message (str): The text.

    Returns:
        float: The chi-squared statistic over the 26 letters.
    """
    letters = [c for c in message.lower() if "a" <= c <= "z"]
    n = len(letters) or 1
    counts = {c: 0 for c in ENGLISH}
    for c in letters:
        counts[c] += 1
    return sum((counts[c] - n * p / 100) ** 2 / (n * p / 100) for c, p in ENGLISH.items())


@cs_operation("high", "Society", 'caesar_cipher("Meet me at the library at noon", 3)')
def caesar_cipher(message, shift=3, decrypt=False, crack=False):
    """
    The Caesar cipher: shift every letter a fixed number of places along the alphabet. Encrypt, decrypt - or
    crack a message without the key by trying all 25 shifts and choosing the one that reads most like English
    (common words, then letter frequencies - frequency analysis), which shows why it is not secure.

    Inputs:
        message (str):  The text.
        shift (int):    The key, 0-25 (default 3, as Julius Caesar used).
        decrypt (bool): Shift back instead.
        crack (bool):   Find the shift without knowing it.

    Returns:
        dict: {"result", "shift"} and, when cracking, "best guesses".
    """
    words = limited_text(message, "message", 100_000, strip=False)
    if crack:
        # rank every shift: most common English words first, then letter frequencies closest to English
        scored = sorted((-_english_words(_shift_text(words, -k)), _chi_squared(_shift_text(words, -k)), k)
                        for k in range(26))
        best = scored[0][2]
        return tidy({"result": _shift_text(words, -best), "shift": best,
                     "best guesses": [{"shift": k, "text": _shift_text(words, -k)[:80], "common words": -w,
                                       "chi-squared": chi} for w, chi, k in scored[:3]],
                     "note": "ranked by common English words, then by chi-squared against English letter "
                             "frequencies (lower = more English); very short messages may need a person to choose"}, 5)
    key = integer(shift, "shift", -25, 25) % 26
    return {"result": _shift_text(words, -key if decrypt else key), "shift": key, "mode": "decrypt" if decrypt else
            "encrypt"}


@cs_operation("high", "Society", 'vigenere_cipher("ATTACK AT DAWN", "LEMON")')
def vigenere_cipher(message, key, decrypt=False):
    """
    The Vigenère cipher: each letter is shifted by the matching letter of a repeated keyword, so the same letter
    encrypts differently in different places - stronger than Caesar, but broken in the 1800s by finding the key
    length (Kasiski) and then doing frequency analysis on each shift.

    Inputs:
        message (str):  The text (letters are changed; spaces and punctuation are kept).
        key (str):      The keyword (letters only).
        decrypt (bool): Decrypt instead.

    Returns:
        dict: {"result", "key", "mode"}.
    """
    words = limited_text(message, "message", 100_000, strip=False)
    keyword = text(key, "key").lower()
    if not re.fullmatch(r"[a-z]+", keyword):
        raise ToolboxError("The key must be letters only.")
    shifts = [ord(c) - 97 for c in keyword]
    out, index = [], 0
    for ch in words:
        if ch.isascii() and ch.isalpha():
            k = shifts[index % len(shifts)] * (-1 if decrypt else 1)
            out.append(_shift_text(ch, k))
            index += 1
        else:
            out.append(ch)
    return {"result": "".join(out), "key": keyword.upper(), "mode": "decrypt" if decrypt else "encrypt"}


@cs_operation("high", "Society", 'password_entropy("correct horse battery staple")')
def password_entropy(password=None, length=None, pool=None, guesses_per_second=1e10):
    """
    How hard a password is to guess by brute force: its entropy in bits (length × log₂ of the character pool) and
    how long trying half of all possibilities would take at a given guessing speed. This is an upper bound - a
    password made of dictionary words or patterns is far weaker than its length suggests.

    Inputs:
        password (str | None):       A password, to estimate from its character types (it is not kept).
        length (int | None):         Or: the length of a randomly generated password ...
        pool (int | None):           ... and the number of possible characters (26, 62, 94 ...).
        guesses_per_second (float):  Attacker speed (default 10^10, a GPU rig against a fast hash).

    Returns:
        dict: {"pool", "length", "entropy (bits)", "combinations", "average crack time", "rating"}.
    """
    speed = positive(guesses_per_second, "guesses_per_second")
    if password is not None:
        if not isinstance(password, str) or not password:
            raise ToolboxError("'password' must be non-empty text.")
        size = (26 * bool(re.search(r"[a-z]", password)) + 26 * bool(re.search(r"[A-Z]", password)) +
                10 * bool(re.search(r"\d", password)) + 33 * bool(re.search(r"[^A-Za-z0-9]", password)))
        n = len(password)
    else:
        n = integer(length, "length", 1, 1000)
        size = integer(pool, "pool", 2, 1_000_000)
    bits = n * math.log2(size)
    seconds_log10 = (bits - 1) * math.log10(2) - math.log10(speed)          # half the space on average
    from .algorithms import _human_time
    rating = ("very weak" if bits < 28 else "weak" if bits < 36 else "reasonable" if bits < 60 else
              "strong" if bits < 128 else "very strong")
    return tidy({"pool": size, "length": n, "entropy (bits)": bits,
                 "combinations": f"about 10^{bits * math.log10(2):.1f}" if bits > 50 else round(2 ** bits),
                 "average crack time": _human_time(seconds_log10), "rating": rating,
                 "note": "assumes every character was chosen at random; real passwords with words or patterns are "
                         "much weaker - use a password manager or several random words"}, 5)


# ---------------------------------------------------------------------------- hashing

HASHES = {"md5": "broken - collisions can be made in seconds; never use for security",
          "sha1": "broken - a collision was published in 2017 (SHAttered); do not use for security",
          "sha256": "secure (SHA-2)", "sha384": "secure (SHA-2)", "sha512": "secure (SHA-2)",
          "sha3_256": "secure (SHA-3, Keccak)", "sha3_512": "secure (SHA-3, Keccak)", "blake2b": "secure (BLAKE2)",
          "blake2s": "secure (BLAKE2)"}


@cs_operation("university", "Security", 'hash_digest("abc", "sha256")')
def hash_digest(message, algorithm="sha256", key=None, compare_with=None):
    """
    The cryptographic hash of a message (SHA-256 and others): a fixed-size fingerprint that changes completely
    when one bit of the input changes (the avalanche effect, measured here), whether the algorithm is still safe,
    and optionally an HMAC with a secret key or a constant-time comparison with an expected digest. For storing
    passwords use a slow salted hash (Argon2, bcrypt, scrypt), not a plain hash.

    Inputs:
        message (str):            The text (hashed as UTF-8).
        algorithm (str):          sha256, sha384, sha512, sha3_256, sha3_512, blake2b, blake2s, sha1 or md5.
        key (str | None):         A secret key, to compute an HMAC instead.
        compare_with (str | None): An expected hex digest to check against.

    Returns:
        dict: {"digest", "bits", "status", "avalanche (bits changed)", "matches"}.
    """
    if not isinstance(message, str):
        raise ToolboxError("'message' must be text.")
    if len(message) > 1_000_000:
        raise ToolboxError("The message can be at most 1,000,000 characters.")
    kind = pick(list(HASHES), algorithm.replace("-", "_") if isinstance(algorithm, str) else algorithm, "algorithm")
    data = message.encode("utf-8")
    if key is not None:
        secret = text(key, "key").encode("utf-8")
        digest = hmac.new(secret, data, kind).hexdigest()
        flipped = hmac.new(secret, _flip_first_bit(data), kind).hexdigest()
    else:
        digest = hashlib.new(kind, data).hexdigest()
        flipped = hashlib.new(kind, _flip_first_bit(data)).hexdigest()
    bits = len(digest) * 4
    changed = bin(int(digest, 16) ^ int(flipped, 16)).count("1")
    result = {"algorithm": kind, "hmac": key is not None, "digest": digest, "bits": bits, "status": HASHES[kind],
              "avalanche (bits changed)": changed, "avalanche (%)": round(100 * changed / bits, 1),
              "note": "flipping the first bit of the input changed about half of the output bits"}
    if compare_with is not None:
        result["matches"] = hmac.compare_digest(digest, text(compare_with, "compare_with").lower())
    return result


def _flip_first_bit(data):
    """
    The same bytes with the lowest bit of the first byte flipped (an empty message becomes one zero byte).

    Inputs:
        data (bytes): The message.

    Returns:
        bytes: The changed message.
    """
    return bytes([data[0] ^ 1]) + data[1:] if data else b"\0"


# ---------------------------------------------------------------------------- graphics and interaction

NAMED_COLOURS = {"black": "#000000", "white": "#ffffff", "red": "#ff0000", "green": "#008000", "lime": "#00ff00",
                 "blue": "#0000ff", "yellow": "#ffff00", "cyan": "#00ffff", "magenta": "#ff00ff", "grey": "#808080",
                 "gray": "#808080", "silver": "#c0c0c0", "maroon": "#800000", "navy": "#000080", "olive": "#808000",
                 "purple": "#800080", "teal": "#008080", "orange": "#ffa500", "pink": "#ffc0cb",
                 "rebeccapurple": "#663399"}


def _rgb(colour, name):
    """
    Read a colour: #rgb, #rrggbb, rgb(r, g, b), hsl(h, s%, l%), a CSS colour name or a list of three 0-255 numbers.

    Inputs:
        colour (str | list): The colour.
        name (str):          Name used in error messages.

    Returns:
        tuple[int, int, int]: Red, green, blue (0-255).
    """
    if isinstance(colour, (list, tuple)):
        if len(colour) != 3:
            raise ToolboxError(f"'{name}' must have three values (red, green, blue).")
        return tuple(integer(round(number(v, name)), name, 0, 255) for v in colour)
    raw = text(colour, name).strip().lower()
    raw = NAMED_COLOURS.get(raw, raw)
    match = re.fullmatch(r"#?([0-9a-f]{3}|[0-9a-f]{6})", raw)
    if match:
        h = match.group(1)
        if len(h) == 3:
            h = "".join(c * 2 for c in h)
        return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
    match = re.fullmatch(r"rgba?\(\s*(\d+)\s*[, ]\s*(\d+)\s*[, ]\s*(\d+)\s*(?:[,/]\s*[\d.]+%?\s*)?\)", raw)
    if match:
        return tuple(integer(int(v), name, 0, 255) for v in match.groups())
    match = re.fullmatch(r"hsla?\(\s*([\d.]+)(?:deg)?\s*[, ]\s*([\d.]+)%\s*[, ]\s*([\d.]+)%\s*(?:[,/]\s*[\d.]+%?\s*)?\)", raw)
    if match:
        h, s, l_ = (float(v) for v in match.groups())
        r, g, b = colorsys.hls_to_rgb((h % 360) / 360, min(l_, 100) / 100, min(s, 100) / 100)
        return tuple(round(v * 255) for v in (r, g, b))
    raise ToolboxError(f"I can't read the colour '{colour}'. Use #ff8800, rgb(255, 136, 0), hsl(32, 100%, 50%) or a "
                       "name such as navy.")


def _luminance(rgb):
    """
    WCAG relative luminance of an sRGB colour.

    Inputs:
        rgb (tuple): Red, green, blue (0-255).

    Returns:
        float: 0 (black) to 1 (white).
    """
    def channel(v):
        """
        Linearise one sRGB channel.

        Inputs:
            v (int): The channel (0-255).

        Returns:
            float: The linear value.
        """
        c = v / 255
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (channel(v) for v in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


@cs_operation("university", "Graphics and interaction", 'colour_convert("#1a73e8", background="#ffffff")')
def colour_convert(colour, background=None):
    """
    Convert a colour between hex, RGB, HSL, HSV and CMYK - and, with a background colour, the WCAG 2 contrast
    ratio and whether the pair is readable enough for normal text (AA needs 4.5:1, AAA 7:1) and large text
    (AA 3:1, AAA 4.5:1), the accessibility check every interface should pass.

    Inputs:
        colour (str | list):  The colour, e.g. "#1a73e8", "rgb(26, 115, 232)", "hsl(214, 82%, 51%)" or "navy".
        background (str | list | None): A second colour to check contrast against.

    Returns:
        dict: {"hex", "rgb", "hsl", "hsv", "cmyk", "luminance", "contrast"}.
    """
    r, g, b = _rgb(colour, "colour")
    h, l_, s = colorsys.rgb_to_hls(r / 255, g / 255, b / 255)
    hv, sv, vv = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
    k = 1 - max(r, g, b) / 255
    cmyk = [0, 0, 0, 100] if k == 1 else [round(100 * (1 - v / 255 - k) / (1 - k)) for v in (r, g, b)] + [round(100 * k)]
    result = {"hex": "#{:02x}{:02x}{:02x}".format(r, g, b), "rgb": [r, g, b],
              "hsl": [round(h * 360), round(s * 100), round(l_ * 100)],
              "hsv": [round(hv * 360), round(sv * 100), round(vv * 100)], "cmyk": cmyk,
              "luminance": round(_luminance((r, g, b)), 4)}
    if background is not None:
        other = _rgb(background, "background")
        a, c = sorted((_luminance((r, g, b)), _luminance(other)), reverse=True)
        ratio = (a + 0.05) / (c + 0.05)
        result["contrast"] = {"against": "#{:02x}{:02x}{:02x}".format(*other), "ratio": f"{ratio:.2f}:1",
                              "value": round(ratio, 2),
                              "normal text AA": ratio >= 4.5, "normal text AAA": ratio >= 7,
                              "large text AA": ratio >= 3, "large text AAA": ratio >= 4.5}
    return result


@cs_operation("university", "Graphics and interaction", 'bresenham_line(0, 0, 6, 4)')
def bresenham_line(x0, y0, x1, y1):
    """
    The pixels Bresenham's line algorithm lights up between two points, using only whole-number additions and
    comparisons - the classic rasterisation algorithm - with a small drawing of the line.

    Inputs:
        x0, y0 (int): The start pixel.
        x1, y1 (int): The end pixel.

    Returns:
        dict: {"pixels", "count", "drawing" (for lines up to 60 × 30 pixels)}.
    """
    a, b = integer(x0, "x0", -10_000, 10_000), integer(y0, "y0", -10_000, 10_000)
    c, d = integer(x1, "x1", -10_000, 10_000), integer(y1, "y1", -10_000, 10_000)
    dx, dy = abs(c - a), -abs(d - b)
    sx, sy = (1 if a < c else -1), (1 if b < d else -1)
    error, x, y, pixels = dx + dy, a, b, []
    while True:
        pixels.append([x, y])
        if x == c and y == d:
            break
        doubled = 2 * error
        if doubled >= dy:
            error += dy
            x += sx
        if doubled <= dx:
            error += dx
            y += sy
    result = {"pixels": pixels[:2000], "count": len(pixels)}
    width, height = abs(c - a) + 1, abs(d - b) + 1
    if width <= 60 and height <= 30:
        left, bottom = min(a, c), min(b, d)
        grid = [["·"] * width for _ in range(height)]
        for px, py in pixels:
            grid[height - 1 - (py - bottom)][px - left] = "█"
        result["drawing"] = ["".join(row) for row in grid]
    return result


# ---------------------------------------------------------------------------- society

HISTORY = [
    (1843, "Ada Lovelace publishes the first algorithm meant for a machine (Babbage's Analytical Engine)", "Ada Lovelace"),
    (1936, "Turing machines and the halting problem: the limits of computation", "Alan Turing"),
    (1937, "Boolean logic applied to switching circuits", "Claude Shannon"),
    (1943, "Colossus breaks German Lorenz ciphers at Bletchley Park", "Tommy Flowers"),
    (1945, "ENIAC runs; the von Neumann stored-program architecture is described", "John von Neumann"),
    (1947, "The transistor is invented at Bell Labs", "Bardeen, Brattain and Shockley"),
    (1948, "Information theory: the bit", "Claude Shannon"),
    (1952, "The first compiler (A-0)", "Grace Hopper"),
    (1956, "The Dartmouth workshop names 'artificial intelligence'", "McCarthy, Minsky, Rochester and Shannon"),
    (1957, "FORTRAN, the first widely used high-level language", "John Backus"),
    (1958, "The integrated circuit", "Jack Kilby and Robert Noyce"),
    (1965, "Moore's law: transistor counts double about every two years", "Gordon Moore"),
    (1969, "ARPANET sends its first message; Unix begins at Bell Labs", "Kleinrock; Thompson and Ritchie"),
    (1969, "Apollo guidance software takes people to the Moon", "Margaret Hamilton"),
    (1971, "The first microprocessor, the Intel 4004", "Federico Faggin, Ted Hoff, Masatoshi Shima"),
    (1971, "NP-completeness (the Cook-Levin theorem)", "Stephen Cook"),
    (1972, "The C programming language", "Dennis Ritchie"),
    (1974, "TCP/IP is designed", "Vint Cerf and Bob Kahn"),
    (1976, "Public-key cryptography (Diffie-Hellman)", "Whitfield Diffie and Martin Hellman"),
    (1977, "RSA encryption", "Rivest, Shamir and Adleman"),
    (1981, "The IBM PC brings personal computers to offices", "IBM"),
    (1984, "The Apple Macintosh popularises the graphical interface", "Apple"),
    (1986, "Backpropagation for training neural networks is popularised", "Rumelhart, Hinton and Williams"),
    (1989, "The World Wide Web is proposed at CERN", "Tim Berners-Lee"),
    (1991, "Linux is released", "Linus Torvalds"),
    (1991, "Python 0.9 is released", "Guido van Rossum"),
    (1994, "Shor's algorithm: quantum computers could factor quickly", "Peter Shor"),
    (1997, "Deep Blue defeats the world chess champion", "IBM"),
    (1998, "Google's PageRank search engine", "Larry Page and Sergey Brin"),
    (2005, "Git is created", "Linus Torvalds"),
    (2007, "The iPhone starts the smartphone era", "Apple"),
    (2009, "Bitcoin's blockchain goes live", "Satoshi Nakamoto (pseudonym)"),
    (2012, "AlexNet: deep learning wins image recognition", "Krizhevsky, Sutskever and Hinton"),
    (2016, "AlphaGo defeats a world-class Go player", "DeepMind"),
    (2017, "The Transformer architecture ('Attention Is All You Need')", "Vaswani and others"),
    (2019, "A quantum processor performs a task beyond classical simulation (claimed)", "Google"),
    (2022, "Large language model chat assistants reach the public", "several labs"),
]


@cs_operation("university", "Society", 'computing_history("1970s")')
def computing_history(query=None):
    """
    A timeline of computing - from Ada Lovelace's first algorithm through Turing, the transistor, the internet,
    the web and public-key cryptography to deep learning - filtered by a year, a decade ("1970s"), a range
    ("1940-1960") or a word (a person or an idea).

    Inputs:
        query (str | int | None): A year, decade, range or word; None gives the whole timeline.

    Returns:
        dict: {"events": [{"year", "event", "people"}], "count"}.
    """
    rows = [{"year": y, "event": e, "people": p} for y, e, p in HISTORY]
    if query is None:
        return {"events": rows, "count": len(rows)}
    if isinstance(query, int) and not isinstance(query, bool):
        chosen = [r for r in rows if r["year"] == query]
    else:
        q = text(query, "query").strip().lower()
        decade = re.fullmatch(r"(\d{3})0s", q)
        span = re.fullmatch(r"(\d{4})\s*[-–to]+\s*(\d{4})", q)
        if decade:
            start = int(decade.group(1)) * 10
            chosen = [r for r in rows if start <= r["year"] < start + 10]
        elif span:
            low, high = sorted((int(span.group(1)), int(span.group(2))))
            chosen = [r for r in rows if low <= r["year"] <= high]
        elif re.fullmatch(r"\d{4}", q):
            chosen = [r for r in rows if r["year"] == int(q)]
        else:
            chosen = [r for r in rows if q in r["event"].lower() or q in r["people"].lower()]
    return {"events": chosen, "count": len(chosen)}
