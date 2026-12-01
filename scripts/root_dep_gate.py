#!/usr/bin/env python3
"""root_dep_gate——框架仓根 go.mod 第三方直接依赖棘轮门禁（matrix-tools#372）。

背景（2026-12-01 六路审计 R3）：B2 重依赖嵌套化（wave-2/3）治了存量但没有
防复发门禁——任何 PR 给框架仓根 go.mod 加回 nacos-sdk/msgpack/otel 类重依赖
树，audit 不会红。hertz 曾以根模块身份背 nacos-sdk 全家桶（生产构建图零
引用）、msgpack/opentracing/otel 各只 1 文件在用。

**棘轮口径（同 code_pattern_gate）**：基线
scripts/root_dep_baseline.json 登记各仓根 go.mod 当前的直接第三方 require
集合（即今天的真相）；本门禁只对**不在基线里**的新增 require 判红。删依赖
是好消息——基线残留条目只 ⚠（stale），燃尽即删条目。

判定口径：
- 只看**根模块** go.mod 的直接 require（非 `// indirect`）；
- 只登记**第三方**（模块路径不以 github.com/oekit/ 开头）——矩阵内依赖由
  dep_gate / align_floors 管辖，不归本门禁；
- 嵌套模块（子目录自己的 go.mod）不扫——重依赖隔离在嵌套正是目的；
- KNOWN_HEAVY（nacos-sdk/msgpack/opentracing/obs-opentelemetry 等）：命中
  且在基线里 → ⚠ 观察项（带跟踪 issue），不判红——kitex 根的 nacos-sdk
  有挂账单（kitex#376），棘轮防新增、燃尽靠挂账单推进。
"""

from __future__ import annotations

import json
import re
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASELINE_PATH = HERE / "root_dep_baseline.json"

OEKIT_PREFIX = "github.com/oekit/"

# 已知重依赖树模式（⚠ 观察级；命中基线条目即报，供燃尽跟踪）。
# 每条带 tracking issue——⚠ 的出口是挂账单燃尽，不是门禁红。
KNOWN_HEAVY: list[tuple[str, str]] = [
    ("github.com/nacos-group/nacos-sdk-go", "kitex#376（nacos 缝）"),
    ("github.com/vmihailenco/msgpack", "hertz#430（已嵌套化，残留即异常）"),
    ("github.com/opentracing", "hertz#430（已嵌套化，残留即异常）"),
    ("github.com/hertz-contrib/obs-opentelemetry", "hertz#430（已嵌套化，残留即异常）"),
]

_REQUIRE_RE = re.compile(r'^\s*([A-Za-z0-9._/-]+\.[A-Za-z]+/[A-Za-z0-9._/-]+)\s+v[\w.\-+]+')


class BaselineError(Exception):
    pass


@dataclass
class ScanResult:
    unreadable: list[str] = field(default_factory=list)
    new: list[str] = field(default_factory=list)      # "repo: module（新增直接第三方依赖）"
    stale: list[str] = field(default_factory=list)    # 基线残留（依赖已删）
    heavy_watch: list[str] = field(default_factory=list)
    total: int = 0
    by_repo: Counter = field(default_factory=Counter)


def load_baseline(path: Path | None = None) -> dict[str, list[str]]:
    p = Path(path) if path else BASELINE_PATH
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except FileNotFoundError as e:
        raise BaselineError(f"基线不存在：{p}") from e
    except json.JSONDecodeError as e:
        raise BaselineError(f"基线 JSON 损坏：{p}: {e}") from e
    repos = data.get("repos")
    if not isinstance(repos, dict):
        raise BaselineError(f"基线缺 repos 段：{p}")
    for repo, mods in repos.items():
        if not isinstance(mods, list) or not all(isinstance(m, str) for m in mods):
            raise BaselineError(f"基线 repos.{repo} 不是字符串列表：{p}")
    return repos


