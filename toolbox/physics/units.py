"""
toolbox/physics/units.py

Units and dimensions - the "Foundations" group of the high-school physics roadmap.

A small, safe unit reader (it never runs code): "kg m/s^2", "km/h", "J/(mol K)", "W m⁻² K⁻¹", "MeV", "μF",
"mmHg", "°C". Every unit becomes a scale factor to SI and a dimension: powers of the seven SI base quantities
mass M, length L, time T, current I, temperature Θ, amount N and luminous intensity J.

Reading rules: "*", "·", "×" or a space multiply; "/" divides; "^", "**" or superscripts (², ⁻¹) give powers;
"m2" and "s-1" mean m² and s⁻¹. Units written after a "/" with only spaces between them all stay in the
denominator, so "J/kg K" is J/(kg·K), as physicists write it. SI prefixes (from quecto q to quetta Q) work on
the SI units and on eV, L, bar, cal, Wh, pc and Da.

Operations:
    convert_quantity(value, from_unit, to_unit)   convert, including °C / °F / K temperatures
    unit_dimensions(unit)                          the dimension, the SI form and the quantity's name
    check_dimensions(equation, quantities)         is every term of an equation the same dimension?
    dimensional_analysis(target, quantities)       Rayleigh's method: the powers that combine given quantities
                                                   into a target dimension, plus any dimensionless groups
                                                   (Buckingham π)
"""

import math
import re
from fractions import Fraction

from ..errors import ToolboxError
from ..maths._core import parse_equation, sympy
from ._base import number, physics_operation, text, tidy

BASE = ("M", "L", "T", "I", "Θ", "N", "J")
BASE_UNITS = ("kg", "m", "s", "A", "K", "mol", "cd")

PREFIXES = {"Q": 1e30, "R": 1e27, "Y": 1e24, "Z": 1e21, "E": 1e18, "P": 1e15, "T": 1e12, "G": 1e9, "M": 1e6,
            "k": 1e3, "h": 1e2, "da": 1e1, "d": 1e-1, "c": 1e-2, "m": 1e-3, "u": 1e-6, "µ": 1e-6, "μ": 1e-6,
            "n": 1e-9, "p": 1e-12, "f": 1e-15, "a": 1e-18, "z": 1e-21, "y": 1e-24, "r": 1e-27, "q": 1e-30}

E = 1.602176634e-19      # J per eV (exact)


def _dims(spec):
    """
    Read a dimension written like "M L2 T-2" into a tuple of seven exponents.

    Inputs:
        spec (str): Base letters with optional integer powers, separated by spaces ("" = dimensionless).

    Returns:
        tuple[Fraction]: Exponents of (M, L, T, I, Θ, N, J).
    """
    powers = [Fraction(0)] * 7
    for part in spec.split():
        match = re.fullmatch(r"([MLTIΘNJ])(-?\d+)?", part)
        powers[BASE.index(match.group(1))] += Fraction(int(match.group(2) or 1))
    return tuple(powers)


# name -> (factor to SI, dimension, takes SI prefixes)
UNITS = {}


def _add(names, factor, spec, prefix=False):
    """
    Add a unit (with any other spellings) to the UNITS table.

    Inputs:
        names (str):   One or more spellings separated by "|".
        factor (float): Size of the unit in SI base units.
        spec (str):    Its dimension, e.g. "M L T-2".
        prefix (bool): True if SI prefixes may be put in front.

    Returns:
        None.
    """
    for name in names.split("|"):
        UNITS[name] = (factor, _dims(spec), prefix)


