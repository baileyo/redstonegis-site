"""State-by-state status table for the progress page.

Every figure is either read from the live site (index.html META stats, glo_grid_v74.txt)
or taken from the project's method and publish logs, or is a stated estimate.
Fields marked est=True are judgments; their basis is given in `note`.
"""
import json

AREA = json.load(open('/home/claude/work/area_cov.json'))
GRID = json.load(open('/home/claude/work/grid_stats.json'))
META = json.load(open('/home/claude/work/meta.json'))['stats']
SD = json.load(open('/home/claude/work/sdata.json'))
NOSUM = {'Virginia','West Virginia','Kentucky','Maryland','Georgia','Vermont','Maine','Hawaii','Tennessee','New York'}

FED = ["Alabama","Alaska","Arizona","Arkansas","California","Colorado","Florida","Idaho","Illinois",
       "Indiana","Iowa","Kansas","Louisiana","Michigan","Minnesota","Mississippi","Missouri","Montana",
       "Nebraska","Nevada","New Mexico","North Dakota","Ohio","Oklahoma","Oregon","South Dakota","Utah",
       "Washington","Wisconsin","Wyoming"]
AB = {"Alabama":"AL","Alaska":"AK","Arizona":"AZ","Arkansas":"AR","California":"CA","Colorado":"CO",
 "Connecticut":"CT","Delaware":"DE","District of Columbia":"DC","Florida":"FL","Georgia":"GA","Hawaii":"HI",
 "Idaho":"ID","Illinois":"IL","Indiana":"IN","Iowa":"IA","Kansas":"KS","Kentucky":"KY","Louisiana":"LA",
 "Maine":"ME","Maryland":"MD","Massachusetts":"MA","Michigan":"MI","Minnesota":"MN","Mississippi":"MS",
 "Missouri":"MO","Montana":"MT","Nebraska":"NE","Nevada":"NV","New Hampshire":"NH","New Jersey":"NJ",
 "New Mexico":"NM","New York":"NY","North Carolina":"NC","North Dakota":"ND","Ohio":"OH","Oklahoma":"OK",
 "Oregon":"OR","Pennsylvania":"PA","Rhode Island":"RI","South Carolina":"SC","South Dakota":"SD",
 "Tennessee":"TN","Texas":"TX","Utah":"UT","Vermont":"VT","Virginia":"VA","Washington":"WA",
 "West Virginia":"WV","Wisconsin":"WI","Wyoming":"WY"}

# Project docs per state (count of claude/<ab>-*.md working-session docs, 10-28 Nov 2026)
DOCS = {"WV":35,"CT":26,"VT":20,"ME":16,"PA":13,"OH":14,"NJ":11,"RI":9,"TN":8,"NY":8,"NH":8,"KY":8,
        "MA":7,"GA":6,"VA":5,"DE":5,"SC":4,"HI":4,"MD":4,"NC":2,"TX":1}

# rec: [on map, est. total low, likely, high]; parcel: % of records with their own polygon
# stages: sources, harvested, placed, checked, published (0, .5, 1)
# left_c / left_p: hours still needed for coarse / parcel scale [low, likely, high]
S = {}
def st(name, kind, status, unit, rec, parcel, stages, left_c, left_p, acres=None, note="", page=False, est=True):
    S[name] = dict(name=name, ab=AB.get(name, "DC"), kind=kind, status=status, unit=unit, rec=rec,
                   parcel=parcel, stages=stages, left_c=left_c, left_p=left_p, acres=acres, note=note,
                   page=True, est=est)

# Federal patent parcels (1 Dec 2026): each patent's land description matched to BLM CadNSDI
# quarter-quarters and lots, or cut from the BLM section outline where BLM has the section undivided.
# Built on Connor's PC (data\Extract from GLO\Parcels, gpkg\<ST>_parcels.gpkg); figures in parcels_federal.csv.
import csv as _csv, os as _os
PARC = {r["name"]: r for r in _csv.DictReader(open(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "parcels_federal.csv")))}
def _pnote(n):
    r = PARC[n]; I = lambda k: int(r[k])
    live = I("patents") - I("cancelled")
    cut = I("aliquot_cut"); exact = I("exact_qq_or_lot")
    how = (f"{exact:,} on the BLM quarter-quarter or lot they name"
           + (f", {cut:,} cut from the BLM section outline (BLM has the section undivided)" if cut > 0.02 * live else "")
           + (f", {I('by_position'):,} placed by position where BLM numbers the quarter-quarter as a lot" if I('by_position') > 0.02 * live else ""))
    rest = (f"Whole section only (no aliquot given, or lot not found): {I('section'):,}. "
            f"Estimated from the township grid (no BLM sections, e.g. tracts): {I('grid_estimate'):,}. "
            + (f"Old-survey lots shown by their quarter: {I('quarter_for_lot'):,}. " if I('quarter_for_lot') else "") + f"Not placed (no section given): {I('none'):,}.")
    return (f"Parcels: {r['parcel_pct']}% of {live:,} patents have their own parcel polygon ({how}); "
            f"{r['polygon_pct']}% have some polygon. {rest} "
            f"Unique ground at parcel level: {I('unique_parcel_acres')/1e6:.1f} million acres.")

