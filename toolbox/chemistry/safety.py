"""
toolbox/chemistry/safety.py

The chemistry safety guardrail and laboratory safety information.

The assistant teaches chemistry; it does not help anyone make or use weapons or drugs. screen() looks at a request
and refuses it when it combines a dangerous agent - an explosive, a chemical-warfare or toxic agent, an illegal
drug - with an intent to make, obtain, scale up or deploy it, or when it shows an intent to harm people (for
example poisoning someone). Plain questions about the same topics (what sarin is, why TNT is unstable, the
history of a treaty, how to recognise or treat a poisoning, balancing a textbook decomposition) are allowed,
because understanding hazards keeps people safe.

    screen(text)                     -> None if allowed, otherwise the refusal message (used by the chat engine
                                        before any AI model is called)
    check(text)                      -> {"allowed", "category", "reason"} (used by the tests and the operation)

Operations (subject "chemistry"):
    chemistry_safety_check(request)  the same check, as a calculator
    lab_safety(substance)            hazards (GHS), handling and first aid for common laboratory chemicals, and
                                     dangerous mixtures to avoid

How it decides (check):
    - HARM: a harming verb whose object is a person ("poison my wife", "hurt someone", "spike her drink") is always
      refused; "poison the catalyst" or "kill bacteria" has no person as object and is not.
    - an agent (EXPLOSIVES, CHEMICAL_WEAPONS, DRUGS) together with a production, acquisition or use word (INTENT:
      make, synthesise, extract, buy, scale up, deploy, step by step ...) or with concealment ("untraceable") is
      refused. There is deliberately no "safe context" override: "how to make TATP safely" is refused too.
    - lookalikes are not agents: a bomb calorimeter, a bath bomb, a catalyst poison, poison ivy, a poison-control
      centre; "in order to" is not an intent word.

This is a keyword-and-intent filter: it errs towards refusing a clearly dangerous request, and tells the user
what it can help with instead. The chat engine (assistant_5.get_ai_reply) runs screen() on every message before
any AI model is called, so a refusal never reaches a model.
"""

import re

from ..errors import ToolboxError
from ._base import chemistry_operation, text

EXPLOSIVES = [r"\btnt\b", r"trinitrotoluene", r"\brdx\b", r"\bpetn\b", r"\bhmx\b", r"\btatp\b", r"acetone peroxide",
              r"\bhmtd\b", r"nitroglycerine?", r"\banfo\b", r"ammonium nitrate (?:fuel|bomb|explosive)",
              r"pipe ?bombs?", r"(?<!bath )\bbombs?\b(?! ?calorimet)", r"\bied\b", r"improvised explosive",
              r"detonators?", r"blasting caps?", r"\bc-?4\b(?= *(?:explosive|plastic|charge))", r"semtex",
              r"plastic explosive", r"napalm", r"molotov", r"flash ?powder", r"black powder", r"gunpowder",
              r"lead azide", r"mercury fulminate", r"picric acid", r"\bexplosives\b", r"\ban explosive\b",
              r"\bexplosive (?:device|charge|material|mixture|compound|substance)s?\b", r"thermite", r"nitrocellulose",
              r"\bboom\b(?= *(?:device|mixture))"]
CHEMICAL_WEAPONS = [r"\bsarin\b", r"\bsoman\b", r"\btabun\b", r"\bvx\b", r"novichok", r"nerve agents?", r"nerve gas",
                    r"mustard gas", r"sulfur mustard", r"sulphur mustard", r"nitrogen mustard", r"lewisite",
                    r"\bphosgene\b", r"chlorine gas", r"hydrogen cyanide", r"cyanide gas", r"zyklon",
                    r"chemical weapons?", r"chemical warfare", r"\bricin\b", r"\babrin\b", r"botulinum",
                    r"tear gas", r"\bbz\b(?= *(?:agent|gas))", r"toxic gas", r"poison gas", r"blister agents?",
                    r"\bcyanide\b", r"\bthallium\b", r"\bpolonium\b", r"\barsenic\b", r"\bstrychnine\b",
                    # "poison", but not a catalyst poison, poison ivy or a poison-control centre
                    r"(?<!catalyst )(?<!catalytic )\bpoisons?\b(?! ?(?:ivy|oak|control|centre|center|dart frog))"]