_add("m|metre|meter|metres|meters", 1, "L", True)
_add("g|gram|grams", 1e-3, "M", True)
_add("s|sec|second|seconds", 1, "T", True)
_add("A|amp|ampere|amperes", 1, "I", True)
_add("K|kelvin", 1, "Θ", True)
_add("mol|mole|moles", 1, "N", True)
_add("cd|candela", 1, "J", True)
_add("Hz|hertz", 1, "T-1", True)
_add("N|newton|newtons", 1, "M L T-2", True)
_add("Pa|pascal", 1, "M L-1 T-2", True)
_add("J|joule|joules", 1, "M L2 T-2", True)
_add("W|watt|watts", 1, "M L2 T-3", True)
_add("C|coulomb|coulombs", 1, "T I", True)
_add("V|volt|volts", 1, "M L2 T-3 I-1", True)
_add("ohm|ohms|Ω", 1, "M L2 T-3 I-2", True)
_add("S|siemens", 1, "M-1 L-2 T3 I2", True)
_add("F|farad|farads", 1, "M-1 L-2 T4 I2", True)
_add("Wb|weber", 1, "M L2 T-2 I-1", True)
_add("T|tesla", 1, "M T-2 I-1", True)
_add("H|henry|henries", 1, "M L2 T-2 I-2", True)
_add("Bq|becquerel", 1, "T-1", True)
_add("Gy|gray", 1, "L2 T-2", True)
_add("Sv|sievert", 1, "L2 T-2", True)
_add("lm|lumen", 1, "J", True)
_add("lx|lux", 1, "J L-2", True)
_add("rad|radian|radians", 1, "", True)
_add("sr|steradian", 1, "", False)
_add("deg|degree|degrees|°", math.pi / 180, "", False)
_add("rev|revolution|revolutions", 2 * math.pi, "", False)
_add("rpm", 2 * math.pi / 60, "T-1", False)
_add("L|l|litre|liter|litres|liters", 1e-3, "L3", True)
_add("eV|electronvolt", E, "M L2 T-2", True)
_add("cal|calorie|calories", 4.184, "M L2 T-2", True)
_add("Wh", 3600, "M L2 T-2", True)
_add("erg", 1e-7, "M L2 T-2", False)
_add("dyn|dyne", 1e-5, "M L T-2", False)
_add("atm|atmosphere", 101325, "M L-1 T-2", False)
_add("bar", 1e5, "M L-1 T-2", True)
_add("mmHg", 133.322387415, "M L-1 T-2", False)
_add("torr|Torr", 101325 / 760, "M L-1 T-2", False)
_add("psi", 6894.757293168, "M L-1 T-2", False)
_add("min|minute|minutes", 60, "T", False)
_add("h|hr|hour|hours", 3600, "T", False)
_add("d|day|days", 86400, "T", False)
_add("yr|year|years|a", 31557600, "T", False)
_add("au|AU", 149597870700, "L", False)
_add("ly|lightyear", 9460730472580800, "L", False)
_add("pc|parsec", 149597870700 * 648000 / math.pi, "L", True)
_add("Å|angstrom", 1e-10, "L", False)
_add("in|inch|inches", 0.0254, "L", False)
_add("ft|foot|feet", 0.3048, "L", False)
_add("yd|yard|yards", 0.9144, "L", False)
_add("mi|mile|miles", 1609.344, "L", False)
_add("nmi", 1852, "L", False)
_add("lb|pound|pounds", 0.45359237, "M", False)
_add("oz|ounce|ounces", 0.028349523125, "M", False)
_add("t|tonne|tonnes", 1000, "M", False)
_add("u|Da|dalton", 1.66053906892e-27, "M", True)
_add("lbf", 4.4482216152605, "M L T-2", False)
_add("kgf", 9.80665, "M L T-2", False)
_add("mph", 0.44704, "L T-1", False)
_add("kph", 1 / 3.6, "L T-1", False)
_add("knot|knots|kn", 1852 / 3600, "L T-1", False)
_add("hp|horsepower", 745.69987158227022, "M L2 T-3", False)
_add("G|gauss", 1e-4, "M T-2 I-1", False)
_add("Ci|curie", 3.7e10, "T-1", False)
_add("gal|gallon", 3.785411784e-3, "L3", False)
_add("c", 299792458, "L T-1", False)                       # speed of light as a unit ("0.8 c")
# temperature scales: inside a compound unit they mean a temperature *difference*
_add("degC|°C|celsius|℃", 1, "Θ", False)
_add("degF|°F|fahrenheit|℉", 5 / 9, "Θ", False)

TEMPERATURE_OFFSETS = {"degC": 273.15, "°C": 273.15, "celsius": 273.15, "℃": 273.15,
                       "degF": 459.67, "°F": 459.67, "fahrenheit": 459.67, "℉": 459.67,
                       "K": 0.0, "kelvin": 0.0}

