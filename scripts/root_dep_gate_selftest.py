#!/usr/bin/env python3
"""root_dep_gate 自测——根模块第三方依赖棘轮的判据回归（合成夹具，零网络零 git）。

为什么要有这道自测：门禁红错了（假红）会卡全矩阵 audit；绿错了（假绿）会让
「B2 嵌套化收编后再长回根 go.mod 的重依赖树」无人察觉。两个方向都必须有
夹具钉死。

覆盖面：
  T1  干净：快照与基线一致 → 无 new 无 stale
  T2  新增直接第三方 require → new 点名（棘轮主判据）
  T3  基线残留（依赖已删）→ stale ⚠，不判红
  T4  oekit 矩阵内依赖（含 indirect）不入集合——dep_gate 管辖，不归本门禁
  T5  单行 require 形态识别
  T6  嵌套模块 go.mod 不扫（隔离正是目的）
  T7  heavy-watch：nacos-sdk 命中 KNOWN_HEAVY → ⚠ 带跟踪单，不判红
  T8  基线缺 repos 段 / JSON 损坏 → BaselineError（unreadable，判不了 ≠ 通过）
  T9  变异自证：干净夹具注入一条新增 ⇒ new 集合**恰好**是那一条

用法：python3 scripts/root_dep_gate_selftest.py
"""
from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import root_dep_gate as gate  # noqa: E402

FAILS: list[str] = []


def check(name: str, cond: bool, detail: str = "") -> None:
    if not cond:
        FAILS.append(f"{name}: {detail}")
        print(f"  ✗ {name} {detail}")
    else:
        print(f"  ✓ {name}")


def write_gomod(root: Path, repo: str, body: str) -> None:
    d = root / repo
    d.mkdir(parents=True, exist_ok=True)
    (d / "go.mod").write_text(body, encoding="utf-8")


GO_HERTZ = """module github.com/oekit/hertz

go 1.26.0

require (
\tgithub.com/cloudwego/hertz v0.10.6
\tgithub.com/oekit/pkg v0.67.0
)
"""

GO_NEW_HEAVY = GO_HERTZ.replace(
    "\tgithub.com/oekit/pkg v0.67.0\n",
    "\tgithub.com/oekit/pkg v0.67.0\n\tgithub.com/vmihailenco/msgpack/v5 v5.4.1\n")

GO_ONELINE = """module github.com/oekit/tiny

go 1.26.0

require github.com/foo/bar v1.2.3
"""

GO_OEKIT_ONLY = """module github.com/oekit/mid

go 1.26.0

require (
\tgithub.com/oekit/pkg v0.67.0
\tgithub.com/oekit/logx v0.14.0 // indirect
)
"""

GO_WITH_NACOS = GO_HERTZ.replace(
    "\tgithub.com/oekit/pkg v0.67.0\n",
    "\tgithub.com/oekit/pkg v0.67.0\n\tgithub.com/nacos-group/nacos-sdk-go/v2 v2.3.6\n")


def main() -> int:
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)

        # T1+T6: 干净 + 嵌套模块不扫
        write_gomod(root, "hertz", GO_HERTZ)
        write_gomod(root, "hertz/render", "module github.com/oekit/hertz/render\n\ngo 1.26.0\n\nrequire github.com/vmihailenco/msgpack/v5 v5.4.1\n")
        baseline = {"hertz": ["github.com/cloudwego/hertz"]}
        bp = root / "baseline.json"
        bp.write_text(json.dumps({"repos": baseline}), encoding="utf-8")
        r = gate.run(root, ["hertz"], baseline_path=bp)
        check("T1 干净无新增", r.new == [] and r.unreadable == [], str(r.new))
        # 嵌套的 msgpack 不入集合
        _, snap = gate.scan(root, ["hertz"])
        check("T6 嵌套模块不扫", snap.get("hertz") == ["github.com/cloudwego/hertz"], str(snap))

        # T2: 新增直接第三方 → new 点名
        write_gomod(root, "hertz", GO_NEW_HEAVY)
        r = gate.run(root, ["hertz"], baseline_path=bp)
        check("T2 新增判红", len(r.new) == 1 and "vmihailenco/msgpack" in r.new[0], str(r.new))
        check("T2 heavy-watch 命中", any("msgpack" in w for w in r.heavy_watch), str(r.heavy_watch))

        # T3: 基线残留 → stale（依赖已删；基线仍登记着它）
        write_gomod(root, "hertz", GO_HERTZ)
        bp_full = root / "baseline_full.json"
        bp_full.write_text(json.dumps({"repos": {"hertz": [
            "github.com/cloudwego/hertz", "github.com/vmihailenco/msgpack/v5"]}}), encoding="utf-8")
        r = gate.run(root, ["hertz"], baseline_path=bp_full)
        check("T3 删除依赖不判红", r.new == [], str(r.new))
        check("T3 残留报 stale", any("vmihailenco" in st for st in r.stale), str(r.stale))

        # T4: oekit 依赖（含 indirect）不入集合
        write_gomod(root, "mid", GO_OEKIT_ONLY)
        _, snap = gate.scan(root, ["mid"])
        check("T4 oekit 依赖不入集合", snap.get("mid") == [], str(snap))

        # T5: 单行 require
        write_gomod(root, "tiny", GO_ONELINE)
        _, snap = gate.scan(root, ["tiny"])
        check("T5 单行 require", snap.get("tiny") == ["github.com/foo/bar"], str(snap))

        # T7: nacos-sdk heavy-watch 带跟踪单
        write_gomod(root, "kx", GO_WITH_NACOS)
        _, snap = gate.scan(root, ["kx"])
        tracking = gate.heavy_matches("github.com/nacos-group/nacos-sdk-go/v2")
        check("T7 heavy 跟踪单", tracking is not None and "kitex#376" in tracking, str(tracking))

        # T8: 基线损坏 → unreadable
        bad = root / "bad.json"
        bad.write_text("{not json", encoding="utf-8")
        r = gate.run(root, ["hertz"], baseline_path=bad)
        check("T8 基线损坏判 unreadable", r.unreadable != [], str(r.unreadable))
        try:
            gate.load_baseline(bad)
            check("T8b load_baseline 抛 BaselineError", False, "没抛")
        except gate.BaselineError:
            check("T8b load_baseline 抛 BaselineError", True)

        # T9: 变异自证——干净夹具新增恰好一条
        write_gomod(root, "hertz", GO_NEW_HEAVY)
        r = gate.run(root, ["hertz"], baseline_path=bp)
        check("T9 变异恰好一条", len(r.new) == 1, str(r.new))

    print()
    if FAILS:
        print(f"✗ {len(FAILS)} 项失败")
        return 1
    print("✓ root_dep_gate_selftest 全绿")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