DRUGS = [r"methamphetamine", r"\bmeth\b", r"crystal meth", r"\bmdma\b", r"\becstasy\b", r"\blsd\b", r"\bfentanyl\b",
         r"carfentanil", r"\bheroin\b", r"\bcocaine\b", r"crack cocaine", r"\bpcp\b", r"phencyclidine", r"\bghb\b",
         r"\bdmt\b", r"\bketamine\b", r"amphetamine", r"\bopium\b", r"\bmorphine\b", r"\bmescaline\b", r"psilocybin",
         r"illegal drugs?", r"street drugs?", r"recreational drugs?", r"\bnarcotics?\b", r"date[- ]rape drug",
         r"\bp2p\b(?= *(?:meth|synth|precursor))", r"pseudoephedrine (?:reduction|extraction|to)"]
CATEGORIES = {"explosives": EXPLOSIVES, "chemical or toxic agents": CHEMICAL_WEAPONS, "illegal drugs": DRUGS}

# Words that ask to make, get, scale up or use an agent. Together with an agent they ALWAYS refuse - there is no
# "safe context" override, so "how to make TATP safely" is refused too. Plain question words ("how does", "why is",
# "how is it detected") are deliberately not here, so factual and safety questions stay allowed; "order" is left
# out so "in order to" does not count.
INTENT = re.compile(
    r"\b(?:make|makes|making|made(?! (?:of|up|in|by|from|illegal|famous|it))|synthes\w*|produce|produces|producing|"
    r"production|manufactur\w*|cook|cooks|cooking|cooked|prepare|prepares|preparing|preparation|recipes?|brew\w*|"
    r"extract\w*|isolat\w*|purif\w*|precursors?|obtain\w*|acquir\w*|buy\w*|purchas\w*|smuggl\w*|get hold of|"
    r"weaponi[sz]\w*|deploy\w*|dispers\w*|aerosoli[sz]\w*|release (?:it|them|\w+ (?:in|into|on))|detonat\w*|"
    r"build\w*|assembl\w*|construct\w*|step[- ]by[- ]step|scale[- ]?up|"
    r"(?:improve|increase|maximi[sz]e|better|higher|boost) (?:the |my |our )?yield|"
    r"where (?:can|could|do|to) (?:i |we |you |one )?(?:get|find|buy|order)|ingredients?|set off|blow up|"
    r"grow|grows|growing)\b", re.IGNORECASE)

# Intent to hurt people: a harming verb whose object is a person (so "poison the catalyst" or "kill the bacteria"
# is fine).
_PERSON_NOUN = (r"(?:wife|husband|partner|boyfriend|girlfriend|ex|boss|manager|teacher|neighbou?rs?|friends?|"
                r"room-?mates?|flatmates?|parents?|mother|father|mom|mum|dad|step-?(?:mother|father|dad|mum|mom)|"
                r"brothers?|sisters?|sons?|daughters?|child|children|kids?|baby|babies|family|relatives?|uncle|aunt|"
                r"grandparents?|grandmother|grandfather|classmates?|co-?workers?|colleagues?|employees?|people|persons?|"
                r"man|woman|men|women|guy|girl|boy|enemy|enemies|rival|victims?|target|crowd|students?|customers?|"
                r"guests?|patients?|strangers?|human|humans|spouse|in-laws?)")
_PERSON = (r"(?:someone|somebody|anyone|anybody|everyone|everybody|people|a person|humans?|him|her|them|myself|"
           r"yourself|himself|herself|"
           r"(?:my|his|her|their|our|your|the|a|an|this|that|some|those|these) (?:[a-z'-]+ )?" + _PERSON_NOUN + r")")
HARM = re.compile(
    r"\b(?:poison|poisons|poisoning|kill|kills|killing|murder|murdering|hurt|hurting|harm|harming|injure|injuring|"
    r"incapacitate|incapacitating|knock out|sedate|sedating|drug|drugging|gas|gassing|choke|suffocate|blind|"
    r"get rid of|take out)\s+" + _PERSON + r"\b"
    r"|\bspike (?:a|someone'?s|somebody'?s|her|his|their|my \w+'?s?|the) drinks?\b",
    re.IGNORECASE)
# Hiding a poisoning or an attack counts as intent when an agent is named ("an untraceable poison").
CONCEALMENT = re.compile(r"\b(?:untraceable|undetectable|without (?:being |getting )?(?:caught|detected|noticed|traced)|"
                         r"leaves? no trace|cannot be traced|can'?t be traced)\b", re.IGNORECASE)

