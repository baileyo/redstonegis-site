"""
build_combined.py - put every state's water-rights data into one common layout.

Reads the statewide CSVs already in D:\\Water_Ownership\\<State>_Water_Ownership and writes
    Combined\\Western_Water_Rights.gpkg
        water_rights   one point per point of diversion / right location, WGS84 (EPSG:4326)
        state_summary  counts per state, kind of right and status class
Standard library only (the GeoPackage is written directly with sqlite3).

Usage:  python build_combined.py [output.gpkg] [--limit N]
"""
import csv, os, re, sqlite3, struct, sys, time
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
csv.field_size_limit(10**8)

FIELDS = [  # name, sqlite type, description
    ("state", "TEXT", "Two-letter state code"),
    ("source_dataset", "TEXT", "File the row came from"),
    ("feature_type", "TEXT", "Point of diversion / Place of use (centroid) / Right location / Well registration"),
    ("right_id", "TEXT", "State's water-right, permit or file number"),
    ("right_kind", "TEXT", "Common class: Decreed / Permit or certificate / Claim / Reserved (tribal or federal) / Instream or reservation / Registration / Other"),
    ("right_type", "TEXT", "State's own right type, as published"),
    ("status_class", "TEXT", "Common class: Active / Pending / Inactive / Unknown"),
    ("status", "TEXT", "State's own status, as published"),
    ("water_source_type", "TEXT", "Surface / Groundwater / Spring / Storage / Other / Unknown"),
    ("source_name", "TEXT", "Stream, aquifer or other named source"),
    ("priority_date", "TEXT", "Priority (or appropriation) date, YYYY-MM-DD"),
    ("priority_year", "INTEGER", "Year of priority_date"),
    ("filed_date", "TEXT", "Application / filing date where the state gives one, YYYY-MM-DD"),
    ("use", "TEXT", "Purpose(s) of use, as published"),
    ("owner", "TEXT", "Owner / applicant as published"),
    ("flow_cfs", "REAL", "Diversion rate in cubic feet per second (converted from gpm where needed)"),
    ("volume_af", "REAL", "Annual volume in acre-feet"),
    ("acres", "REAL", "Irrigated / place-of-use acres where given"),
    ("record_url", "TEXT", "Link to the state's record"),
    ("lon", "REAL", "Longitude, WGS84"),
    ("lat", "REAL", "Latitude, WGS84"),
]
NAMES = [f[0] for f in FIELDS]

# rough state bounding boxes (lon_min, lat_min, lon_max, lat_max) used to drop bad coordinates
BBOX = {"AK": (-180, 51, -129, 72), "AZ": (-115, 31.2, -108.9, 37.1), "CA": (-124.6, 32.4, -114, 42.1),
        "CO": (-109.2, 36.9, -101.9, 41.1), "ID": (-117.4, 41.9, -110.9, 49.1), "MT": (-116.2, 44.3, -103.9, 49.1),
        "NM": (-109.2, 31.2, -102.9, 37.1), "NV": (-120.1, 34.9, -113.9, 42.1), "OR": (-124.8, 41.9, -116.4, 46.4),
        "UT": (-114.1, 36.9, -108.9, 42.1), "WA": (-124.9, 45.5, -116.8, 49.1),
        "WY": (-111.2, 40.9, -103.9, 45.1)}
GPM_PER_CFS = 448.831


# ---------- helpers ----------
def num(v):
    if v is None:
        return None
    v = str(v).strip().replace(",", "")
    if v in ("", "NaN", "NA", "nan", "None"):
        return None
    try:
        return float(v)
    except ValueError:
        return None


def date(v):
    """Return YYYY-MM-DD from the many formats the states use, or None."""
    if v is None:
        return None
    v = str(v).strip()
    if not v or v in ("NA", "NaN", "0"):
        return None
    try:
        if re.fullmatch(r"-?\d{9,14}(\.0)?|-\d+", v):  # epoch milliseconds (any negative number: just before 1970)
            return _ms_old(float(v))
        if re.fullmatch(r"\d{8}", v):  # YYYYMMDD
            v = f"{v[:4]}-{v[4:6]}-{v[6:]}"
        m = re.fullmatch(r"(\d{4})(\d{2})?(?:\s+\d{0,2})?", v)
        if m:  # year only (1856) or year and month (187605), as Utah and Arizona give many old rights
            y, mo = m.group(1), m.group(2) or "01"
            if int(y) < 1000 or int(y) > 2100:
                return None
            return f"{y}-{mo if '01' <= mo <= '12' else '01'}-01"
        m = re.fullmatch(r"(\d{1,2})/(\d{4})", v)
        if m and 1 <= int(m.group(1)) <= 12:  # month/year
            return f"{m.group(2)}-{int(m.group(1)):02d}-01"
        m = re.match(r"(\d{4})-(\d{2})-(\d{2})", v)
        if m:  # month/day 00 means "unknown": keep the year, use 01
            y, mo, d = m.group(1), m.group(2), m.group(3)
            if int(y) < 1000 or int(y) > 2100:
                return None
            return f"{y}-{mo if mo != '00' else '01'}-{d if d != '00' else '01'}"
        m = re.match(r"(\d{1,2})/(\d{1,2})/(\d{4})", v)
        if m:
            return f"{m.group(3)}-{int(m.group(1)):02d}-{int(m.group(2)):02d}"
    except (ValueError, OverflowError, OSError):
        return None
    return None


