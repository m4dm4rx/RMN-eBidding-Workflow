"""Tests for rules/ebid_rules.py (DRAFT). Run: python3 -m unittest discover -s tests -p 'test_*.py'

Fixtures are real names and numbers seen 2026-12-21 (Drive folder listing, seed_bids.js,
bid-card checker regression cases from lab/ebidding-audit-20261221).
"""
import json
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "rules"))
import ebid_rules as R  # noqa: E402


def load_seed():
    s = open(os.path.join(ROOT, "seed_bids.js"), encoding="utf-8").read()
    return json.loads(s[s.index("["): s.rindex("]") + 1])


SEED = load_seed()
FY70 = {r["seq"]: r for r in SEED if r.get("fiscalYear") == 2570}

# Real loan-letter names in Drive folder ใบยืมแพล้น (all new style, 2026-12-21)
DRIVE_LOAN_NAMES = [
    "ใบยืมแพล้น [ทต.ศรีวิไล] สาย_ซอยชุมพร 9 บ้านศรีวิไลชุมพร ม.2 69109245772 (เดชา ให้ RMN ยืมแพล้น).pdf",
    "ใบยืมแพล้น [ทล.หนองบัวลำภู] สาย_ทล.210 นาคำไฮ-วังสำราญ 69119122495 (RMN ให้ รักษ์ไมตรี ยืมแพล้น).pdf",
    "ใบยืมแพล้น [อบต.หนองแสง] สาย_บ้านโนนท่อน ม.11 (ไปบ้านโพธิ์) 69119028747 (รักดี ให้ RMN ยืมแพล้น).pdf",
    "ใบยืมแพล้น [ทล.มหาสารคาม] สาย_ทล.208 หนองสระพัง-มหาสารคาม 69119045480 (รักดี ให้ RMN ยืมแพล้น).pdf",
    "ใบยืมแพล้น [ทช.สกลนคร] สาย_สน.4037 แยก ทล.2096-บ้านหว้าน ตอนที่ 2 69109366843 (ตักสิลา ให้ RMN ยืมแพล้น).pdf",
    "ใบยืมแพล้น [ทช.หนองคาย] สาย_นค.5058 แยก นค.3009-บ้านโพนสว่าง 69119215313 (มนตรี ให้ รักษ์ไมตรี ยืมแพล้น).pdf",
    "ใบยืมแพล้น [ทช.อุดรธานี] สาย_อด.1093 แยก ทล.2-บ้านทมนางาม 69109356530 (เอส.เอ็ม.ซี. ให้ RMN ยืมแพล้น).pdf",
]

SEQ88_CARD = {"id": "69119028747", "agency": "องค์การบริหารส่วนตำบลหนองแสง", "entity": "ห้างหุ้นส่วน RMN", "plant": "สารคาม (รักดี · ยืม)",
              "qual": "ชั้น 6 ก่อสร้างทาง (กรมบัญชีกลาง) / ผลงานประเภทเดียวกัน ≥ 3,241,000"}
SEQ88_MAP = "แผนที่ [อบต.หนองแสง] สาย_บ้านโนนท่อน ม.11 (ไปบ้านโพธิ์) 69119028747.pdf"
SEQ88_LOAN = "ใบยืมแพล้น [อบต.หนองแสง] สาย_บ้านโนนท่อน ม.11 (ไปบ้านโพธิ์) 69119028747 (รักดี ให้ RMN ยืมแพล้น).pdf"
SEQ88_BASE = ["ใบทะเบียนผู้ประกอบการงานก่อสร้าง_เลขที่R01469020002.pdf",
              "หนังสือรับรองผลงาน [ เสริมผิว Asphalt ] - ทล.หนองบัวลำภู_นภ.22-2568_ทล.210.pdf",
              "[ RMN ENTERPRISE ] - หนังสือรับรองห้างหุ้นส่วน (DBD) @11-11-69.pdf"]


