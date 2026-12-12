"""Deterministic structural tests; oracle rules are documented in ENGINE_REGRESSION.md."""
import itertools
import unittest
from liuyao_core import build_chart, _void_branches

# Independent bottom-up trigram codes and traditional inner/outer Najia.
CODES = dict(zip("乾兑离震巽坎艮坤", ("111","110","101","100","011","010","001","000")))
TABLE = {
    "乾": ("甲子甲寅甲辰", "壬午壬申壬戌"), "兑": ("丁巳丁卯丁丑", "丁亥丁酉丁未"),
    "离": ("己卯己丑己亥", "己酉己未己巳"), "震": ("庚子庚寅庚辰", "庚午庚申庚戌"),
    "巽": ("辛丑辛亥辛酉", "辛未辛巳辛卯"), "坎": ("戊寅戊辰戊午", "戊申戊戌戊子"),
    "艮": ("丙辰丙午丙申", "丙戌丙子丙寅"), "坤": ("乙未乙巳乙卯", "癸丑癸亥癸酉"),
}
ELEMENT = dict(zip("子丑寅卯辰巳午未申酉戌亥", "水土木木土火火土金金土水"))
PALACE_ELEMENT = dict(zip("乾兑离震巽坎艮坤", "金金火木木水土土"))
CYCLE = "木火土金水"
ADVANCE = dict(zip("亥寅巳申丑辰未戌", "子卯午酉辰未戌丑"))
CLASH = dict(zip("子丑寅卯辰巳午未申酉戌亥", "午未申酉戌亥子丑寅卯辰巳"))
COMBINE = dict(zip("子丑寅卯辰巳午未申酉戌亥", "丑子亥戌酉申未午辰巳卯寅"))

def relative(p, e):
    return ("兄弟", "子孙", "妻财", "官鬼", "父母")[(CYCLE.index(e)-CYCLE.index(p)) % 5]

def relation(a, b):
    return ("same_element", "generates", "controls", "controlled_by", "generated_by")[(CYCLE.index(b)-CYCLE.index(a)) % 5]

def najia(bits):
    names = {v:k for k,v in CODES.items()}
    text = TABLE[names[bits[:3]]][0] + TABLE[names[bits[3:]]][1]
    return [text[i:i+2] for i in range(0,12,2)]

def palaces():
    result = {}
    for name, code in CODES.items():
        bits = list(code * 2)
        # Pure, sequential changes 1..5, restore 4 (wandering), restore 1..3 (returning).
        result["".join(bits)] = (name, 6)
        for i in range(5):
            bits[i] = str(1-int(bits[i]))
            result["".join(bits)] = (name, i+1)
        bits[3] = str(1-int(bits[3]))
        result["".join(bits)] = (name, 4)
        for i in range(3):
            bits[i] = str(1-int(bits[i]))
        result["".join(bits)] = (name, 3)
    return result

CASES = [
    ("case_001", [6,9,7,7,6,7], "火风鼎", "天火同人", "离", 2, 5,
     "辛丑辛亥辛酉己酉己未己巳", {1:"己卯",2:"己丑",5:"壬申"}),
    ("case_002", [8,8,9,7,8,8], "雷山小过", "雷地豫", "兑", 4, 1,
     "丙辰丙午丙申庚午庚申庚戌", {3:"乙卯"}),
    ("case_003", [8,7,8,9,7,7], "天水讼", "风水涣", "离", 4, 1,
     "戊寅戊辰戊午壬午壬申壬戌", {4:"辛未"}),
]