for n in FED:
    if n == "Ohio": continue
    pats = SD[n]["patents"]
    share = 0.86 if n == "Alaska" else 0.995
    pp = float(PARC[n]["parcel_pct"])
    st(n, "federal", "published", "BLM GLO patent", [pats, round(pats/share), round(pats/share), round(pats/share)],
       pp, [1,1,1,.5,1], [20,40,80] if n=="Alaska" else [2,4,8],
       [20,60,160] if n == "Alaska" else ([2,5,10] if pp >= 85 else [5,10,20]),
       acres="≈ record share",
       note="Completeness is the GLO search count reported on the main map (99.5% or more; Alaska 86%). "
            "On the main map placed at section centroid, inside the real township in 17 western states; parcels on the parcels map (parcels.html) since 2 Dec 2026. " + _pnote(n),
       est=False)

st("Ohio","federal","published","GLO patent; company and Fire Lands partitions",
   [META["Ohio"]["patents"], 134700, 140000, 150000], round(100 * int(PARC["Ohio"]["parcel_level"]) / META["Ohio"]["patents"]),
   [1,1,1,.5,1], [30,60,120], [20,40,80],
   acres="≈ record share",
   note="85,759 old-survey patents sit in their own ODNR section or lot; Donation Tract and Ohio Company share lots and Fire Lands sections are drawn; 601 Symmes deeds to buyers (1790–1814) on the map since 30 Nov–1 Dec 2026. "
        "State canal, school and road land sales and the Ohio Company's deeds to buyers still missing. VMD entrymen cards: 470 read, 189 of 388 entries on an ODNR survey (preview only, 11 Dec 2026). " + _pnote("Ohio"), page=True)

st("Texas","texas","published","Texas GLO land grant file",
   [META["Texas"]["patents"], 289957, 397983, 397983], 67, [1,1,1,.5,1], [20,40,80], [40,100,200],
   acres="164.7M acres mapped",
   note="Share = county-and-abstract surveys on the map, 296,352 of 397,983 (74.5%). 90% of mapped rows sit inside their own Railroad Commission survey polygon; the 296,604 surveys carrying a grant are on the parcels map (parcels.html) since 6 Dec 2026 (221 added 20 Dec 2026). Counting the 22,571 patents filed again under a later county, whose surveys are already drawn, 308,438 of 313,200 patented surveys (98.5%) are on the map; most of the 74,049 unmatched records were never patented.")
st("North Carolina","state","published","State Archives land grant file",
   [206518, 219791, 219791, 222000], 0, [1,1,1,.5,1], [10,20,40], [41000,62000,104000],
   note="Placed by grant-date county and named stream (112,705, of them 1,840 beside a named neighbour's grant) or spread over the county (93,286). Wake County plat pilot waiting on its 20-file sample. Parcels would mean plotting each metes-and-bounds survey.")
st("Virginia","state","published","Land Office patent or grant (LVA index)",
   [87421, 89718, 89718, 91000], 9.8, [1,1,1,.5,1], [5,15,30], [18000,27000,45000],
   note="Library of Virginia index; land now in Virginia. 1 entry in 100 unreadable in the catalog. 8,602 grants sit on their own tract outline from the Fauquier, Loudoun, Albemarle and central Virginia county maps; the 11,962 outlines are on the parcels map (parcels.html) since 6 Dec 2026.")
