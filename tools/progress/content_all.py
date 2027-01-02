"""Builds PAGES entries for every state. SC, VT and OH are written by hand in content.py;
the others draw their method text from the author's own About sections on redstonegis.com/usa_lands
(index.html) and their sources from the page's Sources list."""
import json, re
from content import PAGES as HAND

ABOUT = json.load(open('/home/claude/work/about_secs.json'))
SRC = json.load(open('/home/claude/work/sources_list.json'))
SD = json.load(open('/home/claude/work/sdata.json'))
CATS = ["Homestead", "Cash sale", "Warrant / scrip", "Mineral & coal", "Timber & desert", "Grants & claims", "Other patent", "Non-patent record"]

SEC = {"Texas": "Texas", "North Carolina": "North Carolina", "Tennessee": "Tennessee: land districts and the Ocoee District",
       "Maryland": "Maryland", "Rhode Island": "Rhode Island", "Virginia": "Virginia, West Virginia and Kentucky",
       "West Virginia": "Virginia, West Virginia and Kentucky", "Kentucky": "Kentucky's own grants", "Connecticut": "Connecticut",
       "Georgia": "Georgia", "New Hampshire": "New Hampshire", "Massachusetts": "Massachusetts", "Maine": "Maine",
       "New York": "New York", "New Jersey": "New Jersey", "Delaware": "Delaware", "Hawaii": "Hawaiʻi"}
SRCKEYS = {"Texas": ["Texas"], "North Carolina": ["North Carolina", "State and territory"], "Tennessee": ["North Carolina", "State and territory"],
           "Maryland": ["Maryland"], "Rhode Island": ["Rhode Island"], "Virginia": ["Virginia patents"], "West Virginia": ["Virginia patents", "Monongahela"],
           "Kentucky": ["Kentucky", "Virginia patents"], "Connecticut": ["Connecticut"], "Georgia": ["Georgia"], "New Hampshire": ["New Hampshire"],
           "Massachusetts": ["Massachusetts"], "Maine": ["Maine"], "New York": ["New York"], "New Jersey": ["New Jersey"],
           "Delaware": ["Delaware"], "Hawaii": ["Hawaiʻi"], "District of Columbia": ["Maryland"], "Pennsylvania": []}
FED_SRC = ["Patent records", "Survey grid", "Meridian codes", "State and territory outlines by date", "State boundaries"]

