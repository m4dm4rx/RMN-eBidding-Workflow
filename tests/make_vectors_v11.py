"""Build tests/vectors/check_rules_v1_1.json: real-envelope inputs + the status of every rule.

The bid-card checker (JavaScript, artifact) must give the same status per rule for every vector.
Run: python3 tests/make_vectors_v11.py  (rewrite)   ·   test_vectors_v11.py checks the file is current.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "rules"))
sys.path.insert(0, HERE)
import ebid_rules as R  # noqa: E402
import test_ebid_rules_v11 as T  # noqa: E402

OUT = os.path.join(HERE, "vectors", "check_rules_v1_1.json")
FEE = {"docFee": 1000, "feePayer": "ห้างหุ้นส่วน RMN", "feePaidDate": "2569-11-26"}
CASES = [
    ("69109187661 โนนราษี (lost D+Q)", T.card("69109187661"), T.NONRASI),
    ("69079499517 โนนสัง (lost D+Q)", T.card("69079499517"), T.NONSANG),
    ("69079031596 กุดธาตุ (lost D+Q)", T.card("69079031596"), T.KUDTHAT),
    ("69029257026 ราษฎร์เจริญ (lost)", T.card("69029257026", workCertMin=1000000, workCertValue=4000000), T.RATCHAROEN),
    ("69049233820 หนองน้ำใส (lost)", T.card("69049233820"), T.NONGNAMSAI),
    ("69109366843 ทช.สกลนคร notice only (lost)", T.card("69109366843", **FEE), T.SAKON_43),
    ("69109367553 ทช.สกลนคร notice+slip, old loan name", T.card("69109367553", **FEE), T.SAKON_53),
    ("69109367553 ทช.สกลนคร full card, new loan name",
     T.card("69109367553", qual="ผลงาน ≥ 1,000,000", workCertValue=2000000, torMaxPlantDist=100, **FEE),
     [n for n in T.SAKON_53 if not n.startswith("ใบยืมแพล้น_")] + [T.SAKON_53_LOAN_NEW]),
    ("69109146101 บัวบาน (won, own plant)", T.card("69109146101", torMaxPlantDist=110, expiry={"rong4": "2570-07-01"}), T.BUABAN),
    ("69109146101 บัวบาน รง.4 expired", T.card("69109146101", torMaxPlantDist=110, expiry={"rong4": "2569-11-01"}), T.BUABAN),
    ("SEQ88 69119028747 bond 324,100", dict(T.SEQ88_CARD, date="2569-12-21", budget=6482000, midPrice=8502303.55, bid=3526000,
                                           bondMethod="e-LG", bondAmount=324100, bondEntity="ห้างหุ้นส่วน RMN", workCertValue=3241000,
                                           docFee=0, torMaxPlantDist=110, plantDist=61.8),
     T.SEQ88_BASE + [T.SEQ88_MAP, T.SEQ88_LOAN]),
    ("SEQ90 69119549526 fee notice without slip", dict(T.FY70[90], docFee=1000, feePayer="หจก.รักดี การโยธา", feePaidDate="2569-12-21"),
     ["ใบแจ้งชำระเงินค่าซื้อเอกสาร_อบต.หนองจิก_69119549526.pdf"]),
    ("69109198597 มหาไชย plant 96.3 > 80", T.card("69109198597", torMaxPlantDist=80), []),
    ("69109366843 date before fee rule", T.card("69109366843", date="2569-07-19", **dict(FEE, feePaidDate="2569-07-19")), T.SAKON_43),
    ("69039263424 ทม.ศิลา history + ID card", T.card("69039263424"), []),
]


def build():
    out = {"rules_version": R.RULES["version"], "vectors": []}
    for name, card, names in CASES:
        r = R.check_rules(card, names)
        out["vectors"].append({"name": name, "card": card, "names": names, "level": r["level"],
                               "status": {x["id"]: x["status"] for x in r["rules"]}})
    return out


if __name__ == "__main__":
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(build(), f, ensure_ascii=False, indent=1, sort_keys=True)
        f.write("\n")
    print("wrote", OUT)
