"""RMN e-Bidding central rules (DRAFT v1.0.0).

One place for the rules that decide what goes into a bid envelope.
Scripts (map, plant-loan letter, fee, envelope check, price check) and the
bid-card checker read rules/ebid_rules.json through this module, so an agent
never has to remember a rule.

Pure standard library. Every check returns plain data (lists of problems),
so callers decide whether to stop.
"""
import datetime
import json
import os
import re

_HERE = os.path.dirname(os.path.abspath(__file__))
RULES_PATH = os.path.join(_HERE, "ebid_rules.json")

_THAI_DIGITS = str.maketrans("๐๑๒๓๔๕๖๗๘๙", "0123456789")


def load_rules(path=RULES_PATH):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


RULES = load_rules()


def thai_digits(s):
    """Thai digits -> Arabic digits (names and quals mix both)."""
    return ("" if s is None else str(s)).translate(_THAI_DIGITS)


# ---------------------------------------------------------------- entities
def normalize_entity(raw):
    """Seed/card entity text -> entity key (RMN, RAKDEE, TAKSILA, JV_RAKMAITRI) or None."""
    t = (raw or "").strip()
    if not t:
        return None
    for key, e in RULES["entities"].items():
        if t == key or t == e["legal_name"] or t in e["aliases"]:
            return key
    return None


def entity(key):
    return RULES["entities"][key]


# ------------------------------------------------------------------ plants
def plant_owner(label):
    """Plant label -> ('OURS', key) | ('THIRD', lender_short) | ('OTHER', label) | (None, None)."""
    t = (label or "").strip()
    if not t or t == "undefined":
        return (None, None)
    for tp in RULES["plants"]["third_party"]:
        if any(k in t for k in tp["keywords"]):
            return ("THIRD", tp["lender_short"])
    for p in RULES["plants"]["ours"]:
        if any(k in t for k in p["keywords"]):
            return ("OURS", p["owner"])
    return ("OTHER", t)


def loan_letter_required(entity_raw, plant_label):
    """True when the plant owner is not the bidding entity. Raises if the card is incomplete."""
    ek = normalize_entity(entity_raw)
    if ek is None:
        raise ValueError("ไม่รู้จักห้างผู้ยื่น: %r" % entity_raw)
    kind, owner = plant_owner(plant_label)
    if kind is None:
        raise ValueError("บัตรยังไม่มีแพล้น จึงบอกไม่ได้ว่าต้องมีใบยืมแพล้นหรือไม่")
    if kind == "OURS":
        return owner != ek
    return True  # third party or unknown plant: always borrowed


def lender_short(plant_label):
    kind, owner = plant_owner(plant_label)
    if kind == "OURS":
        return entity(owner)["short"]
    if kind == "THIRD":
        return owner
    return None


def map_header_owner(plant_label, third_party_legal_name=None):
    """Legal name for the map sentence 'จากโรงงานผสม Asphalt Concrete ของ …' (= plant owner)."""
    kind, owner = plant_owner(plant_label)
    if kind == "OURS":
        return entity(owner)["legal_name"]
    if third_party_legal_name:
        return third_party_legal_name
    raise ValueError("แพล้นของบุคคลภายนอก: ต้องส่งชื่อนิติบุคคลตาม DBD ของผู้ให้ยืมมาด้วย")


# ------------------------------------------------------------ agency name
# Marx 2027-01-02 "แก้กฎทั้งหมด": short names beside the table (the rules JSON stays as it is, so its sha256 and the results
# stored against it keep counting). "กรมทางหลวง(ชนบท) โดย X" is judged by X.
AGENCY_ABBREV_EXTRA = [
    {"full_regex": r"^สำนักงานทางหลวงที่\s*([0-9]+)$", "short": "สนง.ทล.{1}"},
    {"full_regex": r"^สำนักงานทางหลวงชนบท\s*(?!ที่)(?!จังหวัด)(.+)$", "short": "ทช.{1}"},
]
_DEPT_PREFIX = re.compile(r"^กรมทางหลวง(?:ชนบท)?\s*โดย\s*")


def agency_short(full):
    """Full agency name (as in e-GP / seed) -> (short label, known). Thai digits -> Arabic."""
    t = _DEPT_PREFIX.sub("", re.sub(r"\s+", " ", thai_digits(full or "")).strip())
    for row in RULES["file_names"]["agency_abbrev"] + AGENCY_ABBREV_EXTRA:
        m = re.match(row["full_regex"], t)
        if m:
            return (row["short"].format(None, *[g.strip() for g in m.groups()]), True)
    return (t, False)


def _is_long_agency(label):
    t = (label or "").strip()
    return any(t.startswith(w) for w in RULES["file_names"]["agency_long_words"])


def _is_old_agency_label(label):
    return any(re.match(p, (label or "").strip()) for p in RULES["file_names"]["old_agency_label_regex"])


# -------------------------------------------------------------- file names
class NameError_(ValueError):
    pass


