# -*- coding: utf-8 -*-
"""把清洗后的 50 类 × 10 句生成网页用 scenes.js 与 words.js。"""
import json
import re
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent
scenes = json.loads((ROOT / "data/parsed_clean.json").read_text(encoding="utf-8"))

META = {
    "日常生活": ("☀️", "Daily Life", "起床、洗漱、家务与邻里，把最熟悉的日常说地道"),
    "校园学习": ("🎒", "School & Study", "教室、课程、作业与考试，校园高频词一网打尽"),
    "家庭与亲情": ("🏠", "Family & Love", "亲人称呼、家务分工与家庭温情"),
    "朋友与交往": ("🤝", "Friends & Social", "相识、相处、借还与合作"),
    "外貌与衣着": ("👕", "Appearance & Clothes", "长相、身材、颜色与穿戴"),
    "性格与品质": ("💎", "Personality", "描述人和品格的常用形容词"),
    "饮食与烹饪": ("🍜", "Food & Cooking", "三餐、食材、味道与厨房动作"),
    "健康与身体": ("💪", "Health & Body", "身体部位、习惯与看病用语"),
    "作息与睡眠": ("😴", "Routine & Sleep", "早晚作息、闹钟与睡眠质量"),
    "房屋与家居": ("🛋️", "Home & Rooms", "房间、家具与居家物品"),
    "交通与出行": ("🚌", "Transport", "公交、地铁、骑车与交通规则"),
    "旅行与观光": ("🧳", "Travel & Sightseeing", "订票、行李、景点与旅途感受"),
    "天气与季节": ("🌦️", "Weather & Seasons", "四季、晴雨冷热与气候变化"),
    "自然与风景": ("🏞️", "Nature & Scenery", "山河湖海、花草与风景描写"),
    "动物与宠物": ("🐱", "Animals & Pets", "家畜、野生动物与宠物照料"),
    "植物与园艺": ("🌱", "Plants & Gardening", "种花种菜、树木与生长过程"),
    "城市与乡村": ("🏙️", "City & Countryside", "城乡差异、设施与生活环境"),
    "购物与消费": ("🛍️", "Shopping", "挑衣服、问价、付款与退换"),
    "工作与职业": ("👔", "Jobs & Careers", "职业名称、工作职责与上班日常"),
    "农业与生产": ("🌾", "Farming & Production", "耕种、收割、农产品与产量"),
    "科学与技术": ("🔬", "Science & Technology", "实验、发明、能源与科技进步"),
    "电脑与网络": ("💻", "Computers & Internet", "搜索、邮件、软件与在线交流"),
    "体育运动": ("⚽", "Sports", "球类、跑步、比赛与健身"),
    "音乐与舞蹈": ("🎵", "Music & Dance", "乐器、唱歌、舞蹈与演出"),
    "美术与影视": ("🎨", "Art & Film", "绘画、摄影、电影与观赏"),
    "节日与习俗": ("🏮", "Festivals & Customs", "中秋、春节、礼物与庆祝方式"),
    "文化与历史": ("🏛️", "Culture & History", "传统、古迹、朝代与历史故事"),
    "国家与地理": ("🌍", "Countries & Geography", "国家、大洲、城市与地形"),
    "时间与日期": ("📅", "Time & Dates", "钟点、星期、月份与年月表达"),
    "方位与指路": ("🧭", "Directions", "东南西北、前后左右与问路"),
    "数量与测量": ("📏", "Numbers & Measurement", "数量、重量、长度与价格"),
    "颜色与形状": ("🔷", "Colours & Shapes", "色彩、几何形状与外观描述"),
    "材料与工具": ("🔧", "Materials & Tools", "木、钢、棉与常用工具"),
    "情绪与感受": ("😊", "Feelings & Emotions", "高兴、难过、紧张与欣慰"),
    "学习方法": ("📚", "Learning Methods", "听讲、笔记、复习与小组合作"),
    "阅读与写作": ("✍️", "Reading & Writing", "读书、作文、修改与表达"),
    "语言与表达": ("🗣️", "Language & Expression", "听说读写、解释与沟通"),
    "规则与秩序": ("📋", "Rules & Order", "校规、纪律、排队与遵守"),
    "安全与急救": ("🚑", "Safety & First Aid", "避险、事故、报警与急救"),
    "医疗与护理": ("🩺", "Medical Care", "症状、诊断、吃药与康复"),
    "困难与解决": ("🧩", "Problems & Solutions", "遇到麻烦、求助与想办法"),
    "变化与发展": ("📈", "Change & Development", "成长、改善、变化与进步"),
    "比较与选择": ("⚖️", "Comparison & Choice", "比较异同、权衡与做决定"),
    "经历与回忆": ("📖", "Experiences & Memories", "往事、旅行回忆与难忘时刻"),
    "习惯与爱好": ("🎯", "Habits & Hobbies", "日常习惯、兴趣与坚持"),
    "合作与团队": ("🤝", "Teamwork", "分工、配合、沟通与集体"),
    "梦想与未来": ("🌟", "Dreams & Future", "理想、计划、努力与前程"),
    "品质与成长": ("🌱", "Character & Growth", "责任、诚实、勇气与成熟"),
    "因果与目的": ("🔗", "Cause & Purpose", "因为、所以、为了与结果"),
    "思考与判断": ("💡", "Thinking & Judging", "观点、核实、判断与独立思辨"),
}

