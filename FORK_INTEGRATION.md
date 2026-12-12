# 選擇性整合 fork 的工程改善

參考來源：sccone/fortune-liuyao-skill（Apache-2.0，沿用本 Repository 授權）。
本次依既有繁中版本重新實作與調整，並未整個合併對方分支。

- 輸入去重：參考 commit 32e94e75f898bc09620cd00fb94b17146810f07d。
- 忽略產物：參考 commit 3c5b3135280645922ebc7b4b0f6745893a2d57dc。
- 避免內部識別字外露：參考 commit e40ea2ab7435cea68fb19626273fda5e905fac97。
- 盤面事實陳述：參考 commit 82269a1fc7d263a51c22bf58eb57cd61f91f0370。
- 實際累計測試數：採用該 fork 的做法，既有 check 改為成功後累計，main 每次重設。

## 相容性

解讀封包升為 fortune-liuyao-interpretation-packet.v2。
封包中的 deterministicRuleFacts 不再重複 lineFacts、hiddenLineFacts；
contextArguments 的 shi、ying 移除內嵌 line，保留 position 與關係。
完整資料仍在 chart.lines、chart.hiddenLines，並提供查閱提示。
原始 runtime JSON、analysis、candidates 及盤面資料不變。
直接讀取舊封包上述欄位的外部消費端需改從 chart 取得資料。

提示詞新增禁止輸出內部代碼的明確說明，這是模型指引，不是保證每次遵守的攔截器。

## 不用模型的盤面陳述

已有排盤 JSON 時執行：

    python scripts/narrate_facts.py --chart session.json --locale zh-TW

可加 --output 輸出檔案；預設不重述原始問題，只有明確加 --include-question 才帶入。
支援 zh-CN、zh-TW，亦可從 session.locale 繼承。
僅陳述六爻、六神、世應、日月關係、空破、動變及飛伏；取用提示明確列為初始關注點。
不作吉凶、應期斷定或主次裁決，不取代原本的完整解讀流程。

與參考版本的差別：
- 無英文、選項比較依賴。
- 日月關係以爻為主體敘述，避免作用方向顛倒。
- returnRelation=other 僅陳述未回頭生剋，不能推論原變爻之間完全沒有生剋。
- 不將旺衰訊號計數包裝成綜合判斷，不生成應期日期。
- 原始問題不經繁簡轉換，預設不顯示。

## 產物與測試

.gitignore 僅忽略根目錄的 *-chart.html、*-chart.md、session.json；
自訂檔名或已追蹤檔案不受此規則保護，提交前仍須檢查。

- test_standalone.py：實際 48/48。
- test_engine_golden.py：3 方法通過，含 4,096 動靜組合。
- test_chinese_locale.py：6 方法通過。
- test_fork_integration.py：5 方法通過，包含全部 4,096 組合在繁簡兩種顯示下的陳述校驗。
- python -S scripts/run_liuyao.py --selfcheck：READY，6 項通過。

以上測試不評定吉凶；未修改起卦隨機數或基本排盤計算。
