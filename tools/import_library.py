#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Odora — ROBO library importer (Stage 3).
========================================
Turns the ROBO/Parfumo raw scrape into Odora perfume records.

Run:
    python tools/import_library.py <path-to-parfumo_data_clean.csv>

Writes:
    src/js/data/library-picks.json   perfumes good enough to be RECOMMENDED
    src/js/data/library-rest.json    the rest — catalogue-only (گنجینه)
    src/js/data/noteNames.js         fa/en display names for every note used
    tools/import_report.txt          what happened, for the work log

Design decisions (see ROBO_INTEGRATION_LOG.md, Stage 3):

  1. GENDER is only ever read from the product NAME ("pour Homme", "for Her",
     "Donna", ...). The source has no gender column; guessing it from the
     accord chemistry scored 44% in Stage 2 and was rejected.
  2. Note names pass through a WHITELIST (tools/note_lexicon.json). The
     upstream scrape contains fabricated tokens ("flibtix", "zorplox") and
     joke/disgust notes from art perfumery; a blacklist would be endless.
  3. Persian descriptions are GENERATED from the record's own facts (real
     note pyramid, families, year, rating) — not translated from any
     third-party editorial text.
  4. Season / strength / occasion are DERIVED, and the season rule uses the
     same note-volatility idea as the ROBO temperature model.