class FileNames(unittest.TestCase):
    def test_loan_name_rebuilds_real_drive_name(self):
        self.assertEqual(R.loan_filename("อบต.หนองแสง", "บ้านโนนท่อน ม.11 (ไปบ้านโพธิ์)", "69119028747", "รักดี", "RMN"), SEQ88_LOAN)

    def test_map_name_rebuilds_real_drive_name(self):
        want = "แผนที่ [อบต.หนองจิก] สาย_มค.ถ.114-01 บ้านเหล่าโพธิ์ - บ้านหนองจิก 69119549526.pdf"
        self.assertEqual(R.map_filename("อบต.หนองจิก", "มค.ถ.114-01 บ้านเหล่าโพธิ์ - บ้านหนองจิก", "69119549526"), want)

    def test_all_real_loan_names_pass(self):
        for n in DRIVE_LOAN_NAMES:
            self.assertEqual(R.check_filename(n), [], n)

    def test_old_names_fail(self):
        for n in ["แผนที่_อบต_หนองแสง.pdf", "ใบยืมแพล้น_อบต_หนองแสง.pdf", "แผนที่_ทล_2_69119202220.pdf"]:
            self.assertTrue(R.check_filename(n), n)

    def test_map_with_lender_suffix_fails(self):
        n = "แผนที่ [อบต.หนองแสง] สาย_บ้านโนนท่อน ม.11 (ไปบ้านโพธิ์) 69119028747 (รักดี ให้ RMN ยืมแพล้น).pdf"
        self.assertTrue(any("ต่อท้าย" in p for p in R.check_filename(n)))

    def test_road_with_km_fails(self):
        n = "แผนที่ [ทล.หนองบัวลำภู] สาย_ทล.2263 ทุ่งตาลเลียน-หนองแวง กม.45+447-48+250 69119122490.pdf"
        self.assertTrue(any("กม." in p for p in R.check_filename(n)))
        with self.assertRaises(ValueError):
            R.map_filename("ทล.หนองบัวลำภู", "ทล.2263 ทุ่งตาลเลียน-หนองแวง กม.45+447-48+250", "69119122490")

    def test_map_without_sai_fails(self):
        n = "แผนที่ [ทล.หนองบัวลำภู] ทล.2038 ห้วยน้ำเงิน-เมืองใหม่ ตอน 2 69119121980.pdf"
        self.assertTrue(R.check_filename(n))

    def test_bad_inputs_refused(self):
        with self.assertRaises(ValueError):
            R.map_filename("อบต.x", "สาย", "6911902874")  # 10 digits
        with self.assertRaises(ValueError):
            R.loan_filename("อบต.x", "สาย", "69119028747", "RMN", "RMN")  # lender == borrower
        with self.assertRaises(ValueError):
            R.map_filename("อบต.x", "ก" * 200, "69119028747")  # > 255 bytes

    def test_wrong_project_number_in_name(self):
        self.assertTrue(any("ไม่ใช่" in p for p in R.check_filename(SEQ88_MAP, "69119549526")))


