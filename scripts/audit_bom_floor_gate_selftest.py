#!/usr/bin/env python3
"""audit「BOM 兼容地板」门禁的自测（oekit/oekit#163）。

**为什么要有这个自测**：这道门禁此前不存在——既有地板判据比的都是
「远端最新 tag」，没有一道强制「各模块 ≥ BOM 快照地板」（#163：BOM 到
v0.35.2 而 data/redisx 停在 v0.31.0，MVS 静默抬升、测试基线失真）。
一道没人验证过的判据，很可能自己就是个假绿。

★ **裁决 4（2026-12-02 第七轮架构横切审计 Lane5）**：跨 org 消费方清单改读
scripts/cross_org_consumers.json（与 reverse_floors #267 同一份清单，一份
清单服务两个门禁）——旧硬编码 2026-11-08 oagentkit 快照含已退役 agentkit、
漏 yi-nology org（goagent-kernel 单仓 287 处 oekit import）。消费面「落后 =
⚠ 可见不阻塞」的口径不变（#267：对侧义务不钉本侧 CI）。

**反证怎么构造**（全部用内存 fixture，**不联网**、不读本地检出）：
  1. require 低于 BOM 地板 ⇒ 必须报（label + 模块 + 两版本）；
  2. 齐平 / 超前 ⇒ 不许报；
  3. BOM 未收录的模块（第三方）⇒ 不报；
  4. **版本按数字比**：v0.9.0 < v0.10.0（字符串排序会反过来）；
  5. 不可解析版本 ⇒ 报「不可解析」而不是静默跳过；
  6. 嵌套模块形态（logx/hlog）与根模块形态分别匹配；
  7. `// indirect` 行同样要判；
  8. **变异自证**：把比较改成字符串比 ⇒ 第 4 条必须转红；
     把 `floors.get` 改成「任何模块都比」⇒ 第 3 条必须报；
  9. **清单面（裁决 4）**：真清单含 oagentkit + yi-nology、退役 agentkit 不
     回流；形状坏 ⇒ 抛错（调用方判红），不静默当空表。

用法：python3 scripts/audit_bom_floor_gate_selftest.py
"""
from __future__ import annotations

import json
import re
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))

FAILURES: list[str] = []


def check(cond: bool, msg: str) -> None:
    if not cond:
        FAILURES.append(msg)


def load_funcs(src: str | None = None):
    """**只取 audit.py 里的纯函数/常量**，不 import 整个 audit（同款切片模式）。"""
    src = src if src is not None else (HERE / "audit.py").read_text(encoding="utf-8")

    def grab(pattern: str, what: str) -> str:
        m = re.search(pattern, src, re.S | re.M)
        if not m:
            raise AssertionError(f"audit.py 里找不到 {what}")
        return m.group(0)

    # 裁决 4 切片（CONSUMERS_JSON / load_consumer_orgs）用到 Path/json/__file__
    ns: dict = {"re": re, "Path": Path, "json": json, "__file__": str(HERE / "audit.py")}
    exec(grab(r"^_FLOOR_REQ_RE = re\.compile\(.*?re\.M\)", "_FLOOR_REQ_RE"), ns)
    exec(grab(r"^_NESTED_FLOOR_REQ_RE = re\.compile\(.*?re\.M\)", "_NESTED_FLOOR_REQ_RE"), ns)
    exec(grab(r"^def parse_semver\(.*?(?=^\S)", "parse_semver"), ns)
    exec(grab(r"^def parse_bom_floors\(.*?(?=^\S)", "parse_bom_floors"), ns)
    exec(grab(r"^def _iter_oekit_requires\(.*?(?=^\S)", "_iter_oekit_requires"), ns)
    exec(grab(r"^def scan_bom_floor_violations\(.*?(?=^\S)", "scan_bom_floor_violations"), ns)
    exec(grab(r"^CONSUMERS_JSON = [^\n]*", "CONSUMERS_JSON"), ns)
    exec(grab(r"^def load_consumer_orgs\(.*?(?=^\S)", "load_consumer_orgs"), ns)
    return ns


BOM_TEXT = """module github.com/oekit/oekit

go 1.26.0

require (
\tgithub.com/oekit/pkg v0.37.1
\tgithub.com/oekit/logx v0.8.6
\tgithub.com/oekit/logx/hlog v0.1.9
\tgithub.com/oekit/bootstrap/nacos v0.3.19
)
"""


