"""
toolbox/compsci/representation.py

How computers represent data, and the logic they are built from (the study roadmap's high-school stage). Each
group name below is a roadmap group:

Data representation:  base_convert (any base 2-36, also fractions), binary_arithmetic (add, subtract, multiply,
                      shifts, AND/OR/XOR with carries and overflow), twos_complement (also sign-and-magnitude and
                      ones' complement), floating_point (IEEE 754 single and double, both directions),
                      character_encoding (ASCII, Unicode code points, UTF-8/16/32 bytes), image_file_size,
                      sound_file_size, run_length_encoding, lzw_compress
Logic:                logic_circuit (a circuit of named gates, e.g. a full adder, with its truth table),
                      karnaugh_map (the map, prime implicants and a minimal sum of products)

The maths library already has truth_table and simplify_logic_formula for single formulas, and huffman_code,
hamming_code and crc_checksum for coding theory; these calculators add the computer-science views.
"""

import itertools
import math
import re
import struct
import unicodedata
from decimal import Decimal

from ..errors import ToolboxError
from ._base import bits_of, cs_operation, integer, limited_text, number, pick, positive, text, tidy

DIGITS = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"


# ---------------------------------------------------------------------------- number bases

def _parse_in_base(value, base):
    """
    Read a number written in a base (2-36), with an optional sign and fractional part.

    Inputs:
        value (str): For example "-1A.8" in base 16.
        base (int):  The base.

    Returns:
        tuple: (sign (1 or -1), whole part (int), fraction as an exact (numerator, denominator)).
    """
    raw = value.strip().upper().replace("_", "").replace(" ", "")
    sign = -1 if raw.startswith("-") else 1
    raw = raw.lstrip("+-")
    prefixes = {"0B": 2, "0O": 8, "0X": 16}
    if raw[:2] in prefixes and prefixes[raw[:2]] == base:
        raw = raw[2:]
    whole, _, fraction = raw.partition(".")
    allowed = set(DIGITS[:base])
    if not (whole or fraction) or set(whole + fraction) - allowed:
        bad = sorted(set(whole + fraction) - allowed)
        raise ToolboxError(f"'{value}' is not a base-{base} number" + (f" (digit {bad[0]} is not allowed)." if bad else "."))
    if len(whole) + len(fraction) > 200:
        raise ToolboxError("That number has too many digits (the limit is 200).")
    n = int(whole, base) if whole else 0
    numerator = int(fraction, base) if fraction else 0
    return sign, n, (numerator, base ** len(fraction))


def _write_in_base(whole, fraction, base, places):
    """
    Write a non-negative number in a base, with up to a number of fractional digits.

    Inputs:
        whole (int):        The whole part.
        fraction (tuple):   (numerator, denominator) of the fractional part (0 <= it < 1).
        base (int):         The target base.
        places (int):       The most fractional digits to write.

    Returns:
        tuple: (text, exact (bool: False when the fraction had to be cut off)).
    """
    digits = ""
    n = whole
    while True:
        n, rem = divmod(n, base)
        digits = DIGITS[rem] + digits
        if n == 0:
            break
    numerator, denominator = fraction
    if numerator == 0:
        return digits, True
    out = ""
    for _ in range(places):
        numerator *= base
        digit, numerator = divmod(numerator, denominator)
        out += DIGITS[digit]
        if numerator == 0:
            return f"{digits}.{out}", True
    return f"{digits}.{out}", False


@cs_operation("high", "Data representation", 'base_convert("2AF", 16, 2)')
def base_convert(value, from_base=10, to_base=2, places=12):
    """
    Convert a number between bases 2 to 36 (binary, octal, denary, hexadecimal and any other), including negative
    numbers and fractions such as 0.1 (which never ends in binary), and show it in the common bases too.

    Inputs:
        value (str | int): The number, e.g. "2AF", "1011.101", "-0.1" or 255.
        from_base (int):   The base it is written in (2-36, default 10).
        to_base (int):     The base to write it in (2-36, default 2).
        places (int):      The most fractional digits to give (1-64, default 12).

    Returns:
        dict: {"input", "result", "exact", "denary", "binary", "octal", "hexadecimal"}.
    """
    source = integer(from_base, "from_base", 2, 36)
    target = integer(to_base, "to_base", 2, 36)
    limit = integer(places, "places", 1, 64)
    raw = str(value) if isinstance(value, int) and not isinstance(value, bool) else text(value, "value")
    sign, whole, fraction = _parse_in_base(raw, source)
    prefix = "-" if sign < 0 and (whole or fraction[0]) else ""
    result, exact = _write_in_base(whole, fraction, target, limit)
    out = {"input": f"{raw} (base {source})", "result": prefix + result, "base": target, "exact": exact}
    for name, b in (("denary", 10), ("binary", 2), ("octal", 8), ("hexadecimal", 16)):
        out[name] = prefix + _write_in_base(whole, fraction, b, limit)[0]
    if not exact:
        out["note"] = f"the fraction does not end in base {target}; it was cut after {limit} digits"
    return out


