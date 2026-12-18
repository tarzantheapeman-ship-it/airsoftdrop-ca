#!/usr/bin/env python3
"""
AirsoftDrop CA — Canadian airsoft deal feed updater.

Refreshes data/deals.json from:
  1. Public Shopify collection/catalog JSON endpoints (Trigger Airsoft, BlackBlitz Airsoft,
     Gear Up Airsoft, Spades Tactical, 007 Airsoft, DSG Airsoft, Niagara Quartermaster,
     Maple Airsoft Supply, District Airsoft, DMZ Canada, Airsoft Assault)
  2. Public WooCommerce Store API v1 endpoints (Taktik Airsoft)
  3. Server-rendered OpenCart specials pages (Andy's Airsoft)
  4. Server-rendered osCommerce specials pages (Airsoft Depot)
  5. Server-rendered Shift4Shop sale pages (Toronto Airsoft)
  6. Optional affiliate/partner CSV feeds via --csv

Uses Python 3 standard library only (no third-party packages required).
Respects HTTP errors cleanly and never attempts to bypass anti-bot protections.
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import html as htmllib
import json
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CONFIG = ROOT / "scripts" / "sources.json"
DEFAULT_OUTPUT = ROOT / "data" / "deals.json"
USER_AGENT = "AirsoftDropCA/1.0 (+https://airsoftdrop.ca; deal-aggregator)"

KNOWN_BRANDS: list[str] = [
    "G&G Armament", "G&G", "VFC", "Umarex", "Krytac", "Tokyo Marui", "Arcturus",
    "LCT", "E&L", "E&C", "CYMA", "KWA", "WE-Tech", "WE Tech", "Action Army",
    "Acetech", "PTS", "Maple Leaf", "Maple Armouries", "Maple Airsoft Supply",
    "Raven Evolution", "Raven", "Gate", "Perun", "Maxx Model", "Maxx",
    "Condor", "EmersonGear", "Emerson", "WADSN", "BLS", "Silverback", "GHK",
    "ICS", "Classic Army", "Double Eagle", "Specna Arms", "ASG", "KJ Works",
    "KJW", "Nuprol", "Valken", "Matrix", "Lancer Tactical", "PolarStar",
    "Wolverine", "Lonex", "SHS", "ZCI", "Prometheus", "LayLax", "Modify",
    "Novritsch", "S&T", "Ares", "Amoeba", "Cybergun", "Puff Dino", "Enola Gaye",
    "FMA", "TMC", "Mechanix", "Pyramex", "ESS", "Revision", "OneTigris",
    "Amomax", "Cytac", "Holosun", "Vortex", "Vector Optics", "Guarder",
    "CowCow", "AIP", "5KU", "Wii Tech", "Retro Arms", "SRC", "Army Armament",
    "Well", "JG", "Snow Wolf", "King Arms", "G&P", "HFC", "KWC", "Wingun",
    "Maruyama", "APFG", "Poseidon", "4UAD", "Unicorn", "Delta Mike", "WOSport",
    "Kydex", "BB Bastard", "AD Custom", "Double Bell", "Evolution", "Lancer",
    "Tapp Airsoft", "Amped Airsoft", "Redline", "SpeedQB", "Dye", "Bunker Kings",
    "Sotac", "Holy Warrior", "Evolution Gear", "Olight", "Streamlight", "SureFire",
    "Magpul", "Ferro Concepts", "Spiritus", "Haley Strategic", "Rothco", "5.11",
    "Helikon-Tex", "Mechanix Wear", "ESKI", "Titan", "Tenergy", "SkyRC", "Gens Ace",
    "Turnigy", "Matrix", "EF", "Elite Force", "HK", "Heckler & Koch", "SIG Air",
    "Sig Sauer", "EMG", "AW Custom", "Armorer Works", "Salient Arms", "STI",
    "Secutor", "KLI", "B&T", "H&K", "Boneyard", "PDI", "Madbull", "Angel Custom",
    "Nine Ball", "Deep Fire", "Systema", "Crosman", "Tornado"
]

BRAND_ALIASES: dict[str, str] = {
    "g&g armament": "G&G",
    "g & g": "G&G",
    "gg": "G&G",
    "we tech": "WE-Tech",
    "we": "WE-Tech",
    "e & l": "E&L",
    "e & c": "E&C",
    "e&c airsoft": "E&C",
    "acetech": "Acetech",
    "aceteck": "Acetech",
    "kjw": "KJ Works",
    "kj works": "KJ Works",
    "emersongear": "EmersonGear",
    "emerson": "EmersonGear",
    "emerson gear": "EmersonGear",
    "raven": "Raven Evolution",
    "raven evolution": "Raven Evolution",
    "maple airsoft supply": "Maple Armouries",
    "maple armouries": "Maple Armouries",
    "tm": "Tokyo Marui",
    "tokyo marui": "Tokyo Marui",
    "cyma": "CYMA",
    "vfc": "VFC",
    "krytac": "Krytac",
    "lct": "LCT",
    "kwa": "KWA",
    "pts": "PTS",
    "pts syndicate": "PTS",
    "wadsn": "WADSN",
    "bls": "BLS",
    "asg": "ASG",
    "ghk": "GHK",
    "ics": "ICS",
    "src": "SRC",
    "fma": "FMA",
    "tmc": "TMC",
    "shs": "SHS",
    "zci": "ZCI",
    "aip": "AIP",
    "5ku": "5KU",
    "s&t": "S&T",
    "g&p": "G&P",
    "hfc": "HFC",
    "kwc": "KWC",
    "ef": "Elite Force",
    "elite force": "Elite Force",
    "aw custom": "AW Custom",
    "armorer works": "AW Custom",
    "mechanix": "Mechanix Wear",
    "mechanix wear": "Mechanix Wear",
    "maxx": "Maxx Model",
    "maxx model": "Maxx Model",
    "wosport": "WOSport",
    "condor outdoor": "Condor",
    "condor": "Condor",
    "enola gaye": "Enola Gaye",
    "eg": "Enola Gaye",
    "onetigris": "OneTigris",
    "polarstar": "PolarStar",
    "wolverine airsoft": "Wolverine",
    "wolverine": "Wolverine",
    "army armament": "Army Armament",
    "double eagle": "Double Eagle",
    "double bell": "Double Bell",
    "classic army": "Classic Army",
    "specna arms": "Specna Arms",
    "action army": "Action Army",
    "lancer tactical": "Lancer Tactical",
    "lancer": "Lancer Tactical",
    "maple leaf": "Maple Leaf",
    "retro arms": "Retro Arms",
    "vector optics": "Vector Optics",
    "holy warrior": "Holy Warrior",
    "evolution gear": "Evolution Gear",
    "delta mike": "Delta Mike",
    "delta mike face pro": "Delta Mike",
    "puff dino": "Puff Dino",
    "skyrc": "SkyRC",
    "laylax": "LayLax",
    "cowcow": "CowCow",
    "silverback": "Silverback",
    "silverback airsoft": "Silverback",
    "sig air": "SIG Air",
    "umarex": "Umarex",
    "gearup airsoft": "Gear Up Airsoft",
    "ad custom": "AD Custom",
    "arcturus": "Arcturus",
    "gate": "Gate",
    "perun": "Perun",
}

GENERIC_VENDOR_NAMES = {
    "", "unknown", "other", "default", "misc", "n/a", "unbranded",
    "trigger airsoft", "blackblitz airsoft", "blackblitz", "gear up airsoft",
    "gearup airsoft", "spades tactical", "007 airsoft", "007 airsoft ltd.",
    "dsg airsoft", "niagara quartermaster", "district airsoft", "dmz canada",
    "dmz paintball & airsoft", "airsoft assault", "taktik airsoft",
    "andy's airsoft", "airsoft depot", "toronto airsoft",
    "replica airguns", "airsoft parts canada",
}


def normalize_brand(raw_brand: str, title: str, fallback_retailer: str, extra_brands: list[str] | None = None) -> str:
    cleaned = re.sub(r"[®™]", "", (raw_brand or "")).strip()
    low = cleaned.lower()

    # If vendor is generic or matches retailer name, try extracting real brand from title
    if low in GENERIC_VENDOR_NAMES or low == fallback_retailer.lower():
        candidates = sorted(set(KNOWN_BRANDS + (extra_brands or [])), key=len, reverse=True)
        title_low = title.lower()
        for kb in candidates:
            kbl = kb.lower()
            if re.search(rf"(?:^|[\s\-\(\[/]){re.escape(kbl)}(?:$|[\s\-\)\]/,:])", title_low):
                cleaned = kb
                low = kbl
                break
        if low in GENERIC_VENDOR_NAMES and cleaned.lower() in ("", "unknown", "other", "default", "misc", "n/a"):
            cleaned = fallback_retailer
            low = cleaned.lower()

    if low in BRAND_ALIASES:
        return BRAND_ALIASES[low]
    # Clean all-caps single words if long, keep short acronyms like VFC, LCT, PTS
    if cleaned.isupper() and len(cleaned) > 5:
        return cleaned.title()
    return cleaned or fallback_retailer


def slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:72]


# Order matters! Check consumables, mags, tech parts, optics, gear BEFORE complete guns
# so "M4 Mid-Cap Magazine" or "G17 Kydex Holster" never lands in AEG Rifles / GBB & Pistols.
MAG_BB_KW = (
    "magazine", " mag ", " mag,", " mags", "mid-cap", "midcap", "hi-cap", "hicap",
    "high-cap", "low-cap", "lowcap", "real-cap", "drum mag", "box mag", "stanag",
    "epm1", "epm ", "pmag", "speedloader", "speed loader", "bb loader", "odin",
    "bio bb", "tracer bb", "airsoft bb", "0.20g", "0.25g", "0.28g", "0.30g",
    "0.32g", "0.36g", "0.40g", "0.43g", "0.45g", "0.48g", " bbs", "green gas",
    "red gas", "black gas", "propane adapter", "co2 cartridge", "co2 bulb",
    "12g co2", "shell ", "shotshell", "shotgun shell", "magwell", "mag coupler",
    "baseplate", "base plate", "feed lip", "gas route", "follower", "fill valve",
    "output valve", "magazine lip", "spare mag",
)

OPTICS_TRACER_KW = (
    "red dot", "reflex sight", "holographic", "eotech", "exps", "xps", "t1 ", "t2 ",
    "rmr", "sro", "acro", "lpvo", "riflescope", "rifle scope", "optic", "scope",
    "magnifier", "tracer", "acetech", "bifrost", "brighter c", "lighter bt",
    "blaster", "spitfire", "auramist", "mock suppressor", "silencer", "suppressor",
    "peq-15", "peq15", "dbal", "ngal", "perst", "weapon light", "weaponlight",
    "flashlight", "tactical light", "scout light", "m300", "m600", "m952", "x300",
    "tlr-1", "sbal", "wml", "laser", "lens protector", "killflash", "riser mount",
    "scope mount", "cantilever", "flip-up sight", "iron sight", "buis", "pressure switch",
)

GEAR_KW = (
    "plate carrier", "chest rig", "tactical vest", "jpc", "fcpc", "avs", "cummerbund",
    "battle belt", "war belt", "duty belt", "riggers belt", "inner belt", "molle",
    "pouch", "dump pouch", "mag pouch", "admin pouch", "ifak", "hydration pack",
    "flatpack", "backpack", "assault pack", "gun bag", "rifle bag", "pistol bag",
    "gear bag", "range bag", "carry bag", "gun case", "hard case", "pistol case",
    "rifle case", "holster", "kydex", "drop leg", "thigh rig", "sling", "ms3",
    "2-point", "single point", "goggle", "eye pro", "eyepro", "shooting glasses",
    "mesh mask", "half mask", "full face mask", "paintball mask", "dye i4", "dye i5",
    "balaclava", "neck gaiter", "helmet", "fast helmet", "bump helmet", "helmet cover",
    "ear pro", "headset", "comtac", "ptt", "radio", "gloves", "mechanix", "knee pad",
    "elbow pad", "bdu", "combat shirt", "combat pant", "tactical pant", "boonie",
    "cap", "jacket", "shemagh", "ghillie", "boots", "patch", "morale patch",
    "dead rag", "hit rag", "armband", "lanyard", "belt", "vest", "carrier",
)

TECH_BATTERY_KW = (
    "lipo", "li-po", "li-ion", "liion", "nimh", "7.4v", "11.1v", "9.6v",
    "battery", "charger", "balance charger", "lipo bag", "lipo safe", "deans",
    "tamiya", "xt60", "mosfet", "etu", "perun", "gate titan", "gate aster",
    "jefftron", "leviathan", "hop-up", "hop up", "hopup", "bucking", "nub",
    "inner barrel", "tightbore", "6.01mm", "6.02mm", "6.03mm", "6.05mm",
    "gearbox", "gear set", "gearset", "13:1", "16:1", "18:1", "dsg", "ssg",
    "piston", "piston head", "cylinder", "cylinder head", "air nozzle", "nozzle",
    "tappet", "spring guide", "aeg spring", "m90", "m100", "m110", "m120", "m130",
    "motor", "brushless", "high torque", "pinion", "bushing", "bearing", "shim",
    "selector plate", "trigger board", "wiring", "switch assembly", "anti-reversal",
    "blowback unit", "bbu", "recoil spring", "hammer spring", "loading nozzle",
    "rocket valve", "npas", "short stroke", "guide rod", "sear", "disconnector",
    "chronograph", "chrono", "cut-off lever", "cut off lever", "cutoff lever",
    "valve lock", "knocker", "firing pin", "o-ring", "oring", "gasket", "seal",
    "buffer spring", "return spring", "recoil rod", "spring set", "bolt carrier",
)

HPA_PART_KW = (
    "hpa engine", "hpa tank", "hpa regulator", "hpa line", "hpa hose", "hpa tap",
    "hpa adapter", "m4 adapter", "polarstar", "f2 ", "jack ", "kythera", "fusion engine",
    "wolverine inferno", "reaper", "storm regulator", "redline sfr", "mini sfr",
    "air rig", "carbon tank", "48/3000", "68/4500", "fcu", "mancraft", "mtw",
)

EXTERNAL_PART_KW = (
    "handguard", "rail system", "m-lok", "mlok", "keymod", "ris ", "ras ",
    "outer barrel", "barrel extension", "flash hider", "muzzle brake", "compensator",
    "tracer adapter", "thread adapter", "buttstock", "ctr stock", "crane stock",
    "pdw stock", "buffer tube", "stock tube", "folding stock", "motor grip",
    "pistol grip", "vertical grip", "angled grip", "foregrip", "handstop",
    "charging handle", "dust cover", "bolt catch", "mag catch", "mag release",
    "trigger guard", "sling mount", "qd mount", "bipod", "rail cover", "rail panel",
    "receiver", "upper receiver", "lower receiver", "outer slide", "complete frame",
    "grip panel", "flared magwell", "thumb rest", "thumb stopper", "cocking handle",
    "silicone oil", "lube", "grease", "tool", "wrench", "smoke grenade",
    "thunder b", "cyclone grenade", "tornado grenade", "pyro", "40mm grenade",
    "40mm shower", "taginn", "target", "boneyard part", "body pin",
    "conversion kit", "carbine kit", "kit for", "adapter for", "mount for",
    "front sight", "rear sight", "trigger for", "hammer for", "slide for",
    "frame for", "stock for", "grip for", "rail for", "barrel for", "lever for",
    "stop for", "catch for", "button for", "screw", "pin set", "spacer",
)

SNIPER_KW = (
    "sniper rifle", "bolt action", "bolt-action", "vsr-10", "vsr10", "ssg10",
    "ssg24", "ssg96", "srs-a2", "srs-a1", "silverback srs", "tac-41", "tac41", "l96", "mb01", "mb03",
    "m24 ", "m40a3", "bar-10", "bar10", "striker as01", "striker as02", "as01",
    "as02", "as03", "svd dragunov", "kar98k", "m1903", "basr",
)

GBB_PISTOL_KW = (
    "gbbr", "gbbp", "gbb ", "gas blowback", "gas blow back", "co2 blowback",
    "co2 pistol", "non-blowback", "nbb", "hi-capa", "hicapa", "hi capa",
    "aap-01", "aap01", "glock", "g17", "g18c", "g19", "g34", "g45",
    "m1911", "1911", "meu ", "m9 ", "m92", "m9a3", "p226", "p320", "m17", "m18",
    "usp ", "hk45", "vp9", "fnx-45", "cz p-09", "p-09", "shadow 2",
    "beretta", "desert eagle", "deagle", "revolver", "dan wesson", "chiappa",
    "pistol", "sidearm", "tp22", "mk23", "luger", "makarov", "tt-33", "pit viper",
    "combat master", "sand viper", "john wick", "capa",
)

AEG_KW = (
    " aeg", "aeg ", "aeg)", "(aeg", "ebb ", "recoil shock", "ngrs", "electric rifle",
    "airsoft rifle", "carbine", "cqb ", "pdw ", "smg", "lmg", "m249", "m60 ",
    "rpk", "mk18", "m4a1", "m4 ", "m16", "hk416", "416d", "416a5", "mp5", "mp7",
    "mp9", "p90", "ump", "vector", "scorpion evo", "arp9", "arp556", "cm16",
    "gc16", "tr16", "rk74", "ak74", "ak-74", "ak47", "ak-47", "akm", "ak12",
    "aks74", "pp-19", "vityaz", "bizon", "scar-l", "scar-h", "g36", "aug ",
    "famas", "fal ", "g3 ", "sr25", "sr-25", "m14 ", "dmr ", "sig mcx", "mcx ",
    "mpx ", "galil", "tar-21", "tavor", "thompson", "m1a1", "sten", "ppsh",
    "shotgun", "m870", "m8870", "breacher", "tri-shot",
    "grenade launcher", "m203", "m320", "m79",
)

# Titles with "for M4 / for Glock / for AAP-01 / for Hi-Capa / for V2" are almost always parts/accessories
COMPAT_FOR_RE = re.compile(
    r"\bfor\s+(?:tm|tokyo marui|vfc|we|ghk|kwa|g&g|ics|lct|cyma|umarex|marui|wa|ksc|kjw|kj works|aeg|gbb|gbbr|m4|ar-?15|ak|glock|g17|g18|g19|g34|g-series|hi-?capa|aap-?01|1911|m1911|p226|p320|mp5|mp7|mp9|p90|vsr|srs|tac-?41|hk416|416|scar|v2|v3|ver\.?\s*[23]|mws|mtw|xgm|pistol|rifle|sniper|shotgun)",
    re.I,
)

PART_WORD_RE = re.compile(
    r"\b(slide|frame|barrel|nozzle|hammer|trigger|spring|kit|grip|sight|mount|holster|mag|magazine|valve|seal|o-ring|gasket|bucking|adapter|rail|handguard|comp|compensator|magwell|baseplate|case|pouch|bag|plate|screw|pin|lever|catch|release|safety|housing|rod|plug|bushing|set|stopper|knocker|sear|piston|cylinder|gearbox|motor|mosfet|etu|battery|charger|sling|vest|belt|helmet|goggle|mask|glove|patch|scope|optic|tracer|suppressor|silencer|flash hider|stock|buffer|tube|receiver|cover|panel|rail|bipod|shell|bb|bbs|gas|lube|oil|grease|tool|wrench|grenade|smoke|target|upgrade|replacement|spare)\b",
    re.I,
)


def is_part_or_accessory(low: str) -> bool:
    """Detect non-gun accessories/parts even when they name a gun platform."""
    if COMPAT_FOR_RE.search(low):
        return True
    if any(kw in low for kw in MAG_BB_KW):
        return True
    if any(kw in low for kw in OPTICS_TRACER_KW):
        return True
    if any(kw in low for kw in GEAR_KW):
        return True
    if any(kw in low for kw in TECH_BATTERY_KW):
        if not re.search(r"\b(aeg|gbbr|airsoft rifle|airsoft pistol|carbine|sniper rifle|shotgun|mtw)\b", low):
            return True
    if any(kw in low for kw in EXTERNAL_PART_KW):
        if not re.search(r"\b(aeg|gbbr|gbb pistol|airsoft rifle|airsoft pistol|carbine|sniper rifle|shotgun|mtw)\b", low):
            return True
    return False


def classify_item(title: str, extra_text: str, regular_price: float = 0.0) -> tuple[str, bool]:
    """Return (category, is_replica_gun)."""
    t = f" {title.lower()} "
    blob = f" {title.lower()} {extra_text.lower()} "

    # 1. Strong non-gun signals in title first
    if any(kw in t for kw in MAG_BB_KW):
        return ("Magazines & BBs", False)
    if any(kw in t for kw in GEAR_KW):
        if not re.search(r"\b(aeg|gbbr|airsoft rifle|airsoft pistol|sniper rifle)\b", t):
            return ("Tactical Gear", False)
    if any(kw in t for kw in OPTICS_TRACER_KW):
        if not re.search(r"\b(aeg|gbbr|gbb pistol|sniper rifle|airsoft rifle|airsoft pistol|carbine)\b", t):
            return ("Optics & Tracers", False)

    # 2. Compatibility phrases ("... for M4 / for AAP-01 / for V2") -> part/tech/gear, never a complete gun
    if COMPAT_FOR_RE.search(t):
        if any(kw in t for kw in HPA_PART_KW):
            return ("HPA & Snipers", False)
        if any(kw in t for kw in TECH_BATTERY_KW):
            return ("Batteries & Tech", False)
        if any(kw in t for kw in OPTICS_TRACER_KW):
            return ("Optics & Tracers", False)
        if any(kw in t for kw in GEAR_KW):
            return ("Tactical Gear", False)
        return ("Parts & Accessories", False)

    # 3. HPA systems & bolt-action snipers
    if any(kw in t for kw in ("mtw", "hpa rifle", "hpa build", "nexxus", "wolverine mtw")) and not any(p in t for p in ("adapter", "line", "hose", "tank", "regulator", "valve", "rail", "stock", "grip", "trigger")):
        return ("HPA & Snipers", regular_price >= 150)
    if any(kw in t for kw in HPA_PART_KW):
        return ("HPA & Snipers", False)
    if any(kw in t for kw in SNIPER_KW) and not PART_WORD_RE.search(t):
        return ("HPA & Snipers", regular_price >= 90)

    # 4. Tech & Batteries / External Parts (check before guns)
    is_explicit_gun = bool(re.search(r"\b(aeg|gbbr|gbbp|gbb|nbb|ebb|ngrs|airsoft rifle|airsoft pistol|carbine|sniper rifle|shotgun|submachine gun|smg|pdw|lmg|revolver|blowback pistol|bolt action|bolt-action)\b", t))
    if any(kw in t for kw in TECH_BATTERY_KW) and (not is_explicit_gun or regular_price < 90):
        return ("Batteries & Tech", False)
    if any(kw in t for kw in EXTERNAL_PART_KW) and (not is_explicit_gun or regular_price < 90 or "conversion kit" in t or "kit" in t):
        return ("Parts & Accessories", False)

    # 5. Complete GBB / CO2 / Pistols (including GBBRs) — require realistic gun price (>= $75 regular) and not a part
    if regular_price >= 75 and any(kw in t for kw in ("gbbr", "gbbp", "gbb ", "gas blowback", "gas blow back", "co2 blowback", "co2 pistol", "non-blowback", "revolver", "pistol", "hi-capa", "hicapa", "hi capa", "aap-01", "aap01", "pit viper", "combat master", "sand viper", "mk23", "deagle", "desert eagle")):
        if not PART_WORD_RE.search(t):
            return ("GBB & Pistols", True)
        if re.search(r"\b(gbbr|gbbp|gbb|gas blowback|co2 blowback|blowback pistol|airsoft pistol)\b", t) and not re.search(r"\b(slide|frame|kit|barrel|nozzle|trigger|hammer|sight|mount|holster|mag|magazine|valve|bag|case|pouch|grip|stopper|comp|compensator|magwell|rail|stock)\b", t):
            return ("GBB & Pistols", True)

    # 6. Complete AEG Rifles / SMGs / Shotguns — require realistic gun price (>= $90 regular)
    if regular_price >= 90 and any(kw in t for kw in AEG_KW):
        if not PART_WORD_RE.search(t):
            return ("AEG Rifles", True)
        if re.search(r"\b(aeg|airsoft rifle|carbine|shotgun|grenade launcher)\b", t) and not re.search(r"\b(spring|motor|barrel|gearbox|piston|nozzle|mag|magazine|stock|handguard|rail|receiver|kit|adapter|connector|battery|charger|sight|mount|bag|case|pouch|sling|grip|trigger guard|lever|valve)\b", t):
            return ("AEG Rifles", True)

    # 7. Fall back to full blob (product_type + tags) for ambiguous titles
    if any(kw in blob for kw in MAG_BB_KW):
        return ("Magazines & BBs", False)
    if any(kw in blob for kw in OPTICS_TRACER_KW):
        return ("Optics & Tracers", False)
    if any(kw in blob for kw in GEAR_KW):
        return ("Tactical Gear", False)
    if any(kw in blob for kw in TECH_BATTERY_KW):
        return ("Batteries & Tech", False)
    if any(kw in blob for kw in HPA_PART_KW):
        return ("HPA & Snipers", False)
    if regular_price >= 85 and any(kw in blob for kw in ("gbb", "gas pistol", "co2 pistol", "handgun", "pistols")):
        if not is_part_or_accessory(t) and not PART_WORD_RE.search(t):
            return ("GBB & Pistols", True)
    if regular_price >= 110 and any(kw in blob for kw in ("electric rifle", "aeg", "rifles", "submachine", "shotguns")):
        if not is_part_or_accessory(t) and not PART_WORD_RE.search(t):
            return ("AEG Rifles", True)

    return ("Parts & Accessories", False)


def extract_power_source(blob: str, category: str) -> str | None:
    low = f" {blob.lower()} "
    if any(k in low for k in (" hpa", "hpa ", "polarstar", "wolverine", "mtw", "kythera", "redline", "mancraft")):
        return "HPA"
    if re.search(r"\bco-?2\b", low):
        return "CO2"
    if re.search(r"\b(gbbr|gbbp|gbb|gas blowback|gas blow back|green gas|non-blowback|nbb|gas pistol|gas rifle)\b", low):
        return "GBB / Gas"
    if re.search(r"\b(aeg|ebb|ngrs|recoil shock|electric rifle|lipo|li-po|nimh|mosfet|etu|gearbox)\b", low):
        return "AEG"
    if re.search(r"\b(bolt action|bolt-action|spring|tri-shot|vsr-?10|bar-?10|tac-?41|srs-?a2|l96)\b", low):
        return "Spring"
    if category == "AEG Rifles":
        return "AEG"
    return None


def extract_platform(blob: str) -> str | None:
    low = f" {blob.lower()} "
    if re.search(r"\b(hk416|416d|416a5|416c|hk417|417)\b", low):
        return "HK416"
    if re.search(r"\b(hi-?capa|hi capa|2011|pit viper|combat master|sand viper)\b", low):
        return "Hi-Capa"
    if re.search(r"\b(glock|g17|g18c|g19|g34|g45|g-series|g series|aap-?01)\b", low):
        return "Glock"
    if re.search(r"\b(mp5|mp7|mp9|p90|ump|kriss vector|vector|scorpion evo|arp9|arp556|mpx|pp-?19|vityaz|bizon|smg|pdw)\b", low):
        return "MP5 / SMG"
    if re.search(r"\b(ak-?47|ak-?74|akm|aks-?74|ak-?12|rk74|rpk|ak|elak\w*)\b", low):
        return "AK"
    if re.search(r"\b(vsr-?10|sniper|dmr|sr-?25|m14|m24|l96|srs-?a2|tac-?41|svd|m110|ssg10|kar98k)\b", low):
        return "Sniper / DMR"
    if re.search(r"\b(m?1911|meu|p226|p320|m17|m18|sig mcx|mcx|sig sauer)\b", low):
        return "1911 / SIG"
    if re.search(r"\b(m4|m4a1|m16|ar-?15|mk18|cm16|gc16|tr16|stanag|mtw)\b", low):
        return "M4 / AR-15"
    return None


def extract_fps(text: str) -> int | None:
    m = re.search(r"\b(\d{3})\s*(?:[-–/]\s*\d{3}\s*)?fps\b", text, re.I)
    if not m:
        return None
    val = int(m.group(1))
    return val if 180 <= val <= 550 else None


def extract_color(text: str) -> str | None:
    low = f" {text.lower()} "
    if any(k in low for k in ("multicam", "multi-cam", "mc ", "mcbk", "multicam black", "multicam tropic", "camo", "woodland", "m81", "cadpat", "atacs", "marpat", "aor1", "aor2")):
        return "MultiCam"
    if any(k in low for k in ("ranger green", "od green", "olive drab", " od ", "(od)", "- od", "foliage", "green")) and "green gas" not in low and "green tracer" not in low and "green laser" not in low and "green dot" not in low:
        return "OD / Ranger Green"
    if any(k in low for k in ("fde", "flat dark earth", "dark earth", "coyote", " tan", "tan ", "(tan)", "- tan", " de ", "(de)", "- de", "sand", "bronze", "khaki")):
        return "Tan / FDE"
    if any(k in low for k in ("two-tone", "two tone", "silver", "chrome", "gold", "stainless", "titanium", "grey", "gray", "wolf grey", "urban grey")):
        return "Two-Tone / Silver"
    if any(k in low for k in ("black", " bk ", "(bk)", "- bk", "blk", "matte black")):
        return "Black"
    return None


def extract_playstyle(blob: str, category: str, power: str | None, fps: int | None) -> str | None:
    low = f" {blob.lower()} "
    if category in ("Batteries & Tech", "Parts & Accessories"):
        return "Tech & Upgrade"
    if any(k in low for k in ("cqb", "pdw", "compact", "stubby", "short", "arp9", "mp5", "mp7", "mp9", "indoor", "speedqb", "tracer", "hi-capa", "aap-01")) or (fps is not None and fps <= 355):
        return "CQB / Indoor"
    if power == "GBB / Gas" and any(k in low for k in ("gbbr", "rifle", "carbine", "mws", "ghk", "vfc", "milsim", "recoil")):
        return "MilSim / GBBR"
    if category in ("AEG Rifles", "HPA & Snipers") or any(k in low for k in ("carbine", "spr", "dmr", "sniper", "lmg", "outdoor", "field", "long")):
        return "Outdoor / Field"
    return None


def is_full_metal(blob: str) -> bool:
    low = blob.lower()
    return any(k in low for k in ("full metal", "cnc", "steel", "billet", "aluminum", "aluminium", "7075", "6061", "forged"))


def has_mosfet(blob: str) -> bool:
    low = blob.lower()
    return any(k in low for k in ("mosfet", "etu", "perun", "gate titan", "gate aster", "aster", "optical trigger", "brushless", "ecs", "programmable", "hpa"))


def should_exclude(blob: str, global_excl: list[str], local_excl: list[str]) -> bool:
    low = blob.lower()
    return any(kw in low for kw in global_excl) or any(kw in low for kw in local_excl)


def apply_affiliate(url: str, retailer: str, templates: dict[str, str], extra_params: dict[str, str] | None = None) -> str:
    if extra_params:
        parsed = urllib.parse.urlparse(url)
        q = urllib.parse.parse_qs(parsed.query)
        for k, v in extra_params.items():
            q[k] = [v]
        url = urllib.parse.urlunparse(parsed._replace(query=urllib.parse.urlencode(q, doseq=True)))
    tpl = (templates or {}).get(retailer, "").strip()
    if tpl and "{url}" in tpl:
        return tpl.replace("{url}", urllib.parse.quote(url, safe=""))
    return url


def fetch_json(url: str, timeout: int = 18) -> Any:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8", "replace"))


def fetch_text(url: str, timeout: int = 20) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "text/html,application/xhtml+xml"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read().decode("utf-8", "replace")


def build_deal(
    *,
    retailer: str,
    raw_brand: str,
    raw_title: str,
    extra_text: str,
    sale: float,
    reg: float,
    disc: int,
    deal_type: str,
    in_stock: bool,
    final_sale: bool,
    image_url: str | None,
    product_url: str,
    cfg: dict[str, Any],
    affiliate_params: dict[str, str] | None = None,
    extra_brands: list[str] | None = None,
) -> dict[str, Any] | None:
    ca_brands = {b.lower() for b in cfg.get("canadianBrands", [])}
    templates = cfg.get("affiliateTemplates", {})

    title = re.sub(r"\s+", " ", htmllib.unescape(raw_title)).strip()
    title = re.sub(r"^(?:\*+SALE\*+|\[SALE\]|SALE\s*[-:|])\s*", "", title, flags=re.I).strip()
    if not title or len(title) < 3:
        return None

    brand = normalize_brand(raw_brand, title, retailer, extra_brands)
    # Strip duplicated brand prefix like "G&G - CM16 Raider"
    title = re.sub(rf"^{re.escape(brand)}\s*[-–:]\s*", "", title, flags=re.I).strip() or title

    blob = f"{brand} {title} {extra_text}"
    category, is_replica = classify_item(title, f"{brand} {extra_text}", reg)
    power = extract_power_source(blob, category)
    platform = extract_platform(blob)
    fps = extract_fps(blob)
    color = extract_color(title)
    playstyle = extract_playstyle(blob, category, power, fps)

    low_blob = blob.lower()
    effective_deal_type = deal_type
    if any(k in low_blob for k in ("boneyard", "refurbished", "consignment", "open box", "open-box", "as is", "as-is")):
        effective_deal_type = "Refurbished / Boneyard"
        final_sale = True
    elif any(k in low_blob for k in ("clearance", "closeout", "blowout", "liquidation")):
        effective_deal_type = "Clearance"
    if "final sale" in low_blob or "no returns" in low_blob:
        final_sale = True

    return {
        "id": slugify(f"{retailer}-{brand}-{title}"),
        "brand": brand,
        "title": title,
        "category": category,
        "retailer": retailer,
        "salePrice": round(sale, 2),
        "regularPrice": round(reg, 2),
        "discountPct": disc,
        "dealType": effective_deal_type,
        "inStock": bool(in_stock),
        "finalSale": bool(final_sale),
        "canadianBrand": brand.lower() in ca_brands,
        "isReplica": bool(is_replica),
        "fullMetal": is_full_metal(blob),
        "mosfet": has_mosfet(blob),
        "powerSource": power,
        "platform": platform,
        "playstyle": playstyle,
        "fps": fps,
        "color": color,
        "rating": None,
        "compareGroup": None,
        "imageUrl": image_url or None,
        "url": apply_affiliate(product_url, retailer, templates, affiliate_params),
    }


def fetch_shopify_source(src: dict[str, Any], cfg: dict[str, Any]) -> list[dict[str, Any]]:
    deals: list[dict[str, Any]] = []
    retailer = src["retailer"]
    base = src["baseUrl"].rstrip("/")
    collection = (src.get("collection") or "all").strip()
    max_pages = int(src.get("maxPages", 3))
    min_disc = int(cfg.get("minDiscountPct", 10))
    currency = (src.get("currency") or "CAD").upper()
    fx_mult = float((cfg.get("fxRates") or {"CAD": 1.0, "USD": 1.40}).get(currency, 1.0))
    global_excl = [k.lower() for k in cfg.get("globalExcludeKeywords", [])]
    local_excl = [k.lower() for k in (src.get("excludeKeywords") or [])]

    for page in range(1, max_pages + 1):
        if collection == "all":
            endpoint = f"{base}/products.json?limit=250&page={page}"
        else:
            endpoint = f"{base}/collections/{collection}/products.json?limit=250&page={page}"
        try:
            payload = fetch_json(endpoint)
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
            print(f"[warn] {retailer} ({collection}) page {page}: {exc}", file=sys.stderr)
            break

        products = payload.get("products") or []
        if not products:
            break

        for prod in products:
            variants = prod.get("variants") or []
            best_var = None
            best_disc = 0
            any_stock = False
            for var in variants:
                if var.get("available"):
                    any_stock = True
                try:
                    sale = float(var.get("price") or 0) * fx_mult
                    reg = float(var.get("compare_at_price") or 0) * fx_mult
                except (ValueError, TypeError):
                    continue
                if reg > sale > 0:
                    disc = round((1 - sale / reg) * 100)
                    if disc >= min_disc and disc <= 90 and (best_var is None or disc > best_disc or (disc == best_disc and var.get("available"))):
                        best_var = (sale, reg, disc)
                        best_disc = disc

            if not best_var:
                continue

            sale, reg, disc = best_var
            raw_title = (prod.get("title") or "").strip()
            vendor = (prod.get("vendor") or "").strip()
            tags = " ".join(prod.get("tags") or [])
            ptype = (prod.get("product_type") or "").strip()
            body_snippet = re.sub(r"<[^>]+>", " ", (prod.get("body_html") or "")[:600])
            check_blob = f"{vendor} {raw_title} {ptype} {tags}"
            if should_exclude(check_blob, global_excl, local_excl):
                continue

            handle = prod.get("handle") or ""
            fallback_url = base if collection == "all" else f"{base}/collections/{collection}"
            product_url = f"{base}/products/{urllib.parse.quote(handle)}" if handle else fallback_url
            images = prod.get("images") or []
            image_url = (images[0].get("src") or "").strip() if images else None
            if image_url and "cdn.shopify.com" in image_url and "width=" not in image_url:
                sep = "&" if "?" in image_url else "?"
                image_url = f"{image_url}{sep}width=640"

            deal = build_deal(
                retailer=retailer,
                raw_brand=vendor,
                raw_title=raw_title,
                extra_text=f"{ptype} {tags} {body_snippet}",
                sale=sale,
                reg=reg,
                disc=disc,
                deal_type=src.get("dealType", "Sale"),
                in_stock=any_stock,
                final_sale=bool(src.get("finalSale", False)),
                image_url=image_url,
                product_url=product_url,
                cfg=cfg,
                affiliate_params=src.get("affiliateParams"),
            )
            if deal:
                deals.append(deal)

    print(f"[ok] {retailer} ({collection}): fetched {len(deals)} discounted items")
    return deals


def fetch_woocommerce_source(src: dict[str, Any], cfg: dict[str, Any]) -> list[dict[str, Any]]:
    deals: list[dict[str, Any]] = []
    retailer = src["retailer"]
    base = src["baseUrl"].rstrip("/")
    max_pages = int(src.get("maxPages", 4))
    min_disc = int(cfg.get("minDiscountPct", 10))
    currency = (src.get("currency") or "CAD").upper()
    fx_mult = float((cfg.get("fxRates") or {"CAD": 1.0, "USD": 1.40}).get(currency, 1.0))
    global_excl = [k.lower() for k in cfg.get("globalExcludeKeywords", [])]
    local_excl = [k.lower() for k in (src.get("excludeKeywords") or [])]
    extra_brands = src.get("knownBrands") or []

    for page in range(1, max_pages + 1):
        endpoint = f"{base}/wp-json/wc/store/v1/products?on_sale=true&per_page=100&page={page}"
        req = urllib.request.Request(endpoint, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=20) as resp:
                total_pages = int(resp.headers.get("X-WP-TotalPages") or resp.headers.get("x-wp-totalpages") or page)
                items = json.loads(resp.read().decode("utf-8", "replace"))
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, ValueError) as exc:
            print(f"[warn] {retailer} (wc) page {page}: {exc}", file=sys.stderr)
            break

        if not isinstance(items, list) or not items:
            break

        for item in items:
            if item.get("on_sale") is not True:
                continue
            prices = item.get("prices") or {}
            try:
                minor = int(prices.get("currency_minor_unit", 2))
                div = float(10 ** minor)
                sale = float(prices.get("sale_price") or prices.get("price") or 0) / div * fx_mult
                reg = float(prices.get("regular_price") or 0) / div * fx_mult
            except (ValueError, TypeError):
                continue
            if not (reg > sale > 0):
                continue
            disc = round((1 - sale / reg) * 100)
            if disc < min_disc or disc > 90:
                continue

            raw_name = htmllib.unescape(item.get("name") or "")
            cats = [htmllib.unescape(c.get("name") or "") for c in (item.get("categories") or [])]
            tags = [htmllib.unescape(t.get("name") or "") for t in (item.get("tags") or [])]
            short_desc = re.sub(r"<[^>]+>", " ", (item.get("short_description") or "")[:400])
            check_blob = f"{raw_name} {' '.join(cats)} {' '.join(tags)}"
            if should_exclude(check_blob, global_excl, local_excl):
                continue

            wc_brands = item.get("brands") or []
            raw_brand = htmllib.unescape(wc_brands[0]["name"]).strip() if wc_brands and wc_brands[0].get("name") else ""
            images = item.get("images") or []
            image_url = ((images[0].get("src") or images[0].get("thumbnail") or "").strip()) if images else None
            permalink = (item.get("permalink") or base).strip()

            deal = build_deal(
                retailer=retailer,
                raw_brand=raw_brand,
                raw_title=raw_name,
                extra_text=f"{' '.join(cats)} {' '.join(tags)} {short_desc}",
                sale=sale,
                reg=reg,
                disc=disc,
                deal_type=src.get("dealType", "Sale"),
                in_stock=bool(item.get("is_in_stock", True)),
                final_sale=bool(src.get("finalSale", False)),
                image_url=image_url,
                product_url=permalink,
                cfg=cfg,
                affiliate_params=src.get("affiliateParams"),
                extra_brands=extra_brands,
            )
            if deal:
                deals.append(deal)

        if page >= total_pages:
            break

    print(f"[ok] {retailer} (wc): fetched {len(deals)} discounted items")
    return deals


def parse_price_num(raw: str) -> float:
    txt = htmllib.unescape(re.sub(r"<[^>]+>", "", raw))
    m = re.search(r"([\d,]+\.\d{2})", txt)
    return float(m.group(1).replace(",", "")) if m else 0.0


def fetch_opencart_source(src: dict[str, Any], cfg: dict[str, Any]) -> list[dict[str, Any]]:
    """Parse OpenCart specials pages (e.g. Andy's Airsoft)."""
    deals: list[dict[str, Any]] = []
    retailer = src["retailer"]
    base = src["baseUrl"].rstrip("/")
    path = src["path"]
    max_pages = int(src.get("maxPages", 3))
    min_disc = int(cfg.get("minDiscountPct", 10))
    global_excl = [k.lower() for k in cfg.get("globalExcludeKeywords", [])]
    local_excl = [k.lower() for k in (src.get("excludeKeywords") or [])]
    seen_urls: set[str] = set()

    for page in range(1, max_pages + 1):
        sep = "&" if "?" in path else "?"
        endpoint = f"{base}{path}" if page == 1 else f"{base}{path}{sep}page={page}"
        try:
            raw_html = fetch_text(endpoint)
        except (urllib.error.URLError, TimeoutError) as exc:
            print(f"[warn] {retailer} (opencart) page {page}: {exc}", file=sys.stderr)
            break

        cards = re.split(r'<div[^>]+class="[^"]*product-layout[^"]*"[^>]*>', raw_html)[1:]
        if not cards:
            break
        new_count = 0

        for card in cards:
            new_m = re.search(r'class="price-new"[^>]*>(.*?)</span>', card, re.S)
            old_m = re.search(r'class="price-old"[^>]*>(.*?)</span>', card, re.S)
            if not new_m or not old_m:
                continue
            sale = parse_price_num(new_m.group(1))
            reg = parse_price_num(old_m.group(1))
            if not (reg > sale > 0):
                continue
            disc = round((1 - sale / reg) * 100)
            if disc < min_disc or disc > 90:
                continue

            title_m = re.search(r'<h4[^>]*>\s*<a[^>]+href="([^"]+)"[^>]*>(.*?)</a>', card, re.S)
            if not title_m:
                continue
            href = htmllib.unescape(title_m.group(1)).strip()
            if href in seen_urls:
                continue
            seen_urls.add(href)
            new_count += 1

            raw_title = re.sub(r"<[^>]+>", "", title_m.group(2))
            desc_m = re.search(r'</h4>\s*<p>(.*?)</p>', card, re.S)
            desc = htmllib.unescape(re.sub(r"<[^>]+>", " ", desc_m.group(1))) if desc_m else ""
            if should_exclude(f"{raw_title} {desc}", global_excl, local_excl):
                continue

            img_m = re.search(r'<img[^>]+src="([^"]+)"', card)
            image_url = htmllib.unescape(img_m.group(1)).strip() if img_m else None
            if image_url and not image_url.startswith("http"):
                image_url = f"{base}/{image_url.lstrip('/')}"
            in_stock = "btn-outofstock" not in card.lower() and "out of stock" not in card.lower()
            product_url = href if href.startswith("http") else f"{base}/{href.lstrip('/')}"

            deal = build_deal(
                retailer=retailer,
                raw_brand="",
                raw_title=raw_title,
                extra_text=desc,
                sale=sale,
                reg=reg,
                disc=disc,
                deal_type=src.get("dealType", "Sale"),
                in_stock=in_stock,
                final_sale=bool(src.get("finalSale", False)),
                image_url=image_url,
                product_url=product_url,
                cfg=cfg,
                affiliate_params=src.get("affiliateParams"),
            )
            if deal:
                deals.append(deal)

        if new_count == 0:
            break

    print(f"[ok] {retailer} (opencart): fetched {len(deals)} discounted items")
    return deals


def fetch_oscommerce_source(src: dict[str, Any], cfg: dict[str, Any]) -> list[dict[str, Any]]:
    """Parse osCommerce specials pages (e.g. Airsoft Depot)."""
    deals: list[dict[str, Any]] = []
    retailer = src["retailer"]
    base = src["baseUrl"].rstrip("/")
    path = src["path"]
    max_pages = int(src.get("maxPages", 5))
    min_disc = int(cfg.get("minDiscountPct", 10))
    global_excl = [k.lower() for k in cfg.get("globalExcludeKeywords", [])]
    local_excl = [k.lower() for k in (src.get("excludeKeywords") or [])]
    seen_urls: set[str] = set()

    for page in range(1, max_pages + 1):
        sep = "&" if "?" in path else "?"
        endpoint = f"{base}{path}" if page == 1 else f"{base}{path}{sep}page={page}"
        try:
            raw_html = fetch_text(endpoint)
        except (urllib.error.URLError, TimeoutError) as exc:
            print(f"[warn] {retailer} (oscommerce) page {page}: {exc}", file=sys.stderr)
            break

        cards = re.split(r'class="centerBoxContentsNew[^"]*"', raw_html)[1:]
        if not cards:
            break
        new_count = 0

        for card in cards:
            reg_m = re.search(r'class="normalprice"[^>]*>(.*?)</span>', card, re.S)
            sale_m = re.search(r'class="productSpecialPrice"[^>]*>(.*?)</span>', card, re.S)
            if not reg_m or not sale_m:
                continue
            reg = parse_price_num(reg_m.group(1))
            sale = parse_price_num(sale_m.group(1))
            if not (reg > sale > 0):
                continue
            disc = round((1 - sale / reg) * 100)
            if disc < min_disc or disc > 90:
                continue

            name_m = re.search(r'class="product_name"[^>]*>.*?<a[^>]+href="([^"]+)"[^>]*>(.*?)</a>', card, re.S)
            if not name_m:
                continue
            raw_href = htmllib.unescape(name_m.group(1)).strip()
            # Strip osCsid session parameter and normalize to https
            href = re.sub(r"([?&])osCsid=[^&]+&?", r"\1", raw_href).rstrip("?&")
            href = re.sub(r"^http://airsoftdepot\.ca", "https://airsoftdepot.ca", href)
            if href in seen_urls:
                continue
            seen_urls.add(href)
            new_count += 1

            raw_title = re.sub(r"<[^>]+>", "", name_m.group(2))
            if should_exclude(raw_title, global_excl, local_excl):
                continue

            img_m = re.search(r'<img[^>]+src="([^"]+)"', card)
            image_url = htmllib.unescape(img_m.group(1)).strip() if img_m else None
            if image_url and not image_url.startswith("http"):
                image_url = f"{base}/{image_url.lstrip('/')}"
            in_stock = "out of stock" not in card.lower() and "sold out" not in card.lower()
            product_url = href if href.startswith("http") else f"{base}/{href.lstrip('/')}"

            deal = build_deal(
                retailer=retailer,
                raw_brand="",
                raw_title=raw_title,
                extra_text="",
                sale=sale,
                reg=reg,
                disc=disc,
                deal_type=src.get("dealType", "Sale"),
                in_stock=in_stock,
                final_sale=bool(src.get("finalSale", False)),
                image_url=image_url,
                product_url=product_url,
                cfg=cfg,
                affiliate_params=src.get("affiliateParams"),
            )
            if deal:
                deals.append(deal)

        if new_count == 0:
            break

    print(f"[ok] {retailer} (oscommerce): fetched {len(deals)} discounted items")
    return deals


def fetch_shift4shop_source(src: dict[str, Any], cfg: dict[str, Any]) -> list[dict[str, Any]]:
    """Parse Shift4Shop / 3dcart category pages (e.g. Toronto Airsoft)."""
    deals: list[dict[str, Any]] = []
    retailer = src["retailer"]
    base = src["baseUrl"].rstrip("/")
    path = src["path"]
    max_pages = int(src.get("maxPages", 3))
    min_disc = int(cfg.get("minDiscountPct", 10))
    global_excl = [k.lower() for k in cfg.get("globalExcludeKeywords", [])]
    local_excl = [k.lower() for k in (src.get("excludeKeywords") or [])]
    seen_urls: set[str] = set()

    for page in range(1, max_pages + 1):
        if page == 1:
            endpoint = f"{base}{path}"
        else:
            endpoint = re.sub(r"\.html$", f"-p-{page}.html", f"{base}{path}")
        try:
            raw_html = fetch_text(endpoint)
        except (urllib.error.URLError, TimeoutError) as exc:
            print(f"[warn] {retailer} ({path}) page {page}: {exc}", file=sys.stderr)
            break

        cards = re.split(r'<div class="product-item"', raw_html)[1:]
        if not cards:
            break
        new_count = 0

        for card in cards:
            sale_m = re.search(r'class="[^"]*sale-price[^"]*"[^>]*>(.*?)</span>', card, re.S)
            reg_m = re.search(r'class="[^"]*regular-price[^"]*"[^>]*>(.*?)</span>', card, re.S)
            if not sale_m or not reg_m:
                continue
            sale = parse_price_num(sale_m.group(1))
            reg = parse_price_num(reg_m.group(1))
            if not (reg > sale > 0):
                continue
            disc = round((1 - sale / reg) * 100)
            if disc < min_disc or disc > 90:
                continue

            name_m = re.search(r'<div class="name">\s*<a[^>]+href="([^"]+)"[^>]*>(.*?)</a>', card, re.S)
            if not name_m:
                continue
            href = htmllib.unescape(name_m.group(1)).strip()
            product_url = href if href.startswith("http") else f"{base}/{href.lstrip('/')}"
            if product_url in seen_urls:
                continue
            seen_urls.add(product_url)
            new_count += 1

            raw_title = re.sub(r"<[^>]+>", "", name_m.group(2))
            if should_exclude(raw_title, global_excl, local_excl):
                continue

            img_m = re.search(r'<div class="img">.*?<img[^>]+src="([^"]+)"', card, re.S)
            image_url = htmllib.unescape(img_m.group(1)).strip() if img_m else None
            if image_url and not image_url.startswith("http"):
                image_url = f"{base}/{image_url.lstrip('/')}"

            avail_m = re.search(r'class="availability"[^>]*>(.*?)</span>', card, re.S)
            avail_txt = (avail_m.group(1) if avail_m else "").lower()
            in_stock = "out of stock" not in avail_txt and "sold out" not in avail_txt and "preorder" not in avail_txt

            deal = build_deal(
                retailer=retailer,
                raw_brand="",
                raw_title=raw_title,
                extra_text="",
                sale=sale,
                reg=reg,
                disc=disc,
                deal_type=src.get("dealType", "Sale"),
                in_stock=in_stock,
                final_sale=bool(src.get("finalSale", False)),
                image_url=image_url,
                product_url=product_url,
                cfg=cfg,
                affiliate_params=src.get("affiliateParams"),
            )
            if deal:
                deals.append(deal)

        if new_count == 0:
            break

    print(f"[ok] {retailer} ({path}): fetched {len(deals)} discounted items")
    return deals


def fetch_zencart_source(src: dict[str, Any], cfg: dict[str, Any]) -> list[dict[str, Any]]:
    """Parse Zen Cart specials pages (e.g. Airsoft Parts Canada)."""
    deals: list[dict[str, Any]] = []
    retailer = src["retailer"]
    base = src["baseUrl"].rstrip("/")
    path = src["path"]
    max_pages = int(src.get("maxPages", 5))
    min_disc = int(cfg.get("minDiscountPct", 10))
    global_excl = [k.lower() for k in cfg.get("globalExcludeKeywords", [])]
    local_excl = [k.lower() for k in (src.get("excludeKeywords") or [])]
    seen_urls: set[str] = set()

    for page in range(1, max_pages + 1):
        sep = "&" if "?" in path else "?"
        endpoint = f"{base}{path}" if page == 1 else f"{base}{path}{sep}page={page}"
        try:
            raw_html = fetch_text(endpoint)
        except (urllib.error.URLError, TimeoutError) as exc:
            print(f"[warn] {retailer} (zencart) page {page}: {exc}", file=sys.stderr)
            break

        cards = re.split(r'class="[^"]*specialsListBoxContents[^"]*"', raw_html)[1:]
        if not cards:
            break
        new_count = 0

        for card in cards:
            reg_m = re.search(r'class="normalprice"[^>]*>(.*?)</span>', card, re.S)
            sale_m = re.search(r'class="productSpecialPrice"[^>]*>(.*?)</span>', card, re.S)
            if not reg_m or not sale_m:
                continue
            reg = parse_price_num(reg_m.group(1))
            sale = parse_price_num(sale_m.group(1))
            if not (reg > sale > 0):
                continue
            disc = round((1 - sale / reg) * 100)
            if disc < min_disc or disc > 90:
                continue

            links = re.findall(r'<a[^>]+href="([^"]+)"[^>]*>(.*?)</a>', card, re.S)
            href = ""
            raw_title = ""
            for h_cand, inner in links:
                text_only = re.sub(r"<[^>]+>", "", inner).strip()
                if text_only:
                    href = htmllib.unescape(h_cand).strip()
                    raw_title = text_only
                    break
            if not href or not raw_title:
                continue
            href = re.sub(r"([?&])zenid=[^&]+&?", r"\1", href).rstrip("?&")
            product_url = href if href.startswith("http") else f"{base}/{href.lstrip('/')}"
            if product_url in seen_urls:
                continue
            seen_urls.add(product_url)
            new_count += 1

            if should_exclude(raw_title, global_excl, local_excl):
                continue

            img_m = re.search(r'<img[^>]+src="([^"]+)"', card)
            image_url = htmllib.unescape(img_m.group(1)).strip() if img_m else None
            if image_url and not image_url.startswith("http"):
                image_url = f"{base}/{image_url.lstrip('/')}"
            in_stock = "out of stock" not in card.lower() and "sold out" not in card.lower()

            deal = build_deal(
                retailer=retailer,
                raw_brand="",
                raw_title=raw_title,
                extra_text="",
                sale=sale,
                reg=reg,
                disc=disc,
                deal_type=src.get("dealType", "Sale"),
                in_stock=in_stock,
                final_sale=bool(src.get("finalSale", False)),
                image_url=image_url,
                product_url=product_url,
                cfg=cfg,
                affiliate_params=src.get("affiliateParams"),
            )
            if deal:
                deals.append(deal)

        if new_count == 0:
            break

    print(f"[ok] {retailer} (zencart): fetched {len(deals)} discounted items")
    return deals


def fetch_replicaairguns_source(src: dict[str, Any], cfg: dict[str, Any]) -> list[dict[str, Any]]:
    """Parse Replica Airguns Canada airsoft category pages (.sb-listing-item cards)."""
    deals: list[dict[str, Any]] = []
    retailer = src["retailer"]
    base = src["baseUrl"].rstrip("/")
    path = src["path"]
    max_pages = int(src.get("maxPages", 4))
    page_size = int(src.get("pageSize", 24))
    min_disc = int(cfg.get("minDiscountPct", 10))
    global_excl = [k.lower() for k in cfg.get("globalExcludeKeywords", [])]
    local_excl = [k.lower() for k in (src.get("excludeKeywords") or [])]
    seen_urls: set[str] = set()

    for page in range(max_pages):
        start = page * page_size
        sep = "&" if "?" in path else "?"
        endpoint = f"{base}{path}" if page == 0 else f"{base}{path}{sep}start={start}"
        try:
            raw_html = fetch_text(endpoint)
        except (urllib.error.URLError, TimeoutError) as exc:
            print(f"[warn] {retailer} ({path}) start={start}: {exc}", file=sys.stderr)
            break

        cards = re.split(r'class="[^"]*sb-listing-item[^"]*"', raw_html)[1:]
        if not cards:
            break
        new_count = 0

        for card in cards:
            reg_m = re.search(r'class="[^"]*old-price[^"]*"[^>]*>(.*?)</span>', card, re.S)
            sale_m = re.search(r'class="[^"]*discountPricePlaceHolder[^"]*"[^>]*>(.*?)</span>', card, re.S)
            if not reg_m or not sale_m:
                continue
            reg = parse_price_num(reg_m.group(1))
            sale = parse_price_num(sale_m.group(1))
            if not (reg > sale > 0):
                continue
            disc = round((1 - sale / reg) * 100)
            if disc < min_disc or disc > 90:
                continue

            name_m = re.search(r'class="item-name"[^>]*>\s*<a[^>]+href="([^"]+)"[^>]*>(.*?)</a>', card, re.S)
            if not name_m:
                continue
            href = htmllib.unescape(name_m.group(1)).strip()
            if not href or href == "/":
                continue
            product_url = href if href.startswith("http") else f"{base}/{href.lstrip('/')}"
            if product_url in seen_urls:
                continue
            seen_urls.add(product_url)
            new_count += 1

            raw_title = re.sub(r"<[^>]+>", "", name_m.group(2))
            if should_exclude(raw_title, global_excl, local_excl):
                continue

            img_m = re.search(r"background:\s*url\(([^)]+)\)", card)
            image_url = None
            if img_m:
                raw_img = htmllib.unescape(img_m.group(1)).strip().strip("'\"")
                if raw_img:
                    if raw_img.startswith("//"):
                        image_url = "https:" + raw_img
                    elif raw_img.startswith("http"):
                        image_url = raw_img
                    else:
                        image_url = f"{base}/{raw_img.lstrip('/')}"

            card_low = card.lower()
            in_stock = "out of stock" not in card_low and "stock-unavailable" not in card_low and "sold out" not in card_low

            deal = build_deal(
                retailer=retailer,
                raw_brand="",
                raw_title=raw_title,
                extra_text=path.replace("/", " ").replace("-", " "),
                sale=sale,
                reg=reg,
                disc=disc,
                deal_type=src.get("dealType", "Sale"),
                in_stock=in_stock,
                final_sale=bool(src.get("finalSale", False)),
                image_url=image_url,
                product_url=product_url,
                cfg=cfg,
                affiliate_params=src.get("affiliateParams"),
            )
            if deal:
                deals.append(deal)

        if new_count == 0 and f"start={start + page_size}" not in raw_html:
            break

    print(f"[ok] {retailer} ({path}): fetched {len(deals)} discounted items")
    return deals


def import_affiliate_csv(csv_path: Path, cfg: dict[str, Any]) -> list[dict[str, Any]]:
    deals: list[dict[str, Any]] = []
    min_disc = int(cfg.get("minDiscountPct", 10))
    global_excl = [k.lower() for k in cfg.get("globalExcludeKeywords", [])]

    def pick(row: dict[str, str], *keys: str) -> str:
        lower_map = {k.strip().lower(): (v or "").strip() for k, v in row.items() if k}
        for key in keys:
            if key in lower_map and lower_map[key]:
                return lower_map[key]
        return ""

    with csv_path.open("r", encoding="utf-8-sig", newline="") as fh:
        for row in csv.DictReader(fh):
            title = pick(row, "title", "product_name", "name")
            if not title:
                continue
            brand = pick(row, "brand", "manufacturer")
            retailer = pick(row, "retailer", "merchant", "store") or csv_path.stem
            url = pick(row, "buy_url", "url", "link", "product_url")
            try:
                sale = float(re.sub(r"[^0-9.]", "", pick(row, "sale_price", "price")))
                reg = float(re.sub(r"[^0-9.]", "", pick(row, "retail_price", "regular_price", "msrp", "compare_at_price")))
            except ValueError:
                continue
            if not (reg > sale > 0):
                continue
            disc = round((1 - sale / reg) * 100)
            if disc < min_disc or disc > 90:
                continue
            raw_cat = pick(row, "category", "department")
            if should_exclude(f"{brand} {title} {raw_cat}", global_excl, []):
                continue
            stock_val = pick(row, "in_stock", "availability").lower()
            in_stock = stock_val not in ("false", "0", "no", "out of stock", "sold out")

            deal = build_deal(
                retailer=retailer,
                raw_brand=brand,
                raw_title=title,
                extra_text=raw_cat,
                sale=sale,
                reg=reg,
                disc=disc,
                deal_type="Sale",
                in_stock=in_stock,
                final_sale=False,
                image_url=pick(row, "image_url", "image", "img", "thumbnail", "picture_url") or None,
                product_url=url,
                cfg=cfg,
            )
            if deal:
                deals.append(deal)

    print(f"[ok] CSV {csv_path.name}: imported {len(deals)} discounted items")
    return deals


def assign_compare_groups(deals: list[dict[str, Any]]) -> None:
    """Group matching brand + normalized model titles listed at 2+ retailers."""
    stop = {
        "the", "and", "for", "with", "airsoft", "aeg", "gbb", "gbbr", "gbbp",
        "co2", "gas", "electric", "rifle", "pistol", "gun", "black", "bk", "blk",
        "tan", "de", "fde", "od", "green", "dark", "earth", "coyote", "silver",
        "grey", "gray", "sale", "clearance", "canada", "edition", "ver", "version",
        "new", "series", "gen", "full", "metal", "polymer", "6mm",
    }
    buckets: dict[str, set[str]] = {}
    keys: dict[str, str] = {}

    for d in deals:
        tokens = [t for t in re.findall(r"[a-z0-9]+", d["title"].lower()) if t not in stop and len(t) > 1]
        if len(tokens) < 2:
            continue
        key = slugify(f"{d['brand']}-{'-'.join(tokens[:4])}")
        keys[d["id"]] = key
        buckets.setdefault(key, set()).add(d["retailer"])

    for d in deals:
        key = keys.get(d["id"])
        if key and len(buckets.get(key, set())) >= 2:
            d["compareGroup"] = key


def main() -> int:
    parser = argparse.ArgumentParser(description="Update AirsoftDrop CA deals.json")
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--csv", type=Path, action="append", default=[], help="Affiliate CSV feed(s) to merge")
    parser.add_argument("--keep-existing", action="store_true", help="Keep existing deals when merging new feeds")
    parser.add_argument("--skip-shopify", action="store_true", help="Skip live Shopify JSON requests")
    parser.add_argument("--skip-woocommerce", action="store_true", help="Skip live WooCommerce Store API requests")
    parser.add_argument("--skip-opencart", action="store_true", help="Skip live OpenCart specials requests")
    parser.add_argument("--skip-oscommerce", action="store_true", help="Skip live osCommerce specials requests")
    parser.add_argument("--skip-shift4shop", action="store_true", help="Skip live Shift4Shop sale requests")
    parser.add_argument("--skip-zencart", action="store_true", help="Skip live Zen Cart specials requests")
    parser.add_argument("--skip-replicaairguns", action="store_true", help="Skip live Replica Airguns requests")
    args = parser.parse_args()

    cfg = json.loads(args.config.read_text(encoding="utf-8"))
    existing = json.loads(args.output.read_text(encoding="utf-8")) if args.output.exists() else {"retailers": {}, "deals": []}

    by_id: dict[str, dict[str, Any]] = {}
    if args.keep_existing:
        for d in existing.get("deals", []):
            by_id[d["id"]] = d

    def merge_deal(d: dict[str, Any]) -> None:
        prev = by_id.get(d["id"])
        if prev and not d.get("imageUrl") and prev.get("imageUrl"):
            d["imageUrl"] = prev["imageUrl"]
        by_id[d["id"]] = d

    if not args.skip_shopify:
        for src in cfg.get("shopifyCollections", []):
            for d in fetch_shopify_source(src, cfg):
                merge_deal(d)

    if not args.skip_woocommerce:
        for src in cfg.get("woocommerceSources", []):
            for d in fetch_woocommerce_source(src, cfg):
                merge_deal(d)

    if not args.skip_opencart:
        for src in cfg.get("opencartSources", []):
            for d in fetch_opencart_source(src, cfg):
                merge_deal(d)

    if not args.skip_oscommerce:
        for src in cfg.get("oscommerceSources", []):
            for d in fetch_oscommerce_source(src, cfg):
                merge_deal(d)

    if not args.skip_shift4shop:
        for src in cfg.get("shift4shopSources", []):
            for d in fetch_shift4shop_source(src, cfg):
                merge_deal(d)

    if not args.skip_zencart:
        for src in cfg.get("zencartSources", []):
            for d in fetch_zencart_source(src, cfg):
                merge_deal(d)

    if not args.skip_replicaairguns:
        for src in cfg.get("replicaAirgunsSources", []):
            for d in fetch_replicaairguns_source(src, cfg):
                merge_deal(d)

    for csv_path in args.csv:
        for d in import_affiliate_csv(csv_path, cfg):
            merge_deal(d)

    deals = sorted(by_id.values(), key=lambda d: (-d["discountPct"], d["salePrice"]))
    assign_compare_groups(deals)

    retailers_meta = dict(existing.get("retailers", {}))
    retailers_meta.update(cfg.get("retailers", {}))

    out = {
        "generatedAt": dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z"),
        "currency": "CAD",
        "note": "The easiest way to find the best airsoft deals in Canada",
        "retailers": retailers_meta,
        "deals": deals,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    sitemap_path = ROOT / "sitemap.xml"
    if sitemap_path.exists():
        today = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d")
        sm = sitemap_path.read_text(encoding="utf-8")
        updated = re.sub(
            r"(<loc>https://[^<]+/</loc>\s*<lastmod>)[^<]+(</lastmod>)",
            rf"\g<1>{today}\g<2>",
            sm,
            count=1,
        )
        if updated != sm:
            sitemap_path.write_text(updated, encoding="utf-8")

    print(f"[done] Wrote {len(deals)} deals to {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