"""
import csv, json, os, re, sys, unicodedata, hashlib
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LEX_PATH = os.path.join(ROOT, "tools", "note_lexicon.json")
QUAL_PATH = os.path.join(ROOT, "tools", "note_qualifiers.json")
OUT_DIR = os.path.join(ROOT, "src", "js", "data")

FAMILIES = ["woody", "citrus", "floral", "sweet", "spicy", "oud", "aquatic"]

# --- family → note class, same split the ROBO temperature model uses -------
FAMILY_CLASS = {
    "citrus": "top", "aquatic": "top",
    "floral": "heart", "spicy": "heart",
    "woody": "base", "sweet": "base", "oud": "base",
}
# Evaporation coefficient of each note class at 30 °C (warm) and 8 °C (cold),
# read off the ROBO Clausius–Clapeyron anchors in src/js/matching/notePhysics.js.
# A note's warm/cold ratio says which weather it comes alive in:
#   pure top  3.33  ·  heart  1.24  ·  base  0.42
CLASS_RATIO = {"top": 3.33, "heart": 1.24, "base": 0.42}

# --- gender markers in the product name -----------------------------------
MASC = [r"\bpour homme\b", r"\bfor him\b", r"\bfor men\b", r"\bfor man\b",
        r"\bhomme\b", r"\buomo\b", r"\bhombre\b", r"\bmen\b", r"\bman\b",
        r"\bmasculin", r"\bmale\b", r"\bfor gentlemen\b"]
FEM = [r"\bpour femme\b", r"\bfor her\b", r"\bfor women\b", r"\bfor woman\b",
       r"\bfemme\b", r"\bdonna\b", r"\bmujer\b", r"\bwomen\b", r"\bwoman\b",
       r"\bfeminin", r"\bfemale\b", r"\bfor ladies\b", r"\blady\b", r"\bfor girls?\b"]
MR = [re.compile(p, re.I) for p in MASC]
FR = [re.compile(p, re.I) for p in FEM]

# not a perfume → reject outright
NOT_A_PERFUME = re.compile(
    r"after.?shave|apr[eè]s.?rasage|rasur|body (mist|spray|lotion|cream)"
    r"|deodorant|shower|shampoo|soap|talc|balm|hair mist|roll.?on|gel\b",
    re.I)

CONC_STRENGTH = {
    "parfum": "strong", "extrait": "strong", "extrait de parfum": "strong",
    "eau de parfum": "strong", "esprit de parfum": "strong",
    "eau de toilette": "medium", "eau de toilette intense": "strong",
    "cologne": "light", "eau de cologne": "light", "eau fraiche": "light",
    "eau fraîche": "light", "solid perfume": "light", "perfume oil": "strong",
}

# The concentration is often only in the product NAME ("… Eau Fraîche"),
# which is exactly the case the first pass got wrong (Versace Man Eau
# Fraîche came out "cold / medium"). Longest match wins.
NAME_CONC = [
    ("eau fraiche", "light"), ("eau fraîche", "light"),
    ("eau de cologne", "light"), ("cologne", "light"),
    ("extrait de parfum", "strong"), ("extrait", "strong"),
    ("eau de parfum intense", "strong"), ("parfum intense", "strong"),
    ("eau de toilette intense", "strong"), ("eau de toilette", "medium"),
    ("eau de parfum", "strong"), ("elixir", "strong"),
    ("absolu", "strong"), ("intense", "strong"), ("extreme", "strong"),
    ("extrême", "strong"), ("sport", "light"), ("fresh", "light"),
]

FA_DIGITS = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")


def gender_from_name(name):
    m = any(r.search(name) for r in MR)
    f = any(r.search(name) for r in FR)
    if m and f:
        return None                       # ambiguous (a "for Him & Her" set)
    return "masculine" if m else ("feminine" if f else None)


def clean_name(name, brand, year, conc):
    """Parfumo names carry brand / year / concentration noise. Strip it."""
    out = name
    if brand:
        out = re.sub(re.escape(brand), " ", out, flags=re.I)
    if conc and conc != "NA":
        out = re.sub(re.escape(conc), " ", out, flags=re.I)
    out = re.sub(r"\b(19|20)\d{2}\b", " ", out)
    out = re.sub(r"\((aftershave|eau de [a-z]+)\)", " ", out, flags=re.I)
    out = re.sub(r"\s*[-/]\s*$", "", out)
    out = re.sub(r"\s{2,}", " ", out).strip(" -–/,")
    return out or name.strip()


def slugify(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    s = re.sub(r"[^a-zA-Z0-9]+", "-", s).strip("-").lower()
    return re.sub(r"-{2,}", "-", s)


def derive_note(raw, lex, quals, cache):
    """Admit a variant of a note we already know.

    'lavender absolute', 'italian lime' and 'bourbon vetiver' are the same
    materials as lavender, lime and vetiver — same family, same allergens —
    but the whitelist rejected all of them, and they were 62% of every real
    note it dropped (689 of 1,110 instances). Matching the longest lexicon
    entry that appears as a whole word recovers them with one rule instead of
    488 hand-written entries.

    Returns a lexicon-shaped entry [fa, en, family, family2?] or None. The
    qualifier is translated when known and simply omitted when not: a note
    reading 'لایم' instead of 'لایم ایتالیایی' is a small loss, dropping the
    note entirely is a real one.
    """
    if raw in cache:
        return cache[raw]
    hit = None
    for base in sorted(lex, key=len, reverse=True):
        if re.search(r"(^|[ -])" + re.escape(base) + r"($|[ -])", raw):
            hit = base
            break
    if not hit:
        cache[raw] = None
        return None
    entry = lex[hit]
    rest = re.sub(r"(^|[ -])" + re.escape(hit) + r"($|[ -])", " ", raw).strip()
    words = [w for w in re.split(r"[ -]+", rest) if w]
    fa_bits = [quals[w] for w in words if quals.get(w)]
    fa = (entry[0] + " " + " ".join(fa_bits)).strip() if fa_bits else entry[0]
    en = " ".join(w.capitalize() for w in re.split(r"[ -]+", raw) if w)
    out = [fa, en] + list(entry[2:])
    cache[raw] = out
    return out


def parse_notes(row, lex, quals, cache):
    """Return (tiers, kept, dropped). Whitelisted notes pass as themselves;
    variants of whitelisted notes pass through derive_note; anything else —
    the fabricated tokens and the joke notes — is dropped."""
    tiers, kept, dropped = {}, [], 0
    for key, tier in (("Top_Notes", "top"), ("Middle_Notes", "heart"), ("Base_Notes", "base")):
        v = (row.get(key) or "NA").strip()
        out = []
        if v and v != "NA":
            for raw in v.split(","):
                raw = raw.strip().lower()
                if not raw:
                    continue
                if raw not in lex and derive_note(raw, lex, quals, cache):
                    lex[raw] = cache[raw]          # admit it for the rest of the run
                if raw in lex:
                    if raw not in out:
                        out.append(raw)
                    kept.append(raw)
                else:
                    dropped += 1
        tiers[tier] = out
    return tiers, kept, dropped


def family_vector(kept, lex):
    """7-family profile, 0..5, from the perfume's own whitelisted notes."""
    raw = Counter()
    for n in kept:
        e = lex[n]
        raw[e[2]] += 1.0
        if len(e) == 4:
            raw[e[3]] += 0.5
    if not raw:
        return None
    peak = max(raw.values())
    fams = {}
    for f in FAMILIES:
        fams[f] = int(round(5.0 * raw.get(f, 0.0) / peak)) if peak else 0
    # a profile must have a clear dominant family
    if max(fams.values()) < 4:
        top = max(fams, key=lambda k: raw.get(k, 0))
        fams[top] = 5
    return fams