def _check_parts(agency, road, project_id):
    fn = RULES["file_names"]
    pid = thai_digits(project_id)
    if not re.match(fn["project_id_regex"], pid):
        raise NameError_("เลขโครงการต้องเป็นตัวเลข 11 หลัก: %r" % project_id)
    for part in (agency, road):
        if part is not None and any(c in str(part) for c in "\t\r\n\u00a0\u200b"):
            raise NameError_("มีอักขระพิเศษ (tab / ขึ้นบรรทัด / ช่องว่างพิเศษ): %r" % part)
    if not agency or "[" in agency or "]" in agency or agency != agency.strip():
        raise NameError_("ชื่อหน่วยงานว่าง มีวงเล็บเหลี่ยม หรือมีช่องว่างหัวท้าย: %r" % agency)
    if _is_old_agency_label(agency):
        raise NameError_("ป้ายหน่วยงานแบบเก่า: %r" % agency)
    if _is_long_agency(agency):
        raise NameError_("ใช้ชื่อหน่วยงานแบบย่อ (มาร์คตัดสิน 21 ธ.ค.) เช่น %s: %r" % (agency_short(agency)[0], agency))
    if not road:
        raise NameError_("สายทางว่าง")
    if re.search(fn["road_forbidden_regex"], thai_digits(road)):
        raise NameError_("สายทางต้องไม่มี กม. (มาร์คตัดสิน 21 ธ.ค.): %r" % road)
    if re.search(fn["road_chainage_regex"], thai_digits(road)):
        raise NameError_("สายทางต้องไม่มีเลขระยะ เช่น 45+447 (มาร์คตัดสิน 21 ธ.ค.): %r" % road)
    if road != road.strip():
        raise NameError_("สายทางมีช่องว่างหัวท้าย: %r" % road)
    for part in (agency, road):
        if any(c in part for c in fn["forbidden_chars"]):
            raise NameError_("มีอักขระที่ใช้ในชื่อไฟล์ไม่ได้: %r" % part)
    return pid


def _check_length(name):
    n = len(name.encode("utf-8"))
    if n > RULES["file_names"]["max_bytes_utf8"]:
        raise NameError_("ชื่อไฟล์ยาว %d byte เกิน %d" % (n, RULES["file_names"]["max_bytes_utf8"]))
    return name


def map_filename(agency, road, project_id):
    pid = _check_parts(agency, road, project_id)
    if any(w in road for w in RULES["file_names"]["road_forbidden_words_map"]):
        raise NameError_("ชื่อแผนที่ต้องไม่ระบุแพล้น/ผู้ให้ยืม: %r" % road)
    return _check_length(RULES["file_names"]["map"].format(agency=agency, road=road, project_id=pid))


def loan_filename(agency, road, project_id, lender, borrower):
    pid = _check_parts(agency, road, project_id)
    if not lender or not borrower:
        raise NameError_("ต้องระบุผู้ให้ยืมและผู้ยืม")
    if lender == borrower:
        raise NameError_("ผู้ให้ยืมกับผู้ยืมเป็นรายเดียวกัน: %r" % lender)
    return _check_length(RULES["file_names"]["loan"].format(
        agency=agency, road=road, project_id=pid, lender=lender, borrower=borrower))


_MAP_RE = re.compile(r"^แผนที่ \[([^\]]+)\] สาย_(.+) ([0-9]{11})\.pdf$")
_LOAN_RE = re.compile(r"^ใบยืมแพล้น \[([^\]]+)\] สาย_(.+) ([0-9]{11}) \((.+) ให้ (.+) ยืมแพล้น\)\.pdf$")


def file_kind(name):
    n = name.strip()
    if n.startswith("แผนที่"):
        return "map"
    if n.startswith("ใบยืมแพล้น") or ("ยินยอม" in n and not n.startswith("แผนที่")):
        return "loan"
    return "other"


def check_filename(name, project_id=None):
    """Problems (list of Thai strings) for a map or loan-letter name. [] = OK. Other files: []."""
    probs = []
    if not isinstance(name, str) or not name.strip():
        return ["ชื่อไฟล์ว่างหรือไม่ใช่ข้อความ"]
    if any(c in name for c in "\t\r\n\u00a0\u200b"):
        return ["ชื่อไฟล์มีอักขระพิเศษ (tab / ขึ้นบรรทัด / ช่องว่างพิเศษ)"]
    kind = file_kind(name)
    if kind == "other":
        return probs
    for pat in RULES["file_names"]["old_patterns"]:
        if re.match(pat, name):
            probs.append("ชื่อแบบเก่า (ก่อน 9 ธ.ค.) ใช้ไม่ได้")
            return probs
    if len(name.encode("utf-8")) > RULES["file_names"]["max_bytes_utf8"]:
        probs.append("ชื่อยาวเกิน 255 byte")
    rx = _MAP_RE if kind == "map" else _LOAN_RE
    m = rx.match(thai_digits(name))
    if not m:
        if kind == "map" and name.endswith("ยืมแพล้น).pdf"):
            probs.append("แผนที่ต้องไม่ต่อท้ายผู้ให้ยืม (มาร์คตัดสิน 21 ธ.ค.)")
        else:
            probs.append("ไม่ตรงรูปแบบ: %s" % RULES["file_names"][kind])
        return probs
    label = m.group(1)
    if label != label.strip():
        probs.append("ป้ายหน่วยงานมีช่องว่างหัวท้าย")
    if _is_long_agency(label):
        probs.append("ชื่อหน่วยงานต้องเป็นแบบย่อ (มาร์คตัดสิน 21 ธ.ค.)")
    if _is_old_agency_label(label):
        probs.append("ป้ายหน่วยงานแบบเก่า (แขวงทางหลวงชนบทใช้ ทช. ตามมาร์ค 21 ธ.ค.)")
    road = m.group(2)
    if kind == "map" and any(w in road for w in RULES["file_names"]["road_forbidden_words_map"]):
        probs.append("ชื่อแผนที่ต้องไม่ระบุแพล้น/ผู้ให้ยืม")
    if re.search(RULES["file_names"]["road_chainage_regex"], road):
        probs.append("สายทางมีเลขระยะ (มาร์คตัดสิน 21 ธ.ค. ให้ตัดออก)")
    if re.search(RULES["file_names"]["road_forbidden_regex"], road):
        probs.append("สายทางมี กม. (มาร์คตัดสิน 21 ธ.ค. ให้ตัดออก)")
    if kind == "map" and road.endswith("ยืมแพล้น)"):
        probs.append("แผนที่ต้องไม่ต่อท้ายผู้ให้ยืม (มาร์คตัดสิน 21 ธ.ค.)")
    if kind == "loan" and m.group(4) == m.group(5):
        probs.append("ผู้ให้ยืมกับผู้ยืมเป็นรายเดียวกัน")
    if project_id and m.group(3) != thai_digits(project_id):
        probs.append("เลขโครงการในชื่อ %s ไม่ใช่ %s" % (m.group(3), project_id))
    return probs


