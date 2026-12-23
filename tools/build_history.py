#!/usr/bin/env python3
"""Build lib/history/: state borders and flags for the map's year slider.

Usage: build_history.py <historical-basemaps clone> <node_modules dir> <extra.json> <output dir>
Needs shapely, and mapshaper + country-flag-icons in node_modules. extra.json holds the Natural Earth
shapes of Kosovo and Palestine (from world-atlas, countries-50m).

Borders: https://github.com/aourednik/historical-basemaps (GPL-3.0). The dataset is a work in progress, so
known errors that matter for this map are corrected below, always by reusing a shape from another year.
The only hand-drawn shape is West Galicia (1795-1809), which follows the Pilica, Vistula and Bug rivers.
"""
import json, os, re, subprocess, sys, tempfile
from concurrent.futures import ProcessPoolExecutor
from shapely.geometry import Polygon, box, mapping, shape
from shapely.ops import polylabel, unary_union

SRC, NODE, EXTRA, OUT = sys.argv[1:5]
YEARS = [1800, 1815, 1872, 1880, 1900, 1914, 1920, 1930, 1938, 1945, 1960, 1994, 2010]
FRAME = box(0, 37, 53, 63)  # the page fades out well inside this frame
WEST_GALICIA = Polygon([(19.6, 50.4), (19.69, 50.77), (19.87, 51.09), (19.88, 51.36), (20.02, 51.53), (20.58, 51.62),
    (21.19, 51.78), (21.28, 51.86), (21.2, 52.15), (21.1, 52.4), (21.4, 52.6), (22.3, 52.65), (23.2, 52.25), (23.65, 52.08),
    (23.6, 51.5), (24.1, 50.85), (23.0, 50.4), (21.7, 50.3), (20.3, 50.0)])

# Only these states are coloured; the rest stay neutral, to keep the map calm. Each keeps one colour from its flag
# through all the years (Russia and the USSR share one), chosen so that neighbours never look alike.
COLORS = {"austria_e": "#f0b429", "ah": "#f0b429", "hungary": "#2f9e63", "poland": "#f08bb4", "ukraine": "#3f8ee0",
    "russia_e": "#b3261e", "soviet": "#b3261e", "ussr": "#b3261e", "russia": "#b3261e", "czechoslovakia": "#5b6fb5",
    "czechia": "#5b6fb5", "prussia": "#5a5f66"}
