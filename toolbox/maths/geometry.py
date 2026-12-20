"""
toolbox/maths/geometry.py

Geometry and mensuration (primary and middle school):

    Angles        angle_type, angle_pairs, third_angle, polygon_angles
    Shapes        area_2d, perimeter_2d, list_shapes, lines_of_symmetry,
                  quadrilateral_properties
    Solids        volume_3d, surface_area_3d
    Triangles     triangle_type, pythagoras, is_pythagorean_triple, pythagorean_triples
    Circles       circle_properties, circle_parts (arc, sector, chord, segment)

Shape functions take the shape name plus its measurements as keywords, e.g.
area_2d("trapezium", a=6, b=10, height=4). If a shape can be measured in
more than one way (a triangle by base and height, or by its three sides),
any complete set of measurements works. Results include the formula used.

Every public function is registered with @operation. All functions return
JSON-friendly values and raise ToolboxError on bad input.
"""

import math

from ..errors import ToolboxError
from ._core import clean, integer, number, operation, positive, text


PI = math.pi


def _heron(a, b, c):
    """
    Area of a triangle from its three sides (Heron's formula).

    Inputs:
        a, b, c (float): Side lengths.

    Returns:
        float: The area.

    Raises:
        ToolboxError: If the sides cannot form a triangle.
    """
    if a + b <= c or a + c <= b or b + c <= a:
        raise ToolboxError("These sides cannot form a triangle (each side must be shorter than the other two together).")
    s = (a + b + c) / 2
    return math.sqrt(s * (s - a) * (s - b) * (s - c))


def _ellipse_perimeter(a, b):
    """
    Perimeter of an ellipse (Ramanujan's very accurate approximation).

    Inputs:
        a, b (float): Semi-major and semi-minor axes.

    Returns:
        float: The approximate perimeter.
    """
    h = ((a - b) / (a + b)) ** 2
    return PI * (a + b) * (1 + 3 * h / (10 + math.sqrt(4 - 3 * h)))


# shape -> list of (required measurements, function, formula text)
AREA_FORMULAS = {
    "square": [(("side",), lambda d: d["side"] ** 2, "side²")],
    "rectangle": [(("length", "width"), lambda d: d["length"] * d["width"], "length × width")],
    "triangle": [(("base", "height"), lambda d: d["base"] * d["height"] / 2, "½ × base × height"),
                 (("a", "b", "c"), lambda d: _heron(d["a"], d["b"], d["c"]), "Heron: √(s(s−a)(s−b)(s−c))")],
    "equilateral_triangle": [(("side",), lambda d: math.sqrt(3) / 4 * d["side"] ** 2, "(√3/4) × side²")],
    "right_triangle": [(("base", "height"), lambda d: d["base"] * d["height"] / 2, "½ × base × height")],
    "circle": [(("radius",), lambda d: PI * d["radius"] ** 2, "π × r²"),
               (("diameter",), lambda d: PI * (d["diameter"] / 2) ** 2, "π × (d/2)²")],
    "semicircle": [(("radius",), lambda d: PI * d["radius"] ** 2 / 2, "½ × π × r²")],
    "sector": [(("radius", "angle"), lambda d: PI * d["radius"] ** 2 * d["angle"] / 360, "(θ/360) × π × r²")],
    "parallelogram": [(("base", "height"), lambda d: d["base"] * d["height"], "base × height")],
    "rhombus": [(("d1", "d2"), lambda d: d["d1"] * d["d2"] / 2, "½ × d1 × d2"),
                (("side", "height"), lambda d: d["side"] * d["height"], "side × height")],
    "trapezium": [(("a", "b", "height"), lambda d: (d["a"] + d["b"]) * d["height"] / 2, "½ × (a + b) × height")],
    "kite": [(("d1", "d2"), lambda d: d["d1"] * d["d2"] / 2, "½ × d1 × d2")],
    "ellipse": [(("a", "b"), lambda d: PI * d["a"] * d["b"], "π × a × b")],
    "regular_polygon": [(("sides", "side"), lambda d: d["sides"] * d["side"] ** 2 / (4 * math.tan(PI / d["sides"])),
                         "n × s² / (4 × tan(π/n))")],
    "annulus": [(("outer_radius", "inner_radius"), lambda d: PI * (d["outer_radius"] ** 2 - d["inner_radius"] ** 2),
                 "π × (R² − r²)")],
}