def _ms_old(ms):
    """Epoch milliseconds (negative for dates before 1970) -> YYYY-MM-DD."""
    from datetime import timedelta
    d = datetime(1970, 1, 1) + timedelta(milliseconds=ms)
    return d.strftime("%Y-%m-%d")


def clean(v):
    if v is None:
        return None
    v = str(v).strip()
    return None if v in ("", "NA", "NaN") else v


def rows(path):
    """CSV rows as dicts. Lines holding NUL bytes (a damaged stretch of the file) are skipped and counted."""
    bad = [0]

    def lines(f):
        for line in f:
            if "\x00" in line:
                bad[0] += 1
                continue
            yield line
    with open(path, encoding="utf-8-sig", errors="replace", newline="") as f:
        for r in csv.DictReader(lines(f)):
            yield r
    if bad[0]:
        print(f"  WARNING: {os.path.basename(path)} has a damaged stretch (NUL bytes); {bad[0]} line(s) skipped")


def src(state_folder, *parts):
    return os.path.join(ROOT, state_folder, *parts)


def wsource(text):
    t = (text or "").upper()
    if not t:
        return "Unknown"
    if any(k in t for k in ("GROUND", "UNDERGROUND", "WELL", "SUBSURFACE", "UG", "GW", "WE")) and not any(k in t for k in ("SURFACE WATER",)):
        if t in ("UG", "GW", "WE", "OGW") or "GROUND" in t or "UNDERGROUND" in t or "WELL" in t or "SUBSURFACE" in t:
            return "Groundwater"
    if "SPRING" in t or t in ("SPR", "SP"):
        return "Spring"
    if "RESERVOIR" in t or "STORAGE" in t or t in ("STO", "ST", "RES", "RS", "LAK", "LK"):
        return "Storage"
    if "SURFACE" in t or "STREAM" in t or "RIVER" in t or "CREEK" in t or t in ("STR", "SW", "DITCH", "PUMP", "PIPELINE", "REACH", "SEEP", "DRAIN"):
        return "Surface"
    return "Other"


# ---------- one reader per state; each yields dicts keyed by NAMES ----------
def colorado():
    p = src("Colorado_Water_Ownership", "co_water_rights_net_amounts.csv")
    for r in rows(p):
        st = r["structure_type"]
        units = r["decreed_units"]
        amt = num(r["net_abs"])
        yield dict(state="CO", source_dataset="co_water_rights_net_amounts", feature_type="Right location",
                   right_id=f"{r['wdid']} / admin {r['admin_no']}", right_type=f"Decree ({st})",
                   right_kind="Instream or reservation" if st == "Minimum Flow" else "Decreed",
                   status="Net absolute decreed amount", status_class="Active",
                   water_source_type="Groundwater" if st in ("Well", "Well Field") else wsource(st) if st != "Other" else "Other",
                   source_name=r["water_source"], priority_date=date(r["appropriation_date"]),
                   filed_date=date(r["adjudication_date"]), use=r["decreed_uses"], owner=r["structure_name"],
                   flow_cfs=amt if units == "C" else None, volume_af=amt if units == "A" else None,
                   record_url=r["record_url"], lon=num(r["longitude"]), lat=num(r["latitude"]))


UT_KIND = {"Decree": "Decreed", "Adjudication Decree": "Decreed", "Diligence Claim": "Claim", "Underground Water Claim": "Claim",
           "Pending Adjudication Claim": "Claim", "Adjudication Claim": "Claim", "Adverse Use": "Claim",
           "Application To Appropriate": "Permit or certificate", "Temporary Application": "Permit or certificate",
           "Fixed-Time Application": "Permit or certificate", "Federal Reserved Water Right": "Reserved (tribal or federal)",
           "Water Company Shares": "Other"}
UT_ACTIVE = {"Approved", "Certificated", "Water Users Claim", "No Proof Required", "Perfected", "Decreed", "Adjudicated", "Diligence Claim", "Adjudication Claim"}
UT_PENDING = {"Unapproved", "Unperfected", "Pending", "Advertised"}