FOCUS = {"austria_e", "ah", "hungary", "russia_e", "soviet", "ussr", "russia", "poland", "ukraine", "czechoslovakia", "czechia"}
# id: (Hebrew name, flag)
UNITS = {
    "austria_e": ("האימפריה האוסטרית", "habsburg"), "ah": ("אוסטרו-הונגריה", "ah"), "austria": ("אוסטריה", "AT"),
    "hungary": ("הונגריה", "HU"), "prussia": ("פרוסיה", "prussia"), "germany_e": ("האימפריה הגרמנית", "reich"),
    "germany_w": ("גרמניה (ויימאר)", "DE"), "germany_n": ("גרמניה", "reich"), "germany": ("גרמניה", "DE"),
    "gdr": ("מזרח גרמניה", "gdr"), "frg": ("מערב גרמניה", "DE"),
    "zone_us": ("גרמניה, אזור כיבוש אמריקאי", "US"), "zone_gb": ("גרמניה, אזור כיבוש בריטי", "GB"),
    "zone_fr": ("גרמניה, אזור כיבוש צרפתי", "FR"), "zone_su": ("גרמניה, אזור כיבוש סובייטי", "ussr"),
    "russia_e": ("האימפריה הרוסית", "RU"), "soviet": ("רוסיה הסובייטית", "ussr"), "ussr": ("ברית המועצות", "ussr"),
    "russia": ("רוסיה", "RU"), "ukraine": ("אוקראינה", "UA"), "belarus": ("בלארוס", "belarus94"),
    "belarus10": ("בלארוס", "BY"), "moldova": ("מולדובה", "MD"), "georgia": ("גאורגיה", "GE"),
    "armenia": ("ארמניה", "AM"), "azerbaijan": ("אזרבייג'ן", "AZ"), "kazakhstan": ("קזחסטן", "KZ"),
    "poland": ("פולין", "PL"), "krakow": ("הרפובליקה של קרקוב", "krakow"), "czechoslovakia": ("צ'כוסלובקיה", "CZ"),
    "czechia": ("צ'כיה", "CZ"), "slovakia": ("סלובקיה", "SK"), "danzig": ("דנציג", None),
    "lithuania": ("ליטא", "LT"), "latvia": ("לטביה", "LV"), "estonia": ("אסטוניה", "EE"), "finland": ("פינלנד", "FI"),
    "sweden": ("שוודיה", "SE"), "norway": ("נורווגיה", "NO"), "sweden_norway": ("שוודיה ונורווגיה", "SE"),
    "denmark": ("דנמרק", "DK"), "denmark_norway": ("דנמרק ונורווגיה", "DK"), "iceland_dk": ("איסלנד (דנמרק)", "DK"),
    "iceland": ("איסלנד", "IS"), "uk": ("בריטניה", "GB"), "ireland": ("אירלנד", "IE"),
    "france": ("צרפת", "FR"), "france_b": ("צרפת", "bourbon"), "netherlands": ("הולנד", "NL"),
    "belgium": ("בלגיה", "BE"), "luxembourg": ("לוקסמבורג", "LU"), "switzerland": ("שווייץ", "CH"),
    "spain": ("ספרד", "spain"), "portugal_k": ("פורטוגל", "portugal_k"), "portugal": ("פורטוגל", "portugal"),
    "italy": ("איטליה", "IT"), "sardinia": ("ממלכת סרדיניה", None), "naples": ("ממלכת שתי הסיציליות", None),
    "papal": ("מדינת האפיפיור", None), "tuscany": ("טוסקנה", None), "bavaria": ("בוואריה", "bavaria"),
    "saxony": ("סקסוניה", "saxony"), "wurttemberg": ("וירטמברג", "wurttemberg"), "hanover": ("הנובר", "hanover"),
    "baden": ("באדן", "baden"), "ottoman": ("האימפריה העות'מאנית", "ottoman"), "turkey": ("טורקיה", "TR"),
    "greece": ("יוון", "greece_k"), "greece94": ("יוון", "GR"), "bulgaria": ("בולגריה", "BG"),
    "romania": ("רומניה", "RO"), "serbia_k": ("סרביה", "serbia_k"), "serbia": ("סרביה", "serbia_k"),
    "montenegro": ("מונטנגרו", None), "yugoslavia": ("יוגוסלביה", "yugoslavia"), "albania": ("אלבניה", "AL"),
    "croatia": ("קרואטיה", "HR"), "slovenia": ("סלובניה", "SI"), "bosnia": ("בוסניה והרצגובינה", "BA"),
    "macedonia": ("מקדוניה", "MK"), "kosovo": ("קוסובו", None), "cyprus": ("קפריסין", "CY"),
    "mandate": ("ארץ ישראל (המנדט הבריטי)", "GB"), "israel": ("ישראל", "IL"),
    "territories": ("הגדה המערבית ורצועת עזה", None), "transjordan": ("עבר הירדן (המנדט הבריטי)", "GB"),
    "jordan": ("ירדן", "JO"), "syria_fr": ("סוריה ולבנון (המנדט הצרפתי)", "FR"), "syria": ("סוריה", None),
    "lebanon": ("לבנון", "LB"), "iraq_gb": ("עיראק (המנדט הבריטי)", "GB"), "iraq": ("עיראק", None),
    "egypt_o": ("מצרים (בחסות עות'מאנית)", "ottoman"), "egypt_gb": ("מצרים (בשליטה בריטית)", "GB"),
    "egypt_k": ("מצרים", "egypt_k"), "egypt": ("מצרים", "EG"), "persia": ("פרס", None), "iran": ("איראן", None),
    "saudi": ("ערב הסעודית", "SA"), "libya_it": ("לוב (איטליה)", "IT"), "libya_gb": ("לוב (שליטה בריטית)", "GB"),
    "libya_fr": ("לוב (שליטה צרפתית)", "FR"), "libya": ("לוב", None), "tunisia_fr": ("תוניסיה (צרפת)", "FR"),
    "tunisia": ("תוניסיה", "TN"), "algeria_fr": ("אלג'יריה (צרפת)", "FR"), "algeria": ("אלג'יריה", "DZ"),
    "morocco": ("מרוקו", "MA"), "morocco_fr": ("מרוקו (צרפת)", "FR"), "morocco_es": ("מרוקו הספרדית", "spain"),
}
R = lambda y, a, b: a <= y <= b


