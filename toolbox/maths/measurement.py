"""
toolbox/maths/measurement.py

Measurement (primary and middle school):

    Units      convert_units (length, mass, volume/capacity, area, speed, time,
               digital storage, energy, pressure, temperature), list_units
    Time       add_durations ("2h 45m" + "1h 30m"), time_between ("09:15" -> "17:40"),
               convert_clock_format ("14:30" <-> "2:30 PM")
    Money      make_change, split_bill

Every unit is stored as a factor to one "base" unit per category (e.g.
metres for length), so any two units of the same kind convert with one
multiplication. Temperature is special (offsets), and is handled separately.

Every public function is registered with @operation. All functions return
JSON-friendly values and raise ToolboxError on bad input.
"""

import difflib
import re
from datetime import datetime

from ..errors import ToolboxError
from ._core import clean, integer, money, number, number_list, operation, positive, text


# category -> {unit: factor to the base unit}
UNITS = {
    "length": {  # base: metre
        "nm": 1e-9, "um": 1e-6, "mm": 0.001, "cm": 0.01, "dm": 0.1, "m": 1, "km": 1000,
        "in": 0.0254, "ft": 0.3048, "yd": 0.9144, "mi": 1609.344, "nmi": 1852,
    },
    "mass": {  # base: kilogram
        "mg": 1e-6, "g": 0.001, "kg": 1, "t": 1000, "quintal": 100,
        "oz": 0.028349523125, "lb": 0.45359237, "st": 6.35029318,
    },
    "volume": {  # base: litre
        "ml": 0.001, "cl": 0.01, "dl": 0.1, "l": 1, "kl": 1000, "cm3": 0.001, "m3": 1000,
        "tsp": 0.00492892159375, "tbsp": 0.01478676478125, "fl_oz": 0.0295735295625,
        "cup": 0.2365882365, "pt": 0.473176473, "qt": 0.946352946, "gal": 3.785411784,
        "uk_gal": 4.54609,
    },
    "area": {  # base: square metre
        "mm2": 1e-6, "cm2": 1e-4, "m2": 1, "km2": 1e6, "ha": 1e4, "acre": 4046.8564224,
        "in2": 0.00064516, "ft2": 0.09290304, "yd2": 0.83612736, "mi2": 2589988.110336,
    },
    "speed": {  # base: metre per second
        "m/s": 1, "km/h": 1 / 3.6, "mph": 0.44704, "knot": 1852 / 3600, "ft/s": 0.3048,
    },
    "time": {  # base: second
        "ns": 1e-9, "us": 1e-6, "ms": 0.001, "s": 1, "min": 60, "h": 3600, "day": 86400,
        "week": 604800, "year": 31557600,
    },
    "data": {  # base: byte
        "bit": 0.125, "byte": 1, "kb": 1e3, "mb": 1e6, "gb": 1e9, "tb": 1e12,
        "kib": 1024, "mib": 1024 ** 2, "gib": 1024 ** 3, "tib": 1024 ** 4,
    },
    "energy": {  # base: joule
        "j": 1, "kj": 1000, "cal": 4.184, "kcal": 4184, "wh": 3600, "kwh": 3.6e6, "ev": 1.602176634e-19,
    },
    "pressure": {  # base: pascal
        "pa": 1, "kpa": 1000, "bar": 1e5, "atm": 101325, "psi": 6894.757293168, "mmhg": 133.322387415,
    },
    "temperature": {"c": None, "f": None, "k": None},
}

