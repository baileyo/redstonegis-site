"""Text for the sample state pages. Notes are Chicago short-form notes keyed to biblio.STATE[ab]['bib'] (1-based)."""

PAGES = {
"SC": {
 "lede": "South Carolina kept its own land and granted it tract by tract, surveyed by metes and bounds. There was never a township grid, so the map places each grant by the place its index line names, not by its own boundary.",
 "steps": [
  ("Find the series", "Three manuscript indexes to the Secretary of State's grant books, 1790–1874, filmed by FamilySearch."),
  ("Transcribe", "Every index page read for grantee, acres, district or county, date, and volume and page: 29,191 grants."),
  ("Place", "Grant-date district outline from the Newberry atlas; a pencilled watercourse moves the grant onto that stream."),
  ("Check", "8,406 lines flagged “reading not checked”; Enoree District plats planned as the accuracy test."),
  ("Publish", "Merged into the main map and name search; not yet in the Surname Origin view."),
 ],
 "method": [
  ("Sources.", "The map uses the three surviving manuscript indexes to the grant books: the general index for 1790–1821, the index for 1822–1845 and the index to miscellaneous grants, 1842–1874.[1] They were read page by page from the FamilySearch microfilm. A slower crawl of the Archives' online plat index[3] was started and stopped in favour of the indexes, which give the grant rather than the survey."),
  ("Placement.", "Each index line gives the grantee, acreage, district or county, date and book reference. In the first and third indexes a later hand pencilled a watercourse beside most lines. A grant is placed in the 0.1° cell of that stream where a stream of the name lies inside the district or county as drawn for the grant date (10,639 grants); otherwise it is spread over the cells of that district (18,353).[4][5] Before 1800 the districts were very large, so a district-level grant can sit far from its land."),
  ("Counting.", "A grant to several people is one entry, with each person in the name search. Forty-nine readings above 10,000 acres are shown but left out of the state's acreage until the grant pages are seen."),
  ("Colonial warrants.", "The proprietary-era warrants of 1672–1711 printed by Salley have been read into a reference table but are held off the map until the colonial grant index is in, so the map does not mix warrants with grants.[2]"),
 ],
 "cautions": [
  "The indexes were read by machine for this project and have not been checked against the grant books.",
  "Everything before 1790 is missing: proprietary and royal grants, and the State's own grants of 1784–1789.",
  "Neither placement is a surveyed position. A cell's count shows where granting happened, not where a tract lies.",
 ],
 "next": "Transcribe the 1784–1789 state grants and the colonial grant index, then check a sample of index readings against the grant-book pages.",
 "schematic": {"kind": "index", "fields": ["Grantee", "Acres", "District or county", "Date", "Vol. · page", "Pencilled watercourse"],
               "caption": "Redrawn diagram of an index line's fields, not a scan. The grant goes to its stream where one is pencilled in, otherwise anywhere in its district."},
 "accuracy": {"title": "How the 28,992 grants on the map are placed",
              "bars": [("On a named stream", 10639), ("Spread over the district or county", 18353)],
              "also": [("Reading flagged as not checked", 8406, 29191)],
              "note": "Planned check: place the Enoree District plats by their own surveys and measure how far the index placement falls from them."},
},
"VT": {
 "lede": "Vermont was granted a town at a time, by three governments, to bodies of proprietors who then drew lots among themselves. The main map shows the charters; separate pages go one step down, to the lots.",
 "steps": [
  ("Find the series", "Charter notes in the State Papers, New Hampshire's township grants, New York patents, and the state's town lotting plans."),
  ("Tabulate", "One row per charter: date, granting authority, first-named grantee, nominal acres."),
  ("Place", "Each charter on its present town; 244 New York surveys on the town or county the calendar names."),
  ("Draw lots", "Regular-grid plans read for rows, columns and numbering, and laid out inside the present town line."),
  ("Check & publish", "Glover names matched to the 1783 charter; lot pages published for 76 towns."),
 ],
 "method": [
  ("Charters.", "Dates, acreages and the first-named grantee come from the historical notes to the charters in the State Papers of Vermont, vol. 2.[1] New Hampshire's Wentworth charters, 1749–1764, are checked against the New Hampshire State Papers,[2] and New York's overlapping patents follow Nye.[3] Each charter is one record, placed in the cell of its present-day town; towns later divided or renamed sit under the charter they came from."),
  ("New York surveys.", "Another 244 entries are New York returns of survey and certificates of location of 1764–1786 from the Land Papers calendar, many for French and Indian War officers and soldiers under the proclamation of 1763.[4] They are placed by the town (226) or county (18) the editor names, and they are counted as grants and claims even though few of these titles survived Vermont's independence."),
  ("Lots.", "About 200 lotting plans in the state's collection were tagged by kind, and the 65 regular-grid plans were opened at full size to make a build list.[5] For each, the rows, columns and lot numbers were read and the lots laid out inside the present town outline, in most towns by dividing each block evenly.[6] Where a plan carries names, they are read once and spelled as written: 27 of the 76 towns have names, 3,604 lots in all."),
 ],
 "cautions": [
  "A charter grantee was a shareholder, often a speculator who never came; the settler's title came later from the division or by deed.",
  "Charter acreages are nominal (23,040 acres for six miles square), so no acreage total is shown for the state.",
  "Lot lines are fitted, not surveyed: a line can be tens of metres off, more where the town boundary has moved.",
 ],
 "next": "Lot pages for towns whose plans are irregular, and proprietors' draw lists to name the lots in the other 49 towns.",
 "schematic": {"kind": "grid", "caption": "Redrawn diagram, not a scan. A plan's rows, columns and numbering are read, then the same grid is laid out inside today's town line."},
 "accuracy": {"title": "How much of each lotted town the plan covers", "hist": "vt",
              "note": "Share of the present town outline covered by the lots as laid out, for the 76 towns. Towns under 90% are where a plan covers only part of the town or the boundary has moved."},
},
"OH": {
 "lede": "Ohio is where the federal survey was worked out, and much of it was laid off before the standard grid existed. Those older surveys, the Virginia Military District and the private purchases needed their own placement.",
 "steps": [
  ("Find the series", "BLM GLO patents; ODNR's map of the original land subdivisions; county histories and the Fire Lands history for the partitions."),
  ("Harvest", "GLO patents by date range below the search's 100,000-record limit; the ODNR polygons pulled on Connor's machine."),
  ("Place", "Old-survey patents matched to their own ODNR section or lot; VMD patents on the stream the scanned patent names."),
  ("Partitions", "Connecticut Land Company draws, Fire Lands sections, Ohio Company, Symmes and the Donation Tract lots."),
  ("Check & publish", "Section placement replaced a fitted grid; published to the main map and the veterans page."),
 ],
 "method": [
  ("Patents.", "Ohio's patents come from the GLO records, downloaded state by state in date ranges below the search limit.[1] For the standard surveys the PLSS description is placed at its section centroid. The pre-grid surveys (the Seven Ranges, the Ohio River Survey, the Between the Miamis lands and the U.S. Military District) are numbered from rivers and purchase lines, so they are matched instead to ODNR's polygons of the original subdivisions: 82,197 patents sit in their own section, 1,241 in their quarter-township, and 2,370 at a township centre.[2]"),
  ("Virginia Military District.", "The GLO index holds 4,775 VMD patents with no township or county. 329 have been placed on the stream named in the scanned patent; the rest are spread over the district."),
  ("Partitions.", "The Fire Lands are shown as the 1808 draw: 417 holders on 120 sections, each holder's acres a share of the section by the value of claims, from Williams.[4] The rest of the Western Reserve is shown as the Connecticut Land Company's draws, township by township, from the county histories.[6] The Ohio Company, Donation Tract and Symmes purchases fill their whole area at the date of the federal patent, with acreages from the Auditor of State;[3] the Donation Tract's 915 settlers are drawn lot by lot from the Washington County chapter's list.[5]"),
 ],
 "cautions": [
  "A patent covering several sections is counted in each section's cell.",
  "Many early VMD patents are not in the GLO index at all.",
  "The state's own canal, school and road land sales, and the company and Symmes deeds to buyers, are not yet on the map.",
 ],
 "next": "State canal, school and road land sales; VMD surveys placed on their own ODNR survey polygons using the survey number.",
 "schematic": {"kind": "plss", "fields": ["Meridian", "Township", "Range", "Section"],
               "caption": "Redrawn diagram, not a scan. A patent's legal description is matched to the section polygon on ODNR's map of the original subdivisions."},
 "accuracy": {"title": "How Ohio's old-survey patents are placed",
              "bars": [("In their own section", 82197), ("In their quarter-township (USMD)", 1241), ("At the township centre", 2370)],
              "also": [("VMD patents placed on a stream", 329, 4775)],
              "note": "Before the ODNR polygons, these patents sat on an idealized grid; the section match replaced it in November 2026."},
},
}