ANN = re.compile(r"([A-Za-z][A-Za-z'\-]*)\(([^)]+)\)")
# 可选词表：若 data/cet4_words.js 存在（形如 window.CET4_WORDS = [...]），
# 用其为单词补充音标；不存在时仍可正常生成，只是音标留空。
CET4_PATH = ROOT / "data/cet4_words.js"
cet4 = []
if CET4_PATH.exists():
    cet4 = json.loads(
        CET4_PATH.read_text(encoding="utf-8").split("=", 1)[1].strip().rstrip(";")
    )
CET4 = {x["w"].lower(): x for x in cet4}

out_scenes = []
glosses = defaultdict(list)
counter = defaultdict(int)
where = defaultdict(set)

for sc in scenes:
    title = sc["title"]
    icon, en, desc = META.get(title, ("📘", title, "生活场景串词"))
    sent = []
    for x in sc["sentences"]:
        sent.append({"n": x["n"], "text": x["text"]})
        for m in ANN.finditer(x["text"]):
            w, zh = m.group(1), m.group(2)
            key = w.lower()
            if zh not in glosses[key]:
                glosses[key].append(zh)
            counter[key] += 1
            where[key].add(title)
    out_scenes.append({
        "id": f"s{sc['num']:02d}",
        "icon": icon,
        "title": title,
        "en": en,
        "desc": desc,
        "sentences": sent,
    })

words = []
for key in sorted(counter, key=lambda k: (-counter[k], k)):
    surface = next(
        (m.group(1) for sc in scenes for s in sc["sentences"] for m in ANN.finditer(s["text"])
         if m.group(1).lower() == key),
        key,
    )
    o = CET4.get(key, {})
    words.append({
        "w": surface,
        "ph": (o.get("ph") or ""),
        "m": "；".join(glosses[key]),
        "m1": glosses[key][0],
        "n": counter[key],
        "s": sorted(where[key]),
    })

(ROOT / "data/scenes.js").write_text(
    "window.JH_SCENES = " + json.dumps(out_scenes, ensure_ascii=False, separators=(",", ":")) + ";\n",
    encoding="utf-8",
)
(ROOT / "data/words.js").write_text(
    "window.JH_WORDS = " + json.dumps(words, ensure_ascii=False, separators=(",", ":")) + ";\n",
    encoding="utf-8",
)
print(f"场景 {len(out_scenes)} 篇 | 句子 {sum(len(s['sentences']) for s in out_scenes)} | 标注 {sum(counter.values())} 次 | 不同词 {len(words)}")
