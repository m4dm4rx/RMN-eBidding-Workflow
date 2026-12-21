"""Tests for strict_rules (กลุ่ม ก, stop) and agency_dependent_rules (กลุ่ม ข, warn) — rules 1.1.0-draft.

Run: python3 -m unittest discover -s tests -p 'test_*.py'

Fixtures are real envelopes. File names come from the e-GP "บัญชีเอกสารส่วนที่ ๑ และส่วนที่ ๒"
(Drive: Workflow Logs/เอกสารบันทึกจากการเสนอราคา/รายละเอียดการอัพโหลดเอกสารยื่น E-bidding, read 2026-12-21).
The PDF text drops Thai vowel marks, so the vowels in these names were put back by hand.
Card fields (agency, entity, plant, budget, plantDist, date) come from seed_bids.js. Fields the seed does
not have yet (docFee, bond…, expiry, torMax…) are set per test and say where the value comes from.
Results (lost / won, category D/Q/T) are from lab/doc-rejection-study-20261221/result.md.
"""
import copy
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "rules"))
sys.path.insert(0, os.path.join(ROOT, "tests"))
import ebid_rules as R  # noqa: E402
from test_ebid_rules import SEED, FY70, SEQ88_CARD, SEQ88_MAP, SEQ88_LOAN, SEQ88_BASE  # noqa: E402

BY_ID = {}
for _r in SEED:
    BY_ID.setdefault(_r["id"], _r)


def card(pid, **extra):
    c = copy.deepcopy(BY_ID[pid])
    c.update(extra)
    return c