# dimension -> the quantity's usual name
QUANTITY_NAMES = {
    "": "dimensionless (a pure number, angle or ratio)", "M": "mass", "L": "length", "T": "time",
    "I": "electric current", "Θ": "temperature", "N": "amount of substance", "J": "luminous intensity",
    "L2": "area", "L3": "volume", "L T-1": "speed / velocity", "L T-2": "acceleration", "T-1": "frequency",
    "M L T-2": "force", "M L2 T-2": "energy, work or torque", "M L2 T-3": "power", "M L-1 T-2": "pressure or stress",
    "M L T-1": "momentum or impulse", "M L2 T-1": "angular momentum or action", "M L-3": "density",
    "M L-1 T-1": "dynamic viscosity", "L2 T-1": "kinematic viscosity or diffusion coefficient",
    "M T-2": "surface tension or spring constant", "M L2": "moment of inertia", "T I": "electric charge",
    "M L2 T-3 I-1": "voltage (potential difference) or EMF", "M L2 T-3 I-2": "resistance",
    "M-1 L-2 T4 I2": "capacitance", "M L2 T-2 I-2": "inductance", "M T-2 I-1": "magnetic flux density",
    "M L2 T-2 I-1": "magnetic flux", "M L T-3 I-1": "electric field", "M-1 L-2 T3 I2": "conductance",
    "M L2 T-2 Θ-1": "heat capacity or entropy", "L2 T-2 Θ-1": "specific heat capacity",
    "M L2 T-2 Θ-1 N-1": "molar heat capacity or gas constant", "M L T-3 Θ-1": "thermal conductivity",
    "M T-3": "intensity (power per area)", "M T-3 Θ-1": "heat-transfer coefficient", "L2 T-2": "specific energy or absorbed dose", "L-1": "wavenumber",
"M L3 T-3 I-2": "resistivity", "M-1 L3 T-2": "the gravitational constant G",
    "M L2 T-2 N-1": "molar energy", "N L-3": "concentration", "M N-1": "molar mass",
}

_SUPERSCRIPT = str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹⁻⁺", "0123456789-+")
_TOKEN = re.compile(r"\s*(?:(\*\*|\^|\*|·|×|⋅|/|\(|\))|([-+]?\d+(?:\.\d+)?(?:/\d+)?)|([A-Za-zµμΩÅ°℃℉]+))")


class _Unit:
    """
    A parsed unit: a factor to SI and the powers of the seven base dimensions.

    Inputs:
        factor (float):          Size in SI units.
        dims (tuple[Fraction]):  Exponents of (M, L, T, I, Θ, N, J).

    Returns:
        _Unit: The value object; supports *, / and ** with numbers.
    """

    def __init__(self, factor=1.0, dims=(Fraction(0),) * 7):
        """
        Make a unit.

        Inputs:
            factor (float): Size in SI units (default 1).
            dims (tuple):   Base-dimension exponents (default dimensionless).

        Returns:
            None.
        """
        self.factor = float(factor)
        self.dims = tuple(Fraction(d) for d in dims)

    def __mul__(self, other):
        """
        Multiply two units.

        Inputs:
            other (_Unit): The other unit.

        Returns:
            _Unit: The product.
        """
        return _Unit(self.factor * other.factor, tuple(a + b for a, b in zip(self.dims, other.dims)))

    def __truediv__(self, other):
        """
        Divide two units.

        Inputs:
            other (_Unit): The other unit.

        Returns:
            _Unit: The quotient.
        """
        return _Unit(self.factor / other.factor, tuple(a - b for a, b in zip(self.dims, other.dims)))

    def __pow__(self, power):
        """
        Raise a unit to a power.

        Inputs:
            power (Fraction): The exponent.

        Returns:
            _Unit: The power.
        """
        return _Unit(self.factor ** float(power), tuple(d * power for d in self.dims))


def _lookup_name(name):
    """
    Find one unit name, with or without an SI prefix.

    Inputs:
        name (str): For example "km", "MeV", "μF", "mmHg".

    Returns:
        _Unit: The unit.

    Raises:
        ToolboxError: If the name is not a known unit.
    """
    if name in UNITS:
        factor, dims, _ = UNITS[name]
        return _Unit(factor, dims)
    for size in (2, 1):
        prefix, rest = name[:size], name[size:]
        if prefix in PREFIXES and rest in UNITS and UNITS[rest][2]:
            factor, dims, _ = UNITS[rest]
            return _Unit(PREFIXES[prefix] * factor, dims)
    if name.lower() in UNITS:
        factor, dims, _ = UNITS[name.lower()]
        return _Unit(factor, dims)
    raise ToolboxError(f"Unknown unit '{name}'.")