PERIMETER_FORMULAS = {
    "square": [(("side",), lambda d: 4 * d["side"], "4 × side")],
    "rectangle": [(("length", "width"), lambda d: 2 * (d["length"] + d["width"]), "2 × (length + width)")],
    "triangle": [(("a", "b", "c"), lambda d: _heron(d["a"], d["b"], d["c"]) and d["a"] + d["b"] + d["c"], "a + b + c")],
    "equilateral_triangle": [(("side",), lambda d: 3 * d["side"], "3 × side")],
    "right_triangle": [(("base", "height"), lambda d: d["base"] + d["height"] + math.hypot(d["base"], d["height"]),
                        "base + height + √(base² + height²)")],
    "circle": [(("radius",), lambda d: 2 * PI * d["radius"], "2 × π × r"),
               (("diameter",), lambda d: PI * d["diameter"], "π × d")],
    "semicircle": [(("radius",), lambda d: PI * d["radius"] + 2 * d["radius"], "π × r + 2r")],
    "sector": [(("radius", "angle"), lambda d: 2 * d["radius"] + 2 * PI * d["radius"] * d["angle"] / 360,
                "2r + (θ/360) × 2πr")],
    "parallelogram": [(("base", "side"), lambda d: 2 * (d["base"] + d["side"]), "2 × (base + side)")],
    "rhombus": [(("side",), lambda d: 4 * d["side"], "4 × side"),
                (("d1", "d2"), lambda d: 2 * math.hypot(d["d1"], d["d2"]), "2 × √(d1² + d2²)")],
    "trapezium": [(("a", "b", "c", "d"), lambda d: d["a"] + d["b"] + d["c"] + d["d"], "a + b + c + d")],
    "kite": [(("a", "b"), lambda d: 2 * (d["a"] + d["b"]), "2 × (a + b)")],
    "ellipse": [(("a", "b"), lambda d: _ellipse_perimeter(d["a"], d["b"]), "Ramanujan's approximation")],
    "regular_polygon": [(("sides", "side"), lambda d: d["sides"] * d["side"], "n × side")],
    "annulus": [(("outer_radius", "inner_radius"), lambda d: 2 * PI * (d["outer_radius"] + d["inner_radius"]),
                 "2π(R + r)")],
}


def _cone(d):
    """
    Cone surface areas.

    Inputs:
        d (dict): {"radius", "height"}.

    Returns:
        tuple[float, float]: (total surface area, curved surface area).
    """
    slant = math.hypot(d["radius"], d["height"])
    return PI * d["radius"] * (slant + d["radius"]), PI * d["radius"] * slant


def _frustum(d):
    """
    Frustum (cut cone) surface areas.

    Inputs:
        d (dict): {"radius1", "radius2", "height"}.

    Returns:
        tuple[float, float]: (total surface area, curved surface area).
    """
    slant = math.hypot(d["height"], d["radius1"] - d["radius2"])
    curved = PI * (d["radius1"] + d["radius2"]) * slant
    return curved + PI * (d["radius1"] ** 2 + d["radius2"] ** 2), curved


def _square_pyramid(d):
    """
    Square pyramid surface areas.

    Inputs:
        d (dict): {"base_side", "height"}.

    Returns:
        tuple[float, float]: (total surface area, lateral surface area).
    """
    slant = math.hypot(d["height"], d["base_side"] / 2)
    lateral = 2 * d["base_side"] * slant
    return lateral + d["base_side"] ** 2, lateral