# ---------------------------------------------------------------------------- binary arithmetic

def _bits(value, name, width=None):
    """
    Read a binary number given as text of 0s and 1s.

    Inputs:
        value (str):        The bits, e.g. "0110 1011".
        name (str):         Name used in error messages.
        width (int | None): Pad to this many bits (an error if longer).

    Returns:
        str: The bits.
    """
    raw = text(value, name).replace(" ", "").replace("_", "")
    if raw.lower().startswith("0b"):
        raw = raw[2:]
    if not raw or set(raw) - {"0", "1"}:
        raise ToolboxError(f"'{name}' must be binary digits (0 and 1), got {value!r}.")
    if width is not None:
        if len(raw) > width:
            raise ToolboxError(f"'{name}' has {len(raw)} bits, more than the {width}-bit width.")
        raw = raw.zfill(width)
    return raw


def _signed(bits):
    """
    The value of a bit string read as two's complement.

    Inputs:
        bits (str): The bits.

    Returns:
        int: The signed value.
    """
    n = int(bits, 2)
    return n - (1 << len(bits)) if bits[0] == "1" else n


@cs_operation("high", "Data representation", 'binary_arithmetic("01101101", "01010110", "add", bits=8)')
def binary_arithmetic(a, b=None, operation="add", bits=8, shift=1):
    """
    Binary arithmetic as done by hand and by the processor: addition with the carry row, subtraction by adding
    the two's complement, multiplication by shift-and-add, logical and arithmetic shifts, and AND / OR / XOR /
    NOT. Reports the carry out and whether the result overflowed as unsigned and as signed numbers.

    Inputs:
        a (str):         The first number in binary.
        b (str | None):  The second number (not needed for not, shift_left, shift_right, arithmetic_shift_right).
        operation (str): add, subtract, multiply, and, or, xor, not, shift_left, shift_right,
                         arithmetic_shift_right.
        bits (int):      The register width (1-64, default 8).
        shift (int):     How many places to shift (for the shifts).

    Returns:
        dict: {"result", "unsigned", "signed", "carry out", "unsigned overflow", "signed overflow", "working"}.
    """
    width = integer(bits, "bits", 1, 64)
    op = pick(["add", "subtract", "multiply", "and", "or", "xor", "not", "shift_left", "shift_right",
               "arithmetic_shift_right"], operation, "operation")
    x = _bits(a, "a", width)
    unary = op in ("not", "shift_left", "shift_right", "arithmetic_shift_right")
    y = None if unary else _bits(b, "b", width)
    mask = (1 << width) - 1
    xi, yi = int(x, 2), (int(y, 2) if y else 0)
    working, carry_out, unsigned_overflow, signed_overflow = {}, None, False, False
    if op in ("add", "subtract"):
        addend = yi if op == "add" else ((~yi) & mask)
        carry_in = 0 if op == "add" else 1
        if op == "subtract":
            working["two's complement of b"] = bits_of((addend + 1) & mask, width)
        total = xi + addend + carry_in
        carries, c = [], carry_in
        for i in range(width):
            c = ((xi >> i) & 1) + ((addend >> i) & 1) + c >> 1
            carries.append(str(c))
        working["carries"] = "".join(reversed(carries))
        result = total & mask
        carry_out = total >> width & 1
        unsigned_overflow = bool(carry_out) if op == "add" else xi < yi
        sx, sy = _signed(x), _signed(y)
        exact = sx + sy if op == "add" else sx - sy
        signed_overflow = not -(1 << (width - 1)) <= exact < (1 << (width - 1))
    elif op == "multiply":
        partials = [bits_of((xi << i) & ((1 << 2 * width) - 1), 2 * width) for i in range(width) if (yi >> i) & 1]
        working["partial products"] = partials
        product = xi * yi
        result = product & mask
        working["full product"] = bits_of(product, 2 * width)
        unsigned_overflow = product > mask
        signed = _signed(x) * _signed(y)
        signed_overflow = not -(1 << (width - 1)) <= signed < (1 << (width - 1))
    elif op in ("and", "or", "xor"):
        result = {"and": xi & yi, "or": xi | yi, "xor": xi ^ yi}[op]
    elif op == "not":
        result = (~xi) & mask
    else:
        places = integer(shift, "shift", 0, width)
        if op == "shift_left":
            result = (xi << places) & mask
            carry_out = (xi >> (width - places)) & 1 if places else 0
            unsigned_overflow = (xi << places) > mask
            working["effect"] = f"multiplies by 2^{places} = {2 ** places} (if nothing falls off the left)"
        elif op == "shift_right":
            result = xi >> places
            working["effect"] = f"divides by {2 ** places}, rounding down (unsigned)"
        else:
            result = (_signed(x) >> places) & mask
            working["effect"] = f"divides a signed number by {2 ** places}, rounding towards minus infinity"
    out_bits = bits_of(result, width)
    return {"a": x, "b": y, "operation": op, "result": out_bits, "unsigned": result, "signed": _signed(out_bits),
            "carry out": carry_out, "unsigned overflow": unsigned_overflow, "signed overflow": signed_overflow,
            "working": working}