def season_ratio(tiers, lex):
    """Geometric mean of the notes' warm/cold evaporation ratio (ROBO model).

    >1 means the blend gains in heat (fresh, top-heavy), <1 means it needs
    the cold to behave (heavy, base-driven).
    """
    import math
    s = n = 0.0
    for tier, notes in tiers.items():
        for note in notes:
            cls = FAMILY_CLASS.get(lex[note][2], "heart")
            # the tier the perfume itself lists the note in, averaged in log
            # space with the class its family implies
            s += (math.log(CLASS_RATIO[tier]) + math.log(CLASS_RATIO[cls])) / 2.0
            n += 1
    return math.exp(s / n) if n else 1.0


# Calibrated on the real distribution of the 3,165 importable perfumes
# (median 1.00, range 0.50–1.80): these cut the quartiles, so roughly
# 25% warm / 50% all-year / 25% cold instead of one bucket swallowing
# everything. Re-check with tools/calibrate.py if the source data changes.
SEASON_WARM = 1.10
SEASON_COLD = 0.90


# A name the house itself marks as summer- or winter-wear beats the
# chemistry estimate — "Eau Fraîche" is not a cold-weather perfume.
NAME_SEASON = [
    ("eau fraiche", "warm"), ("eau fraîche", "warm"), ("summer", "warm"),
    ("cologne", "warm"), ("ice", "warm"), ("aqua", "warm"), ("acqua", "warm"),
    ("sport", "warm"), ("fresh", "warm"), ("light blue", "warm"),
    ("winter", "cold"), ("intense", "cold"), ("extreme", "cold"),
    ("extrême", "cold"), ("elixir", "cold"), ("noir", "cold"),
    ("absolu", "cold"), ("oud", "cold"),
]


def derive_season(tiers, lex, name=""):
    low = (name or "").lower()
    for token, s in NAME_SEASON:
        if token in low:
            return s
    r = season_ratio(tiers, lex)
    if r >= SEASON_WARM:
        return "warm"
    if r <= SEASON_COLD:
        return "cold"
    return "all"


# Density score cut-points, calibrated the same way (quartiles of the 2,355
# records whose concentration the source does not state).
DENSITY_LIGHT = 6.5
DENSITY_STRONG = 10.0


def derive_strength(conc, fams, tiers, name=""):
    c = (conc or "NA").strip().lower()
    if c in CONC_STRENGTH:
        return CONC_STRENGTH[c]            # stated concentration always wins
    low = (name or "").lower()
    for token, s in NAME_CONC:             # …else read it off the name
        if token in low:
            return s
    base_share = len(tiers["base"]) / max(1, sum(len(v) for v in tiers.values()))
    score = (fams["sweet"] + fams["woody"] + fams["oud"] + fams["spicy"]
             - fams["citrus"] - fams["aquatic"] + 6 * base_share)
    if score >= DENSITY_STRONG:
        return "strong"
    if score <= DENSITY_LIGHT:
        return "light"
    return "medium"


def derive_occasion(fams, strength, season):
    occ = []
    fresh = fams["citrus"] + fams["aquatic"]
    heavy = fams["sweet"] + fams["spicy"] + fams["oud"]
    if fresh >= 4 or strength == "light":
        occ += ["daily", "work"]
    if fams["woody"] >= 3 and strength != "strong":
        occ += ["work"]
    if heavy >= 6 or strength == "strong":
        occ += ["party"]
    if not occ:
        occ = ["daily"]
    if "daily" not in occ and strength in ("light", "medium"):
        occ.append("daily")
    order = ["daily", "work", "party"]
    return [o for o in order if o in occ]