# ---- real envelopes (lost) --------------------------------------------------
# 69109187661 อบต.โนนราษี, RMN role (juristic 0443561001307), lost D+Q, 13 Nov 2569
NONRASI = [
    "0443561001307_juristic_information.pdf", "0443561001307OBJMGR20260819144451.pdf",
    "[ RAKDEE ] บัญชีรายชื่อหุ้นส่วนผู้จัดการ.pdf", "0443561001307_juristic_financial.pdf",
    "ใบทะเบียนพาณิชย์ RMN.pdf", "ใบทะเบียนภาษีมูลค่าเพิ่ม ภพ.20 RMN.pdf",
    "หนังสือรับรองผลงานก่อสร้าง RMN.pdf", "เอกสารโรงงานแอสฟัลท์ติก_มหาสารคาม.pdf",
    "EGP ขึ้นทะเบียนผู้ค้ากับภาครัฐ RMN.pdf", "[ RAKDEE ] หนังสือรับรองห้าง DBD #08-09-2569.pdf",
    "แผนที่_อบต_โนนราษี.pdf",
]
# 69079499517 ทต.โนนสัง, รักดี, lost D+Q, 11 Sep 2569 ('อบต.หนองภัยศูนย์.pdf' sat in the ร.ง.4 slot)
NONSANG = [
    "0443567000931_juristic_information.pdf", "0443567000931OBJMGR20260804144436.pdf",
    "[ RAKDEE ] บัญชีรายชื่อหุ้นส่วนผู้จัดการ.pdf", "0443567000931_juristic_financial.pdf",
    "[ RAKDEE ] ใบทะเบียนพาณิชย์.pdf", "[ RAKDEE ] ใบทะเบียนภาษีมูลค่าเพิ่ม ภพ.20.pdf",
    "อบต.หนองภัยศูนย์.pdf", "[ RAKDEE ] หนังสือรับรองผลงานก่อสร้าง [ งานเสริมผิว ].pdf",
    "SME_0443567000931.pdf", "[ RAKDEE ] แบบแสดงการลงทะเบียนในระบบ e-GP.pdf",
    "[ RAKDEE } หนังสือรับรองห้าง DBD #06-08-2569.pdf", "แผนที่_อบต_หนองภัยศูนย์.pdf",
]
# 69079031596 อบต.กุดธาตุ, รักดี, lost D+Q, 16 Jul 2569
KUDTHAT = [
    "0443567000931_juristic_information.pdf", "0443567000931OBJMGR20260702094328.pdf",
    "[ RAKDEE ] รายการหุ้นส่วนผู้จัดการ.pdf", "0443567000931_juristic_financial.pdf",
    "[ RAKDEE ] หนังสือรับรองผลงานก่อสร้าง [ งานเสริมผิว ].pdf", "SME_0443567000931.pdf",
    "[ RAKDEE ] แบบแสดงการลงทะเบียนในระบบ e-GP.pdf", "[ RAKDEE } หนังสือรับรองห้าง DBD #17-6-2569.pdf",
    "ทต.กุดธาตุสี่แยก.pdf", "แผนที่_อบต_กุดธาตุ_สี่แยกพ่อหนูลวน.pdf",
]
# 69029257026 อบต.ราษฎร์เจริญ, RMN, lost, 27 Apr 2569 (work slot = contract only)
RATCHAROEN = [
    "0443561001307_juristic_information.pdf", "0443561001307OBJMGR20260123092706.pdf",
    "DBD หนังสือรับรองห้าง @02-03-69 [ RMN ].pdf", "รายชื่อหุ้นส่วนผู้จัดการ [ RMN ].pdf",
    "ผู้มีอำนาจควบคุม RMN.pdf", "0443561001307_juristic_financial.pdf",
    "สัญญา แขวงทางหลวงหนองบัวฯ ตอน นิคมเชียงพิณ.pdf", "SME_0443561001307.pdf",
    "เอกสารโรงงานแอสฟัลท์ติก_มหาสารคาม.pdf", "EGP ขึ้นทะเบียนผู้ค้ากับภาครัฐ RMN.pdf",
    "แผนที่แพลนRMN ถึงหน้างาน องค์การบริหารส่วนตำบลราษฎร์เจริญ มค.ถ.89-042 บ้านทิพย์ปาจก.pdf",
]
# 69049233820 อบต.หนองน้ำใส, RMN, lost, 26 May 2569 (plant document, no consent letter)
NONGNAMSAI = [
    "0443561001307_juristic_information.pdf", "DBD หนังสือรับรองห้าง @02-03-69 [ RMN ].pdf",
    "รายชื่อหุ้นส่วนผู้จัดการ [ RMN ].pdf", "ผู้มีอำนาจควบคุม RMN.pdf", "0443561001307_juristic_financial.pdf",
    "หนังสือรับรองผลงานก่อสร้าง RMN.pdf", "SME_0443561001307.pdf",
    "เอกสารโรงงานแอสฟัลท์ติก_มหาสารคาม.pdf", "EGP ขึ้นทะเบียนผู้ค้ากับภาครัฐ RMN.pdf",
    "แผนที่_อบต_หนองน้ำใส.pdf",
]
# 69109366843 ทช.สกลนคร (lost, lowest) and 69109367553 (lost, lowest), RMN, 26 Nov 2569
SAKON_43 = [
    "0443561001307_juristic_information.pdf", "[ RMN ENTERPRISE ] - บัญชีรายชื่อหุ้นส่วนผู้จัดการ.pdf",
    "0443561001307_juristic_financial.pdf", "ใบแจ้งชำระเงินค่าซื้อเอกสาร_ทช.สกลนคร_69109366843.pdf",
    "EGP ขึ้นทะเบียนผู้ค้ากับภาครัฐ RMN.pdf", "[ RMN ENTERPRISE ] - หนังสือรับรองห้างหุ้นส่วน (DBD) @18-09-69.pdf",
    "สัญญาจ้าง - [ Pavement-IP_Recycling ] - ทช.หนองบัวลำภู นภ.5042.pdf",
    "หนังสือรับรองผลงาน+BOQ - [ Pavement-IP_Recycling ] - ทช.หนองบัวลำภู นภ.5042.pdf",
    "(กรมทางหลวงชนบท) - บัตรประจำตัวผู้มีสิทธิเสนอราคา ประเภทงานบูรณะทางแบบ Pavement In-place Recycling.pdf",
    "(กรมทางหลวงชนบท) - ประกาศประเภทงานบูรณะทางแบบ Pavement In-place Recycling.pdf",
    "แผนที่ระยะทาง 64.800 กม. จากplantสกลนคร ถึง ทช.สน.4037 บ้านหว้าน ตอน 2.pdf",
    "ใบยืมแพล้น_ทช_สน4037_69109366843.pdf",
]
SAKON_53 = [
    "0443561001307_juristic_information.pdf", "[ RMN ENTERPRISE ] - บัญชีรายชื่อหุ้นส่วนผู้จัดการ.pdf",
    "0443561001307_juristic_financial.pdf", "ใบแจ้งชำระเงินค่าซื้อเอกสาร_ทช.สกลนคร_69109367553.pdf",
    "ค่าแบบ ทช สกล 1,000 12001.pdf", "หนังสือรับรองผลงานก่อสร้าง RMN.pdf",
    "หนังสือรับรองผลงาน [ เสริมผิว Asphalt ] - ทช.หนองบัวลำภู_นภ.23-2568_นครเชียงพิณ.pdf",
    "สัญญาจ้าง [ เสริมผิว Asphalt ] - ทช.หนองบัวลำภู_นภ.23-2568_นครเชียงพิณ.pdf",
    "EGP ขึ้นทะเบียนผู้ค้ากับภาครัฐ RMN.pdf",
    "แผนที่ระยะทาง 38.700 กม. จากplantสกลนคร ถึง ทช.สน.2042 บ้านเดื่อศรีคันไชย.pdf",
    "ใบยืมแพล้น_ทช_สน2042_69109367553.pdf",
    "[ RMN ENTERPRISE ] - หนังสือรับรองห้างหุ้นส่วน (DBD) @18-09-69.pdf",
]
# The same envelope with the loan letter under today's name (built like the real Drive name of 69109366843)
SAKON_53_LOAN_NEW = "ใบยืมแพล้น [ทช.สกลนคร] สาย_สน.2042 แยก ทล.22-บ้านเดื่อศรีคันไชย 69109367553 (ตักสิลา ให้ RMN ยืมแพล้น).pdf"
# ---- real envelope (won) ----------------------------------------------------
# 69109146101 ทต.บัวบาน, รักดี, own plant มหาสารคาม, won, 11 Nov 2569. TOR: plant ≤ 110 km.
BUABAN = [
    "0443567000931_juristic_information.pdf", "0443567000931OBJMGR20260804144436.pdf",
    "[ RAKDEE ] บัญชีรายชื่อหุ้นส่วนผู้จัดการ.pdf", "0443567000931_juristic_financial.pdf",
    "[ RAKDEE CIVIL ] - ใบอนุญาตประกอบกิจการโรงงาน - PLANT_มหาสารคาม.pdf", "แผนที่_ทต_บัวบาน.pdf",
    "[ RAKDEE ] หนังสือรับรองผลงานก่อสร้าง [ งานเสริมผิว ].pdf", "SME_0443567000931.pdf",
    "[ RAKDEE ] ใบทะเบียนพาณิชย์.pdf", "[ RAKDEE ] ใบทะเบียนภาษีมูลค่าเพิ่ม ภพ.20.pdf",
    "[ RAKDEE ] แบบแสดงการลงทะเบียนในระบบ e-GP.pdf", "[ RAKDEE ] หนังสือรับรองห้าง DBD #08-09-2569.pdf",
]


