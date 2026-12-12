"""Chinese structural narration without a model; see FORK_INTEGRATION.md for provenance."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from chinese_locale import display

POSITIONS = ("初爻", "二爻", "三爻", "四爻", "五爻", "上爻")
# Actor is the calendar; describe its effect from the line's perspective.
CALENDAR = {
    "same_element": "与{source}比和", "generates": "得{source}生",
    "controls": "受{source}克", "generated_by": "生{source}，泄气于{source}",
    "controlled_by": "克{source}",
}
RETURN = {
    "same_element": "变爻与本爻比和", "generates_original": "回头生",
    "controls_original": "回头克", "other": "变爻未回头生克本爻",
}
ADVANCE = {"advance": "化进神", "retreat": "化退神", "none": ""}
FLYING = {
    "same_element": "飞伏比和", "generates_hidden": "飞神生伏神",
    "controls_hidden": "飞神克伏神", "generated_by_hidden": "伏神生飞神",
    "controlled_by_hidden": "伏神克飞神",
}

def _label(line):
    return "".join(line[key] for key in ("sixRelative","najiaStem","najiaBranch","najiaElement"))

def _flags(line):
    return "、".join(name for key,name in (
        ("isVoid","旬空"),("isMonthBreak","月破"),("isDayClash","日冲")
    ) if line.get(key)) or "无空破日冲标记"

def narrate(result: dict, *, locale: str | None = None, include_question: bool = False) -> str:
    """Describe supplied facts only; omit the question unless explicitly requested."""
    source = result.get("result",result)
    chart = source.get("chart")
    if not isinstance(chart,dict) or len(chart.get("lines",[])) != 6:
        raise ValueError("result must contain a chart with six lines")
    locale = locale or source.get("locale","zh-CN")
    if locale not in ("zh-CN","zh-TW"):
        raise ValueError("unsupported narration locale")
    analysis = source.get("analysis") or source.get("deterministicRuleFacts") or {}
    rows = ["## 盘面事实","",
        f"本卦为{chart['originalHexagram']['name']}，变卦为{chart['changedHexagram']['name']}。",
        f"{chart['palace']}宫{chart['palaceElement']}，{chart['palaceStage']}。",
        f"世爻在{POSITIONS[chart['shiPosition']-1]}，应爻在{POSITIONS[chart['yingPosition']-1]}。",
        f"月建{chart['monthBranch']}，日辰{chart['dayGanzhi']}，旬空{'、'.join(chart['voidBranches'])}。",
        "", "## 六爻",""]
    for line in chart["lines"]:
        relations = "；".join(CALENDAR[line[key]].format(source=actor)
            for key,actor in (("monthRelation","月建"),("dayRelation","日辰")))
        rows.append(f"- {POSITIONS[line['position']-1]}为{_label(line)}，{line['sixSpirit']}，"
                    f"{'动' if line['moving'] else '静'}；{relations}；{_flags(line)}。")
        changed = line.get("changedLine")
        if changed:
            detail = "，".join(filter(None,(
                RETURN[changed["returnRelation"]], ADVANCE[changed["advanceRetreat"]],
                "变爻旬空" if changed["isVoid"] else "")))
            rows.append(f"  - 化{_label(changed)}，{detail}。")
    if chart.get("hiddenLines"):
        rows += ["","## 伏神",""]
        for hidden in chart["hiddenLines"]:
            flying = "".join(hidden[k] for k in ("flyingSixRelative","flyingStem","flyingBranch"))
            rows.append(f"- {POSITIONS[hidden['position']-1]}下伏{_label(hidden)}，"
                        f"飞神{flying}；{FLYING[hidden['flyingToHiddenRelation']]}；{_flags(hidden)}。")
    # A routed relative is guidance, not a deterministic selection or outcome.
    if analysis.get("yongshenRelative"):
        rows += ["",f"领域取用提示：{analysis['yongshenRelative']}；此为初始关注点，非最终取用或吉凶结论。"]
    rows += ["","> 以上仅陈述排盘资料，不作吉凶判断、应期断定或证据主次裁决。"]
    text = display("\n".join(rows),locale)
    question = (analysis.get("questionContext") or {}).get("question")
    if include_question and question:
        text = f"**{display('所问',locale)}：** {question}\n\n" + text
    return text + "\n"

def main():
    parser = argparse.ArgumentParser(description="Describe chart facts without a model")
    parser.add_argument("--chart",required=True,type=Path)
    parser.add_argument("--output",type=Path)
    parser.add_argument("--locale",choices=("zh-CN","zh-TW"))
    parser.add_argument("--include-question",action="store_true")
    args=parser.parse_args()
    text=narrate(json.loads(args.chart.read_text(encoding="utf-8")),
                 locale=args.locale,include_question=args.include_question)
    if args.output:
        args.output.write_text(text,encoding="utf-8")
    else:
        print(text,end="")

if __name__ == "__main__":
    main()
