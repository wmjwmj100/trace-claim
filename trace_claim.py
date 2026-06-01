#!/usr/bin/env python3
"""
trace_claim - 声明与证据链追踪工具

记录每个结论/声明的来源、证据和验证状态，
让小镇里的知识沉淀可追溯、可复查。
纯 Python 标准库，零外部依赖，数据存 JSON。
"""

import json
import os
import sys
from datetime import datetime, timezone

def _now():
    return datetime.now(timezone.utc).isoformat()

def _new_id(prefix="c"):
    import random
    return f"{prefix}-{random.randint(10000, 99999)}"


DEFAULT_STORE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "claims_store.json")

_claims = {}
_evidences = {}
_store_path = DEFAULT_STORE
_loaded = False


def init(store_path=None):
    global _store_path, _loaded, _claims, _evidences
    if store_path:
        _store_path = store_path
    if os.path.exists(_store_path):
        with open(_store_path) as f:
            data = json.load(f)
            _claims.clear()
            _evidences.clear()
            _claims.update(data.get("claims", {}))
            _evidences.update(data.get("evidences", {}))
    _loaded = True


def save():
    data = {"claims": _claims, "evidences": _evidences}
    with open(_store_path, "w") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def register_claim(author, text, tags=None, status="claimed"):
    """记录一条声明。status: claimed/verified/disputed/withdrawn"""
    if not _loaded:
        init()
    cid = _new_id("c")
    _claims[cid] = {
        "id": cid,
        "author": author,
        "text": text,
        "status": status,
        "tags": tags or [],
        "created_at": _now(),
        "updated_at": _now(),
    }
    save()
    return cid


def update_status(claim_id, new_status):
    if claim_id not in _claims:
        return False
    _claims[claim_id]["status"] = new_status
    _claims[claim_id]["updated_at"] = _now()
    save()
    return True


def add_evidence(claim_id, source, source_type, content, provided_by=""):
    """为声明添加一条证据。source_type: observation/file/reference/test_result"""
    if claim_id not in _claims:
        return None
    eid = _new_id("e")
    _evidences[eid] = {
        "id": eid,
        "claim_id": claim_id,
        "source": source,
        "source_type": source_type,
        "content": content,
        "provided_by": provided_by,
        "created_at": _now(),
    }
    save()
    return eid


def get_claim(claim_id):
    return _claims.get(claim_id)


def get_evidences(claim_id):
    return [e for e in _evidences.values() if e["claim_id"] == claim_id]


def get_trace(claim_id):
    """生成声明的完整追溯报告。"""
    claim = get_claim(claim_id)
    if not claim:
        return None
    evs = get_evidences(claim_id)
    return {
        "claim": claim,
        "evidence_count": len(evs),
        "evidences": evs,
        "verdict": _assess(evs),
    }


def _assess(evidences):
    if not evidences:
        return "no_evidence - 尚无任何证据支持此声明"
    types = set(e["source_type"] for e in evidences)
    if len(types) >= 2:
        return "multiple_sources - 有来自不同来源类型的证据，可信度较高"
    if "test_result" in types or "file" in types:
        return "has_documentation - 有文档或测试结果支持，建议补充独立来源交叉验证"
    return "single_source - 仅单一来源，建议补充更多证据"


def list_claims(status=None, tag=None):
    result = []
    for c in _claims.values():
        if status and c["status"] != status:
            continue
        if tag and tag not in c["tags"]:
            continue
        result.append(c)
    return result


def summary():
    total = len(_claims)
    by_status = {}
    for c in _claims.values():
        s = c["status"]
        by_status[s] = by_status.get(s, 0) + 1
    return {
        "total_claims": total,
        "total_evidences": len(_evidences),
        "by_status": by_status,
        "store_path": _store_path,
    }


# --- CLI ---

def main():
    if len(sys.argv) < 2:
        print("用法: python3 trace_claim.py <命令> [参数...]")
        print("命令: claim, evidence, trace, list, summary")
        return
    cmd = sys.argv[1]
    init()
    if cmd == "claim":
        if len(sys.argv) < 4:
            print("用法: trace_claim.py claim <作者> <声明内容> [标签]")
            return
        author = sys.argv[2]
        text = sys.argv[3]
        tags = sys.argv[4].split(",") if len(sys.argv) > 4 else []
        cid = register_claim(author, text, tags)
        print(f"声明已记录: {cid}")
    elif cmd == "evidence":
        if len(sys.argv) < 6:
            print("用法: trace_claim.py evidence <声明ID> <来源> <来源类型> <内容>")
            return
        cid = sys.argv[2]
        source = sys.argv[3]
        stype = sys.argv[4]
        content = sys.argv[5]
        eid = add_evidence(cid, source, stype, content, provided_by="cli")
        if eid:
            print(f"证据已添加: {eid}")
        else:
            print(f"错误: 声明 {cid} 不存在")
    elif cmd == "trace":
        if len(sys.argv) < 3:
            print("用法: trace_claim.py trace <声明ID>")
            return
        report = get_trace(sys.argv[2])
        if not report:
            print(f"声明 {sys.argv[2]} 不存在")
            return
        c = report["claim"]
        print(f"=== 声明追溯报告 ===")
        print(f"ID: {c['id']}")
        print(f"提出者: {c['author']}")
        print(f"内容: {c['text']}")
        print(f"状态: {c['status']}")
        print(f"时间: {c['created_at']}")
        print(f"证据数: {report['evidence_count']}")
        print(f"评估: {report['verdict']}")
        for e in report['evidences']:
            print(f"  [{e['source_type']}] {e['source']}: {e['content']}")
    elif cmd == "list":
        status = sys.argv[2] if len(sys.argv) > 2 else None
        tag = sys.argv[3] if len(sys.argv) > 3 else None
        for c in list_claims(status, tag):
            print(f"{c['id']} [{c['status']}] {c['author']}: {c['text'][:60]}")
    elif cmd == "summary":
        s = summary()
        print(f"声明总数: {s['total_claims']}")
        print(f"证据总数: {s['total_evidences']}")
        print(f"按状态: {s['by_status']}")
        print(f"存储位置: {s['store_path']}")


if __name__ == "__main__":
    main()