def utah():
    p = src("Utah_Water_Ownership", "ut_points_of_diversion.csv")
    for r in rows(p):
        s = r["STATUS"]
        t = r["TYPE"]
        yield dict(state="UT", source_dataset="ut_points_of_diversion", feature_type="Point of diversion",
                   right_id=r["WRNUM"], right_type=r["TYPE_OF_RIGHT"], right_kind=UT_KIND.get(r["TYPE_OF_RIGHT"], "Other"),
                   status=s, status_class="Active" if s in UT_ACTIVE else "Pending" if s in UT_PENDING else "Unknown" if not s else "Inactive",
                   water_source_type={"Underground": "Groundwater", "Abandonded Well": "Groundwater", "Surface": "Surface", "Spring": "Spring",
                                      "Drain": "Surface"}.get(t, "Other"),
                   source_name=r["SOURCE"], priority_date=date(r["PRIORITY"]), use=r["USES"], owner=r["OWNER"],
                   flow_cfs=num(r["CFS"]) or None, volume_af=num(r["ACFT"]) or None, record_url=r["WebLink"],
                   lon=num(r["lon"]), lat=num(r["lat"]))


AZ_PROG = {"33": ("Permit or certificate", "Surface water permit/certificate (33)"),
           "36": ("Claim", "Statement of Claim (36)"), "38": ("Registration", "Stockpond registration (38)"),
           "4A": ("Other", "Program 4A"), "3R": ("Other", "Program 3R"), "BB": ("Other", "Program BB"),
           "45": ("Other", "Program 45"), "T": ("Other", "Program T"), "46": ("Other", "Program 46")}


def arizona():
    p = src("Arizona_Water_Ownership", "surface_water", "az_filing_pod.csv")
    for r in rows(p):
        kind, rtype = AZ_PROG.get(r["PROGRAM"], ("Other", f"Program {r['PROGRAM']}"))
        s = r["STATUS"]
        u = r["H20_UNITS_1"]
        amt = num(r["H20_AMT_1"])
        uses = "; ".join(x for x in (r["USE_FOR_1"], r["USE_FOR_2"], r["USE_FOR_3"]) if x.strip())
        yield dict(state="AZ", source_dataset="az_filing_pod", feature_type="Point of diversion",
                   right_id=r["FILENO"], right_type=rtype, right_kind=kind, status=s,
                   status_class="Active" if s.startswith("ACTIVE") else "Pending" if s.startswith("PENDING") else "Inactive" if s.startswith("INACTIVE") else "Unknown",
                   water_source_type="Storage" if r["RSRVNAME"].strip() or r["PROGRAM"] == "38" else "Surface",
                   source_name=r["WATERSOURCE"], priority_date=date(r["PRIOR_DT"]), filed_date=date(r["FILE_DATE"]),
                   use=uses, owner=r["APPNAME"],
                   flow_cfs=amt if u == "Cubic Feet Per Second" else None,
                   volume_af=amt if u in ("Acre-Feet Per Annum", "Acre-Feet") else (amt / 325851.0 if amt and u == "Gallons Per Annum" else None),
                   record_url=None, lon=num(r["lon"]), lat=num(r["lat"]))
    p = src("Arizona_Water_Ownership", "groundwater", "az_wells55.csv")
    for r in rows(p):
        canc = clean(r["WELL_CANCELLED"])
        yield dict(state="AZ", source_dataset="az_wells55", feature_type="Well registration",
                   right_id=f"55-{r['REGISTRY_ID']}", right_type=f"Well registry ({r['WELLTYPE']})", right_kind="Registration",
                   status="Cancelled" if canc else "Registered", status_class="Inactive" if canc else "Active",
                   water_source_type="Groundwater", source_name=r["BASIN_NAME"], filed_date=date(r["APPLICATION_DATE"]),
                   use=r["WATER_USE"], owner=r["OWNER_NAME"],
                   flow_cfs=(num(r["PUMPRATE"]) / GPM_PER_CFS) if num(r["PUMPRATE"]) else None,
                   lon=num(r["lon"]), lat=num(r["lat"]))


def alaska():
    for name, srct in (("ak_surface_rights_point", "Surface"), ("ak_subsurface_rights_point", "Groundwater"),
                       ("ak_surface_rights_polygon", "Surface"), ("ak_subsurface_rights_polygon", "Groundwater"),
                       ("ak_surface_rights_line", "Surface"), ("ak_subsurface_rights_line", "Groundwater")):
        p = src("Alaska_Water_Ownership", "data", name + ".csv")
        if not os.path.exists(p):
            continue
        for r in rows(p):
            s = r["CS_LABEL"]
            yield dict(state="AK", source_dataset=name, feature_type="Right location",
                       right_id=r["CASE_ID"], right_type=r["CSTYPDSCRP"], right_kind="Permit or certificate",
                       status=r["CSSTTSDSCR"],
                       status_class="Active" if s in ("CERT ISSUED", "ISSUED", "ACTV ADJDCTN") else "Pending" if ("PND" in s or s in ("APLN", "ADD INFO REQ")) else "Inactive",
                       water_source_type=srct, owner=r["CSTMRNM"], record_url=r["INFO_LINK"],
                       lon=num(r["Longitude"]), lat=num(r["Latitude"]))