def unit(n, s, y):
    """Dataset name + sovereign -> unit id (None: drawn neutral)."""
    n = (n or "").strip()
    if n in ("Israel",) and y < 1948: return "mandate"
    if n == "Austrian Netherlands": return "france"
    if n == "Venetia" or (n in ("Lombardy", "Modena", "Parma") and y == 1815): return "austria_e"
    if n == "Bosnia-Herzegovina": return "ah" if y >= 1880 else "ottoman"
    if n in ("Algiers", "Tunis", "Tripolitania", "Cyrenaica"): return "ottoman"
    if n in ("Georgia", "Armenia", "Azerbaijan") and y < 1990: return "russia_e" if y == 1914 else "soviet" if y == 1920 else "ussr"
    if n in ("USSR", "White Russia", "Ukraine", "South Russia") and y < 1990: return "soviet" if y == 1920 else "ussr"
    if n.startswith("Algeria"): return "algeria" if y >= 1994 else "algeria_fr"
    if n == "Tunisia": return "tunisia" if y >= 1960 else "tunisia_fr"
    if n.startswith("Morocco"): return "morocco_fr" if R(y, 1914, 1945) else "morocco"
    if n == "Spanish Morocco": return "morocco_es" if y < 1960 else "morocco"
    if n.startswith("Iceland"): return "iceland" if y >= 1920 else "iceland_dk"
    if n == "Egypt": return "ottoman" if y == 1815 else "egypt_o" if y < 1914 else "egypt_gb" if y < 1930 else "egypt_k" if y < 1953 else "egypt"
    if n == "Germany" or n == "German Empire" or n == "East Prussia":
        return "germany_e" if y <= 1914 else "germany_w" if y <= 1930 else "germany_n" if y == 1938 else "germany"
    if n == "Byelarus": return "belarus" if y == 1994 else "belarus10"
    if n == "Greece": return "greece" if y < 1978 else "greece94"
    if n == "France": return "france_b" if y == 1815 else "france"
    if n == "Portugal": return "portugal_k" if y < 1911 else "portugal"
    if n == "Mesopotamia (GB)": return "iraq" if y == 1938 else "iraq_gb"
    if n in ("Hejaz", "Emirate of Bin Shal'an"): return "saudi" if y == 1938 else None
    if n == "Libya" and y < 1950: return "libya_it"
    if (s or "").startswith("United Kingdom of Netherlands"): return "netherlands"
    return {
        "Austrian Empire": "austria_e", "Austria Hungary": "ah", "Austro-Hungarian Empire": "ah", "Austria": "austria",
        "Hungary": "hungary", "Prussia": "prussia", "East Germany": "gdr", "West Germany": "frg", "Saar Protectorate": "zone_fr",
        "Germany (USA)": "zone_us", "Germany (UK)": "zone_gb", "Germany (France)": "zone_fr", "Germany (Soviet)": "zone_su",
        "Russian Empire": "russia_e", "Grand Duchy of Finland": "russia_e", "Russia": "russia", "Ukraine": "ukraine",
        "Moldova": "moldova", "Georgia": "georgia", "Armenia": "armenia", "Azerbaijan": "azerbaijan", "Kazakhstan": "kazakhstan",
        "Poland": "poland", "Republic of Kraków": "krakow", "Czechoslovakia": "czechoslovakia", "Czech Republic": "czechia",
        "Slovakia": "slovakia", "Danzig": "danzig", "Lithuania": "lithuania", "Latvia": "latvia", "Estonia": "estonia",
        "Finland": "finland", "Sweden": "sweden", "Norway": "norway", "Sweden–Norway": "sweden_norway", "Denmark": "denmark",
        "Denmark-Norway": "denmark_norway", "United Kingdom": "uk", "Kingdom of Ireland": "uk",
        "United Kingdom of Great Britain and Ireland": "uk", "Ireland": "ireland", "Batavian Republic": "netherlands",
        "Netherlands": "netherlands", "Belgium": "belgium", "Luxembourg": "luxembourg", "Switzerland": "switzerland",
        "Helvetic Republic": "switzerland", "Spain": "spain", "Italy": "italy", "Kingdom of Italy": "italy",
        "Kingdom of Sardinia": "sardinia", "Kingdom of the Two Sicilies": "naples", "Papal States": "papal", "Tuscany": "tuscany",
        "Bavaria": "bavaria", "Palatinate": "bavaria", "Saxony": "saxony", "Württemberg": "wurttemberg", "Hanover": "hanover",
        "Baden": "baden", "Ottoman Empire": "ottoman", "Ottoman Sultanate": "ottoman", "Turkey": "turkey",
        "Republic of Turkey": "turkey", "Bulgaria": "bulgaria", "Romania": "romania", "Serbia": "serbia" if y > 1990 else "serbia_k",
        "Montenegro": "montenegro", "Yugoslavia": "yugoslavia", "Albania": "albania", "Croatia": "croatia", "Slovenia": "slovenia",
        "Bosnia and Herzegovina": "bosnia", "Macedonia": "macedonia", "Cyprus": "cyprus", "Israel": "israel",
        "Mandatory Palestine (GB)": "mandate", "Jordan": "jordan" if y > 1946 else "transjordan", "Syria (France)": "syria_fr",
        "Syria": "syria", "Lebanon": "lebanon", "Iraq": "iraq", "Persia": "persia", "Iran": "iran", "Saudi Arabia": "saudi",
        "Libya (IT)": "libya_it", "Tripolitana (UK Lybia)": "libya_gb", "Cyraneica (UK Lybia)": "libya_gb",
        "Fezzan (Frech Lybia)": "libya_fr", "Libya": "libya",
    }.get(n)