@cs_operation("high", "Data representation", 'twos_complement(-37, bits=8)')
def twos_complement(value, bits=8):
    """
    Signed binary: a whole number in two's complement (the way every modern processor stores negative numbers),
    with sign-and-magnitude and ones' complement for comparison - or the value of a bit pattern read each way.

    Inputs:
        value (int | str): A whole number such as -37, or a bit pattern such as "11011011".
        bits (int):        The width (2-64, default 8; a bit pattern uses its own length).

    Returns:
        dict: {"value", "two's complement", "ones' complement", "sign and magnitude", "range", "how"}.
    """
    if isinstance(value, str):
        pattern = _bits(value, "value")
        width = len(pattern)
        unsigned = int(pattern, 2)
        ones = -((~unsigned) & ((1 << width) - 1)) if pattern[0] == "1" else unsigned
        magnitude = int(pattern[1:] or "0", 2)
        return {"bits": pattern, "as two's complement": _signed(pattern), "as unsigned": unsigned,
                "as ones' complement": ones, "as sign and magnitude": -magnitude if pattern[0] == "1" else magnitude}
    width = integer(bits, "bits", 2, 64)
    n = integer(value, "value", -(1 << (width - 1)), (1 << (width - 1)) - 1)
    mask = (1 << width) - 1
    twos = bits_of(n & mask, width)
    result = {"value": n, "bits": width, "two's complement": twos,
              "range": [-(1 << (width - 1)), (1 << (width - 1)) - 1]}
    if n >= -((1 << (width - 1)) - 1):
        result["ones' complement"] = bits_of(n & mask if n >= 0 else (~(-n)) & mask, width)
        result["sign and magnitude"] = ("1" if n < 0 else "0") + bits_of(abs(n), width - 1)
    if n < 0:
        result["how"] = (f"write {-n} in binary ({bits_of(-n, width)}), flip every bit "
                         f"({bits_of((~(-n)) & mask, width)}), then add 1 → {twos}")
    else:
        result["how"] = "a positive number is just its binary, with a leading 0 as the sign bit"
    return result


# ---------------------------------------------------------------------------- floating point

@cs_operation("high", "Data representation", 'floating_point(0.1, "single")')
def floating_point(value, precision="single"):
    """
    How a real number is stored in IEEE 754 floating point - the sign bit, the biased exponent and the mantissa -
    and the exact value that is really stored (why 0.1 + 0.2 is not 0.3). Also decodes a bit pattern or hex.

    Inputs:
        value (float | str): A number such as 0.1 or -6.75, or the bits / hex of a float ("0x3DCCCCCD").
        precision (str):     single (32-bit) or double (64-bit).

    Returns:
        dict: {"bits", "hex", "sign", "exponent bits", "exponent", "mantissa bits", "kind", "stored value", "error"}.
    """
    kind = pick(["single", "double"], precision, "precision")
    width, exp_bits, bias, fmt = (32, 8, 127, ">f") if kind == "single" else (64, 11, 1023, ">d")
    int_fmt = ">I" if kind == "single" else ">Q"
    if isinstance(value, str) and re.fullmatch(r"\s*(0x[0-9a-fA-F]+|[01 ]{8,})\s*", value):
        raw = value.strip()
        pattern = (bits_of(int(raw, 16), width) if raw.lower().startswith("0x")
                   else _bits(raw, "value"))
        if len(pattern) != width:
            raise ToolboxError(f"A {kind} float has exactly {width} bits; got {len(pattern)}.")
        number_in = struct.unpack(fmt, struct.pack(int_fmt, int(pattern, 2)))[0]
    else:
        number_in = float(value) if isinstance(value, str) else float(number(value, "value"))
        try:
            pattern = bits_of(struct.unpack(int_fmt, struct.pack(fmt, number_in))[0], width)
        except OverflowError:
            raise ToolboxError(f"{value} is too large for a {kind}-precision float (it would be infinity).")
    stored = struct.unpack(fmt, struct.pack(int_fmt, int(pattern, 2)))[0]
    sign, exponent_field, mantissa = pattern[0], pattern[1:1 + exp_bits], pattern[1 + exp_bits:]
    e = int(exponent_field, 2)
    if e == (1 << exp_bits) - 1:
        category = "NaN (not a number)" if int(mantissa, 2) else ("-infinity" if sign == "1" else "infinity")
        actual = None
    elif e == 0:
        category = "zero" if int(mantissa, 2) == 0 else "subnormal (very small, less precise)"
        actual = 1 - bias
    else:
        category = "normal"
        actual = e - bias
    result = {"precision": f"{kind} ({width}-bit)", "bits": f"{sign} {exponent_field} {mantissa}",
              "hex": "0x" + format(int(pattern, 2), f"0{width // 4}X"), "sign": "-" if sign == "1" else "+",
              "exponent bits": exponent_field, "biased exponent": e, "bias": bias, "exponent": actual,
              "mantissa bits": mantissa, "kind": category}
    if math.isfinite(stored):
        exact = Decimal(stored)
        result["stored value"] = format(exact, "f") if abs(exact) < Decimal(10) ** 30 else str(exact)
        if category == "normal":
            result["formula"] = f"{'-' if sign == '1' else ''}1.{mantissa.rstrip('0') or '0'} (binary) × 2^{actual}"
        if math.isfinite(number_in) and not isinstance(value, str):
            error = Decimal(stored) - Decimal(repr(number_in))
            result["rounding error"] = format(error, "E") if error else "0 (stored exactly)"
        result["decimal digits of precision"] = 7 if kind == "single" else 15
    else:
        result["stored value"] = str(stored)
    return result


