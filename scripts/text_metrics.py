#!/usr/bin/env python3
"""文本语言指标小工具（成哥小说工坊）。

输入一个或多个文本文件，输出字数、句均长、短句/长句占比、对话占比、
段均长与常见疲劳词密度。纯标准库、无网络、只读输入文件，不改动原文。

用法:
    python3 text_metrics.py 章节.md [更多文件...]

口径:
    字数        去空白字符数
    句子        以 。！？；… 及换行前的句末标点切分
    短句        不超过 15 字; 长句 超过 25 字
    对话占比    引号内文字占总字数的比例(中文引号与英文引号都算)
    疲劳词密度  每千字出现次数,分四组统计
"""

import re
import sys
from pathlib import Path

FATIGUE_GROUPS = {
    "副词": ["突然", "忽然", "猛然", "竟然", "居然", "渐渐", "逐渐",
             "依旧", "仍然", "默默", "微微", "淡淡", "缓缓", "轻轻"],
    "模板动词": ["露出", "陷入", "涌起", "泛起", "浮现", "充斥"],
    "连接词": ["然而", "不过", "于是", "随即", "紧接着", "与此同时"],
    "含混词": ["仿佛", "宛如", "好像", "似乎"],
    "身体模板": ["瞳孔一缩", "瞳孔微缩", "身体一僵", "倒吸一口凉气",
                 "呼吸一滞", "眸中闪过"],
    "情绪标签": ["悲伤", "愤怒", "恐惧", "紧张", "焦虑", "难过",
                 "害怕", "兴奋", "激动", "失望", "绝望"],
}

SENTENCE_END = re.compile(r"[。！？；…]+")
DIALOGUE = re.compile(r"“[^”]*”|「[^」]*」|\"[^\"]*\"")


def strip_markup(text):
    """去掉 Markdown 标题行与常见标记,只留正文参与统计。"""
    lines = []
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("#"):
            continue
        lines.append(line)
    return "\n".join(lines)


def analyze(text):
    body = strip_markup(text)
    compact = re.sub(r"\s+", "", body)
    total = len(compact)

    paragraphs = [p.strip() for p in re.split(r"\n\s*\n|\n", body) if p.strip()]
    para_lengths = [len(re.sub(r"\s+", "", p)) for p in paragraphs]

    sentences = [s for s in SENTENCE_END.split(compact) if s]
    sent_lengths = [len(s) for s in sentences]

    dialogue_chars = sum(len(re.sub(r"\s+", "", m)) - 2
                         for m in DIALOGUE.findall(body))
    dialogue_chars = max(dialogue_chars, 0)

    def pct(part, whole):
        return round(part * 100.0 / whole, 1) if whole else 0.0

    def mean(values):
        return round(sum(values) / len(values), 1) if values else 0.0

    fatigue = {}
    for group, words in FATIGUE_GROUPS.items():
        hits = {w: compact.count(w) for w in words if compact.count(w)}
        count = sum(hits.values())
        density = round(count * 1000.0 / total, 2) if total else 0.0
        fatigue[group] = (count, density, hits)

    return {
        "字数": total,
        "段落数": len(paragraphs),
        "段均长": mean(para_lengths),
        "最长段": max(para_lengths) if para_lengths else 0,
        "句子数": len(sentences),
        "句均长": mean(sent_lengths),
        "短句占比%": pct(sum(1 for n in sent_lengths if n <= 15), len(sent_lengths)),
        "长句占比%": pct(sum(1 for n in sent_lengths if n > 25), len(sent_lengths)),
        "超50字句数": sum(1 for n in sent_lengths if n > 50),
        "对话占比%": pct(dialogue_chars, total),
        "疲劳词": fatigue,
    }


def report(path, stats):
    print(f"== {path} ==")
    for key in ["字数", "段落数", "段均长", "最长段", "句子数", "句均长",
                "短句占比%", "长句占比%", "超50字句数", "对话占比%"]:
        print(f"{key}: {stats[key]}")
    print("疲劳词(次数 / 每千字):")
    for group, (count, density, hits) in stats["疲劳词"].items():
        detail = "、".join(f"{w}×{n}" for w, n in
                            sorted(hits.items(), key=lambda kv: -kv[1]))
        suffix = f"  [{detail}]" if detail else ""
        print(f"  {group}: {count} / {density}{suffix}")
    print()


def main(argv):
    if len(argv) < 2:
        print(__doc__.strip())
        return 2
    status = 0
    for name in argv[1:]:
        path = Path(name)
        try:
            text = path.read_text(encoding="utf-8")
        except OSError as exc:
            print(f"读不了 {name}: {exc}", file=sys.stderr)
            status = 1
            continue
        report(name, analyze(text))
    return status


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