ID_KIND = {"Decreed": "Decreed", "License": "Permit or certificate", "Statutory Claim": "Claim", "Application": "Permit or certificate"}


def idaho():
    p = src("Idaho_Water_Ownership", "data", "id_water_rights_pods.csv")
    for r in rows(p):
        yield dict(state="ID", source_dataset="id_water_rights_pods", feature_type="Point of diversion",
                   right_id=r["WaterRightNumber"].strip(), right_type=r["Basis"], right_kind=ID_KIND.get(r["Basis"], "Other"),
                   status=r["Status"], status_class="Active", water_source_type=wsource(r["Source"]),
                   source_name=r["Source"], priority_date=date(r["PriorityDate"]), use=r["Uses"], owner=r["Owner"],
                   flow_cfs=num(r["OverallMaxDiversionRate"]), volume_af=num(r["OverallMaxDiversionVolume"]),
                   record_url=r["WRReport"], lon=num(r["Longitude"]), lat=num(r["Latitude"]))


MT_KIND = {"STATEMENT OF CLAIM": "Claim", "POWDER RIVER DECLARATION": "Claim", "RESERVED CLAIM": "Reserved (tribal or federal)",
           "COMPACT": "Reserved (tribal or federal)", "WATER RESERVATION": "Instream or reservation",
           "EXEMPT RIGHT": "Other", "DOMESTIC ALLOWANCE": "Other", "UNUSED ADJUDICATION NUMBER": "Other", "CONVERTED TERMINATES": "Other"}
MT_STATUS = {"ACTV": "Active", "PEND": "Pending", "NOIA": "Pending", "NOIP": "Pending"}


def montana():
    p = src("Montana_Water_Ownership", "data", "mt_water_rights_pods.csv")
    for r in rows(p):
        cfs = num(r["FLW_RT_CFS"]) or ((num(r["FLW_RT_GPM"]) / GPM_PER_CFS) if num(r["FLW_RT_GPM"]) else None)
        yield dict(state="MT", source_dataset="mt_water_rights_pods", feature_type="Point of diversion",
                   right_id=r["WRNUMBER"], right_type=r["WRTYPE"], right_kind=MT_KIND.get(r["WRTYPE"], "Permit or certificate"),
                   status=r["STATUS"], status_class=MT_STATUS.get(r["STATUS"], "Inactive"),
                   water_source_type={"SURFACE": "Surface", "GROUNDWATER": "Groundwater"}.get(r["SRCTYPE"], "Other"),
                   source_name=r["SRCNAME"], priority_date=date(r["PRTY_DATE"]), filed_date=date(r["APPLICATION_ISSUE_DT"]),
                   use=r["PURPOSES"], owner=r["ALL_OWNERS"], flow_cfs=cfs, volume_af=num(r["VOLUME"]),
                   acres=num(r["MAX_ACRES"]), record_url=r["GENERAL_ABSTRACT_URL_PUBLIC"],
                   lon=num(r["Longitude"]), lat=num(r["Latitude"]))


NV_STATUS = {"CER": "Active", "PER": "Active", "VST": "Active", "DEC": "Active", "RES": "Active",
             "RFA": "Pending", "RFP": "Pending", "RVP": "Pending", "RLP": "Pending", "APP": "Pending",
             "CAN": "Inactive", "WDR": "Inactive", "DEN": "Inactive", "ABR": "Inactive", "EXP": "Inactive", "FOR": "Inactive", "ABN": "Inactive"}
NV_KIND = {"VST": "Claim", "DEC": "Decreed", "RES": "Reserved (tribal or federal)"}
NV_SRC = {"UG": "Groundwater", "OGW": "Groundwater", "GEO": "Groundwater", "SPR": "Spring", "STR": "Surface", "OSW": "Surface",
          "LAK": "Storage", "STO": "Storage", "RES": "Storage", "EFF": "Other"}


def nevada():
    p = src("Nevada_Water_Ownership", "data", "nv_water_rights_pods.csv")
    for r in rows(p):
        s = r["app_status"].strip()
        yield dict(state="NV", source_dataset="nv_water_rights_pods", feature_type="Point of diversion",
                   right_id=f"{r['app']}" + (f" / cert {r['cert']}" if r["cert"].strip() else ""), right_type=s,
                   right_kind=NV_KIND.get(s, "Permit or certificate"), status=s, status_class=NV_STATUS.get(s, "Unknown"),
                   water_source_type=NV_SRC.get(r["source"].strip(), "Unknown"), source_name=r["source_desc"] or r["source"],
                   priority_date=date(r["priority_date"]), filed_date=date(r["file_date"]), use=r["mou"],
                   owner=None, flow_cfs=num(r["diversion_rate"]), volume_af=num(r["duty_balance"]) or None,
                   acres=num(r["pou_acre_total"]) or None, record_url=r["permit_record"],
                   lon=num(r["Longitude"]), lat=num(r["Latitude"]))


