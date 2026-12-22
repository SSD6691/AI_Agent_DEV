"""
toolbox/avatar.py

Draws the assistant's AVATAR: a friendly illustrated character as SVG
(vector graphics), made entirely on this computer - no internet, no image
AI, no cost. The look follows the ROLE the user gives the assistant
("a pirate", "a strict maths teacher", "a chef" ...) and the EXPRESSION
follows what the agent is doing (thinking, reading files, calculating ...).

Designed to be called by other scripts (the Streamlit app): functions
RETURN SVG text / PNG bytes and never print.

What this file provides:
    list_themes()                 - the ~25 role themes: key, label, emoji, keywords.
    detect_theme(role)            - pick the theme for a role text ("a pirate captain" -> "pirate").
    make_avatar(...)              - the SVG of the avatar (theme, expression, skin tone, hair colour,
                                    outfit colour, animated or still, size).
    avatar_png(svg, size)         - a PNG version (for chat bubbles), drawn with resvg-py.
    avatar_data_uri(svg)          - a data: URI to show the SVG in an <img> tag.
    expression_for(kind, name)    - which expression fits an agent event ("tool"/"calculate" -> calculating).

Themes (detected from the role text, earliest keyword wins):
    assistant (robot, the default), teacher, professor, pirate, doctor, nurse, chef, scientist,
    detective, wizard, astronaut, lawyer, artist, musician, coach, programmer, accountant,
    king, queen, ninja, superhero, farmer, writer, santa, student, rishi (a Vedic sage: top-knot,
    long white beard, tilak, rudraksha beads, ochre shawl - an original drawing).

Expressions:
    idle (blinks, gently bobs), thinking (eyes up, animated dots), reading (glasses, a page),
    calculating (a calculator), learning (a glowing light bulb), happy (big smile, sparkles),
    error (puzzled, a question mark).

Safety:
    The role text is ONLY used to choose a theme; it is never written into the SVG,
    so text such as "<script>" cannot be injected. Colours are taken from fixed
    palettes or must be exact "#RRGGBB" values. Animations are plain CSS inside the
    SVG (no JavaScript).

All functions raise ToolboxError with a clear message on invalid input.
Run `python -m toolbox.avatar` from the project folder to write a gallery of all
themes to Output_Files/avatar_gallery.html.
"""

import base64
import hashlib
import re

from .errors import ToolboxError

try:
    import resvg_py
    PNG_AVAILABLE = True
except Exception:                         # optional: only needed for PNG versions
    PNG_AVAILABLE = False

EXPRESSIONS = ("idle", "thinking", "reading", "calculating", "learning", "happy", "error")

SKIN_TONES = {"light": "#F8D9C0", "fair": "#EFC3A4", "medium": "#D9A27E", "tan": "#C08660",
              "brown": "#8D5A3B", "deep": "#5C3A27"}
HAIR_COLOURS = {"black": "#2B2321", "brown": "#6B4423", "blonde": "#E2B866", "red": "#A8472A",
                "grey": "#9CA3AF", "white": "#EDEDED", "blue": "#3B6FD8", "pink": "#E78AB5"}
DEFAULT_SKIN, DEFAULT_HAIR = "medium", "brown"
MIN_SIZE, MAX_SIZE = 32, 1024

_HEX = re.compile(r"^#[0-9a-fA-F]{6}$")