# Other names people use for the same units
ALIASES = {
    "metre": "m", "meter": "m", "metres": "m", "meters": "m", "kilometre": "km", "kilometer": "km",
    "kilometres": "km", "kilometers": "km", "centimetre": "cm", "centimeter": "cm", "centimetres": "cm",
    "centimeters": "cm", "millimetre": "mm", "millimeter": "mm", "millimetres": "mm", "millimeters": "mm",
    "inch": "in", "inches": "in", "foot": "ft", "feet": "ft", "yard": "yd", "yards": "yd",
    "mile": "mi", "miles": "mi", "nautical_mile": "nmi", "micrometre": "um", "micron": "um", "µm": "um",
    "gram": "g", "grams": "g", "kilogram": "kg", "kilograms": "kg", "kgs": "kg", "milligram": "mg",
    "milligrams": "mg", "tonne": "t", "tonnes": "t", "ton": "t", "ounce": "oz", "ounces": "oz",
    "pound": "lb", "pounds": "lb", "lbs": "lb", "stone": "st",
    "litre": "l", "liter": "l", "litres": "l", "liters": "l", "millilitre": "ml", "milliliter": "ml",
    "millilitres": "ml", "milliliters": "ml", "cc": "cm3", "gallon": "gal", "gallons": "gal",
    "pint": "pt", "pints": "pt", "quart": "qt", "cups": "cup", "teaspoon": "tsp", "tablespoon": "tbsp",
    "hectare": "ha", "hectares": "ha", "acres": "acre", "sq_m": "m2", "sq_ft": "ft2", "sq_km": "km2",
    "kmph": "km/h", "kph": "km/h", "mps": "m/s", "knots": "knot",
    "second": "s", "seconds": "s", "sec": "s", "minute": "min", "minutes": "min", "mins": "min",
    "hour": "h", "hours": "h", "hr": "h", "hrs": "h", "days": "day", "weeks": "week", "years": "year",
    "millisecond": "ms", "milliseconds": "ms",
    "b": "byte", "bytes": "byte", "bits": "bit", "kilobyte": "kb", "megabyte": "mb", "gigabyte": "gb",
    "terabyte": "tb",
    "joule": "j", "joules": "j", "calorie": "cal", "calories": "cal", "kilocalorie": "kcal",
    "pascal": "pa", "atmosphere": "atm",
    "celsius": "c", "°c": "c", "centigrade": "c", "fahrenheit": "f", "°f": "f", "kelvin": "k",
}


def _find_unit(unit):
    """
    Look up a unit name (case-insensitive, aliases allowed).

    Inputs:
        unit (str): e.g. "km", "Kilometres", "°F".

    Returns:
        tuple[str, str]: (category, canonical unit), e.g. ("length", "km").

    Raises:
        ToolboxError: If the unit is unknown (with a suggestion when possible).
    """
    key = text(unit, "unit").lower().replace(" ", "_")
    key = ALIASES.get(key, key)
    for category, units in UNITS.items():
        if key in units:
            return category, key
    known = [u for units in UNITS.values() for u in units] + list(ALIASES)
    close = difflib.get_close_matches(key, known, n=1, cutoff=0.6)
    hint = f" Did you mean '{close[0]}'?" if close else ""
    raise ToolboxError(f"Unknown unit '{unit}'.{hint} See list_units() for all units.")


def _to_kelvin(value, unit):
    """
    Convert a temperature to kelvin.

    Inputs:
        value (float): The temperature.
        unit (str):    "c", "f" or "k".

    Returns:
        float: Temperature in kelvin.
    """
    if unit == "c":
        return value + 273.15
    if unit == "f":
        return (value - 32) * 5 / 9 + 273.15
    return value


def _from_kelvin(value, unit):
    """
    Convert a temperature from kelvin.

    Inputs:
        value (float): Temperature in kelvin.
        unit (str):    "c", "f" or "k".

    Returns:
        float: The temperature in the requested unit.
    """
    if unit == "c":
        return value - 273.15
    if unit == "f":
        return (value - 273.15) * 9 / 5 + 32
    return value


@operation("primary", "Measurement", "convert_units(5, 'km', 'mi')")
def convert_units(value, from_unit, to_unit):
    """
    Convert a measurement from one unit to another of the same kind.

    Supported kinds: length, mass, volume/capacity, area, speed, time,
    digital storage, energy, pressure and temperature (C, F, K). Unit names
    are case-insensitive and many spellings work ("kilometres", "lbs", "°F").

    Inputs:
        value (int | float): The amount.
        from_unit (str):     Unit it is in, e.g. "km".
        to_unit (str):       Unit to convert to, e.g. "mi".

    Returns:
        dict: {"value": 5, "from": "km", "to": "mi", "result": 3.106855961186,
               "category": "length"}

    Raises:
        ToolboxError: If a unit is unknown, the units measure different
                      things, or a temperature is below absolute zero.
    """
    number(value, "value")
    from_category, source = _find_unit(from_unit)
    to_category, target = _find_unit(to_unit)
    if from_category != to_category:
        raise ToolboxError(f"Cannot convert {from_category} ({from_unit}) to {to_category} ({to_unit}).")
    if from_category == "temperature":
        kelvin = _to_kelvin(value, source)
        if kelvin < 0:
            raise ToolboxError("That temperature is below absolute zero.")
        result = _from_kelvin(kelvin, target)
    else:
        result = value * UNITS[from_category][source] / UNITS[from_category][target]
    return {"value": value, "from": source, "to": target, "result": clean(result, 10), "category": from_category}


