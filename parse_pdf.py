# -*- coding: utf-8 -*-
"""解析参考 PDF 提取文本，生成 50 类 × 10 句的初中场景数据。"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
raw = (ROOT / "data/source_pdf_text.md").read_text(encoding="utf-8")

# 去掉页标记与页眉
raw = re.sub(r"<!-- Page \d+ -->", "\n", raw)
raw = re.sub(r"第\s*\d+\s*页共\s*\d+\s*页", " ", raw)
raw = re.sub(r"#\s*背了就忘？500个句子|#\s*串起初中英语2000词", " ", raw)

# 把所有空白折叠为单个空格，便于跨行拼接
flat = re.sub(r"\s+", " ", raw).strip()

# 按「第 N 类：标题」切块
cat_pat = re.compile(r"第\s*(\d+)\s*类：\s*([^\d]+?)(?=\s*\d{1,2}\.[A-Za-z])")
cats = list(cat_pat.finditer(flat))
print("分类数:", len(cats))

scenes = []
for i, m in enumerate(cats):
    num = int(m.group(1))
    title = m.group(2).strip()
    body_start = m.end()
    body_end = cats[i + 1].start() if i + 1 < len(cats) else len(flat)
    body = flat[body_start:body_end].strip()

    # 句首编号：1. ... 2. ...（编号前是空格或开头，后接大写字母）
    parts = re.split(r"(?:^|\s)(\d{1,2})\.(?=[A-Za-z])", body)
    # parts = ['', '1', '句子1', '2', '句子2', ...]
    sents = []
    for j in range(1, len(parts) - 1, 2):
        n = int(parts[j])
        text = parts[j + 1].strip()
        sents.append({"n": n, "text": text})
    scenes.append({"num": num, "title": title, "sentences": sents})
    if len(sents) != 10:
        print(f"  !! 第{num}类 {title} 句数={len(sents)}")

print("总句数:", sum(len(s["sentences"]) for s in scenes))
for s in scenes[:3]:
    print(s["num"], s["title"], len(s["sentences"]))
    for x in s["sentences"][:2]:
        print("  ", x["n"], x["text"][:160])

(ROOT / "data/parsed_draft.json").write_text(
    json.dumps(scenes, ensure_ascii=False, indent=1), encoding="utf-8"
)
