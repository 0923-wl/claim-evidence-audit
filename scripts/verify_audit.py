#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""verify_audit.py — 论文论证审查结果的自动复核脚本（仅标准库，Python>=3.8）。

用法：
    python verify_audit.py --result /app/output/result.json \
                           --source /app/work/paper_text.txt \
                           [--case /input/case.json] \
                           [--out /app/output/verification_report.json]

检查项：
  A. result.json 可解析、schema 必填字段完整、枚举值合法；
  B. 每条 finding 的 quote 是原文逐字子串（换行/空白归一化后精确匹配）；
  C. 六类 facet 全覆盖、summary 计数与 findings 一致；
  D. 修订建议可执行性（不含"建议补充论证/加强逻辑"类空话）；
  E. 严重度多样性警告（全部同档时提示复核）；
  F. 若提供 --case 且 case.json 含 output_contract，核对 contract 必填字段。

退出码：0 = PASS（或仅 WARNING）；1 = FAIL。
报告写入 --out 指定路径（默认 /app/output/verification_report.json）。
"""
import argparse
import json
import os
import re
import sys

REQUIRED_TOP = ["case_id", "status", "coverage", "facet_results", "claims",
                "findings", "passed_checks", "needs_review", "unchecked_items",
                "uncertainty_notes", "summary"]
STATUS_ENUM = {"complete", "partial", "failed"}
SEVERITY_ENUM = {"critical", "major", "minor", "info"}
CATEGORY_ENUM = {"fact_error", "insufficient_evidence", "norm_issue", "suggestion"}
TYPE_ENUM = {"overclaim", "citation_mismatch", "method_gap", "stat_direction",
             "logic_jump", "cross_section", "norm", "fact_error", "suggestion"}
ACTION_ENUM = {"soften_claim", "add_evidence", "rewrite_sentence", "fix_consistency"}
FINDING_STATUS = {"confirmed", "needs_review"}
FACETS = ["fact_check", "citation_support", "method_fit", "stat_report",
          "argument_chain", "norm_consistency"]
CATEGORY_TYPE_OK = {
    "fact_error": {"fact_error"},
    "insufficient_evidence": {"overclaim", "method_gap", "stat_direction", "logic_jump"},
    "norm_issue": {"citation_mismatch", "cross_section", "norm"},
    "suggestion": {"suggestion"},
}
VAGUE_PATTERNS = [
    "建议补充论证", "建议加强逻辑", "建议加强论证", "建议完善", "建议改进",
    "建议补充讨论", "建议作者注意", "逻辑不够严密", "论证较为充分",
]
CATEGORY_FOR_TYPE = {
    "overclaim": "insufficient_evidence", "method_gap": "insufficient_evidence",
    "stat_direction": "insufficient_evidence", "logic_jump": "insufficient_evidence",
    "citation_mismatch": "norm_issue", "cross_section": "norm_issue",
    "norm": "norm_issue", "fact_error": "fact_error", "suggestion": "suggestion",
}


def norm(s):
    return re.sub(r"\s+", "", str(s or ""))


def check_result(result, source_text, contract=None):
    errors, warnings, info = [], [], []
    if not isinstance(result, dict):
        return ["result.json 顶层不是 JSON 对象"], warnings, info

    # A1. 顶层字段
    for k in REQUIRED_TOP:
        if k not in result:
            errors.append(f"A1 缺少顶层必填字段: {k}")
    if result.get("status") not in STATUS_ENUM:
        errors.append(f"A2 status 非法: {result.get('status')!r} (应为 {sorted(STATUS_ENUM)})")

    # A2. coverage
    cov = result.get("coverage") if isinstance(result.get("coverage"), dict) else {}
    for k in ["source_complete", "source_chars", "sections_indexed",
              "sections_unchecked", "truncation_note"]:
        if k not in cov:
            errors.append(f"A2 coverage 缺字段: {k}")
    src_incomplete = cov.get("source_complete") is False
    if src_incomplete and not cov.get("sections_unchecked"):
        errors.append("A2 coverage.source_complete=false 但 sections_unchecked 为空")

    # B. facet 覆盖
    fr = result.get("facet_results")
    if not isinstance(fr, list):
        errors.append("B1 facet_results 不是数组")
        fr = []
    facet_seen = {f.get("facet") for f in fr if isinstance(f, dict)}
    for f in FACETS:
        if f not in facet_seen:
            errors.append(f"B1 六类 facet 缺少: {f}")

    # C. findings 逐条
    findings = result.get("findings")
    if not isinstance(findings, list):
        errors.append("C1 findings 不是数组")
        findings = []
    ids, sev_set = set(), set()
    for i, fd in enumerate(findings):
        tag = f"C[{i}]"
        if not isinstance(fd, dict):
            errors.append(f"{tag} finding 不是对象")
            continue
        fid = fd.get("id")
        if not fid:
            errors.append(f"{tag} 缺 id")
        elif fid in ids:
            errors.append(f"{tag} id 重复: {fid}")
        ids.add(fid)
        for k in ["category", "type", "severity", "location", "quote",
                  "evidence", "impact", "revision", "status"]:
            if k not in fd:
                errors.append(f"{tag}({fid}) 缺字段: {k}")
        if fd.get("category") not in CATEGORY_ENUM:
            errors.append(f"{tag}({fid}) category 非法: {fd.get('category')!r}")
        if fd.get("type") not in TYPE_ENUM:
            errors.append(f"{tag}({fid}) type 非法: {fd.get('type')!r}")
        else:
            expect = CATEGORY_FOR_TYPE[fd["type"]]
            if fd.get("category") != expect:
                errors.append(f"{tag}({fid}) category={fd.get('category')!r} 与 type={fd['type']!r} 不符, 应为 {expect!r}")
        if fd.get("severity") not in SEVERITY_ENUM:
            errors.append(f"{tag}({fid}) severity 非法: {fd.get('severity')!r}")
        else:
            sev_set.add(fd["severity"])
        if fd.get("status") not in FINDING_STATUS:
            errors.append(f"{tag}({fid}) status 非法: {fd.get('status')!r}")
        q = fd.get("quote") or ""
        if not q:
            errors.append(f"{tag}({fid}) quote 为空")
        elif len(q) > 80:
            warnings.append(f"{tag}({fid}) quote 超过80字({len(q)}字), 建议缩短到≤40字")
        rev = fd.get("revision") if isinstance(fd.get("revision"), dict) else None
        if rev is None:
            errors.append(f"{tag}({fid}) revision 不是对象")
        else:
            for k in ["action", "target_quote", "suggested_rewrite"]:
                if not rev.get(k):
                    errors.append(f"{tag}({fid}) revision 缺 {k}")
            if rev.get("action") not in ACTION_ENUM:
                errors.append(f"{tag}({fid}) revision.action 非法: {rev.get('action')!r}")
            rw = str(rev.get("suggested_rewrite") or "")
            hit = [p for p in VAGUE_PATTERNS if p in rw and len(rw) <= len(p) + 6]
            if hit:
                errors.append(f"{tag}({fid}) 修订建议疑似空话: {hit[0]!r} (需落到具体句子/证据)")
            elif len(rw) < 12 and rev.get("action") != "add_evidence":
                warnings.append(f"{tag}({fid}) suggested_rewrite 过短({len(rw)}字), 请确认可执行")
        ev = str(fd.get("evidence") or "")
        if ev and "整体感觉" not in ev and len(ev) < 20:
            warnings.append(f"{tag}({fid}) evidence 过短, 建议引用主张id或对方位置")
        # B: quote 子串核对
        if source_text and q:
            if norm(q) not in norm(source_text):
                errors.append(f"{tag}({fid}) quote 与原文不符: {q[:40]!r}")

    # D. summary 一致性
    s = result.get("summary") if isinstance(result.get("summary"), dict) else {}
    bs = s.get("by_severity") if isinstance(s.get("by_severity"), dict) else {}
    if s.get("total_findings") != len(findings):
        errors.append(f"D1 summary.total_findings={s.get('total_findings')} != 实际 {len(findings)}")
    for sev in SEVERITY_ENUM:
        actual = sum(1 for f in findings if isinstance(f, dict) and f.get("severity") == sev)
        if bs and bs.get(sev) != actual:
            errors.append(f"D2 summary.by_severity.{sev}={bs.get(sev)} != 实际 {actual}")

    # E. 严重度多样性
    if len(findings) >= 3 and len(sev_set) == 1:
        warnings.append(f"E1 所有 {len(findings)} 条 finding 均为 {next(iter(sev_set))}, 严重度可能失真, 请按 rubric 复核")

    # F. output_contract
    if contract:
        req = contract.get("required_fields") if isinstance(contract, dict) else None
        if isinstance(req, list):
            for k in req:
                if k not in result:
                    errors.append(f"F1 output_contract 必填字段缺失: {k}")

    return errors, warnings, info


def main():
    ap = argparse.ArgumentParser(description="审核 result.json 的机械复核")
    ap.add_argument("--result", required=True)
    ap.add_argument("--source", default="")
    ap.add_argument("--case", default="")
    ap.add_argument("--structure", default="")
    ap.add_argument("--out", default="")
    args = ap.parse_args()

    report = {"script": "verify_audit.py", "version": "1.0.0", "checks": {}}
    try:
        with open(args.result, "r", encoding="utf-8") as f:
            result = json.load(f)
        report["checks"]["result_parsed"] = True
    except Exception as e:
        report["checks"]["result_parsed"] = False
        report["errors"] = [f"result.json 无法解析: {e}"]
        report["verdict"] = "FAIL"
        out = args.out or os.path.join(os.path.dirname(args.result) or ".", "verification_report.json")
        with open(out, "w", encoding="utf-8") as f:
            json.dump(report, f, ensure_ascii=False, indent=2)
        print(f"FAIL: result.json 无法解析: {e}")
        sys.exit(1)

    source_text = ""
    if args.source and os.path.exists(args.source):
        try:
            with open(args.source, "r", encoding="utf-8", errors="replace") as f:
                source_text = f.read()
        except Exception:
            source_text = ""
    if not source_text:
        report["checks"]["quote_verification"] = "SKIPPED (source not provided)"
    else:
        report["checks"]["quote_verification"] = "performed"
        report["source_chars"] = len(source_text)

    contract = None
    if args.case and os.path.exists(args.case):
        try:
            with open(args.case, "r", encoding="utf-8") as f:
                contract = json.load(f).get("output_contract")
        except Exception:
            contract = None

    # G. structure.json 一致性（若提供）
    structure = None
    if args.structure and os.path.exists(args.structure):
        try:
            with open(args.structure, "r", encoding="utf-8") as f:
                structure = json.load(f)
        except Exception:
            structure = None
    if structure:
        sec_titles = {str(s.get("title", "")).strip().lower()
                      for s in structure.get("sections", [])}
        sec_titles_norm = set()
        for t in sec_titles:
            sec_titles_norm.add(t)
            sec_titles_norm.add(re.sub(r"^\d+(\.\d+)*\s*", "", t))
        n_total_par = structure.get("total_paragraphs", 0)
        for i, fd in enumerate(result.get("findings") or []):
            if not isinstance(fd, dict):
                continue
            loc = fd.get("location") or {}
            sec = str(loc.get("section", "")).strip().lower()
            if sec and sec_titles and sec not in sec_titles_norm \
                    and not any(sec.endswith(t) or t.endswith(sec)
                                for t in sec_titles_norm):
                warnings.append(f"G[{i}]({fd.get('id')}) location.section "
                                f"{loc.get('section')!r} 不在结构索引中, 请核对")
            p = loc.get("paragraph")
            if isinstance(p, int) and n_total_par and p >= n_total_par:
                errors.append(f"G[{i}]({fd.get('id')}) paragraph={p} 超出结构索引总段数 {n_total_par}")
        report["checks"]["structure_consistency"] = "performed"
    else:
        report["checks"]["structure_consistency"] = "SKIPPED (structure not provided)"

    errors, warnings, info = check_result(result, source_text, contract)
    report["errors"] = errors
    report["warnings"] = warnings
    report["info"] = info
    report["counts"] = {
        "findings": len(result.get("findings") or []),
        "claims": len(result.get("claims") or []),
        "passed_checks": len(result.get("passed_checks") or []),
        "needs_review": len(result.get("needs_review") or []),
        "unchecked_items": len(result.get("unchecked_items") or []),
    }
    report["verdict"] = "PASS" if not errors else "FAIL"

    out = args.out or os.path.join(os.path.dirname(args.result) or ".", "verification_report.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    print(f"{report['verdict']}: errors={len(errors)} warnings={len(warnings)} -> {out}")
    for e in errors:
        print("  ERROR:", e)
    for w in warnings:
        print("  WARN :", w)
    sys.exit(0 if not errors else 1)


if __name__ == "__main__":
    main()