STEPS = {
 "Texas": [("Find the series", "Texas GLO Land Grant Database and the Railroad Commission's original survey polygons."), ("Harvest", "All 666,990 database records read by record number."), ("Place", "Joined by county and abstract to the survey polygon; others at county level."), ("Check", "Survey name agrees with the GLO grantee on 94.8% of matched polygons; acreage within 1% of published totals."), ("Publish", "Main map, timeline, Surname Origin and veterans page.")],
 "North Carolina": [("Find the series", "State Archives land grant files and the Granville Proprietary office files."), ("Harvest", "216,054 Secretary of State files plus 10,575 Granville files."), ("Place", "Grant-date county; on a named stream where one is found."), ("Check", "Border streams and soldier grants checked against Tennessee; 60 random placements read against their descriptions (Dec 2026)."), ("Publish", "Main map, veterans page, name search.")],
 "Tennessee": [("Find the series", "North Carolina grants on Tennessee land; the Ocoee plat book; district acts."), ("Transcribe", "All 55 Ocoee plat pages read by eye."), ("Place", "NC grants by county and stream, or by stream within their district; Ocoee parcels on a rebuilt survey grid."), ("Date", "Ocoee entries dated from the price steps; checked against about 970 entry slips (Book H) and 323 entries of the alphabetical Entry Book A."), ("Publish", "Main map; Tennessee's own grants shown as district blocks for now.")],
 "Maryland": [("Find the series", "MSA county tract indexes, S1580–S1602 and S1427."), ("Harvest", "109,353 index entries read through the Archives' guide."), ("Place", "Spread over the present county's cells."), ("Pilot", "Frey's Anne Arundel and Howard plats joined (not published)."), ("Publish", "Main map at county level; patentee names on 73%, in name search and Surname Origin.")],
 "Rhode Island": [("Find the series", "Cady's boundaries, Potter's Narragansett, the colony records."), ("Draw", "One polygon per purchase, split by present town."), ("Add deeds", "1709–12 vacant-land deeds, Pettaquamscutt lots and the 48 East Greenwich grantees of 1677."), ("Detail", "East Greenwich farms (1716) and Providence home lots traced."), ("Publish", "Main map, name search and Surname Origin for the deeds.")],
 "Virginia": [("Find the series", "Library of Virginia Land Office patents and grants index."), ("Harvest", "146,479 entries read by a script on Connor's computer."), ("Place", "Grant-date county; named stream; 8,602 on their own tract from four county maps."), ("Route", "Each entry counted under the present state its land lies in."), ("Publish", "Main map, name search and Surname Origin.")],
 "West Virginia": [("Find the series", "Library of Virginia index; Forest Service maps of first grants."), ("Harvest", "47,251 Virginia entries; 1,234 State grants of 1864–84 from Dyer's index."), ("Place", "County and stream; Phase 1 added tributaries and neighbours."), ("Tracts", "755 Monongahela grants drawn on their own tracts."), ("Publish", "Main map, with the State's grants of 1864–84.")],
 "Kentucky": [("Find the series", "Land Office databases and Jillson's Kentucky Land Grants."), ("Harvest", "Land Office series scraped; Jillson read by machine and checked."), ("Place", "Stream and dated county; Jackson Purchase on quarter sections."), ("Check", "Spot check: two wordings of a grant agree on the stream 92 times in 100."), ("Publish", "Main map and veterans page.")],
 "Connecticut": [("Find the series", "State Library town histories; colony records."), ("Tabulate", "One record per original town, with its class of origin."), ("Place", "Each town in its own outline."), ("Lots", "A lot-level list under every one of the 62 original towns: house lots, proprietors or first grants."), ("Check & publish", "Four rounds of random cards checked on the page images; main map, name search, Surname Origin; Fire Lands on their own page.")],
 "Georgia": [("Find the series", "Georgia Archives headright plat index; state land-lot layer."), ("Harvest", "37,973 plats by a script on Connor's computer."), ("Place", "Plats by stream or county; lottery lots on their own lot."), ("Names", "Drawers for 1832 read from Smith (1838); for 1827 from Houston's reprint of the register, about 1,700 hard lines read by eye."), ("Publish", "Main map, name search and Surname Origin.")],
 "New Hampshire": [("Find the series", "Town Charters and Masonian Papers; Laws of New Hampshire."), ("Tabulate", "First dated grant of each township, with its authority."), ("Place", "Each grant in its present towns."), ("Proofread", "Authorities checked against charter texts; dates for late grants."), ("Publish", "Main map, each grant filling its present towns; thirty-eight town areas drawn lot by lot on the parcels map, with 45 outlines of single-owner grants.")],
 "Massachusetts": [("Find the series", "Historical Data (1948), colony records, Province laws, House journals."), ("Tabulate", "141 root towns with their origin and grant date."), ("Place", "Each entry fills its present towns."), ("Check", "Page-image spot check; lot fits checked against ponds, streets and brooks."), ("Publish", "Main map; nineteen lot towns on the parcels map.")],
 "Maine": [("Find the series", "Greenleaf's 1829 map and Survey; the Province resolves; Plan Book 1."), ("Classify", "Township classes read from Greenleaf and fitted to present lines."), ("Date", "Sales and divisions dated from Greenleaf's tables, the resolves and the Land Office's 1820 schedule of deeds."), ("Check", "Table 5 check of Massachusetts and Maine assignments."), ("Publish", "Main map, as far as it stands; 574 dated townships on the parcels map, and lots in 23 Somerset County towns.")],
 "New York": [("Find the series", "French's Gazetteer, Bien's map, the Land Papers calendar, Military Tract records."), ("Tabulate", "Patents, purchases, quit-rent patents and forfeited-estate sales; Land Papers surveys read by machine."), ("Place", "Big tracts fill their area; surveys by named place or county."), ("Lots", "2,665 Military Tract lots on surveyed lot lines; 2,015 Holland Purchase lots in Chautauqua County from the county's lot map."), ("Publish", "Main map and veterans page; Macomb resales, refugee grantees and Land Office sales of 1882–1900 added 10 December 2026; Military Tract lots in all 28 townships on the parcels map 14 December 2026.")],
 "New Jersey": [("Find the series", "Nelson's 1899 calendar; State Archives Early Land Records index."), ("Harvest", "Calendar read by machine; 39,342 surveys from the online index."), ("Place", "Named township, creek or county."), ("Check", "1,737 calendar entries matched to the Archives' index."), ("Publish", "Main map and Surname Origin; three places drawn tract by tract.")],
 "Delaware": [("Find the series", "Duke of York Record; Maryland patent books for Sussex."), ("Harvest", "Record read by machine; 62 MSA patent books read."), ("Place", "Named creek, neck or town."), ("Check", "Overlaps with the Maryland layer and the NY Land Papers removed."), ("Publish", "Main map as a partial pass; 79 surveys drawn on the tract page.")],
 "Hawaii": [("Find the series", "Act of 7 June 1848, the 1929 Indices of Awards and the 1916 index of grants."), ("Harvest", "Indexes read by machine; the 1916 supplement read by hand."), ("Place", "Matched by name to the State's ahupuaʻa outlines; the rest spread over the district."), ("Check", "179 index pages read against the scans."), ("Publish", "Main map: ahupuaʻa, awards, grants and the King's deeds.")],
 "Pennsylvania": [("Find the series", "Pennsylvania Archives, 3rd series vols. 24–26; RG-17 warrant registers."), ("Count", "About 111,000 warrants counted by county and year."), ("Read", "Registers read with Chandra OCR 2 on Connor's PC; parser fixed after a second check."), ("Place", "Named township, else the warrant-date county from the Newberry atlas; tracts from fitted township maps."), ("Publish", "Main map, name search and Surname Origin, as a first pass.")],
 "District of Columbia": [("Find the series", "MSA District of Columbia tract cards; Senate documents on the city lots; Stewart's 1884 map."), ("Read", "157 tract cards; proprietors' lots, sales, donations and held lots read from the printed lists."), ("Place", "Tracts in the District; city lots joined to the 1,040 squares."), ("Check", "Square numbers repaired against page images; printed totals compared."), ("Publish", "Main map, with the City of Washington detail layer and 15 colonial tract outlines.")],
}
ACC = {
 "Texas": ("How Texas grants are placed", [("Inside their own survey polygon", 295506), ("At county level", 32515)], "From the Texas v2 build (27 Nov 2026)."),
 "North Carolina": ("How North Carolina grants are placed", [("On a named stream", 112705), ("Spread over the county", 93286)], "A point marks the stream's middle course in the county, not the tract."),
 "Virginia": ("How the Library of Virginia entries are placed (VA, WV and KY together)", [("On a named stream", 62877), ("On a parent stream, a neighbour's grant or its own tract", 13436), ("Spread over the county", 70166)], "After the Phase 1 rebuilds of 28–29 November and the tract maps of Fauquier, Loudoun, Albemarle and central Virginia, 3–4 December."),
 "West Virginia": ("How West Virginia entries were placed before Phase 1", [("On a named stream", 23501), ("On its own tract", 755), ("Spread over the county", 23706)], "Phase 1 (published 28 Nov) moves more of the county-placed half onto tributaries and neighbours' grants."),
 "Georgia": ("Georgia's two systems", [("Lottery land lots on their own lot", 141840), ("Headright plats by stream or county", 37973)], "Lots are dated by lottery year, not grant."),
 "Tennessee": ("What is on the map for Tennessee", [("North Carolina grants on Tennessee land (mapped)", 10592), ("Ocoee entries drawn as parcels", 6687)], "Tennessee's own grants from 1806 are shown as six district blocks."),
 "New Jersey": ("How the 1704+ surveys are placed", [("Township or village named", 30711), ("Creek or pond", 3620), ("Long river, middle of course", 1051), ("County only", 3672)], "Places matched by machine to present townships and streams."),
 "Hawaii": ("Ahupuaʻa by class", [("Crown land", 56), ("Government land", 202), ("Both", 4), ("Act land with a chief's award", 31), ("Chiefs' land, chief named", 248), ("Chiefs' land, chief not named", 184)], "Chiefs named from the award index, its list of chiefs' lands, or the Māhele Book."),
 "Maine": ("Maine entries by origin of title", [("Older titles (patents, Gorges, Indian deeds, province)", 211), ("Commonwealth sales and grants", 136), ("Divisions of 1822–1827", 186)], "Division years are when a township passed to a state, not a sale."),
 "New Hampshire": ("New Hampshire grants by authority", [("Provincial governor and council", 90), ("Massachusetts Bay", 37), ("Masonian Proprietors", 29), ("State of New Hampshire", 20), ("Council for New England", 2)], "About nine grants in ten have their authority named or confirmed from the charter text."),
 "Massachusetts": ("Root towns by government", [("Massachusetts Bay Colony", 48), ("Plymouth Colony", 17), ("Province, 1692–1780", 65), ("Commonwealth", 8), ("New York until 1692", 3)], "61 are dated by a grant read in the records; 80 by the town's establishment year."),
 "Rhode Island": ("Rhode Island entries", [("Purchase pieces by town", 46), ("Claims inside purchases", 4), ("Colony deeds and Pettaquamscutt lots", 110), ("East Greenwich grantees of 1677", 48)], "Purchases overlapped; the map shows one holder for each piece of ground."),
 "Delaware": ("Delaware entries by source", [("Duke of York Record", 175), ("Maryland patents", 619), ("New Netherland patents", 6), ("NY Land Papers surveys", 3)], "Penn-era warrants are not yet in."),
 "Kentucky": ("Jackson Purchase placement", [("On a quarter section", 8270), ("On a section", 178), ("On a township", 13)], "The other series are placed by stream or county."),
 "Maryland": ("Maryland index entries", [("Patents counted", 48873), ("Unpatented certificates (not counted)", 11823)], "All patents are spread over the present county; resurveys are counted."),
 "Connecticut": ("Connecticut original towns by origin", [("River towns of the 1630s", 3), ("New Haven and Saybrook colonies", 5), ("Massachusetts towns annexed 1749", 3), ("Auction townships 1737–38", 7), ("Hartford and Windsor lands", 8), ("Other colony towns", 36)], "Auction, Hartford/Windsor and Massachusetts classes checked against the colony records."),
 "New York": ("New York entries", [("Military Tract lots", 2665), ("Other patents, purchases and surveys", 12319)], "Total from the live map; big tracts fill their whole area."),
 "Pennsylvania": ("How Pennsylvania warrants are placed", [("On its surveyed tract", 2770), ("In the township it names", 30832), ("In the register's county", 71183)], "Plus 8,137 tracts shown from the fitted warrantee maps whose warrant was not found in the registers as read."),
}
TERR_SEC = {"Puerto Rico": ("Puerto Rico and the U.S. Virgin Islands", 0), "U.S. Virgin Islands": ("Puerto Rico and the U.S. Virgin Islands", 1),
            "Guam": ("Guam, the Northern Mariana Islands and American Samoa", 0), "Northern Mariana Islands": ("Guam, the Northern Mariana Islands and American Samoa", 0),
            "American Samoa": ("Guam, the Northern Mariana Islands and American Samoa", 1)}