# ---------------------------------------------------------------------------
# Accessory drawings (viewBox 0 0 200 200; the head is centred at 100,95).
# {main} and {accent} are replaced by the theme's colours (never by user text).
# ---------------------------------------------------------------------------
ACCESSORIES = {
    # --- behind the body ---
    "cape": '<path d="M38,200 L58,142 Q100,154 142,142 L162,200 Z" fill="{accent}"/>',
    # --- on the outfit (drawn after the body and neck) ---
    "lapels": '<path d="M82,140 L100,174 L118,140" fill="none" stroke="#D1D5DB" stroke-width="3"/>'
              '<rect x="122" y="160" width="14" height="10" rx="2" fill="#93C5FD"/>',
    "stethoscope": '<path d="M84,140 Q78,166 96,172 Q112,166 116,140" fill="none" stroke="#374151" '
                   'stroke-width="3"/><circle cx="100" cy="179" r="6" fill="#9CA3AF" stroke="#374151" stroke-width="2"/>',
    "neckerchief": '<path d="M84,138 L116,138 L100,158 Z" fill="{accent}"/>',
    "collar_tabs": '<path d="M94,138 L90,156 L99,150 Z" fill="#FFFFFF"/><path d="M106,138 L110,156 L101,150 Z" fill="#FFFFFF"/>',
    "tie": '<path d="M97,140 L103,140 L107,170 L100,180 L93,170 Z" fill="{accent}"/>',
    "bowtie": '<path d="M100,143 L86,136 L86,150 Z" fill="{accent}"/><path d="M100,143 L114,136 L114,150 Z" fill="{accent}"/>'
              '<circle cx="100" cy="143" r="3" fill="{accent}"/>',
    "whistle": '<path d="M86,140 Q100,164 114,140" fill="none" stroke="#EF4444" stroke-width="2"/>'
               '<rect x="94" y="160" width="14" height="9" rx="3" fill="#9CA3AF" stroke="#4B5563" stroke-width="1.5"/>',
    "hood": '<path d="M60,152 Q100,118 140,152 Q122,140 100,140 Q78,140 60,152 Z" fill="{accent}"/>'
            '<line x1="94" y1="146" x2="92" y2="170" stroke="#E5E7EB" stroke-width="2"/>'
            '<line x1="106" y1="146" x2="108" y2="170" stroke="#E5E7EB" stroke-width="2"/>',
    "scarf": '<path d="M78,138 Q100,152 122,138 L124,148 Q100,162 76,148 Z" fill="{accent}"/>'
             '<rect x="108" y="148" width="10" height="26" rx="3" fill="{accent}"/>',
    "suit_buttons": '<circle cx="100" cy="176" r="2.5" fill="#E5E7EB"/><circle cx="100" cy="188" r="2.5" fill="#E5E7EB"/>',
    # --- on the face, BEFORE the eyes (eyes show through) ---
    "eye_mask": '<path d="M64,88 Q83,79 100,90 Q117,79 136,88 L131,103 Q117,109 100,99 Q83,109 69,103 Z" fill="{accent}"/>',
    "ninja_mask": '<path d="M59,102 Q100,94 141,102 L139,128 Q100,150 61,128 Z" fill="{main}"/>',
    "beard": '<path d="M64,106 Q100,182 136,106 Q120,130 100,130 Q80,130 64,106 Z" fill="#F3F4F6"/>'
             '<path d="M88,118 Q100,112 112,118" fill="none" stroke="#D1D5DB" stroke-width="3"/>',
    # --- on the face, AFTER the eyes ---
    "glasses": '<g fill="none" stroke="#1F2937" stroke-width="2.5"><circle cx="84" cy="95" r="11"/>'
               '<circle cx="116" cy="95" r="11"/><line x1="95" y1="95" x2="105" y2="95"/>'
               '<line x1="73" y1="93" x2="61" y2="90"/><line x1="127" y1="93" x2="139" y2="90"/></g>',
    "eyepatch": '<path d="M60,82 L140,100" stroke="#111827" stroke-width="3"/>'
                '<ellipse cx="116" cy="95" rx="10" ry="9" fill="#111827"/>',
    # --- on the head (hats etc.) ---
    "mortarboard": '<path d="M70,58 L70,70 Q100,80 130,70 L130,58 Z" fill="#111827"/>'
                   '<polygon points="54,53 100,36 146,53 100,68" fill="#1F2937"/>'
                   '<path d="M100,52 L140,57 L140,76" fill="none" stroke="#FBBF24" stroke-width="2.5"/>'
                   '<circle cx="140" cy="78" r="3.5" fill="#FBBF24"/>',
    "tricorn": '<path d="M44,64 Q100,14 156,64 Q100,50 44,64 Z" fill="#1F1F1F"/>'
               '<path d="M52,60 Q100,44 148,60" fill="none" stroke="#B91C1C" stroke-width="3"/>'
               '<circle cx="100" cy="44" r="6" fill="#F9FAFB"/><circle cx="98" cy="43" r="1.3" fill="#1F1F1F"/>'
               '<circle cx="102" cy="43" r="1.3" fill="#1F1F1F"/>',
    "head_mirror": '<path d="M60,72 Q100,58 140,72" fill="none" stroke="#9CA3AF" stroke-width="4"/>'
                   '<circle cx="100" cy="60" r="11" fill="#E5E7EB" stroke="#9CA3AF" stroke-width="2.5"/>'
                   '<circle cx="100" cy="60" r="4" fill="#9CA3AF"/>',
    "nurse_cap": '<path d="M66,64 Q100,40 134,64 L128,72 Q100,60 72,72 Z" fill="#FFFFFF" stroke="#E5E7EB" stroke-width="1.5"/>'
                 '<rect x="97" y="47" width="6" height="16" fill="#EF4444"/><rect x="92" y="52" width="16" height="6" fill="#EF4444"/>',
    "toque": '<circle cx="78" cy="40" r="16" fill="#FFFFFF"/><circle cx="100" cy="31" r="19" fill="#FFFFFF"/>'
             '<circle cx="122" cy="40" r="16" fill="#FFFFFF"/>'
             '<rect x="66" y="46" width="68" height="18" rx="4" fill="#FFFFFF" stroke="#E5E7EB" stroke-width="1.5"/>',
    "goggles": '<line x1="58" y1="66" x2="142" y2="66" stroke="#374151" stroke-width="5"/>'
               '<circle cx="86" cy="64" r="10" fill="#93C5FD" fill-opacity="0.85" stroke="#374151" stroke-width="3"/>'
               '<circle cx="114" cy="64" r="10" fill="#93C5FD" fill-opacity="0.85" stroke="#374151" stroke-width="3"/>',
    "deerstalker": '<path d="M58,68 Q100,24 142,68 Z" fill="#92400E"/>'
                   '<path d="M70,58 L130,58 M66,64 L134,64 M84,40 L82,66 M100,36 L100,66 M116,40 L118,66" '
                   'stroke="#78350F" stroke-width="1.5" fill="none"/>'
                   '<path d="M52,68 Q100,78 148,68" fill="none" stroke="#78350F" stroke-width="5"/>',
    "wizard_hat": '<path d="M62,64 L104,0 L140,64 Z" fill="{main}"/><ellipse cx="100" cy="64" rx="54" ry="9" fill="{main}"/>'
                  '<polygon points="98,30 101,37 108,37 102,41 104,48 98,44 92,48 94,41 88,37 95,37" fill="#FDE68A"/>'
                  '<circle cx="115" cy="50" r="2.5" fill="#FDE68A"/><circle cx="86" cy="54" r="2" fill="#FDE68A"/>',
    "helmet": '<circle cx="100" cy="94" r="60" fill="#BFDBFE" fill-opacity="0.22" stroke="#E5E7EB" stroke-width="5"/>'
              '<path d="M64,70 Q76,48 100,42" fill="none" stroke="#FFFFFF" stroke-width="4" stroke-linecap="round" '
              'stroke-opacity="0.8"/>',
    "beret": '<ellipse cx="94" cy="56" rx="47" ry="14" fill="{accent}" transform="rotate(-10 94 56)"/>'
             '<circle cx="96" cy="40" r="4" fill="{accent}"/>',
    "headphones": '<path d="M58,98 Q58,40 100,40 Q142,40 142,98" fill="none" stroke="#111827" stroke-width="7"/>'
                  '<rect x="50" y="86" width="16" height="28" rx="7" fill="{accent}"/>'
                  '<rect x="134" y="86" width="16" height="28" rx="7" fill="{accent}"/>',
    "cap": '<path d="M60,68 Q100,28 140,68 Z" fill="{accent}"/>'
           '<path d="M100,68 Q142,62 162,74 Q132,78 100,72 Z" fill="{accent}" fill-opacity="0.85"/>'
           '<circle cx="100" cy="42" r="3" fill="#FFFFFF"/>',
    "visor": '<path d="M60,72 Q100,60 140,72" fill="none" stroke="#065F46" stroke-width="4"/>'
             '<path d="M66,72 Q100,58 134,72 L130,82 Q100,70 70,82 Z" fill="#10B981" fill-opacity="0.85"/>',
    "crown": '<polygon points="62,62 68,30 86,48 100,22 114,48 132,30 138,62" fill="#FBBF24" stroke="#D97706" '
             'stroke-width="2"/><circle cx="100" cy="50" r="4" fill="#DC2626"/><circle cx="80" cy="54" r="3" '
             'fill="#2563EB"/><circle cx="120" cy="54" r="3" fill="#16A34A"/>',
    "tiara": '<path d="M70,64 L76,52 L88,56 L100,38 L112,56 L124,52 L130,64 Q100,56 70,64 Z" fill="#FCD34D" '
             'stroke="#D97706" stroke-width="1.5"/><circle cx="100" cy="50" r="3.5" fill="#EC4899"/>',
    "ninja_wrap": '<path d="M57,94 C55,50 145,50 143,94 L143,86 Q100,74 57,86 Z" fill="{main}"/>'
                  '<path d="M140,80 L162,72 L158,84 Z" fill="{main}"/>',
    "straw_hat": '<ellipse cx="100" cy="64" rx="64" ry="12" fill="#FCD34D" stroke="#D97706" stroke-width="2"/>'
                 '<path d="M70,64 Q100,26 130,64 Z" fill="#FBBF24" stroke="#D97706" stroke-width="2"/>'
                 '<path d="M72,58 Q100,52 128,58" fill="none" stroke="#DC2626" stroke-width="5"/>',
    "santa_hat": '<path d="M62,62 Q94,12 150,46 L138,62 Z" fill="#DC2626"/>'
                 '<rect x="58" y="56" width="86" height="13" rx="6.5" fill="#FFFFFF"/><circle cx="152" cy="46" r="8" fill="#FFFFFF"/>',
    "cap_backwards": '<path d="M60,70 Q100,30 140,70 Z" fill="{accent}"/>'
                     '<path d="M60,70 Q46,66 40,74 Q52,78 64,74 Z" fill="{accent}" fill-opacity="0.85"/>',
    # --- props held in front ---
    "magnifier": '<circle cx="150" cy="164" r="13" fill="#BFDBFE" fill-opacity="0.6" stroke="#78350F" stroke-width="4"/>'
                 '<line x1="160" y1="174" x2="176" y2="192" stroke="#78350F" stroke-width="6" stroke-linecap="round"/>',
    "palette": '<path d="M136,160 Q168,150 172,172 Q174,192 150,190 Q144,180 136,184 Q126,176 136,160 Z" fill="#FDE68A" '
               'stroke="#D97706" stroke-width="1.5"/><circle cx="150" cy="166" r="3.5" fill="#EF4444"/>'
               '<circle cx="161" cy="170" r="3.5" fill="#3B82F6"/><circle cx="160" cy="182" r="3.5" fill="#10B981"/>',
    "apple": '<circle cx="152" cy="176" r="11" fill="#EF4444"/><path d="M152,165 Q154,158 160,157" fill="none" '
             'stroke="#78350F" stroke-width="2"/><ellipse cx="158" cy="162" rx="4" ry="2" fill="#22C55E"/>',
    "book": '<rect x="132" y="160" width="36" height="28" rx="3" fill="{accent}"/>'
            '<line x1="150" y1="160" x2="150" y2="188" stroke="#FFFFFF" stroke-width="1.5"/>',
    # --- the Rishi (Vedic sage): an original drawing ---
    "shawl": '<path d="M36,176 Q66,140 118,140 L152,204 L92,204 Z" fill="#F59E0B" fill-opacity="0.92"/>'
             '<path d="M44,170 Q72,146 112,146" fill="none" stroke="#B45309" stroke-width="2" stroke-dasharray="4 3"/>',
    "rudraksha": '<circle cx="60" cy="142.0" r="3" fill="{accent}"/><circle cx="68" cy="159.3" r="3" fill="{accent}"/><circle cx="76" cy="172.7" r="3" fill="{accent}"/><circle cx="84" cy="182.3" r="3" fill="{accent}"/><circle cx="92" cy="188.1" r="3" fill="{accent}"/><circle cx="100" cy="190.0" r="3" fill="{accent}"/><circle cx="108" cy="188.1" r="3" fill="{accent}"/><circle cx="116" cy="182.3" r="3" fill="{accent}"/><circle cx="124" cy="172.7" r="3" fill="{accent}"/><circle cx="132" cy="159.3" r="3" fill="{accent}"/><circle cx="140" cy="142.0" r="3" fill="{accent}"/>',
    "long_beard": '<path d="M62,100 Q58,150 82,176 Q100,192 118,176 Q142,150 138,100 Q122,130 100,130 Q78,130 62,100 Z" '
                  'fill="{main}"/><path d="M86,120 Q100,112 114,120" fill="none" stroke="#D6D3D1" stroke-width="3"/>'
                  '<path d="M92,142 Q100,162 95,180 M108,142 Q100,162 105,180" fill="none" stroke="#D6D3D1" '
                  'stroke-width="1.5"/>',
    "tilak": '<path d="M88,66 L112,66 M87,70.5 L113,70.5 M88,75 L112,75" stroke="#FAFAF9" stroke-width="2.4" '
             'stroke-linecap="round"/><circle cx="100" cy="70.5" r="2.6" fill="#DC2626"/>',
    "jata": '<path d="M58,92 C53,122 60,142 72,152 L78,148 C67,130 64,112 63,92 Z" fill="{main}"/>'
            '<path d="M142,92 C147,122 140,142 128,152 L122,148 C133,130 136,112 137,92 Z" fill="{main}"/>'
            '<ellipse cx="100" cy="42" rx="22" ry="17" fill="{main}"/>'
            '<path d="M81,44 Q100,26 119,44" fill="none" stroke="#A8A29E" stroke-width="1.8"/>'
            '<path d="M86,36 Q100,50 114,36" fill="none" stroke="#A8A29E" stroke-width="1.4"/>'
            '<rect x="89" y="56" width="22" height="5" rx="2.5" fill="#B45309"/>',
}