st("West Virginia","state","published","Land Office grant; WV state grant",
   [47197, 48500, 62000, 75000], 1.9, [1,.5,1,.5,1], [60,120,250], [9000,14000,25000],
   note="Phase 1 stream placement published 28–29 Nov. The State's own grants of 1864–1884 (1,234, read by eye from Dyer's 1896 index, vol. 2) added 1–2 Dec: 539 on their stream, 61 beside a neighbour, 634 spread over the county. The Sims Index is a subset of Dyer; no index of the few grants of 1885–1912 has been found; total is an estimate. 755 Monongahela tracts drawn from Forest Service maps; 895 grant tracts that close and match their stated acres within a factor of two are on the parcels map (parcels.html) since 11 Dec 2026.")
st("Kentucky","state","published","Land Office grant or sale",
   [135650, 137222, 140000, 145000], 6, [1,1,1,.5,1], [10,25,50], [22000,34000,55000],
   note="8,270 Jackson Purchase sales sit on their own quarter section; other series placed by stream and county. On the parcels map (parcels.html) since 5–6 Dec 2026.")
st("Maryland","state","published","Patent (MSA tract index)",
   [48678, 48873, 48873, 48873], 4.5, [1,1,1,.5,1], [20,40,80], [6000,9000,15000],
   note="Index-level completeness. Patentee names from the S1426 cards on 35,591 of 48,606 mapped patents (73%), live 2 Dec 2026; a second pass over the 20,142 unmatched cards is running. 2,209 Frey plat polygons (Anne Arundel, Howard) are built but not published: reuse permission not yet given. Resurveys are counted.")
st("Delaware","state","published","Duke of York record; Maryland patent",
   [803, 5000, 8000, 12000], 10, [1,.5,.5,.5,1], [20,40,80], [1500,2500,4500],
   note="175 Duke of York Record entries (the last placed 10 Dec 2026), 619 Maryland patents from 62 patent books, 6 Dutch patents and 3 NY Land Papers surveys. Penn-era warrants still to come; they need a FamilySearch sign-in. Total is an estimate. 79 Duke of York tracts, plotted from their courses, are on the parcels map (parcels.html).")
st("Pennsylvania","state","built","Warrant (Land Office register)",
   [0, 112945, 118843, 130000], 9.7, [1,1,1,.5,1], [40,90,200], [8000,13000,22000],
   note="112,922 warrants on the map, read from the registers by OCR and placed by township or warrant-date county; 5,898 unreadable ones left off. 10,907 tracts on surveyed lines from fitted warrantee maps in 14 counties and two Mercer townships (2,770 register warrants plus 8,137 map tracts). Two accuracy checks done (152 and 87 warrants). 10,576 tract polygons are on the parcels map (parcels.html): 1,800 in McKean, Warren and Elk, after 234 in McKean's eastern townships were taken down on 30 Dec 2026 because they were out of place; since 28 Dec 2026 1,033 in Erie County, drawn from 19 of its 21 warrantee township maps and typically 100 to 250 m off; 954 in Venango County, drawn from 19 of its 21 maps and often 100 m or more off; 588 in Bradford County, often 100 m or more off; 648 from Lackawanna County's maps, 69 of them just over the county line; 846 from Pike County's maps, 44 of them just over the county line and some 100 m or more off; 1,858 from Fayette County's maps, 43 of them just over the county line and some 100 m or more off, most traced by eye and rated medium confidence (the Saltlick, German, Perry and Brownsville and Redstone maps passed only a backup position test); 1,131 from Dauphin County's maps, 36 of them just over the county line and some 100 m or more off, all traced by eye and rated medium confidence (the Derry and Harrisburg maps passed only the backup test); and since 31 Dec 2026 1,718 from Washington County's maps, 23 of them just over the county line and some 100 m or more off, all traced by eye and rated medium confidence (the Canton and Union maps passed only the backup test). Held back: Erie's Greenfield and Venango townships and 69 low-confidence tracts, and in Venango County President and Rockland townships, most of Cranberry and about 100 tracts that fit poorly or could be a row out; and in Bradford County 896 of 1,484 tracts, mostly because 15 of its 43 map drawings could not be placed reliably; and in Lackawanna County the Providence (Scranton) map, not drawn because most of its entries are Connecticut lots, the Benton map, whose position could not be confirmed, and about 100 other tracts; and in Pike County 290 of 1,136 tracts, including all of the Porter and Delaware township maps, whose position could not be confirmed; and in Fayette County 209 of 2,067 tracts: the north and east part of the Stewart map, whose position is the least certain, and 167 others, mostly where tracts overlap or two maps disagree; and in Dauphin County 788 of 1,919 tracts: the Middle Paxton, Jefferson, Wayne, Rush and Williams maps, whose position could not be confirmed, the Reed map, whose position rests on only three shared tracts, and about 400 others that fit poorly, overlap or sit where two maps disagree; and in Washington County 440 of 2,158 tracts: the East Finley and West Finley maps, whose position could not be confirmed, the Morris map, which passed only narrowly after a second search, and 184 others that fit poorly, overlap or sit where two maps disagree. Warrantee township maps cover about 43% of the state.")
