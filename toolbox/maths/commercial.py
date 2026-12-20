"""
toolbox/maths/commercial.py

Commercial and "real-life" arithmetic (middle school):

    Buying and selling  profit_loss, selling_price_for_profit, cost_price_from_selling,
                        discount, successive_discounts, marked_price_for_profit,
                        add_tax, remove_tax
    Interest and loans  simple_interest, compound_interest, effective_annual_rate,
                        depreciation, loan_emi, amortisation_schedule
    Speed and motion    speed_distance_time, average_speed, average_speed_equal_distances,
                        relative_speed, train_crossing_time, boat_and_stream
    Work and time       work_and_time (also pipes and cisterns)

Rates are always given in percent (5 means 5%). Money results are rounded
to 2 decimal places. No currency is assumed - use any currency consistently.

Every public function is registered with @operation. All functions return
JSON-friendly values and raise ToolboxError on bad input.
"""

import math

from ..errors import ToolboxError
from ._core import clean, integer, money, number, number_list, operation, positive


MAX_SCHEDULE_MONTHS = 600   # 50 years


# ---------------------------------------------------------------------------
# Buying and selling
# ---------------------------------------------------------------------------

@operation("middle", "Profit and loss", "profit_loss(cost_price=400, selling_price=460)")
def profit_loss(cost_price, selling_price):
    """
    Profit or loss, and its percentage of the cost price.

    Inputs:
        cost_price (int | float):    What it cost (greater than zero).
        selling_price (int | float): What it sold for.

    Returns:
        dict: {"result": "profit" | "loss" | "no profit no loss",
               "amount": 60.0, "percent": 15.0}
    """
    positive(cost_price, "cost_price")
    positive(selling_price, "selling_price", allow_zero=True)
    difference = selling_price - cost_price
    result = "profit" if difference > 0 else ("loss" if difference < 0 else "no profit no loss")
    return {"result": result, "amount": money(abs(difference)),
            "percent": clean(abs(difference) / cost_price * 100)}


@operation("middle", "Profit and loss", "selling_price_for_profit(400, 15)")
def selling_price_for_profit(cost_price, profit_percent):
    """
    Selling price needed to make a given profit (or loss, if negative) percent.

    Inputs:
        cost_price (int | float):     What it cost.
        profit_percent (int | float): Profit % wanted (negative = loss %).

    Returns:
        float: cost_price × (1 + profit%/100), e.g. 460.0.
    """
    positive(cost_price, "cost_price")
    if number(profit_percent, "profit_percent") < -100:
        raise ToolboxError("A loss cannot be more than 100%.")
    return money(cost_price * (1 + profit_percent / 100))


@operation("middle", "Profit and loss", "cost_price_from_selling(460, 15)")
def cost_price_from_selling(selling_price, profit_percent):
    """
    Original cost price, given the selling price and the profit (or loss) percent.

    Inputs:
        selling_price (int | float):  What it sold for.
        profit_percent (int | float): Profit % made (negative = loss %).

    Returns:
        float: selling_price / (1 + profit%/100), e.g. 400.0.
    """
    positive(selling_price, "selling_price")
    if number(profit_percent, "profit_percent") <= -100:
        raise ToolboxError("'profit_percent' must be greater than -100.")
    return money(selling_price / (1 + profit_percent / 100))


@operation("middle", "Profit and loss", "discount(marked_price=1200, discount_percent=25)")
def discount(marked_price, discount_percent):
    """
    Discount amount and sale price.

    Inputs:
        marked_price (int | float):     Price before the discount.
        discount_percent (int | float): Discount in percent (0 to 100).

    Returns:
        dict: {"discount": 300.0, "sale_price": 900.0}
    """
    positive(marked_price, "marked_price", allow_zero=True)
    if not 0 <= number(discount_percent, "discount_percent") <= 100:
        raise ToolboxError("'discount_percent' must be between 0 and 100.")
    amount = marked_price * discount_percent / 100
    return {"discount": money(amount), "sale_price": money(marked_price - amount)}