# solid -> (measurements, volume function, volume formula, surface function -> (total, curved/lateral), surface formula)
SOLIDS = {
    "cube": (("side",), lambda d: d["side"] ** 3, "side³",
             lambda d: (6 * d["side"] ** 2, 4 * d["side"] ** 2), "TSA 6a², LSA 4a²"),
    "cuboid": (("length", "width", "height"), lambda d: d["length"] * d["width"] * d["height"], "l × w × h",
               lambda d: (2 * (d["length"] * d["width"] + d["width"] * d["height"] + d["height"] * d["length"]),
                          2 * d["height"] * (d["length"] + d["width"])), "TSA 2(lw + wh + hl), LSA 2h(l + w)"),
    "cylinder": (("radius", "height"), lambda d: PI * d["radius"] ** 2 * d["height"], "π r² h",
                 lambda d: (2 * PI * d["radius"] * (d["radius"] + d["height"]), 2 * PI * d["radius"] * d["height"]),
                 "TSA 2πr(r + h), CSA 2πrh"),
    "hollow_cylinder": (("outer_radius", "inner_radius", "height"),
                        lambda d: PI * (d["outer_radius"] ** 2 - d["inner_radius"] ** 2) * d["height"], "π (R² − r²) h",
                        lambda d: (2 * PI * d["height"] * (d["outer_radius"] + d["inner_radius"])
                                   + 2 * PI * (d["outer_radius"] ** 2 - d["inner_radius"] ** 2),
                                   2 * PI * d["height"] * (d["outer_radius"] + d["inner_radius"])),
                        "TSA 2πh(R + r) + 2π(R² − r²), CSA 2πh(R + r)"),
    "cone": (("radius", "height"), lambda d: PI * d["radius"] ** 2 * d["height"] / 3, "⅓ π r² h",
             _cone, "TSA πr(l + r), CSA πrl, l = √(r² + h²)"),
    "sphere": (("radius",), lambda d: 4 / 3 * PI * d["radius"] ** 3, "⁴⁄₃ π r³",
               lambda d: (4 * PI * d["radius"] ** 2, 4 * PI * d["radius"] ** 2), "4πr²"),
    "hemisphere": (("radius",), lambda d: 2 / 3 * PI * d["radius"] ** 3, "⅔ π r³",
                   lambda d: (3 * PI * d["radius"] ** 2, 2 * PI * d["radius"] ** 2), "TSA 3πr², CSA 2πr²"),
    "frustum": (("radius1", "radius2", "height"),
                lambda d: PI * d["height"] * (d["radius1"] ** 2 + d["radius1"] * d["radius2"] + d["radius2"] ** 2) / 3,
                "⅓ π h (R² + Rr + r²)", _frustum, "CSA π(R + r)l, TSA CSA + πR² + πr²"),
    "prism": (("base_area", "height", "base_perimeter"), lambda d: d["base_area"] * d["height"], "base area × height",
              lambda d: (2 * d["base_area"] + d["base_perimeter"] * d["height"], d["base_perimeter"] * d["height"]),
              "TSA 2B + Ph, LSA Ph"),
    "square_pyramid": (("base_side", "height"), lambda d: d["base_side"] ** 2 * d["height"] / 3, "⅓ a² h",
                       _square_pyramid, "LSA 2a·l, TSA LSA + a², l = √(h² + (a/2)²)"),
}

# Measurements that may be zero
_ZERO_ALLOWED = {"inner_radius", "radius2"}


