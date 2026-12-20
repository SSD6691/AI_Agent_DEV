"""
toolbox/password_generator.py

Generates very strong passwords, passphrases, PINs and complex passcodes,
makes QR codes for them, and rates the strength of any password. Designed
to be called by other scripts.

What this file provides:
    generate_password(...)          - a random password from chosen character types or a
                                      preset: "numeric", "alpha", "alphanumeric", "hex",
                                      "full" (default) or your own character set; one or many.
    generate_pin(...)               - a numeric PIN (4-12 digits) that is never an easy-to-guess
                                      pattern such as 1234, 1111, 1212 or a year.
    generate_complex_passcode(...)  - a passcode with guaranteed minimum counts of each
                                      character type, no repeated characters, no runs such as
                                      "abc", "123" or "qwe", optionally in groups (Ab3$-9xK!-...).
    generate_from_pattern(...)      - a passcode following a template, e.g. "Aaaa-9999-!!".
    generate_passphrase(...)        - a random multi-word passphrase (easier to remember).
    password_qr_code(...)           - a QR code of a password (or a Wi-Fi network login), shown
                                      as text for the terminal and, only when asked, saved as
                                      PNG/SVG files in the Output_Files folder.
    check_password_strength(pw)     - rate an existing password and suggest improvements.

How strong is "unbreakable"?
    No password is literally unbreakable, but it can be impossible to guess
    in practice. Strength is measured in bits of entropy (randomness): each
    extra bit doubles the number of guesses an attacker needs. A random
    20-character password using all 94 keyboard characters has about 131
    bits. At a trillion guesses per second, trying them all would take far
    longer than the age of the universe. The defaults here aim for that level.

Security:
    All randomness comes from Python's `secrets` module (the operating
    system's secure random source), never the predictable `random` module.
    Passwords are only returned, never written to logs. The ONLY time
    anything is written to disk is password_qr_code(..., save=True), which
    the caller must ask for explicitly; the result then carries a warning,
    because a QR image of a password is as sensitive as the password itself.

Short passwords:
    The full character set needs at least 12 characters. Presets with fewer
    character types (numeric, alpha, alphanumeric, hex, custom) accept 8+
    and PINs 4+, but anything under 12 characters comes back with a
    "warning": PINs and short codes are only safe where the number of
    guesses is limited (a phone lock screen, a bank card).

All functions return JSON-friendly dicts and raise ToolboxError on invalid
input. Run `python -m toolbox.password_generator` from the project folder
to see a demo.
"""

import math
import re
import secrets
import string
from datetime import datetime
from pathlib import Path

from .errors import ToolboxError


MIN_LENGTH = 12            # minimum for the full character set (and the strength advice)
MIN_PRESET_LENGTH = 8      # minimum for presets with fewer character types
MAX_LENGTH = 128
DEFAULT_LENGTH = 20
MAX_COUNT = 50             # most passwords made in one call

# Character-set presets for generate_password(charset=...)
CHARSETS = {
    "numeric": string.digits,
    "alpha": string.ascii_letters,
    "alphanumeric": string.ascii_letters + string.digits,
    "hex": "0123456789abcdef",
    "full": string.ascii_letters + string.digits + string.punctuation,
}

# Keyboard rows, used to reject runs such as "qwe", "asd" or "789"
KEYBOARD_ROWS = ("qwertyuiop", "asdfghjkl", "zxcvbnm", "1234567890")

# PINs that people choose most often (besides sequences, repeats and years)
COMMON_PINS = {"1004", "2000", "6969", "1122", "2580", "0852", "1313", "4444", "7777", "1010",
               "112233", "121212", "123321", "159753", "147258", "696969", "102030"}

# Where QR images are saved when save=True (project folder / Output_Files)
OUTPUT_FOLDER = Path(__file__).resolve().parent.parent / "Output_Files"

# Longest text a password QR code may hold
MAX_QR_TEXT = 1000

# Characters that are easy to confuse when reading or typing a password
AMBIGUOUS_CHARACTERS = set("0O1lI|`'\"")

# Assumed attacker speed for crack-time estimates (a very powerful offline attack)
GUESSES_PER_SECOND = 1e12

# A few of the most common passwords, flagged by the strength checker
COMMON_PASSWORDS = {
    "password", "123456", "12345678", "123456789", "qwerty", "abc123",
    "111111", "letmein", "welcome", "admin", "iloveyou", "monkey",
    "dragon", "football", "sunshine", "password1", "qwerty123", "1234567890",
}