# ---------------------------------------------------------------------------- text, images and sound

@cs_operation("high", "Data representation", 'character_encoding("Aé₹😀")')
def character_encoding(characters):
    """
    How text is stored: each character's Unicode code point and name, whether it is ASCII, and its bytes in
    UTF-8 (1-4 bytes), UTF-16 and UTF-32 - with the total size of the text in each encoding.

    Inputs:
        characters (str): The text (up to 1000 characters; details for the first 100).

    Returns:
        dict: {"characters": [{"char", "code point", "name", "ascii", "utf-8", "utf-16"}], "bytes": {...}}.
    """
    if not isinstance(characters, str) or characters == "":
        raise ToolboxError("'characters' must be non-empty text.")
    if len(characters) > 1000:
        raise ToolboxError("Give at most 1000 characters.")
    rows = []
    for ch in characters[:100]:
        point = ord(ch)
        rows.append({"char": ch, "code point": f"U+{point:04X}", "denary": point,
                     "name": unicodedata.name(ch, "(no name)"), "ascii": point < 128,
                     "utf-8": ch.encode("utf-8").hex(" ").upper(), "utf-8 bytes": len(ch.encode("utf-8")),
                     "utf-16": ch.encode("utf-16-be").hex(" ").upper()})
    return {"characters": rows,
            "bytes": {"ASCII": len(characters) if all(ord(c) < 128 for c in characters) else "not possible",
                      "UTF-8": len(characters.encode("utf-8")), "UTF-16": len(characters.encode("utf-16-be")),
                      "UTF-32": len(characters.encode("utf-32-be"))},
            "length in characters": len(characters)}


@cs_operation("high", "Data representation", 'image_file_size(1920, 1080, bit_depth=24)')
def image_file_size(width, height, bit_depth=None, colours=None, compression_ratio=None):
    """
    The size of an uncompressed bitmap image: width × height × colour depth. Give the bit depth or the number of
    colours needed (the depth is then the smallest that is enough); optionally a compression ratio.

    Inputs:
        width (int):                     Width in pixels.
        height (int):                    Height in pixels.
        bit_depth (int | None):          Bits per pixel (1-64), e.g. 1 (black and white), 8, 24 (true colour).
        colours (int | None):            Instead: how many colours are needed.
        compression_ratio (float | None): For example 10 for 10:1 (JPEG-like).

    Returns:
        dict: {"pixels", "bit depth", "colours", "bits", "bytes", "KB", "MB", "compressed bytes"}.
    """
    w = integer(width, "width", 1, 1_000_000)
    h = integer(height, "height", 1, 1_000_000)
    if bit_depth is None and colours is None:
        bit_depth = 24
    if colours is not None:
        count = integer(colours, "colours", 2, 2 ** 48)
        depth = max(1, math.ceil(math.log2(count)))
    else:
        depth = integer(bit_depth, "bit_depth", 1, 64)
    total_bits = w * h * depth
    result = {"pixels": w * h, "bit depth": depth, "colours": 2 ** depth, "bits": total_bits,
              "bytes": total_bits / 8, "KB": total_bits / 8 / 1000, "MB": total_bits / 8 / 1e6,
              "MiB": total_bits / 8 / 1024 ** 2}
    if compression_ratio is not None:
        result["compressed bytes"] = total_bits / 8 / positive(compression_ratio, "compression_ratio")
    return tidy(result)