def _measure(table, shape, dims, what):
    """
    Pick the formula matching the measurements given and calculate it.

    Inputs:
        table (dict): AREA_FORMULAS or PERIMETER_FORMULAS.
        shape (str):  Shape name.
        dims (dict):  Measurements given by the caller.
        what (str):   "area" or "perimeter" (for messages and the result key).

    Returns:
        dict: {"shape", what: value, "formula", "inputs"}

    Raises:
        ToolboxError: If the shape is unknown or no complete set of
                      measurements was given.
    """
    key = text(shape, "shape").lower().replace(" ", "_")
    if key not in table:
        raise ToolboxError(f"Unknown shape '{shape}'. Choose from: {', '.join(sorted(table))}.")
    for name, value in dims.items():
        positive(value, name, allow_zero=name in _ZERO_ALLOWED)
    for required, func, formula in table[key]:
        if all(r in dims for r in required):
            if key == "regular_polygon":
                integer(dims["sides"], "sides", 3, 1000)
            if key == "annulus" and dims["inner_radius"] >= dims["outer_radius"]:
                raise ToolboxError("'inner_radius' must be smaller than 'outer_radius'.")
            used = {r: dims[r] for r in required}
            return {"shape": key, what: clean(func(used), 10), "formula": formula, "inputs": used}
    options = " or ".join("(" + ", ".join(req) + ")" for req, _, _ in table[key])
    raise ToolboxError(f"To find the {what} of a {key}, give {options}.")


@operation("primary", "Shapes: perimeter and area", "area_2d('trapezium', a=6, b=10, height=4)")
def area_2d(shape, **measurements):
    """
    Area of a flat (2D) shape.

    Shapes and measurements:
        square(side), rectangle(length, width), triangle(base, height | a, b, c),
        equilateral_triangle(side), right_triangle(base, height),
        circle(radius | diameter), semicircle(radius), sector(radius, angle in degrees),
        parallelogram(base, height), rhombus(d1, d2 | side, height),
        trapezium(a, b, height), kite(d1, d2), ellipse(a, b),
        regular_polygon(sides, side), annulus(outer_radius, inner_radius)

    Inputs:
        shape (str):           Shape name (spaces or underscores).
        **measurements (float): The measurements, e.g. length=5, width=3.

    Returns:
        dict: {"shape": "trapezium", "area": 32.0, "formula": "½ × (a + b) × height",
               "inputs": {...}}
    """
    return _measure(AREA_FORMULAS, shape, measurements, "area")


@operation("primary", "Shapes: perimeter and area", "perimeter_2d('circle', radius=7)")
def perimeter_2d(shape, **measurements):
    """
    Perimeter (circumference for a circle) of a flat (2D) shape.

    Shapes and measurements:
        square(side), rectangle(length, width), triangle(a, b, c),
        equilateral_triangle(side), right_triangle(base, height),
        circle(radius | diameter), semicircle(radius), sector(radius, angle),
        parallelogram(base, side), rhombus(side | d1, d2), trapezium(a, b, c, d),
        kite(a, b), ellipse(a, b), regular_polygon(sides, side),
        annulus(outer_radius, inner_radius) (both circles)

    Inputs:
        shape (str):            Shape name.
        **measurements (float): The measurements.

    Returns:
        dict: {"shape", "perimeter", "formula", "inputs"}
    """
    return _measure(PERIMETER_FORMULAS, shape, measurements, "perimeter")


@operation("primary", "Shapes: perimeter and area", "list_shapes()")
def list_shapes():
    """
    List every shape and solid the area, perimeter, volume and surface-area
    functions understand, with the measurements each needs.

    Inputs:
        None.

    Returns:
        dict: {"area_2d": {...}, "perimeter_2d": {...}, "solids_3d": {...}}
              each mapping a shape name to its accepted measurement sets.
    """
    def options(table):
        """
        List the measurements each shape needs.

        Inputs:
            table (dict): A formula table (shape -> formulas).

        Returns:
            dict: shape -> list of accepted measurement sets.
        """
        return {name: [list(req) for req, _, _ in entries] for name, entries in table.items()}
    return {"area_2d": options(AREA_FORMULAS), "perimeter_2d": options(PERIMETER_FORMULAS),
            "solids_3d": {name: list(spec[0]) for name, spec in SOLIDS.items()}}