# Props for the EXPRESSIONS (animated classes are defined in _STYLE)
EXPRESSION_PROPS = {
    "thinking": '<g><ellipse cx="160" cy="34" rx="25" ry="15" fill="#FFFFFF" fill-opacity="0.95"/>'
                '<circle cx="140" cy="54" r="5" fill="#FFFFFF" fill-opacity="0.95"/>'
                '<circle cx="150" cy="34" r="3.5" fill="#6B7280" class="av-dot"/>'
                '<circle cx="160" cy="34" r="3.5" fill="#6B7280" class="av-dot av-dot2"/>'
                '<circle cx="170" cy="34" r="3.5" fill="#6B7280" class="av-dot av-dot3"/></g>',
    "reading": '<g><rect x="64" y="150" width="72" height="46" rx="4" fill="#FFFFFF" stroke="#CBD5E1" stroke-width="2"/>'
               '<line x1="74" y1="162" x2="126" y2="162" stroke="#94A3B8" stroke-width="2.5"/>'
               '<line x1="74" y1="171" x2="120" y2="171" stroke="#94A3B8" stroke-width="2.5"/>'
               '<line x1="74" y1="180" x2="114" y2="180" stroke="#94A3B8" stroke-width="2.5"/></g>',
    "calculating": '<g><rect x="126" y="148" width="40" height="48" rx="6" fill="#1F2937"/>'
                   '<rect x="131" y="153" width="30" height="11" rx="2" fill="#A7F3D0"/>'
                   '<g fill="#9CA3AF"><rect x="132" y="168" width="7" height="6" rx="1"/><rect x="143" y="168" width="7" '
                   'height="6" rx="1"/><rect x="154" y="168" width="7" height="6" rx="1"/><rect x="132" y="178" width="7" '
                   'height="6" rx="1"/><rect x="143" y="178" width="7" height="6" rx="1"/></g>'
                   '<rect x="154" y="178" width="7" height="6" rx="1" fill="#F59E0B"/></g>',
    "learning": '<g><circle cx="160" cy="38" r="20" fill="#FDE68A" class="av-glow"/>'
                '<circle cx="160" cy="36" r="12" fill="#FCD34D" stroke="#D97706" stroke-width="2"/>'
                '<rect x="154" y="47" width="12" height="9" rx="2" fill="#9CA3AF"/>'
                '<path d="M156,40 L160,32 L164,40" fill="none" stroke="#D97706" stroke-width="1.8"/></g>',
    "happy": '<g fill="#FCD34D"><polygon points="160,24 163,33 172,36 163,39 160,48 157,39 148,36 157,33" class="av-spin"/>'
             '<polygon points="40,40 42,46 48,48 42,50 40,56 38,50 32,48 38,46"/></g>',
    "error": '<g><circle cx="160" cy="38" r="17" fill="#FEE2E2"/>'
             '<path d="M153,32 Q153,24 160,24 Q168,24 168,31 Q168,36 161,39 L161,43" fill="none" stroke="#DC2626" '
             'stroke-width="3.5" stroke-linecap="round"/><circle cx="161" cy="50" r="2.2" fill="#DC2626"/></g>',
}