st("New Jersey","state","published","Proprietors' first title or survey",
   [40745, 42000, 46000, 50000], 0.4, [1,1,1,.5,1], [10,20,40], [7000,11000,18000],
   note="1664–1703 calendar plus 1704+ State Archives surveys. 146 tracts drawn in Bergen, Somerset and Newton. On the parcels map (parcels.html) since 5–6 Dec 2026.")
st("New York","state","published","Patent, Military Tract lot or Land Papers survey",
   [12920, 25000, 35000, 60000], 16, [1,.5,1,.5,1], [150,300,600], [5000,9000,16000],
   note="Big tracts filled; 2,665 Military Tract lots drawn. Quit-rent patents, Dutch patents, forfeited-estate sales, Oneida lot sales and 44 of French's undated State tracts added 29 Nov–3 Dec 2026. Macomb resales, Chenango Twenty Towns buyers, 579 Land Office sales and water grants of 1882–1900 and 227 refugee grantees added 10 Dec 2026; 61 of French's 78 undated State tracts now dated. 2,718 Military Tract lot outlines in all 28 townships on the parcels map (parcels.html): 269 in Ovid, Hector and Ulysses since 6 Dec, and since 14 Dec 2026 the 632 surveyed Cayuga County great lots and 1,817 lots drawn from the 1790s survey maps. 2,015 Holland Purchase lots in Chautauqua County added to the parcels map 2 Jan 2027. Total is a low-confidence estimate.")
st("South Carolina","state","published","State grant (grant-book index line)",
   [28992, 60000, 67000, 95000], 0, [1,.5,1,.5,1], [100,200,400], [15000,25000,45000],
   note="1790–1874 indexes (29,191 grants); colonial index (9,276 royal and 838 proprietary grants and 245 town lots shown, about 13,650 dated grants held); first three 1784–89 state grant volumes (372 of 496, 409 of 543 and 325 of 484 shown; the second and third added 10–11 Dec 2026). The later volumes of 1784–1789 grants, from film 22545 on, are not read and not counted volume by volume, so the total is an estimate.", page=True)
st("Georgia","state","published","Headright plat or lottery land lot",
   [179776, 185000, 200000, 215000], 71, [1,1,1,.5,1], [20,40,80], [3000,6000,11000],
   note="141,840 lottery lots drawn from the state's land-lot layer, with drawers named for 1832 (18,573 of 18,578) and 1827 (21,712 of 24,589; 450 lots with two drawers in the printed register); 37,973 headright plats placed by stream or county. On the parcels map (parcels.html) since 5–6 Dec 2026.")
st("Tennessee","state","published","NC grant on Tennessee land; Ocoee entry",
   [18314, 80000, 110000, 140000], 6, [1,.5,.5,.5,1], [150,300,500], [20000,33000,55000],
   note="Tennessee's own grants from 1806 are shown only as six district blocks; their total is a low-confidence estimate. 1,504 North Carolina grants that name only a district are placed by stream (951) or spread over the district (553). 6,687 Ocoee entries drawn on a rebuilt survey grid; their years, set from the price, were checked against about 970 entry slips. On the parcels map (parcels.html) since 5–6 Dec 2026.")
st("Vermont","state","published","Town charter (plus 244 NY surveys)",
   [479, 490, 500, 520], 70, [1,1,1,1,1], [5,15,30], [150,250,450],
   note="Unit of first title is the town. 38,454 proprietors' lots drawn in 187 towns (about 73% of the state's towns), all on the parcels map (parcels.html) since 6 Dec 2026.", page=True)
st("New Hampshire","state","published","First grant of a township",
   [178, 178, 178, 180], 16, [1,1,1,1,1], [5,10,20], [300,500,900],
   note="178 grants cover all 259 present places; since 11 Dec 2026 each fills its present towns on the main map. 38 town areas drawn lot by lot on the parcels map: 3,550 lots since 6 Dec 2026 and 3,612 more, in 21 towns, since 31 Dec, plus 45 outlines of single-owner grants of 1765 to 1775.")