def _solid(shape, dims):
    """
    Look up a solid and check its measurements.

    Inputs:
        shape (str): Solid name.
        dims (dict): Measurements given.

    Returns:
        tuple[str, tuple, dict]: (solid key, its spec from SOLIDS, used measurements)

    Raises:
        ToolboxError: If the solid is unknown or measurements are missing/invalid.
    """
    key = text(shape, "shape").lower().replace(" ", "_")
    if key not in SOLIDS:
        raise ToolboxError(f"Unknown solid '{shape}'. Choose from: {', '.join(sorted(SOLIDS))}.")
    spec = SOLIDS[key]
    missing = [r for r in spec[0] if r not in dims]
    if missing:
        raise ToolboxError(f"A {key} needs: {', '.join(spec[0])} (missing {', '.join(missing)}).")
    used = {r: positive(dims[r], r, allow_zero=r in _ZERO_ALLOWED) for r in spec[0]}
    if key == "hollow_cylinder" and used["inner_radius"] >= used["outer_radius"]:
        raise ToolboxError("'inner_radius' must be smaller than 'outer_radius'.")
    return key, spec, used


@operation("middle", "Mensuration: surface area and volume", "volume_3d('cylinder', radius=7, height=10)")
def volume_3d(shape, **measurements):
    """
    Volume of a solid (3D shape).

    Solids and measurements:
        cube(side), cuboid(length, width, height), cylinder(radius, height),
        hollow_cylinder(outer_radius, inner_radius, height), cone(radius, height),
        sphere(radius), hemisphere(radius), frustum(radius1, radius2, height),
        prism(base_area, height, base_perimeter), square_pyramid(base_side, height)

    Inputs:
        shape (str):            Solid name.
        **measurements (float): The measurements.

    Returns:
        dict: {"shape": "cylinder", "volume": 1539.380400259, "formula": "π r² h", "inputs": {...}}
    """
    key, spec, used = _solid(shape, measurements)
    return {"shape": key, "volume": clean(spec[1](used), 10), "formula": spec[2], "inputs": used}


@operation("middle", "Mensuration: surface area and volume", "surface_area_3d('cone', radius=3, height=4)")
def surface_area_3d(shape, **measurements):
    """
    Total and curved (or lateral) surface area of a solid.

    Solids and measurements: as for volume_3d().

    Inputs:
        shape (str):            Solid name.
        **measurements (float): The measurements.

    Returns:
        dict: {"shape": "cone", "total_surface_area": 75.398223686,
               "curved_or_lateral_area": 47.123889804, "formula": str, "inputs": {...}}
    """
    key, spec, used = _solid(shape, measurements)
    total, curved = spec[3](used)
    return {"shape": key, "total_surface_area": clean(total, 10), "curved_or_lateral_area": clean(curved, 10),
            "formula": spec[4], "inputs": used}


# ---------------------------------------------------------------------------
# Angles
# ---------------------------------------------------------------------------

@operation("primary", "Shapes: angles", "angle_type(135)")
def angle_type(degrees):
    """
    Name the type of an angle.

    Inputs:
        degrees (int | float): The angle in degrees (0 to 360).

    Returns:
        str: "zero", "acute", "right", "obtuse", "straight", "reflex" or "full".
    """
    if not 0 <= number(degrees, "degrees") <= 360:
        raise ToolboxError("'degrees' must be between 0 and 360.")
    if degrees == 0:
        return "zero"
    if degrees < 90:
        return "acute"
    if degrees == 90:
        return "right"
    if degrees < 180:
        return "obtuse"
    if degrees == 180:
        return "straight"
    return "reflex" if degrees < 360 else "full"


@operation("middle", "Lines and angles", "angle_pairs(35)")
def angle_pairs(degrees):
    """
    Complementary (adds to 90°), supplementary (180°) and explementary (360°)
    angles of a given angle.

    Inputs:
        degrees (int | float): The angle in degrees (0 to 360).

    Returns:
        dict: {"complementary": 55 | None, "supplementary": 145 | None, "explementary": 325}
    """
    if not 0 <= number(degrees, "degrees") <= 360:
        raise ToolboxError("'degrees' must be between 0 and 360.")
    return {"complementary": clean(90 - degrees) if degrees <= 90 else None,
            "supplementary": clean(180 - degrees) if degrees <= 180 else None,
            "explementary": clean(360 - degrees)}