def parse_unit(unit):
    """
    Read a unit written as text into its SI factor and dimension (never runs code).

    Inputs:
        unit (str): For example "kg m/s^2", "km/h", "J/(mol K)", "W m⁻² K⁻¹", "1" or "" for no unit.

    Returns:
        _Unit: The parsed unit.

    Raises:
        ToolboxError: If the text cannot be read.
    """
    if unit is None:
        return _Unit()
    if not isinstance(unit, str):
        raise ToolboxError(f"A unit must be text, got {unit!r}.")
    source = unit.strip()
    if len(source) > 120:
        raise ToolboxError("That unit is too long (at most 120 characters).")
    if source in ("", "1", "-", "none", "dimensionless"):
        return _Unit()
    cleaned = source.translate(_SUPERSCRIPT)
    cleaned = re.sub(r"(?<=[A-Za-zΩÅ])(?=-?\d)", "^", cleaned)          # "m2" -> "m^2", "s-1" -> "s^-1"
    tokens, position = [], 0
    while position < len(cleaned):
        if cleaned[position:].strip() == "":
            break
        match = _TOKEN.match(cleaned, position)
        if not match or match.end() == position:
            raise ToolboxError(f"Cannot read the unit '{unit}' near '{cleaned[position:position + 10]}'.")
        op, num, name = match.groups()
        tokens.append(("op", op, False) if op else ("num", num, False) if num else ("name", name, False))
        position = match.end()
    parser = _Parser(tokens, unit)
    result = parser.expression()
    if parser.index != len(tokens):
        raise ToolboxError(f"Cannot read the unit '{unit}'.")
    return result


class _Parser:
    """
    Recursive-descent reader for unit text (see the module notes for the rules).

    Inputs:
        tokens (list[tuple]): ("op" | "num" | "name", text, preceded_by_space).
        source (str):         The original text, for error messages.

    Returns:
        _Parser: Call expression() to read the whole unit.
    """

    def __init__(self, tokens, source):
        """
        Start reading.

        Inputs:
            tokens (list[tuple]): The tokens.
            source (str):         The original text.

        Returns:
            None.
        """
        self.tokens, self.source, self.index = tokens, source, 0

    def _peek(self):
        """
        The next token without using it.

        Inputs:
            None.

        Returns:
            tuple | None: The token, or None at the end.
        """
        return self.tokens[self.index] if self.index < len(self.tokens) else None

    def expression(self):
        """
        Read products and quotients; implicit (space) products after "/" stay in the denominator.

        Inputs:
            None.

        Returns:
            _Unit: The value.
        """
        result = self.power()
        dividing = False
        while True:
            token = self._peek()
            if token is None or token[1] == ")":
                return result
            if token[0] == "op" and token[1] in ("*", "·", "×", "⋅"):
                self.index += 1
                dividing = False
                result = result * self.power()
            elif token[0] == "op" and token[1] == "/":
                self.index += 1
                dividing = True
                result = result / self.power()
            elif token[0] in ("name", "num") or token[1] == "(":
                term = self.power()
                result = result / term if dividing else result * term
            else:
                raise ToolboxError(f"Cannot read the unit '{self.source}'.")

    def power(self):
        """
        Read one unit, number or bracket with an optional power.

        Inputs:
            None.

        Returns:
            _Unit: The value.
        """
        base = self.atom()
        token = self._peek()
        if token and token[0] == "op" and token[1] in ("^", "**"):
            self.index += 1
            exponent = self._peek()
            if exponent and exponent[0] == "op" and exponent[1] == "(":
                self.index += 1
                exponent = self._peek()
                self.index += 1
                closing = self._peek()
                if not closing or closing[1] != ")":
                    raise ToolboxError(f"Missing ')' in the unit '{self.source}'.")
                self.index += 1
            else:
                self.index += 1
            if not exponent or exponent[0] != "num":
                raise ToolboxError(f"A power needs a number in the unit '{self.source}'.")
            return base ** Fraction(exponent[1])
        return base

    def atom(self):
        """
        Read a unit name, a plain number or a bracketed group.

        Inputs:
            None.

        Returns:
            _Unit: The value.
        """
        token = self._peek()
        if token is None:
            raise ToolboxError(f"The unit '{self.source}' ends too early.")
        self.index += 1
        kind, value, _ = token
        if kind == "name":
            return _lookup_name(value)
        if kind == "num":
            return _Unit(float(Fraction(value)))
        if value == "(":
            inner = self.expression()
            closing = self._peek()
            if not closing or closing[1] != ")":
                raise ToolboxError(f"Missing ')' in the unit '{self.source}'.")
            self.index += 1
            return inner
        raise ToolboxError(f"Cannot read the unit '{self.source}'.")