# ---------------------------------------------------------------- descriptions
FAM_FA = {"woody": "چوبی", "citrus": "مرکباتی", "floral": "گلی", "sweet": "شیرین",
          "spicy": "ادویه‌ای", "oud": "عودی", "aquatic": "آبی"}
FAM_EN = {"woody": "woody", "citrus": "citrus", "floral": "floral", "sweet": "sweet",
          "spicy": "spicy", "oud": "oud", "aquatic": "aquatic"}

SEASON_FA = {"warm": "برای روزهای گرم", "cold": "برای فصل سرد", "all": "چهارفصل"}
SEASON_EN = {"warm": "for warm days", "cold": "for the cold months", "all": "all-year"}
STRENGTH_FA = {"light": "سبک", "medium": "متعادل", "strong": "پرقدرت"}
STRENGTH_EN = {"light": "light", "medium": "moderate", "strong": "powerful"}


def fa_list(names):
    if not names:
        return ""
    if len(names) == 1:
        return names[0]
    return "، ".join(names[:-1]) + " و " + names[-1]


def en_list(names):
    if not names:
        return ""
    if len(names) == 1:
        return names[0]
    return ", ".join(names[:-1]) + " and " + names[-1]


def describe(tiers, fams, season, strength, year, rating, votes, lex, seed):
    """Persian + English description built from THIS perfume's own facts."""
    def nm(tier, i):
        return [lex[n][i] for n in tiers[tier][:3]]

    top_fa, heart_fa, base_fa = nm("top", 0), nm("heart", 0), nm("base", 0)
    top_en, heart_en, base_en = nm("top", 1), nm("heart", 1), nm("base", 1)

    ranked = sorted(FAMILIES, key=lambda f: -fams[f])
    chars = [f for f in ranked if fams[f] >= 3][:2] or ranked[:1]
    char_fa = "-".join(FAM_FA[f] for f in chars)
    char_en = "-".join(FAM_EN[f] for f in chars)

    # four shapes, chosen by a stable hash so the catalogue does not read
    # like one sentence repeated 3,000 times
    shape = seed % 4
    parts_fa, parts_en = [], []

    if shape == 0:
        if top_fa:
            parts_fa.append(f"با {fa_list(top_fa)} آغاز می‌شود")
            parts_en.append(f"opens with {en_list(top_en)}")
        if heart_fa:
            parts_fa.append(f"در قلب به {fa_list(heart_fa)} می‌رسد")
            parts_en.append(f"moves to a heart of {en_list(heart_en)}")
        if base_fa:
            parts_fa.append(f"و روی {fa_list(base_fa)} می‌نشیند")
            parts_en.append(f"and settles on {en_list(base_en)}")
        fa = f"رایحه‌ای {char_fa}؛ " + "، ".join(parts_fa) + "."
        en = f"A {char_en} fragrance; it " + ", ".join(parts_en) + "."
    elif shape == 1:
        if top_fa:
            parts_fa.append(f"{fa_list(top_fa)} در گشایش")
            parts_en.append(f"{en_list(top_en)} up top")
        if heart_fa:
            parts_fa.append(f"{fa_list(heart_fa)} در میانه")
            parts_en.append(f"{en_list(heart_en)} at the heart")
        if base_fa:
            parts_fa.append(f"{fa_list(base_fa)} در ماندگاری")
            parts_en.append(f"{en_list(base_en)} in the dry-down")
        fa = f"ترکیبی {char_fa} و {STRENGTH_FA[strength]}: " + "، ".join(parts_fa) + "."
        en = f"A {char_en}, {STRENGTH_EN[strength]} blend: " + ", ".join(parts_en) + "."
    elif shape == 2:
        core = heart_fa or top_fa or base_fa
        core_en = heart_en or top_en or base_en
        fa = f"امضای این عطر {fa_list(core)} است؛ حال‌وهوایی {char_fa} و {SEASON_FA[season]}"
        en = f"Built around {en_list(core_en)} — a {char_en} character, {SEASON_EN[season]}"
        if base_fa:
            fa += f"، که با {fa_list(base_fa)} بسته می‌شود"
            en += f", closing on {en_list(base_en)}"
        fa += "."
        en += "."
    else:
        fa = f"{STRENGTH_FA[strength].capitalize() if False else STRENGTH_FA[strength]} و {char_fa}"
        en = f"{STRENGTH_EN[strength].capitalize()} and {char_en}"
        if top_fa:
            fa += f"؛ از {fa_list(top_fa)}"
            en += f"; from {en_list(top_en)}"
        if base_fa:
            fa += f" تا {fa_list(base_fa)}"
            en += f" through to {en_list(base_en)}"
        fa += f". {SEASON_FA[season]}."
        en += f". {SEASON_EN[season].capitalize()}."

    tail_fa, tail_en = [], []
    if year:
        tail_fa.append(f"عرضه در {year}")
        tail_en.append(f"released in {year}")
    if rating and votes and votes >= 50:
        tail_fa.append(f"امتیاز {rating} از ۱۰ با {votes} رأی")
        tail_en.append(f"rated {rating}/10 from {votes} votes")
    if tail_fa:
        fa += " " + "، ".join(tail_fa) + "."
        en += " " + ", ".join(tail_en).capitalize() + "."
    return fa.translate(FA_DIGITS), en          # Persian copy, Persian digits