def load(y):
    out = []
    for f in json.load(open(f"{SRC}/geojson/world_{y}.geojson"))["features"]:
        if f["geometry"]:
            g = shape(f["geometry"]).buffer(0).intersection(FRAME)
            if not g.is_empty:
                p = f["properties"]
                out.append((p.get("NAME"), p.get("SUBJECTO"), g))
    return out


def named(y, *names):
    return unary_union([g for n, _, g in load(y) if n in names]).buffer(0.02)


def spots(g):
    """Points deep inside the state and inside the region, best first: places for its name on the map."""
    g = g.intersection(box(11, 44, 38, 57))
    out = []
    while len(out) < 8 and not g.is_empty:
        big = max(getattr(g, "geoms", [g]), key=lambda x: x.area)
        if big.area < 0.3: break
        c = polylabel(big, 0.1)
        out.append([round(c.y, 2), round(c.x, 2)])
        g = g.difference(c.buffer(1.3))
    return out


def year(y):
    U = {}
    for n, s, g in load(y):
        k = unit(n, s, y) or "none"
        U.setdefault(k, []).append(g)
    U = {k: unary_union(v) for k, v in U.items()}

    def give(area, to, *frm):
        """Move the part of `area` held by the units in `frm` to `to`."""
        got = [U[k].intersection(area) for k in frm if k in U and k != to]
        for k in frm:
            if k in U and k != to: U[k] = U[k].difference(area)
        U[to] = unary_union(([U[to]] if to in U else []) + got)

    extra = {f["properties"]["name"]: shape(f["geometry"]).buffer(0.02) for f in json.load(open(EXTRA))["features"]}
    if y == 1800:
        give(WEST_GALICIA, "austria_e", "prussia")
    if y == 1815:
        give(named(1872, "Austria Hungary"), "austria_e", "russia_e")
        give(named(1872, "Russian Empire"), "russia_e", "austria_e")
        give(named(1994, "Belgium"), "netherlands", "austria_e")
    if R(y, 1815, 1900):
        give(named(1994, "Georgia", "Azerbaijan", "Armenia"), "russia_e", "persia")
    if R(y, 1815, 1914):
        give(named(1994, "Moldova"), "russia_e", "ottoman", "romania")
    if y == 1815 or R(y, 1880, 1914):
        give(named(1994, "Ukraine"), "russia_e", "ottoman", "romania")
    if y == 1872:
        give(named(1880, "Romania"), "romania", "ottoman")
    if y in (1872, 1880):
        far = U["greece"].difference(named(1900, "Greece"))
        give(far, "ottoman", "greece")
    if R(y, 1872, 1900):
        give(named(1914, "German Empire"), "germany_e", "france")
        give(extra["Kosovo"], "ottoman", "serbia_k")
    if y == 1914:
        give(named(1994, "Turkey"), "ottoman", "bulgaria")
    if y == 1920:
        give(named(1994, "Turkey"), "ottoman", "none")
    if y in (1920, 1930, 1938):
        give(named(1945, "Jordan"), "transjordan", "iraq_gb", "iraq")
    if y == 1960:
        w = extra["Palestine"]
        give(w.intersection(box(34.8, 31, 36, 33)), "jordan", "israel")
        give(w.intersection(box(34, 31, 34.7, 32)), "egypt", "israel")
    if y >= 1994:
        give(extra["Palestine"], "territories", "israel")
    if y == 2010:
        give(extra["Kosovo"], "kosovo", "serbia")
    # overlaps in the source: the smaller unit wins
    done, feats = [], []
    for k, g in sorted(U.items(), key=lambda x: x[1].area):
        if done: g = g.difference(unary_union(done))
        done.append(g)
        g = unary_union([p for p in getattr(g, "geoms", [g]) if p.geom_type == "Polygon" and p.area > 0.004])
        if not g.is_empty: feats.append({"type": "Feature", "properties": {"u": k, "at": spots(g)} if k in FOCUS or (k == "prussia" and y == 1800) else {"u": k}, "geometry": mapping(g)})
    with tempfile.TemporaryDirectory() as t:
        json.dump({"type": "FeatureCollection", "features": feats}, open(t + "/a.json", "w"))
        subprocess.run([f"{NODE}/.bin/mapshaper", t + "/a.json", "snap", "snap-interval=0.01", "-simplify", "visvalingam", "interval=2500", "keep-shapes",
                        "-clean", "-o", f"{OUT}/{y}.json", "format=geojson", "precision=0.01"], check=True, capture_output=True)
    return y, [f["properties"]["u"] for f in feats], os.path.getsize(f"{OUT}/{y}.json")


