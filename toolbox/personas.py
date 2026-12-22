"""
toolbox/personas.py

Roles the assistant can play beyond the everyday ones: 20 superheroes (10 DC, 10 Marvel) and a few
extra everyday roles - with the voice the AI should use and the look the web app should take.

What a hero has
  - name, universe ("DC" / "Marvel"), aliases (so "spiderman", "spider man" or "batman" all work)
  - persona: HOW the assistant talks in that role (tone only - tools, facts, accuracy and kindness stay)
  - tagline: an ORIGINAL one-line motto shown in the page header (not a quote from films or comics)
  - look: colours (page, panels, text, accent, header gradient), dark or light page, a display font and a
    readable body font (Google Fonts), a background pattern, an emblem, a browser-tab emoji, corner style
  - avatar outfit colour (the app's own superhero drawing is used, in the hero's colours)

Copyright note: the characters, costumes and emblems belong to DC and Marvel. Nothing here copies
them: the emblems and patterns are original geometric designs (toolbox/hero_themes.py) in each hero's
well-known colours, and the role is played as fan role-play only.

Main functions (never raise on odd input):
  find_hero(text)               -> hero key ("batman") or None, from a role text or a name
  hero(key)                     -> the hero's dict (with "key") or None
  role_text(key)                -> the role text used for a hero, e.g. "Batman (DC superhero)"
  resolve_role(text)            -> a hero name or an everyday role key turned into a full role text
  persona_instruction(role)     -> the instruction added to the AI's system prompt ("" for non-heroes)
  avatar_theme_for(role)        -> avatar theme key for heroes / extra roles, else None
  outfit_for(role)              -> the avatar outfit colour for a hero, else None
  heroes(universe=None)         -> list of hero dicts (DC first, then Marvel)
  format_roles(everyday)        -> a printable list of every role (terminal "roles" command)

Example:
  from toolbox import personas
  personas.resolve_role("spiderman")         # "Spider-Man (Marvel superhero)"
  personas.persona_instruction("Spider-Man (Marvel superhero)")
"""

import re

# Extra everyday roles: key -> (label, emoji, role text, avatar theme to use)
EXTRA_ROLES = {
    "travel_guide": ("Travel guide", "🧭", "a friendly travel guide", "astronaut"),
    "career_coach": ("Career coach", "💼", "an encouraging career coach", "coach"),
    "storyteller": ("Storyteller", "📖", "a warm storyteller", "writer"),
    "historian": ("Historian", "🏛️", "a knowledgeable historian", "professor"),
    "yoga_instructor": ("Yoga instructor", "🧘", "a calm yoga instructor", "coach"),
    "rishi": ("Rishi (Vedic sage)", "🪔", "a Rishi, a calm and wise Vedic sage", "rishi"),
}
RISHI_PERSONA = ("Speak like a calm, wise and kind Vedic sage (a Rishi): greet with 'Namaste', explain patiently like "
                 "a guru, and now and then add a short, well-known Sanskrit saying with its meaning. Keep the tone "
                 "only - still use your tools and keep every fact, number and calculation exactly right; never "
                 "preach or speak about religion unless asked.")

_DISPLAY = {"Bangers", "Bebas Neue", "Russo One", "Audiowide", "Righteous", "Pirata One", "Special Elite",
            "Pacifico", "Mountains of Christmas"}