def direct_third_party(root_go_mod: Path) -> list[str] | None:
    """解析根 go.mod 的直接第三方 require（非 indirect、非 oekit）。

    读不了返回 None（unreadable），空 require 块返回 []。
    """
    try:
        text = root_go_mod.read_text(encoding="utf-8")
    except OSError:
        return None
    mods: list[str] = []
    in_require = False
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("require ("):
            in_require = True
            continue
        if in_require and stripped == ")":
            in_require = False
            continue
        if not in_require:
            # 单行 require 形态：require foo/bar v1.2.3
            if stripped.startswith("require "):
                m = _REQUIRE_RE.match(stripped[len("require "):])
                if m and not stripped.endswith("// indirect") and not m.group(1).startswith(OEKIT_PREFIX):
                    mods.append(m.group(1))
            continue
        if "// indirect" in stripped or not stripped:
            continue
        m = _REQUIRE_RE.match(stripped)
        if m and not m.group(1).startswith(OEKIT_PREFIX):
            mods.append(m.group(1))
    return sorted(set(mods))


def heavy_matches(module: str) -> str | None:
    for pattern, tracking in KNOWN_HEAVY:
        if module.startswith(pattern):
            return tracking
    return None


def scan(base: Path, repos: list[str]) -> tuple[ScanResult, dict[str, list[str]]]:
    """扫描 → 「当前直接第三方集合」快照 + heavy 观察项（**不做基线比对**）。

    基线比对只发生在 run()（基线路径是 run 的参数）——否则测试夹具会撞上
    生产基线（fixture 的 msgpack 恰在真基线里 ⇒ new 恒空，T2/T9 假绿实锤）。
    """
    result = ScanResult()
    snapshot: dict[str, list[str]] = {}
    for repo in repos:
        mods = direct_third_party(Path(base) / repo / "go.mod")
        if mods is None:
            result.unreadable.append(f"{repo}/go.mod 读不了")
            continue
        snapshot[repo] = mods
        for m in mods:
            tracking = heavy_matches(m)
            if tracking:
                result.heavy_watch.append(f"{repo}: {m} → 燃尽跟踪 {tracking}")
    return result, snapshot


def apply_baseline_stale(snapshot: dict[str, list[str]],
                         baseline: dict[str, list[str]]) -> list[str]:
    """残留 = 基线登记着、但当前快照已无该依赖。

    只对**本次扫描到的仓**判残留（快照里没有 repo 键 = 没扫到/读不了，
    不能把它的基线条目当失效——同 code_pattern_gate「部分检出时基线失配
    只是不扫描的噪音」口径，make audit 传全量 MODULES 时两者自然一致）。
    """
    stale: list[str] = []
    for repo, mods in baseline.items():
        if repo not in snapshot:
            continue
        live = set(snapshot[repo])
        for m in mods:
            if m not in live:
                stale.append(f"{repo}: {m}")
    return stale


def run(base: Path, repos: list[str], baseline_path: Path | None = None) -> ScanResult:
    """audit 入口：扫描 + 基线比对（同 code_pattern_gate.run 形态）。"""
    result, snapshot = scan(Path(base), repos)
    try:
        baseline = load_baseline(baseline_path)
    except BaselineError as e:
        result.unreadable.append(str(e))
        return result
    if result.unreadable:
        return result
    for repo in repos:
        known = set(baseline.get(repo, []))
        for m in snapshot.get(repo, []):
            if m not in known:
                result.new.append(f"{repo}: {m}（根 go.mod 新增直接第三方依赖——"
                                  f"重依赖应拆嵌套模块；确属根定位必需则登记基线并写理由）")
                result.by_repo[repo] += 1
    result.stale = apply_baseline_stale(snapshot, baseline)
    result.total = len(result.new)
    return result


def main() -> int:  # pragma: no cover —— standalone 跑法：python3 scripts/root_dep_gate.py <base>
    import sys
    base = Path(sys.argv[1] if len(sys.argv) > 1 else ".")
    repos = [p.name for p in sorted(base.iterdir()) if (p / "go.mod").exists()]
    result = run(base, repos)
    for u in result.unreadable:
        print(f"unreadable: {u}")
    for n in result.new:
        print(f"NEW: {n}")
    for w in result.heavy_watch:
        print(f"heavy-watch: {w}")
    for st in result.stale:
        print(f"stale(可删): {st}")
    return 1 if (result.unreadable or result.new) else 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
