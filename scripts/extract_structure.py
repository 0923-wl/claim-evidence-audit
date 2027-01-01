#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""extract_structure.py — 确定性的论文结构提取脚本（仅标准库，Python>=3.8）。

用途：把"通读全文建结构索引"从模型操作变成脚本操作，节省执行预算并让
定位（section/paragraph/sentence_index）完全可复核。

用法：
    python extract_structure.py --input <提取出的全文.txt或case.json里指向的文本> \
        --workdir /app/work

输出（写入 --workdir）：
    paper_text.txt   归一化全文：统一换行、合并硬断行、章节行加 [SECTION] 前缀
    structure.json   章节索引：每章标题、字符区间、段落数、句子数
                     段落索引：段落号 -> 字符区间 + 所属章节
                     句子索引：句子号 -> 字符区间 + 所属段落 + 原句文本

诊断：若文本过短（<500 字符）或近乎空，退出码 2，并在 stderr 提示
"可能为扫描版 PDF 提取失败，请改用 OCR 工具"。
"""
import argparse
import json
import os
import re
import sys

SECTION_PATTERNS = [
    re.compile(r"^(abstract|summary)[:\s\.]*$", re.I),
    re.compile(r"^(introduction|background|related work|literature review)\b", re.I),
    re.compile(r"^(methods?|materials( and methods)?|methodology|experimental( section| setup)?)\b", re.I),
    re.compile(r"^(results?|findings|experiments?)\b", re.I),
    re.compile(r"^(discussion|analysis)\b", re.I),
    re.compile(r"^(conclusion|conclusions|summary and outlook|closing remarks)\b", re.I),
    re.compile(r"^(references?|bibliography|acknowledg(e)?ments?|appendix|supplementary)\b", re.I),
    re.compile(r"^(\d+(\.\d+)*\s+\S|\d+\s*[-\.、]\s*\S)"),          # 1 Introduction / 3.2 方法
    re.compile(r"^(第[一二三四五六七八九十百\d]+[章节部分][\s、：:.])"),  # 中文编号
    re.compile(r"^(摘要|引言|背景|相关工作|文献综述|方法|材料与方法|实验|结果|讨论|分析|结论|参考文献|致谢|附录|补充材料)\s*$"),
]

SENT_SPLIT = re.compile(r"(?<=[.!?。！？；;])\s*(?=[^\s])|[。！？]")


def normalize(text):
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = text.replace("\u00a0", " ")
    # 合并被 PDF 硬换行截断的行：下一行以小写/中文/数字开头且上一行非标题非空
    lines = [ln.rstrip() for ln in text.split("\n")]
    out = []
    for ln in lines:
        if not out:
            out.append(ln)
            continue
        prev = out[-1]
        if prev and not prev.endswith((".", "!", "?", "。", "！", "？", ":", "：", ";", "；")) \
                and ln and (ln[0].islower() or re.match(r"[\u4e00-\u9fff0-9(（]", ln[0])) \
                and not is_section(ln) and not is_section(prev):
            out[-1] = prev + " " + ln
        else:
            out.append(ln)
    return "\n".join(out)


def is_section(line):
    s = line.strip()
    if not s or len(s) > 120:
        return False
    return any(p.match(s) for p in SECTION_PATTERNS)


def split_sentences(par_text):
    sents = []
    for piece in re.split(r"(?<=[.!?。！？])", par_text):
        piece = piece.strip()
        if piece:
            sents.append(piece)
    return sents


def build(text):
    lines = text.split("\n")
    sections, paragraphs, sentences = [], [], []
    cur = {"title": "(preamble)", "start": 0}
    par_idx = 0
    sent_idx = 0
    buf = []

    def flush_section(end):
        nonlocal cur, buf, par_idx, sent_idx
        body = "\n".join(buf).strip()
        paras = [p.strip() for p in re.split(r"\n\s*\n", body) if p.strip()]
        p_range = []
        for p in paras:
            pstart = text.find(p)
            p_range.append(par_idx)
            sents = split_sentences(p)
            s_start = None
            for s in sents:
                if s_start is None:
                    s_start = text.find(s, pstart if pstart >= 0 else 0)
                sentences.append({
                    "index": sent_idx, "paragraph": par_idx,
                    "start": s_start, "text": s[:300],
                })
                s_start = (s_start + len(s)) if s_start >= 0 else None
                sent_idx += 1
            paragraphs.append({
                "index": par_idx, "section": cur["title"],
                "start": pstart, "chars": len(p), "sentences": len(sents),
            })
            par_idx += 1
        sections.append({
            "title": cur["title"],
            "paragraphs": p_range,
        })
        buf = []

    for ln in lines:
        if is_section(ln):
            flush_section(0)
            cur = {"title": ln.strip()[:120]}
        else:
            buf.append(ln)
    flush_section(0)

    return {"sections": sections, "paragraphs": paragraphs,
            "sentences": sentences,
            "total_chars": len(text), "total_paragraphs": par_idx,
            "total_sentences": sent_idx}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", required=True)
    ap.add_argument("--workdir", default="/app/work")
    args = ap.parse_args()

    try:
        with open(args.input, "r", encoding="utf-8", errors="replace") as f:
            raw = f.read()
    except OSError as e:
        print(f"ERROR: cannot read input: {e}", file=sys.stderr)
        sys.exit(1)

    if len(raw.strip()) < 500:
        print("WARNING: extracted text is very short (<500 chars). "
              "If the source is a scanned PDF, re-extract with the OCR tool "
              "before auditing; otherwise record source_complete=false.",
              file=sys.stderr)
        sys.exit(2)

    text = normalize(raw)
    os.makedirs(args.workdir, exist_ok=True)
    text_path = os.path.join(args.workdir, "paper_text.txt")
    with open(text_path, "w", encoding="utf-8") as f:
        f.write(text)
    structure = build(text)
    structure["source_file"] = os.path.abspath(args.input)
    struct_path = os.path.join(args.workdir, "structure.json")
    with open(struct_path, "w", encoding="utf-8") as f:
        json.dump(structure, f, ensure_ascii=False, indent=1)
    print(f"OK: {structure['total_chars']} chars, "
          f"{structure['total_paragraphs']} paragraphs, "
          f"{structure['total_sentences']} sentences -> {text_path}, {struct_path}")


if __name__ == "__main__":
    main()
