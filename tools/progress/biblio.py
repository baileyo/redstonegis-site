"""Chicago Manual of Style (17th ed.), notes-bibliography. Bibliography entries per state.
Drafted from the Sources list on redstonegis.com/usa_lands and the project's source docs.
Items marked [check] need a detail confirmed against the item itself (publisher, date or URL)."""

GENERAL = [
 "U.S. Bureau of Land Management. <i>General Land Office Records</i>. Database. Accessed November 2026. https://glorecords.blm.gov.",
 "U.S. Bureau of Land Management. <i>Cadastral National Spatial Data Infrastructure (CadNSDI): PLSS First Division</i>. Geospatial dataset. Accessed November 2026.",
 "U.S. Bureau of Land Management. <i>LR2000 Meridian Code Table</i>. Accessed November 2026.",
 "Long, John H., ed. <i>Atlas of Historical County Boundaries</i>. Chicago: The Newberry Library, 2010–2011. https://publications.newberry.org/ahcb/.",
 "Siczewicz, Peter. “U.S. Historical States and Territories.” In <i>Atlas of Historical County Boundaries</i>, edited by John H. Long. Chicago: The Newberry Library, 2011. Distributed in the USAboundariesData package. CC BY-NC-SA.",
 "U.S. Census Bureau. <i>TIGER/Line Shapefiles</i>, 2023–2024; and <i>Cartographic Boundary Files</i>, via us-atlas. Washington, DC.",
 "U.S. Geological Survey. <i>Geographic Names Information System (GNIS)</i>. Accessed November 2026.",
 "Natural Earth. <i>Rivers and Lake Centerlines</i>, 1:10m. Public domain. https://www.naturalearthdata.com.",
]

TOOLS = [
 ("ArcGIS Pro", "Esri, Redlands, CA", "map review and field checks"),
 ("Python (pandas, GeoPandas, Shapely, PyMuPDF)", "open source", "harvest, parsing, placement and build scripts"),
 ("GDAL/OGR", "Open Source Geospatial Foundation", "format conversion and reprojection"),
 ("D3.js and TopoJSON", "Mike Bostock and contributors", "web maps and charts"),
 ("Hugging Face open models", "run locally on an NVIDIA RTX 4080 SUPER", "handwriting OCR tests (Pennsylvania registers)"),
 ("Claude (Anthropic)", "AI assistant", "reading and transcription passes, scripts, builds, drafting text; see the AI disclosure"),
 ("GitHub and GitHub Actions", "GitHub, Inc.", "version control and deployment of redstonegis.com"),
]