class AgencyShort(unittest.TestCase):
    CASES = {
        "องค์การบริหารส่วนตำบลหนองแสง": "อบต.หนองแสง",
        "เทศบาลตำบลศรีวิไล": "ทต.ศรีวิไล",
        "เทศบาลเมืองชุมแพ": "ทม.ชุมแพ",
        "เทศบาลนครสกลนคร": "ทน.สกลนคร",
        "องค์การบริหารส่วนจังหวัดขอนแก่น": "อบจ.ขอนแก่น",
        "แขวงทางหลวงหนองบัวลำภู": "ทล.หนองบัวลำภู",
        "แขวงทางหลวงขอนแก่นที่ ๑": "ทล.ขอนแก่น-1",
        "แขวงทางหลวงขอนแก่นที่ ๒ (ชุมแพ)": "ทล.ขอนแก่น-2 ชุมแพ",
        "แขวงทางหลวงสกลนครที่ 2 (สว่างแดนดิน)": "ทล.สกลนคร-2 สว่างแดนดิน",
        "แขวงทางหลวงสกลนครที่ ๒ (สว่างแดนดิน)": "ทล.สกลนคร-2 สว่างแดนดิน",
        "แขวงทางหลวงชนบทมหาสารคาม": "ทช.มหาสารคาม",
        "แขวงทางหลวงชนบทสกลนคร": "ทช.สกลนคร",
        "สำนักงานทางหลวงชนบทที่ 6 (ขอนแก่น)": "สทช.6 ขอนแก่น",
        "กรมทางหลวงชนบท": "ทช.",
    }

    def test_table(self):
        for full, short in self.CASES.items():
            self.assertEqual(R.agency_short(full), (short, True), full)

    def test_matches_real_drive_labels(self):
        # labels already used in real Drive names (loan-letter folder, 2026-12-21)
        for full, label in [("แขวงทางหลวงขอนแก่นที่ ๑", "ทล.ขอนแก่น-1"), ("แขวงทางหลวงอุดรธานีที่ ๒ (หนองหาน)", "ทล.อุดรธานี-2 หนองหาน"),
                            ("แขวงทางหลวงเลยที่ ๑", "ทล.เลย-1"), ("เทศบาลตำบลศรีวิไล", "ทต.ศรีวิไล")]:
            self.assertEqual(R.agency_short(full)[0], label)

    def test_every_recent_seed_agency_gets_a_short_label(self):
        unknown = sorted({R.agency_short(r["agency"])[0] for r in SEED
                          if r.get("fiscalYear") in (2569, 2570) and not R.agency_short(r["agency"])[1]})
        # allowed leftovers: already-short or one-off agencies kept as written
        self.assertTrue(set(unknown) <= {"อบต.โพธิ์ชัย", "ศูนย์สร้างทางขอนแก่น", "โยธาจังหวัดมหาสารคาม",
                                          "โรงพยาบาลสุวรรณคูหา"}, unknown)

    def test_full_name_refused_in_file_name(self):
        with self.assertRaises(ValueError):
            R.map_filename("องค์การบริหารส่วนตำบลหนองแสง", "บ้านโนนท่อน ม.11", "69119028747")
        n = "แผนที่ [องค์การบริหารส่วนตำบลหนองแสง] สาย_บ้านโนนท่อน ม.11 69119028747.pdf"
        self.assertTrue(any("แบบย่อ" in p for p in R.check_filename(n)))

    def test_seq88_name_from_seed_row(self):
        r = FY70[88]
        self.assertEqual(R.map_filename(R.agency_short(r["agency"])[0], "บ้านโนนท่อน ม.11 (ไปบ้านโพธิ์)", r["id"]), SEQ88_MAP)


class Envelope(unittest.TestCase):
    def test_full_envelope_passes(self):
        r = R.check_envelope(SEQ88_CARD, SEQ88_BASE + [SEQ88_MAP, SEQ88_LOAN])
        self.assertEqual(r["fail"], [])

    def test_case_C_map_only_loan_missing(self):
        # bid-card checker passes this today (audit A1); the rules must not
        r = R.check_envelope(SEQ88_CARD, SEQ88_BASE + [SEQ88_MAP])
        self.assertIn("ขาด: ใบยืมแพล้นของงานนี้", r["fail"])

    def test_map_with_lender_suffix_is_not_a_loan_letter(self):
        bad_map = SEQ88_MAP[:-4] + " (รักดี ให้ RMN ยืมแพล้น).pdf"
        r = R.check_envelope(SEQ88_CARD, SEQ88_BASE + [bad_map])
        self.assertIn("ขาด: ใบยืมแพล้นของงานนี้", r["fail"])

    def test_case_F_registration_type_with_thi(self):
        card = {"id": "69119182039", "agency": "แขวงทางหลวงเลยที่ ๑", "entity": "ห้างหุ้นส่วน RMN", "plant": "ศรีบุญเรือง (RMN)",
                "qual": "ทล. / งานบำรุงทาง ประเภทที่ 4"}
        m = "แผนที่ [ทล.เลย-1] สาย_ทล.2400 หนองหิน-เอราวัณ 69119182039.pdf"
        r = R.check_envelope(card, [m])
        self.assertIn("ขาด: ใบทะเบียนประเภท 4", r["fail"])
        r2 = R.check_envelope(card, [m, "ใบทะเบียน ทล. ประเภท 4.pdf"])
        self.assertNotIn("ขาด: ใบทะเบียนประเภท 4", r2["fail"])

    def test_financial_statement_required_by_qual(self):
        card = {"id": "69119549526", "agency": "องค์การบริหารส่วนตำบลหนองจิก", "entity": "หจก.รักดี การโยธา", "plant": "สารคาม (รักดี)",
                "qual": "ผลงานประเภทเดียวกัน ≥ 1,525,000 สัญญาเดียว / มูลค่าสุทธิกิจการเป็นบวก"}
        m = "แผนที่ [อบต.หนองจิก] สาย_มค.ถ.114-01 บ้านเหล่าโพธิ์ - บ้านหนองจิก 69119549526.pdf"
        r = R.check_envelope(card, [m])
        self.assertIn("ขาด: งบการเงิน (มูลค่าสุทธิเป็นบวก)", r["fail"])
        self.assertNotIn("ขาด: ใบยืมแพล้นของงานนี้", r["fail"])  # รักดี on its own plant
        r2 = R.check_envelope(card, [m, "0993000000000_juristic_financial.pdf"])
        self.assertEqual(r2["fail"], [])

    def test_map_of_another_job_fails(self):
        other = "แผนที่ [อบต.หนองจิก] สาย_มค.ถ.114-01 บ้านเหล่าโพธิ์ - บ้านหนองจิก 69119549526.pdf"
        r = R.check_envelope(SEQ88_CARD, SEQ88_BASE + [other, SEQ88_LOAN])
        self.assertIn("ขาด: แผนที่แสดงเส้นทางขนส่งของงานนี้", r["fail"])
        self.assertTrue(any("69119549526" in f for f in r["fail"]))

    def test_card_without_plant_refused(self):
        with self.assertRaises(ValueError):
            R.required_docs({"id": "69119028747", "entity": "ห้างหุ้นส่วน RMN", "plant": None, "qual": ""})