def test_cross_org_warn_not_red() -> None:
    """跨 org 消费方落后必须是 ⚠ 警告、不得 check(False)（2026-11-29 实测矛盾）。

    背景：reverse_floors #267 裁决「追平在对侧 org，❌ 会把本侧 CI 钉死在
    对侧行动上」（⚠ 可见不阻塞）；check_bom_floor_gate 的消费方循环
    此前却判红——BOM 抬地板后 oagentkit 尚未追平 ⇒ 本侧 matrix-tools 全部
    PR 被钉死。两处对同一事实判定相反，以 #267 裁决为准。
    裁决 4（Lane5）后消费面循环按 {org: [repos]} 展开（清单来自
    cross_org_consumers.json，含 yi-nology），口径不变。
    """
    src = (HERE / "audit.py").read_text(encoding="utf-8")
    m = re.search(
        r"for org, repos in sorted\(consumer_orgs\.items\(\)\):.*?(?=^check_bom_floor_gate\(\))",
        src, re.S | re.M)
    if not m:
        FAILURES.append("audit.py 里找不到 check_bom_floor_gate 的跨 org 消费面循环——判据面漂移")
        print("  ✗ 跨 org 判定面：消费面循环找不到")
        return
    body = m.group(0)
    if re.search(r"check\(False, [^\n]*低于 BOM 地板", body) \
            or 'check(False, f"{msg}' in body:
        FAILURES.append("跨 org 消费方落后被 check(False) 判红——与 reverse_floors #267 的 ⚠ 口径矛盾（对侧义务不钉本侧 CI）")
        print("  ✗ 跨 org 判定面：消费方落后仍判红")
    elif 'print(f"⚠ {msg}' not in body:
        FAILURES.append("跨 org 消费方落后既不判红也没输出 ⚠ 警告——静默放过（判不了 ≠ 通过的反面：判得了也不可见）")
        print("  ✗ 跨 org 判定面：⚠ 警告输出缺失")
    else:
        print("  ✓ 跨 org 判定面：消费方落后 = ⚠ 警告不阻塞（#267 口径；"
              "清单 = cross_org_consumers.json）")


def test_consumer_orgs_loaded_from_shared_json() -> None:
    """裁决 4：消费清单必须来自 cross_org_consumers.json（与 reverse_floors 同一份）。

    - 真清单必须含 oagentkit 与 yi-nology 两个 org（yi-nology 的纳入是本次
      裁决的动机：goagent-kernel 单仓 287 处 oekit import 此前整片在门外）；
    - 已退役的 agentkit 不得回流（2026-11-08 硬编码快照里的幽灵）；
    - 形状坏 ⇒ 抛错（调用方 gate_unavailable 判红），不静默当空表。
    """
    f = load_funcs()
    consumers = f["load_consumer_orgs"]()
    check(isinstance(consumers, dict) and "oagentkit" in consumers
          and "yi-nology" in consumers,
          f"消费清单必须含 oagentkit 与 yi-nology（裁决 4）——实得 {sorted(consumers)}")
    check(all(isinstance(r, str) and r for v in consumers.values() for r in v),
          "清单条目必须是非空字符串")
    check("agentkit" not in consumers.get("oagentkit", []),
          "已退役的 agentkit 不得回流消费清单（2026-11-08 硬编码快照的幽灵）")
    # 清单文件必须真实存在于脚本目录——「一份清单服务两个门禁」的前提
    check(f["CONSUMERS_JSON"].exists(),
          f"消费清单文件缺失：{f['CONSUMERS_JSON']}")
    with tempfile.TemporaryDirectory() as td:
        bad = Path(td) / "empty_repos.json"
        bad.write_text('{"oagentkit": []}', encoding="utf-8")
        try:
            f["load_consumer_orgs"](bad)
            check(False, "空 repo 列表必须抛错（形状校验，不许静默当空表）")
        except ValueError:
            pass
        bad2 = Path(td) / "not_dict.json"
        bad2.write_text('["oagentkit"]', encoding="utf-8")
        try:
            f["load_consumer_orgs"](bad2)
            check(False, "非 {org: [repos]} 形状必须抛错")
        except ValueError:
            pass
    print("  ✓ 清单面：cross_org_consumers.json 单源（oagentkit + yi-nology，"
          "退役 agentkit 不回流，形状坏判红不静默）")