class GoldenTests(unittest.TestCase):
    def test_golden(self):
        for name, values, original, changed, palace, shi, ying, text, moves in CASES:
            with self.subTest(case=name):
                c = build_chart(values, day_ganzhi="乙丑", month_branch="戌", cast_at="")["chart"]
                self.assertEqual((c["originalHexagram"]["name"], c["changedHexagram"]["name"]), (original, changed))
                self.assertEqual((c["palace"],c["shiPosition"],c["yingPosition"]), (palace,shi,ying))
                self.assertEqual([x["najiaStem"]+x["najiaBranch"] for x in c["lines"]], [text[i:i+2] for i in range(0,12,2)])
                self.assertEqual({x["position"]:x["changedLine"]["najiaStem"]+x["changedLine"]["najiaBranch"] for x in c["lines"] if x["moving"]}, moves)
                self.assertEqual(c["voidBranches"], ["戌","亥"])
                self.assertEqual([x["sixSpirit"] for x in c["lines"]], list(("青龙","朱雀","勾陈","腾蛇","白虎","玄武")))
                if name == "case_001":
                    self.assertEqual(c["lines"][1]["sixRelative"], "官鬼")
                    self.assertFalse(any(x["sixRelative"]=="官鬼" for x in c["hiddenLines"]))
                if name == "case_002":
                    self.assertEqual((c["lines"][2]["sixRelative"],c["lines"][2]["changedLine"]["sixRelative"]), ("兄弟","妻财"))

    def test_all_structures(self):
        palace_map = palaces()
        self.assertEqual(len(palace_map),64)
        for values in itertools.product((6,7,8,9), repeat=6):
            bits = "".join(str(v%2) for v in values)
            cbits = "".join(str(1-v%2 if v in (6,9) else v%2) for v in values)
            p, shi = palace_map[bits]
            e = PALACE_ELEMENT[p]
            c = build_chart(values,day_ganzhi="乙丑",month_branch="戌",cast_at="")["chart"]
            self.assertEqual((c["palace"],c["palaceElement"],c["shiPosition"],c["yingPosition"]), (p,e,shi,(shi+2)%6+1))
            names = {v:k for k,v in CODES.items()}
            for key, code in (("originalHexagram",bits),("changedHexagram",cbits)):
                self.assertEqual(c[key]["lowerTrigram"]["name"],names[code[:3]])
                self.assertEqual(c[key]["upperTrigram"]["name"],names[code[3:]])
            original, changed = najia(bits), najia(cbits)
            visible = {relative(e,ELEMENT[n[1]]) for n in original}
            hidden = [(i+1,n,relative(e,ELEMENT[n[1]])) for i,n in enumerate(najia(CODES[p]*2)) if relative(e,ELEMENT[n[1]]) not in visible]
            self.assertEqual([(x["position"],x["najiaStem"]+x["najiaBranch"],x["sixRelative"]) for x in c["hiddenLines"]],hidden)
            for i, row in enumerate(c["lines"]):
                n = original[i]; b=n[1]; le=ELEMENT[b]
                self.assertEqual((row["najiaStem"]+b,row["sixRelative"]), (n,relative(e,le)))
                self.assertEqual(row["yinYang"], "阳" if values[i]%2 else "阴")
                self.assertEqual(row["isVoid"],b in "戌亥")
                self.assertEqual(row["isMonthBreak"],b=="辰")
                self.assertEqual(row["isDayClash"],b=="未")
                self.assertEqual(row["monthRelation"],relation("土",le))
                self.assertEqual(row["dayRelation"],relation("土",le))
                for source,key in (("戌","monthBranchRelations"),("丑","dayBranchRelations")):
                    self.assertEqual("clash" in row[key], CLASH[source]==b)
                    self.assertEqual("harmony" in row[key], COMBINE[source]==b)
                self.assertEqual(row["moving"],values[i] in (6,9))
                if row["moving"]:
                    n2=changed[i]; ce=ELEMENT[n2[1]]; cr=row["changedLine"]
                    self.assertEqual((cr["najiaStem"]+cr["najiaBranch"],cr["sixRelative"]), (n2,relative(e,ce)))
                    self.assertEqual(cr["returnRelation"], {"same_element":"same_element","generates":"generates_original","controls":"controls_original"}.get(relation(ce,le),"other"))
                    self.assertEqual(cr["advanceRetreat"],"advance" if ADVANCE.get(b)==n2[1] else "retreat" if ADVANCE.get(n2[1])==b else "none")
                else:
                    self.assertIsNone(row["changedLine"])

    def test_sexagenary_cycle(self):
        stems="甲乙丙丁戊己庚辛壬癸"; branches="子丑寅卯辰巳午未申酉戌亥"
        for i in range(60):
            start=(i//10*10)%12
            self.assertEqual(_void_branches(stems[i%10]+branches[i%12]),[branches[(start+10)%12],branches[(start+11)%12]])
        for i,s in enumerate(stems):
            for j,b in enumerate(branches):
                if i%2 != j%2:
                    with self.assertRaises(ValueError):
                        _void_branches(s+b)

if __name__ == "__main__":
    unittest.main()