THEMES = {
    "assistant": {"label": "AI assistant", "emoji": "🤖", "robot": True, "bg": ("#E0E7FF", "#A5B4FC"),
                  "outfit": "#6366F1", "accent": "#22D3EE",
                  "keywords": ("assistant", "helper", "ai", "bot", "robot", "android", "computer", "agent")},
    "teacher": {"label": "Teacher", "emoji": "🧑‍🏫", "bg": ("#FEF3C7", "#FCD34D"), "outfit": "#2563EB",
                "accent": "#F59E0B", "head": ("mortarboard",), "props": ("apple",),
                "keywords": ("teacher", "tutor", "instructor", "mentor", "educator", "maths teacher")},
    "professor": {"label": "Professor", "emoji": "🎓", "bg": ("#EDE9FE", "#C4B5FD"), "outfit": "#4B5563",
                  "accent": "#B91C1C", "face": ("glasses",), "outfit_items": ("bowtie",), "props": ("book",),
                  "keywords": ("professor", "lecturer", "academic", "scholar", "dean", "phd")},
    "pirate": {"label": "Pirate", "emoji": "🏴‍☠️", "bg": ("#CFFAFE", "#67E8F9"), "outfit": "#7F1D1D",
               "accent": "#FBBF24", "face": ("eyepatch",), "head": ("tricorn",),
               "keywords": ("pirate", "captain", "buccaneer", "sailor", "matey")},
    "doctor": {"label": "Doctor", "emoji": "🩺", "bg": ("#DCFCE7", "#86EFAC"), "outfit": "#F9FAFB",
               "accent": "#10B981", "outfit_items": ("lapels", "stethoscope"), "head": ("head_mirror",),
               "keywords": ("doctor", "physician", "medic", "surgeon", "dentist", "gp", "medical")},
    "nurse": {"label": "Nurse", "emoji": "🧑‍⚕️", "bg": ("#FCE7F3", "#F9A8D4"), "outfit": "#7DD3FC",
              "accent": "#EF4444", "head": ("nurse_cap",), "outfit_items": ("stethoscope",),
              "keywords": ("nurse", "caregiver", "paramedic", "midwife")},
    "chef": {"label": "Chef", "emoji": "👨‍🍳", "bg": ("#FFEDD5", "#FDBA74"), "outfit": "#F9FAFB",
             "accent": "#DC2626", "head": ("toque",), "outfit_items": ("neckerchief", "suit_buttons"),
             "keywords": ("chef", "cook", "baker", "culinary", "pastry", "kitchen")},
    "scientist": {"label": "Scientist", "emoji": "🧑‍🔬", "bg": ("#E0F2FE", "#7DD3FC"), "outfit": "#F9FAFB",
                  "accent": "#0EA5E9", "head": ("goggles",), "outfit_items": ("lapels",),
                  "keywords": ("scientist", "chemist", "physicist", "biologist", "researcher", "lab", "science")},
    "detective": {"label": "Detective", "emoji": "🕵️", "bg": ("#FEF3C7", "#D6B88A"), "outfit": "#78350F",
                  "accent": "#B45309", "head": ("deerstalker",), "props": ("magnifier",),
                  "keywords": ("detective", "investigator", "sherlock", "inspector", "sleuth", "spy")},
    "wizard": {"label": "Wizard", "emoji": "🧙", "bg": ("#EDE9FE", "#A78BFA"), "outfit": "#5B21B6",
               "main": "#6D28D9", "accent": "#FDE68A", "face_under": ("beard",), "head": ("wizard_hat",),
               "keywords": ("wizard", "mage", "magician", "sorcerer", "witch", "warlock", "merlin", "gandalf")},
    "astronaut": {"label": "Astronaut", "emoji": "🧑‍🚀", "bg": ("#1E1B4B", "#4338CA"), "outfit": "#F3F4F6",
                  "accent": "#F97316", "head": ("helmet",), "outfit_items": ("suit_buttons",),
                  "keywords": ("astronaut", "cosmonaut", "space", "rocket", "nasa", "galaxy")},
    "lawyer": {"label": "Lawyer", "emoji": "⚖️", "bg": ("#E5E7EB", "#9CA3AF"), "outfit": "#111827",
               "accent": "#1D4ED8", "outfit_items": ("collar_tabs", "tie"),
               "keywords": ("lawyer", "attorney", "judge", "advocate", "solicitor", "barrister", "legal", "law")},
    "artist": {"label": "Artist", "emoji": "🎨", "bg": ("#FCE7F3", "#F0ABFC"), "outfit": "#0F766E",
               "accent": "#DC2626", "head": ("beret",), "props": ("palette",),
               "keywords": ("artist", "painter", "designer", "illustrator", "sculptor", "creative")},
    "musician": {"label": "Musician", "emoji": "🎧", "bg": ("#F3E8FF", "#D8B4FE"), "outfit": "#1F2937",
                 "accent": "#EC4899", "head": ("headphones",),
                 "keywords": ("musician", "singer", "dj", "guitarist", "composer", "rapper", "drummer", "music")},
    "coach": {"label": "Coach", "emoji": "🏅", "bg": ("#DCFCE7", "#4ADE80"), "outfit": "#DC2626",
              "accent": "#1D4ED8", "head": ("cap",), "outfit_items": ("whistle",),
              "keywords": ("coach", "trainer", "fitness", "athlete", "sports", "gym", "yoga")},
    "programmer": {"label": "Programmer", "emoji": "🧑‍💻", "bg": ("#0F172A", "#334155"), "outfit": "#1E293B",
                   "accent": "#334155", "face": ("glasses",), "outfit_items": ("hood",),
                   "keywords": ("programmer", "developer", "coder", "engineer", "hacker", "software", "devops",
                                "data scientist")},
    "accountant": {"label": "Accountant", "emoji": "🧮", "bg": ("#ECFDF5", "#6EE7B7"), "outfit": "#F9FAFB",
                   "accent": "#065F46", "head": ("visor",), "outfit_items": ("tie",),
                   "keywords": ("accountant", "auditor", "banker", "finance", "financial", "tax", "bookkeeper",
                                "economist", "investor")},
    "king": {"label": "King", "emoji": "🤴", "bg": ("#FEF9C3", "#FDE047"), "outfit": "#7C3AED",
             "accent": "#FBBF24", "head": ("crown",),
             "keywords": ("king", "emperor", "prince", "lord", "monarch", "royal")},
    "queen": {"label": "Queen", "emoji": "👸", "bg": ("#FCE7F3", "#F472B6"), "outfit": "#BE185D",
              "accent": "#FCD34D", "head": ("tiara",), "hair_long": True,
              "keywords": ("queen", "princess", "empress", "duchess")},
    "ninja": {"label": "Ninja", "emoji": "🥷", "bg": ("#E5E7EB", "#6B7280"), "outfit": "#111827",
              "main": "#111827", "accent": "#DC2626", "hair": False, "face_under": ("ninja_mask",),
              "head": ("ninja_wrap",), "keywords": ("ninja", "samurai", "shinobi", "warrior")},
    "superhero": {"label": "Superhero", "emoji": "🦸", "bg": ("#DBEAFE", "#60A5FA"), "outfit": "#1D4ED8",
                  "accent": "#DC2626", "behind": ("cape",), "face_under": ("eye_mask",),
                  "keywords": ("superhero", "hero", "superman", "batman", "avenger")},
    "farmer": {"label": "Farmer", "emoji": "🧑‍🌾", "bg": ("#ECFCCB", "#A3E635"), "outfit": "#1D4ED8",
               "accent": "#DC2626", "head": ("straw_hat",),
               "keywords": ("farmer", "gardener", "rancher", "botanist", "farming", "plants")},
    "writer": {"label": "Writer", "emoji": "✍️", "bg": ("#FAF5FF", "#E9D5FF"), "outfit": "#6B7280",
               "accent": "#B45309", "face": ("glasses",), "outfit_items": ("scarf",),
               "keywords": ("writer", "poet", "author", "novelist", "journalist", "historian", "storyteller",
                            "editor", "philosopher")},
    "santa": {"label": "Santa", "emoji": "🎅", "bg": ("#FEE2E2", "#FCA5A5"), "outfit": "#DC2626",
              "accent": "#FFFFFF", "face_under": ("beard",), "head": ("santa_hat",), "outfit_items": ("suit_buttons",),
              "keywords": ("santa", "christmas", "father christmas", "elf")},
    "student": {"label": "Student", "emoji": "🧑‍🎓", "bg": ("#E0F2FE", "#93C5FD"), "outfit": "#F97316",
                "accent": "#2563EB", "head": ("cap_backwards",), "props": ("book",),
                "keywords": ("student", "pupil", "learner", "kid", "child", "teenager")},
    "rishi": {"label": "Rishi (Vedic sage)", "emoji": "🪔", "bg": ("#FDE7C4", "#F2B35E"), "outfit": "#C2410C",
              "main": "#F5F5F4", "accent": "#7C2D12", "hair": False, "face_under": ("long_beard",),
              "face": ("tilak",), "head": ("jata",), "outfit_items": ("shawl", "rudraksha"),
              "keywords": ("rishi", "sage", "guru", "yogi", "sadhu", "muni", "acharya", "swami", "vedic", "pandit",
                           "monk", "saint")},
}