# ------------------------------------------------------ envelope (by names)
def required_docs(card):
    """card: dict with id, entity, plant, qual. Returns list of (key, label, regex)."""
    rd = RULES["required_docs"]
    req = [("map", "แผนที่แสดงเส้นทางขนส่งของงานนี้", re.compile(rd["map"]["file_regex"]))]
    if loan_letter_required(card.get("entity"), card.get("plant")):
        req.append(("loan_letter", "ใบยืมแพล้นของงานนี้", re.compile(rd["loan_letter"]["file_regex"])))
    return req + qual_requirements(card)


def qual_requirements(card):
    """Documents the card's qual text asks for (registration type / grade / PIR / financial statement)."""
    rd = RULES["required_docs"]
    q = thai_digits(card.get("qual") or "")
    req = []
    for n in sorted(set(re.findall(rd["registration_type"]["qual_regex"], q))):
        req.append(("registration_type_%s" % n, "ใบทะเบียนประเภท %s" % n,
                    re.compile(rd["registration_type"]["file_regex_template"].format(n=n))))
    for n in sorted(set(re.findall(rd["contractor_grade"]["qual_regex"], q))):
        req.append(("contractor_grade_%s" % n, "ใบทะเบียนผู้ประกอบการงานก่อสร้าง ชั้น %s" % n,
                    re.compile(rd["contractor_grade"]["file_regex"])))
    rr = rd["recycling_registration"]
    if re.search(rr["qual_regex"], q, re.I) and not re.search(rr["qual_unless_regex"], q):
        req.append(("recycling_registration", "ทะเบียน Pavement In-Place Recycling", re.compile(rr["file_regex"], re.I)))
    if re.search(rd["financial_statement"]["qual_regex"], q):
        req.append(("financial_statement", "งบการเงิน (มูลค่าสุทธิเป็นบวก)",
                    re.compile(rd["financial_statement"]["file_regex"], re.I)))
    return req


_PID_ANY = re.compile(r"(?<![0-9])(6[0-9]{10})(?![0-9])")


def check_envelope(card, names):
    """Names of the files about to be uploaded -> {'fail': [...], 'warn': [...]}."""
    pid = thai_digits(card.get("id")).strip()
    fail, warn = [], []
    if not re.match(RULES["file_names"]["project_id_regex"], pid):
        return {"fail": ["บัตรไม่มีเลขโครงการ 11 หลัก: %r" % card.get("id")], "warn": []}
    bad = [n for n in names if not isinstance(n, str) or not n.strip()]
    if bad:
        fail.append("มีชื่อไฟล์ว่างหรือไม่ใช่ข้อความ %d รายการ" % len(bad))
    tnames = [thai_digits(n) for n in names if isinstance(n, str) and n.strip()]
    try:
        reqs = required_docs(card)
    except ValueError as e:
        return {"fail": fail + ["บัตรไม่ครบ: %s" % e], "warn": warn}
    for key, label, rx in reqs:
        if key in ("map", "loan_letter"):
            hits = [n for n in tnames if rx.search(n) and file_kind(n) == ("map" if key == "map" else "loan") and pid in n]
        else:
            hits = [n for n in tnames if rx.search(n)]
        if not hits:
            fail.append("ขาด: %s" % label)
    want_label = agency_short(card.get("agency"))[0] if card.get("agency") else None
    if not want_label:
        fail.append("บัตรไม่มีชื่อหน่วยงาน จึงตรวจว่าแผนที่/ใบยืมเป็นของหน่วยงานนี้ไม่ได้")
    want_lender = lender_short(card.get("plant"))
    ek = normalize_entity(card.get("entity"))
    want_borrower = entity(ek)["short"] if ek else None
    for n in tnames:
        kind = file_kind(n)
        for p in check_filename(n, pid if kind in ("map", "loan") else None):
            # an off-pattern loan-letter name that still carries this project number is a warning, not a stop
            (warn if kind == "loan" and p.startswith("ไม่ตรงรูปแบบ") and pid in n else fail).append("%s — %s" % (n, p))
        mm = (_MAP_RE if kind == "map" else _LOAN_RE).match(n) if kind in ("map", "loan") else None
        if mm and want_label and mm.group(1).strip() != want_label:
            fail.append("%s — หน่วยงานในชื่อ [%s] ไม่ใช่ของงานนี้ [%s] (เลขโครงการอาจซ้ำข้ามหน่วยงาน)" % (n, mm.group(1), want_label))
        if mm and kind == "loan":
            if want_lender is None:
                warn.append("%s — แพล้นไม่อยู่ในรายการ ตรวจผู้ให้ยืมไม่ได้ ดูด้วยตา" % n)
            elif mm.group(4) != want_lender:
                fail.append("%s — ผู้ให้ยืม %s ไม่ใช่เจ้าของแพล้นของงานนี้ (%s)" % (n, mm.group(4), want_lender))
            if want_borrower and mm.group(5) != want_borrower:
                fail.append("%s — ผู้ยืม %s ไม่ใช่ห้างผู้ยื่น (%s)" % (n, mm.group(5), want_borrower))
        for other in set(_PID_ANY.findall(n)) - {pid}:
            msg = "%s — มีเลขโครงการ %s ไม่ใช่ %s" % (n, other, pid)
            (fail if kind in RULES["required_docs"]["foreign_project_id"]["kinds_fail"] else warn).append(msg)
    return {"fail": fail, "warn": warn}


