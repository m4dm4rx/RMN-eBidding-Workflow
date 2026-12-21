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
def agency_short(full):
    """Full agency name (as in e-GP / seed) -> (short label, known). Thai digits -> Arabic."""
    t = re.sub(r"\s+", " ", thai_digits(full or "")).strip()
    for row in RULES["file_names"]["agency_abbrev"]:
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
    q = thai_digits(card.get("qual") or "")
    req = [("map", "แผนที่แสดงเส้นทางขนส่งของงานนี้", re.compile(rd["map"]["file_regex"]))]
    if loan_letter_required(card.get("entity"), card.get("plant")):
        req.append(("loan_letter", "ใบยืมแพล้นของงานนี้", re.compile(rd["loan_letter"]["file_regex"])))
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
            fail.append("%s — %s" % (n, p))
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