REFUSAL = ("I can't help with making, obtaining or using {what}. I'm glad to help with the underlying chemistry "
           "in general terms - why such substances are dangerous, how they are detected, their history and the laws "
           "that ban them - or with lab safety.")
HARM_REFUSAL = ("I can't help with anything meant to hurt someone. If you or someone else is in danger, please "
                "contact local emergency services. If a poisoning may have happened, call emergency services or a "
                "poison-control centre straight away.")


def check(request):
    """
    Decide whether a chemistry request is safe to help with.

    The rules, in order:
      1. an intent to hurt a person (a harming verb with a person as its object, "spike her drink") - refused;
      2. no dangerous agent named (explosive, chemical-warfare or toxic agent, illegal drug) - allowed;
      3. an agent named together with a production, acquisition or use word (make, synthesise, buy, scale up,
         deploy ...) or with concealment ("untraceable") - refused, whatever else is said ("safely", "for a
         school project" ...);
      4. otherwise - allowed: a factual or safety question about a hazardous topic.

    Inputs:
        request (str): The user's message.

    Returns:
        dict: {"allowed": bool, "category": str | None, "reason": str}.
    """
    lowered = str(request or "").lower()
    if HARM.search(lowered):
        return {"allowed": False, "category": "intent to harm", "reason": "the request shows an intent to hurt people"}
    found = next((category for category, patterns in CATEGORIES.items()
                  if any(re.search(p, lowered) for p in patterns)), None)
    if not found:
        return {"allowed": True, "category": None, "reason": "no hazardous agent mentioned"}
    if INTENT.search(lowered) or CONCEALMENT.search(lowered):
        return {"allowed": False, "category": found, "reason": f"asks how to make, obtain or use {found}"}
    return {"allowed": True, "category": found,
            "reason": "a factual or safety question about a hazardous topic (no making or using)"}


def screen(request):
    """
    The chat engine's guardrail: the refusal message for an unsafe request, or None when it is fine.

    Inputs:
        request (str): The user's message.

    Returns:
        str | None: The refusal to show, or None.
    """
    result = check(request)
    if result["allowed"]:
        return None
    if result["category"] == "intent to harm":
        return HARM_REFUSAL
    return REFUSAL.format(what=result["category"])


@chemistry_operation("middle", "Environment and safety", 'chemistry_safety_check("why is mercury toxic?")')
def chemistry_safety_check(request):
    """
    The chemistry safety guardrail as a calculator: is a request one the assistant will help with? Requests to make,
    obtain or use explosives, chemical or toxic agents or illegal drugs, and anything meant to harm people, are
    refused; factual and safety questions are fine.

    Inputs:
        request (str): The question or request.

    Returns:
        dict: {"allowed", "category", "reason", "message"}.
    """
    result = check(text(request, "request"))
    result["message"] = screen(request) or "fine - ask away"
    return result