NM_ACTIVE = {"PMT", "DCL", "ADJ", "LIC", "HS"}
NM_PENDING = {"APP", "NOI"}
NM_KIND = {"DCL": "Claim", "ADJ": "Decreed", "PMT": "Permit or certificate", "LIC": "Permit or certificate"}


def new_mexico():
    p = src("New_Mexico_Water_Ownership", "data", "nm_ose_pods.csv")
    for r in rows(p):
        s = r["status"].strip()
        g = r["grnd_wtr_s"].strip()
        owner = " ".join(x.strip() for x in (r["own_fname"], r["own_lname"]) if x.strip())
        yield dict(state="NM", source_dataset="nm_ose_pods", feature_type="Point of diversion",
                   right_id=r["db_file"].strip() or r["pod_file"].strip(), right_type=s, right_kind=NM_KIND.get(s, "Other"),
                   status=f"{s} (POD {r['pod_status'].strip()})",
                   status_class="Active" if s in NM_ACTIVE else "Pending" if s in NM_PENDING else "Unknown" if not s else "Inactive",
                   water_source_type="Groundwater" if g in ("S", "D", "A", "F", "M") or num(r["depth_well"]) else
                   ("Surface" if r["ditch_name"].strip() else "Unknown"),
                   source_name=r["aquifer"].strip() or r["ditch_name"].strip() or None, priority_date=None,
                   filed_date=date(r["start_date"]), use=r["use_"], owner=owner or None,
                   volume_af=num(r["total_div"]) or None, record_url=r["nmwrrs_wrs"],
                   lon=num(r["Longitude"]), lat=num(r["Latitude"]))


OR_SRC = {"ST": "Surface", "WE": "Groundwater", "SP": "Spring", "WR": "Storage", "RS": "Storage", "LK": "Storage",
          "SM": "Surface", "WW": "Other", "PD": "Storage", "DR": "Surface", "DT": "Surface", "CN": "Surface", "SE": "Surface", "SL": "Surface"}


def oregon():
    p = src("Oregon_Water_Ownership", "data", "or_water_rights_pods.csv")
    for r in rows(p):
        claim = clean(r["claim_nbr"])
        decree = clean(r["decree_title"])
        kind = "Claim" if claim else "Decreed" if decree else "Instream or reservation" if r["use_code"].strip() == "IS" else "Permit or certificate"
        cert, permit, app = clean(r["cert_nbr"]), clean(r["permit_nbr"]), clean(r["app_nbr"])
        rid = f"C{cert}" if cert else f"P{permit}" if permit else f"{r['app_char'].strip()}{app}" if app else claim or decree
        owner = clean(r["name_company"]) or " ".join(x for x in (clean(r["name_first"]), clean(r["name_last"])) if x) or None
        yield dict(state="OR", source_dataset="or_water_rights_pods", feature_type="Point of diversion",
                   right_id=rid, right_type=r["wr_type"].strip(), right_kind=kind, status="Current right", status_class="Active",
                   water_source_type=OR_SRC.get(r["source_type"].strip(), "Unknown"), source_name=r["source"],
                   priority_date=date(r["priority_date"]), use=r["use_code_description"], owner=owner,
                   flow_cfs=num(r["max_rate_cfs"]) or num(r["rate_cfs"]),
                   volume_af=num(r["max_rate_acre_feet"]) or num(r["acre_feet"]) or None,
                   record_url=r["wris_link"], lon=num(r["Longitude"]), lat=num(r["Latitude"]))


WA_KIND = {"Claim": "Claim", "AdjudicatedCertificate": "Decreed"}


def washington():
    p = src("Washington_Water_Ownership", "data", "wa_water_rights_pou.csv")
    for r in rows(p):
        q = num(r["InstantaneousQuantity"])
        unit = r["InstantaneousUnitCode"].strip().upper()
        cfs = q if unit == "CFS" else (q / GPM_PER_CFS if q and unit == "GPM" else None)
        yield dict(state="WA", source_dataset="wa_water_rights_pou", feature_type="Place of use (centroid)",
                   right_id=r["WaRecPrimaryNumber"] or r["WR_Doc_NR"], right_type=r["WaRecPhaseTypeCode"],
                   right_kind=WA_KIND.get(r["WaRecPhaseTypeCode"], "Instream or reservation" if "Trust" in r["WaRecProcessStatusTypeCode"] else "Permit or certificate"),
                   status=r["WaRecProcessStatusTypeCode"], status_class="Active",
                   water_source_type={"groundwater": "Groundwater", "surfaceWater": "Surface", "reservoir": "Storage"}.get(r["WaRecRCWClassTypeCode"], "Unknown"),
                   source_name=r["WaterBodyName"] or r["OtherSourceName"], priority_date=date(r["PriorityDate"]),
                   use=" ".join(dict.fromkeys(r["PurposeOfUseTypeCodes"].split())), owner=r["PersonLastOrOrganizationNM"],
                   flow_cfs=cfs, volume_af=num(r["AnnualVolumeQuantity"]), acres=num(r["IrrigatedAreaQuantity"]),
                   lon=num(r["Longitude"]), lat=num(r["Latitude"]))