@operation("middle", "Profit and loss", "successive_discounts(1000, [20, 10])")
def successive_discounts(price, discounts):
    """
    Apply several discounts one after another, e.g. 20% then 10% (which is
    a single 28% discount, not 30%).

    Inputs:
        price (int | float):              Starting price.
        discounts (list[int | float]):    Discount percents in order.

    Returns:
        dict: {"final_price": 720.0, "equivalent_discount_percent": 28.0, "steps": [...]}
    """
    positive(price, "price", allow_zero=True)
    rates = number_list(discounts, "discounts", maximum=50)
    current = price
    steps = []
    for rate in rates:
        if not 0 <= rate <= 100:
            raise ToolboxError("Each discount must be between 0 and 100.")
        new = current * (1 - rate / 100)
        steps.append(f"{rate}% off {money(current)} → {money(new)}")
        current = new
    equivalent = (1 - current / price) * 100 if price else 0
    return {"final_price": money(current), "equivalent_discount_percent": clean(equivalent), "steps": steps}


@operation("middle", "Profit and loss", "marked_price_for_profit(500, 20, 10)")
def marked_price_for_profit(cost_price, profit_percent, discount_percent):
    """
    Price to mark on an item so that, after a discount, the seller still
    makes the wanted profit.

    Inputs:
        cost_price (int | float):       What it cost.
        profit_percent (int | float):   Profit % wanted.
        discount_percent (int | float): Discount % that will be given (below 100).

    Returns:
        dict: {"marked_price": 666.67, "selling_price": 600.0}
    """
    selling = selling_price_for_profit(cost_price, profit_percent)
    if not 0 <= number(discount_percent, "discount_percent") < 100:
        raise ToolboxError("'discount_percent' must be from 0 up to (not including) 100.")
    return {"marked_price": money(selling / (1 - discount_percent / 100)), "selling_price": selling}


@operation("middle", "Profit and loss", "add_tax(1000, 18)")
def add_tax(amount, tax_percent):
    """
    Add a sales tax such as GST or VAT to a price.

    Inputs:
        amount (int | float):      Price before tax.
        tax_percent (int | float): Tax rate in percent.

    Returns:
        dict: {"tax": 180.0, "total": 1180.0}
    """
    positive(amount, "amount", allow_zero=True)
    positive(tax_percent, "tax_percent", allow_zero=True)
    tax = amount * tax_percent / 100
    return {"tax": money(tax), "total": money(amount + tax)}


@operation("middle", "Profit and loss", "remove_tax(1180, 18)")
def remove_tax(total, tax_percent):
    """
    Split a tax-inclusive price into the price before tax and the tax.

    Inputs:
        total (int | float):       Price including tax.
        tax_percent (int | float): Tax rate in percent.

    Returns:
        dict: {"before_tax": 1000.0, "tax": 180.0}
    """
    positive(total, "total", allow_zero=True)
    positive(tax_percent, "tax_percent", allow_zero=True)
    before = total / (1 + tax_percent / 100)
    return {"before_tax": money(before), "tax": money(total - before)}


# ---------------------------------------------------------------------------
# Interest and loans
# ---------------------------------------------------------------------------

@operation("middle", "Simple and compound interest", "simple_interest(1000, 5, 3)")
def simple_interest(principal, rate, years):
    """
    Simple interest: I = P × R × T / 100.

    Inputs:
        principal (int | float): Amount borrowed or invested.
        rate (int | float):      Interest rate in percent per year.
        years (int | float):     Time in years (use 0.5 for 6 months).

    Returns:
        dict: {"interest": 150.0, "amount": 1150.0}
    """
    positive(principal, "principal", allow_zero=True)
    positive(rate, "rate", allow_zero=True)
    positive(years, "years", allow_zero=True)
    interest = principal * rate * years / 100
    return {"interest": money(interest), "amount": money(principal + interest)}


@operation("middle", "Simple and compound interest", "compound_interest(1000, 5, 3, compounds_per_year=1)")
def compound_interest(principal, rate, years, compounds_per_year=1, continuous=False):
    """
    Compound interest: A = P(1 + r/n)^(n·t), or A = P·e^(r·t) if continuous.

    Inputs:
        principal (int | float):  Amount invested.
        rate (int | float):       Interest rate in percent per year.
        years (int | float):      Time in years.
        compounds_per_year (int): 1 yearly, 2 half-yearly, 4 quarterly,
                                  12 monthly, 365 daily. Default 1.
        continuous (bool):        True for continuous compounding. Default False.

    Returns:
        dict: {"amount": 1157.63, "interest": 157.63, "formula": str}
    """
    positive(principal, "principal", allow_zero=True)
    positive(rate, "rate", allow_zero=True)
    positive(years, "years", allow_zero=True)
    integer(compounds_per_year, "compounds_per_year", 1, 100_000)
    r = rate / 100
    if continuous:
        amount = principal * math.exp(r * years)
        formula = "A = P·e^(r·t)"
    else:
        amount = principal * (1 + r / compounds_per_year) ** (compounds_per_year * years)
        formula = "A = P(1 + r/n)^(n·t)"
    return {"amount": money(amount), "interest": money(amount - principal), "formula": formula}