@cs_operation("high", "Data representation", 'sound_file_size(44100, 16, 180, channels=2)')
def sound_file_size(sample_rate, bit_depth, seconds, channels=2):
    """
    The size of uncompressed digital sound (PCM, as in a WAV file): sample rate × bit depth × channels × time,
    the bit rate, and the highest frequency the sample rate can record (the Nyquist limit, half the rate).

    Inputs:
        sample_rate (float): Samples per second, e.g. 44100 (CD) or 48000.
        bit_depth (int):     Bits per sample, e.g. 16 or 24.
        seconds (float):     Length of the recording.
        channels (int):      1 (mono) or 2 (stereo), up to 32.

    Returns:
        dict: {"bits", "bytes", "MB", "bit rate (kbit/s)", "highest frequency (Hz)", "levels per sample"}.
    """
    rate = positive(sample_rate, "sample_rate")
    depth = integer(bit_depth, "bit_depth", 1, 64)
    time = positive(seconds, "seconds")
    count = integer(channels, "channels", 1, 32)
    bits = rate * depth * count * time
    return tidy({"bits": bits, "bytes": bits / 8, "MB": bits / 8e6, "MiB": bits / 8 / 1024 ** 2,
                 "bit rate (kbit/s)": rate * depth * count / 1000, "highest frequency (Hz)": rate / 2,
                 "levels per sample": 2 ** depth})


# ---------------------------------------------------------------------------- compression

@cs_operation("high", "Data representation", 'run_length_encoding("WWWWWWWWWWWWBWWWWWWWWWWWWBBB")')
def run_length_encoding(data, decode=False):
    """
    Run-length encoding: replace runs of the same character by a count and the character ("AAAB" → "3A1B"), or
    decode such text. Shows how much it saves - good for images with large plain areas, bad for varied text.

    Inputs:
        data (str):    The text to encode, or encoded text such as "12W1B12W3B" to decode.
        decode (bool): True to decode.

    Returns:
        dict: {"encoded" or "decoded", "runs", "original length", "encoded length", "saving (%)"}.
    """
    if not isinstance(data, str) or not data:
        raise ToolboxError("'data' must be non-empty text.")
    if len(data) > 100_000:
        raise ToolboxError("Give at most 100,000 characters.")
    if decode:
        pairs = re.findall(r"(\d+)(\D)", data)
        if "".join(f"{n}{c}" for n, c in pairs) != data:
            raise ToolboxError("Encoded text must be count-character pairs such as 3A2B1C.")
        if sum(int(n) for n, _ in pairs) > 1_000_000:
            raise ToolboxError("That decodes to more than 1,000,000 characters.")
        decoded = "".join(c * int(n) for n, c in pairs)
        return {"decoded": decoded, "runs": len(pairs), "encoded length": len(data), "decoded length": len(decoded)}
    if re.search(r"\d", data):
        raise ToolboxError("This simple scheme cannot encode digits (they would be read as counts).")
    runs = [(len(list(group)), ch) for ch, group in itertools.groupby(data)]
    encoded = "".join(f"{n}{c}" for n, c in runs)
    return tidy({"encoded": encoded, "runs": [[n, c] for n, c in runs][:200], "original length": len(data),
                 "encoded length": len(encoded), "saving (%)": 100 * (1 - len(encoded) / len(data))}, 4)


@cs_operation("high", "Data representation", 'lzw_compress("TOBEORNOTTOBEORTOBEORNOT")')
def lzw_compress(data, code_bits=12):
    """
    Lempel-Ziv-Welch compression (used in GIF and early ZIP): the dictionary starts with the 256 single
    characters, and every time a new string is met it is added as a new code, so repeats shrink to one code.
    Shows the codes, the new dictionary entries and the saving, and checks that decoding gives the text back.

    Inputs:
        data (str):      The text (Latin-1 characters only, up to 20,000).
        code_bits (int): Bits per output code (9-16, default 12).

    Returns:
        dict: {"codes", "new entries", "original bits", "compressed bits", "saving (%)", "decodes correctly"}.
    """
    if not isinstance(data, str) or not data:
        raise ToolboxError("'data' must be non-empty text.")
    if len(data) > 20_000:
        raise ToolboxError("Give at most 20,000 characters.")
    if any(ord(c) > 255 for c in data):
        raise ToolboxError("This LZW starts from the 256 Latin-1 characters; the text has others.")
    width = integer(code_bits, "code_bits", 9, 16)
    table = {chr(i): i for i in range(256)}
    current, codes, added = "", [], []
    for ch in data:
        if current + ch in table:
            current += ch
            continue
        codes.append(table[current])
        if len(table) < 2 ** width:
            table[current + ch] = len(table)
            added.append({"code": len(table) - 1, "string": current + ch})
        current = ch
    codes.append(table[current])
    # decode again to prove it is lossless
    reverse = {i: chr(i) for i in range(256)}
    previous = reverse[codes[0]]
    out = [previous]
    for code in codes[1:]:
        entry = reverse[code] if code in reverse else previous + previous[0]
        out.append(entry)
        if len(reverse) < 2 ** width:
            reverse[len(reverse)] = previous + entry[0]
        previous = entry
    original_bits, compressed_bits = 8 * len(data), width * len(codes)
    return tidy({"codes": codes[:500], "number of codes": len(codes), "new entries": added[:100],
                 "original bits": original_bits, "compressed bits": compressed_bits,
                 "saving (%)": 100 * (1 - compressed_bits / original_bits), "decodes correctly": "".join(out) == data}, 4)