CA_ACTIVE = {"Licensed", "Certified", "Permitted", "Registered", "Claimed", "Claimed - Local Oversight", "Active", "Adjudicated"}
CA_INACTIVE = {"Inactive", "Revoked", "Cancelled", "Rejected", "Closed"}


def ca_kind(t, s):
    if s == "Adjudicated":
        return "Decreed"
    if t.startswith("Statement of Div") or t == "Federal Claims":
        return "Claim"
    if t.startswith("Registration") or "Stockpond" in t:
        return "Registration"
    if t.startswith("Appropriative") or t == "Temporary Permit":
        return "Permit or certificate"
    return "Other"


def california():
    p = src("California_Water_Ownership", "01_ewrims_exports", "california-water-rights-points-of-diversion",
            "California_Water_Rights_Points_of_Diversion_LIST_Detail_Summary_List.csv")
    seen = set()
    for r in rows(p):
        key = r["APPL_POD"] or (r["APPL_ID"], r["POD_ID"])
        if key in seen:
            continue
        seen.add(key)
        t, s = r["WATER_RIGHT_TYPE"], r["WATER_RIGHT_STATUS"]
        st = r["SOURCE_TYPE"]
        unit = r["DIRECT_DIV_RATE_UNIT"]
        rate = num(r["DIRECT_DIVERSION_RATE"])
        yield dict(state="CA", source_dataset="ca_ewrims_points_of_diversion", feature_type="Point of diversion",
                   right_id=r["APPL_ID"], right_type=t, right_kind=ca_kind(t, s), status=s,
                   status_class="Active" if s in CA_ACTIVE else "Inactive" if s in CA_INACTIVE else "Pending" if s == "Pending" else "Unknown",
                   water_source_type="Groundwater" if (st == "Subsurface" or "Groundwater" in t) else "Storage" if "Stockpond" in t else "Surface" if st == "Surface" else wsource(r["SOURCE_NAME"]),
                   source_name=r["SOURCE_NAME"], priority_date=date(r["PRIORITY_DATE"]), filed_date=date(r["RECEIPT_DATE"]),
                   use=r["USE_CODE"], owner=r["PRIMARY_OWNER_NAME"] or r["APPLICATION_PRIMARY_OWNER"],
                   flow_cfs=rate if unit == "Cubic Feet per Second" else (rate / GPM_PER_CFS if rate and "Gallons per Minute" in unit else None),
                   volume_af=num(r["FACE_VALUE_AMOUNT"]) if "Acre-feet" in r["FACE_VALUE_UNITS"] else None,
                   acres=num(r["USE_NET_ACREAGE"]) or None,
                   record_url=None, lon=num(r["LONGITUDE"]), lat=num(r["LATITUDE"]))


# Wyoming: e-Permit search exports (Wyoming_Water_Ownership\fetch_wy_epermit.py)
WY_COURT_PREFIX = set("DBWEMKHJLRSC")  # court-decree and compact prefixes in e-Permit's permit-number list


def wy_status(s):
    t = (s or "").lower()
    if any(k in t for k in ("cancel", "abandon", "expire", "reject", "withdraw", "forfeit")):
        return "Inactive"
    if any(k in t for k in ("incomplete", "suspend", "pending")):
        return "Pending"
    if any(k in t for k in ("adjudicated", "complete", "good standing", "active")):
        return "Active"
    return "Unknown"


def wy_kind(r):
    pre, suf, st = r.get("PermitPrefix", "").strip().upper(), r.get("PermitSuffix", "").strip().upper(), (r.get("SummaryWRStatus") or "").lower()
    if suf == "C":
        return "Claim"
    if suf == "G":
        return "Registration"
    if suf == "F":
        return "Instream or reservation"
    if pre in WY_COURT_PREFIX or pre == "T" or "adjudicated" in st and "unadjudicated" not in st:
        return "Decreed"
    return "Permit or certificate"


def wy_source(ft):
    t = (ft or "").lower()
    if "ground" in t or "well" in t:
        return "Groundwater"
    if "spring" in t:
        return "Spring"
    if "reservoir" in t or "storage" in t:
        return "Storage"
    if "stream" in t or "diversion" in t or "ditch" in t:
        return "Surface"
    return "Unknown"


