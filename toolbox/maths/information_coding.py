"""
toolbox/maths/information_coding.py

Information theory, coding theory and combinatorial design (advanced).

    Information   entropy (of probabilities, data or text), kl_divergence (with
                  cross-entropy and Jensen-Shannon), mutual_information (from a
                  joint table), channel_capacity (binary symmetric channel or any
                  channel matrix, by the Blahut-Arimoto algorithm)
    Coding        huffman_code, hamming_code (Hamming(7,4) encode / decode with
                  single-error correction), code_distance (minimum distance, errors
                  detected / corrected), crc_checksum (polynomial division mod 2)
    Design        latin_square (build or check, orthogonal pairs), block_design
                  (check a balanced incomplete block design, BIBD)

Every public function is registered with @operation. All functions return
JSON-friendly values and raise ToolboxError on bad input.
"""

import heapq
import itertools
import math
from collections import Counter

from ..errors import ToolboxError
from ._core import clean, integer, number, number_list, operation, text


def _log(value, base):
    """
    Logarithm in the chosen base.

    Inputs:
        value (float): Positive number.
        base (float):  2 (bits), e (nats) or 10 (hartleys).

    Returns:
        float: log_base(value).
    """
    return math.log(value) / math.log(base)


def _base(base):
    """
    Check the logarithm base and name the unit.

    Inputs:
        base (int | float | str): 2, "e" or 10.

    Returns:
        tuple[float, str]: (base value, unit name)
    """
    if base in ("e", "nat", "nats"):
        return math.e, "nats"
    number(base, "base")
    if base <= 1:
        raise ToolboxError("'base' must be greater than 1 (2 for bits, 'e' for nats).")
    return float(base), {2: "bits", 10: "hartleys"}.get(base, f"base-{base} units")


def _distribution(values, name):
    """
    Check a probability distribution (non-negative, sums to 1). Counts are
    accepted too and normalised.

    Inputs:
        values (list[float]): Probabilities or counts.
        name (str):           Name for error messages.

    Returns:
        list[float]: Probabilities.
    """
    p = number_list(values, name, 1, 100_000)
    if any(v < 0 for v in p):
        raise ToolboxError(f"'{name}' cannot contain negative values.")
    total = sum(p)
    if total <= 0:
        raise ToolboxError(f"'{name}' must not be all zeros.")
    return [v / total for v in p]


# ---------------------------------------------------------------------------
# Information measures
# ---------------------------------------------------------------------------

@operation("advanced", "Information theory", "entropy([0.5, 0.25, 0.25])")
def entropy(probabilities=None, data=None, base=2):
    """
    Shannon entropy H = -Σ p·log(p): the average information (surprise) per
    symbol, i.e. the fewest bits per symbol any lossless code can achieve.

    Inputs:
        probabilities (list[float] | None): A distribution (or counts).
        data (list | str | None):           Raw data or text; symbol frequencies are counted.
        base (int | str):                   2 (bits, default), "e" (nats) or 10.

    Returns:
        dict: {"entropy", "unit", "max_entropy", "efficiency", "redundancy",
               "probabilities" (when counted from data)}
    """
    b, unit = _base(base)
    result = {}
    if (probabilities is None) == (data is None):
        raise ToolboxError("Give either 'probabilities' or 'data'.")
    if data is not None:
        if isinstance(data, str):
            symbols = list(data)
        elif isinstance(data, (list, tuple)):
            symbols = [str(x) for x in data]
        else:
            raise ToolboxError("'data' must be text or a list.")
        if not 1 <= len(symbols) <= 1_000_000:
            raise ToolboxError("'data' must have 1 to 1 000 000 symbols.")
        counts = Counter(symbols)
        keys = sorted(counts)
        p = [counts[k] / len(symbols) for k in keys]
        result["probabilities"] = {k: clean(counts[k] / len(symbols)) for k in keys[:200]}
    else:
        p = _distribution(probabilities, "probabilities")
    h = -sum(v * _log(v, b) for v in p if v > 0)
    hmax = _log(len(p), b) if len(p) > 1 else 0.0
    result.update({"entropy": clean(h), "unit": unit, "symbols": len(p), "max_entropy": clean(hmax),
                   "efficiency": clean(h / hmax) if hmax else 1.0,
                   "redundancy": clean(1 - h / hmax) if hmax else 0.0})
    return result