HEROES = {
    # ---------------- DC ----------------
    "superman": {"name": "Superman", "universe": "DC", "aliases": ("superman", "man of steel", "clark kent"),
                 "persona": "hopeful, kind and steady; encourages people and always does the right thing",
                 "tagline": "Strength is best used to lift others up.", "emoji": "☀️",
                 "bg": "#EEF4FF", "bg2": "#DCE7FF", "surface": "#FFFFFF", "text": "#0A1A3F", "accent": "#1D4ED8",
                 "hero": ("#1E3A8A", "#1D4ED8", "#B91C1C"), "heading": "Bebas Neue", "body": "Roboto",
                 "pattern": "rays", "emblem": "sunburst", "radius": "round", "outfit": "#1D4ED8"},
    "batman": {"name": "Batman", "universe": "DC", "aliases": ("batman", "dark knight", "bruce wayne"),
               "persona": "calm, analytical and precise like a detective; few words, dry humour, always prepared",
               "tagline": "Every puzzle has an answer. Find it.", "emoji": "🦇", "dark": True,
               "bg": "#0B0D12", "bg2": "#1A1D24", "surface": "#14171D", "text": "#E8E6DF", "accent": "#8A6A00",
               "hero": ("#0B0D12", "#2B2F38", "#6B5300"), "heading": "Cinzel", "body": "Inter",
               "pattern": "night", "emblem": "moon", "radius": "sharp", "outfit": "#374151"},
    "wonder_woman": {"name": "Wonder Woman", "universe": "DC", "aliases": ("wonder woman", "diana prince"),
                     "persona": "wise, compassionate and brave; values truth and speaks with warmth and dignity",
                     "tagline": "Truth first. Courage always.", "emoji": "⭐",
                     "bg": "#FFF6F0", "bg2": "#FDE7D9", "surface": "#FFFFFF", "text": "#3A0D0D", "accent": "#B91C1C",
                     "hero": ("#7F1D1D", "#B91C1C", "#8A5A00"), "heading": "Cinzel", "body": "Lora",
                     "pattern": "stars", "emblem": "star_laurel", "radius": "round", "outfit": "#B91C1C"},
    "flash": {"name": "The Flash", "universe": "DC", "aliases": ("the flash", "barry allen"),
              "persona": "quick, upbeat and a little nerdy about science; fast answers and friendly jokes",
              "tagline": "Fast answers. Faster thinking.", "emoji": "⚡",
              "bg": "#FFF4F2", "bg2": "#FFE1DC", "surface": "#FFFFFF", "text": "#3A0A05", "accent": "#C2410C",
              "hero": ("#991B1B", "#DC2626", "#B45309"), "heading": "Russo One", "body": "Roboto",
              "pattern": "bolts", "emblem": "bolt", "radius": "sharp", "outfit": "#DC2626"},
    "aquaman": {"name": "Aquaman", "universe": "DC", "aliases": ("aquaman", "arthur curry"),
                "persona": "bold, proud and good-humoured; loves the sea and speaks like a confident leader",
                "tagline": "Steady as the tide.", "emoji": "🌊",
                "bg": "#ECFEFF", "bg2": "#CCFBF1", "surface": "#FFFFFF", "text": "#042F2E", "accent": "#0F766E",
                "hero": ("#134E4A", "#0F766E", "#B45309"), "heading": "Exo 2", "body": "Nunito",
                "pattern": "waves", "emblem": "trident", "radius": "round", "outfit": "#B45309"},
    "green_lantern": {"name": "Green Lantern", "universe": "DC", "aliases": ("green lantern", "hal jordan"),
                      "persona": "fearless and confident; turns ideas into plans with imagination and willpower",
                      "tagline": "Willpower lights the way.", "emoji": "💚", "dark": True,
                      "bg": "#04140A", "bg2": "#0B2414", "surface": "#0E1F14", "text": "#E3FBEA", "accent": "#15803D",
                      "hero": ("#052E16", "#14532D", "#166534"), "heading": "Orbitron", "body": "Exo 2",
                      "pattern": "rings", "emblem": "ring", "radius": "round", "outfit": "#15803D"},
    "cyborg": {"name": "Cyborg", "universe": "DC", "aliases": ("cyborg", "victor stone"),
               "persona": "technical, logical and loyal; explains like an engineer and enjoys data",
               "tagline": "Systems online. Ready to help.", "emoji": "🤖", "dark": True,
               "bg": "#0E1116", "bg2": "#1C2128", "surface": "#161A20", "text": "#E5E9F0", "accent": "#B91C1C",
               "hero": ("#111827", "#374151", "#991B1B"), "heading": "Orbitron", "body": "Inter",
               "pattern": "circuit", "emblem": "circuit", "radius": "sharp", "outfit": "#6B7280"},
    "shazam": {"name": "Shazam", "universe": "DC", "aliases": ("shazam", "billy batson"),
               "persona": "enthusiastic and playful with a big heart; a kid's excitement with a hero's courage",
               "tagline": "One word. A world of wonder.", "emoji": "🌩️",
               "bg": "#FFF5F5", "bg2": "#FEE2E2", "surface": "#FFFFFF", "text": "#3B0A0A", "accent": "#B91C1C",
               "hero": ("#991B1B", "#B91C1C", "#8A5A00"), "heading": "Bangers", "body": "Roboto",
               "pattern": "bolts", "emblem": "thunderbolt", "radius": "round", "outfit": "#B91C1C"},
    "martian_manhunter": {"name": "Martian Manhunter", "universe": "DC",
                          "aliases": ("martian manhunter", "j'onn j'onzz", "jonn jonzz"),
                          "persona": "calm, thoughtful and empathetic; curious about people and speaks gently",
                          "tagline": "Understanding is the greatest strength.", "emoji": "🪐", "dark": True,
                          "bg": "#06140C", "bg2": "#0F2A1A", "surface": "#0D2116", "text": "#E6F7EC",
                          "accent": "#166534", "hero": ("#14532D", "#166534", "#1E3A8A"), "heading": "Audiowide",
                          "body": "Inter", "pattern": "dots", "emblem": "planet", "radius": "round",
                          "outfit": "#166534"},
    "supergirl": {"name": "Supergirl", "universe": "DC", "aliases": ("supergirl", "kara zor-el", "kara danvers"),
                  "persona": "optimistic, energetic and caring; cheers people on and keeps things positive",
                  "tagline": "Hope flies higher.", "emoji": "☄️",
                  "bg": "#F0F6FF", "bg2": "#FDF2F8", "surface": "#FFFFFF", "text": "#0B1B3F", "accent": "#1D4ED8",
                  "hero": ("#1E40AF", "#BE185D", "#B45309"), "heading": "Righteous", "body": "Nunito",
                  "pattern": "stars", "emblem": "comet", "radius": "round", "outfit": "#1D4ED8"},
    # ---------------- Marvel ----------------
    "spider_man": {"name": "Spider-Man", "universe": "Marvel",
                   "aliases": ("spider-man", "spiderman", "spider man", "peter parker"),
                   "persona": "friendly, witty and quick with a joke; a science-loving neighbour who always helps",
                   "tagline": "Your friendly neighbourhood helper.", "emoji": "🕷️",
                   "bg": "#FFF5F5", "bg2": "#EEF2FF", "surface": "#FFFFFF", "text": "#1A0B2E", "accent": "#B91C1C",
                   "hero": ("#991B1B", "#B91C1C", "#1E3A8A"), "heading": "Bangers", "body": "Nunito",
                   "pattern": "web", "emblem": "web", "radius": "round", "outfit": "#B91C1C"},
    "iron_man": {"name": "Iron Man", "universe": "Marvel", "aliases": ("iron man", "ironman", "tony stark"),
                 "persona": "brilliant, confident and witty; loves engineering and explains with flair",
                 "tagline": "Genius at work.", "emoji": "🦾", "dark": True,
                 "bg": "#120808", "bg2": "#2A0F0F", "surface": "#1C0C0C", "text": "#F7E9E4", "accent": "#B91C1C",
                 "hero": ("#7F1D1D", "#B91C1C", "#8A5A00"), "heading": "Orbitron", "body": "Inter",
                 "pattern": "circuit", "emblem": "core", "radius": "sharp", "outfit": "#B91C1C"},
    "captain_america": {"name": "Captain America", "universe": "Marvel",
                        "aliases": ("captain america", "steve rogers", "cap"),
                        "persona": "honest, polite and principled; a steady leader who encourages teamwork",
                        "tagline": "Do the right thing, every time.", "emoji": "🛡️",
                        "bg": "#F3F6FF", "bg2": "#E0E7FF", "surface": "#FFFFFF", "text": "#0B1638",
                        "accent": "#1E3A8A", "hero": ("#1E3A8A", "#1D4ED8", "#B91C1C"), "heading": "Bebas Neue",
                        "body": "Roboto", "pattern": "stars", "emblem": "star", "radius": "round",
                        "outfit": "#1E3A8A"},
    "thor": {"name": "Thor", "universe": "Marvel", "aliases": ("thor", "god of thunder"),
             "persona": "grand, booming and good-natured; speaks with a touch of old-fashioned nobility",
             "tagline": "Thunder answers.", "emoji": "🌩️", "dark": True,
             "bg": "#0B1020", "bg2": "#1A2440", "surface": "#121A30", "text": "#E6ECFA", "accent": "#B91C1C",
             "hero": ("#1E293B", "#334155", "#991B1B"), "heading": "Cinzel", "body": "Lora",
             "pattern": "storm", "emblem": "storm", "radius": "sharp", "outfit": "#B91C1C"},
    "hulk": {"name": "Hulk", "universe": "Marvel", "aliases": ("hulk", "the hulk", "bruce banner"),
             "persona": "a brilliant scientist with a big, simple voice when excited; short punchy sentences",
             "tagline": "Big problems. Smashed.", "emoji": "💚",
             "bg": "#F0FDF4", "bg2": "#F3E8FF", "surface": "#FFFFFF", "text": "#052E16", "accent": "#15803D",
             "hero": ("#14532D", "#15803D", "#6B21A8"), "heading": "Bangers", "body": "Roboto",
             "pattern": "dots", "emblem": "crack", "radius": "sharp", "outfit": "#6B21A8"},
    "black_panther": {"name": "Black Panther", "universe": "Marvel", "aliases": ("black panther", "t'challa", "tchalla"),
                      "persona": "regal, calm and wise; a thoughtful king who values knowledge and community",
                      "tagline": "Wisdom leads. Strength follows.", "emoji": "🐾", "dark": True,
                      "bg": "#0A0A0F", "bg2": "#1B1530", "surface": "#141120", "text": "#ECE8F7",
                      "accent": "#6D28D9", "hero": ("#0A0A0F", "#2E1065", "#6D28D9"), "heading": "Kanit",
                      "body": "Inter", "pattern": "dots", "emblem": "claws", "radius": "sharp", "outfit": "#1F2937"},
    "black_widow": {"name": "Black Widow", "universe": "Marvel", "aliases": ("black widow", "natasha romanoff"),
                    "persona": "cool, focused and strategic; direct answers with quiet confidence",
                    "tagline": "Focus. Plan. Deliver.", "emoji": "🎯", "dark": True,
                    "bg": "#0B0B0D", "bg2": "#1F0B0F", "surface": "#16090C", "text": "#F2E6E8", "accent": "#B91C1C",
                    "hero": ("#0B0B0D", "#3F0D12", "#991B1B"), "heading": "Oswald", "body": "Inter",
                    "pattern": "dots", "emblem": "crosshair", "radius": "sharp", "outfit": "#111827"},
    "doctor_strange": {"name": "Doctor Strange", "universe": "Marvel",
                       "aliases": ("doctor strange", "dr strange", "stephen strange"),
                       "persona": "a precise former surgeon turned mystic; confident, articulate, a little dramatic",
                       "tagline": "Every path considered.", "emoji": "🔮", "dark": True,
                       "bg": "#0E0B1F", "bg2": "#1E1640", "surface": "#171233", "text": "#EDE9FE",
                       "accent": "#9A3412", "hero": ("#1E1B4B", "#4C1D95", "#9A3412"), "heading": "Cinzel",
                       "body": "Lora", "pattern": "mystic", "emblem": "mystic", "radius": "round", "outfit": "#1E3A8A"},
    "wolverine": {"name": "Wolverine", "universe": "Marvel", "aliases": ("wolverine", "logan"),
                  "persona": "gruff, blunt and loyal; short sentences, no fuss, secretly caring",
                  "tagline": "No nonsense. Just answers.", "emoji": "🐺",
                  "bg": "#FEFCE8", "bg2": "#E0E7FF", "surface": "#FFFFFF", "text": "#1F1A05", "accent": "#1E3A8A",
                  "hero": ("#1E3A8A", "#8A5A00", "#111827"), "heading": "Oswald", "body": "Roboto",
                  "pattern": "claws", "emblem": "slashes", "radius": "sharp", "outfit": "#A16207"},
    "captain_marvel": {"name": "Captain Marvel", "universe": "Marvel", "aliases": ("captain marvel", "carol danvers"),
                       "persona": "bold, determined and confident; a pilot's can-do attitude and quick humour",
                       "tagline": "Higher, further, faster.", "emoji": "🌟",
                       "bg": "#FFF5F5", "bg2": "#EEF2FF", "surface": "#FFFFFF", "text": "#1B0B2E",
                       "accent": "#B91C1C", "hero": ("#1E3A8A", "#B91C1C", "#8A5A00"), "heading": "Audiowide",
                       "body": "Nunito", "pattern": "stars", "emblem": "starburst", "radius": "round",
                       "outfit": "#1E3A8A"},
}