class Plants(unittest.TestCase):
    def test_owner_and_loan(self):
        self.assertTrue(R.loan_letter_required("ห้างหุ้นส่วน RMN", "สารคาม (รักดี · ยืม)"))
        self.assertFalse(R.loan_letter_required("หจก.รักดี การโยธา", "สารคาม (รักดี)"))
        self.assertTrue(R.loan_letter_required("กิจการร่วมค้า รักษ์ไมตรี การโยธา", "ศรีบุญเรือง (RMN · ยืม)"))
        self.assertTrue(R.loan_letter_required("ห้างหุ้นส่วน RMN", "มนตรีวัฒนา (สกลนคร)"))  # third party, not ตักสิลา
        self.assertEqual(R.lender_short("มนตรีวัฒนา (สกลนคร)"), "มนตรี")

    def test_map_header_is_plant_owner(self):
        self.assertEqual(R.map_header_owner("สารคาม (รักดี · ยืม)"), R.entity("RAKDEE")["legal_name"])
        with self.assertRaises(ValueError):
            R.map_header_owner("มนตรีวัฒนา (สกลนคร)")

    def test_every_fy2570_entity_is_known(self):
        # partner-company bids (e.g. SEQ40 มนตรีวัฒนา) are listed in legacy_entities and not checked
        for seq, r in FY70.items():
            if r.get("entity") in R.RULES["legacy_entities"]:
                continue
            self.assertIsNotNone(R.normalize_entity(r.get("entity")), "SEQ%s %r" % (seq, r.get("entity")))


class Price(unittest.TestCase):
    def test_seq68_real_bid_warns(self):
        r = FY70[68]
        self.assertEqual(R.price_check(r["id"], r["bid"], r["budget"], r["midPrice"], r["id"])["level"], "warn")

    def test_above_both_stops(self):
        r = FY70[68]
        self.assertEqual(R.price_check(r["id"], 9710000, r["budget"], r["midPrice"], r["id"])["level"], "stop")

    def test_price_without_or_with_other_project_id_stops(self):
        a, b = FY70[67], FY70[68]
        self.assertEqual(R.price_check(a["id"], a["bid"], a["budget"], a["midPrice"], None)["level"], "stop")
        self.assertEqual(R.price_check(a["id"], b["bid"], a["budget"], a["midPrice"], b["id"])["level"], "stop")

    def test_seq89_90_ok(self):
        for s in (89, 90):
            r = FY70[s]
            self.assertEqual(R.price_check(r["id"], r["bid"], r["budget"], r["midPrice"], r["id"])["level"], "ok", s)

    def test_no_seed_row_above_ceiling(self):
        for seq, r in FY70.items():
            if r.get("bid") and r.get("budget"):
                lv = R.price_check(r["id"], r["bid"], r["budget"], r.get("midPrice"), r["id"])["level"]
                self.assertNotEqual(lv, "stop", "SEQ%s" % seq)

    def test_bond(self):
        self.assertEqual(R.bond_amount(9700000), 485000)
        self.assertEqual(R.bond_amount(4076500), 0)
        self.assertEqual(R.bond_amount(5000000), 0)


