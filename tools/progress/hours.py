"""Man-hour model. Ranges are [low, likely, high]. Assumptions are listed in RATES and printed on the page."""
import re
from data import derived
DOCS = open('/home/claude/work/docs.txt').read().split()
WEB = re.compile(r'publish|web-map|preview|progressive|cell-outline|acres-bar|merge|in-gore')
PAR = re.compile(r'lot|tract|sheet|redraw|transcription|plan-faces|fit|parcel|farms|home-lots|sections-geometry|plat|conflict-sweep|holders|draws|allotment|ohio-company')
THEME = re.compile(r'^(treaties|acquisition|federal|protected|subsurface|water|co-water|boundaries|county|state-bound|veterans|vets|vmd|surname|territorial|present|parent|international|glo)')

RATES = {
 "connor_per_session": [0.25, 0.5, 1.0],   # hours of Connor's own time per documented working session (review, decisions, running scripts, downloads)
 "ai_per_session":     [1.0, 2.0, 4.0],   # hours of AI-assisted processing per session (reading, coding, transcription passes, builds)
 "undocumented":       [1.2, 1.5, 2.0],   # working sessions per written session doc (some sessions left no doc)
 "fed_base_connor":    [100, 160, 260],   # federal 30-state build, 28 Jul to 9 Nov 2026, before session docs were kept
 "fed_base_ai":        [60, 120, 240],
 "site_base_connor":   [30, 60, 100],     # first main-map page, tiles and name index
 "site_base_ai":       [40, 80, 160],
 # equivalent fully manual effort, minutes per item
 "m_abstract":   [1.0, 1.5, 2.0],   # type one index or register line by hand
 "m_place_fed":  [0.5, 1.0, 1.5],   # place one PLSS legal description by hand
 "m_place_state":[1.0, 2.0, 3.0],   # place one metes-and-bounds grant on a dated county and stream map by hand
 "m_poly_grid":  [2.0, 3.0, 5.0],   # draw one lot of a regular lotting plan
 "m_poly_mb":    [15, 25, 40],      # trace or plot one irregular tract and fit it
}

def classify(doc):
    if WEB.search(doc): return "web"
    if PAR.search(doc): return "parcel"
    return "db"

def sessions():
    per = {}   # state ab -> {web,db,parcel}
    theme = {"web":0,"db":0,"parcel":0}
    for d in DOCS:
        pre = d.split('-')[0].upper()
        c = classify(d)
        if THEME.match(d) or len(pre) != 2:
            theme[c] += 1
        else:
            per.setdefault(pre, {"web":0,"db":0,"parcel":0})[c] += 1
    return per, theme

def mul(n, r): return [n*x for x in r]
def mulr(a, b): return [x*y for x, y in zip(a, b)]
def add(*rs): return [sum(x) for x in zip(*rs)]

def model():
    per, theme = sessions()
    rows = derived()
    fed = [r for r in rows if r["kind"] == "federal"]
    fed_recs = sum(r["rec"][0] for r in fed)
    out = {}
    for r in rows:
        s = per.get(r["ab"], {"web":0,"db":0,"parcel":0})
        cat = {k: {"you": mulr(mul(v, RATES["connor_per_session"]), RATES["undocumented"]), "ai": mulr(mul(v, RATES["ai_per_session"]), RATES["undocumented"])} for k, v in s.items()}
        if r["kind"] == "federal":   # share of the pre-doc federal build by patent count
            f = r["rec"][0]/fed_recs
            cat["db"]["you"] = add(cat["db"]["you"], mul(f, RATES["fed_base_connor"]))
            cat["db"]["ai"] = add(cat["db"]["ai"], mul(f, RATES["fed_base_ai"]))
        on = r["rec"][0]
        polys = {"Vermont":38454,"New Hampshire":7207,"Connecticut":501,"Rhode Island":152,"New Jersey":146,
                 "Pennsylvania":10907,"Massachusetts":2971,"Maine":3083,"Delaware":79,"District of Columbia":15,"Maryland":2209,"West Virginia":755,"Tennessee":6687,"New York":2718,
                 "Kentucky":8270,"Georgia":0,"Ohio":915+120}.get(r["name"], 0)
        grid_lots = r["name"] in ("Vermont","New Hampshire","Tennessee","Kentucky","New York","Ohio","Maine")
        place = RATES["m_place_fed"] if r["kind"] == "federal" else RATES["m_place_state"]
        manual = add(mul(on, RATES["m_abstract"]), mul(on, place), mul(polys, RATES["m_poly_grid"] if grid_lots else RATES["m_poly_mb"]))
        manual = [round(x/60) for x in manual]
        spent_you = add(*[c["you"] for c in cat.values()])
        spent_ai = add(*[c["ai"] for c in cat.values()])
        out[r["name"]] = dict(sessions=s, cat={k:{kk:[round(x,1) for x in vv] for kk,vv in v.items()} for k,v in cat.items()},
                              you=[round(x) for x in spent_you], ai=[round(x) for x in spent_ai],
                              manual=manual, polys=polys, left_c=r["left_c"], left_p=r["left_p"])
    th = {k: {"you": mulr(mul(v, RATES["connor_per_session"]), RATES["undocumented"]), "ai": mulr(mul(v, RATES["ai_per_session"]), RATES["undocumented"])} for k, v in theme.items()}
    th["web"]["you"] = add(th["web"]["you"], RATES["site_base_connor"])
    th["web"]["ai"] = add(th["web"]["ai"], RATES["site_base_ai"])
    return out, th, theme

if __name__ == "__main__":
    out, th, theme = model()
    print("theme sessions", theme)
    tot = lambda key, i: sum(v[key][i] for v in out.values())
    for i, lab in enumerate(["low","likely","high"]):
        cat_tot = {c: round(sum(v["cat"][c]["you"][i]+v["cat"][c]["ai"][i] for v in out.values()) + th[c]["you"][i]+th[c]["ai"][i]) for c in ("web","db","parcel")}
        print(lab, "you", tot("you",i)+round(sum(th[c]["you"][i] for c in th)), "ai", tot("ai",i)+round(sum(th[c]["ai"][i] for c in th)),
              "manual", tot("manual",i), "leftC", tot("left_c",i), "leftP", tot("left_p",i), cat_tot)
    for n in ("South Carolina","Vermont","Ohio","North Carolina"): print(n, out[n])