def curated_keys(path):
    """brand|name keys of the 100 hand-written perfumes, so the import never
    shows a second card for a perfume Odora already has."""
    src = open(path, encoding="utf-8").read()
    keys = set()
    for m in re.finditer(r'p\(\s*"[^"]*"\s*,\s*"([^"]*)"\s*,\s*"([^"]*)"', src):
        keys.add(dedupe_key(m.group(2), m.group(1)))
    return keys


def dedupe_key(brand, name):
    norm = lambda s: re.sub(r"[^a-z0-9]+", "", unicodedata.normalize("NFKD", s)
                            .encode("ascii", "ignore").decode().lower())
    return norm(brand) + "|" + norm(name)


# ------------------------------------------------------------------------ main
def main(csv_path):
    lex = json.load(open(LEX_PATH, encoding="utf-8"))
    lex.pop("_README", None)
    authored = len(lex)
    quals = json.load(open(QUAL_PATH, encoding="utf-8"))
    quals.pop("_README", None)
    derived_cache = {}

    stats = Counter()
    used_notes = set()
    seen_ids = {}
    records = []
    curated = curated_keys(os.path.join(OUT_DIR, "perfumes.js"))
    print(f"curated perfumes to avoid duplicating: {len(curated)}")
    seen_keys = set()

    with open(csv_path, encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            stats["rows"] += 1
            name = (row.get("Name") or "").strip()
            brand = (row.get("Brand") or "").strip()
            if not name or not brand:
                stats["drop_no_name"] += 1
                continue

            gender = gender_from_name(name)
            if not gender:
                stats["drop_no_gender"] += 1
                continue

            conc = (row.get("Concentration") or "NA").strip()
            if NOT_A_PERFUME.search(conc + " | " + name):
                stats["drop_not_perfume"] += 1
                continue

            tiers, kept, dropped = parse_notes(row, lex, quals, derived_cache)
            stats["notes_dropped"] += dropped
            if len(kept) < 3:
                stats["drop_too_few_notes"] += 1
                continue
            if not (tiers["heart"] or tiers["base"]):
                stats["drop_no_heart_or_base"] += 1
                continue

            fams = family_vector(kept, lex)
            if not fams:
                stats["drop_no_profile"] += 1
                continue

            try:
                year = int(float(row.get("Release_Year")))
                if not (1850 <= year <= 2026):
                    year = None
            except Exception:
                year = None
            try:
                rating = round(float(row.get("Rating_Value")), 1)
            except Exception:
                rating = None
            try:
                votes = int(float(row.get("Rating_Count")))
            except Exception:
                votes = None

            disp = clean_name(name, brand, year, conc)
            key = dedupe_key(brand, disp)
            if key in curated:
                stats["drop_already_curated"] += 1
                continue
            if key in seen_keys:
                stats["drop_duplicate_in_source"] += 1
                continue
            seen_keys.add(key)

            base_id = slugify(brand + "-" + disp)[:60] or slugify(brand + "-" + name)[:60]
            pid = base_id
            n = 2
            while pid in seen_ids:
                pid = f"{base_id}-{n}"
                n += 1
            seen_ids[pid] = True

            season = derive_season(tiers, lex, name)
            strength = derive_strength(conc, fams, tiers, name)
            occasion = derive_occasion(fams, strength, season)
            seed = int(hashlib.md5(pid.encode()).hexdigest()[:8], 16)
            desc_fa, desc_en = describe(tiers, fams, season, strength,
                                        year, rating, votes, lex, seed)

            pick = bool(rating and votes and rating >= 7.0 and votes >= 50)
            used_notes.update(kept)

            rec = {
                "id": pid, "name": disp, "brand": brand, "gender": gender,
                "families": fams, "occasion": occasion, "season": season,
                "strength": strength, "desc": desc_fa, "descEn": desc_en,
                "notes": {"top": [slugify(n) for n in tiers["top"]],
                          "heart": [slugify(n) for n in tiers["heart"]],
                          "base": [slugify(n) for n in tiers["base"]]},
                "src": "robo",
            }
            if year:
                rec["year"] = year
            if rating is not None and votes:
                rec["rating"] = rating
                rec["votes"] = votes
            if conc and conc != "NA":
                rec["conc"] = conc
            perf = (row.get("Perfumers") or "NA").strip()
            if perf and perf != "NA":
                rec["perfumer"] = perf.split("/")[0].strip()[:60]
            rec["pick"] = pick
            records.append(rec)
            stats["kept"] += 1
            stats["pick" if pick else "rest"] += 1

    # ------------------------------------------------------------ emit files
    picks, rest = [], []
    for r in records:
        (picks if r.pop("pick") else rest).append(r)
    os.makedirs(OUT_DIR, exist_ok=True)
    with open(os.path.join(OUT_DIR, "library-picks.json"), "w", encoding="utf-8") as f:
        json.dump(picks, f, ensure_ascii=False, separators=(",", ":"))
    with open(os.path.join(OUT_DIR, "library-rest.json"), "w", encoding="utf-8") as f:
        json.dump(rest, f, ensure_ascii=False, separators=(",", ":"))

    names = {}
    for raw in sorted(used_notes):
        names[slugify(raw)] = [lex[raw][0], lex[raw][1]]
    with open(os.path.join(OUT_DIR, "noteNames.js"), "w", encoding="utf-8") as f:
        f.write("/**\n * Display names for every note used by the imported library.\n"
                " * [fa, en] per slug. Generated by tools/import_library.py — do not edit.\n"
                " * The 100 curated perfumes keep using the `notes` section of the\n"
                " * locale files; this is the overflow vocabulary for the library.\n */\n")
        f.write("export const NOTE_NAMES = ")
        json.dump(names, f, ensure_ascii=False, indent=0)
        f.write(";\n")

    report = [
        "Odora ROBO library import — report",
        "=" * 40,
        f"source rows                 {stats['rows']}",
        f"  dropped: no name/brand    {stats['drop_no_name']}",
        f"  dropped: gender unknown   {stats['drop_no_gender']}",
        f"  dropped: not a perfume    {stats['drop_not_perfume']}",
        f"  dropped: <3 known notes   {stats['drop_too_few_notes']}",
        f"  dropped: no heart/base    {stats['drop_no_heart_or_base']}",
        f"  dropped: no profile       {stats['drop_no_profile']}",
        f"  dropped: already curated  {stats['drop_already_curated']}",
        f"  dropped: dupe in source   {stats['drop_duplicate_in_source']}",
        f"individual notes rejected   {stats['notes_dropped']} (not in the whitelist)",
        "-" * 40,
        f"IMPORTED                    {stats['kept']}",
        f"  recommendable (picks)     {len(picks)}",
        f"  catalogue-only (rest)     {len(rest)}",
        f"distinct notes used         {len(used_notes)}",
        f"  authored in the lexicon   {authored}",
        f"  admitted as variants      {sum(1 for v in derived_cache.values() if v)} (e.g. 'lavender absolute' -> lavender)",
        f"gender split                {Counter(r['gender'] for r in records)}",
        f"season split                {Counter(r['season'] for r in records)}",
        f"strength split              {Counter(r['strength'] for r in records)}",
    ]
    txt = "\n".join(report)
    open(os.path.join(ROOT, "tools", "import_report.txt"), "w", encoding="utf-8").write(txt + "\n")
    print(txt)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit("usage: python tools/import_library.py <parfumo_data_clean.csv>")
    main(sys.argv[1])