# Keywords that name a TOPIC rather than a person: a person word in the same role wins over them
TOPIC_WORDS = {"tax", "finance", "financial", "music", "science", "space", "rocket", "nasa", "galaxy", "law",
               "legal", "medical", "kitchen", "culinary", "pastry", "plants", "farming", "gym", "yoga", "sports",
               "fitness", "software", "devops", "lab", "creative", "christmas", "royal", "ai", "computer"}

_STYLE = ("<style>"
          ".av-bob{animation:avbob 3.2s ease-in-out infinite}"
          "@keyframes avbob{0%,100%{transform:translateY(0)}50%{transform:translateY(-2.5px)}}"
          ".av-blink{transform-box:fill-box;transform-origin:center;animation:avblink 4.6s infinite}"
          "@keyframes avblink{0%,93%,100%{transform:scaleY(1)}96%{transform:scaleY(0.1)}}"
          ".av-dot{animation:avdot 1.2s ease-in-out infinite}.av-dot2{animation-delay:.2s}.av-dot3{animation-delay:.4s}"
          "@keyframes avdot{0%,100%{opacity:.25}50%{opacity:1}}"
          ".av-glow{animation:avglow 1.6s ease-in-out infinite}"
          "@keyframes avglow{0%,100%{opacity:.35}50%{opacity:.95}}"
          ".av-spin{transform-box:fill-box;transform-origin:center;animation:avspin 5s linear infinite}"
          "@keyframes avspin{to{transform:rotate(360deg)}}"
          ".av-light{animation:avglow 1.2s ease-in-out infinite}"
          "</style>")


