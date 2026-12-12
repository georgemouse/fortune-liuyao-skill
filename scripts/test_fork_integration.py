"""Neutral structural tests for the selected fork adaptations."""
import copy
import itertools
import json
import unittest
from build_model_packet import build_packet, DELIVERY_POLICY
from chinese_locale import display
from liuyao_core import build_chart
from narrate_facts import narrate, CALENDAR, RETURN
from verify_facts import verify_report

class IntegrationTests(unittest.TestCase):
    def chart(self,values=(6,9,7,7,6,7)):
        return build_chart(values,day_ganzhi="乙丑",month_branch="戌",cast_at="")

    def test_packet_references_and_immutability(self):
        result=self.chart()
        before=copy.deepcopy(result)
        packet=build_packet(result)
        self.assertEqual(packet["schemaVersion"],"fortune-liuyao-interpretation-packet.v2")
        payload=json.loads(packet["messages"][1]["content"])
        facts=payload["deterministicRuleFacts"]
        self.assertNotIn("lineFacts",facts)
        self.assertNotIn("hiddenLineFacts",facts)
        for side,key in (("shi","shiPosition"),("ying","yingPosition")):
            self.assertNotIn("line",facts["contextArguments"][side])
            self.assertEqual(facts["contextArguments"][side]["position"],result["chart"][key])
        self.assertEqual(payload["chart"],result["chart"])
        self.assertEqual(payload["routingGuidance"]["authority"],"advisory")
        self.assertEqual(result,before)

    def test_delivery_policy(self):
        for code in ("general","same_element","generated_by","controlled_by","selectionStatus"):
            self.assertIn(code,DELIVERY_POLICY)
        self.assertIn("洩氣",display("泄气","zh-TW"))

    def test_all_structures_narration(self):
        for values in itertools.product((6,7,8,9),repeat=6):
            result=self.chart(values)
            for locale in ("zh-CN","zh-TW"):
                text=narrate(result,locale=locale)
                self.assertTrue(verify_report(text,result)["accepted"],values)
                self.assertEqual(text.count("  - "),sum(v in (6,9) for v in values))
                self.assertNotIn("same_element",text)
                self.assertNotIn("generates_original",text)

    def test_direction_and_return_scope(self):
        self.assertEqual(CALENDAR["generated_by"].format(source="月建"),"生月建，泄气于月建")
        self.assertEqual(CALENDAR["controlled_by"].format(source="日辰"),"克日辰")
        self.assertEqual(RETURN["other"],"变爻未回头生克本爻")
        result=self.chart()
        original=copy.deepcopy(result)
        # Neutral marker, preserved exactly only when explicitly requested.
        result["analysis"]["questionContext"]["question"]="case_001 原文不转换"
        self.assertNotIn("case_001",narrate(result,locale="zh-TW"))
        self.assertIn("case_001 原文不转换",narrate(result,locale="zh-TW",include_question=True))
        self.assertEqual(result["chart"],original["chart"])

    def test_changed_and_hidden_facts(self):
        result=self.chart((8,8,9,7,8,8))
        text=narrate({"result":result},locale="zh-TW")
        self.assertIn("三爻為兄弟丙申金",text)
        self.assertIn("化妻財乙卯木",text)
        self.assertIn("二爻下伏妻財丁卯木",text)
        with self.assertRaises(ValueError):
            narrate({})
        with self.assertRaises(ValueError):
            narrate(result,locale="en")

if __name__=="__main__":
    unittest.main()
