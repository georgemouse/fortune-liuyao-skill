"""Small, explicit compatibility map for this Skill's vocabulary, not general Chinese translation."""


# Canonical simplified forms used by chart data, routing and fact comparisons.
PAIRS = (
    ("應","应"),("變","变"),("為","为"),("臨","临"),("孫","孙"),("財","财"),
    ("龍","龙"),("騰","腾"),("螣","腾"),("陳","陈"),("勾","勾"),("陰","阴"),("陽","阳"),
    ("風","风"),("澤","泽"),("訟","讼"),("過","过"),("渙","涣"),("離","离"),
    ("兌","兑"),("歸","归"),("隨","随"),("無","无"),("復","复"),("剝","剥"),
    ("賁","贲"),("頤","颐"),("損","损"),("壯","壮"),("晉","晋"),("濟","济"),
    ("觀","观"),("豐","丰"),("節","节"),("謙","谦"),("蠱","蛊"),
    ("殺","杀"),("殘","残"),("傷","伤"),("懷","怀"),("兒","儿"),("嬰","婴"),
    ("產","产"),("預","预"),("確","确"),("診","诊"),("術","术"),("藥","药"),
    ("療","疗"),("風","风"),("險","险"),("蹤","踪"),("綁","绑"),("還","还"),
    ("傾","倾"),("蕩","荡"),("貸","贷"),("贏","赢"),("稅","税"),
    ("劇","剧"),("難","难"),("識","识"),("來","来"),("兩","两"),("個","个"),("週","周"),
    ("內","内"),("頭","头"),("剋","克"),
)
TO_CANONICAL = str.maketrans(dict(PAIRS))
# Display map intentionally covers chart/UI vocabulary; raw user prose is never translated.
DISPLAY_PAIRS = dict((b,a) for a,b in PAIRS)
DISPLAY_PAIRS.update(dict(zip(
    "盘问录时标记动静亲纳宫进退飞线选结认综读规图载输请传当显据仅学爱构决专业议类辅网页开关统体术",
    "盤問錄時標記動靜親納宮進退飛線選結認綜讀規圖載輸請傳當顯據僅學愛構決專業議類輔網頁開關統體術")))
DISPLAY_PAIRS.update({"泄":"洩","气":"氣","层":"層","陈":"陳","述":"述","资":"資","断":"斷","证":"證","点":"點","终":"終","为":"為","腾":"騰","克":"剋","周":"週","发":"發","后":"後","于":"於","从":"從","实":"實","内":"內","处":"處","证":"證","与":"與","数":"數","间":"間","会":"會","国":"國","币":"幣","额":"額","面":"面"})

def canonical(text: str) -> str:
    return text.translate(str.maketrans("０１２３４５６７８９", "0123456789")).translate(TO_CANONICAL)

def display(text: str, locale: str = "zh-CN") -> str:
    return text.translate(str.maketrans(DISPLAY_PAIRS)) if locale == "zh-TW" else text