# ---------------------------------------------------------------------------- logic circuits

GATE_WORDS = {"AND": "and", "OR": "or", "XOR": "xor", "NAND": "nand", "NOR": "nor", "XNOR": "xnor", "NOT": "not"}


def _gate_tokens(expression):
    """
    Split a gate expression into names, gate words, brackets and symbols (& | ^ ! ~ ' are allowed too).

    Inputs:
        expression (str): For example "(A AND B) OR NOT C".

    Returns:
        list[str]: The tokens.
    """
    tokens = re.findall(r"[A-Za-z_][A-Za-z0-9_]*|[()&|^!~']|[01]|\S", expression)
    out = []
    for token in tokens:
        upper = token.upper()
        if upper in GATE_WORDS:
            out.append(GATE_WORDS[upper])
        elif token in "&":
            out.append("and")
        elif token == "|":
            out.append("or")
        elif token == "^":
            out.append("xor")
        elif token in "!~":
            out.append("not")
        elif token in "()'01" or re.fullmatch(r"[A-Za-z_]\w*", token):
            out.append(token)
        else:
            raise ToolboxError(f"Unexpected '{token}' in the gate expression {expression!r}.")
    return out


def _gate_parse(tokens):
    """
    Parse gate tokens into a tree. Precedence: NOT, then AND/NAND, then XOR/XNOR, then OR/NOR; a trailing '
    means NOT (A' = NOT A).

    Inputs:
        tokens (list[str]): From _gate_tokens.

    Returns:
        tuple: The tree, e.g. ("or", ("and", "A", "B"), ("not", "C")).
    """
    position = 0

    def peek():
        """
        The next token.

        Inputs:
            None.

        Returns:
            str | None: The token.
        """
        return tokens[position] if position < len(tokens) else None

    def take():
        """
        Use the next token.

        Inputs:
            None.

        Returns:
            str: The token.
        """
        nonlocal position
        if position >= len(tokens):
            raise ToolboxError("The gate expression ends too early.")
        position += 1
        return tokens[position - 1]

    def level(ops, lower):
        """
        A left-to-right chain of binary gates of one precedence level.

        Inputs:
            ops (tuple): The gate words of this level.
            lower (callable): The parser of the next tighter level.

        Returns:
            tuple: The tree.
        """
        left = lower()
        while peek() in ops:
            op = take()
            left = (op, left, lower())
        return left

    def unary():
        """
        NOT, a bracketed expression, a constant or a name (with optional trailing ').

        Inputs:
            None.

        Returns:
            tuple | str: The tree.
        """
        token = take()
        if token == "not":
            node = ("not", unary())
        elif token == "(":
            node = orlevel()
            if take() != ")":
                raise ToolboxError("A '(' in the gate expression is not closed.")
        elif token in ("0", "1"):
            node = ("const", int(token))
        elif re.fullmatch(r"[A-Za-z_]\w*", token) and token not in GATE_WORDS.values():
            node = token
        else:
            raise ToolboxError(f"Unexpected '{token}' in the gate expression.")
        while peek() == "'":
            take()
            node = ("not", node)
        return node

    def andlevel():
        """
        AND and NAND.

        Inputs:
            None.

        Returns:
            tuple: The tree.
        """
        return level(("and", "nand"), unary)

    def xorlevel():
        """
        XOR and XNOR.

        Inputs:
            None.

        Returns:
            tuple: The tree.
        """
        return level(("xor", "xnor"), andlevel)

    def orlevel():
        """
        OR and NOR.

        Inputs:
            None.

        Returns:
            tuple: The tree.
        """
        return level(("or", "nor"), xorlevel)

    tree = orlevel()
    if position != len(tokens):
        raise ToolboxError(f"Unexpected '{tokens[position]}' in the gate expression.")
    return tree