# Word list for passphrases: short, common, easy-to-type words
WORDS = (
    "acid acorn actor adapt agent album alert alien alpha amber angle ankle "
    "apple april arena armor arrow atlas attic audio autumn award bacon badge "
    "baker bamboo banjo barn basil beach beard bench berry bison blade blank "
    "blaze blend bloom board boat bonus boost brain brave bread brick bridge "
    "brook brush bubble buddy cabin cable cactus camel candy canoe canyon cargo "
    "carpet castle cedar chalk charm chess chief cider cinema circle citrus "
    "clock cloud clover cobra cocoa comet coral cotton couch crane crater "
    "crisp crown crystal cube cycle daisy dance delta denim desert diary "
    "dingo disco dolphin donut dragon dream drift drum eagle earth echo "
    "eclipse elbow ember empire engine epic falcon fancy feather fern fiber "
    "fiddle field flame flute focus forest fossil fox frost fruit galaxy "
    "garden garlic gecko giant ginger glacier globe glove gold grape gravity "
    "guitar habit hammer harbor hazel helmet hero honey horizon hotel humble "
    "icicle igloo index island ivory jacket jaguar jelly jewel jungle kayak "
    "kernel kettle kite koala ladder lagoon lantern laser lemon lilac lion "
    "llama lobster lunar magnet mango maple marble meadow melon mint mirror "
    "monkey moose motor mountain muffin nectar needle noble nugget oasis ocean "
    "olive onion opera orbit orchid otter oxygen paddle panda paper parrot "
    "peach pebble pepper piano pickle pilot pixel planet plaza pocket polar "
    "pony potato prism pumpkin puzzle quartz quest quiet rabbit radar rainbow "
    "raven reef rhythm ribbon river robot rocket rose ruby saddle salmon "
    "sapphire saturn scarf shadow shell silver sketch sky snow socket solar "
    "spark spider spoon squid stamp star stone storm sugar summit sunset swan "
    "tablet tango temple thunder tiger timber toast tomato topaz torch tower "
    "tulip tundra turtle umbrella unicorn valley velvet violet violin volcano "
    "waffle walnut walrus wave whale willow window winter wizard wolf yogurt "
    "zebra zephyr zigzag"
).split()


def _entropy_label(bits):
    """
    Turn an entropy value into a strength label. The thresholds match the
    attacker speed used by _crack_time() (1 trillion guesses per second):
    under 40 bits falls in seconds, 60 bits in about a week, 80 bits takes
    about 19,000 years, and 100+ bits is beyond any realistic attack.

    Inputs:
        bits (float): Entropy of a password in bits.

    Returns:
        str: One of "Very weak", "Weak", "Reasonable", "Strong", "Very strong".
    """
    if bits < 40:
        return "Very weak"
    if bits < 60:
        return "Weak"
    if bits < 80:
        return "Reasonable"
    if bits < 100:
        return "Strong"
    return "Very strong"


def _crack_time(bits):
    """
    Estimate how long a brute-force attack would take on average.

    Inputs:
        bits (float): Entropy of the password in bits.

    Returns:
        str: A human-readable duration, e.g. "3 hours" or
             "billions of years (far longer than the age of the universe)".
    """
    # On average an attacker finds the password after trying half the possibilities
    seconds = (2 ** min(bits, 1000)) / 2 / GUESSES_PER_SECOND

    units = [
        ("years", 365.25 * 24 * 3600),
        ("days", 24 * 3600),
        ("hours", 3600),
        ("minutes", 60),
        ("seconds", 1),
    ]
    if seconds < 1:
        return "less than a second"
    years = seconds / units[0][1]
    if years >= 1e9:
        return "billions of years (far longer than the age of the universe)"
    if years >= 1e6:
        return f"about {years / 1e6:,.0f} million years"
    for name, size in units:
        if seconds >= size:
            amount = round(seconds / size)
            unit = name[:-1] if amount == 1 else name  # "1 second", not "1 seconds"
            return f"about {amount:,} {unit}"
    return "less than a second"


def _check_whole_number(value, name, minimum, maximum):
    """
    Check that a value is a whole number within a range.

    Inputs:
        value (int):   The value to check.
        name (str):    Name of the value, used in the error message.
        minimum (int): Smallest allowed value.
        maximum (int): Largest allowed value.

    Returns:
        int: The value, unchanged, if it is valid.

    Raises:
        ToolboxError: If the value is not a whole number or is out of range.
    """
    if isinstance(value, bool) or not isinstance(value, int):
        raise ToolboxError(f"'{name}' must be a whole number, got {value!r}.")
    if not minimum <= value <= maximum:
        raise ToolboxError(f"'{name}' must be between {minimum} and {maximum}, got {value}.")
    return value


def _check_flag(value, name):
    """
    Check that a value is True or False.

    Inputs:
        value (bool): The value to check.
        name (str):   Name of the value, used in the error message.

    Returns:
        bool: The value, unchanged.

    Raises:
        ToolboxError: If the value is not a bool.
    """
    if not isinstance(value, bool):
        raise ToolboxError(f"'{name}' must be True or False, got {value!r}.")
    return value


def _secure_shuffle(items):
    """
    Shuffle a list in place with the secure Fisher-Yates algorithm.

    Inputs:
        items (list): The list to shuffle (changed in place).

    Returns:
        list: The same list, shuffled.
    """
    for i in range(len(items) - 1, 0, -1):
        j = secrets.randbelow(i + 1)
        items[i], items[j] = items[j], items[i]
    return items


def _strength(bits, length):
    """
    Strength fields shared by every generator, with a warning for short codes.

    Inputs:
        bits (float): Entropy in bits.
        length (int): Number of characters (or digits).

    Returns:
        dict: {"entropy_bits", "strength", "estimated_crack_time"} plus
              "warning" when the code is shorter than MIN_LENGTH.
    """
    result = {"entropy_bits": round(bits, 1), "strength": _entropy_label(bits),
              "estimated_crack_time": _crack_time(bits)}
    if length < MIN_LENGTH:
        result["warning"] = (f"Only {length} characters: fine where guesses are limited (a lock screen, "
                             f"a bank card), but use {MIN_LENGTH}+ characters for online accounts.")
    return result


