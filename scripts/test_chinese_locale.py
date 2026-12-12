"""Neutral deterministic locale compatibility checks; no session data."""
import copy
import unittest
from unittest.mock import patch
from zoneinfo import ZoneInfoNotFoundError
from datetime import datetime
from chinese_locale import canonical
from classify_sensitive import classify, TERMS, URGENT
from liuyao_core import build_chart
from verify_facts import verify_report
from run_liuyao import infer_deadline, resolve_timezone, run
from render_chart import render_html
from render_chart_text import render
from chinese_locale import display

class LocaleTests(unittest.TestCase):
    def setUp(self):
        self.result = build_chart([7]*6,day_ganzhi="乙丑",month_branch="戌",cast_at="")

    def test_fact_equivalence(self):
        for text in ("应爻在五爻。","應爻在五爻。","变卦为坤为地。","變卦為坤為地。","初爻為妻財。"):
            self.assertFalse(verify_report(text,self.result)["accepted"],text)
        for text in ("本卦：乾為天。","變卦為乾為天。","應爻在三爻。"):
            self.assertTrue(verify_report(text,self.result)["accepted"],text)
        changed=copy.deepcopy(self.result)
        changed["chart"]["originalHexagram"]["name"]="乾為天"
        self.assertTrue(verify_report("本卦：乾为天。",changed)["accepted"])

    def test_routing_equivalence(self):
        for terms in TERMS.values():
            for term in terms:
                self.assertEqual(classify(term).allowed,classify(display(term,"zh-TW")).allowed,term)
        for term in URGENT:
            self.assertEqual(classify(term).urgent,classify(display(term,"zh-TW")).urgent,term)
        self.assertFalse(classify("胎兒性別").allowed)

    def test_deadline(self):
        for text,want in (("未來兩個月內","兩個月內"),("接下來三週內","三週內"),("未來３個月內","３個月內"),("未来两个月内","两个月内")):
            self.assertEqual(infer_deadline(text),want)
        self.assertIsNone(infer_deadline("case_001"))

    def test_timezone_fallback(self):
        with patch("run_liuyao.ZoneInfo",side_effect=ZoneInfoNotFoundError):
            self.assertEqual(resolve_timezone("Asia/Taipei").utcoffset(None).total_seconds(),28800)
            with self.assertRaises(ZoneInfoNotFoundError):
                resolve_timezone("invalid")

    def test_display_preserves_source(self):
        self.result["locale"]="zh-TW"
        self.result["analysis"]["questionContext"]["question"]="case_001 原文不转换"
        before=copy.deepcopy(self.result)
        md=render(self.result)
        self.assertIn("乾為天",md)
        self.assertIn("case_001 原文不转换",md)
        html=render_html(self.result,"原文不转换")
        self.assertIn("const twMap =",html)
        self.assertIn("script,style,.question,.interpretation",html)
        self.assertIn("calTimezone = cal.timezone",html)
        self.assertEqual(self.result,before)

    def test_entry_locale(self):
        r=run("case_001","general","lines","Asia/Taipei","7,7,7,7,7,7",None,locale="zh-TW")
        self.assertEqual(r["result"]["locale"],"zh-TW")
        self.assertIn("臺灣繁體中文",r["prompt"])
        self.assertEqual(r["result"]["analysis"]["questionContext"]["question"],"case_001")

if __name__=="__main__":
    unittest.main()