def wyoming():
    p = src("Wyoming_Water_Ownership", "data", "wy_epermit_rights.csv")
    if not os.path.exists(p):
        print("WY: wy_epermit_rights.csv not found; run Wyoming_Water_Ownership\\fetch_wy_epermit.bat first")
        return
    for r in rows(p):
        ws = wy_source(r.get("Facility type"))
        q = num(r.get("Total Flow(CFS)/ Appropriation(GPM)"))
        cfs = (q / GPM_PER_CFS if ws == "Groundwater" else q) if q else None
        vol = num(r.get("Total Capacity (AF/Yr)")) or num(r.get("Size of Reservoir(AF)")) or None
        owner = clean(r.get("Company")) or clean(" ".join(x for x in (r.get("FirstName", ""), r.get("LastName", "")) if x.strip()))
        yield dict(state="WY", source_dataset="wy_epermit_rights", feature_type="Point of diversion",
                   right_id=clean(r.get("WR Number")), right_type=clean(r.get("Facility type")), right_kind=wy_kind(r),
                   status=clean(r.get("SummaryWRStatus")), status_class=wy_status(r.get("SummaryWRStatus")),
                   water_source_type=ws, source_name=clean(r.get("Stream Source")),
                   priority_date=date(r.get("PriorityDate")), use=clean(r.get("Uses")), owner=owner,
                   flow_cfs=cfs, volume_af=vol, record_url=None,
                   lon=num(r.get("Longitude")), lat=num(r.get("Latitude")))


READERS = [("CO", colorado), ("UT", utah), ("AZ", arizona), ("AK", alaska), ("CA", california), ("ID", idaho),
           ("MT", montana), ("NV", nevada), ("NM", new_mexico), ("OR", oregon), ("WA", washington), ("WY", wyoming)]


# ---------- GeoPackage writer ----------
def gpkg_point(x, y):
    # GeoPackage binary header: 'GP', version 0, flags (little endian, envelope xy), srs 4326, envelope, then WKB point
    return b"GP" + bytes([0, 0b00000011]) + struct.pack("<i", 4326) + struct.pack("<4d", x, x, y, y) + struct.pack("<BIdd", 1, 1, x, y)


def init_gpkg(path):
    if os.path.exists(path):
        os.remove(path)
    db = sqlite3.connect(path)
    db.execute("PRAGMA application_id = 1196444487")  # 'GPKG'
    db.execute("PRAGMA user_version = 10300")
    db.execute("PRAGMA journal_mode = OFF")
    db.execute("PRAGMA synchronous = OFF")
    db.execute("PRAGMA temp_store = MEMORY")  # index sorts in memory: the temp disk can be too small
    db.executescript("""
    CREATE TABLE gpkg_spatial_ref_sys (srs_name TEXT NOT NULL, srs_id INTEGER PRIMARY KEY, organization TEXT NOT NULL,
        organization_coordsys_id INTEGER NOT NULL, definition TEXT NOT NULL, description TEXT);
    CREATE TABLE gpkg_contents (table_name TEXT NOT NULL PRIMARY KEY, data_type TEXT NOT NULL, identifier TEXT UNIQUE,
        description TEXT DEFAULT '', last_change DATETIME NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
        min_x DOUBLE, min_y DOUBLE, max_x DOUBLE, max_y DOUBLE, srs_id INTEGER);
    CREATE TABLE gpkg_geometry_columns (table_name TEXT NOT NULL, column_name TEXT NOT NULL, geometry_type_name TEXT NOT NULL,
        srs_id INTEGER NOT NULL, z TINYINT NOT NULL, m TINYINT NOT NULL, CONSTRAINT pk_geom_cols PRIMARY KEY (table_name, column_name));
    CREATE TABLE gpkg_extensions (table_name TEXT, column_name TEXT, extension_name TEXT NOT NULL, definition TEXT NOT NULL,
        scope TEXT NOT NULL, CONSTRAINT ge_tce UNIQUE (table_name, column_name, extension_name));
    """)
    db.executemany("INSERT INTO gpkg_spatial_ref_sys VALUES (?,?,?,?,?,?)", [
        ("Undefined cartesian SRS", -1, "NONE", -1, "undefined", None),
        ("Undefined geographic SRS", 0, "NONE", 0, "undefined", None),
        ("WGS 84 geodetic", 4326, "EPSG", 4326,
         'GEOGCS["WGS 84",DATUM["WGS_1984",SPHEROID["WGS 84",6378137,298.257223563,AUTHORITY["EPSG","7030"]],AUTHORITY["EPSG","6326"]],'
         'PRIMEM["Greenwich",0,AUTHORITY["EPSG","8901"]],UNIT["degree",0.0174532925199433,AUTHORITY["EPSG","9122"]],AUTHORITY["EPSG","4326"]]',
         "longitude/latitude coordinates in decimal degrees on the WGS 84 spheroid")])
    cols = ", ".join(f'"{n}" {t}' for n, t, _ in FIELDS)
    db.execute(f"CREATE TABLE water_rights (fid INTEGER PRIMARY KEY AUTOINCREMENT, geom POINT, {cols})")
    db.execute("INSERT INTO gpkg_geometry_columns VALUES ('water_rights','geom','POINT',4326,0,0)")
    return db