# ---------------------------------------------------------------------------
# Themes
# ---------------------------------------------------------------------------
def list_themes():
    """
    List the avatar themes.

    Inputs:
        None.

    Returns:
        list[dict]: [{"key": str, "label": str, "emoji": str, "keywords": list[str]}, ...] in display order.
    """
    return [{"key": key, "label": theme["label"], "emoji": theme["emoji"], "keywords": list(theme["keywords"])}
            for key, theme in THEMES.items()]


def detect_theme(role):
    """
    Choose the theme for a role description.

    Words that name a PERSON ("teacher", "lawyer", "pirate") beat TOPIC words ("tax", "music",
    "space"), so "a tax lawyer" -> lawyer and "a music teacher" -> teacher. Among words of the
    same kind the EARLIEST wins ("a pirate who teaches maths" -> pirate). No keyword -> "assistant".

    Inputs:
        role (str): The role text, e.g. "a strict maths teacher".

    Returns:
        str: A theme key from THEMES.
    """
    if not isinstance(role, str) or not role.strip():
        return "assistant"
    text = " " + re.sub(r"[^a-z0-9 ]+", " ", role.lower()) + " "
    best = {True: (None, "assistant"), False: (None, "assistant")}     # person word? -> (position, theme)
    for key, theme in THEMES.items():
        if key == "assistant":
            continue
        for keyword in theme["keywords"]:
            match = re.search(r"\b" + re.escape(keyword) + r"(?:e?s)?\b", text)
            if not match:
                continue
            is_person = keyword not in TOPIC_WORDS
            position = best[is_person][0]
            if position is None or match.start() < position:
                best[is_person] = (match.start(), key)
    return best[True][1] if best[True][0] is not None else best[False][1]


def expression_for(kind, name=None):
    """
    Pick the expression that fits an agent event (used by the web app while the agent works).

    Inputs:
        kind (str):        Event kind: "tool", "files", "notice", "qr", "status", "error" or "done".
        name (str | None): For "tool": the tool name, e.g. "calculate", "read_file", "learned_bmi".

    Returns:
        str: An expression from EXPRESSIONS.
    """
    if kind == "error":
        return "error"
    if kind == "done":
        return "happy"
    if kind == "files":
        return "reading"
    if kind == "tool" and name:
        if name.startswith("learned_"):
            return "learning"
        if name in ("calculate", "solve_quadratic", "statistics", "number_theory", "derivative", "integral",
                    "find_math_operation", "math_operation_help", "math"):
            return "calculating"
        if name in ("list_files", "search_files", "read_file", "ask_image"):
            return "reading"
    return "thinking"


# ---------------------------------------------------------------------------
# Drawing
# ---------------------------------------------------------------------------
def _colour(value, palette, name, default):
    """
    Turn a palette name or "#RRGGBB" into a colour, refusing anything else.

    Inputs:
        value (str | None): A palette name ("medium"), a hex colour ("#AABBCC") or None for the default.
        palette (dict):     Allowed names -> colours.
        name (str):         What is being set, for the error message.
        default (str):      The default palette name.

    Returns:
        str: A "#RRGGBB" colour.

    Raises:
        ToolboxError: If the value is neither a known name nor a hex colour.
    """
    if value is None or value == "":
        return palette[default]
    if isinstance(value, str):
        key = value.strip().lower()
        if key in palette:
            return palette[key]
        if _HEX.match(value.strip()):
            return value.strip().upper()
    raise ToolboxError(f"Unknown {name} {value!r}. Use one of {', '.join(palette)} or a colour like #A1B2C3.")


def _shade(colour, factor):
    """
    Make a colour darker (factor < 1) or lighter (factor > 1).

    Inputs:
        colour (str):   "#RRGGBB".
        factor (float): Brightness factor.

    Returns:
        str: The new "#RRGGBB" colour.
    """
    channels = [int(colour[i:i + 2], 16) for i in (1, 3, 5)]
    if factor < 1:
        channels = [int(c * factor) for c in channels]
    else:
        channels = [int(c + (255 - c) * (factor - 1)) for c in channels]
    return "#" + "".join(f"{max(0, min(255, c)):02X}" for c in channels)


def _accessories(names, main, accent):
    """
    Join accessory drawings, filling in the theme colours.

    Inputs:
        names (iterable[str]): Keys of ACCESSORIES.
        main (str):            The theme's main colour.
        accent (str):          The theme's accent colour.

    Returns:
        str: SVG markup.
    """
    return "".join(ACCESSORIES[name].replace("{main}", main).replace("{accent}", accent) for name in names)


def _human_face(expression):
    """
    Draw brows, eyes, cheeks and mouth for a human character with an expression.

    Inputs:
        expression (str): One of EXPRESSIONS.

    Returns:
        tuple[str, str]: (markup for brows + eyes, markup for cheeks + mouth)
    """
    ink = "#1F2937"
    eye_positions = {"thinking": (3, -4), "reading": (0, 4), "calculating": (3, 3)}
    dx, dy = eye_positions.get(expression, (0, 0))
    if expression == "happy":
        eyes = (f'<path d="M77,97 Q84,89 91,97" fill="none" stroke="{ink}" stroke-width="3.5" stroke-linecap="round"/>'
                f'<path d="M109,97 Q116,89 123,97" fill="none" stroke="{ink}" stroke-width="3.5" stroke-linecap="round"/>')
    else:
        ry = 7.5 if expression == "learning" else 6
        eyes = (f'<g class="av-blink"><ellipse cx="{84 + dx}" cy="{95 + dy}" rx="5" ry="{ry}" fill="{ink}"/>'
                f'<ellipse cx="{116 + dx}" cy="{95 + dy}" rx="5" ry="{ry}" fill="{ink}"/>'
                f'<circle cx="{86 + dx}" cy="{92 + dy}" r="1.6" fill="#FFFFFF"/>'
                f'<circle cx="{118 + dx}" cy="{92 + dy}" r="1.6" fill="#FFFFFF"/></g>')
    if expression == "error":
        brows = (f'<path d="M75,82 L92,86" stroke="{ink}" stroke-width="3" stroke-linecap="round"/>'
                 f'<path d="M108,80 Q116,74 125,80" fill="none" stroke="{ink}" stroke-width="3" stroke-linecap="round"/>')
    elif expression in ("thinking", "learning"):
        brows = (f'<path d="M75,80 Q84,74 93,79" fill="none" stroke="{ink}" stroke-width="3" stroke-linecap="round"/>'
                 f'<path d="M107,79 Q116,74 125,80" fill="none" stroke="{ink}" stroke-width="3" stroke-linecap="round"/>')
    else:
        brows = (f'<path d="M76,83 Q84,79 92,83" fill="none" stroke="{ink}" stroke-width="3" stroke-linecap="round"/>'
                 f'<path d="M108,83 Q116,79 124,83" fill="none" stroke="{ink}" stroke-width="3" stroke-linecap="round"/>')
    mouths = {
        "idle": f'<path d="M89,116 Q100,125 111,116" fill="none" stroke="{ink}" stroke-width="3" stroke-linecap="round"/>',
        "thinking": f'<circle cx="107" cy="119" r="3.5" fill="{ink}"/>',
        "reading": f'<path d="M92,118 L108,118" stroke="{ink}" stroke-width="3" stroke-linecap="round"/>',
        "calculating": f'<path d="M92,117 Q100,121 108,117" fill="none" stroke="{ink}" stroke-width="3" stroke-linecap="round"/>',
        "learning": f'<ellipse cx="100" cy="119" rx="5" ry="6" fill="{ink}"/>',
        "happy": (f'<path d="M85,113 Q100,133 115,113 Z" fill="{ink}"/>'
                  '<path d="M93,124 Q100,129 107,124 Q100,120 93,124 Z" fill="#F87171"/>'),
        "error": f'<path d="M88,121 Q94,115 100,121 Q106,127 112,121" fill="none" stroke="{ink}" stroke-width="3" '
                 'stroke-linecap="round"/>',
    }
    cheeks = ('<circle cx="74" cy="110" r="6" fill="#FB7185" fill-opacity="0.35"/>'
              '<circle cx="126" cy="110" r="6" fill="#FB7185" fill-opacity="0.35"/>')
    return brows + eyes, cheeks + mouths[expression]