class CompanyDocs(unittest.TestCase):
    RMN_DBD = ["รับรองห้างDBD @12-12-68 RMN.pdf", "หนังสือรับรองห้าง RMN_APAX 21_04_69.pdf",
               "00-1_หนังสือรับรองห้าง_10-07-69.pdf", "[ RMN ENTERPRISE ] - หนังสือรับรองห้างหุ้นส่วน (DBD) @11-11-69.pdf"]
    RAKDEE_DBD = ["[ RAKDEE } หนังสือรับรองห้าง DBD #17-6-2569.pdf", "[ RAKDEE } หนังสือรับรองห้าง DBD #06-08-2569.pdf",
                  "[ RAKDEE ] หนังสือรับรองห้าง DBD #11-11-2569.pdf"]

    def test_latest_dbd(self):
        self.assertEqual(R.latest_doc(self.RMN_DBD)["latest"], self.RMN_DBD[3])
        self.assertEqual(R.latest_doc(self.RAKDEE_DBD)["latest"], self.RAKDEE_DBD[2])

    def test_old_dbd_refused(self):
        self.assertTrue(R.check_doc_is_latest(self.RMN_DBD[0], self.RMN_DBD))
        self.assertEqual(R.check_doc_is_latest(self.RMN_DBD[3], self.RMN_DBD), [])

    def test_undated_rong4_flagged(self):
        # current รง.4 files carry no date in the name -> cannot be auto-checked (open item for Phase 8 rename)
        n = "[ RAKDEE CIVIL ] - ใบอนุญาติประกอบกิจการโรงงาน - PLANT_มหาสารคาม.pdf"
        self.assertTrue(R.check_doc_is_latest(n, [n, "รง.4 สารคาม 68.pdf"]))


class Dates(unittest.TestCase):
    def test_letter_date(self):
        self.assertTrue(R.check_letter_date("2026-12-21"))
        self.assertTrue(R.check_letter_date("21 ธันวาคม 2026"))
        self.assertEqual(R.check_letter_date("21 ธันวาคม 2569"), [])
        self.assertEqual(R.check_letter_date("๒๑ ธันวาคม ๒๕๖๙"), [])