@operation("middle", "Simple and compound interest", "effective_annual_rate(12, 12)")
def effective_annual_rate(rate, compounds_per_year):
    """
    Effective annual rate: the true yearly growth when interest is
    compounded several times a year, e.g. 12% compounded monthly = 12.68%.

    Inputs:
        rate (int | float):       Nominal rate in percent per year.
        compounds_per_year (int): Compounding periods per year.

    Returns:
        float: Effective annual rate in percent.
    """
    positive(rate, "rate", allow_zero=True)
    integer(compounds_per_year, "compounds_per_year", 1, 100_000)
    return clean(((1 + rate / 100 / compounds_per_year) ** compounds_per_year - 1) * 100, 6)


@operation("middle", "Simple and compound interest", "depreciation(50000, 10, 3)")
def depreciation(value, rate, years, method="reducing"):
    """
    Value of an asset after depreciation.

    Inputs:
        value (int | float): Starting value.
        rate (int | float):  Depreciation rate in percent per year (0 to 100).
        years (int):         Number of years (0 to 100).
        method (str):        "reducing" (percent of the current value each
                             year) or "straight" (percent of the original value
                             each year). Default "reducing".

    Returns:
        dict: {"final_value": 36450.0, "total_depreciation": 13550.0,
               "yearly": [{"year": 1, "value": 45000.0}, ...]}
    """
    positive(value, "value", allow_zero=True)
    if not 0 <= number(rate, "rate") <= 100:
        raise ToolboxError("'rate' must be between 0 and 100.")
    integer(years, "years", 0, 100)
    if method not in ("reducing", "straight"):
        raise ToolboxError("'method' must be 'reducing' or 'straight'.")
    current = value
    yearly = []
    for year in range(1, years + 1):
        current = current * (1 - rate / 100) if method == "reducing" else max(current - value * rate / 100, 0)
        yearly.append({"year": year, "value": money(current)})
    return {"final_value": money(current), "total_depreciation": money(value - current), "yearly": yearly}


@operation("middle", "Simple and compound interest", "loan_emi(500000, 9, 60)")
def loan_emi(principal, annual_rate, months):
    """
    Equal monthly instalment (EMI) for a loan:
    EMI = P·r·(1+r)^n / ((1+r)^n − 1), with r = monthly rate.

    Inputs:
        principal (int | float):   Amount borrowed.
        annual_rate (int | float): Interest rate in percent per year.
        months (int):              Number of monthly payments (1 to 600).

    Returns:
        dict: {"emi": 10379.18, "total_paid": 622750.8, "total_interest": 122750.8}
    """
    positive(principal, "principal")
    positive(annual_rate, "annual_rate", allow_zero=True)
    integer(months, "months", 1, MAX_SCHEDULE_MONTHS)
    r = annual_rate / 12 / 100
    emi = principal / months if r == 0 else principal * r * (1 + r) ** months / ((1 + r) ** months - 1)
    total = emi * months
    return {"emi": money(emi), "total_paid": money(total), "total_interest": money(total - principal)}


@operation("middle", "Simple and compound interest", "amortisation_schedule(100000, 12, 12)")
def amortisation_schedule(principal, annual_rate, months):
    """
    Month-by-month loan repayment table: how much of each EMI pays interest
    and how much reduces the loan.

    Inputs:
        principal (int | float):   Amount borrowed.
        annual_rate (int | float): Interest rate in percent per year.
        months (int):              Number of monthly payments (1 to 600).

    Returns:
        dict: {"emi": float, "rows": [{"month", "payment", "interest",
               "principal", "balance"}, ...], "total_interest": float}
    """
    summary = loan_emi(principal, annual_rate, months)
    r = annual_rate / 12 / 100
    emi = summary["emi"]
    balance = principal
    rows = []
    for month in range(1, months + 1):
        interest = balance * r
        paid_principal = emi - interest
        if month == months:  # last payment clears any rounding difference
            paid_principal = balance
        balance -= paid_principal
        rows.append({"month": month, "payment": money(interest + paid_principal), "interest": money(interest),
                     "principal": money(paid_principal), "balance": money(max(balance, 0))})
    return {"emi": emi, "rows": rows, "total_interest": money(sum(row["interest"] for row in rows))}