def _robot_head(expression, accent):
    """
    Draw the robot head (the default "assistant" theme) with a screen face showing the expression.

    Inputs:
        expression (str): One of EXPRESSIONS.
        accent (str):     Screen colour of the eyes and mouth.

    Returns:
        str: SVG markup for antenna, head, screen, eyes and mouth.
    """
    glow = accent
    parts = ['<line x1="100" y1="52" x2="100" y2="36" stroke="#94A3B8" stroke-width="4"/>',
             f'<circle cx="100" cy="31" r="6" fill="{glow}" class="av-light"/>',
             '<rect x="52" y="82" width="12" height="26" rx="5" fill="#94A3B8"/>',
             '<rect x="136" y="82" width="12" height="26" rx="5" fill="#94A3B8"/>',
             '<rect x="60" y="52" width="80" height="80" rx="20" fill="#E2E8F0" stroke="#94A3B8" stroke-width="3"/>',
             '<rect x="68" y="64" width="64" height="52" rx="13" fill="#1E293B"/>']
    dx, dy = {"thinking": (3, -4), "reading": (0, 4), "calculating": (3, 3)}.get(expression, (0, 0))
    if expression == "happy":
        parts.append(f'<path d="M78,89 Q85,81 92,89" fill="none" stroke="{glow}" stroke-width="4" stroke-linecap="round"/>'
                     f'<path d="M108,89 Q115,81 122,89" fill="none" stroke="{glow}" stroke-width="4" stroke-linecap="round"/>')
    elif expression == "error":
        parts.append(f'<g stroke="{glow}" stroke-width="4" stroke-linecap="round"><path d="M79,82 L91,94 M91,82 L79,94"/>'
                     '<path d="M109,82 L121,94 M121,82 L109,94"/></g>')
    else:
        r = 8 if expression == "learning" else 6.5
        parts.append(f'<g class="av-blink"><circle cx="{85 + dx}" cy="{88 + dy}" r="{r}" fill="{glow}"/>'
                     f'<circle cx="{115 + dx}" cy="{88 + dy}" r="{r}" fill="{glow}"/></g>')
    mouths = {
        "idle": f'<path d="M88,103 Q100,111 112,103" fill="none" stroke="{glow}" stroke-width="3.5" stroke-linecap="round"/>',
        "thinking": f'<circle cx="106" cy="105" r="3.5" fill="{glow}"/>',
        "reading": f'<path d="M90,105 L110,105" stroke="{glow}" stroke-width="3.5" stroke-linecap="round"/>',
        "calculating": f'<path d="M88,105 L94,101 L100,105 L106,101 L112,105" fill="none" stroke="{glow}" stroke-width="3"/>',
        "learning": f'<ellipse cx="100" cy="105" rx="5" ry="5.5" fill="{glow}"/>',
        "happy": f'<path d="M86,100 Q100,116 114,100 Z" fill="{glow}"/>',
        "error": f'<path d="M88,106 Q94,101 100,106 Q106,111 112,106" fill="none" stroke="{glow}" stroke-width="3"/>',
    }
    parts.append(mouths[expression])
    return "".join(parts)


