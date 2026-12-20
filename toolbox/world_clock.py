"""
toolbox/world_clock.py

Tells the current time in the world's major timezones and converts times
between zones. Designed to be called by other scripts.

What this file provides:
    MAJOR_TIMEZONES                     - major cities mapped to official timezone names.
    get_time(zone_or_city)              - current date/time details for one zone or city.
    get_world_times(zones=None)         - current time in every major zone (or a chosen list).
    convert_time(time, from_zone, to_zone, date=None)
                                        - convert a clock time from one zone to another.
    list_timezones(search="")           - search all official timezone names.

Zones can be given as a city from MAJOR_TIMEZONES ("Tokyo", "new york") or as
an official IANA timezone name ("Asia/Tokyo", "America/New_York"). Matching
ignores upper/lower case. Daylight saving time is handled automatically.

Dependencies:
    Uses Python's built-in `zoneinfo`. On Windows the `tzdata` package is also
    required (pip install tzdata), because Windows does not ship the timezone
    database that Python reads.

All functions return JSON-friendly values and raise ToolboxError on invalid
input. Run `python -m toolbox.world_clock` from the project folder to see a demo.
"""

import difflib
from datetime import date as date_type
from datetime import datetime
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError, available_timezones

from .errors import ToolboxError


# Major cities across every continent, mapped to their official timezone names
MAJOR_TIMEZONES = {
    "UTC": "UTC",
    "Los Angeles": "America/Los_Angeles",
    "Chicago": "America/Chicago",
    "New York": "America/New_York",
    "Toronto": "America/Toronto",
    "Mexico City": "America/Mexico_City",
    "Sao Paulo": "America/Sao_Paulo",
    "London": "Europe/London",
    "Paris": "Europe/Paris",
    "Berlin": "Europe/Berlin",
    "Cairo": "Africa/Cairo",
    "Johannesburg": "Africa/Johannesburg",
    "Moscow": "Europe/Moscow",
    "Dubai": "Asia/Dubai",
    "Mumbai": "Asia/Kolkata",
    "Singapore": "Asia/Singapore",
    "Hong Kong": "Asia/Hong_Kong",
    "Beijing": "Asia/Shanghai",
    "Seoul": "Asia/Seoul",
    "Tokyo": "Asia/Tokyo",
    "Sydney": "Australia/Sydney",
    "Auckland": "Pacific/Auckland",
}

# Extra names people commonly use for the same cities
_CITY_ALIASES = {
    "kolkata": "Mumbai",
    "delhi": "Mumbai",
    "new delhi": "Mumbai",
    "india": "Mumbai",
    "shanghai": "Beijing",
    "nyc": "New York",
    "la": "Los Angeles",
    "são paulo": "Sao Paulo",
    "gmt": "UTC",
}


def _all_timezones():
    """
    Return every timezone name the system knows about.

    Inputs:
        None.

    Returns:
        set[str]: Official IANA timezone names, e.g. {"Asia/Tokyo", ...}.

    Raises:
        ToolboxError: If no timezone database is installed (e.g. tzdata is
                      missing on Windows).
    """
    zones = available_timezones()
    if not zones:
        raise ToolboxError("No timezone database found. Install it with: pip install tzdata")
    return zones


def _resolve_zone(zone_or_city):
    """
    Turn a city name or timezone name into a (city label, ZoneInfo) pair.

    Inputs:
        zone_or_city (str): A city from MAJOR_TIMEZONES (e.g. "tokyo"), a known
                            alias (e.g. "Delhi"), or an IANA name (e.g. "Asia/Tokyo").
                            Case is ignored.

    Returns:
        tuple[str | None, str, ZoneInfo]: (city, zone_name, zone)
            city      - matching city label, or None if an IANA name was given
                        that is not in MAJOR_TIMEZONES,
            zone_name - the official timezone name,
            zone      - the ZoneInfo object used for calculations.

    Raises:
        ToolboxError: If the input is not text or no matching timezone exists
                      (with a "Did you mean ...?" suggestion when possible).
    """
    if not isinstance(zone_or_city, str) or not zone_or_city.strip():
        raise ToolboxError(f"Timezone must be a non-empty name, got {zone_or_city!r}.")

    text = zone_or_city.strip()
    key = text.lower()

    # 1. City name or alias
    cities = {city.lower(): city for city in MAJOR_TIMEZONES}
    city = cities.get(key) or _CITY_ALIASES.get(key)
    if city:
        zone_name = MAJOR_TIMEZONES[city]
    else:
        # 2. Official timezone name (case-insensitive)
        official = {name.lower(): name for name in _all_timezones()}
        zone_name = official.get(key)
        if zone_name is None:
            candidates = list(MAJOR_TIMEZONES) + sorted(official.values())
            close = difflib.get_close_matches(text, candidates, n=1, cutoff=0.6)
            hint = f" Did you mean '{close[0]}'?" if close else ""
            raise ToolboxError(f"Unknown timezone '{text}'.{hint}")
        city = next((c for c, z in MAJOR_TIMEZONES.items() if z == zone_name), None)

    try:
        return city, zone_name, ZoneInfo(zone_name)
    except ZoneInfoNotFoundError:
        raise ToolboxError(f"Timezone data for '{zone_name}' is missing. Try: pip install tzdata")