# ---------------------------------------------------------------------------
# Speed, distance and time
# ---------------------------------------------------------------------------

@operation("middle", "Speed, distance and time", "speed_distance_time(distance=150, time=2.5)")
def speed_distance_time(speed=None, distance=None, time=None):
    """
    Find the missing one of speed, distance and time (speed = distance / time).
    Use consistent units, e.g. km, hours and km/h.

    Inputs:
        speed (int | float | None):    Speed.
        distance (int | float | None): Distance.
        time (int | float | None):     Time.
        Exactly one must be None.

    Returns:
        dict: {"missing": "speed", "value": 60.0, "formula": "speed = distance ÷ time"}
    """
    given = {"speed": speed, "distance": distance, "time": time}
    missing = [k for k, v in given.items() if v is None]
    if len(missing) != 1:
        raise ToolboxError("Give exactly two of speed, distance and time.")
    for key, value in given.items():
        if value is not None:
            positive(value, key, allow_zero=(key == "distance"))
    if missing[0] == "speed":
        return {"missing": "speed", "value": clean(distance / time), "formula": "speed = distance ÷ time"}
    if missing[0] == "distance":
        return {"missing": "distance", "value": clean(speed * time), "formula": "distance = speed × time"}
    return {"missing": "time", "value": clean(distance / speed), "formula": "time = distance ÷ speed"}


@operation("middle", "Speed, distance and time", "average_speed([[120, 2], [180, 2.5]])")
def average_speed(segments):
    """
    Average speed over several parts of a journey = total distance / total time.

    Inputs:
        segments (list[list[number]]): [[distance, time], ...] for each part.

    Returns:
        dict: {"average_speed": 66.67, "total_distance": 300, "total_time": 4.5}
    """
    if not isinstance(segments, (list, tuple)) or not segments:
        raise ToolboxError("'segments' must be a list of [distance, time] pairs.")
    total_distance = total_time = 0
    for i, pair in enumerate(segments):
        if not isinstance(pair, (list, tuple)) or len(pair) != 2:
            raise ToolboxError(f"segments[{i}] must be [distance, time].")
        total_distance += positive(pair[0], f"segments[{i}] distance", allow_zero=True)
        total_time += positive(pair[1], f"segments[{i}] time")
    return {"average_speed": clean(total_distance / total_time),
            "total_distance": clean(total_distance), "total_time": clean(total_time)}


@operation("middle", "Speed, distance and time", "average_speed_equal_distances([40, 60])")
def average_speed_equal_distances(speeds):
    """
    Average speed when equal distances are covered at different speeds
    (the harmonic mean), e.g. going at 40 and returning at 60 averages 48.

    Inputs:
        speeds (list[int | float]): Speed for each equal-length part.

    Returns:
        float: The average speed.
    """
    values = number_list(speeds, "speeds")
    for i, v in enumerate(values):
        positive(v, f"speeds[{i}]")
    return clean(len(values) / sum(1 / v for v in values))


@operation("middle", "Speed, distance and time", "relative_speed(60, 40, 'opposite')")
def relative_speed(speed1, speed2, direction="opposite"):
    """
    Relative speed of two moving objects.

    Inputs:
        speed1 (int | float): First speed.
        speed2 (int | float): Second speed.
        direction (str):      "opposite" (towards/away from each other: add)
                              or "same" (same direction: subtract). Default "opposite".

    Returns:
        float: The relative speed.
    """
    positive(speed1, "speed1", allow_zero=True)
    positive(speed2, "speed2", allow_zero=True)
    if direction not in ("opposite", "same"):
        raise ToolboxError("'direction' must be 'opposite' or 'same'.")
    return clean(speed1 + speed2 if direction == "opposite" else abs(speed1 - speed2))