def make_avatar(role="", expression="idle", theme=None, skin=None, hair=None, outfit=None, animated=True, size=256):
    """
    Draw the avatar as SVG.

    Inputs:
        role (str):              Role text used to choose the theme (ignored when theme is given).
                                 It is never written into the SVG.
        expression (str):        One of EXPRESSIONS (default "idle").
        theme (str | None):      A theme key from list_themes(); None = detect_theme(role).
        skin (str | None):       Skin tone name (light, fair, medium, tan, brown, deep) or "#RRGGBB".
        hair (str | None):       Hair colour name (black, brown, blonde, red, grey, white, blue, pink) or "#RRGGBB".
        outfit (str | None):     Outfit colour "#RRGGBB" (None = the theme's colour).
        animated (bool):         Include the CSS animations (blink, bob, dots, glow). Default True.
        size (int):              Width and height in pixels, 32-1024 (default 256).

    Returns:
        str: The SVG document text.

    Raises:
        ToolboxError: If the expression, theme, colours or size are invalid.
    """
    if expression not in EXPRESSIONS:
        raise ToolboxError(f"Unknown expression {expression!r}. Use one of: {', '.join(EXPRESSIONS)}.")
    key = theme if theme is not None else detect_theme(role)
    if key not in THEMES:
        raise ToolboxError(f"Unknown theme {key!r}. Use one of: {', '.join(THEMES)}.")
    if not isinstance(animated, bool):
        raise ToolboxError("'animated' must be True or False.")
    if isinstance(size, bool) or not isinstance(size, int) or not MIN_SIZE <= size <= MAX_SIZE:
        raise ToolboxError(f"'size' must be a whole number from {MIN_SIZE} to {MAX_SIZE}.")
    spec = THEMES[key]
    skin_colour = _colour(skin, SKIN_TONES, "skin tone", DEFAULT_SKIN)
    hair_colour = _colour(hair, HAIR_COLOURS, "hair colour", DEFAULT_HAIR)
    outfit_colour = _colour(outfit, {}, "outfit colour", None) if outfit else spec["outfit"]
    accent, main = spec["accent"], spec.get("main", spec["outfit"])
    uid = hashlib.sha1(f"{key}|{expression}|{skin_colour}|{hair_colour}|{outfit_colour}".encode()).hexdigest()[:8]
    bg1, bg2 = spec["bg"]

    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 200" width="{size}" height="{size}" '
             f'role="img" aria-label="{spec["label"]} avatar">',
             f"<title>{spec['label']} avatar</title>"]
    if animated:
        parts.append(_STYLE)
    parts.append(f'<defs><linearGradient id="bg{uid}" x1="0" y1="0" x2="1" y2="1">'
                 f'<stop offset="0" stop-color="{bg1}"/><stop offset="1" stop-color="{bg2}"/></linearGradient>'
                 f'<clipPath id="clip{uid}"><circle cx="100" cy="100" r="100"/></clipPath></defs>')
    parts.append(f'<g clip-path="url(#clip{uid})"><circle cx="100" cy="100" r="100" fill="url(#bg{uid})"/>')
    parts.append(f'<g class="{"av-bob" if animated else ""}">')
    parts.append(_accessories(spec.get("behind", ()), main, accent))
    # body and neck
    parts.append(f'<path d="M28,204 C28,154 58,136 100,136 C142,136 172,154 172,204 Z" fill="{outfit_colour}"/>')
    parts.append(f'<path d="M58,160 C70,146 84,141 100,141" fill="none" stroke="{_shade(outfit_colour, 1.25)}" '
                 'stroke-width="3" stroke-opacity="0.6"/>')
    if spec.get("robot"):
        parts.append('<rect x="88" y="128" width="24" height="14" rx="3" fill="#94A3B8"/>')
        parts.append(_accessories(spec.get("outfit_items", ()), main, accent))
        parts.append(_robot_head(expression, accent))
    else:
        parts.append(f'<rect x="89" y="124" width="22" height="20" rx="6" fill="{_shade(skin_colour, 0.9)}"/>')
        parts.append(_accessories(spec.get("outfit_items", ()), main, accent))
        if spec.get("hair_long") and spec.get("hair", True):
            parts.append(f'<path d="M58,92 C52,130 60,150 72,156 L128,156 C140,150 148,130 142,92 Z" fill="{hair_colour}"/>')
        parts.append(f'<circle cx="60" cy="98" r="8" fill="{skin_colour}"/><circle cx="140" cy="98" r="8" fill="{skin_colour}"/>')
        parts.append(f'<ellipse cx="100" cy="95" rx="41" ry="45" fill="{skin_colour}"/>')
        if spec.get("hair", True):
            parts.append(f'<path d="M58,92 C55,58 77,44 100,44 C124,44 145,58 142,92 C137,76 126,70 112,69 '
                         f'C104,74 90,76 78,72 C68,76 61,83 58,92 Z" fill="{hair_colour}"/>')
        parts.append(_accessories(spec.get("face_under", ()), main, accent))
        brows_eyes, mouth = _human_face(expression)
        parts.append(brows_eyes)
        if "ninja_mask" not in spec.get("face_under", ()):      # a ninja's mask covers the mouth
            parts.append(mouth)
        parts.append(_accessories(spec.get("face", ()), main, accent))
    parts.append(_accessories(spec.get("head", ()), main, accent))
    parts.append(_accessories(spec.get("props", ()), main, accent))
    parts.append("</g>")
    if expression in EXPRESSION_PROPS:
        parts.append(EXPRESSION_PROPS[expression])
    parts.append("</g></svg>")
    return "".join(parts)


def avatar_png(svg, size=128):
    """
    Draw an avatar SVG as a PNG image (still: the first frame of any animation).

    Inputs:
        svg (str):  SVG text from make_avatar().
        size (int): Width and height in pixels, 32-1024 (default 128).

    Returns:
        bytes: The PNG file contents.

    Raises:
        ToolboxError: If resvg-py is not installed, the size is invalid or the SVG cannot be drawn.
    """
    if not PNG_AVAILABLE:
        raise ToolboxError("PNG avatars need the resvg-py library: pip install resvg-py")
    if isinstance(size, bool) or not isinstance(size, int) or not MIN_SIZE <= size <= MAX_SIZE:
        raise ToolboxError(f"'size' must be a whole number from {MIN_SIZE} to {MAX_SIZE}.")
    if not isinstance(svg, str) or "<svg" not in svg:
        raise ToolboxError("avatar_png needs SVG text from make_avatar().")
    still = re.sub(r"<style>.*?</style>", "", svg, flags=re.S)
    try:
        return bytes(resvg_py.svg_to_bytes(svg_string=still, width=size, height=size))
    except Exception as error:
        raise ToolboxError(f"The avatar could not be drawn as PNG: {type(error).__name__}: {error}") from None


def avatar_data_uri(svg):
    """
    Turn SVG text into a data: URI for an <img src="..."> (animations keep playing).

    Inputs:
        svg (str): SVG text from make_avatar().

    Returns:
        str: "data:image/svg+xml;base64,...".

    Raises:
        ToolboxError: If the input is not SVG text.
    """
    if not isinstance(svg, str) or "<svg" not in svg:
        raise ToolboxError("avatar_data_uri needs SVG text from make_avatar().")
    return "data:image/svg+xml;base64," + base64.b64encode(svg.encode("utf-8")).decode("ascii")


# ---------------------------------------------------------------------------
# Demo: a gallery of every theme and expression
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    from pathlib import Path

    try:
        folder = Path(__file__).resolve().parent.parent / "Output_Files"
        folder.mkdir(exist_ok=True)
        rows = []
        for item in list_themes():
            cells = "".join(f'<td><img src="{avatar_data_uri(make_avatar(theme=item["key"], expression=e, size=120))}" '
                            f'width="120" title="{e}"><br>{e}</td>' for e in EXPRESSIONS)
            rows.append(f"<tr><th>{item['emoji']} {item['label']}</th>{cells}</tr>")
        page = ("<html><body style='font-family:sans-serif;text-align:center'><h1>Avatar gallery</h1>"
                f"<table cellpadding='6'>{''.join(rows)}</table></body></html>")
        target = folder / "avatar_gallery.html"
        target.write_text(page, encoding="utf-8")
        print(f"Wrote {target} ({len(THEMES)} themes x {len(EXPRESSIONS)} expressions)")
    except ToolboxError as error:
        print("Avatar error:", error)