def _power_text(power):
    """
    Write an exponent with superscripts, e.g. -2 -> "⁻²", 1/2 -> "^(1/2)".

    Inputs:
        power (Fraction): The exponent.

    Returns:
        str: The superscript text ("" for 1).
    """
    if power == 1:
        return ""
    if power.denominator == 1:
        return str(power.numerator).translate(str.maketrans("0123456789-", "⁰¹²³⁴⁵⁶⁷⁸⁹⁻"))
    return f"^({power})"


def dimension_text(dims):
    """
    Write a dimension, e.g. M L² T⁻².

    Inputs:
        dims (tuple[Fraction]): Exponents of (M, L, T, I, Θ, N, J).

    Returns:
        str: The dimension ("1" if dimensionless).
    """
    parts = [f"{base}{_power_text(p)}" for base, p in zip(BASE, dims) if p]
    return " ".join(parts) or "1"


def si_text(dims):
    """
    Write a dimension in SI base units, e.g. kg m² s⁻².

    Inputs:
        dims (tuple[Fraction]): Exponents of (M, L, T, I, Θ, N, J).

    Returns:
        str: The units ("1" if dimensionless).
    """
    parts = [f"{unit}{_power_text(p)}" for unit, p in zip(BASE_UNITS, dims) if p]
    return " ".join(parts) or "1"


def _spec(dims):
    """
    The QUANTITY_NAMES key of a dimension, e.g. "M L2 T-2".

    Inputs:
        dims (tuple[Fraction]): Exponents.

    Returns:
        str: The key.
    """
    return " ".join(f"{b}{'' if p == 1 else p}" for b, p in zip(BASE, dims) if p)


def quantity_name(dims):
    """
    The usual name of a quantity with this dimension, if it is a common one.

    Inputs:
        dims (tuple[Fraction]): Exponents.

    Returns:
        str | None: For example "energy, work or torque".
    """
    return QUANTITY_NAMES.get(_spec(dims))


@physics_operation("middle", "Measurement", 'convert_quantity(72, "km/h", "m/s")')
def convert_quantity(value, from_unit, to_unit=None):
    """
    Convert a quantity between units of the same dimension, including temperatures (°C, °F, K).

    Inputs:
        value (float):        The amount.
        from_unit (str):      Its unit, e.g. "km/h", "kWh", "MeV", "lbf", "°F", "g/cm^3".
        to_unit (str | None): The unit wanted, e.g. "m/s"; None gives SI base units.

    Returns:
        dict: {"value", "unit", "from", "factor", "dimension", "quantity"}.

    Raises:
        ToolboxError: If a unit is unknown or the two units measure different things.
    """
    amount = number(value, "value")
    source = text(from_unit, "from_unit")
    target = to_unit.strip() if isinstance(to_unit, str) and to_unit.strip() else None
    if source in TEMPERATURE_OFFSETS and target in TEMPERATURE_OFFSETS:
        kelvin = (amount + TEMPERATURE_OFFSETS[source]) * UNITS[source][0]
        if kelvin < 0:
            raise ToolboxError(f"{amount} {source} is below absolute zero.")
        result = kelvin / UNITS[target][0] - TEMPERATURE_OFFSETS[target]
        return tidy({"value": result, "unit": target, "from": f"{amount} {source}", "factor": None,
                     "dimension": "Θ", "quantity": "temperature (a scale with an offset, not just a factor)"})
    unit_from = parse_unit(source)
    if target is None:
        unit_to, target = _Unit(1.0, unit_from.dims), si_text(unit_from.dims)
    else:
        unit_to = parse_unit(target)
    if unit_from.dims != unit_to.dims:
        raise ToolboxError(f"Cannot convert {source} ({dimension_text(unit_from.dims)}) to {target} "
                           f"({dimension_text(unit_to.dims)}): they measure different things.")
    factor = unit_from.factor / unit_to.factor
    return tidy({"value": amount * factor, "unit": target, "from": f"{amount} {source}", "factor": factor,
                 "dimension": dimension_text(unit_from.dims), "quantity": quantity_name(unit_from.dims)})