class ReviewerR1(unittest.TestCase):
    """Cases from REVIEWER round 1 (checks/ebid-rules-v1-20261221/result-r1.md, mine/break_r1.py)."""

    def test_km_written_any_way_is_refused(self):
        for road in ["บ้านA-บ้านB กม.ที่ 2+500", "บ้านA-บ้านB ก.ม. 2+500", "บ้านA-บ้านB km 2+500",
                     "บ้านA-บ้านB KM.2+500", "บ้านA-บ้านB กม 2+500", "บ้านA (กม.ที่ 33.90)", "บ้านA กิโลเมตรที่ 5",
                     "บ้านA K.M. 2", "บ้านA กม.+2", "บ้านA ระยะ ๒ กม.", "บ้านA กม .2", "บ้านA กิโล 2"]:
            n = "แผนที่ [อบต.หนองแสง] สาย_%s 69119028747.pdf" % road
            self.assertTrue(any("กม." in p for p in R.check_filename(n)), road)
            with self.assertRaises(ValueError):
                R.map_filename("อบต.หนองแสง", road, "69119028747")
        # words that only start with กม are fine
        self.assertEqual(R.check_filename("แผนที่ [อบต.หนองแสง] สาย_บ้านกมลา 69119028747.pdf"), [])

    def test_price_both_missing_stops(self):
        self.assertEqual(R.price_check("69119028747", 99999999, None, None, "69119028747")["level"], "stop")

    def test_price_equal_is_not_over(self):
        P = "69119028747"
        self.assertEqual(R.price_check(P, 4900000, 5000000, 4900000, P)["level"], "ok")    # = midPrice
        self.assertEqual(R.price_check(P, 5000000, 5000000, 4900000, P)["level"], "warn")  # = max, > mid
        self.assertEqual(R.price_check(P, 5000001, 5000000, 4900000, P)["level"], "stop")
        self.assertEqual(R.price_check(P, 5000000, 5000000, None, P)["level"], "warn")     # = budget, no mid

    def test_price_as_text(self):
        P = "69119028747"
        self.assertEqual(R.price_check(P, "5,300,000", 5000000, 5200000, P)["level"], "stop")
        self.assertEqual(R.price_check(P, "abc", 5000000, 5200000, P)["level"], "stop")

    def test_duplicate_project_number_other_agency_fails(self):
        card = {"id": "69049338399", "agency": "องค์การบริหารส่วนตำบลดอนงัว", "entity": "หจก.รักดี การโยธา",
                "plant": "สารคาม (รักดี)", "qual": ""}
        r = R.check_envelope(card, ["แผนที่ [ทต.นาคำไฮ] สาย_ถนนของงานอื่น 69049338399.pdf"])
        self.assertTrue(any("ไม่ใช่ของงานนี้" in f for f in r["fail"]), r)
        r2 = R.check_envelope(card, ["แผนที่ [อบต.ดอนงัว] สาย_ถนนของงานนี้ 69049338399.pdf"])
        self.assertEqual(r2["fail"], [])

    def test_card_without_agency_fails(self):
        card = dict(SEQ88_CARD); del card["agency"]
        r = R.check_envelope(card, SEQ88_BASE + [SEQ88_MAP, SEQ88_LOAN])
        self.assertTrue(any("ไม่มีชื่อหน่วยงาน" in f for f in r["fail"]))

    def test_wrong_lender_or_borrower_fails(self):
        bad_lender = SEQ88_LOAN.replace("(รักดี ให้ RMN", "(มนตรี ให้ RMN")
        r = R.check_envelope(SEQ88_CARD, SEQ88_BASE + [SEQ88_MAP, bad_lender])
        self.assertTrue(any("ผู้ให้ยืม มนตรี" in f for f in r["fail"]), r)
        bad_borrower = SEQ88_LOAN.replace("ให้ RMN ยืม", "ให้ ตักสิลา ยืม")
        r2 = R.check_envelope(SEQ88_CARD, SEQ88_BASE + [SEQ88_MAP, bad_borrower])
        self.assertTrue(any("ผู้ยืม ตักสิลา" in f for f in r2["fail"]), r2)

    def test_jv_borrower(self):
        card = {"id": "69119122495", "agency": "แขวงทางหลวงหนองบัวลำภู", "entity": "กิจการร่วมค้า รักษ์ไมตรี การโยธา",
                "plant": "ศรีบุญเรือง (RMN · ยืม)", "qual": ""}
        names = ["แผนที่ [ทล.หนองบัวลำภู] สาย_ทล.210 นาคำไฮ-วังสำราญ 69119122495.pdf", DRIVE_LOAN_NAMES[1]]
        self.assertEqual(R.check_envelope(card, names)["fail"], [])

    def test_thai_digit_registration_type(self):
        c4 = {"id": "69119182039", "agency": "แขวงทางหลวงเลยที่ ๑", "entity": "ห้างหุ้นส่วน RMN",
              "plant": "ศรีบุญเรือง (RMN)", "qual": "ประเภทที่๔"}
        m = "แผนที่ [ทล.เลย-1] สาย_ทล.2400 หนองหิน-เอราวัณ 69119182039.pdf"
        self.assertIn("ขาด: ใบทะเบียนประเภท 4", R.check_envelope(c4, [m])["fail"])
        self.assertIn("ขาด: ใบทะเบียนประเภท 4", R.check_envelope(c4, [m, "ใบทะเบียน ประเภท ๑๔.pdf"])["fail"])
        # a type-4 file written with Thai digits IS the right document
        self.assertNotIn("ขาด: ใบทะเบียนประเภท 4", R.check_envelope(c4, [m, "ใบทะเบียน ทล. ประเภทที่ ๔.pdf"])["fail"])

    def test_old_khthch_label_refused(self):
        n = "แผนที่ [ขทช.มหาสารคาม] สาย_มค.2005 แยก ทล.23-บ้านลาด 69109327164.pdf"
        self.assertTrue(any("แบบเก่า" in p for p in R.check_filename(n)))
        with self.assertRaises(ValueError):
            R.map_filename("ขทช.มหาสารคาม", "มค.2005", "69109327164")

    def test_spaces_and_hidden_lender(self):
        self.assertTrue(R.check_filename("แผนที่ [ องค์การบริหารส่วนตำบลหนองแสง] สาย_บ้านโนนท่อน 69119028747.pdf"))
        with self.assertRaises(ValueError):
            R.map_filename(" องค์การบริหารส่วนตำบลหนองแสง", "บ้านโนนท่อน", "69119028747")
        self.assertTrue(R.check_filename("แผนที่ [อบต.หนองแสง] สาย_บ้านโนนท่อน (แพล้นรักดี) 69119028747.pdf"))

    def test_open_items_list_agencies_outside_table(self):
        oi = " ".join(R.RULES["file_names"]["open_items"])
        for a in ["ศูนย์สร้างทางขอนแก่น", "โยธาจังหวัดมหาสารคาม", "โรงพยาบาลสุวรรณคูหา", "อบต.โพธิ์ชัย"]:
            self.assertIn(a, oi)