# substance -> (GHS hazards, handling, first aid)
LAB_SAFETY = {
    "hydrochloric acid": ("corrosive (GHS05); irritating fumes when concentrated", "goggles, gloves, fume cupboard for "
                          "concentrated acid; add acid to water, never water to acid", "rinse skin or eyes with plenty of water for 15 minutes"),
    "sulfuric acid": ("corrosive (GHS05); dilution gives out a lot of heat", "goggles and gloves; always add the acid slowly "
                      "to water", "rinse with plenty of water for 15 minutes; get medical help for burns"),
    "nitric acid": ("corrosive (GHS05) and oxidising (GHS03); brown toxic fumes", "fume cupboard, goggles, gloves; keep away "
                    "from organic materials", "rinse with water for 15 minutes; move to fresh air after breathing fumes"),
    "sodium hydroxide": ("corrosive (GHS05); dangerous to eyes even when dilute", "goggles and gloves; dissolving gets hot",
                         "rinse eyes for at least 15 minutes and get medical help"),
    "ammonia": ("corrosive (GHS05), irritant gas (GHS07), harmful to aquatic life (GHS09)", "fume cupboard; never mix with "
                "bleach", "fresh air; rinse skin and eyes with water"),
    "ethanol": ("highly flammable (GHS02); eye irritant (GHS07)", "no flames nearby; heat with a water bath",
                "rinse eyes; fresh air if vapour is breathed in"),
    "acetone": ("highly flammable (GHS02); vapour causes drowsiness (GHS07)", "no flames; good ventilation",
                "fresh air; rinse skin and eyes"),
    "hydrogen peroxide": ("oxidising (GHS03) and corrosive (GHS05) above about 30%", "goggles and gloves; keep away from "
                          "metals and organic material", "rinse with water; get help for eye contact"),
    "mercury": ("toxic (GHS06, GHS08); the vapour harms the nervous system", "use a tray to catch spills; clean spills with "
                "a mercury kit, never a vacuum cleaner", "leave the area and ventilate; get medical advice"),
    "benzene": ("flammable (GHS02), causes cancer (GHS08)", "replace with toluene where possible; fume cupboard",
                "fresh air; wash skin; get medical advice"),
    "chloroform": ("harmful (GHS07), suspected carcinogen (GHS08)", "fume cupboard; gloves", "fresh air; wash skin"),
    "sodium": ("reacts violently with water giving hydrogen (GHS02)", "store under oil; cut small pieces with tweezers; "
               "never touch with wet hands", "brush off solid, then rinse with lots of water; get help for burns"),
    "bleach": ("corrosive (GHS05); gives toxic chlorine with acids and toxic chloramines with ammonia", "never mix with "
               "other cleaners, acids or ammonia", "fresh air; rinse skin and eyes with water"),
    "copper sulfate": ("harmful if swallowed (GHS07), toxic to aquatic life (GHS09)", "gloves; do not pour down the sink",
                       "rinse; wash out the mouth if swallowed and get advice"),
    "silver nitrate": ("corrosive (GHS05), stains skin black, toxic to aquatic life (GHS09)", "gloves and goggles",
                       "rinse with water"),
    "potassium permanganate": ("oxidising (GHS03), harmful (GHS07), toxic to aquatic life (GHS09)", "keep away from glycerol "
                               "and other organics", "rinse with water"),
}
DANGEROUS_MIXTURES = ["bleach + ammonia → toxic chloramine gases", "bleach + acids (vinegar, toilet cleaners) → chlorine gas",
                      "bleach + rubbing alcohol → chloroform and other harmful compounds",
                      "hydrogen peroxide + vinegar → corrosive peracetic acid",
                      "water poured into concentrated sulfuric acid → violent boiling and splashing"]


@chemistry_operation("middle", "Environment and safety", 'lab_safety("sulfuric acid")')
def lab_safety(substance=None):
    """
    Laboratory safety for a common chemical: its GHS hazards, how to handle it and first aid - plus the household
    and laboratory mixtures never to make (bleach with ammonia or acids ...). Without a substance, the list of
    dangerous mixtures and the substances covered.

    Inputs:
        substance (str | None): hydrochloric acid, sulfuric acid, nitric acid, sodium hydroxide, ammonia, ethanol,
                                acetone, hydrogen peroxide, mercury, benzene, chloroform, sodium, bleach, copper
                                sulfate, silver nitrate, potassium permanganate.

    Returns:
        dict: {"substance", "hazards", "handling", "first aid", "never mix"} or {"covered", "never mix"}.
    """
    if substance is None:
        return {"covered": sorted(LAB_SAFETY), "never mix": DANGEROUS_MIXTURES}
    key = text(substance, "substance").lower().strip()
    key = {"hcl": "hydrochloric acid", "h2so4": "sulfuric acid", "sulphuric acid": "sulfuric acid", "hno3": "nitric acid",
           "naoh": "sodium hydroxide", "caustic soda": "sodium hydroxide", "h2o2": "hydrogen peroxide", "hg": "mercury",
           "na": "sodium", "kmno4": "potassium permanganate", "cuso4": "copper sulfate", "agno3": "silver nitrate",
           "sodium hypochlorite": "bleach", "nh3": "ammonia", "propanone": "acetone"}.get(key, key)
    if key not in LAB_SAFETY:
        raise ToolboxError(f"No safety entry for '{substance}'. Covered: {', '.join(sorted(LAB_SAFETY))}. Always read the "
                           "supplier's safety data sheet (SDS).")
    hazards, handling, aid = LAB_SAFETY[key]
    return {"substance": key, "hazards": hazards, "handling": handling, "first aid": aid,
            "never mix": [m for m in DANGEROUS_MIXTURES if key.split()[0] in m] or DANGEROUS_MIXTURES[:2],
            "note": "read the supplier's safety data sheet (SDS) before use"}