@physics_operation("high", "Foundations", 'unit_dimensions("J/(mol K)")')
def unit_dimensions(unit):
    """
    The dimension of a unit, its form in SI base units and the quantity it usually measures.

    Inputs:
        unit (str): For example "N", "kWh", "V/m", "J/(mol K)".

    Returns:
        dict: {"unit", "dimension", "si_base_units", "factor_to_si", "quantity"}.
    """
    parsed = parse_unit(text(unit, "unit"))
    return tidy({"unit": unit, "dimension": dimension_text(parsed.dims), "si_base_units": si_text(parsed.dims),
                 "factor_to_si": parsed.factor, "quantity": quantity_name(parsed.dims)})


def _dimension_of(expr, dims_of, sp):
    """
    The dimension of a SymPy expression whose symbols have known dimensions.

    Inputs:
        expr (sympy.Expr):         The expression.
        dims_of (dict):            Symbol -> dimension tuple (symbols not listed are dimensionless).
        sp (module):               SymPy.

    Returns:
        tuple[Fraction]: The dimension.

    Raises:
        ToolboxError: If terms that are added have different dimensions, a function (sin, exp, log) gets an
        argument with a dimension, or a power of a quantity with a dimension is not a number.
    """
    zero = (Fraction(0),) * 7
    if expr.is_Number or expr.is_NumberSymbol:
        return zero
    if expr.is_Symbol:
        return dims_of.get(expr, zero)
    if expr.is_Add:
        terms = [(_dimension_of(term, dims_of, sp), term) for term in expr.args]
        first = terms[0][0]
        for dims, term in terms[1:]:
            if dims != first:
                raise ToolboxError(f"Terms with different dimensions are added: {sp.sstr(terms[0][1])} is "
                                   f"{dimension_text(first)} but {sp.sstr(term)} is {dimension_text(dims)}.")
        return first
    if expr.is_Mul:
        total = zero
        for factor in expr.args:
            total = tuple(a + b for a, b in zip(total, _dimension_of(factor, dims_of, sp)))
        return total
    if expr.is_Pow:
        base, exponent = expr.args
        base_dims = _dimension_of(base, dims_of, sp)
        if base_dims == zero:
            if _dimension_of(exponent, dims_of, sp) != zero:
                raise ToolboxError(f"The power in {sp.sstr(expr)} must be dimensionless.")
            return zero
        if not exponent.is_Rational:
            raise ToolboxError(f"{sp.sstr(expr)}: a quantity with a dimension can only be raised to a number.")
        power = Fraction(int(exponent.p), int(exponent.q))
        return tuple(d * power for d in base_dims)
    if isinstance(expr, sp.Function) or expr.is_Function:
        for argument in expr.args:
            if _dimension_of(argument, dims_of, sp) != zero:
                raise ToolboxError(f"The argument of {expr.func.__name__}() must be dimensionless: "
                                   f"{sp.sstr(argument)} is {dimension_text(_dimension_of(argument, dims_of, sp))}.")
        return zero
    raise ToolboxError(f"Cannot work out the dimension of {sp.sstr(expr)}.")


@physics_operation("high", "Foundations", 'check_dimensions("v**2 = u**2 + 2*a*s", {"v": "m/s", "u": "m/s", '
                                          '"a": "m/s^2", "s": "m"})')