@operation("primary", "Measurement", "list_units('length')")
def list_units(category=None):
    """
    List the units convert_units() understands.

    Inputs:
        category (str | None): e.g. "length", "mass", "temperature", or None for all.

    Returns:
        dict: {category: [unit, ...]} for the requested category (or all).
    """
    if category is None:
        return {name: sorted(units) for name, units in UNITS.items()}
    key = text(category, "category").lower()
    if key not in UNITS:
        raise ToolboxError(f"Unknown category '{category}'. Choose from: {', '.join(UNITS)}.")
    return {key: sorted(UNITS[key])}


# ---------------------------------------------------------------------------
# Time
# ---------------------------------------------------------------------------

_DURATION_PART = re.compile(r"(\d+(?:\.\d+)?)\s*(d|day|days|h|hr|hrs|hour|hours|m|min|mins|minute|minutes|"
                            r"s|sec|secs|second|seconds)\b", re.IGNORECASE)
_DURATION_UNITS = {"d": 86400, "h": 3600, "m": 60, "s": 1}


def parse_duration(value):
    """
    Read a duration such as "2h 45m", "1:30" (h:mm), "1:30:15", "90 min" or
    a number of minutes.

    Inputs:
        value (str | int | float): The duration. A plain number means minutes.

    Returns:
        float: The duration in seconds.

    Raises:
        ToolboxError: If the duration cannot be read.
    """
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return positive(value, "duration", allow_zero=True) * 60
    raw = text(value, "duration").lower()
    if re.fullmatch(r"\d+:\d{1,2}(:\d{1,2})?", raw):
        pieces = [int(p) for p in raw.split(":")]
        hours, minutes = pieces[0], pieces[1]
        seconds = pieces[2] if len(pieces) == 3 else 0
        return hours * 3600 + minutes * 60 + seconds
    parts = _DURATION_PART.findall(raw)
    leftover = re.sub(r"\band\b|[\s,]", "", _DURATION_PART.sub("", raw))
    if not parts or leftover:
        raise ToolboxError(f"Could not read the duration '{value}'. Try '2h 45m', '1:30' or '90 min'.")
    return sum(float(amount) * _DURATION_UNITS[unit[0].lower()] for amount, unit in parts)


def format_duration(seconds):
    """
    Write a number of seconds as days/hours/minutes/seconds.

    Inputs:
        seconds (float): The duration in seconds.

    Returns:
        str: e.g. "4h 15m" or "1d 2h 0m 30s".
    """
    seconds = round(seconds)
    days, seconds = divmod(seconds, 86400)
    hours, seconds = divmod(seconds, 3600)
    minutes, seconds = divmod(seconds, 60)
    parts = ([f"{days}d"] if days else []) + [f"{hours}h", f"{minutes}m"] + ([f"{seconds}s"] if seconds else [])
    return " ".join(parts)


@operation("primary", "Measurement", "add_durations(['2h 45m', '1h 30m', '50 min'])")
def add_durations(durations):
    """
    Add up durations, e.g. "2h 45m" + "1h 30m" + "50 min" = 5h 5m.

    Inputs:
        durations (list[str | number]): Durations like "2h 45m", "1:30",
                                        "90 min", or numbers of minutes.

    Returns:
        dict: {"total": "5h 5m", "total_minutes": 305.0, "total_hours": 5.083333}
    """
    if not isinstance(durations, (list, tuple)) or not durations:
        raise ToolboxError("'durations' must be a non-empty list, e.g. ['2h 45m', '1h 30m'].")
    total = sum(parse_duration(d) for d in durations)
    return {"total": format_duration(total), "total_minutes": clean(total / 60, 6),
            "total_hours": clean(total / 3600, 6)}


def _parse_clock(value, name):
    """
    Read a clock time in 24-hour ("17:40") or 12-hour ("5:40 PM") form.

    Inputs:
        value (str): The clock time.
        name (str):  Input name for error messages.

    Returns:
        datetime: A datetime on a dummy date holding that time.

    Raises:
        ToolboxError: If the time cannot be read.
    """
    raw = text(value, name).upper().replace(".", "")
    for fmt in ("%H:%M", "%H:%M:%S", "%I:%M %p", "%I:%M%p", "%I %p", "%I%p", "%I:%M:%S %p"):
        try:
            return datetime.strptime(raw, fmt)
        except ValueError:
            continue
    raise ToolboxError(f"Could not read the time '{value}'. Use '17:40' or '5:40 PM'.")