def _custom_charset(characters):
    """
    Check a custom character set: printable, no spaces, at least 2 different characters.

    Inputs:
        characters (str): The characters allowed, e.g. "ABCDEF0123456789".

    Returns:
        str: The distinct characters, in their original order.

    Raises:
        ToolboxError: If the set is not usable.
    """
    if not isinstance(characters, str):
        raise ToolboxError(f"'characters' must be a string of characters, got {characters!r}.")
    unique = "".join(dict.fromkeys(characters))
    if any(c.isspace() or not c.isprintable() for c in unique):
        raise ToolboxError("A custom character set may not contain spaces or invisible characters.")
    if len(unique) < 2:
        raise ToolboxError("A custom character set needs at least 2 different characters.")
    return unique


def generate_password(length=DEFAULT_LENGTH, uppercase=True, lowercase=True,
                      digits=True, symbols=True, exclude_ambiguous=False, charset=None, count=1,
                      characters=None):
    """
    Generate a cryptographically secure random password (or several).

    Choose the characters in ONE of three ways:
      1. the four switches (uppercase, lowercase, digits, symbols), or
      2. a `charset` preset:
            "numeric"       0-9                     e.g. 48203915
            "alpha"         A-Z and a-z             e.g. kQwTzRbHmY
            "alphanumeric"  A-Z, a-z, 0-9           e.g. 7bQ2xK9mPz
            "hex"           0-9, a-f                e.g. 9f03be7c41
            "full"          everything incl. symbols (the default)
      3. your own `characters`, e.g. "ABCDEFGHJKLMNPQRSTUVWXYZ23456789".
    When several character types are used, at least one of each is included,
    and the characters are securely shuffled.

    Inputs:
        length (int):             Number of characters: 12-128 for the full set,
                                  8-128 for presets and custom sets. Default 20.
        uppercase (bool):         Include A-Z (ignored when charset is given). Default True.
        lowercase (bool):         Include a-z (ignored when charset is given). Default True.
        digits (bool):            Include 0-9 (ignored when charset is given). Default True.
        symbols (bool):           Include punctuation such as !@#$% (ignored when charset is given). Default True.
        exclude_ambiguous (bool): Leave out look-alike characters (0 O 1 l I | ` ' ").
                                  Useful for passwords people must type. Default False.
        charset (str | None):     A preset name (see above). Default None.
        count (int):              How many passwords to make (1 to 50). Default 1.
        characters (str | None):  Your own characters to draw from (at least 2 different,
                                  no spaces). Default None.

    Returns:
        dict: {
            "password": str              - the generated password (count = 1), or
            "passwords": list[str]       - the generated passwords (count > 1),
            "length": int                - number of characters,
            "charset": str               - preset name, "custom" or "selected types",
            "character_pool": int        - number of different characters it was drawn from,
            "entropy_bits": float        - randomness in bits (higher is stronger),
            "strength": str              - "Very weak" ... "Very strong",
            "estimated_crack_time": str  - average brute-force time at 1 trillion guesses/second,
            "warning": str               - only when shorter than 12 characters
        }

    Raises:
        ToolboxError: If the length, count, switches or character set are invalid.
    """
    _check_whole_number(count, "count", 1, MAX_COUNT)
    for flag, name in ((uppercase, "uppercase"), (lowercase, "lowercase"), (digits, "digits"),
                       (symbols, "symbols"), (exclude_ambiguous, "exclude_ambiguous")):
        _check_flag(flag, name)

    if charset is not None and characters is not None:
        raise ToolboxError("Give either 'charset' (a preset) or 'characters' (your own), not both.")
    if characters is not None:
        label = "custom"
        groups = [_custom_charset(characters)]
        minimum = MIN_PRESET_LENGTH
    elif charset is None or charset == "full":
        label = "full" if charset == "full" else "selected types"
        if charset == "full":
            uppercase = lowercase = digits = symbols = True
        groups = []
        if uppercase:
            groups.append(string.ascii_uppercase)
        if lowercase:
            groups.append(string.ascii_lowercase)
        if digits:
            groups.append(string.digits)
        if symbols:
            groups.append(string.punctuation)
        if not groups:
            raise ToolboxError("Select at least one character type (uppercase, lowercase, digits or symbols).")
        # all four types = the full set (12+); fewer types = like a preset (8+)
        minimum = MIN_LENGTH if len(groups) == 4 else MIN_PRESET_LENGTH
    else:
        key = charset.strip().lower() if isinstance(charset, str) else charset
        if key in CHARSETS:
            label = key
            pool_text = CHARSETS[key]
            groups = {"numeric": [string.digits], "hex": ["0123456789", "abcdef"],
                      "alpha": [string.ascii_uppercase, string.ascii_lowercase],
                      "alphanumeric": [string.ascii_uppercase, string.ascii_lowercase, string.digits]}[key]
            if key == "hex":
                groups = [pool_text]        # hex digits are one type; don't force letters
        else:
            raise ToolboxError(f"Unknown charset {charset!r}. Choose one of: {', '.join(CHARSETS)} "
                               "(or give your own characters with 'characters').")
        minimum = MIN_PRESET_LENGTH
    _check_whole_number(length, "length", minimum, MAX_LENGTH)

    if exclude_ambiguous:
        groups = ["".join(c for c in group if c not in AMBIGUOUS_CHARACTERS) for group in groups]
        groups = [group for group in groups if group]
        if not groups or len(set("".join(groups))) < 2:
            raise ToolboxError("Excluding look-alike characters leaves too few characters to choose from.")

    pool = "".join(dict.fromkeys("".join(groups)))

    def one_password():
        """
        Build one password: one character from each group, the rest from the pool, shuffled.

        Inputs:
            None (uses length, groups and pool from the enclosing call).

        Returns:
            str: The password.
        """
        characters = [secrets.choice(group) for group in groups]
        characters += [secrets.choice(pool) for _ in range(length - len(characters))]
        return "".join(_secure_shuffle(characters))

    passwords = [one_password() for _ in range(count)]
    bits = length * math.log2(len(pool))
    result = {"password": passwords[0]} if count == 1 else {"passwords": passwords}
    result.update({"length": length, "charset": label, "character_pool": len(pool)})
    result.update(_strength(bits, length))
    return result