def check_dimensions(equation, quantities):
    """
    Check that an equation is dimensionally consistent (every added term and both sides have one dimension).

    Inputs:
        equation (str):              For example "v**2 = u**2 + 2*a*s" or "T = 2*pi*sqrt(l/g)".
        quantities (dict[str, str]): The unit of each symbol, e.g. {"v": "m/s", "a": "m/s^2"}; symbols not
                                     listed (and numbers, π) are dimensionless.

    Returns:
        dict: {"consistent", "left", "right", "problem"} - left / right give each side's dimension.
    """
    sp = sympy()
    if not isinstance(quantities, dict) or not quantities:
        raise ToolboxError("'quantities' must map each symbol to its unit, e.g. {\"v\": \"m/s\"}.")
    left, right = parse_equation(text(equation, "equation"))
    dims_of = {sp.Symbol(name): parse_unit(unit).dims for name, unit in quantities.items()}
    lookup = {}
    for side in (left, right):
        for symbol in side.free_symbols:
            match = next((dims for known, dims in dims_of.items() if known.name == symbol.name), None)
            if match is not None:
                lookup[symbol] = match
    sides = {}
    try:
        sides["left"] = _dimension_of(left, lookup, sp)
        sides["right"] = _dimension_of(right, lookup, sp)
    except ToolboxError as problem:
        return {"consistent": False, "left": None, "right": None, "problem": str(problem)}
    same = sides["left"] == sides["right"]
    problem = None if same else (f"The left side is {dimension_text(sides['left'])} but the right side is "
                                 f"{dimension_text(sides['right'])}.")
    return {"consistent": same, "left": dimension_text(sides["left"]), "right": dimension_text(sides["right"]),
            "problem": problem}


@physics_operation("high", "Foundations", 'dimensional_analysis("s", {"l": "m", "g": "m/s^2", "m": "kg"})')
def dimensional_analysis(target, quantities):
    """
    Rayleigh's method of dimensions: find powers a, b, c, ... so that q1^a · q2^b · ... has the target
    dimension (e.g. a pendulum's period from its length, g and the mass gives T ∝ √(l/g)). If the powers are not
    fixed, the free combinations are the dimensionless groups of Buckingham's π theorem.

    Inputs:
        target (str):                The target quantity's unit, e.g. "s" for a time.
        quantities (dict[str, str]): The quantities it may depend on, name -> unit, e.g. {"l": "m", "g": "m/s^2"}.

    Returns:
        dict: {"powers": {name: power or expression}, "formula", "dimensionless_groups": [text], "unique"}.

    Raises:
        ToolboxError: If no combination has the target dimension.
    """
    sp = sympy()
    if not isinstance(quantities, dict) or not 1 <= len(quantities) <= 8:
        raise ToolboxError("'quantities' must map 1 to 8 names to their units.")
    goal = parse_unit(text(target, "target")).dims
    names = list(quantities)
    dims = [parse_unit(quantities[name]).dims for name in names]
    powers = sp.symbols(f"p0:{len(names)}")
    equations = [sum(sp.Rational(d[i].numerator, d[i].denominator) * p for d, p in zip(dims, powers))
                 - sp.Rational(goal[i].numerator, goal[i].denominator) for i in range(7)]
    solution = sp.linsolve(equations, powers)
    if not solution:
        raise ToolboxError(f"No product of {', '.join(names)} has the dimension {dimension_text(goal)}.")
    values = list(solution)[0]
    free = sorted(set().union(*(v.free_symbols for v in values)), key=str)
    shown = {name: sp.sstr(value.subs({p: sp.Symbol(f"k{powers.index(p)}") for p in free}))
             for name, value in zip(names, values)}
    particular = [value.subs({p: 0 for p in free}) for value in values]
    formula = " · ".join(f"{name}^({sp.sstr(p)})" if p not in (0, 1) else name
                         for name, p in zip(names, particular) if p != 0) or "1"
    groups = []
    for p in free:
        group = [value.subs({q: (1 if q == p else 0) for q in free}) - base for value, base in zip(values, particular)]
        groups.append(" · ".join(f"{name}^({sp.sstr(g)})" if g != 1 else name
                                 for name, g in zip(names, group) if g != 0))
    return {"powers": shown, "formula": f"target ∝ {formula}" + (" × f(π groups)" if groups else ""),
            "dimensionless_groups": groups, "unique": not free}