st("Massachusetts","state","published","Root town",
   [141, 141, 141, 141], 9.7, [1,1,1,.5,1], [5,15,30], [300,600,1200],
   note="All 141 root towns, each filling its present area. Lots drawn in nineteen towns on the parcels map: Athol, Westminster, Becket and Williamstown (951 lots) since 6 Dec 2026, Lunenburg, Washington and Winchendon (616) since 31 Dec 2026, Ware, Northfield, Hadley and Sunderland (286) since 1 Jan 2027, and Watertown, Amherst, Springfield, Pittsfield, North Brookfield, Dedham, Hatfield and Oxford (1,118) since 2 Jan 2027.")
st("Connecticut","state","published","Original town",
   [6054, 6054, 6500, 9000], 1, [1,1,1,1,1], [5,10,20], [300,600,1200],
   note="62 original towns, each with a lot-level list below it: 5,992 lot-level entries (house lots, land-book parcels, proprietors and first grants), so the 6,054 records on the map mix towns and lots. More lists may come from the proprietors' records, so the total is a rough estimate. Hartford's 135 traced house lots are on the parcels map.")
st("Rhode Island","state","published","Purchase or colony deed",
   [208, 213, 218, 238], 1, [1,1,1,1,1], [5,10,20], [150,300,600],
   note="Purchases split by present town; 1709–12 vacant-land deeds and Pettaquamscutt lots; the 48 East Greenwich grantees of 1677 as entries of their own. East Greenwich farms and Providence home lots drawn. On the parcels map (parcels.html) since 5–6 Dec 2026.")
st("Maine","state","published","Town or township first title",
   [533, 700, 750, 800], 2, [1,1,.5,.5,1], [40,80,160], [400,800,1500],
   note="665 towns and townships dated. About 37 townships Massachusetts sold or granted, about forty not in Greenleaf's table of the divisions, ten coastal and island towns and the far north still undated; 176 townships are dated at the 1822–27 division, not their first sale. On the parcels map 574 dated townships are shown as whole townships, with 3,083 lots in 23 Somerset County towns since 1 Jan 2027.")
st("Hawaii","hawaii","published","Ahupuaʻa of 1848",
   [725, 15220, 16000, 20000], 0, [1,1,1,.5,1], [100,200,400], [2500,4000,7000],
   note="Ahupuaʻa, Land Commission awards and Royal Patent Grants on the main map since 30 Nov 2026; the King's conveyances and Government lands sold by deed added 1–2 Dec: 15,146 entries after 14 patent-index copies were dropped on 11 Dec. 179 index pages read against the scans; unchecked award pages may have one to ten faults in a hundred rows. Grants 6527–6595 are in neither source. No award or grant has its own outline.")
st("District of Columbia","dc","published","Maryland patent; 1791 federal city lot",
   [157, 160, 200, 300], 4, [1,1,1,.5,1], [10,20,40], [100,200,400],
   note="Colonial Maryland tracts and the 1791 federal city layer added 29 Nov 2026; 15 colonial tract outlines from Seibert and Toner's 1874 map added 30 Nov 2026. The land was first patented by Maryland (Virginia for the retroceded part).")

