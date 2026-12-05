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
  T10 残留超观察期 → stale_overdue 判红（#395：残留不清理 = 重依赖永久豁免）
  T11 残留未记首次发现日 → 只报 stale 不判红（观察期从发现起算）
  T12 残留在观察期内 → 只报 stale 不判红
  T13 变异自证：短路「残留超期判红」⇒ T10 必须从红转绿（该判据真在起作用）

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

        # T10/T11/T12: 残留观察期（#395）
        #   残留 = 基线登记着、当前根 go.mod 已无该依赖。
        #   未记首次发现日 ⇒ 观察期从本次发现起算 ⇒ 只报 stale，不判红。
        #   记了且超期 ⇒ 判红（燃尽即删才有牙齿）。
        write_gomod(root, "hertz", GO_HERTZ)
        bp_stale = root / "baseline_stale.json"
        bp_stale.write_text(json.dumps({
            "repos": {"hertz": ["github.com/cloudwego/hertz",
                                "github.com/vmihailenco/msgpack/v5"]},
            "stale_grace_days": 14,
            "stale_since": {"hertz: github.com/vmihailenco/msgpack/v5": "2026-11-01"},
        }), encoding="utf-8")
        r = gate.run(root, ["hertz"], baseline_path=bp_stale, today="2026-12-06")
        check("T10 残留超观察期判红", len(r.stale_overdue) == 1, str(r.stale_overdue))
        check("T10b 超期残留点名模块",
              any("vmihailenco" in x for x in r.stale_overdue), str(r.stale_overdue))
        check("T10c 超期残留计入 total", r.total >= 1, str(r.total))

        bp_nodate = root / "baseline_nodate.json"
        bp_nodate.write_text(json.dumps({
            "repos": {"hertz": ["github.com/cloudwego/hertz",
                                "github.com/vmihailenco/msgpack/v5"]},
            "stale_grace_days": 14,
        }), encoding="utf-8")
        r = gate.run(root, ["hertz"], baseline_path=bp_nodate, today="2026-12-06")
        check("T11 残留未记日期只报 stale",
              any("vmihailenco" in x for x in r.stale) and r.stale_overdue == [],
              str(r.stale) + str(r.stale_overdue))
        # T11b: 首次发现日不可考 ⇒ **明确标注**（不许静默放过），但不判红
        #   （「读不到」直接判红 = 假红；静默放过 = 盲区）。
        check("T11b 首次发现日不可考被明确标注",
              any("vmihailenco" in x for x in r.stale_undetermined),
              str(r.stale_undetermined))

        bp_recent = root / "baseline_recent.json"
        bp_recent.write_text(json.dumps({
            "repos": {"hertz": ["github.com/cloudwego/hertz",
                                "github.com/vmihailenco/msgpack/v5"]},
            "stale_grace_days": 14,
            "stale_since": {"hertz: github.com/vmihailenco/msgpack/v5": "2026-12-01"},
        }), encoding="utf-8")
        r = gate.run(root, ["hertz"], baseline_path=bp_recent, today="2026-12-06")
        check("T12 观察期内残留不判红",
              any("vmihailenco" in x for x in r.stale) and r.stale_overdue == [],
              str(r.stale) + str(r.stale_overdue))

        # T13: 变异自证——短路「残留超期判红」⇒ T10 必须从红转绿
        orig_run = gate.run

        def mutated_run(base_dir, repos, baseline_path=None, today=None):
            res = orig_run(base_dir, repos, baseline_path, today)
            res.stale_overdue = []
            res.total = len(res.new)
            return res

        gate.run = mutated_run
        try:
            r = gate.run(root, ["hertz"], baseline_path=bp_stale, today="2026-12-06")
            check("T13 变异后残留超期不再判红", r.stale_overdue == [], str(r.stale_overdue))
        finally:
            gate.run = orig_run
        r = gate.run(root, ["hertz"], baseline_path=bp_stale, today="2026-12-06")
        check("T13b 变异撤销后恢复判红（判据有牙齿）", len(r.stale_overdue) == 1,
              str(r.stale_overdue))

        # T14: 首次发现日**从 git 历史推导**（matrix-tools#395 续）
        #   真实场景：依赖被删（git 历史有提交日）但基线没跟上 ⇒ 观察期必须
        #   从「删除那天」起算，而不是「今天起算」——否则未手工登记 stale_since
        #   时观察期永远不触发（判据没有牙齿）。
        import os
        import subprocess

        grepo = root / "gitrepo"
        grepo.mkdir(parents=True, exist_ok=True)
        subprocess.run(["git", "init", "-q"], cwd=grepo, check=True,
                       capture_output=True)
        subprocess.run(["git", "config", "user.email", "t@t"], cwd=grepo, check=True)
        subprocess.run(["git", "config", "user.name", "t"], cwd=grepo, check=True)
        (grepo / "go.mod").write_text(GO_NEW_HEAVY, encoding="utf-8")
        _env = dict(os.environ)
        _env["GIT_AUTHOR_DATE"] = "2026-11-01T00:00:00+0000"
        _env["GIT_COMMITTER_DATE"] = "2026-11-01T00:00:00+0000"
        subprocess.run(["git", "add", "-A"], cwd=grepo, check=True,
                       capture_output=True)
        subprocess.run(["git", "commit", "-q", "-m", "add msgpack"], cwd=grepo,
                       check=True, capture_output=True, env=_env)
        (grepo / "go.mod").write_text(GO_HERTZ, encoding="utf-8")
        _env2 = dict(os.environ)
        _env2["GIT_AUTHOR_DATE"] = "2026-11-02T00:00:00+0000"
        _env2["GIT_COMMITTER_DATE"] = "2026-11-02T00:00:00+0000"
        subprocess.run(["git", "add", "-A"], cwd=grepo, check=True,
                       capture_output=True)
        subprocess.run(["git", "commit", "-q", "-m", "remove msgpack"], cwd=grepo,
                       check=True, capture_output=True, env=_env2)
        bp_git = root / "baseline_git.json"
        bp_git.write_text(json.dumps({
            "repos": {"gitrepo": ["github.com/cloudwego/hertz",
                                  "github.com/vmihailenco/msgpack/v5"]},
            "stale_grace_days": 14,
        }), encoding="utf-8")
        r = gate.run(root, ["gitrepo"], baseline_path=bp_git, today="2026-12-06")
        check("T14 首次发现日从 git 历史推导",
              any("2026-11-02" in x for x in r.stale_overdue),
              str(r.stale_overdue))
        check("T14b 推导口径下超期残留判红", len(r.stale_overdue) == 1,
              str(r.stale_overdue))
        check("T14c git 推导时不再标「不可考」", r.stale_undetermined == [],
              str(r.stale_undetermined))

        # T15: 判红项单一出口（audit_issues）——stale_overdue 必须进得去
        #   （matrix-tools#395 续：此前 audit.py 只收 unreadable/new ⇒
        #   新判据「有牙齿」却接不进退出码 = 没有牙齿）。
        _r15 = gate.run(root, ["gitrepo"], baseline_path=bp_git, today="2026-12-06")
        _issues = gate.audit_issues(_r15)
        check("T15 stale_overdue 进 audit_issues",
              any("vmihailenco" in x for x in _issues), str(_issues))
        _r15b = gate.run(root, ["hertz"], baseline_path=bp_nodate, today="2026-12-06")
        check("T15b 不可考残留不进判红清单（不假红）",
              not any("vmihailenco" in x for x in gate.audit_issues(_r15b)),
              str(gate.audit_issues(_r15b)))

        # T16: 变异自证——从 audit_issues 里摘掉 stale_overdue ⇒ T15 必须转绿
        _orig_ai = gate.audit_issues

        def mutated_ai(result):
            return [x for x in _orig_ai(result) if "vmihailenco" not in x]

        gate.audit_issues = mutated_ai
        try:
            check("T16 变异后 stale_overdue 不再进判红清单",
                  not any("vmihailenco" in x for x in gate.audit_issues(_r15)))
        finally:
            gate.audit_issues = _orig_ai
        check("T16b 变异撤销后恢复（判据有牙齿）",
              any("vmihailenco" in x for x in gate.audit_issues(_r15)))

    print()
    if FAILS:
        print(f"✗ {len(FAILS)} 项失败")
        return 1
    print("✓ root_dep_gate_selftest 全绿")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