class ReviewerR2(unittest.TestCase):
    """Cases from REVIEWER round 2 (result-r2.md, mine/break_r2.py) and my own follow-up breaks."""
    P = "69119028747"

    def test_bad_numbers_stop(self):
        P = self.P
        for bid, budget, mid in [("nan", 5e6, 4.9e6), (float("nan"), 5e6, 4.9e6), (9e9, "nan", 4.9e6), (9e9, "inf", None),
                                 (1, 5e6, float("-inf")), (True, 5e6, 4.9e6), (1e6, True, None), (5e6, -1, None),
                                 (-5, 5e6, 4.9e6), (0, 5e6, 4.9e6), ("", 5e6, 4.9e6), ("1e6", 5e6, 4.9e6),
                                 ("5.300.000", 5e6, 5.2e6), ("5,300,000 บาท", 5e6, 5.2e6), ([1], 5e6, 4.9e6), (1e6, " ", "")]:
            r = R.price_check(P, bid, budget, mid, P)
            self.assertEqual(r["level"], "stop", (bid, budget, mid))
            self.assertTrue(r["reasons"])

    def test_good_text_numbers(self):
        P = self.P
        self.assertEqual(R.price_check(P, "4,000,000.50", "5,000,000", "4,900,000", P)["level"], "ok")
        self.assertEqual(R.price_check(P, "๔,๐๐๐,๐๐๐", "๕,๐๐๐,๐๐๐", "๔,๙๐๐,๐๐๐", P)["level"], "ok")
        self.assertEqual(R.price_check(P, 1e6, 5e6, 4.9e6, " %s " % P)["level"], "ok")
        self.assertEqual(R.price_check(int(P), 1e6, 5e6, 4.9e6, "๖๙๑๑๙๐๒๘๗๔๗")["level"], "ok")

    def test_registration_must_be_a_registration_document(self):
        c4 = {"id": "69119182039", "agency": "แขวงทางหลวงเลยที่ ๑", "entity": "ห้างหุ้นส่วน RMN",
              "plant": "ศรีบุญเรือง (RMN)", "qual": "ประเภทที่ 4"}
        m = "แผนที่ [ทล.เลย-1] สาย_ทล.2400 หนองหิน-เอราวัณ 69119182039.pdf"
        missing = "ขาด: ใบทะเบียนประเภท 4"
        for not_reg in ["หนังสือรับรองผลงาน งานประเภท 4 ทล.pdf", "หนังสือรับรองผลงาน [ เสริมผิว ] ทะเบียน ประเภท 4.pdf",
                        "สัญญาจ้าง ประเภท 4.pdf", "บัญชีรายชื่อ ประเภท 4.pdf"]:
            self.assertIn(missing, R.check_envelope(c4, [m, not_reg])["fail"], not_reg)
        for reg in ["(กรมทางหลวง) - ประกาศประเภท 4 - เสริมผิว Hot Mixed Asphalt RMN.pdf",          # real Drive name
                    "(กรมทางหลวง) - งานบำรุงประเภทที่ 4 งานเสริมผิวทางแบบ Hot Mixed Asphalt [ RMN ENTERPRISE ].pdf",  # real Drive name
                    "ใบทะเบียน ทล. ประเภทที่ ๔.pdf"]:
            self.assertNotIn(missing, R.check_envelope(c4, [m, reg])["fail"], reg)

    def test_price_defaults_flagged_for_marx(self):
        oi = " ".join(R.RULES["file_names"]["open_items"])
        self.assertIn("equal to a limit", oi)
        self.assertIn("no budget and no midPrice", oi)
        self.assertNotIn("45+447-48+250", oi)  # decided by Marx 11:08, now a rule
        c = R.RULES["price"]["ceiling"]
        self.assertIn("awaiting Marx", c["equal_is_not_over_source"])
        self.assertIn("awaiting Marx", c["both_missing_source"])
        self.assertNotIn("REVIEWER", json.dumps(c, ensure_ascii=False))

    def test_bad_cards_and_names_fail_loudly(self):
        m = "แผนที่ [ทล.เลย-1] สาย_ทล.2400 หนองหิน-เอราวัณ 69119182039.pdf"
        base = {"id": "69119182039", "agency": "แขวงทางหลวงเลยที่ ๑", "entity": "ห้างหุ้นส่วน RMN", "plant": "ศรีบุญเรือง (RMN)", "qual": ""}
        self.assertTrue(R.check_envelope(dict(base, id=""), [m])["fail"])
        self.assertEqual(R.check_envelope(dict(base, id=" 69119182039 ", qual=None), [m])["fail"], [])
        r = R.check_envelope(dict(base, entity=""), [m])
        self.assertTrue(any("บัตรไม่ครบ" in f for f in r["fail"]), r)
        self.assertTrue(any("ว่าง" in f for f in R.check_envelope(base, [m, None])["fail"]))
        self.assertTrue(R.check_filename("แผนที่ [ทล.เลย-1] สาย_ทล.2400\u00a069119182039.pdf"))
        with self.assertRaises(ValueError):
            R.map_filename("ทล.เลย-1", "ทล.2400\tx", "69119182039")
        self.assertTrue(R.map_filename("ทล.เลย-1", "ทล.2400", 69119182039).endswith("69119182039.pdf"))

    def test_impossible_dates_ignored(self):
        self.assertIsNone(R.parse_doc_date("DBD @31-02-69.pdf"))
        self.assertEqual(R.parse_doc_date("DBD @29-02-67.pdf"), (2567, 2, 29))  # 2024 is a leap year