THEMATIC = [
 ("Native nation cessions", "treaties", "published", "Royce schedule; move years and reservation ends; Alaska and Hawaiʻi insets and 1894–2025 title classes added 8 Dec 2026"),
 ("Acquisitions from other nations", "acquisitions.html", "published", "Acquisition tag on patent GeoPackages done"),
 ("Federal lands over time", "federal.html", "published", "BLM standard colours; seabed and inland-waters layer awaiting review"),
 ("Protected lands", "protected.html", "published", "GAP status, state dates and state trust land added"),
 ("Wilderness system, act by act", "wilderness.html", "published", "160 acts and 806 areas as vector outlines (Wilderness Connect law library, PAD-US 4.1); study-area counts to 1999 only"),
 ("Private protected lands", "private.html", "published", "Owned land and easements by holder, year and state (PAD-US 4.1; Fish and Wildlife Service tracts); GAP 4 land as an option; a fifth of the acreage undated"),
 ("Federal-to-state grants", "grants.html", "published", "Years checked"),
 ("County boundaries", "counties.html", "published", "Extended past 2000 from Census change list"),
 ("State boundaries", "states.html", "published", "Every state and territory labelled"),
 ("Subsurface ownership", "subsurface.html", "published", "Colorado check"),
 ("Water rights", "water.html", "published", "12 western states, 3.0 million points of diversion by priority date (Wyoming added December 2026); New Mexico and Alaska publish no priority dates"),
 ("Bounty-land veterans", "veterans.html", "published", "NY French and Indian War surveys added 28 Nov"),
 ("Surname origin", "index.html", "published", "Tab on the main map"),
 ("Offshore seabed title", "offshore.html", "published", "Seabed title from 1776; inland waters awaiting review"),
 ("Parcels map", "parcels.html", "published", "47 states live (West Virginia added 11 Dec, New York's Military Tract lots in all 28 townships 14 Dec, Vermont's ten more towns 25 Dec 2026)"),
 ("Land offices", "landoffices.html", "published", "Every federal patent's district office and distance; office years from National Archives RG49 where given"),
 ("Land quality and access", "landquality.html", "published", "Soil class (ISSR-800), slope (100 m DEM), river, railroad, canal distances (Atack); slope and water not yet on the page"),
 ("Land price", "landprice.html", "published", "Statutory price by authority and date; since 14 Dec 2026 railroad grant limits traced from the 1883/1913 GLO map, with cash entries inside them estimated at $2.50 (an over-count: indemnity belts and forfeited grants fall inside the outline)"),
 ("Reacquired land", "reacquired.html", "published", "Patented parcels in federal fee land today (PAD-US 4.1); Kansas added 12 Dec 2026; ground counted once in the notes (34.5M acres firm)"),
 ("Failed claims", "", "pilot", "Tract-book pilot (T7S R88W, 6th PM) waiting on FamilySearch sign-in"),
]

for tn, tab, tun, tnote in [("Puerto Rico","PR","Municipio (founding year)","78 municipios dated by town founding; Spanish Crown grants not yet read."),
    ("U.S. Virgin Islands","VI","Estate (Danish land register)","416 estates; St. Croix first-sale dates to read from the title-deed book."),
    ("Guam","GU","Village","19 villages dated 1668; land records not yet read."),
    ("Northern Mariana Islands","MP","Municipality","4 municipalities dated 1668; land records not yet read."),
    ("American Samoa","AS","County (communal land)","14 counties dated by the deeds of cession; most land is still communal.")]:
    AB[tn] = tab
    st(tn, "territory", "published", tun, [0, None, None, None], 0, [.5,.5,1,0,1], [40,80,200], [500,1500,4000], note=tnote)
ALIAS = {"U.S. Virgin Islands": "United States Virgin Islands", "Northern Mariana Islands": "Commonwealth of the Northern Mariana Islands"}

def derived():
    out = []
    for n, d in S.items():
        if n in SD and SD[n]["patents"]:
            if d["status"] != "published": d["status"] = "published"; d["stages"] = [max(x, .5) if j < 3 else x for j, x in enumerate(d["stages"][:4])] + [1]
            p = SD[n]["patents"]; d["rec"] = [p] + d["rec"][1:]
        ac = SD.get(n, {}).get("acres") or 0
        d["acres"] = ("not summed: grants overlap" if n in NOSUM else f"{ac/1e6:.1f}M acres" if ac >= 1e6 else f"{ac:,.0f} acres" if ac else "–")
        a = AREA.get(n) or AREA.get(ALIAS.get(n, ""), {"pct": 0, "total": 0})
        on, lo, mid, hi = d["rec"]
        recp = [round(100*on/hi, 1) if hi else None, round(100*on/mid, 1) if mid else None, round(100*on/lo, 1) if lo else None]
        if d["name"] == "Texas": recp = [74.5, 74.5, 74.5]
        g = GRID.get(n, {})
        docs = DOCS.get(d["ab"], 0)
        out.append({**d, "area": a["pct"], "cells": a["total"], "recp": recp, "y0": g.get("y0"), "y1": g.get("y1"),
                    "stage": round(100*sum(d["stages"])/5), "docs": docs})
    return sorted(out, key=lambda r: r["name"])

if __name__ == "__main__":
    import pprint
    for r in derived(): print(r["ab"], r["area"], r["recp"], r["parcel"], r["stage"])