# ------------------------------------------------------------------- price
def bond_amount(budget):
    p = RULES["price"]
    return round(budget * p["bond_rate"], 2) if budget > p["bond_threshold"] else 0


_PLAIN_NUM = re.compile(r"^[0-9]+(?:\.[0-9]+)?$")


def _num(x):
    """Plain positive number, or text like '5,300,000' / '๕,๓๐๐,๐๐๐' -> float.
    None or blank -> None (not given). Raises ValueError for bool, NaN, inf, negative or any other text."""
    if x is None:
        return None
    if isinstance(x, bool):
        raise ValueError("bool")
    if isinstance(x, (int, float)):
        v = float(x)
    else:
        t = thai_digits(str(x)).replace(",", "").strip()
        if t == "":
            return None
        if not _PLAIN_NUM.match(t):
            raise ValueError(t)
        v = float(t)
    if v != v or v in (float("inf"), float("-inf")) or v < 0:
        raise ValueError(repr(x))
    return v


def price_check(card_id, bid, budget, mid_price, price_project_id):
    """level: ok | warn | stop. Price must come with its own project number (never by order).
    A bid equal to a limit is not over it. No budget and no midPrice = ceiling unknown = stop."""
    if not price_project_id:
        return {"level": "stop", "reasons": ["ราคาไม่มีเลขโครงการกำกับ ห้ามจับคู่ตามลำดับข้อความ"]}
    if thai_digits(str(price_project_id)).strip() != thai_digits(str(card_id)).strip():
        return {"level": "stop", "reasons": ["ราคานี้เป็นของงาน %s ไม่ใช่ %s" % (price_project_id, card_id)]}
    vals = {}
    for label, x in (("ราคายื่น", bid), ("งบประมาณ", budget), ("ราคากลาง", mid_price)):
        try:
            vals[label] = _num(x)
        except ValueError:
            return {"level": "stop", "reasons": ["%s อ่านไม่ได้หรือไม่ใช่ตัวเลขบวก: %r" % (label, x)]}
    bid, budget, mid_price = vals["ราคายื่น"], vals["งบประมาณ"], vals["ราคากลาง"]
    if bid is None or bid <= 0:
        return {"level": "stop", "reasons": ["ไม่มีราคายื่น"]}
    if not budget and not mid_price:
        return {"level": "stop", "reasons": ["ไม่มีทั้งงบและราคากลาง จึงไม่รู้เพดาน ห้ามยื่นจนมาร์คยืนยัน"]}
    ceiling = max(budget or 0, mid_price or 0)
    if bid > ceiling:
        return {"level": "stop", "reasons": ["ราคา %s เกิน max(งบ, ราคากลาง) = %s ต้องให้มาร์คพิมพ์ยืนยัน" % (bid, ceiling)]}
    if mid_price and bid > mid_price:
        return {"level": "warn", "reasons": ["ราคา %s เกินราคากลาง %s (ไม่เกินงบ) ต้องให้มาร์ครับทราบ" % (bid, mid_price)]}
    if not mid_price:
        return {"level": "warn", "reasons": ["ยังไม่มีราคากลางจากหน้า e-GP"]}
    return {"level": "ok", "reasons": []}


# ----------------------------------------------------------- company docs
def parse_doc_date(name):
    """(y_be, m, d) from a file name like '@11-11-69', '#17-6-2569', '21_04_69', or None."""
    rx = re.compile(RULES["company_docs"]["date_regex"])
    found = None
    for m in rx.finditer(thai_digits(name)):
        d, mo, y = int(m.group(1)), int(m.group(2)), m.group(3)
        if len(y) == 2:
            y = 2500 + int(y)
        else:
            y = int(y)
            if y < 2400:
                y += 543
        try:
            datetime.date(y - 543, mo, d)
        except ValueError:
            continue
        found = (y, mo, d)
    return found


def latest_doc(names):
    """Newest dated file among candidates of one entity + doc type. Undated files are reported."""
    dated = [(parse_doc_date(n), n) for n in names]
    undated = [n for dt, n in dated if dt is None]
    dated = sorted([x for x in dated if x[0] is not None])
    return {"latest": dated[-1][1] if dated else None, "undated": undated}


def check_doc_is_latest(chosen, candidates):
    r = latest_doc(candidates)
    probs = []
    if parse_doc_date(chosen) is None:
        probs.append("%s — ไม่มีวันที่ในชื่อ ตรวจความใหม่ไม่ได้" % chosen)
    elif r["latest"] and chosen != r["latest"]:
        probs.append("%s ไม่ใช่ฉบับล่าสุด (ล่าสุด: %s)" % (chosen, r["latest"]))
    return probs