class Chainage(unittest.TestCase):
    """Marx 2026-12-21 11:08 ตัดเลขระยะด้วย."""

    def test_chainage_refused(self):
        for road in ["ทล.2263 ทุ่งตาลเลียน-หนองแวง 45+447-48+250", "บ้านA 2+500", "บ้านA ๔๕+๔๔๗", "ทล.2038 ตอน 2 25 + 683"]:
            n = "แผนที่ [ทล.หนองบัวลำภู] สาย_%s 69119122490.pdf" % road
            self.assertTrue(any("เลขระยะ" in p for p in R.check_filename(n)), road)
            with self.assertRaises(ValueError):
                R.map_filename("ทล.หนองบัวลำภู", road, "69119122490")

    def test_other_numbers_kept(self):
        for road in ["บ้านโนนท่อน ม.11 (ไปบ้านโพธิ์)", "ซอยชุมพร 9 บ้านศรีวิไลชุมพร ม.2", "ทล.2038 ห้วยน้ำเงิน-เมืองใหม่",
                     "มค.ถ 99-001 แยก ทล.202 บ้านหนองลุมพุก - บ้านสาวเอ้", "สน.4037 แยก ทล.2096-บ้านหว้าน ตอนที่ 2", "บ้านA หมู่ที่ 11", "ทล.2038 กมลาไสย-บ้านกมลา"]:
            self.assertEqual(R.check_filename("แผนที่ [อบต.หนองแสง] สาย_%s 69119028747.pdf" % road), [], road)
            R.map_filename("อบต.หนองแสง", road, "69119028747")
        for n in DRIVE_LOAN_NAMES:
            self.assertEqual(R.check_filename(n), [], n)


if __name__ == "__main__":
    unittest.main()