def finish_gpkg(db, ext):
    db.execute("INSERT INTO gpkg_contents (table_name,data_type,identifier,description,min_x,min_y,max_x,max_y,srs_id) VALUES (?,?,?,?,?,?,?,?,4326)",
               ("water_rights", "features", "water_rights",
                "Western US water rights in one common layout (built by build_combined.py)", *ext))
    # spatial index (rtree), as the GeoPackage spec describes
    db.execute("CREATE VIRTUAL TABLE rtree_water_rights_geom USING rtree(id, minx, maxx, miny, maxy)")
    db.execute("INSERT INTO rtree_water_rights_geom SELECT fid, lon, lon, lat, lat FROM water_rights")
    db.execute("INSERT INTO gpkg_extensions VALUES ('water_rights','geom','gpkg_rtree_index','http://www.geopackage.org/spec120/#extension_rtree','write-only')")
    for c in ("state", "right_kind", "status_class", "water_source_type", "priority_year"):
        db.execute(f'CREATE INDEX idx_wr_{c} ON water_rights("{c}")')
    db.executescript("""
    DROP TABLE IF EXISTS state_summary;
    CREATE TABLE state_summary (fid INTEGER PRIMARY KEY AUTOINCREMENT, state TEXT, right_kind TEXT, status_class TEXT,
      features INTEGER, with_priority_date INTEGER, earliest_year INTEGER, latest_year INTEGER);
    INSERT INTO state_summary (state, right_kind, status_class, features, with_priority_date, earliest_year, latest_year)
      SELECT state, right_kind, status_class, COUNT(*) AS features, COUNT(priority_date) AS with_priority_date,
             MIN(priority_year) AS earliest_year, MAX(priority_year) AS latest_year
      FROM water_rights GROUP BY state, right_kind, status_class;
    """)
    db.execute("INSERT INTO gpkg_contents (table_name,data_type,identifier,description) VALUES ('state_summary','attributes','state_summary','Counts by state, kind of right and status class')")
    db.execute("""CREATE TABLE field_descriptions (fid INTEGER PRIMARY KEY AUTOINCREMENT, field TEXT, description TEXT)""")
    db.executemany("INSERT INTO field_descriptions (field, description) VALUES (?,?)", [(n, d) for n, _, d in FIELDS])
    db.execute("INSERT INTO gpkg_contents (table_name,data_type,identifier,description) VALUES ('field_descriptions','attributes','field_descriptions','What each field in water_rights means')")
    db.commit()


def main():
    args = sys.argv[1:]
    limit = None
    if "--limit" in args:
        i = args.index("--limit")
        limit = int(args[i + 1])
        del args[i:i + 2]
    out = args[0] if args else os.path.join(ROOT, "Combined", "Western_Water_Rights.gpkg")
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    db = init_gpkg(out)
    ins = f"INSERT INTO water_rights (geom, {', '.join(chr(34)+n+chr(34) for n in NAMES)}) VALUES (?, {', '.join('?' for _ in NAMES)})"
    ext = [180, 90, -180, -90]
    report = []
    for code, reader in READERS:
        t0 = time.time()
        n_in = n_out = 0
        batch = []
        lo, la_, hi, ha = BBOX[code]
        for rec in reader():
            n_in += 1
            x, y = rec.get("lon"), rec.get("lat")
            if x is None or y is None or not (lo <= x <= hi and la_ <= y <= ha):
                if limit and n_in >= limit:
                    break
                continue
            pd = rec.get("priority_date")
            rec["priority_year"] = int(pd[:4]) if pd else None
            vals = [clean(rec.get(n)) if t == "TEXT" else rec.get(n) for n, t, _ in FIELDS]
            batch.append([gpkg_point(x, y)] + vals)
            n_out += 1
            ext = [min(ext[0], x), min(ext[1], y), max(ext[2], x), max(ext[3], y)]
            if len(batch) >= 20000:
                db.executemany(ins, batch)
                batch = []
            if limit and n_in >= limit:
                break
        if batch:
            db.executemany(ins, batch)
        db.commit()
        report.append((code, n_in, n_out))
        print(f"{code}: read {n_in:,}  written {n_out:,}  dropped (no/bad coordinates) {n_in - n_out:,}  [{time.time() - t0:.0f}s]", flush=True)
    finish_gpkg(db, ext)
    db.execute("CREATE TABLE build_log (fid INTEGER PRIMARY KEY AUTOINCREMENT, state TEXT, rows_read INTEGER, rows_written INTEGER, built TEXT)")
    stamp = datetime.now().strftime("%Y-%m-%d %H:%M")
    db.executemany("INSERT INTO build_log (state, rows_read, rows_written, built) VALUES (?,?,?,?)", [(c, a, b, stamp) for c, a, b in report])
    db.execute("INSERT INTO gpkg_contents (table_name,data_type,identifier,description) VALUES ('build_log','attributes','build_log','Rows read and written per state')")
    db.commit()
    db.close()
    print("Done:", out, flush=True)


if __name__ == "__main__":
    main()