@operation("advanced", "Information theory", "kl_divergence([0.5, 0.5], [0.9, 0.1])")
def kl_divergence(p, q, base=2):
    """
    Kullback-Leibler divergence D(P‖Q) = Σ p·log(p/q): the extra bits needed
    when data from P is coded with a code built for Q. Not symmetric.
    Also gives cross-entropy H(P, Q) = H(P) + D(P‖Q) and the symmetric
    Jensen-Shannon divergence.

    Inputs:
        p (list[float]): True distribution P.
        q (list[float]): Model distribution Q (same length).
        base (int | str): 2 (bits, default), "e" or 10.

    Returns:
        dict: {"kl_p_q", "kl_q_p", "cross_entropy_p_q", "entropy_p", "jensen_shannon", "unit"}
              (kl is "infinity" when Q gives 0 to something P allows)
    """
    b, unit = _base(base)
    P, Q = _distribution(p, "p"), _distribution(q, "q")
    if len(P) != len(Q):
        raise ToolboxError("'p' and 'q' must have the same length.")

    def kl(a, c):
        """
        KL divergence D(a‖c) in the chosen base.

        Inputs:
            a (list[float]): Distribution P.
            c (list[float]): Distribution Q.

        Returns:
            float: The divergence (inf when Q is 0 where P is not).
        """
        total = 0.0
        for x, y in zip(a, c):
            if x > 0:
                if y == 0:
                    return float("inf")
                total += x * _log(x / y, b)
        return total

    M = [(x + y) / 2 for x, y in zip(P, Q)]
    hp = -sum(x * _log(x, b) for x in P if x > 0)
    d1, d2 = kl(P, Q), kl(Q, P)
    show = lambda v: "infinity" if math.isinf(v) else clean(v)
    return {"kl_p_q": show(d1), "kl_q_p": show(d2), "entropy_p": clean(hp),
            "cross_entropy_p_q": show(hp + d1), "jensen_shannon": clean((kl(P, M) + kl(Q, M)) / 2), "unit": unit}


@operation("advanced", "Information theory", "mutual_information([[0.25, 0.25], [0, 0.5]])")
def mutual_information(joint, base=2):
    """
    Information measures of two random variables from their joint
    probability table joint[x][y] = P(X = x, Y = y) (counts are fine too).

        I(X; Y) = H(X) + H(Y) - H(X, Y): how much knowing one tells about the other.

    Inputs:
        joint (list[list[float]]): The joint table.
        base (int | str):          2 (bits, default), "e" or 10.

    Returns:
        dict: {"H(X)", "H(Y)", "H(X,Y)", "H(X|Y)", "H(Y|X)", "I(X;Y)", "independent", "unit"}
    """
    b, unit = _base(base)
    if not isinstance(joint, (list, tuple)) or not joint or not all(isinstance(r, (list, tuple)) for r in joint):
        raise ToolboxError("'joint' must be a table (list of rows).")
    width = len(joint[0])
    if any(len(r) != width for r in joint) or len(joint) * width > 100_000:
        raise ToolboxError("Every row of 'joint' must have the same length.")
    flat = _distribution([v for r in joint for v in r], "joint")
    table = [flat[i * width:(i + 1) * width] for i in range(len(joint))]
    px = [sum(r) for r in table]
    py = [sum(table[i][j] for i in range(len(table))) for j in range(width)]
    H = lambda dist: -sum(v * _log(v, b) for v in dist if v > 0)
    hx, hy, hxy = H(px), H(py), H(flat)
    mi = max(0.0, hx + hy - hxy)
    return {"H(X)": clean(hx), "H(Y)": clean(hy), "H(X,Y)": clean(hxy), "H(X|Y)": clean(hxy - hy),
            "H(Y|X)": clean(hxy - hx), "I(X;Y)": clean(mi), "independent": mi < 1e-12,
            "marginal_X": [clean(v) for v in px], "marginal_Y": [clean(v) for v in py], "unit": unit}