def generate_passphrase(words=10, separator="-", capitalize=False, add_number=False):
    """
    Generate a random passphrase made of common words, e.g.
    "maple-orbit-cactus-violet-anchor-ripple-torch-wave-comet-lemon".

    Passphrases are easier to remember and type than random characters.
    Each word adds about 8 bits of entropy (log2 of the word-list size), so
    more words means a stronger passphrase: 10 words is about 82 bits
    ("Strong"), 13 words passes 100 bits ("Very strong").

    Inputs:
        words (int):       Number of words (4 to 20). Default 10.
        separator (str):   Text placed between words. Default "-".
        capitalize (bool): Capitalize the first letter of each word. Default False.
        add_number (bool): Append a random two-digit number. Default False.

    Returns:
        dict: {
            "passphrase": str            - the generated passphrase,
            "words": int                 - number of words used,
            "entropy_bits": float        - randomness in bits,
            "strength": str              - "Very weak" ... "Very strong",
            "estimated_crack_time": str  - average brute-force time at 1 trillion guesses/second
        }

    Raises:
        ToolboxError: If words is out of range or separator is not text.
    """
    _check_whole_number(words, "words", 4, 20)
    if not isinstance(separator, str):
        raise ToolboxError(f"'separator' must be text, got {separator!r}.")

    chosen = [secrets.choice(WORDS) for _ in range(words)]
    if capitalize:
        chosen = [word.capitalize() for word in chosen]

    bits = words * math.log2(len(WORDS))
    if add_number:
        chosen.append(f"{secrets.randbelow(100):02d}")
        bits += math.log2(100)

    return {
        "passphrase": separator.join(chosen),
        "words": words,
        "entropy_bits": round(bits, 1),
        "strength": _entropy_label(bits),
        "estimated_crack_time": _crack_time(bits),
    }