def bars(*c, v=False):
    n = len(c)
    return "".join(f'<path fill="{x}" d="M{i*30/n:g} 0h{30/n:g}v20h-{30/n:g}z"/>' if v else f'<path fill="{x}" d="M0 {i*20/n:g}h30v{20/n:g}H0z"/>' for i, x in enumerate(c))


STAR = "M{x} {y}l{a} {b}"
CRESCENT = '<circle cx="12" cy="10" r="5" fill="#fff"/><circle cx="13.4" cy="10" r="4" fill="{c}"/>'
star = lambda cx, cy, r, c: '<path fill="%s" d="M%s z"/>' % (c, "L".join("%.2f %.2f " % (cx + (r if i % 2 == 0 else r * .4) * __import__("math").sin(i * .62832), cy - (r if i % 2 == 0 else r * .4) * __import__("math").cos(i * .62832)) for i in range(10)))
# Flags that changed since, simplified (no coats of arms). viewBox 30x20.
DRAWN = {
    "habsburg": bars("#1a1a1a", "#f6c700"), "ah": bars("#c8102e", "#fff", "#c8102e") + '<path fill="#2f7d4f" d="M15 13.33h15V20H15z"/>',
    "prussia": bars("#1a1a1a", "#fff"), "reich": bars("#1a1a1a", "#fff", "#d00c27"),
    "gdr": bars("#1a1a1a", "#d00", "#ffce00") + '<circle cx="15" cy="10" r="3.4" fill="none" stroke="#c9a227" stroke-width="1.2"/>',
    "ussr": bars("#cd1f1f") + star(6, 5, 3, "#ffd700"), "belarus94": bars("#fff", "#d22730", "#fff"),
    "krakow": bars("#fff", "#2b5cab"), "bourbon": bars("#fdfdfb"), "spain": '<path fill="#c60b1e" d="M0 0h30v20H0z"/><path fill="#ffc400" d="M0 5h30v10H0z"/>',
    "portugal_k": bars("#2a57a5", "#fff", v=True), "portugal": '<path fill="#da291c" d="M0 0h30v20H0z"/><path fill="#046a38" d="M0 0h12v20H0z"/><circle cx="12" cy="10" r="3.2" fill="#ffe900"/>',
    "bavaria": bars("#fff", "#4a90d0"), "saxony": bars("#fff", "#2f8f4e"), "wurttemberg": bars("#1a1a1a", "#c8102e"),
    "hanover": bars("#f6c700", "#fff"), "baden": bars("#f6c700", "#c8102e", "#f6c700"),
    "ottoman": bars("#c8102e") + CRESCENT.format(c="#c8102e") + star(19, 10, 2.6, "#fff"),
    "greece_k": bars("#2a6bb8") + '<path fill="#fff" d="M13 0h4v8h13v4H17v8h-4v-8H0V8h13z"/>',
    "serbia_k": bars("#c6363c", "#0c4076", "#fff"), "yugoslavia": bars("#1f4aa0", "#fff", "#d2232a"),
    "egypt_k": bars("#0b7a3e") + CRESCENT.format(c="#0b7a3e") + star(19, 10, 1.8, "#fff"),
}

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    used = set()
    with ProcessPoolExecutor(4) as ex:
        for y, us, size in ex.map(year, YEARS):
            used |= set(us)
            print(y, size // 1024, "KB", len(us))
    flags = {}
    for u in used & (FOCUS | {"prussia"}):
        f = UNITS[u][1]
        if not f or f in flags: continue
        if f in DRAWN: flags[f] = {"box": "0 0 30 20", "svg": DRAWN[f]}
        else:
            s = open(f"{NODE}/country-flag-icons/3x2/{f}.svg").read()
            assert " id=" not in s and "style" not in s, f
            flags[f] = {"box": re.search(r'viewBox="([^"]+)"', s)[1], "svg": re.search(r"<svg[^>]*>(.*)</svg>", s, re.S)[1].strip()}
    json.dump({"years": YEARS, "units": {u: UNITS[u] for u in sorted(used - {"none"})}, "flags": flags, "colors": COLORS},
              open(f"{OUT}/index.json", "w"), ensure_ascii=False, separators=(",", ":"))
    print("index", os.path.getsize(f"{OUT}/index.json") // 1024, "KB")
