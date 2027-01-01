"""Checker fixes, Marx 2027-01-02 "แก้กฎทั้งหมด" (SEQ105 69119511160 / SEQ106 69129002410, submitted OK, checker said fail).

1 fee notice: the payment-evidence file counts as the notice when feeSlipEmbedded is true
2 "กรมทางหลวง(ชนบท) โดย X" is judged by X
3 สำนักงานทางหลวงที่ N -> สนง.ทล.N ; สำนักงานทางหลวงชนบท X -> ทช.X
4 loan letter: new-style name with this project number counts for ก3; an off-pattern name is a warning, not a stop
Cases that must still fail stay failing (no evidence file, wrong agency, other project's loan, pre-9-Dec name).
"""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "rules"))
sys.path.insert(0, HERE)
import ebid_rules as R  # noqa: E402
from test_ebid_rules_v11 import card, SAKON_53, SAKON_53_LOAN_NEW  # noqa: E402

FEE = {"docFee": 1000, "feePayer": "ห้างหุ้นส่วน RMN", "feePaidDate": "2569-11-26"}


class AgencyShort(unittest.TestCase):
    def test_dept_prefix_dropped(self):
        self.assertEqual(R.agency_short("กรมทางหลวงชนบท โดยแขวงทางหลวงชนบทขอนแก่น"), ("ทช.ขอนแก่น", True))

    def test_highway_office_number(self):
        self.assertEqual(R.agency_short("กรมทางหลวง โดย สำนักงานทางหลวงที่ ๘"), ("สนง.ทล.8", True))

    def test_rural_road_office_plain(self):
        self.assertEqual(R.agency_short("สำนักงานทางหลวงชนบทขอนแก่น"), ("ทช.ขอนแก่น", True))

    def test_existing_rows_unchanged(self):
        self.assertEqual(R.agency_short("แขวงทางหลวงชนบทสกลนคร")[0], "ทช.สกลนคร")
        self.assertEqual(R.agency_short("สำนักงานทางหลวงชนบทจังหวัดสกลนคร")[0], "ทช.สกลนคร")


class MapAgency(unittest.TestCase):
    MAP = "แผนที่ [ทช.ขอนแก่น] สาย_ขก.3128 แยก ทล.201-บ้านหนองหว้า 69109367553.pdf"

    def test_dept_prefixed_agency_matches_short_label(self):
        c = card("69109367553", agency="กรมทางหลวงชนบท โดยแขวงทางหลวงชนบทขอนแก่น")
        env = R.check_envelope(c, [self.MAP])
        self.assertFalse([f for f in env["fail"] if "ไม่ใช่ของงานนี้" in f])

    def test_wrong_agency_still_fails(self):
        c = card("69109367553", agency="กรมทางหลวงชนบท โดยแขวงทางหลวงชนบทสกลนคร")
        env = R.check_envelope(c, [self.MAP])
        self.assertTrue([f for f in env["fail"] if "ไม่ใช่ของงานนี้" in f])


class LoanLetter(unittest.TestCase):
    OFF = "ใบยืมแพล้น [ทช.สกลนคร] สน.2042 แยก ทล.22-บ้านเดื่อศรีคันไชย 69109367553 (ตักสิลา ให้ RMN ยืมแพล้น).pdf"

    def test_off_pattern_name_counts_and_warns(self):
        names = [n for n in SAKON_53 if not n.startswith("ใบยืมแพล้น_")] + [self.OFF]
        c = card("69109367553", **FEE)
        self.assertEqual(R.rule_status(R.check_rules(c, names), "ก3"), "pass")
        env = R.check_envelope(c, names)
        self.assertFalse([f for f in env["fail"] if self.OFF in f and "ไม่ตรงรูปแบบ" in f])
        self.assertTrue([w for w in env["warn"] if self.OFF in w and "ไม่ตรงรูปแบบ" in w])

    def test_other_project_loan_still_fails(self):
        other = SAKON_53_LOAN_NEW.replace("69109367553", "69109366843")
        names = [n for n in SAKON_53 if not n.startswith("ใบยืมแพล้น_")] + [other]
        self.assertEqual(R.rule_status(R.check_rules(card("69109367553", **FEE), names), "ก3"), "fail")

    def test_pre_9_dec_name_still_fails(self):
        self.assertEqual(R.rule_status(R.check_rules(card("69109367553", **FEE), SAKON_53), "ก3"), "fail")


class FeeNotice(unittest.TestCase):
    EVID = "ค่าแบบ ทช ขอนแก่น 1000.pdf"

    def _names(self):
        return [n for n in SAKON_53 if not n.startswith("ใบแจ้งชำระ") and not n.startswith("ค่าแบบ")]

    def test_evidence_file_counts_when_slip_embedded(self):
        c = card("69109367553", feeSlipEmbedded=True, **FEE)
        r = R.check_rules(c, self._names() + [self.EVID])
        self.assertFalse([f for f in r["fail"] if "ขาดใบแจ้งชำระ" in f])

    def test_evidence_file_alone_not_enough_without_flag(self):
        c = card("69109367553", **FEE)
        r = R.check_rules(c, self._names() + [self.EVID])
        self.assertTrue([f for f in r["fail"] if "ขาดใบแจ้งชำระ" in f])

    def test_no_evidence_still_fails(self):
        c = card("69109367553", feeSlipEmbedded=True, **FEE)
        r = R.check_rules(c, self._names())
        self.assertTrue([f for f in r["fail"] if "ขาดใบแจ้งชำระ" in f])


if __name__ == "__main__":
    unittest.main()