TERR_BIB = {
 "Puerto Rico": ["U.S. Census Bureau. <i>TIGER/Line Shapefiles, 2024</i>: county subdivisions (municipios). Washington, DC.",
                 "Puerto Rico. Oficina de Gerencia y Presupuesto, Sistemas de Información Geográfica. “Municipios: años aproximados de fundación.” Map, [2011]. Source: <i>Enciclopedia de Puerto Rico</i> (Fundación Puertorriqueña de las Humanidades). https://gis.pr.gov/seccioneducativa/Documents/Municipios_fundacion.pdf.",
                 "“Municipalities of Puerto Rico.” Wikipedia, compared with the list at topuertorico.org. Accessed November 2026."],
 "U.S. Virgin Islands": ["U.S. Census Bureau. <i>TIGER/Line Shapefiles, 2024</i>: estates (from the USVI Office of the Lieutenant Governor). Washington, DC.",
                 "Rigsarkivet (Danish National Archives). <i>Estate Names on St. Croix during the Colonial Danish Period</i>. Copenhagen. Accessed November 2026.",
                 "Rigsarkivet. Guides to the land registers (matrikler) of the Danish West Indies, 1755–1915. Copenhagen."],
 "Guam": ["U.S. Census Bureau. <i>TIGER/Line Shapefiles, 2024</i>: county subdivisions (villages). Washington, DC."],
 "Northern Mariana Islands": ["U.S. Census Bureau. <i>TIGER/Line Shapefiles, 2024</i>: municipalities. Washington, DC."],
 "American Samoa": ["U.S. Census Bureau. <i>TIGER/Line Shapefiles, 2024</i>: counties. Washington, DC.",
                    "Deed of Cession of Tutuila and Aunuu, 17 April 1900; Deed of Cession of Manu'a, 14 July 1904."],
}
TERR_STEPS = [("Find the series", "Present-day units from the Census Bureau; founding years or first-sale dates from published lists."), ("Tabulate", "One entry per municipio, estate, village or county."), ("Place", "Each entry in its own outline, in a true-size inset."), ("Check", "First pass; not yet checked against the land records."), ("Publish", "Their own map page, territories.html (since 30 Nov 2026).")]
SCHEM = {"Texas": "town", "Georgia": "grid", "Connecticut": "town", "Massachusetts": "town", "New Hampshire": "town", "Rhode Island": "town",
         "Maine": "town", "Hawaii": "town", "New York": "town"}