@operation("advanced", "Information theory", "channel_capacity(error_probability=0.1)")
def channel_capacity(error_probability=None, channel=None):
    """
    Channel capacity: the highest rate (bits per use) at which information
    can be sent with arbitrarily small error (Shannon's noisy-channel theorem).

    * Binary symmetric channel with crossover probability p: C = 1 - H(p).
    * Any discrete channel matrix channel[x][y] = P(output y | input x):
      computed with the Blahut-Arimoto algorithm.

    Inputs:
        error_probability (float | None): p for a binary symmetric channel.
        channel (list[list[float]] | None): A channel matrix (rows sum to 1).

    Returns:
        dict: {"capacity_bits", "best_input_distribution", "channel_type"}
    """
    if (error_probability is None) == (channel is None):
        raise ToolboxError("Give either 'error_probability' (binary symmetric channel) or 'channel'.")
    if error_probability is not None:
        p = number(error_probability, "error_probability")
        if not 0 <= p <= 1:
            raise ToolboxError("'error_probability' must be between 0 and 1.")
        h = -sum(v * math.log2(v) for v in (p, 1 - p) if v > 0)
        return {"channel_type": "binary symmetric", "capacity_bits": clean(1 - h),
                "best_input_distribution": [0.5, 0.5], "formula": "C = 1 - H(p)"}
    if not isinstance(channel, (list, tuple)) or not 1 <= len(channel) <= 100:
        raise ToolboxError("'channel' must be a matrix with 1 to 100 rows.")
    W = []
    for i, row in enumerate(channel):
        r = number_list(row, f"channel[{i}]", 1, 100)
        if any(v < 0 for v in r) or abs(sum(r) - 1) > 1e-9:
            raise ToolboxError(f"Row {i + 1} of 'channel' must be probabilities adding to 1.")
        W.append(r)
    if any(len(r) != len(W[0]) for r in W):
        raise ToolboxError("Every row of 'channel' must have the same length.")
    m, n = len(W), len(W[0])
    p = [1 / m] * m
    capacity = 0.0
    for _ in range(5000):
        q = [sum(p[i] * W[i][j] for i in range(m)) for j in range(n)]
        d = [sum(W[i][j] * math.log2(W[i][j] / q[j]) for j in range(n) if W[i][j] > 0) for i in range(m)]
        weights = [p[i] * 2 ** d[i] for i in range(m)]
        total = sum(weights)
        lower, upper = math.log2(total), max(d)
        p = [w / total for w in weights]
        capacity = lower
        if upper - lower < 1e-10:
            break
    return {"channel_type": "general (Blahut-Arimoto)", "capacity_bits": clean(round(capacity, 9)),
            "best_input_distribution": [clean(round(v, 9)) for v in p]}


# ---------------------------------------------------------------------------
# Codes
# ---------------------------------------------------------------------------

@operation("advanced", "Coding theory", "huffman_code(text='abracadabra')")
def huffman_code(frequencies=None, text=None):
    """
    Huffman coding: the optimal prefix-free binary code (frequent symbols
    get short codewords). Compares the average length with the entropy.

    Inputs:
        frequencies (dict | None): Symbol -> frequency/probability, e.g. {"a": 5, "b": 2}.
        text (str | None):         Text whose character frequencies are used.

    Returns:
        dict: {"codes": {"a": "0", ...}, "average_length", "entropy", "efficiency",
               "encoded" (for text, up to 2000 bits), "fixed_length_bits"}
    """
    if (frequencies is None) == (text is None):
        raise ToolboxError("Give either 'frequencies' or 'text'.")
    if text is not None:
        if not isinstance(text, str) or not 1 <= len(text) <= 100_000:
            raise ToolboxError("'text' must be 1 to 100 000 characters.")
        freq = Counter(text)
    else:
        if not isinstance(frequencies, dict) or not 1 <= len(frequencies) <= 1000:
            raise ToolboxError("'frequencies' must be a dict of 1 to 1000 symbols.")
        freq = {}
        for k, v in frequencies.items():
            number(v, f"frequency of {k}")
            if v <= 0:
                raise ToolboxError("Frequencies must be positive.")
            freq[str(k)] = v
    total = sum(freq.values())
    if len(freq) == 1:
        codes = {next(iter(freq)): "0"}
    else:
        heap = [(f, i, {s: ""}) for i, (s, f) in enumerate(sorted(freq.items()))]
        heapq.heapify(heap)
        counter = len(heap)
        while len(heap) > 1:
            f1, _, c1 = heapq.heappop(heap)
            f2, _, c2 = heapq.heappop(heap)
            merged = {s: "0" + c for s, c in c1.items()}
            merged.update({s: "1" + c for s, c in c2.items()})
            heapq.heappush(heap, (f1 + f2, counter, merged))
            counter += 1
        codes = heap[0][2]
    avg = sum(freq[s] / total * len(c) for s, c in codes.items())
    h = -sum(f / total * math.log2(f / total) for f in freq.values())
    result = {"codes": dict(sorted(codes.items(), key=lambda kv: (len(kv[1]), kv[0]))),
              "average_length": clean(avg), "entropy": clean(h), "efficiency": clean(h / avg) if avg else 1.0,
              "fixed_length_bits": max(1, math.ceil(math.log2(len(freq))))}
    if text is not None:
        encoded = "".join(codes[ch] for ch in text)
        result.update({"encoded": encoded[:2000], "encoded_bits": len(encoded),
                       "uncompressed_bits (8 per char)": 8 * len(text)})
    return result