# ------------------------------------------------------------------ dates
_THAI_MONTHS = "มกราคม กุมภาพันธ์ มีนาคม เมษายน พฤษภาคม มิถุนายน กรกฎาคม สิงหาคม กันยายน ตุลาคม พฤศจิกายน ธันวาคม".split()


def check_letter_date(s):
    """Letter dates must be Buddhist era. '2026-12-21' -> problem; '21 ธันวาคม 2569' -> []."""
    t = thai_digits(s or "").strip()
    years = [int(y) for y in re.findall(r"(?<![0-9])([0-9]{4})(?![0-9])", t)]
    if not years:
        return ["ไม่มีปีในวันที่: %r" % s]
    if any(not (2500 <= y <= 2600) for y in years):
        return ["วันที่ต้องเป็น พ.ศ. ไม่ใช่ ค.ศ.: %r" % s]
    if not any(m in t for m in _THAI_MONTHS):
        return ["ใช้ชื่อเดือนภาษาไทย: %r" % s]
    return []


# ======================================================== v1.1 rule sets
# strict_rules (กลุ่ม ก) = stop · agency_dependent_rules (กลุ่ม ข) = warn.
# Each result: {"id", "level", "status", "reasons"} where status is one of
#   pass | fail | need_data | warn | not_applicable | not_in_effect
# fail and need_data both make the envelope stop (need_data = the card lacks
# a field the rule needs; commissioner default, see open_items_v1_1).

def be_date(s):
    """'2569-11-26' (BE) or '2026-11-26' (CE) -> (y_be, m, d) or None."""
    m = re.match(r"^\s*([0-9]{4})-([0-9]{1,2})-([0-9]{1,2})\s*$", thai_digits(s or ""))
    if not m:
        return None
    y, mo, d = int(m.group(1)), int(m.group(2)), int(m.group(3))
    if y < 2400:
        y += 543
    try:
        datetime.date(y - 543, mo, d)
    except ValueError:
        return None
    return (y, mo, d)


def _days(a, b):
    """Days from BE tuple a to BE tuple b."""
    return (datetime.date(b[0] - 543, b[1], b[2]) - datetime.date(a[0] - 543, a[1], a[2])).days


def job_date(card):
    return be_date(card.get("announced")) or be_date(card.get("date"))


def in_effect(rule, card):
    eff = rule.get("effective_from")
    if not eff:
        return True
    jd = job_date(card)
    return True if jd is None else jd >= be_date(eff)


def name_entities(name):
    """Entity keys named in a file name (tokens from entities.name_tokens)."""
    t = thai_digits(name or "")
    tl = t.lower()
    found = set()
    for key, e in RULES["entities"].items():
        if any(tok.lower() in tl for tok in e.get("name_tokens", [])):
            found.add(key)
    for key, shadows in RULES.get("entity_token_shadow", {}).items():
        if key in found and any(s in found for s in shadows):
            found.discard(key)
    return found


_LOCAL_SHORT = re.compile(r"(?<![ก-ฮ])(อบต|ทต|ทม|ทน|อบจ)\s*[._]\s*([ก-๙]+)")
_LOCAL_FULL = re.compile(r"(องค์การบริหารส่วนตำบล|องค์การบริหารส่วนจังหวัด|เทศบาลตำบล|เทศบาลเมือง|เทศบาลนคร)\s*([ก-๙]+)")
_FULL_TO_SHORT = {"องค์การบริหารส่วนตำบล": "อบต", "องค์การบริหารส่วนจังหวัด": "อบจ",
                  "เทศบาลตำบล": "ทต", "เทศบาลเมือง": "ทม", "เทศบาลนคร": "ทน"}


def local_agency_labels(text):
    """[(type, name)] of local-government agencies written in a text (short or full form)."""
    t = thai_digits(text or "")
    out = [(m.group(1), m.group(2)) for m in _LOCAL_SHORT.finditer(t)]
    out += [(_FULL_TO_SHORT[m.group(1)], m.group(2)) for m in _LOCAL_FULL.finditer(t)]
    return out


def _card_label(card):
    return agency_short(card.get("agency"))[0] if card.get("agency") else None


def agency_group(card):
    label = _card_label(card) or ""
    for g, rx in RULES.get("agency_groups", {}).items():
        if re.match(rx, label):
            return g
    return None


def _num_or_none(x):
    try:
        return _num(x)
    except ValueError:
        return "bad"


_WORK_OR_CONTRACT = re.compile(r"ผลงาน|สัญญา|BOQ", re.I)
_FEE_NOTICE = re.compile(r"ใบแจ้งชำระ|ใบแจ้งการชำระ")
_FEE_SLIP = re.compile(r"สลิป|ค่าแบบ|หลักฐานการโอน|slip", re.I)
_WORK_CERT = re.compile(r"หนังสือรับรองผลงาน")
_QUAL_WORK_MIN = re.compile(r"ผลงาน[^≥\n]*(?:≥|>=|ไม่น้อยกว่า)\s*([0-9][0-9,]*)")


def _r(status, *reasons):
    return (status, list(reasons))