def _gate_eval(node, values):
    """
    Evaluate a gate tree.

    Inputs:
        node (tuple | str): The tree.
        values (dict):      Signal name -> 0 or 1.

    Returns:
        int: 0 or 1.
    """
    if isinstance(node, str):
        return values[node]
    op = node[0]
    if op == "const":
        return node[1]
    if op == "not":
        return 1 - _gate_eval(node[1], values)
    a, b = _gate_eval(node[1], values), _gate_eval(node[2], values)
    return {"and": a & b, "or": a | b, "xor": a ^ b, "nand": 1 - (a & b), "nor": 1 - (a | b),
            "xnor": 1 - (a ^ b)}[op]


def _gate_names(node, out):
    """
    Collect the signal names a gate tree reads, and count its gates.

    Inputs:
        node (tuple | str): The tree.
        out (dict):         {"names": set, "gates": int}, updated in place.

    Returns:
        None.
    """
    if isinstance(node, str):
        out["names"].add(node)
        return
    if node[0] == "const":
        return
    out["gates"] += 1
    for child in node[1:]:
        _gate_names(child, out)


@cs_operation("high", "Logic", 'logic_circuit({"S": "A XOR B XOR Cin", "Cout": "(A AND B) OR (Cin AND (A XOR B))"})')
def logic_circuit(outputs, inputs=None):
    """
    Simulate a logic circuit described as named outputs built from gates (AND, OR, NOT, XOR, NAND, NOR, XNOR,
    or & | ^ ! and A' for NOT A). Outputs can feed later outputs, as wires do. Gives the full truth table and,
    with input values, the outputs for them - e.g. a half adder, a full adder or a multiplexer.

    Inputs:
        outputs (dict): Output name -> gate expression, e.g. {"S": "A XOR B", "C": "A AND B"}.
        inputs (dict | None): Input values to try, e.g. {"A": 1, "B": 0}.

    Returns:
        dict: {"inputs", "outputs", "gates (as written)", "truth table", "result" (for the given inputs)}. A
        sub-expression written twice counts twice; name it as an output of its own to share the wire.
    """
    if not isinstance(outputs, dict) or not outputs:
        raise ToolboxError("'outputs' must be a dictionary such as {\"S\": \"A XOR B\"}.")
    if len(outputs) > 16:
        raise ToolboxError("Use at most 16 outputs.")
    trees, info = {}, {"names": set(), "gates": 0}
    for name, expression in outputs.items():
        if not re.fullmatch(r"[A-Za-z_]\w*", str(name)):
            raise ToolboxError(f"Output name {name!r} must be a simple name such as S or Cout.")
        trees[name] = _gate_parse(_gate_tokens(limited_text(expression, f"outputs[{name}]", 2000)))
        _gate_names(trees[name], info)
    order, done = [], set()

    def visit(name, path):
        """
        Order outputs so each comes after the outputs it uses (and refuse loops).

        Inputs:
            name (str):  An output.
            path (list): Outputs being visited (to find loops).

        Returns:
            None.
        """
        if name in done:
            return
        if name in path:
            raise ToolboxError(f"The circuit has a loop through {' → '.join(path + [name])}; this simulator needs "
                               "combinational logic (no feedback).")
        needs = {"names": set(), "gates": 0}
        _gate_names(trees[name], needs)
        for other in needs["names"]:
            if other in trees:
                visit(other, path + [name])
        done.add(name)
        order.append(name)

    for name in trees:
        visit(name, [])
    input_names = sorted(info["names"] - set(trees))
    if len(input_names) > 10:
        raise ToolboxError("Use at most 10 inputs (the truth table would have more than 1024 rows).")

    def run(values):
        """
        Evaluate every output for one set of inputs.

        Inputs:
            values (dict): Input name -> 0 or 1.

        Returns:
            dict: Output name -> 0 or 1.
        """
        signals = dict(values)
        for name in order:
            signals[name] = _gate_eval(trees[name], signals)
        return {name: signals[name] for name in outputs}

    table = []
    for bits in itertools.product((0, 1), repeat=len(input_names)):
        values = dict(zip(input_names, bits))
        table.append({**values, **run(values)})
    result = {"inputs": input_names, "outputs": list(outputs), "gates (as written)": info["gates"],
              "truth table": table}
    if inputs is not None:
        if not isinstance(inputs, dict):
            raise ToolboxError("'inputs' must be a dictionary such as {\"A\": 1, \"B\": 0}.")
        missing = [n for n in input_names if n not in inputs]
        if missing:
            raise ToolboxError(f"Give a value (0 or 1) for: {', '.join(missing)}.")
        result["result"] = run({n: integer(int(inputs[n]) if isinstance(inputs[n], bool) else inputs[n], n, 0, 1)
                                for n in input_names})
    return result