_HAMMING_G = [[1, 1, 0, 1], [1, 0, 1, 1], [1, 0, 0, 0], [0, 1, 1, 1], [0, 1, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]]


def _bits(value, length, name):
    """
    Check a bit string such as "1011" (or list of 0/1).

    Inputs:
        value (str | list): The bits.
        length (int):       Required length.
        name (str):         Name for error messages.

    Returns:
        list[int]: The bits.
    """
    bits = list(value) if isinstance(value, str) else value
    if not isinstance(bits, (list, tuple)) or len(bits) != length:
        raise ToolboxError(f"'{name}' must be exactly {length} bits, e.g. '{'1011' if length == 4 else '0110011'}'.")
    out = []
    for b in bits:
        if str(b) not in ("0", "1"):
            raise ToolboxError(f"'{name}' may only contain 0 and 1.")
        out.append(int(b))
    return out


@operation("advanced", "Coding theory", "hamming_code(data='1011')")
def hamming_code(data=None, received=None):
    """
    Hamming(7,4) code: 4 data bits + 3 parity bits; corrects any single-bit
    error. Bit positions 1..7 are p1 p2 d1 p3 d2 d3 d4.

    Inputs:
        data (str | None):     4 data bits to encode, e.g. "1011".
        received (str | None): 7 received bits to check and correct, e.g. "0110111".

    Returns:
        dict: encode -> {"codeword", "parity_bits"};
              decode -> {"syndrome", "error_position" (0 = none), "corrected", "data"}
    """
    if (data is None) == (received is None):
        raise ToolboxError("Give either 'data' (4 bits to encode) or 'received' (7 bits to decode).")
    if data is not None:
        d = _bits(data, 4, "data")
        word = [sum(g * b for g, b in zip(row, d)) % 2 for row in _HAMMING_G]
        return {"data": "".join(map(str, d)), "codeword": "".join(map(str, word)),
                "parity_bits": {"p1": word[0], "p2": word[1], "p3": word[3]},
                "layout": "positions 1-7 = p1 p2 d1 p3 d2 d3 d4"}
    r = _bits(received, 7, "received")
    s1 = (r[0] + r[2] + r[4] + r[6]) % 2
    s2 = (r[1] + r[2] + r[5] + r[6]) % 2
    s3 = (r[3] + r[4] + r[5] + r[6]) % 2
    position = s1 + 2 * s2 + 4 * s3
    fixed = list(r)
    if position:
        fixed[position - 1] ^= 1
    return {"received": "".join(map(str, r)), "syndrome": f"{s3}{s2}{s1}", "error_position": position,
            "corrected": "".join(map(str, fixed)), "data": "".join(str(fixed[i]) for i in (2, 4, 5, 6)),
            "note": "No error detected." if not position else f"Single-bit error at position {position} corrected."}