def _weak_pin_reason(pin):
    """
    Say why a PIN is easy to guess, or return None if it is not.

    Checks: all the same digit (1111), counting up or down (1234, 9876,
    7890), a repeated block (1212, 123123), a year 1900-2099 (4 digits),
    a two-digit-pairs pattern (1122) and a list of very common PINs.

    Inputs:
        pin (str): The digits.

    Returns:
        str | None: The reason it is weak, or None.
    """
    if len(set(pin)) == 1:
        return "all the same digit"
    steps = {(int(b) - int(a)) % 10 for a, b in zip(pin, pin[1:])}
    if steps in ({1}, {9}):
        return "counts up or down"
    for size in range(1, len(pin) // 2 + 1):
        if len(pin) % size == 0 and pin == pin[:size] * (len(pin) // size):
            return "a repeated block"
    if len(pin) == 4 and 1900 <= int(pin) <= 2099:
        return "looks like a year"
    if len(pin) % 2 == 0 and all(pin[i] == pin[i + 1] for i in range(0, len(pin), 2)):
        return "pairs of repeated digits"
    if pin in COMMON_PINS:
        return "one of the most common PINs"
    return None


def generate_pin(length=6, count=1):
    """
    Generate a numeric PIN that is never an easy-to-guess pattern (1234,
    1111, 1212, 1122, a year such as 1987, or a very common PIN).

    PINs are short, so they are only safe where the number of attempts is
    limited (phone lock screens, bank cards, door keypads).

    Inputs:
        length (int): Number of digits (4 to 12). Default 6.
        count (int):  How many PINs to make (1 to 50). Default 1.

    Returns:
        dict: {
            "pin": str | "pins": list[str]  - the PIN (count = 1) or PINs,
            "length": int, "entropy_bits": float, "strength": str,
            "estimated_crack_time": str, "warning": str,
            "rejected_patterns": list[str]  - the kinds of PINs that are never produced
        }

    Raises:
        ToolboxError: If length or count is out of range.
    """
    _check_whole_number(length, "length", 4, 12)
    _check_whole_number(count, "count", 1, MAX_COUNT)
    pins = []
    while len(pins) < count:
        pin = "".join(secrets.choice(string.digits) for _ in range(length))
        if _weak_pin_reason(pin) is None and pin not in pins:
            pins.append(pin)
    result = {"pin": pins[0]} if count == 1 else {"pins": pins}
    result["length"] = length
    # the rejected patterns are a tiny fraction of all PINs, so the entropy is ~log2(10^n)
    result.update(_strength(length * math.log2(10), length))
    result["rejected_patterns"] = ["all the same digit", "counting up or down", "repeated blocks",
                                   "years 1900-2099", "pairs of repeated digits", "very common PINs"]
    return result


def _has_run(text, size=3):
    """
    Check for an easy run of `size` characters: counting up or down in the
    alphabet or digits (abc, 321) or along a keyboard row (qwe, lkj, 789).
    Upper/lower case does not matter.

    Inputs:
        text (str): The text to check (separators already removed).
        size (int): Length of run that counts as "easy". Default 3.

    Returns:
        bool: True if the text contains such a run.
    """
    low = text.lower()
    for i in range(len(low) - size + 1):
        part = low[i:i + size]
        if all(c.isalnum() for c in part):
            steps = {ord(b) - ord(a) for a, b in zip(part, part[1:])}
            if steps in ({1}, {-1}) and (part.isdigit() or part.isalpha()):
                return True
        for row in KEYBOARD_ROWS:
            if part in row or part in row[::-1]:
                return True
    return False


def generate_complex_passcode(length=20, min_uppercase=2, min_lowercase=2, min_digits=2, min_symbols=2,
                              no_repeats=True, no_sequences=True, group_size=0, separator="-",
                              exclude_ambiguous=False, allowed_symbols=None):
    """
    Generate a complex passcode with strict rules, as many company and
    banking systems require:
        - at least a minimum number of uppercase letters, lowercase letters,
          digits and symbols,
        - no character used twice (no_repeats),
        - no easy runs such as "abc", "321", "qwe" or "789" (no_sequences),
        - optionally split into groups for readability, e.g. "K7#p-Q2!x-9vM@-Lr4$".

    Inputs:
        length (int):            Characters, not counting separators (8 to 128). Default 20.
        min_uppercase (int):     Minimum A-Z (0 to length). Default 2.
        min_lowercase (int):     Minimum a-z. Default 2.
        min_digits (int):        Minimum 0-9. Default 2.
        min_symbols (int):       Minimum symbols. Default 2.
        no_repeats (bool):       Never use a character twice. Default True.
        no_sequences (bool):     Avoid runs of 3 like "abc", "123", "qwe". Default True.
        group_size (int):        Characters per group (0 = no groups, or 2 to 16). Default 0.
        separator (str):         Text between groups (not a letter or digit). Default "-".
        exclude_ambiguous (bool): Leave out look-alikes (0 O 1 l I | ` ' "). Default False.
        allowed_symbols (str | None): Only these symbols (some sites allow just a few,
                                 e.g. "!@#$%^&*"). Default: all punctuation.

    Returns:
        dict: {"passcode": str (with separators), "length": int, "rules": dict,
               "character_pool": int, "entropy_bits": float (approximate), "strength": str,
               "estimated_crack_time": str, "warning": str (only if under 12 characters)}

    Raises:
        ToolboxError: If the rules are impossible (e.g. minimums larger than the length)
                      or an input is invalid.
    """
    _check_whole_number(length, "length", MIN_PRESET_LENGTH, MAX_LENGTH)
    minimums = {}
    for value, name in ((min_uppercase, "min_uppercase"), (min_lowercase, "min_lowercase"),
                        (min_digits, "min_digits"), (min_symbols, "min_symbols")):
        minimums[name] = _check_whole_number(value, name, 0, length)
    for flag, name in ((no_repeats, "no_repeats"), (no_sequences, "no_sequences"),
                       (exclude_ambiguous, "exclude_ambiguous")):
        _check_flag(flag, name)
    if group_size != 0:
        _check_whole_number(group_size, "group_size", 2, 16)
    if not isinstance(separator, str) or len(separator) > 3 or any(c.isalnum() for c in separator):
        raise ToolboxError("'separator' must be up to 3 characters and not letters or digits, e.g. '-'.")
    if sum(minimums.values()) > length:
        raise ToolboxError(f"The minimums add up to {sum(minimums.values())}, more than the length {length}.")

    symbol_set = string.punctuation
    if allowed_symbols is not None:
        if not isinstance(allowed_symbols, str) or not allowed_symbols:
            raise ToolboxError("'allowed_symbols' must be a non-empty string such as '!@#$%'.")
        if any(c.isalnum() or c.isspace() for c in allowed_symbols):
            raise ToolboxError("'allowed_symbols' may only contain symbols (no letters, digits or spaces).")
        symbol_set = "".join(dict.fromkeys(allowed_symbols))
    if group_size:      # the separator must not also appear inside the groups
        symbol_set = "".join(c for c in symbol_set if c not in separator)
    groups = {"min_uppercase": string.ascii_uppercase, "min_lowercase": string.ascii_lowercase,
              "min_digits": string.digits, "min_symbols": symbol_set}
    if exclude_ambiguous:
        groups = {k: "".join(c for c in v if c not in AMBIGUOUS_CHARACTERS) for k, v in groups.items()}
    if any(minimums[k] and not groups[k] for k in groups):
        raise ToolboxError("A required character type has no characters left after the exclusions.")
    for name, chars in groups.items():
        if no_repeats and minimums[name] > len(chars):
            raise ToolboxError(f"{name} = {minimums[name]} is impossible without repeats "
                               f"(only {len(chars)} such characters).")
    # character types that may be used: required ones, plus any other with a non-zero pool
    usable = "".join(chars for chars in groups.values())
    pool = "".join(dict.fromkeys(usable))
    if no_repeats and length > len(pool):
        raise ToolboxError(f"A length of {length} is impossible without repeats (only {len(pool)} characters).")

    for _ in range(2000):
        characters = []
        for name, chars in groups.items():
            choices = list(chars)
            for _ in range(minimums[name]):
                pick = secrets.choice([c for c in choices if c not in characters] if no_repeats else choices)
                characters.append(pick)
        while len(characters) < length:
            pick = secrets.choice(pool)
            if not (no_repeats and pick in characters):
                characters.append(pick)
        _secure_shuffle(characters)
        candidate = "".join(characters)
        if no_sequences and _has_run(candidate):
            continue
        break
    else:
        raise ToolboxError("Could not satisfy all the rules; relax no_sequences or the minimums.")

    if group_size:
        shown = separator.join(candidate[i:i + group_size] for i in range(0, length, group_size))
    else:
        shown = candidate
    if no_repeats:     # drawing without replacement: log2(P(pool, length))
        bits = sum(math.log2(len(pool) - i) for i in range(length))
    else:
        bits = length * math.log2(len(pool))
    result = {"passcode": shown, "length": length, "character_pool": len(pool),
              "rules": {**minimums, "no_repeats": no_repeats, "no_sequences": no_sequences,
                        "group_size": group_size, "exclude_ambiguous": exclude_ambiguous}}
    result.update(_strength(bits, length))
    result["entropy_note"] = "Approximate: the rules remove a small share of possible passcodes."
    return result


_PATTERN_CLASSES = {
    "A": string.ascii_uppercase,
    "a": string.ascii_lowercase,
    "9": string.digits,
    "!": string.punctuation,
    "*": string.ascii_letters + string.digits + string.punctuation,
    "x": string.ascii_lowercase + string.digits,
    "X": string.ascii_uppercase + string.digits,
}


def generate_from_pattern(pattern, exclude_ambiguous=False, count=1):
    """
    Generate a passcode that follows a template. In the pattern:
        A = uppercase letter     a = lowercase letter     9 = digit
        ! = symbol               * = any character
        X = uppercase or digit   x = lowercase or digit
        \\ = take the next character literally (e.g. "\\A" gives a real "A")
    Every other character is copied as typed, so "AAAA-9999-!!" gives
    something like "QTKD-4817-#&" and "PRJ-XXXX-XXXX" gives "PRJ-7K2Q-M9ZD".

    Inputs:
        pattern (str):            The template (1 to 128 characters, at least one
                                  random position).
        exclude_ambiguous (bool): Leave out look-alikes (0 O 1 l I | ` ' "). Default False.
        count (int):              How many to make (1 to 50). Default 1.

    Returns:
        dict: {"passcode": str | "passcodes": list[str], "pattern": str,
               "random_positions": int, "entropy_bits": float, "strength": str,
               "estimated_crack_time": str, "warning": str (if fewer than 12 random positions)}

    Raises:
        ToolboxError: If the pattern is empty, too long or has no random positions.
    """
    if not isinstance(pattern, str) or not pattern:
        raise ToolboxError("'pattern' must be text such as 'AAAA-9999-!!'.")
    if len(pattern) > MAX_LENGTH:
        raise ToolboxError(f"'pattern' is limited to {MAX_LENGTH} characters.")
    _check_flag(exclude_ambiguous, "exclude_ambiguous")
    _check_whole_number(count, "count", 1, MAX_COUNT)
    slots, i = [], 0
    while i < len(pattern):
        ch = pattern[i]
        if ch == "\\" and i + 1 < len(pattern):
            slots.append(pattern[i + 1])          # literal
            i += 2
            continue
        if ch in _PATTERN_CLASSES:
            chars = _PATTERN_CLASSES[ch]
            if exclude_ambiguous:
                chars = "".join(c for c in chars if c not in AMBIGUOUS_CHARACTERS)
            slots.append(("random", chars))
        else:
            slots.append(ch)
        i += 1
    random_slots = [s for s in slots if isinstance(s, tuple)]
    if not random_slots:
        raise ToolboxError("The pattern has no random positions; use A, a, 9, !, *, X or x.")
    codes = ["".join(secrets.choice(s[1]) if isinstance(s, tuple) else s for s in slots) for _ in range(count)]
    bits = sum(math.log2(len(s[1])) for s in random_slots)
    result = {"passcode": codes[0]} if count == 1 else {"passcodes": codes}
    result.update({"pattern": pattern, "random_positions": len(random_slots)})
    result.update(_strength(bits, len(random_slots)))
    return result


def _wifi_escape(text):
    """
    Escape the characters that have a special meaning in the Wi-Fi QR
    format (backslash, semicolon, comma, colon and double quote).

    Inputs:
        text (str): A network name or password.

    Returns:
        str: The escaped text.
    """
    return re.sub(r'([\\;,:"])', r"\\\1", text)


def _qr_text_art(matrix, border=2, dark_terminal=True):
    """
    Draw a QR code with text block characters, two module rows per line
    (▀ ▄ █), so it fits in a terminal and can be scanned from the screen.

    Inputs:
        matrix (list[list[int]]): QR modules, 1 = dark, 0 = light.
        border (int):             Quiet-zone width in modules. Default 2.
        dark_terminal (bool):     True for light-on-dark terminals (the light parts are
                                  drawn as blocks, so the code has the right colours).

    Returns:
        str: The drawing (lines separated by "\\n").
    """
    size = len(matrix)
    total = size + 2 * border

    def drawn(row, col):
        """
        Whether one module position is drawn as a block.

        Inputs:
            row, col (int): Position including the border.

        Returns:
            bool: True to draw a block there.
        """
        r, c = row - border, col - border
        dark = 0 <= r < size and 0 <= c < size and matrix[r][c] == 1
        return (not dark) if dark_terminal else dark

    lines = []
    for row in range(0, total, 2):
        line = []
        for col in range(total):
            top = drawn(row, col)
            bottom = drawn(row + 1, col) if row + 1 < total else False
            line.append({(True, True): "█", (True, False): "▀", (False, True): "▄", (False, False): " "}[(top, bottom)])
        lines.append("".join(line))
    return "\n".join(lines)


def _safe_filename(name):
    """
    Check a file name for a saved QR image: letters, digits, "-" and "_" only
    (no folders, no extension).

    Inputs:
        name (str): The wanted name.

    Returns:
        str: The name.

    Raises:
        ToolboxError: If the name is unsafe.
    """
    if not isinstance(name, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,60}", name):
        raise ToolboxError("'filename' may only use letters, digits, '-' and '_' (max 60, no extension).")
    return name


def password_qr_code(text=None, wifi_ssid=None, wifi_security="WPA", wifi_hidden=False, error_correction="M",
                     dark_terminal=True, save=False, formats=("png", "svg"), filename=None, scale=10,
                     folder=None):
    """
    Make a QR code for a password (or any short text), or a Wi-Fi QR code
    that a phone scans to join a network.

    The QR code is always returned as text art for the terminal. Image files
    are written ONLY when save=True, into the Output_Files folder (or
    `folder`), and the result then includes a security warning: anyone who
    sees or copies the image has the password.

    Inputs:
        text (str | None):       The password/text to encode (1 to 1000 characters). For
                                 a Wi-Fi code this is the network password.
        wifi_ssid (str | None):  Network name. Giving it makes a Wi-Fi QR code
                                 ("WIFI:T:WPA;S:<name>;P:<password>;;").
        wifi_security (str):     "WPA" (also WPA2/WPA3), "WEP" or "nopass". Default "WPA".
        wifi_hidden (bool):      True if the network is hidden. Default False.
        error_correction (str):  "L" (7%), "M" (15%, default), "Q" (25%) or "H" (30%):
                                 how much damage the printed code survives.
        dark_terminal (bool):    True (default) if the terminal has a dark background.
        save (bool):             True to also save image files. Default False.
        formats (list[str]):     File types to save: "png" and/or "svg". Default both.
        filename (str | None):   File name without extension (default "password_qr_<time>").
        scale (int):             Pixels per module in the PNG (2 to 40). Default 10.
        folder (str | Path | None): Where to save (default: <project>/Output_Files).

    Returns:
        dict: {"content_type": "text" | "wifi", "qr_version": int, "error_correction": str,
               "modules": int (size in modules), "terminal": str (text art),
               "files": list[str] (saved paths, empty unless save=True),
               "warning": str (only when files were saved)}

    Raises:
        ToolboxError: If inputs are invalid, the text is too long for a QR code,
                      segno is not installed, or the files cannot be written.
    """
    try:
        import segno
    except ImportError:
        raise ToolboxError("QR codes need the segno package. Install it with: pip install segno")
    if not isinstance(text, str) or not text:
        raise ToolboxError("'text' must be the password (non-empty text) to put in the QR code.")
    if len(text) > MAX_QR_TEXT:
        raise ToolboxError(f"'text' is limited to {MAX_QR_TEXT} characters for a QR code.")
    level = str(error_correction).upper()
    if level not in ("L", "M", "Q", "H"):
        raise ToolboxError("'error_correction' must be 'L', 'M', 'Q' or 'H'.")
    _check_flag(save, "save")
    _check_flag(dark_terminal, "dark_terminal")
    _check_flag(wifi_hidden, "wifi_hidden")

    if wifi_ssid is not None:
        if not isinstance(wifi_ssid, str) or not wifi_ssid or len(wifi_ssid) > 32:
            raise ToolboxError("'wifi_ssid' must be the network name (1 to 32 characters).")
        security = str(wifi_security).strip().upper()
        security = {"WPA2": "WPA", "WPA3": "WPA", "NONE": "nopass", "NOPASS": "nopass", "OPEN": "nopass"}.get(security, security)
        if security not in ("WPA", "WEP", "nopass"):
            raise ToolboxError("'wifi_security' must be 'WPA' (WPA/WPA2/WPA3), 'WEP' or 'nopass'.")
        content = f"WIFI:T:{security};S:{_wifi_escape(wifi_ssid)};"
        if security != "nopass":
            content += f"P:{_wifi_escape(text)};"
        if wifi_hidden:
            content += "H:true;"
        content += ";"
        kind = "wifi"
    else:
        content = text
        kind = "text"

    try:
        qr = segno.make(content, error=level.lower(), boost_error=False, micro=False)
    except Exception as error:   # segno raises its own DataOverflowError etc.
        raise ToolboxError(f"Could not make the QR code: {error}")
    matrix = [[1 if module else 0 for module in row] for row in qr.matrix]
    result = {"content_type": kind, "qr_version": qr.version, "error_correction": level,
              "modules": len(matrix), "terminal": _qr_text_art(matrix, 2, dark_terminal), "files": []}

    if save:
        _check_whole_number(scale, "scale", 2, 40)
        if isinstance(formats, str):
            formats = [formats]
        wanted = [str(f).lower().lstrip(".") for f in formats]
        if not wanted or any(f not in ("png", "svg") for f in wanted):
            raise ToolboxError("'formats' must contain 'png' and/or 'svg'.")
        base = _safe_filename(filename) if filename is not None else \
            f"{'wifi' if kind == 'wifi' else 'password'}_qr_{datetime.now():%Y%m%d_%H%M%S}"
        target = Path(folder) if folder is not None else OUTPUT_FOLDER
        try:
            target.mkdir(parents=True, exist_ok=True)
            for extension in dict.fromkeys(wanted):
                path = target / f"{base}.{extension}"
                number = 2
                while path.exists():                       # never overwrite an earlier file
                    path = target / f"{base}_{number}.{extension}"
                    number += 1
                if extension == "png":
                    qr.save(str(path), scale=scale, border=4)
                else:
                    qr.save(str(path), scale=scale, border=4, title="QR code")
                result["files"].append(str(path))
        except OSError as error:
            raise ToolboxError(f"Could not save the QR image: {error}")
        result["warning"] = ("These image files contain the password. Keep them private and delete them "
                             "when no longer needed.")
    return result


def check_password_strength(password):
    """
    Rate the strength of an existing password and suggest improvements.

    The estimate is based on length and the types of characters used, with
    penalties for very common passwords and heavy repetition. It is a guide,
    not a guarantee: patterns such as names or dates make a password weaker
    than this estimate suggests.

    Inputs:
        password (str): The password to check.

    Returns:
        dict: {
            "length": int                - number of characters,
            "has_uppercase": bool        - contains A-Z,
            "has_lowercase": bool        - contains a-z,
            "has_digits": bool           - contains 0-9,
            "has_symbols": bool          - contains other characters,
            "entropy_bits": float        - estimated randomness in bits,
            "strength": str              - "Very weak" ... "Very strong",
            "estimated_crack_time": str  - average brute-force time,
            "suggestions": list[str]     - tips for making it stronger (empty if none)
        }

    Raises:
        ToolboxError: If password is not text or is empty.
    """
    if not isinstance(password, str):
        raise ToolboxError(f"'password' must be text, got {type(password).__name__}.")
    if not password:
        raise ToolboxError("'password' must not be empty.")

    has_upper = any(c.isupper() for c in password)
    has_lower = any(c.islower() for c in password)
    has_digit = any(c.isdigit() for c in password)
    has_symbol = any(not c.isalnum() for c in password)

    pool = (26 * has_upper) + (26 * has_lower) + (10 * has_digit) + (32 * has_symbol)
    bits = len(password) * math.log2(max(pool, 2))

    suggestions = []
    if password.lower() in COMMON_PASSWORDS:
        bits = 0.0
        suggestions.append("This is one of the most common passwords; never use it.")

    unique_ratio = len(set(password)) / len(password)
    if unique_ratio < 0.5:
        bits *= unique_ratio * 2
        suggestions.append("Avoid repeating the same characters.")

    if len(password) < MIN_LENGTH:
        suggestions.append(f"Use at least {MIN_LENGTH} characters (20 or more is better).")
    if not has_upper:
        suggestions.append("Add uppercase letters.")
    if not has_lower:
        suggestions.append("Add lowercase letters.")
    if not has_digit:
        suggestions.append("Add numbers.")
    if not has_symbol:
        suggestions.append("Add symbols such as ! @ # $ %.")
    if password.isdigit():
        suggestions.insert(0, "It is digits only (a PIN): safe only where guesses are limited, "
                              "never for online accounts.")
    elif password.isalpha():
        suggestions.insert(0, "It is letters only: add digits and symbols, or make it much longer.")

    return {
        "length": len(password),
        "has_uppercase": has_upper,
        "has_lowercase": has_lower,
        "has_digits": has_digit,
        "has_symbols": has_symbol,
        "entropy_bits": round(bits, 1),
        "strength": _entropy_label(bits),
        "estimated_crack_time": _crack_time(bits),
        "suggestions": suggestions,
    }


if __name__ == "__main__":
    # Demo: runs only when this file is executed directly
    print("Password       :", generate_password())
    print("Typeable       :", generate_password(16, exclude_ambiguous=True)["password"])
    for preset in ("numeric", "alpha", "alphanumeric", "hex"):
        print(f"{preset:<15}:", generate_password(16, charset=preset)["password"])
    print("PIN            :", generate_pin(6)["pin"])
    print("Complex        :", generate_complex_passcode(16, group_size=4)["passcode"])
    print("Pattern        :", generate_from_pattern("AAAA-9999-!!")["passcode"])
    print("Passphrase     :", generate_passphrase()["passphrase"])
    print("Check 'qwerty' :", check_password_strength("qwerty")["strength"])
    print("QR code of a demo password (nothing is saved):")
    print(password_qr_code("Demo-Only-Password-1!")["terminal"])
    try:
        generate_password(length=3)
    except ToolboxError as error:
        print("Error example  :", error)