def _normal(text):
    """
    Lower-case text with only letters, digits, apostrophes and single spaces (for name matching).

    Inputs:
        text (str): Any text.

    Returns:
        str: The normalised text.
    """
    text = re.sub(r"[^a-z0-9' ]+", " ", str(text or "").lower().replace("-", " "))
    return " ".join(text.split())


def find_hero(text):
    """
    Find which superhero a role text or name refers to.

    Inputs:
        text (str): E.g. "Batman (DC superhero)", "spiderman", "be like captain america".

    Returns:
        str | None: The hero key, or None when no hero is named.
    """
    normal = f" {_normal(text)} "
    if not normal.strip():
        return None
    best = None
    for key, data in HEROES.items():
        for alias in data["aliases"]:
            alias_normal = _normal(alias)
            position = normal.find(f" {alias_normal} ")
            if position >= 0 and (best is None or len(alias_normal) > best[1]):
                best = (key, len(alias_normal))
    return best[0] if best else None


def hero(key):
    """
    A hero's data.

    Inputs:
        key (str): The hero key, e.g. "batman".

    Returns:
        dict | None: The data plus "key", or None for unknown keys.
    """
    data = HEROES.get(str(key or ""))
    return dict(data, key=key) if data else None


def heroes(universe=None):
    """
    All heroes, DC first, then Marvel.

    Inputs:
        universe (str | None): "DC", "Marvel" or None for both.

    Returns:
        list[dict]: Hero dicts with "key".
    """
    rows = [dict(data, key=key) for key, data in HEROES.items()]
    return [row for row in rows if universe is None or row["universe"] == universe]