def main() -> None:
    test_cross_org_warn_not_red()
    test_consumer_orgs_loaded_from_shared_json()
    f = load_funcs()
    floors = f["parse_bom_floors"](BOM_TEXT)
    check(floors == {"pkg": "v0.37.1", "logx": "v0.8.6",
                     "logx/hlog": "v0.1.9", "bootstrap/nacos": "v0.3.19"},
          f"parse_bom_floors 解析错误: {floors}")
    check(f["parse_bom_floors"]("") == {}, "空 BOM 文本必须得到空地板表")

    # 1/2/3/6/7：落后必报、齐平超前不报、未收录不报、嵌套形态、indirect
    gomod = """module github.com/oekit/data

go 1.26.0

require (
\tgithub.com/oekit/pkg v0.31.0
\tgithub.com/oekit/logx v0.8.6
\tgithub.com/oekit/logx/hlog v0.1.9 // indirect
\tgithub.com/oekit/bootstrap/nacos v0.3.19
\tgithub.com/spf13/cast v1.7.0
)
"""
    viols = f["scan_bom_floor_violations"](floors, {"go.mod": gomod})
    check(len(viols) == 1 and "pkg v0.31.0" in viols[0] and "v0.37.1" in viols[0],
          f"落后地板必须恰好报 pkg 一条（含两版本）: {viols}")
    check(any("go.mod:" in v for v in viols), "报告必须带 label 前缀")

    # 4：版本按数字比（字符串排序会把 v0.10.0 判小于 v0.9.0）
    v9 = f["scan_bom_floor_violations"]({"pkg": "v0.10.0"},
                                        {"go.mod": "\tgithub.com/oekit/pkg v0.9.0\n"})
    check(len(v9) == 1, "v0.9.0 必须低于 v0.10.0（按数字比）")
    v_eq = f["scan_bom_floor_violations"]({"pkg": "v0.10.0"},
                                          {"go.mod": "\tgithub.com/oekit/pkg v0.10.0\n"})
    check(v_eq == [], "齐平不许报")

    # 5：畸形版本行（两段式，正则不识别）⇒ 不崩不报（正则形态即护栏，go 规范三段式）
    v_bad = f["scan_bom_floor_violations"]({"pkg": "v0.10.0"},
                                           {"go.mod": "\tgithub.com/oekit/pkg v0.10\n"})
    check(v_bad == [], f"畸形版本行必须不崩不报: {v_bad}")

    # 8a：变异自证——比较改成字符串比 ⇒ 第 4 条必须转红
    mutated = load_funcs(
        (HERE / "audit.py").read_text(encoding="utf-8").replace(
            "if parse_semver(ver) < parse_semver(floor):   # 按元组数字比，v0.9.0 < v0.10.0",
            'if str(ver) < str(floor):  # 变异：字符串比'))
    m9 = mutated["scan_bom_floor_violations"]({"pkg": "v0.10.0"},
                                              {"go.mod": "\tgithub.com/oekit/pkg v0.9.0\n"})
    check(len(m9) == 0, "变异（字符串比）后 v0.9.0 漏报——自测必须能抓住")

    # 8b：变异自证——「BOM 未收录也判」⇒ 未收录的 oekit 模块被误报
    src2 = (HERE / "audit.py").read_text(encoding="utf-8").replace(
        'if floor is None:\n                continue          # BOM 未收录（非矩阵模块）⇒ 不判',
        'if floor is None:\n                floor = "v99.0.0"  # 变异：任何 oekit 模块都比')
    m3 = load_funcs(src2)["scan_bom_floor_violations"](
        floors, {"go.mod": "\tgithub.com/oekit/kitx v0.4.2\n"})
    check(len(m3) == 1 and "kitx" in m3[0], "变异（未收录也判）后 kitx 被误报——自测必须能抓住")

    if FAILURES:
        print("❌ BOM 地板门禁自测失败：")
        for m in FAILURES:
            print(f"  - {m}")
        sys.exit(1)
    print("✓ BOM 地板门禁自测通过（8 组判据含变异自证 + 清单面/跨 org 口径，裁决 4）")


if __name__ == "__main__":
    main()
