# -*- coding: utf-8 -*-
"""清洗 PDF 提取文本：修复粘连英文、括注中文空格、标点间距，输出规范化场景数据。"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
scenes = json.loads((ROOT / "data/parsed_draft.json").read_text(encoding="utf-8"))

# 可选词表：若 data/cet4_words.js 存在（形如 window.CET4_WORDS = [...]），
# 用其辅助粘连英文分词；不存在时退化为内置常用词表。
CET4_PATH = ROOT / "data/cet4_words.js"
cet4 = []
if CET4_PATH.exists():
    cet4 = json.loads(
        CET4_PATH.read_text(encoding="utf-8").split("=", 1)[1].strip().rstrip(";")
    )
CET4 = {x["w"].lower() for x in cet4}

COMMON = set("""
a an the i we you he she it they my your his her its our their me him us them
and but or so if because when while after before during in on at to for with from
by of up down out off over under into onto about as than then there here very too
also not no yes is am are was were be been being have has had do does did done
will would can could shall should may might must ought need dare used
this that these those who whom whose which what where why how
one two three four five six seven eight nine ten eleven twelve thirteen fourteen
fifteen sixteen seventeen eighteen nineteen twenty thirty forty fifty sixty seventy
eighty ninety hundred thousand million first second third last next
another other others each every both all some any many much few little
more most less least such same different own self myself yourself himself herself
itself ourselves themselves each other one another
o'clock cannot don't doesn't didn't won't wouldn't can't couldn't shouldn't isn't
aren't wasn't weren't haven't hasn't hadn't i'm i've i'd i'll we're we've they're
it's that's there's what's who's let's
says said say telling told tell speaking spoke speak reading read writing wrote write
running run ran walking walk walked going go went gone coming come came
getting get got giving give gave given taking take taken took making make made
seeing see saw seen looking look looked wanting want wanted needing need needed
feeling feel felt knowing know knew known thinking think thought
doing playing play played working work worked helping help helped
studying study studied trying try tried using use used finding find found
starting start started stopping stop stopped living live lived loving love loved
eating eat ate eaten drinking drink drank drunk sleeping sleep slept
washing wash washed cleaning clean cleaned cooking cook cooked
buying buy bought paying pay paid selling sell sold meeting meet met
leaving leave left bringing bring brought catching catch caught runs
teaching teach taught learning learn learned learnt growing grow grew grown
beginning begin began begun building build built sending send sent
spending spend spent choosing choose chose chosen stands stood stand
meant mean meaning finally gladly really usually often always sometimes never
already still yet just only even together alone again soon early late well
right wrong thank thanks please sorry hello hi goodbye ok okay
mr mrs ms miss dr mid-autumn t-shirt santa yangtze christmas
yesterday tomorrow today information asia america europe germany france england
september october november december january february march april may june july august
""".split())

ANN = re.compile(r"([A-Za-z][A-Za-z'\-]*)\(([^)]+)\)")
ANN_ORIG = {}
for sc in scenes:
    for s in sc["sentences"]:
        for m in ANN.finditer(s["text"]):
            ANN_ORIG.setdefault(m.group(1).lower(), m.group(1))
ANN_RAW = set(ANN_ORIG)


def make_inflections(base):
    out = set()
    for w in base:
        if len(w) < 2 or not w.isalpha():
            continue
        out.add(w + "s")
        out.add(w + "es")
        out.add(w + "ed")
        out.add(w + "d")
        out.add(w + "ing")
        out.add(w + "ly")
        out.add(w + "er")
        out.add(w + "est")
        if w.endswith("y"):
            out.add(w[:-1] + "ies")
            out.add(w[:-1] + "ied")
        if len(w) >= 3 and w[-1] not in "aeiou" and w[-2] in "aeiou" and w[-1] not in "wxy":
            out.add(w + w[-1] + "ing")
            out.add(w + w[-1] + "ed")
    return out


INFLECTED = make_inflections(CET4 | COMMON | ANN_RAW)
BOOT = COMMON | CET4 | INFLECTED
RUN = re.compile(r"[A-Za-z][A-Za-z'\-]*")


def seg_cost(word):
    lw = word.lower()
    if lw in COMMON:
        return 0.0
    if lw in ANN_WORDS:
        return 0.25
    if lw in CET4:
        return 0.3
    if lw in INFLECTED:
        return 0.4
    return 400.0


def segment(run):
    n = len(run)
    dp = [float("inf")] * (n + 1)
    prev = [0] * (n + 1)
    dp[0] = 0.0
    for i in range(n):
        if dp[i] == float("inf"):
            continue
        for j in range(i + 1, n + 1):
            w = run[i:j]
            c = seg_cost(w) + 0.6
            # 粘连串的每个片段都必须是词典词；含未知片段的切分大幅惩罚
            if w.lower() not in (BOOT | ANN_WORDS):
                c += 20
            if len(w) >= 3 and w[0].isupper() and w.lower() not in BOOT:
                c += 4
            if dp[i] + c < dp[j]:
                dp[j] = dp[i] + c
                prev[j] = i
    out = []
    j = n
    while j > 0:
        i = prev[j]
        out.append(run[i:j])
        j = i
    return out[::-1]


# 可能作为「粘连前缀」的功能词（PDF 排版丢空格总是发生在词与词之间）
GLUE_PREFIX = set("""
a an the i we you he she it they my your his her its our their me him us them
and but or so if because when while after before during in on at to for with from
by of up down out off over into about as than then there here very too also not
is am are was were be been being have has had do does did will would can could
shall should may might must this that these those who whom whose which what where
why how one two three four five six seven eight nine ten another other each every
both all some any many much few little more most still yet just only even together
again soon early late well right no yes please thank thanks mr mrs ms miss dr
whole new far high long own little
whenever whatever wherever whoever however moreover therefore instead
""".split())

# 形似可拆分、实为完整单词的初中词汇（不拆）
LEGIT_EXTRA = set("""
deskmate grandmother grandfather bedroom teamwork friendship comfortable
reasonable became bookshelf goldfish salesperson mooncakes hometown
strawberries flashlight hallway oversleep whatever whenever somewhere
someone something anywhere anybody everyone everything nobody nothing
without although because before after around behind beyond inside outside
""".split())

# 两轮引导：先找出候选粘连串及其尾词（真实目标词），再补全词典
ANN_WORDS = set()
CAND = {}
for w in ANN_RAW:
    if w in BOOT or w in LEGIT_EXTRA:
        continue
    parts = segment(ANN_ORIG[w])
    if len(parts) >= 2 and parts[0].lower() in GLUE_PREFIX:
        CAND[w] = parts

ANN_WORDS = {w for w in ANN_RAW if w not in CAND}
for parts in CAND.values():
    ANN_WORDS.add(parts[-1].lower())

GLUED_ANN = {}
for w, parts in CAND.items():
    if all(p.lower() in (BOOT | ANN_WORDS) for p in parts):
        GLUED_ANN[w] = " ".join(parts)  # 保留原大小写（East / September / I 等）
    else:
        ANN_WORDS.add(w)

DICT = BOOT | ANN_WORDS
repaired = {}


def repair_run(m):
    run = m.group(0)
    if run.lower() in DICT:
        return run
    if run.lower() in GLUED_ANN:
        out = GLUED_ANN[run.lower()]
        if run[0].isupper():
            out = out[0].upper() + out[1:]
        repaired[run] = out
        return out
    parts = segment(run)
    out = " ".join(parts)
    if run[0].isupper() and out[0].islower():
        out = out[0].upper() + out[1:]
    repaired[run] = out
    return out


def repair_str(s):
    return RUN.sub(repair_run, s)


def clean_gloss(zh):
    zh = re.sub(r"(?<=[\u4e00-\u9fff])\s+(?=[\u4e00-\u9fff])", "", zh)
    return zh.strip()


def clean_sentence(text):
    out = []
    pos = 0
    for m in ANN.finditer(text):
        out.append(repair_str(text[pos:m.start()]))
        word = repair_str(m.group(1))
        gloss = clean_gloss(m.group(2))
        if " " in word:
            ws = word.split(" ")
            out.append(" ".join(ws[:-1]) + " " + ws[-1] + "(" + gloss + ")")
        else:
            out.append(word + "(" + gloss + ")")
        pos = m.end()
    out.append(repair_str(text[pos:]))
    s = "".join(out)
    s = re.sub(r"(?<=[A-Za-z])\s+'\s*(?=[A-Za-z])", "'", s)
    s = re.sub(r"([,;:])(?=[A-Za-z])", r"\1 ", s)
    s = re.sub(r"\)(?=[A-Za-z])", ") ", s)
    s = re.sub(r"\s+([,;:.!?])", r"\1", s)
    s = re.sub(r"\s+\(", "(", s)
    s = re.sub(r"\s+", " ", s).strip()
    s = re.sub(r"(?<![A-Za-z])i(?![A-Za-z])", "I", s)
    return s


for sc in scenes:
    for x in sc["sentences"]:
        x["text"] = clean_sentence(x["text"])

print("修复的粘连串:", len(repaired))
for k, v in repaired.items():
    print(f"  {k:22s} -> {v}")

(ROOT / "data/parsed_clean.json").write_text(
    json.dumps(scenes, ensure_ascii=False, indent=1), encoding="utf-8"
)