def _describe(moment, city, zone_name):
    """
    Build the standard result dict for a moment in a timezone.

    Inputs:
        moment (datetime): A timezone-aware date and time.
        city (str | None): City label, or None.
        zone_name (str):   Official timezone name.

    Returns:
        dict: {
            "city": str | None    - city label (None if not a major city),
            "timezone": str       - official timezone name, e.g. "Asia/Tokyo",
            "date": str           - "YYYY-MM-DD",
            "time": str           - 24-hour "HH:MM:SS",
            "time_12h": str       - e.g. "06:42 PM",
            "day": str            - weekday name, e.g. "Saturday",
            "utc_offset": str     - e.g. "+09:00",
            "abbreviation": str   - e.g. "JST",
            "is_dst": bool        - True if daylight saving time is in effect
        }
    """
    offset = moment.strftime("%z")  # e.g. "+0900"
    return {
        "city": city,
        "timezone": zone_name,
        "date": moment.strftime("%Y-%m-%d"),
        "time": moment.strftime("%H:%M:%S"),
        "time_12h": moment.strftime("%I:%M %p"),
        "day": moment.strftime("%A"),
        "utc_offset": f"{offset[:3]}:{offset[3:]}",
        "abbreviation": moment.tzname(),
        "is_dst": bool(moment.dst()),
    }


def get_time(zone_or_city):
    """
    Get the current date and time in one timezone or city.

    Inputs:
        zone_or_city (str): A city (e.g. "Tokyo", "new york") or an official
                            timezone name (e.g. "Asia/Tokyo").

    Returns:
        dict: Date and time details - see _describe() for the keys
              (city, timezone, date, time, time_12h, day, utc_offset,
              abbreviation, is_dst).

    Raises:
        ToolboxError: If the timezone or city is unknown.
    """
    city, zone_name, zone = _resolve_zone(zone_or_city)
    return _describe(datetime.now(zone), city, zone_name)


def get_world_times(zones=None):
    """
    Get the current time in every major timezone, or in a chosen list of zones.

    Inputs:
        zones (list[str] | None): Cities or timezone names to include.
                                  None (default) means all of MAJOR_TIMEZONES.

    Returns:
        list[dict]: One dict per zone (same keys as get_time()), sorted from
                    the westernmost (smallest UTC offset) to the easternmost.

    Raises:
        ToolboxError: If zones is not a list, or any zone in it is unknown.
    """
    if zones is None:
        zones = list(MAJOR_TIMEZONES)
    if not isinstance(zones, (list, tuple)) or not zones:
        raise ToolboxError("'zones' must be a non-empty list of city or timezone names.")

    now_utc = datetime.now(ZoneInfo("UTC"))
    results = []
    for item in zones:
        city, zone_name, zone = _resolve_zone(item)
        results.append((now_utc.astimezone(zone), city, zone_name))

    results.sort(key=lambda r: r[0].utcoffset())
    return [_describe(moment, city, zone_name) for moment, city, zone_name in results]


def convert_time(time, from_zone, to_zone, date=None):
    """
    Convert a clock time from one timezone to another.

    Inputs:
        time (str):        Time to convert, "HH:MM" or "HH:MM:SS" (24-hour), e.g. "14:30".
        from_zone (str):   City or timezone the time is in, e.g. "London".
        to_zone (str):     City or timezone to convert to, e.g. "Tokyo".
        date (str | None): Date of that time, "YYYY-MM-DD". Default: today's
                           date in from_zone. The date matters because daylight
                           saving changes offsets during the year.

    Returns:
        dict: {
            "from": dict  - details of the original time (same keys as get_time()),
            "to": dict    - details of the converted time,
            "day_change": str - "same day", "next day" or "previous day"
        }

    Raises:
        ToolboxError: If a zone is unknown or the time/date format is wrong.
    """
    from_city, from_name, from_info = _resolve_zone(from_zone)
    to_city, to_name, to_info = _resolve_zone(to_zone)

    if not isinstance(time, str):
        raise ToolboxError(f"'time' must be text like '14:30', got {time!r}.")
    parsed_time = None
    for fmt in ("%H:%M:%S", "%H:%M"):
        try:
            parsed_time = datetime.strptime(time.strip(), fmt).time()
            break
        except ValueError:
            continue
    if parsed_time is None:
        raise ToolboxError(f"Invalid time '{time}'. Use 24-hour 'HH:MM' or 'HH:MM:SS', e.g. '14:30'.")

    if date is None:
        day = datetime.now(from_info).date()
    else:
        try:
            day = date_type.fromisoformat(str(date).strip())
        except ValueError:
            raise ToolboxError(f"Invalid date '{date}'. Use 'YYYY-MM-DD', e.g. '2026-12-19'.")

    original = datetime.combine(day, parsed_time, tzinfo=from_info)
    converted = original.astimezone(to_info)

    difference = (converted.date() - original.date()).days
    day_change = {0: "same day", 1: "next day", -1: "previous day"}.get(difference, f"{difference:+d} days")

    return {
        "from": _describe(original, from_city, from_name),
        "to": _describe(converted, to_city, to_name),
        "day_change": day_change,
    }


def list_timezones(search=""):
    """
    List official timezone names, optionally filtered by a search term.

    Inputs:
        search (str): Text to look for, ignoring case, e.g. "europe" or "york".
                      Empty (default) returns every timezone.

    Returns:
        list[str]: Matching timezone names in alphabetical order.

    Raises:
        ToolboxError: If search is not text, or no timezone database is installed.
    """
    if not isinstance(search, str):
        raise ToolboxError(f"'search' must be text, got {search!r}.")
    term = search.strip().lower()
    return sorted(name for name in _all_timezones() if term in name.lower())


if __name__ == "__main__":
    # Demo: runs only when this file is executed directly
    for entry in get_world_times():
        print(f"{entry['city']:<13} {entry['date']} {entry['time']}  "
              f"UTC{entry['utc_offset']}  {entry['abbreviation']}")
    print("\nConvert 14:30 London -> Tokyo:", convert_time("14:30", "London", "Tokyo")["to"]["time"])
    print("Search 'calcutta':", list_timezones("calcutta"))
    try:
        get_time("Tokio")
    except ToolboxError as error:
        print("Error example:", error)