def _c_entity_files(card, names):
    ek = normalize_entity(card.get("entity"))
    if ek is None:
        return _r("need_data", "บัตรไม่มีห้างผู้ยื่นที่รู้จัก: %r" % card.get("entity"))
    bad, soft = [], []
    for n in names:
        if file_kind(n) == "loan":
            continue
        ents = name_entities(n)
        if ents and ek not in ents:
            msg = "%s — เป็นเอกสารของ %s ไม่ใช่ของผู้ยื่น (%s) ถ้าเป็น รง.4 ของผู้ให้ยืม ให้รวมในใบยืมแพล้น" % (
                n, "/".join(sorted(entity(e)["short"] for e in ents)), entity(ek)["short"])
            (soft if ek.startswith("JV_") else bad).append(msg)
    if bad:
        return _r("fail", *bad)
    if soft:
        return _r("warn", *soft)
    return _r("pass")


def _c_agency_files(card, names):
    label = _card_label(card)
    if not label:
        return _r("need_data", "บัตรไม่มีชื่อหน่วยงาน")
    own = local_agency_labels(label)
    bad = []
    for n in names:
        kind = file_kind(n)
        if kind in ("map", "loan") and (_MAP_RE if kind == "map" else _LOAN_RE).match(thai_digits(n)):
            continue  # bracket label already checked by check_envelope
        if _WORK_OR_CONTRACT.search(n):
            continue
        for lab in local_agency_labels(n):
            if lab not in own:
                bad.append("%s — เป็นไฟล์ของ %s.%s ไม่ใช่ของงานนี้ (%s)" % (n, lab[0], lab[1], label))
                break
    return _r("fail", *bad) if bad else _r("pass")


def _plant_kind(card):
    try:
        return loan_letter_required(card.get("entity"), card.get("plant")), None
    except ValueError as e:
        return None, str(e)


def _c_loan_letter(card, names):
    need, err = _plant_kind(card)
    if need is None:
        return _r("need_data", err)
    if not need:
        return _r("not_applicable")
    pid = thai_digits(card.get("id")).strip()
    # new-style name (not the pre-9-Dec "ใบยืมแพล้น_" form) that carries this project number counts, even if the rest is off-pattern
    hits = [n for n in names if file_kind(n) == "loan" and thai_digits(n).strip().startswith("ใบยืมแพล้น")
            and not any(re.match(p, n.strip()) for p in RULES["file_names"]["old_patterns"]) and pid in thai_digits(n)]
    if hits:
        return _r("pass", "ดูด้วยตา: ในไฟล์มีหนังสือยินยอม + DBD + รง.4 ของผู้ให้ใช้ และลงนามแล้ว")
    return _r("fail", "แพล้น %r ไม่ใช่ของผู้ยื่น แต่ไม่มีใบยืมแพล้นของงาน %s (ชื่อแบบใหม่)" % (card.get("plant"), pid))


def _c_doc_fee(card, names):
    fee = _num_or_none(card.get("docFee"))
    if fee is None:
        return _r("need_data", "บัตรไม่มีค่าซื้อเอกสาร (docFee; 0 = ไม่มีค่าเอกสาร)")
    if fee == "bad":
        return _r("need_data", "docFee อ่านไม่ได้: %r" % card.get("docFee"))
    if fee == 0:
        return _r("not_applicable")
    out = []
    # the payment-evidence file counts as the notice when the card says the slip is inside the notice (feeSlipEmbedded)
    notices = [n for n in names if _FEE_NOTICE.search(n) or (card.get("feeSlipEmbedded") is True and _FEE_SLIP.search(n))]
    slips = [n for n in names if _FEE_SLIP.search(n) and not _FEE_NOTICE.search(n)]
    if not notices:
        out.append(("fail", "ขาดใบแจ้งชำระค่าซื้อเอกสาร"))
    if not slips and card.get("feeSlipEmbedded") is not True:
        out.append(("fail", "ไม่มีไฟล์สลิปแยก และยังไม่มีใครยืนยันว่าเปิดใบแจ้งแล้วเห็นสลิปข้างใน (feeSlipEmbedded)"))
    ek = normalize_entity(card.get("entity"))
    payer = normalize_entity(card.get("feePayer")) if card.get("feePayer") else None
    if not card.get("feePayer"):
        out.append(("need_data", "บัตรไม่มีผู้จ่ายค่าเอกสาร (feePayer)"))
    elif payer is None or payer != ek:
        out.append(("fail", "ผู้จ่ายค่าเอกสาร %r ไม่ใช่ห้างผู้ยื่น" % card.get("feePayer")))
    paid, jd = be_date(card.get("feePaidDate")), be_date(card.get("date"))
    if paid is None or jd is None:
        out.append(("need_data", "บัตรไม่มีวันจ่ายค่าเอกสาร (feePaidDate) หรือวันยื่น (date)"))
    elif paid != jd:
        out.append(("fail", "จ่ายค่าเอกสารวันที่ %s ไม่ใช่วันยื่น %s" % (card.get("feePaidDate"), card.get("date"))))
    return _merge(out)


def _merge(out):
    if not out:
        return _r("pass")
    status = "fail" if any(s == "fail" for s, _ in out) else ("need_data" if any(s == "need_data" for s, _ in out) else "warn")
    tag = {"need_data": "ต้องกรอก: ", "warn": "เตือน: "}
    return (status, [(tag.get(s, "") if s != status else "") + m for s, m in out])