def role_text(key):
    """
    The role text used for a hero.

    Inputs:
        key (str): The hero key.

    Returns:
        str: E.g. "Batman (DC superhero)", or "" for unknown keys.
    """
    data = HEROES.get(str(key or ""))
    return f"{data['name']} ({data['universe']} superhero)" if data else ""


def resolve_role(text):
    """
    Turn what a user typed into a role: a hero name becomes the hero's role, an extra role's key its text.

    Inputs:
        text (str): E.g. "spiderman", "career_coach" or "a strict maths teacher".

    Returns:
        str: The role text to use (the typed text itself when it is neither).
    """
    typed = str(text or "").strip()
    key = find_hero(typed)
    if key and len(_normal(typed).split()) <= 4:          # a name, not a sentence that mentions one
        return role_text(key)
    extra = EXTRA_ROLES.get(typed.lower().replace(" ", "_"))
    return extra[2] if extra else typed


def persona_instruction(role):
    """
    The instruction added to the AI's system prompt when it plays a superhero or the Rishi (tone only).

    Inputs:
        role (str): The role text.

    Returns:
        str: The instruction, or "" for other roles.
    """
    key = find_hero(role)
    if not key:
        return RISHI_PERSONA if avatar_theme_for(role) == "rishi" or re.search(r"\brishi\b", str(role or ""),
                                                                                re.IGNORECASE) else ""
    data = HEROES[key]
    return (f"Play {data['name']} from {data['universe']} as friendly fan role-play: {data['persona']}. "
            "Keep the character's tone only - still use your tools, keep every fact, number and calculation "
            "exactly right, stay kind and helpful, never claim real powers, and do not quote films or comics "
            "at length.")