class RuleFile(unittest.TestCase):
    def test_ten_strict_eight_agency_rules_with_dates_and_sources(self):
        s, a = R.RULES["strict_rules"], R.RULES["agency_dependent_rules"]
        self.assertEqual([r["id"] for r in s], ["ก%d" % i for i in range(1, 11)])
        self.assertEqual([r["id"] for r in a], ["ข%d" % i for i in range(1, 9)])
        for r in s + a:
            self.assertIn("effective_from", r, r["id"])
            self.assertTrue(r.get("source"), r["id"])
            self.assertTrue(r.get("added_on"), r["id"])
            if r["effective_from"]:
                self.assertIsNotNone(R.be_date(r["effective_from"]), r["id"])
        self.assertTrue(all(r["level"] == "stop" for r in s))
        self.assertTrue(all(r["level"] == "warn" for r in a))
        self.assertEqual(set(r["check"] for r in s), set(R._STRICT_CHECKS))


class StrictRealCases(unittest.TestCase):
    def test_k1_nonrasi_mixed_entities_stop(self):
        r = R.check_rules(card("69109187661"), NONRASI)
        self.assertEqual(R.rule_status(r, "ก1"), "fail")
        self.assertEqual(sum("ก1" in f for f in r["fail"]), 2)  # partner list + DBD of รักดี
        self.assertEqual(r["level"], "stop")

    def test_k1_own_entity_envelopes_pass(self):
        for pid, names in (("69109146101", BUABAN), ("69079499517", NONSANG), ("69109367553", SAKON_53)):
            self.assertEqual(R.rule_status(R.check_rules(card(pid), names), "ก1"), "pass", pid)
        c = dict(SEQ88_CARD, date="2569-12-21")
        self.assertEqual(R.rule_status(R.check_rules(c, SEQ88_BASE + [SEQ88_MAP, SEQ88_LOAN]), "ก1"), "pass")

    def test_k1_taksila_rmn_token_is_not_rmn(self):
        self.assertEqual(R.name_entities("[บจ.ตักสิลา RMN] หนังสือรับรอง DBD.pdf"), {"TAKSILA"})
        c = card("69109366843", entity="บริษัท ตักสิลา อาร์เอ็มเอ็น จำกัด")
        self.assertEqual(R.rule_status(R.check_rules(c, ["[บจ.ตักสิลา RMN] หนังสือรับรอง DBD.pdf"]), "ก1"), "pass")
        self.assertEqual(R.rule_status(R.check_rules(c, ["ใบทะเบียนพาณิชย์ RMN.pdf"]), "ก1"), "fail")

    def test_k1_jv_bidder_only_warns(self):
        c = card("69119122495")  # JV รักษ์ไมตรี, SEQ67 FY2570
        self.assertEqual(R.normalize_entity(c["entity"]), "JV_RAKMAITRI")
        self.assertEqual(R.rule_status(R.check_rules(c, ["ใบทะเบียนพาณิชย์ RMN.pdf"]), "ก1"), "warn")

    def test_k2_nonsang_file_of_other_agency_stop(self):
        r = R.check_rules(card("69079499517"), NONSANG)
        self.assertEqual(R.rule_status(r, "ก2"), "fail")
        self.assertTrue(any("อบต.หนองภัยศูนย์.pdf —" in f for f in r["fail"]))
        self.assertTrue(any("แผนที่_อบต_หนองภัยศูนย์.pdf —" in f for f in r["fail"]))

    def test_k2_kudthat_wrong_type_stop(self):
        r = R.check_rules(card("69079031596"), KUDTHAT)
        self.assertEqual(R.rule_status(r, "ก2"), "fail")
        self.assertTrue(any("ทต.กุดธาตุสี่แยก.pdf" in f for f in r["fail"]))
        self.assertFalse(any("แผนที่_อบต_กุดธาตุ" in f and "ก2" in f for f in r["fail"]))

    def test_k2_own_agency_and_work_certs_pass(self):
        self.assertEqual(R.rule_status(R.check_rules(card("69109146101"), BUABAN), "ก2"), "pass")
        self.assertEqual(R.rule_status(R.check_rules(card("69029257026"), RATCHAROEN), "ก2"), "pass")
        r = R.check_rules(card("69089707846"), [
            "ใบแจ้งชำระเงินค่าซื้อเอกสาร_องค์การบริหารส่วนตำบลหนองภัยศูนย์_69089707846.pdf",
            "หนังสือรับรองผลงาน อบต.นาสิงห์.pdf"])
        self.assertEqual(R.rule_status(r, "ก2"), "pass")

    def test_k2_full_name_of_other_agency_stop(self):
        r = R.check_rules(card("69079499517"), ["ใบแจ้งชำระเงินค่าซื้อเอกสาร_องค์การบริหารส่วนตำบลหนองภัยศูนย์_69089707846.pdf"])
        self.assertEqual(R.rule_status(r, "ก2"), "fail")

    def test_k3_plant_without_consent_letter_stop(self):
        for pid, names in (("69109187661", NONRASI), ("69049233820", NONGNAMSAI)):
            self.assertEqual(R.rule_status(R.check_rules(card(pid), names), "ก3"), "fail", pid)

    def test_k3_seq88_with_loan_letter_pass_and_own_plant_na(self):
        c = dict(SEQ88_CARD, date="2569-12-21")
        self.assertEqual(R.rule_status(R.check_rules(c, SEQ88_BASE + [SEQ88_MAP, SEQ88_LOAN]), "ก3"), "pass")
        self.assertEqual(R.rule_status(R.check_rules(card("69109146101"), BUABAN), "ก3"), "not_applicable")

    def test_k3_old_style_loan_name_does_not_count(self):
        # real 26 Nov envelope used 'ใบยืมแพล้น_ทช_สน2042_…' (before the 9 Dec rename): today it must be renamed
        r = R.check_rules(card("69109367553"), SAKON_53)
        self.assertEqual(R.rule_status(r, "ก3"), "fail")
        r = R.check_rules(card("69109367553"), SAKON_53 + [SAKON_53_LOAN_NEW])
        self.assertEqual(R.rule_status(r, "ก3"), "pass")

    def test_k3_unknown_plant_needs_data(self):
        self.assertEqual(R.rule_status(R.check_rules(card("69029257026"), RATCHAROEN), "ก3"), "need_data")

    FEE = {"docFee": 1000, "feePayer": "ห้างหุ้นส่วน RMN", "feePaidDate": "2569-11-26"}  # slip name says 1,000

    def test_k4_sakon_notice_only_stop_vs_notice_plus_slip_pass(self):
        r43 = R.check_rules(card("69109366843", **self.FEE), SAKON_43)
        self.assertEqual(R.rule_status(r43, "ก4"), "fail")
        self.assertTrue(any("สลิป" in f for f in r43["fail"]))
        r53 = R.check_rules(card("69109367553", **self.FEE), SAKON_53)
        self.assertEqual(R.rule_status(r53, "ก4"), "pass")

    def test_k4_embedded_slip_tick_passes(self):
        c = card("69109366843", feeSlipEmbedded=True, **self.FEE)
        self.assertEqual(R.rule_status(R.check_rules(c, SAKON_43), "ก4"), "pass")

    def test_k4_payer_and_date(self):
        c = card("69109367553", **dict(self.FEE, feePayer="หจก.รักดี การโยธา"))
        self.assertEqual(R.rule_status(R.check_rules(c, SAKON_53), "ก4"), "fail")
        c = card("69109367553", **dict(self.FEE, feePaidDate="2569-11-25"))
        self.assertEqual(R.rule_status(R.check_rules(c, SAKON_53), "ก4"), "fail")
        c = card("69109367553", docFee=1000)
        self.assertEqual(R.rule_status(R.check_rules(c, SAKON_53), "ก4"), "need_data")

    def test_k4_effective_date(self):
        c = card("69109366843", date="2569-07-19", **dict(self.FEE, feePaidDate="2569-07-19"))
        self.assertEqual(R.rule_status(R.check_rules(c, SAKON_43), "ก4"), "not_in_effect")
        c = card("69109366843", date="2569-07-20", **dict(self.FEE, feePaidDate="2569-07-20"))
        self.assertEqual(R.rule_status(R.check_rules(c, SAKON_43), "ก4"), "fail")

    def test_k4_seq90_fee_and_seq88_no_fee(self):
        c90 = dict(FY70[90], docFee=1000, feePayer="หจก.รักดี การโยธา", feePaidDate="2569-12-21")
        r = R.check_rules(c90, ["ใบแจ้งชำระเงินค่าซื้อเอกสาร_อบต.หนองจิก_69119549526.pdf"])
        self.assertEqual(R.rule_status(r, "ก4"), "fail")  # no slip file, no tick
        r = R.check_rules(c90, ["ใบแจ้งชำระเงินค่าซื้อเอกสาร_อบต.หนองจิก_69119549526.pdf", "สลิป KTB 1,000 21-12-69.pdf"])
        self.assertEqual(R.rule_status(r, "ก4"), "pass")
        self.assertEqual(R.rule_status(R.check_rules(dict(FY70[88], docFee=0), []), "ก4"), "not_applicable")

    def test_k5_seq88_bond(self):
        base = dict(FY70[88], bondMethod="e-LG", bondEntity="ห้างหุ้นส่วน RMN")
        self.assertEqual(R.bond_amount(6482000), 324100)  # = note in seed "หลักประกันซอง 324,100"
        self.assertEqual(R.rule_status(R.check_rules(dict(base, bondAmount=324100), []), "ก5"), "pass")
        self.assertEqual(R.rule_status(R.check_rules(dict(base, bondAmount=300000), []), "ก5"), "fail")
        self.assertEqual(R.rule_status(R.check_rules(dict(base, bondAmount=324100, bondEntity="หจก.รักดี การโยธา"), []), "ก5"), "fail")
        self.assertEqual(R.rule_status(R.check_rules(FY70[88], []), "ก5"), "need_data")
        self.assertEqual(R.rule_status(R.check_rules(dict(base, bondMethod="none"), []), "ก5"), "fail")

    def test_k5_jv_cannot_use_elg_and_small_jobs_na(self):
        c = card("69119122495", bondMethod="e-LG", bondAmount=R.bond_amount(card("69119122495")["budget"]),
                 bondEntity="กิจการร่วมค้า รักษ์ไมตรี การโยธา")
        if c["budget"] > 5000000:
            self.assertEqual(R.rule_status(R.check_rules(c, []), "ก5"), "fail")
        self.assertEqual(R.rule_status(R.check_rules(FY70[90], []), "ก5"), "not_applicable")  # 3,050,000

    def test_k5_cash_bond_nonkha(self):
        c = card("69039044120", bondMethod="cash", bondAmount=396150, bondEntity="ห้างหุ้นส่วน RMN")
        self.assertEqual(R.rule_status(R.check_rules(c, []), "ก5"), "pass")  # study: cash bond

    def test_k6_pir_registration_and_expiry(self):
        q = "ขึ้นทะเบียนงาน Pavement In-Place Recycling กับ ทช."
        c = card("69109366843", qual=q, expiry={"registration": "2570-06-30", "pir_card": "2570-06-30"})
        self.assertEqual(R.rule_status(R.check_rules(c, SAKON_43), "ก6"), "pass")
        c = card("69109366843", qual=q, expiry={"registration": "2569-11-25", "pir_card": "2570-06-30"})
        self.assertEqual(R.rule_status(R.check_rules(c, SAKON_43), "ก6"), "fail")
        # ทม.บ้านทุ่ม (PIR job, lost D): no PIR registration in the envelope
        c = card("69049160627", qual=q, expiry={"registration": "2570-06-30", "pir_card": "2570-06-30"})
        self.assertEqual(R.rule_status(R.check_rules(c, NONGNAMSAI), "ก6"), "fail")
        self.assertEqual(R.rule_status(R.check_rules(card("69109366843"), SAKON_43), "ก6"), "need_data")  # no qual

    def test_k7_net_worth(self):
        q = "มูลค่าสุทธิของกิจการเป็นบวก / ผลงานประเภทเดียวกัน ≥ 1,000,000"
        self.assertEqual(R.rule_status(R.check_rules(dict(FY70[89], qual=q, netWorth=1200000), BUABAN), "ก7"), "pass")
        self.assertEqual(R.rule_status(R.check_rules(dict(FY70[89], qual=q, netWorth=-5), BUABAN), "ก7"), "fail")
        self.assertEqual(R.rule_status(R.check_rules(dict(FY70[89], qual=q), BUABAN), "ก7"), "need_data")
        self.assertEqual(R.rule_status(R.check_rules(dict(FY70[89], qual=q, netWorth=1), ["แผนที่_x.pdf"]), "ก7"), "fail")
        old = dict(FY70[89], qual=q, date="2566-04-02")
        self.assertEqual(R.rule_status(R.check_rules(old, BUABAN), "ก7"), "not_in_effect")

    def test_k8_ratcharoen_contract_only_stop(self):
        r = R.check_rules(card("69029257026", workCertMin=1000000, workCertValue=4000000), RATCHAROEN)
        self.assertEqual(R.rule_status(r, "ก8"), "fail")
        self.assertTrue(any("มีแต่สัญญา" in f for f in r["fail"]))

    def test_k8_min_from_qual_and_value(self):
        c = dict(SEQ88_CARD, date="2569-12-21")  # qual says ผลงานประเภทเดียวกัน ≥ 3,241,000
        names = SEQ88_BASE + [SEQ88_MAP, SEQ88_LOAN]
        self.assertEqual(R.rule_status(R.check_rules(dict(c, workCertValue=3241000), names), "ก8"), "pass")
        self.assertEqual(R.rule_status(R.check_rules(dict(c, workCertValue=3240999), names), "ก8"), "fail")
        self.assertEqual(R.rule_status(R.check_rules(c, names), "ก8"), "need_data")
        self.assertEqual(R.rule_status(R.check_rules(dict(c, workCertRequired=False), []), "ก8"), "not_applicable")

    def test_k9_buaban_own_plant_licence(self):
        c = card("69109146101", expiry={"rong4": "2570-07-01"})
        self.assertEqual(R.rule_status(R.check_rules(c, BUABAN), "ก9"), "pass")
        c = card("69109146101", expiry={"rong4": "2569-11-01"})  # card date 2569-11-03
        self.assertEqual(R.rule_status(R.check_rules(c, BUABAN), "ก9"), "fail")
        no_licence = [n for n in BUABAN if "ใบอนุญาต" not in n]
        c = card("69109146101", expiry={"rong4": "2570-07-01"})
        self.assertEqual(R.rule_status(R.check_rules(c, no_licence), "ก9"), "fail")

    def test_k9_not_applicable_when_borrowed(self):
        c = dict(SEQ88_CARD, date="2569-12-21")
        self.assertEqual(R.rule_status(R.check_rules(c, SEQ88_BASE), "ก9"), "not_applicable")

    def test_k10_plant_distance(self):
        c = card("69109146101", torMaxPlantDist=110)  # TOR text in the real envelope, plantDist 34.4
        self.assertEqual(R.rule_status(R.check_rules(c, BUABAN), "ก10"), "pass")
        c = card("69109198597", torMaxPlantDist=80)  # มหาไชย 96.3 km (lost T) vs บ้านทุ่ม's 80 km TOR
        self.assertEqual(R.rule_status(R.check_rules(c, []), "ก10"), "fail")
        c = card("69109198597")
        self.assertEqual(R.rule_status(R.check_rules(c, []), "ก10"), "need_data")
        c = card("69109198597", torMaxPlantDist=0)
        self.assertEqual(R.rule_status(R.check_rules(c, []), "ก10"), "pass")

    def test_k10_price_uses_marx_two_levels(self):
        c = dict(FY70[90], torMaxPlantDist=110)
        self.assertEqual(R.rule_status(R.check_rules(c, []), "ก10"), "pass")
        self.assertEqual(R.rule_status(R.check_rules(dict(c, bid=3147719.74), []), "ก10"), "fail")
        self.assertEqual(R.rule_status(R.check_rules(dict(c, bid=3100000), []), "ก10"), "pass")  # > budget, < midPrice
        c2 = dict(c, midPrice=3000000, bid=3040000)
        self.assertEqual(R.rule_status(R.check_rules(c2, []), "ก10"), "warn")

    def test_overall_stop_on_need_data(self):
        r = R.check_rules(card("69109146101", torMaxPlantDist=110, expiry={"rong4": "2570-07-01"}), BUABAN)
        self.assertEqual(r["level"], "stop")  # docFee etc. not on the card yet
        self.assertFalse(r["fail"])
        self.assertTrue(r["need_data"])