def _c_bond(card, names):
    budget = _num_or_none(card.get("budget"))
    if budget in (None, "bad"):
        return _r("need_data", "บัตรไม่มีวงเงินงบประมาณ")
    if budget <= RULES["price"]["bond_threshold"]:
        return _r("not_applicable")
    ek = normalize_entity(card.get("entity"))
    method = (card.get("bondMethod") or "").strip()
    out = []
    if not method:
        return _r("need_data", "วงเงินเกิน 5 ล้าน: บัตรไม่มีวิธีวางหลักประกัน (bondMethod)")
    if method == "none":
        return _r("fail", "วงเงินเกิน 5 ล้าน ต้องวางหลักประกันซอง")
    if method == "e-LG" and ek and not entity(ek)["elg_allowed"]:
        out.append(("fail", "%s ใช้ e-LG ไม่ได้" % entity(ek)["short"]))
    want = bond_amount(budget)
    amt = _num_or_none(card.get("bondAmount"))
    if amt in (None, "bad"):
        out.append(("need_data", "บัตรไม่มียอดหลักประกัน (bondAmount) ต้องเป็น %s" % want))
    elif abs(amt - want) > 0.5:
        out.append(("fail", "ยอดหลักประกัน %s ไม่ใช่ 5%% ของวงเงิน = %s" % (amt, want)))
    if not card.get("bondEntity"):
        out.append(("need_data", "บัตรไม่มีชื่อผู้วางหลักประกัน (bondEntity)"))
    elif normalize_entity(card.get("bondEntity")) != ek:
        out.append(("fail", "ผู้วางหลักประกัน %r ไม่ใช่ห้างผู้ยื่น" % card.get("bondEntity")))
    return _merge(out)


def _expiry(card, key, label):
    exp = be_date((card.get("expiry") or {}).get(key))
    jd = be_date(card.get("date"))
    if exp is None or jd is None:
        return ("need_data", "บัตรไม่มีวันหมดอายุ %s (expiry.%s) หรือวันยื่น" % (label, key))
    if exp < jd:
        return ("fail", "%s หมดอายุ %s ก่อนวันยื่น %s" % (label, card["expiry"][key], card.get("date")))
    return None


def _c_registration_expiry(card, names):
    if not (card.get("qual") or "").strip():
        return _r("need_data", "บัตรไม่มีคุณสมบัติ (qual) จึงบอกไม่ได้ว่า TOR ขอทะเบียนอะไร")
    reqs = [r for r in qual_requirements(card) if r[0].startswith(("registration_type", "recycling", "contractor_grade"))]
    if not reqs:
        return _r("not_applicable")
    tnames = [thai_digits(n) for n in names]
    out = [("fail", "ขาด: %s" % label) for key, label, rx in reqs if not any(rx.search(n) for n in tnames)]
    e = _expiry(card, "registration", "ทะเบียน")
    if e:
        out.append(e)
    if any(k == "recycling_registration" for k, _, _ in reqs):
        e = _expiry(card, "pir_card", "บัตรผู้มีสิทธิเสนอราคา PIR")
        if e:
            out.append(e)
    return _merge(out)


def _c_net_worth(card, names):
    q = thai_digits(card.get("qual") or "")
    if not q.strip():
        return _r("need_data", "บัตรไม่มีคุณสมบัติ (qual)")
    if not re.search(RULES["required_docs"]["financial_statement"]["qual_regex"], q):
        return _r("not_applicable")
    out = []
    rx = re.compile(RULES["required_docs"]["financial_statement"]["file_regex"], re.I)
    if not any(rx.search(n) for n in names):
        out.append(("fail", "ขาด: งบการเงิน"))
    nw = _num_or_none(card.get("netWorth")) if not isinstance(card.get("netWorth"), (int, float)) else card.get("netWorth")
    if nw in (None, "bad"):
        out.append(("need_data", "บัตรไม่มีมูลค่าสุทธิ (netWorth)"))
    elif nw <= 0:
        out.append(("fail", "มูลค่าสุทธิไม่เป็นบวก: %s" % nw))
    return _merge(out)


def _c_work_certificate(card, names):
    if card.get("workCertRequired") is False:
        return _r("not_applicable")
    out = []
    if not any(_WORK_CERT.search(n) for n in names):
        has_contract = any("สัญญา" in n for n in names)
        out.append(("fail", "ไม่มีหนังสือรับรองผลงาน" + (" (มีแต่สัญญา ซึ่งใช้แทนไม่ได้)" if has_contract else "")))
    mn = card.get("workCertMin")
    if mn in (None, ""):
        m = _QUAL_WORK_MIN.search(thai_digits(card.get("qual") or ""))
        mn = m.group(1) if m else None
    mn = _num_or_none(mn)
    val = _num_or_none(card.get("workCertValue"))
    if mn in (None, "bad"):
        out.append(("need_data", "ไม่รู้วงเงินผลงานขั้นต่ำตาม TOR (workCertMin หรือ ≥ ใน qual)"))
    elif val in (None, "bad"):
        out.append(("need_data", "บัตรไม่มีวงเงินของผลงานที่ใช้ (workCertValue)"))
    elif val < mn:
        out.append(("fail", "ผลงาน %s ต่ำกว่าที่ TOR ขอ %s" % (val, mn)))
    return _merge(out)


def _c_own_plant_licence(card, names):
    need, err = _plant_kind(card)
    if need is None:
        return _r("need_data", err)
    if need:
        return _r("not_applicable")
    rx = re.compile(RULES["company_docs"]["doc_types"]["RONG4"])
    out = []
    if not any(rx.search(thai_digits(n)) for n in names):
        out.append(("fail", "แพล้นของผู้ยื่นเอง แต่ไม่มีไฟล์ รง.4 / ใบอนุญาตประกอบกิจการโรงงาน"))
    e = _expiry(card, "rong4", "รง.4")
    if e:
        out.append(e)
    return _merge(out)