STATE = {
"SC": {
 "bib": [
  "South Carolina. Secretary of State. “General Index to Grants, 1790–1821” (grant volumes 27–64); “Index to Grants, 1822–1845” (volumes 77–85); and “Index to Miscellaneous Grants, 1842–1874” (volumes 86–91 and two lettered books). Manuscript volumes, South Carolina Department of Archives and History, Columbia. Microfilm, FamilySearch film 22531. Transcribed for this project, November 2026.",
  "Salley, A. S., Jr., ed. <i>Warrants for Lands in South Carolina, 1672–1711</i>. 3 vols. Columbia: Historical Commission of South Carolina, 1910–15. Internet Archive.",
  "South Carolina Department of Archives and History. <i>Online Records Index: Colonial and State Plats</i>. Columbia. Accessed November 2026.",
  "Long, John H., ed. “South Carolina.” In <i>Atlas of Historical County Boundaries</i>. Chicago: The Newberry Library, 2010.",
  "U.S. Census Bureau. <i>TIGER/Line Shapefiles, 2023</i>: linear hydrography and areal water.",
  "South Carolina. Secretary of the Province. “Index to Grants, A–K” and “L–Z” (colonial grants, 1675–1775, with a few of 1785–87). Manuscript, South Carolina Department of Archives and History, Columbia. Microfilm, FamilySearch film 22581. Transcribed for this project, November–December 2026.",
  "South Carolina. “Land Grants, Class 2, No. 1, 1784” (state grants, 16 July 1784–8 February 1785). Columbia. Microfilm, FamilySearch film 22544 (image group 8616139), filmed 4 December 1950. https://www.familysearch.org/search/film/008616139?cat=362216. Read for this project, December 2026.",
  "South Carolina. “Land Grants, Class 2, No. 2, 1785” (bounty grants to officers and soldiers, 16 July 1784–1789). Columbia. Microfilm, FamilySearch film 22544 (image group 8616139), filmed 4 December 1950. https://www.familysearch.org/search/film/008616139?cat=362216. Read for this project, December 2026.",
  "South Carolina. “Land Grants, Class 2, No. 3, 1784” (state grants, 16 July 1784–4 February 1785). Columbia. Microfilm, FamilySearch film 22544 (image group 8616139), filmed 4 December 1950. https://www.familysearch.org/search/film/008616139?cat=362216. Read for this project, December 2026.",
 ],
 "credit_archives": ["South Carolina Department of Archives and History (custodian of the grant books and indexes)",
                     "South Carolina Secretary of State (the office that kept the indexes)"],
 "credit_digit": ["FamilySearch International (microfilming and online images of films 22531, 22581 and 22544)",
                  "The Newberry Library (dated district and county outlines)",
                  "U.S. Census Bureau and U.S. Geological Survey (streams)"],
},
"VT": {
 "bib": [
  "Dewart, Franklin H., ed. <i>State Papers of Vermont</i>. Vol. 2, <i>Charters Granted by the State of Vermont</i>. With historical notes by Hiram A. Huse, continued and brought up to date. Bellows Falls, VT: P. H. Gobie Press, 1922.",
  "Batchellor, Albert Stillman, ed. <i>Provincial and State Papers of New Hampshire</i>. Vol. 26, <i>Township Grants of Lands in New Hampshire Included in the Present State of Vermont</i>. Concord, NH, 1895.",
  "Nye, Mary Greene, ed. <i>State Papers of Vermont</i>. Vol. 7, <i>New York Land Patents, 1688–1786, Covering Land Now Included in the State of Vermont</i>. Montpelier, 1947.",
  "O'Callaghan, E. B., ed. <i>Calendar of N.Y. Colonial Manuscripts, Indorsed Land Papers; in the Office of the Secretary of State of New York, 1643–1803</i>. Albany: Weed, Parsons & Co., 1864.",
  "Vermont State Archives and Records Administration. Lotting Maps and Plans, c. 1760–1810. Series A-204. Montpelier. Online scans, sos.vermont.gov/vsara, accessed November 2026.",
  "U.S. Census Bureau. <i>TIGER/Line Shapefiles</i>: county subdivisions (towns).",
 ],
 "credit_archives": ["Vermont State Archives and Records Administration (lotting plans)",
                     "Vermont Secretary of State (State Papers series)",
                     "New York State Library and Archives (Land Papers)"],
 "credit_digit": ["Internet Archive (scans of the State Papers and the Land Papers calendar)",
                  "U.S. Census Bureau (town outlines)"],
},
"OH": {
 "bib": [
  "U.S. Bureau of Land Management. <i>General Land Office Records</i>: Ohio patents. Database. Accessed November 2026. https://glorecords.blm.gov.",
  "McDonald, J., and others. <i>Original Land Subdivisions of Ohio</i>. Digital version of Map MG-2. Columbus: Ohio Department of Natural Resources, Division of Geological Survey, 2002. Served by the Ohio Department of Transportation.",
  "Ohio Auditor of State. <i>Ohio Lands: A Short History</i>. Columbus: Auditor of State, n.d. [Jim Petro, Auditor, 1995–2003]. First prepared by Thomas Aquinas Burke, 1987.",
  "Williams, W. W. <i>History of the Fire Lands, Comprising Huron and Erie Counties, Ohio</i>. Cleveland: Press of Leader Printing Company, 1879.",
  "Ohio Genealogical Society, Washington County Chapter. “Donation Lands & Allotments: First Owners.” Marietta, OH, n.d. https://www.washogs.org/Alottments/Donations_Allotment.html. Accessed 28 November 2026.",
  "County histories of the Connecticut Western Reserve, 1861–1924, for the Connecticut Land Company draws (see the Ohio source notes for each township).",
 ],
 "credit_archives": ["U.S. Bureau of Land Management, Eastern States Office (GLO patent records)",
                     "Ohio History Connection (Virginia Military District entry and survey books)"],
 "credit_digit": ["Ohio Department of Natural Resources, Division of Geological Survey (original subdivisions map)",
                  "Ohio Department of Transportation (map service)",
                  "Ohio Genealogical Society, Washington County Chapter (Donation Tract list)"],
},
}