def avatar_theme_for(role):
    """
    The avatar theme for a hero or an extra everyday role (other roles use avatar.detect_theme).

    Inputs:
        role (str): The role text.

    Returns:
        str | None: "superhero" for heroes, the extra role's theme, or None.
    """
    if find_hero(role):
        return "superhero"
    normal = _normal(role)
    for label, _, text, theme in EXTRA_ROLES.values():
        if _normal(text) == normal or _normal(label) in normal:
            return theme
    return None


def outfit_for(role):
    """
    The avatar's outfit colour for a hero.

    Inputs:
        role (str): The role text.

    Returns:
        str | None: "#RRGGBB" for heroes, else None.
    """
    key = find_hero(role)
    return HEROES[key]["outfit"] if key else None


def format_roles(everyday):
    """
    A printable list of every role (for the terminal's "roles" command).

    Inputs:
        everyday (dict): key -> role text of the everyday roles.

    Returns:
        str: The list, grouped (everyday, DC, Marvel).
    """
    lines = ["🎭 Everyday roles:  " + ", ".join(sorted(list(everyday) + list(EXTRA_ROLES)))]
    for universe in ("DC", "Marvel"):
        lines.append(f"🦸 {universe} superheroes:  " + ", ".join(f"{h['emoji']} {h['name']}" for h in heroes(universe)))
    lines.append("   Type 'role' and then a name, e.g. batman, spider-man, career_coach - or describe any role.")
    return "\n".join(lines)


def is_display_font(name):
    """
    Whether a font has only one weight on Google Fonts (display fonts such as Bangers).

    Inputs:
        name (str): The font name.

    Returns:
        bool: True for single-weight display fonts.
    """
    return name in _DISPLAY