def first_sents(p, n=2):
    ss = re.split(r"(?<=[a-z0-9\)])\. (?=[A-Z])", p)
    return ". ".join(ss[:n]).rstrip(".") + "."

def cautions(ps):
    out = []
    for p in ps:
        for s in re.split(r"(?<=[a-z0-9\)])\. (?=[A-Z])", p):
            if re.search(r"(Not on the map|not checked|No acreage|left off|not yet|approximate|overstates|missing|Cautions?)", s) and len(s) < 330:
                out.append(s.rstrip(".") + ".")
    return out[:4]

def bib_for(name, kind):
    keys = FED_SRC if kind == "federal" else SRCKEYS.get(name, [])
    out = []
    for k, v in SRC:
        if (kind == "federal" and k in keys) or (kind != "federal" and any(k.startswith(x) for x in keys)):
            out.append(v)
    if kind != "federal" and name not in ("Pennsylvania", "District of Columbia"):
        out.append("Long, John H., ed. <i>Atlas of Historical County Boundaries</i>. Chicago: The Newberry Library, 2010–2011.")
    if name == "Pennsylvania":
        out = ["<i>Pennsylvania Archives</i>, Third Series, vols. 24–26, “Warrantees of Land in the Several Counties.” Harrisburg, 1897–99.",
               "Pennsylvania State Archives. Records of the Land Office, RG-17, series 17.88, Warrant Registers, 1733–1957. Harrisburg. Page scans accessed November 2026.",
               "Pennsylvania State Archives. Records of the Land Office, RG-17, series 17.522, Warrantee Township Maps. Harrisburg.",
               "Long, John H., ed. “Pennsylvania.” In <i>Atlas of Historical County Boundaries</i>. Chicago: The Newberry Library, 2010."]
    if name == "District of Columbia":
        out = ["Maryland State Archives. Land Office, Patents, Tract Index (series S1588, District of Columbia, Delaware and Pennsylvania volumes). Annapolis."]
    return out