def _implicant_text(term, names):
    """
    Write an implicant such as "1-0" as a product of literals ("A C'").

    Inputs:
        term (str):        One character per variable: 1, 0 or - (does not matter).
        names (list[str]): Variable names.

    Returns:
        str: The product ("1" when every variable is -).
    """
    parts = [name if bit == "1" else name + "'" for bit, name in zip(term, names) if bit != "-"]
    return " ".join(parts) if parts else "1"


@cs_operation("high", "Logic", 'karnaugh_map([1, 3, 5, 7, 13, 15], variables=4)')
def karnaugh_map(minterms, variables=None, dont_cares=None, names=None):
    """
    A Karnaugh map for a Boolean function given by its minterms (the rows of the truth table that are 1), with
    "don't care" rows if any: the map in Gray-code order, the prime implicants (the largest groups of 1s) and a
    minimal sum of products, found exactly by the Quine-McCluskey method.

    Inputs:
        minterms (list[int]):          Row numbers that are 1 (A is the most significant bit).
        variables (int | None):        Number of variables, 1-6 (default: just enough for the minterms; the map
                                       itself is drawn for 2-4).
        dont_cares (list[int] | None): Rows that may be 0 or 1.
        names (list[str] | None):      Variable names (default A, B, C ...).

    Returns:
        dict: {"variables", "map", "prime implicants", "minimal sum of products", "groups"}.
    """
    from ._base import int_list
    ones = sorted(set(int_list(minterms, "minterms", 0, 64, 0, 63))) if minterms else []
    maybe = sorted(set(int_list(dont_cares, "dont_cares", 0, 64, 0, 63))) if dont_cares else []
    if set(ones) & set(maybe):
        raise ToolboxError("A row cannot be both a minterm and a don't care.")
    needed = max([1] + [max(ones + maybe).bit_length() if ones + maybe else 1])
    n = integer(variables, "variables", 1, 6) if variables is not None else max(2, needed)
    if any(m >= 2 ** n for m in ones + maybe):
        raise ToolboxError(f"With {n} variables the rows are 0 to {2 ** n - 1}.")
    labels = list(names) if names else list("ABCDEF"[:n])
    if len(labels) != n:
        raise ToolboxError(f"Give {n} variable names.")
    # Quine-McCluskey: combine terms differing in one bit until nothing combines
    terms = {format(m, "b").zfill(n) for m in ones + maybe}
    primes = set()
    while terms:
        combined, used = set(), set()
        for a, b in itertools.combinations(sorted(terms), 2):
            diff = [i for i in range(n) if a[i] != b[i]]
            if len(diff) == 1 and "-" not in (a[diff[0]], b[diff[0]]):
                combined.add(a[:diff[0]] + "-" + a[diff[0] + 1:])
                used.update((a, b))
        primes |= terms - used
        terms = combined

    def covers(term):
        """
        The minterms (not don't cares) an implicant covers.

        Inputs:
            term (str): The implicant.

        Returns:
            set[int]: The minterms.
        """
        return {m for m in ones if all(t == "-" or t == b for t, b in zip(term, format(m, "b").zfill(n)))}

    primes = sorted(primes, key=lambda t: (t.count("-") * -1, t))
    useful = [p for p in primes if covers(p)]
    best = []
    if ones:
        for size in range(1, len(useful) + 1):
            options = [combo for combo in itertools.combinations(useful, size)
                       if set().union(*(covers(p) for p in combo)) == set(ones)]
            if options:                                # fewest terms, then fewest literals
                best = min(options, key=lambda combo: sum(n - p.count("-") for p in combo))
                break
            if size > 8:
                raise ToolboxError("This function has too many prime implicants to minimise exhaustively.")
    expression = " + ".join(_implicant_text(p, labels) for p in best) if ones else "0"
    if ones and set(ones) == set(range(2 ** n)) - set(maybe) and len(best) == 1 and best[0] == "-" * n:
        expression = "1"
    result = {"variables": labels, "minterms": ones, "don't cares": maybe,
              "prime implicants": [{"term": _implicant_text(p, labels), "bits": p, "covers": sorted(covers(p))}
                                   for p in primes],
              "minimal sum of products": expression,
              "groups": [{"term": _implicant_text(p, labels), "size": 2 ** p.count("-")} for p in best]}
    if 2 <= n <= 4:
        gray = {1: ["0", "1"], 2: ["00", "01", "11", "10"]}
        row_bits, col_bits = n // 2, n - n // 2
        rows, cols = gray[row_bits], gray[col_bits]
        grid = []
        for r in rows:
            line = []
            for c in cols:
                m = int(r + c, 2)
                line.append(1 if m in ones else ("X" if m in maybe else 0))
            grid.append(line)
        result["map"] = {"rows": f"{''.join(labels[:row_bits])} = {', '.join(rows)}",
                         "columns": f"{''.join(labels[row_bits:])} = {', '.join(cols)}", "cells": grid}
    return result