@operation("primary", "Measurement", "time_between('21:30', '06:15')")
def time_between(start, end):
    """
    Time from one clock time to another (passing midnight if needed).

    Inputs:
        start (str): Start time, "09:15" or "9:15 AM".
        end (str):   End time.

    Returns:
        dict: {"duration": "8h 45m", "minutes": 525, "crosses_midnight": bool}
    """
    first, second = _parse_clock(start, "start"), _parse_clock(end, "end")
    seconds = (second - first).total_seconds()
    crosses = seconds < 0
    if crosses:
        seconds += 86400
    return {"duration": format_duration(seconds), "minutes": clean(seconds / 60), "crosses_midnight": crosses}


@operation("primary", "Measurement", "convert_clock_format('14:30')")
def convert_clock_format(time):
    """
    Convert between 24-hour and 12-hour clock times.

    Inputs:
        time (str): "14:30" (gives "2:30 PM") or "2:30 PM" (gives "14:30").

    Returns:
        dict: {"24_hour": "14:30", "12_hour": "2:30 PM"}
    """
    moment = _parse_clock(time, "time")
    twelve = moment.strftime("%I:%M %p").lstrip("0")
    return {"24_hour": moment.strftime("%H:%M"), "12_hour": twelve}


# ---------------------------------------------------------------------------
# Money
# ---------------------------------------------------------------------------

DEFAULT_DENOMINATIONS = [2000, 500, 200, 100, 50, 20, 10, 5, 2, 1]


@operation("primary", "Measurement", "make_change(price=347, paid=500)")
def make_change(price, paid, denominations=None):
    """
    Work out the change and the fewest notes/coins to give it with.

    Inputs:
        price (int | float):  Amount to pay.
        paid (int | float):   Amount handed over (at least the price).
        denominations (list[int | float] | None): Available notes/coins.
                              Default: 2000, 500, 200, 100, 50, 20, 10, 5, 2, 1.

    Returns:
        dict: {"change": 153.0, "breakdown": {"100": 1, "50": 1, "2": 1, "1": 1},
               "left_over": 0.0}  - left_over is any amount the
               denominations cannot make exactly.
    """
    positive(price, "price", allow_zero=True)
    positive(paid, "paid", allow_zero=True)
    if paid < price:
        raise ToolboxError(f"Not enough paid: {money(price - paid)} more is needed.")
    notes = number_list(denominations, "denominations") if denominations is not None else DEFAULT_DENOMINATIONS
    if any(n <= 0 for n in notes):
        raise ToolboxError("Every denomination must be greater than zero.")
    remaining = round((paid - price) * 100)  # work in cents/paise to avoid float errors
    breakdown = {}
    for note in sorted(notes, reverse=True):
        cents = round(note * 100)
        count, remaining = divmod(remaining, cents)
        if count:
            breakdown[str(note)] = count
    return {"change": money(paid - price), "breakdown": breakdown, "left_over": money(remaining / 100)}


@operation("primary", "Measurement", "split_bill(1850, 4, tip_percent=10)")
def split_bill(total, people, tip_percent=0, tax_percent=0):
    """
    Split a bill evenly, with optional tip and tax.

    Inputs:
        total (int | float):       Bill amount before tip and tax.
        people (int):              Number of people (1 to 1000).
        tip_percent (int | float): Tip in percent. Default 0.
        tax_percent (int | float): Tax in percent. Default 0.

    Returns:
        dict: {"grand_total": 2035.0, "per_person": 508.75, "tip": 185.0,
               "tax": 0.0, "rounding_difference": 0.0}
    """
    positive(total, "total", allow_zero=True)
    integer(people, "people", 1, 1000)
    positive(tip_percent, "tip_percent", allow_zero=True)
    positive(tax_percent, "tax_percent", allow_zero=True)
    tax = total * tax_percent / 100
    tip = total * tip_percent / 100
    grand = total + tax + tip
    each = money(grand / people)
    return {"grand_total": money(grand), "per_person": each, "tip": money(tip), "tax": money(tax),
            "rounding_difference": money(each * people - grand)}