def credits_for(bib):
    return ([re.split(r"[,.]", b)[0] for b in bib[:3]], ["The Newberry Library", "U.S. Census Bureau"])

def build(rows, sd_types):
    pages = dict(HAND)
    for r in rows:
        n, ab = r["name"], r["ab"]
        if ab in pages: continue
        kind = r["kind"]
        if kind == "territory":
            sec, i = TERR_SEC[n]; ps = ABOUT[sec]["p"]
            pages[ab] = {"lede": first_sents(ps[i], 3), "steps": TERR_STEPS,
             "method": [("", ps[i]), ("Checking.", ps[-1] + "[1]")],
             "cautions": ["Entries are present-day units, not the first grants themselves.", "Dates are founding years or the start of sales, not each holding's first title.", "Nothing here is checked against the land records yet."],
             "next": r["note"], "schematic": {"kind": "town", "fields": ["Unit", "Founding or first-sale year", "Authority"], "caption": "Redrawn diagram, not a scan. Each unit fills its own outline."},
             "accuracy": {"title": "Entries", "bars": [("Units on the map", r["rec"][0])], "note": "A unit-level first pass."},
             "bib": TERR_BIB[n], "credit_archives": ["Rigsarkivet (Danish National Archives)"] if "Virgin" in n else [], "credit_digit": ["U.S. Census Bureau"]}
            continue
        bib = bib_for(n, kind)
        cr_a, cr_d = credits_for(bib)
        if kind == "federal":
            ab_secs = ABOUT["How it was built"]["p"] + ABOUT["Reading it carefully"]["p"][2:3]
            y0, y1 = r["y0"], r["y1"]
            pages[ab] = {
             "lede": f"{n} passed from the federal public domain to private owners through General Land Office patents, signed {y0}–{y1}. Each patent describes its land by the Public Land Survey System, so it can be placed on the survey grid.",
             "steps": [("Find the series", "BLM General Land Office Records for the state."), ("Harvest", "Paged JSON downloads, split into date ranges below the 100,000-record search limit."),
                       ("Place", "Legal description parsed and placed at its section centroid."), ("Correct", "Positions moved into the real township or the named county."), ("Publish", "Main map, timeline, Surname Origin, veterans page and parcels map.")],
             "method": [("", p) for p in ab_secs] + [("Sources.", "Patent records, survey grid and meridian codes are from BLM; dated territory outlines from the Newberry atlas.[1][2][3][4]")],
             "cautions": cautions(ABOUT["Reading it carefully"]["p"]) or ["Positions are section centroids, not the patented aliquot parts."],
             "next": "Offer the patent parcels (on the parcels map since 2 Dec 2026) for download; open the parcels map at the main map's view; mineral-survey outlines for Oklahoma and Kansas; place the township-only patents where another record gives the section; links to each GLO record; refresh from the GLO.",
             "schematic": {"kind": "plss", "fields": ["Meridian", "Township", "Range", "Section", "Aliquot part"], "caption": "Redrawn diagram, not a scan. The legal description is placed at its section."},
             "accuracy": {"title": f"{n} patents by kind of entry", "bars": [(CATS[int(t)], v) for t, v in sorted(sd_types.get(n, {}).items(), key=lambda x: -x[1]) if v and int(t) != 7],
                          "note": "Grouped from the GLO authority field. In 17 western states each section sits inside its real township polygon; elsewhere a per-meridian correction moves points into the named county (North Dakota median error cut from 35 km to 8 km)."},
             "bib": bib, "credit_archives": ["U.S. Bureau of Land Management, General Land Office Records"], "credit_digit": ["U.S. Census Bureau", "The Newberry Library (dated territory outlines)"]}
            continue
        ps = ABOUT.get(SEC.get(n, ""), {}).get("p", [])
        lede = first_sents(ps[0]) if ps else r["note"]
        meth = [("", p) for p in ps[1:]] if len(ps) > 1 else [("", r["note"])]
        if bib: meth.append(("Sources.", "The records and boundaries used are listed in the bibliography." + "".join(f"[{i}]" for i in range(1, len(bib) + 1))))
        acc = ACC.get(n)
        pages[ab] = {
         "lede": lede, "steps": STEPS[n], "method": meth,
         "cautions": cautions(ps) or [r["note"]],
         "next": r["note"],
         "schematic": {"kind": SCHEM.get(n, "index"), "fields": ["Grantee", "Acres", "County at grant", "Date", "Book · page", "Watercourse"] if SCHEM.get(n, "index") == "index" else ["Grant or town", "Date", "Authority", "Holders"],
                       "caption": "Redrawn diagram, not a scan." + (" The entry goes to its named stream where one matches, otherwise anywhere in its county." if SCHEM.get(n, "index") == "index" else " The entry is joined to its own outline.")},
         "accuracy": {"title": acc[0], "bars": acc[1], "note": acc[2]} if acc else {"title": "Entries by kind", "bars": [(CATS[int(t)], v) for t, v in sd_types.get(n, {}).items() if v], "note": ""},
         "bib": bib, "credit_archives": cr_a, "credit_digit": cr_d}
    from content2 import S as HAND2, FEDERAL_BIB, FEDERAL_METHOD
    for ab, v in HAND2.items():
        if ab in pages: pages[ab].update(v)
    comp = ABOUT["Reading it carefully"]["p"][2]
    for r in rows:
        if r["kind"] == "federal" and r["ab"] != "OH":
            pages[r["ab"]]["bib"] = FEDERAL_BIB
            pages[r["ab"]]["method"] = FEDERAL_METHOD + [("Completeness.", comp)]
    return pages