class AgencyDependent(unittest.TestCase):
    def test_warn_never_stops(self):
        full = card("69109367553", docFee=1000, feePayer="ห้างหุ้นส่วน RMN", feePaidDate="2569-11-26",
                    qual="ผลงาน ≥ 1,000,000", workCertValue=2000000, torMaxPlantDist=100)
        names = [n for n in SAKON_53 if not n.startswith("ใบยืมแพล้น_")] + [SAKON_53_LOAN_NEW]
        r = R.check_rules(full, names)
        self.assertEqual(r["fail"], [])
        self.assertEqual(r["need_data"], [])
        self.assertEqual(r["level"], "warn")
        self.assertEqual(R.rule_status(r, "ข1"), "warn")  # no ผู้มีอำนาจควบคุม
        self.assertEqual(R.rule_status(r, "ข3"), "warn")  # no ทะเบียนพาณิชย์ / ภพ.20
        self.assertEqual(R.rule_status(r, "ข5"), "warn")  # contract, but no BOQ (study: lost)
        self.assertTrue(any("ประวัติหน่วยงาน" in w for w in r["warn"]))

    def test_k5_boq_present_passes(self):
        self.assertEqual(R.rule_status(R.check_rules(card("69109366843"), SAKON_43), "ข5"), "pass")

    def test_group_scoping(self):
        r = R.check_rules(card("69109146101"), BUABAN)  # ทต. = อปท
        self.assertEqual(R.rule_status(r, "ข5"), "not_applicable")
        self.assertEqual(R.rule_status(r, "ข3"), "pass")
        self.assertEqual(R.rule_status(r, "ข4"), "not_applicable")
        r = R.check_rules(card("69039263424"), [])  # ทม.ศิลา asks ID card + house registration
        self.assertEqual(R.rule_status(r, "ข4"), "warn")

    def test_sme_only_if_entity_has_it(self):
        r = R.check_rules(card("69109367553"), SAKON_53)  # RMN sme 2569 = false
        self.assertEqual(R.rule_status(r, "ข2"), "not_applicable")
        r = R.check_rules(card("69109146101"), [n for n in BUABAN if "SME" not in n])  # รักดี: no SME record
        self.assertEqual(R.rule_status(r, "ข2"), "warn")

    def test_map_rule_is_covered_by_stop(self):
        r = R.check_rules(card("69109146101"), [])
        self.assertEqual(R.rule_status(r, "ข6"), "not_applicable")

    def test_dbd_age(self):
        r = R.check_rules(card("69109146101"), BUABAN)  # DBD 08-09-2569, filed 11 Nov 2569
        self.assertEqual(R.rule_status(r, "ข8"), "pass")
        r = R.check_rules(card("69029257026"), RATCHAROEN)  # DBD 02-03-69, filed 27 Apr 69
        self.assertEqual(R.rule_status(r, "ข8"), "pass")
        r = R.check_rules(card("69109146101", date="2570-04-01"), BUABAN)
        self.assertEqual(R.rule_status(r, "ข8"), "warn")


class NoRegression(unittest.TestCase):
    def test_check_envelope_unchanged_on_seq88(self):
        r = R.check_envelope(SEQ88_CARD, SEQ88_BASE + [SEQ88_MAP, SEQ88_LOAN])
        self.assertEqual(r["fail"], [])

    def test_junk_names_ignored(self):
        r = R.check_rules(card("69109146101"), [None, "", 5] + BUABAN)
        self.assertEqual(R.rule_status(r, "ก1"), "pass")


if __name__ == "__main__":
    unittest.main()