@operation("middle", "Triangles", "third_angle(50, 60)")
def third_angle(angle1, angle2):
    """
    The third angle of a triangle (angles add up to 180°).

    Inputs:
        angle1 (int | float): First angle in degrees.
        angle2 (int | float): Second angle in degrees.

    Returns:
        dict: {"third_angle": 70, "triangle_type": "acute"}
    """
    positive(angle1, "angle1")
    positive(angle2, "angle2")
    third = 180 - angle1 - angle2
    if third <= 0:
        raise ToolboxError("Two angles of a triangle must add up to less than 180°.")
    largest = max(angle1, angle2, third)
    kind = "right" if math.isclose(largest, 90) else ("obtuse" if largest > 90 else "acute")
    return {"third_angle": clean(third), "triangle_type": kind}


POLYGON_NAMES = {3: "triangle", 4: "quadrilateral", 5: "pentagon", 6: "hexagon", 7: "heptagon",
                 8: "octagon", 9: "nonagon", 10: "decagon", 11: "hendecagon", 12: "dodecagon"}


@operation("middle", "Lines and angles", "polygon_angles(8)")
def polygon_angles(sides):
    """
    Angle facts for a polygon with n sides.

    Inputs:
        sides (int): Number of sides (3 to 10000).

    Returns:
        dict: {"name": "octagon", "interior_sum": 1080, "each_interior_regular": 135.0,
               "each_exterior_regular": 45.0, "diagonals": 20}
    """
    integer(sides, "sides", 3, 10000)
    return {"name": POLYGON_NAMES.get(sides, f"{sides}-gon"), "interior_sum": (sides - 2) * 180,
            "each_interior_regular": clean((sides - 2) * 180 / sides), "each_exterior_regular": clean(360 / sides),
            "diagonals": sides * (sides - 3) // 2}


_SYMMETRY = {"circle": "infinite", "square": 4, "rectangle": 2, "rhombus": 2, "kite": 1,
             "isosceles_trapezium": 1, "parallelogram": 0, "equilateral_triangle": 3,
             "isosceles_triangle": 1, "scalene_triangle": 0, "semicircle": 1, "ellipse": 2}


@operation("primary", "Shapes: symmetry", "lines_of_symmetry('regular_polygon', sides=6)")
def lines_of_symmetry(shape, sides=None):
    """
    Number of lines of symmetry (and order of rotational symmetry) of a shape.

    Inputs:
        shape (str):       e.g. "square", "rectangle", "kite", "circle",
                           "equilateral_triangle" or "regular_polygon".
        sides (int | None): Number of sides, needed for "regular_polygon".

    Returns:
        dict: {"shape": str, "lines_of_symmetry": int | "infinite",
               "rotational_order": int | "infinite"}
    """
    key = text(shape, "shape").lower().replace(" ", "_")
    rotation = {"square": 4, "rectangle": 2, "rhombus": 2, "parallelogram": 2, "equilateral_triangle": 3,
                "ellipse": 2, "circle": "infinite"}
    if key == "regular_polygon":
        integer(sides, "sides", 3, 10000)
        return {"shape": f"regular {POLYGON_NAMES.get(sides, f'{sides}-gon')}", "lines_of_symmetry": sides,
                "rotational_order": sides}
    if key not in _SYMMETRY:
        raise ToolboxError(f"Unknown shape '{shape}'. Choose from: {', '.join(sorted(_SYMMETRY))}, regular_polygon.")
    return {"shape": key, "lines_of_symmetry": _SYMMETRY[key], "rotational_order": rotation.get(key, 1)}


_QUADRILATERALS = {
    "square": ["4 equal sides", "4 right angles", "diagonals equal, bisect each other at 90°",
               "opposite sides parallel"],
    "rectangle": ["opposite sides equal and parallel", "4 right angles", "diagonals equal and bisect each other"],
    "rhombus": ["4 equal sides", "opposite sides parallel", "opposite angles equal",
                "diagonals bisect each other at 90°"],
    "parallelogram": ["opposite sides equal and parallel", "opposite angles equal",
                      "diagonals bisect each other", "adjacent angles add to 180°"],
    "trapezium": ["exactly one pair of parallel sides (trapezoid in US English)"],
    "kite": ["two pairs of adjacent equal sides", "one pair of opposite angles equal",
             "diagonals meet at 90°", "one diagonal bisects the other"],
}


@operation("middle", "Quadrilaterals", "quadrilateral_properties('rhombus')")
def quadrilateral_properties(name):
    """
    The defining properties of a quadrilateral.

    Inputs:
        name (str): square, rectangle, rhombus, parallelogram, trapezium or kite.

    Returns:
        dict: {"name": str, "properties": list[str], "angle_sum": 360}
    """
    key = text(name, "name").lower().replace("trapezoid", "trapezium")
    if key not in _QUADRILATERALS:
        raise ToolboxError(f"Unknown quadrilateral '{name}'. Choose from: {', '.join(_QUADRILATERALS)}.")
    return {"name": key, "properties": _QUADRILATERALS[key], "angle_sum": 360}


# ---------------------------------------------------------------------------
# Triangles and Pythagoras
# ---------------------------------------------------------------------------

@operation("middle", "Triangles", "triangle_type(5, 5, 8)")
def triangle_type(a, b, c):
    """
    Classify a triangle by its sides and by its largest angle.

    Inputs:
        a, b, c (int | float): The three side lengths.

    Returns:
        dict: {"valid": True, "by_sides": "isosceles", "by_angles": "obtuse",
               "perimeter": 18, "area": 12.0}

    Raises:
        ToolboxError: If the sides cannot form a triangle.
    """
    sides = sorted([positive(a, "a"), positive(b, "b"), positive(c, "c")])
    area = _heron(*sides)
    if sides[0] == sides[2]:
        by_sides = "equilateral"
    elif sides[0] == sides[1] or sides[1] == sides[2]:
        by_sides = "isosceles"
    else:
        by_sides = "scalene"
    lhs, rhs = sides[0] ** 2 + sides[1] ** 2, sides[2] ** 2
    by_angles = "right" if math.isclose(lhs, rhs) else ("acute" if lhs > rhs else "obtuse")
    return {"valid": True, "by_sides": by_sides, "by_angles": by_angles,
            "perimeter": clean(sum(sides)), "area": clean(area, 10)}


@operation("middle", "Pythagoras theorem", "pythagoras(a=6, b=8)")
def pythagoras(a=None, b=None, c=None):
    """
    Pythagoras' theorem a² + b² = c² for a right-angled triangle: find the
    missing side. c is the hypotenuse (the longest side).

    Inputs:
        a (number | None): One shorter side.
        b (number | None): The other shorter side.
        c (number | None): The hypotenuse.
        Exactly one must be None.

    Returns:
        dict: {"missing": "c", "value": 10.0, "working": "c = √(6² + 8²) = √100 = 10"}
    """
    given = {"a": a, "b": b, "c": c}
    missing = [k for k, v in given.items() if v is None]
    if len(missing) != 1:
        raise ToolboxError("Give exactly two of a, b and c (c is the hypotenuse).")
    for key, value in given.items():
        if value is not None:
            positive(value, key)
    if missing[0] == "c":
        square = a ** 2 + b ** 2
        value = math.sqrt(square)
        working = f"c = √({a}² + {b}²) = √{clean(square)} = {clean(value)}"
    else:
        other = b if missing[0] == "a" else a
        if c <= other:
            raise ToolboxError("The hypotenuse c must be longer than the other sides.")
        square = c ** 2 - other ** 2
        value = math.sqrt(square)
        working = f"{missing[0]} = √({c}² − {other}²) = √{clean(square)} = {clean(value)}"
    return {"missing": missing[0], "value": clean(value), "working": working}


@operation("middle", "Pythagoras theorem", "is_pythagorean_triple(5, 12, 13)")
def is_pythagorean_triple(a, b, c):
    """
    Check whether three whole numbers form a Pythagorean triple.

    Inputs:
        a, b, c (int): Three whole numbers (any order).

    Returns:
        dict: {"is_triple": True, "is_primitive": True}
    """
    values = sorted([integer(a, "a", 1), integer(b, "b", 1), integer(c, "c", 1)])
    triple = values[0] ** 2 + values[1] ** 2 == values[2] ** 2
    return {"is_triple": triple, "is_primitive": triple and math.gcd(*values) == 1}


@operation("middle", "Pythagoras theorem", "pythagorean_triples(30)")
def pythagorean_triples(limit, primitive_only=False):
    """
    All Pythagorean triples (a, b, c) with c up to a limit.

    Inputs:
        limit (int):           Largest hypotenuse (5 to 2000).
        primitive_only (bool): True to list only triples with no common factor.

    Returns:
        list[list[int]]: e.g. [[3, 4, 5], [6, 8, 10], [5, 12, 13], ...] sorted by c.
    """
    integer(limit, "limit", 5, 2000)
    triples = set()
    m = 2
    while m * m + 1 <= limit:
        for n in range(1, m):
            if (m - n) % 2 == 1 and math.gcd(m, n) == 1:
                a, b, c = m * m - n * n, 2 * m * n, m * m + n * n
                k = 1
                while k * c <= limit:
                    triples.add(tuple(sorted((k * a, k * b))) + (k * c,))
                    if primitive_only:
                        break
                    k += 1
        m += 1
    return [list(t) for t in sorted(triples, key=lambda t: (t[2], t[0]))]


# ---------------------------------------------------------------------------
# Circles
# ---------------------------------------------------------------------------

@operation("middle", "Circles", "circle_properties(area=154)")
def circle_properties(radius=None, diameter=None, circumference=None, area=None):
    """
    Given any ONE of radius, diameter, circumference or area, find all four.

    Inputs:
        radius, diameter, circumference, area (number | None): Give exactly one.

    Returns:
        dict: {"radius", "diameter", "circumference", "area"}
    """
    given = {"radius": radius, "diameter": diameter, "circumference": circumference, "area": area}
    provided = [k for k, v in given.items() if v is not None]
    if len(provided) != 1:
        raise ToolboxError("Give exactly one of radius, diameter, circumference or area.")
    key = provided[0]
    value = positive(given[key], key)
    r = {"radius": value, "diameter": value / 2, "circumference": value / (2 * PI),
         "area": math.sqrt(value / PI)}[key]
    return {"radius": clean(r, 10), "diameter": clean(2 * r, 10), "circumference": clean(2 * PI * r, 10),
            "area": clean(PI * r * r, 10)}


@operation("middle", "Circles", "circle_parts(radius=10, angle=60)")
def circle_parts(radius, angle):
    """
    Arc length, sector area, chord length and segment area for a central angle.

    Inputs:
        radius (int | float): Circle radius.
        angle (int | float):  Central angle in degrees (0 to 360).

    Returns:
        dict: {"arc_length", "sector_area", "chord_length", "segment_area"}
    """
    positive(radius, "radius")
    if not 0 < number(angle, "angle") <= 360:
        raise ToolboxError("'angle' must be greater than 0 and at most 360 degrees.")
    theta = math.radians(angle)
    return {"arc_length": clean(radius * theta, 10), "sector_area": clean(radius ** 2 * theta / 2, 10),
            "chord_length": clean(2 * radius * math.sin(theta / 2), 10),
            "segment_area": clean(radius ** 2 / 2 * (theta - math.sin(theta)), 10)}