@operation("advanced", "Coding theory", "code_distance(['00000', '01011', '10101', '11110'])")
def code_distance(codewords):
    """
    Minimum Hamming distance d of a block code, and its power:
    it detects up to d - 1 errors and corrects up to ⌊(d - 1)/2⌋.
    (With two words, this is simply their Hamming distance.)

    Inputs:
        codewords (list[str]): Equal-length words, e.g. ["000", "111"] (any symbols).

    Returns:
        dict: {"minimum_distance", "detects_errors", "corrects_errors", "closest_pair",
               "rate" (binary codes), "length", "size"}
    """
    if not isinstance(codewords, (list, tuple)) or not 2 <= len(codewords) <= 2000:
        raise ToolboxError("'codewords' must be a list of 2 to 2000 words.")
    words = [text(w, "codeword") for w in codewords]
    n = len(words[0])
    if any(len(w) != n for w in words):
        raise ToolboxError("Every codeword must have the same length.")
    if len(set(words)) != len(words):
        raise ToolboxError("The codewords must be different.")
    best, pair = n + 1, None
    for a, b in itertools.combinations(words, 2):
        d = sum(x != y for x, y in zip(a, b))
        if d < best:
            best, pair = d, [a, b]
    result = {"length": n, "size": len(words), "minimum_distance": best, "detects_errors": best - 1,
              "corrects_errors": (best - 1) // 2, "closest_pair": pair}
    if set("".join(words)) <= {"0", "1"}:
        result["rate"] = clean(math.log2(len(words)) / n)
        result["meets_hamming_bound_with_equality (perfect code)"] = (
            len(words) * sum(math.comb(n, i) for i in range((best - 1) // 2 + 1)) == 2 ** n)
    return result


@operation("advanced", "Coding theory", "crc_checksum('11010011101100', '1011')")
def crc_checksum(data, generator, check=False):
    """
    Cyclic redundancy check: divide the message polynomial (with zeros
    appended) by the generator polynomial mod 2; the remainder is the CRC.
    With check=True, the data already includes the CRC and a zero remainder
    means "no error detected".

    Inputs:
        data (str):      Message bits, e.g. "11010011101100".
        generator (str): Generator bits starting with 1, e.g. "1011" (x³ + x + 1).
        check (bool):    True to verify a received word instead.

    Returns:
        dict: {"crc", "transmitted"} or {"remainder", "error_detected"}
    """
    d, g = text(data, "data"), text(generator, "generator")
    if set(d) - {"0", "1"} or set(g) - {"0", "1"}:
        raise ToolboxError("'data' and 'generator' may only contain the bits 0 and 1.")
    if not 2 <= len(g) <= 65 or g[0] != "1":
        raise ToolboxError("'generator' must be 2 to 65 bits starting with 1.")
    if not 1 <= len(d) <= 100_000:
        raise ToolboxError("'data' must be 1 to 100 000 bits.")
    work = list(d if check else d + "0" * (len(g) - 1))
    for i in range(len(work) - len(g) + 1):
        if work[i] == "1":
            for j, bit in enumerate(g):
                work[i + j] = "0" if work[i + j] == bit else "1"
    remainder = "".join(work[-(len(g) - 1):])
    degree = len(g) - 1
    poly = " + ".join((f"x^{degree - i}" if degree - i > 1 else ("x" if degree - i == 1 else "1"))
                      for i, b in enumerate(g) if b == "1")
    if check:
        return {"received": d, "generator_polynomial": poly, "remainder": remainder,
                "error_detected": "1" in remainder}
    return {"data": d, "generator_polynomial": poly, "crc": remainder, "transmitted": d + remainder}


# ---------------------------------------------------------------------------
# Combinatorial designs
# ---------------------------------------------------------------------------

@operation("advanced", "Combinatorial design", "latin_square(4)")
def latin_square(n=None, square=None, orthogonal=False):
    """
    Latin squares: n × n grids where every symbol appears once in each row
    and each column.

    Inputs:
        n (int | None):            Build the cyclic Latin square of order n (1 to 30).
        square (list[list] | None): A square to check instead.
        orthogonal (bool):         Also build an orthogonal mate, a second square such that
                                   every ordered pair of symbols appears exactly once
                                   when the two are overlaid (odd n only).

    Returns:
        dict: {"square": [[...]], "is_latin": True, "mate": [[...]] (if asked)}
              or, when checking: {"is_latin", "problems": [...]}
    """
    if square is not None:
        if not isinstance(square, (list, tuple)) or not 1 <= len(square) <= 50:
            raise ToolboxError("'square' must be a list of 1 to 50 rows.")
        size = len(square)
        if any(not isinstance(r, (list, tuple)) or len(r) != size for r in square):
            raise ToolboxError("The square must have as many columns as rows.")
        symbols = {str(v) for v in square[0]}
        problems = []
        if len(symbols) != size:
            problems.append("The first row repeats a symbol.")
        for i, row in enumerate(square):
            if {str(v) for v in row} != symbols:
                problems.append(f"Row {i + 1} does not contain each symbol exactly once.")
        for j in range(size):
            if {str(square[i][j]) for i in range(size)} != symbols:
                problems.append(f"Column {j + 1} does not contain each symbol exactly once.")
        return {"is_latin": not problems, "order": size, "problems": problems[:20]}
    integer(n, "n", 1, 30)
    grid = [[(i + j) % n + 1 for j in range(n)] for i in range(n)]
    result = {"order": n, "square": grid, "is_latin": True, "construction": "cyclic: entry = (row + column) mod n + 1"}
    if orthogonal:
        if n % 2 == 0:
            result["mate"] = None
            result["note"] = ("This construction needs odd n. (Orthogonal pairs exist for every n except 2 and 6, "
                              "Euler's 36 officers problem.)")
        else:
            mate = [[(2 * i + j) % n + 1 for j in range(n)] for i in range(n)]
            pairs = {(grid[i][j], mate[i][j]) for i in range(n) for j in range(n)}
            result.update({"mate": mate, "orthogonal": len(pairs) == n * n,
                           "mate_construction": "entry = (2·row + column) mod n + 1"})
    return result


@operation("advanced", "Combinatorial design", "block_design([[1,2,3],[1,4,5],[1,6,7],[2,4,6],[2,5,7],[3,4,7],[3,5,6]])")
def block_design(blocks):
    """
    Check whether a family of blocks is a balanced incomplete block design
    BIBD(v, b, r, k, λ): v points, b blocks of size k, every point in r
    blocks and every pair of points together in exactly λ blocks.
    (The example is the Fano plane, a BIBD(7, 7, 3, 3, 1).)

    Inputs:
        blocks (list[list]): The blocks, e.g. [[1, 2, 3], [1, 4, 5], ...].

    Returns:
        dict: {"is_bibd", "v", "b", "r", "k", "lambda", "identities_hold", "problems"}
    """
    if not isinstance(blocks, (list, tuple)) or not 1 <= len(blocks) <= 2000:
        raise ToolboxError("'blocks' must be a list of 1 to 2000 blocks.")
    family = []
    for i, block in enumerate(blocks):
        if not isinstance(block, (list, tuple)) or not block:
            raise ToolboxError(f"Block {i + 1} must be a non-empty list.")
        members = [str(x) for x in block]
        if len(set(members)) != len(members):
            raise ToolboxError(f"Block {i + 1} repeats a point.")
        family.append(frozenset(members))
    points = sorted(set().union(*family), key=lambda s: (len(s), s))
    if len(points) > 300:
        raise ToolboxError("Designs are limited to 300 points.")
    problems = []
    sizes = {len(b) for b in family}
    k = len(family[0]) if len(sizes) == 1 else None
    if k is None:
        problems.append(f"Blocks have different sizes: {sorted(sizes)}.")
    replication = Counter(p for b in family for p in b)
    rs = set(replication.values())
    r = next(iter(rs)) if len(rs) == 1 else None
    if r is None:
        problems.append("Points appear in different numbers of blocks.")
    pair_counts = Counter(pair for b in family for pair in itertools.combinations(sorted(b), 2))
    lam_values = {pair_counts.get(pair, 0) for pair in itertools.combinations(sorted(points), 2)}
    lam = next(iter(lam_values)) if len(lam_values) == 1 else None
    if lam is None:
        problems.append(f"Pairs of points appear together different numbers of times: {sorted(lam_values)}.")
    v, b = len(points), len(family)
    result = {"v (points)": v, "b (blocks)": b, "r (replication)": r, "k (block size)": k, "lambda": lam,
              "is_bibd": not problems and k is not None and k < v, "problems": problems}
    if not problems:
        result["identities_hold"] = (b * k == v * r) and (r * (k - 1) == lam * (v - 1))
        result["fisher_inequality_b_ge_v"] = b >= v
        result["symmetric"] = b == v
    return result