def _c_numbers(card, names):
    out = []
    tmax, dist = _num_or_none(card.get("torMaxPlantDist")), _num_or_none(card.get("plantDist"))
    if tmax in (None, "bad"):
        out.append(("need_data", "บัตรไม่มีระยะแพล้นสูงสุดตาม TOR (torMaxPlantDist; 0 = TOR ไม่กำหนด)"))
    elif tmax > 0:
        if dist in (None, "bad"):
            out.append(("need_data", "บัตรไม่มีระยะแพล้น (plantDist)"))
        elif dist > tmax:
            out.append(("fail", "ระยะแพล้น %s กม. เกิน TOR %s กม." % (dist, tmax)))
    pc = price_check(card.get("id"), card.get("bid"), card.get("budget"), card.get("midPrice"),
                     card.get("bidProjectId", card.get("id")))
    if pc["level"] == "stop":
        out += [("fail", r) for r in pc["reasons"]]
    elif pc["level"] == "warn":
        out += [("warn", r) for r in pc["reasons"]]
    return _merge(out)


_STRICT_CHECKS = {
    "entity_files": _c_entity_files, "agency_files": _c_agency_files, "loan_letter": _c_loan_letter,
    "doc_fee": _c_doc_fee, "bond": _c_bond, "registration_expiry": _c_registration_expiry,
    "net_worth": _c_net_worth, "work_certificate": _c_work_certificate,
    "own_plant_licence": _c_own_plant_licence, "numbers": _c_numbers,
}


def _agency_rule(rule, card, names):
    label = _card_label(card) or ""
    group = agency_group(card)
    if rule.get("agencies") is not None and rule.get("groups") == []:
        if not any(label.startswith(a) for a in rule["agencies"]):
            return _r("not_applicable")
    elif group not in rule.get("groups", []):
        return _r("not_applicable")
    if rule.get("covered_by"):
        return _r("not_applicable", "ใช้กฎ stop: %s" % rule["covered_by"])
    if rule.get("qual_regex") and not re.search(rule["qual_regex"], card.get("qual") or "", re.I):
        return _r("not_applicable")
    if rule.get("only_if_entity_has_sme"):
        ek = normalize_entity(card.get("entity"))
        jd = job_date(card)
        if ek and jd and entity(ek)["sme"].get(str(jd[0])) is False:
            return _r("not_applicable")
    tnames = [thai_digits(n) for n in names]
    if rule.get("check") == "dbd_age":
        ek = normalize_entity(card.get("entity"))
        rx = re.compile(RULES["company_docs"]["doc_types"]["DBD"])
        dates = [parse_doc_date(n) for n in names if rx.search(n) and (ek in name_entities(n) or not name_entities(n))]
        dates = [d for d in dates if d]
        jd = be_date(card.get("date"))
        if not dates or jd is None:
            return _r("warn", "%s: หาวันที่ของ DBD ในชื่อไฟล์ไม่เจอ" % rule["title"])
        age = _days(max(dates), jd)
        return _r("warn", "%s: DBD อายุ %d วัน" % (rule["title"], age)) if age > rule["max_days"] else _r("pass")
    rxs = rule.get("file_regex_all") or [rule["file_regex"]]
    missing = [rx for rx in rxs if not any(re.search(rx, n, re.I) for n in tnames)]
    return _r("warn", "แนบเผื่อ: %s" % rule["title"]) if missing else _r("pass")


def check_rules(card, names):
    """Run strict_rules (stop) and agency_dependent_rules (warn) on a card + the file names to upload.

    Returns {"level": ok|warn|stop, "rules": [...], "fail": [...], "need_data": [...], "warn": [...]}.
    names may hold anything; non-text / blank entries are ignored here (check_envelope reports them)."""
    names = [n for n in names if isinstance(n, str) and n.strip()]
    rules = []
    for rule in RULES["strict_rules"]:
        if not in_effect(rule, card):
            st, rs = "not_in_effect", ["มีผลตั้งแต่ %s" % rule["effective_from"]]
        else:
            st, rs = _STRICT_CHECKS[rule["check"]](card, names)
        rules.append({"id": rule["id"], "level": rule["level"], "status": st, "reasons": rs})
    for rule in RULES["agency_dependent_rules"]:
        st, rs = _agency_rule(rule, card, names) if in_effect(rule, card) else ("not_in_effect", [])
        rules.append({"id": rule["id"], "level": rule["level"], "status": st, "reasons": rs})
    hist = RULES.get("agency_history", {}).get(_card_label(card) or "")
    fail = ["%s %s" % (r["id"], m) for r in rules if r["status"] == "fail" for m in r["reasons"]]
    need = ["%s %s" % (r["id"], m) for r in rules if r["status"] == "need_data" for m in r["reasons"]]
    warn = ["%s %s" % (r["id"], m) for r in rules if r["status"] == "warn" for m in r["reasons"]]
    if hist:
        warn.append("ประวัติหน่วยงาน: %s" % hist)
    level = "stop" if (fail or need) else ("warn" if warn else "ok")
    return {"level": level, "rules": rules, "fail": fail, "need_data": need, "warn": warn}


def rule_status(result, rule_id):
    return next(r["status"] for r in result["rules"] if r["id"] == rule_id)