@operation("middle", "Speed, distance and time", "train_crossing_time(200, 72, object_length_m=300)")
def train_crossing_time(train_length_m, train_speed_kmh, object_length_m=0,
                        object_speed_kmh=0, direction="same"):
    """
    Time for a train to pass a pole, person, platform, bridge or another train.

    Inputs:
        train_length_m (int | float):   Train length in metres.
        train_speed_kmh (int | float):  Train speed in km/h.
        object_length_m (int | float):  Length of what it passes (0 for a pole
                                        or person; platform/bridge/train length otherwise).
        object_speed_kmh (int | float): Speed of the other object (0 if still).
        direction (str):                "same" or "opposite" direction of travel.

    Returns:
        dict: {"seconds": 25.0, "distance_m": 500, "relative_speed_ms": 20.0}
    """
    positive(train_length_m, "train_length_m")
    positive(object_length_m, "object_length_m", allow_zero=True)
    relative = relative_speed(train_speed_kmh, object_speed_kmh, direction)
    if relative == 0:
        raise ToolboxError("The relative speed is zero, so the train never passes.")
    speed_ms = relative * 1000 / 3600
    distance = train_length_m + object_length_m
    return {"seconds": clean(distance / speed_ms), "distance_m": clean(distance),
            "relative_speed_ms": clean(speed_ms)}


@operation("middle", "Speed, distance and time", "boat_and_stream(boat_speed=10, stream_speed=2)")
def boat_and_stream(boat_speed=None, stream_speed=None, downstream_speed=None, upstream_speed=None):
    """
    Boats and streams. Give EITHER boat_speed and stream_speed (to get the
    downstream and upstream speeds) OR downstream_speed and upstream_speed
    (to get the boat speed in still water and the stream speed).

    Inputs:
        boat_speed (number | None):       Speed in still water.
        stream_speed (number | None):     Speed of the current.
        downstream_speed (number | None): Speed with the current.
        upstream_speed (number | None):   Speed against the current.

    Returns:
        dict: All four speeds.
    """
    if boat_speed is not None and stream_speed is not None:
        positive(boat_speed, "boat_speed")
        positive(stream_speed, "stream_speed", allow_zero=True)
        if stream_speed >= boat_speed:
            raise ToolboxError("The boat cannot go upstream if the stream is as fast as the boat.")
        return {"boat_speed": boat_speed, "stream_speed": stream_speed,
                "downstream_speed": clean(boat_speed + stream_speed),
                "upstream_speed": clean(boat_speed - stream_speed)}
    if downstream_speed is not None and upstream_speed is not None:
        positive(downstream_speed, "downstream_speed")
        positive(upstream_speed, "upstream_speed")
        if upstream_speed > downstream_speed:
            raise ToolboxError("Upstream speed cannot be more than downstream speed.")
        return {"boat_speed": clean((downstream_speed + upstream_speed) / 2),
                "stream_speed": clean((downstream_speed - upstream_speed) / 2),
                "downstream_speed": downstream_speed, "upstream_speed": upstream_speed}
    raise ToolboxError("Give boat_speed and stream_speed, OR downstream_speed and upstream_speed.")


# ---------------------------------------------------------------------------
# Work and time
# ---------------------------------------------------------------------------

@operation("middle", "Work and time", "work_and_time([10, 15])")
def work_and_time(times):
    """
    How long a job takes when several workers (or pipes) work together.
    Give how long each takes ALONE. For pipes, give an emptying pipe a
    NEGATIVE time (e.g. a pipe that empties the tank in 20 hours = -20).

    Inputs:
        times (list[int | float]): Time each worker/pipe takes alone (not zero).

    Returns:
        dict: {"together": 6.0, "combined_rate": 0.1666...,
               "rates": ["1/10 per unit time", ...]}

    Raises:
        ToolboxError: If the job would never be finished (emptying is
                      faster than or equal to filling).
    """
    values = number_list(times, "times", maximum=1000)
    if any(v == 0 for v in values):
        raise ToolboxError("No time can be zero.")
    combined = sum(1 / v for v in values)
    if combined <= 0:
        raise ToolboxError("The job is never finished: the emptying is at least as fast as the filling.")
    return {"together": clean(1 / combined), "combined_rate": clean(combined),
            "rates": [f"{'+' if v > 0 else '-'}1/{abs(v)} per unit time" for v in values]}
