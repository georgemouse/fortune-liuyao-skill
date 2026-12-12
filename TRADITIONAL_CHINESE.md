# 臺灣繁體中文相容性

統一入口支援 `--locale zh-TW`，控制 Markdown、HTML 盤面詞彙及 Agent 解讀語言提示。
預設仍為 zh-CN，保留既有呼叫方式。臺灣現在起卦可另指定 `--timezone Asia/Taipei`；
語言設定不會自動變更使用者時區。

輸入辨識使用明確的繁簡對照表，涵蓋既有敏感詞表、期限、卦名與六親校驗。
這不是通用中文翻譯器：使用者問題、解讀原文與內部排盤 JSON 不作顯示轉換。
HTML 只轉換介面文字節點，排除 script、style、原始問題與解讀內容。
正確繁體卦名能與內部簡體記號比對，錯誤繁體世應及六親陳述也會被拒絕。
期限辨識回傳原始寫法，支援兩、個、週、內及全形數字。

Asia/Taipei 缺少 IANA 時區資料時提供 UTC+8 備援，僅適用現在起卦；
不提供歷史夏令時間換算。硬幣說明新增新臺幣操作規則，不由人物、國徽或花卉判定正反。

驗證：
- python scripts/test_standalone.py：通過（既有摘要 39/39）。
- python scripts/test_engine_golden.py：3 方法通過，含 4,096 動靜組合。
- python scripts/test_chinese_locale.py：6 方法通過，包含繁簡校驗、詞表一致性、
  期限、時區備援、原文保留及入口語言設定。
- python -S scripts/run_liuyao.py --selfcheck：READY，6 項通過。
- node --check：繁中 HTML 內嵌 JavaScript 語法通過。

顯示對照表僅服務本 Skill 的排盤與介面詞彙；不宣稱覆蓋任意中文文章。
未修改起卦隨機數、納甲、八宮、世應或六親計算。
