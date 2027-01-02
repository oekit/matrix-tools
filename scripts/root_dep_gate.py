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

import datetime
import json
import re
import subprocess
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASELINE_PATH = HERE / "root_dep_baseline.json"

OEKIT_PREFIX = "github.com/oekit/"

# 残留条目的观察期（天）——matrix-tools#395。
#
# 为什么要有观察期而不是「删了依赖立刻判红」：基线清理要与依赖删除**同步**，
# 但删依赖的 PR 与清基线的 PR 落在不同仓（矩阵仓 vs 治理仓 matrix-tools）⇒
# 短暂不一致是常态，观察期给这段窗口留出余地。
#
# 为什么观察期到了必须判红：残留条目留在基线里 = 那些重依赖被**永久豁免**
# （实测：把 hertz 的 msgpack / opentracing 加回根 go.mod，棘轮不判红——因为它们
# 已从根 go.mod 删除，却仍躺在基线里）⇒ 燃尽即删，且超期不删就红。
STALE_GRACE_DAYS = 14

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
    stale_overdue: list[str] = field(default_factory=list)  # 残留且已超观察期（判红）
    stale_undetermined: list[str] = field(default_factory=list)  # 残留但首次发现日不可考
    heavy_watch: list[str] = field(default_factory=list)
    total: int = 0
    by_repo: Counter = field(default_factory=Counter)


def load_baseline(path: Path | None = None) -> dict[str, list[str]]:
    """读基线 ⇒ repos 段（仓 → 直接第三方模块路径列表）。

    另读可选的 stale_grace_days（残留观察期，天）与 stale_since（残留首次发现日）。
    缺省值：观察期 = STALE_GRACE_DAYS；未记日期的残留按「首次发现 = 今日」起算。
    """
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


def stale_grace_days(path: Path | None = None) -> int:
    """残留观察期（天）。基线里可写 stale_grace_days 覆盖默认。"""
    p = Path(path) if path else BASELINE_PATH
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return STALE_GRACE_DAYS
    v = data.get("stale_grace_days")
    if isinstance(v, int) and v >= 0:
        return v
    return STALE_GRACE_DAYS


def stale_since_map(path: Path | None = None) -> dict[str, str]:
    """残留首次发现日 ⇒ {"repo: module": "YYYY-MM-DD"}。未登记 ⇒ 空。"""
    p = Path(path) if path else BASELINE_PATH
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    m = data.get("stale_since")
    if not isinstance(m, dict):
        return {}
    return {k: v for k, v in m.items() if isinstance(v, str)}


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


def _git_removal_date(base: Path, repo: str, module: str) -> str | None:
    """这个依赖从该仓**根 go.mod** 里被移除是哪天（git 历史事实）。

    这是「残留首次发现日」的**可推导**来源：残留条目的本质是「依赖已删、
    基线没跟上」，而「依赖何时被删」在 git 历史里有确定答案 ⇒ 不必靠人手工
    登记 stale_since，观察期才有牙齿（否则「未登记 ⇒ 从今天起算」= 永不起算）。
    读不到（仓不是 git 仓 / 历史里根本没出现过该依赖 / 浅克隆）⇒ 返回 None，
    由调用方按「判不了」处理（明确标注，不静默放过）。
    """
    try:
        r = subprocess.run(
            ["git", "-C", str(Path(base) / repo), "log", "-1",
             "--format=%cs", "-S", module, "--", "go.mod"],
            capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.SubprocessError):
        return None
    if r.returncode != 0:
        return None
    lines = [x.strip() for x in (r.stdout or "").splitlines() if x.strip()]
    if not lines:
        return None
    try:
        datetime.date.fromisoformat(lines[0])
    except ValueError:
        return None
    return lines[0]


def stale_first_seen(base: Path, repo: str, module: str,
                     since_map: dict[str, str]) -> tuple[str | None, str]:
    """残留首次发现日 ⇒ (日期, 来源说明)。取不到返回 (None, 原因)。"""
    key = f"{repo}: {module}"
    if key in since_map:
        return since_map[key], "基线登记（stale_since）"
    d = _git_removal_date(base, repo, module)
    if d:
        return d, "git 历史（根 go.mod 移除该依赖的提交日）"
    return None, "不可考（无 stale_since 登记，且 git 历史读不到移除日）"


def audit_issues(result: ScanResult) -> list[str]:
    """判红清单：unreadable / new / stale_overdue。

    **单一出口**（matrix-tools#395 续）：audit.py 必须经由本函数取判红项——
    此前它只把 unreadable 与 new 收进 issues，stale_overdue 仅打印 ⇒
    新判据「有牙齿」却**接不进退出码**（判据写了但门禁不红 = 没有牙齿）。
    """
    probs: list[str] = []
    probs.extend(result.unreadable)
    probs.extend(result.new)
    probs.extend(result.stale_overdue)
    return probs


def run(base: Path, repos: list[str], baseline_path: Path | None = None,
        today: str | None = None) -> ScanResult:
    """audit 入口：扫描 + 基线比对（同 code_pattern_gate.run 形态）。

    残留（基线有、当前根 go.mod 已无）**超观察期即判红**（#395）：
    残留条目留在基线里 = 那些重依赖被永久豁免 ⇒ 必须燃尽即删。
    """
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
    # 残留超观察期 ⇒ 判红（#395：残留不清理 ⇒ 重依赖永久豁免）
    grace = stale_grace_days(baseline_path)
    since_map = stale_since_map(baseline_path)
    today = today or datetime.date.today().isoformat()
    for st in result.stale:
        repo, _, module = st.partition(": ")
        first, origin = stale_first_seen(Path(base), repo, module, since_map)
        if first is None:
            # 首次发现日不可考 ⇒ **明确标注**（判不了 ≠ 通过），但本条不判红
            # （把「读不到」直接判红 = 假红，门禁的头号死法）。
            # 修法：在基线 stale_since 里手工登记首次发现日。
            result.stale_undetermined.append(f"{st}（{origin}——"
                                              f"请在基线 stale_since 里登记首次发现日）")
            continue
        try:
            d0 = datetime.date.fromisoformat(first)
            d1 = datetime.date.fromisoformat(today)
        except ValueError:
            result.stale_undetermined.append(f"{st}（首次发现日 {first} 形态非法——"
                                              f"应为 YYYY-MM-DD）")
            continue
        age = (d1 - d0).days
        if age > grace:
            result.stale_overdue.append(f"{st}（残留已 {age} 天 > 观察期 {grace} 天"
                                        f"（首次发现日 {first}，来源：{origin}）——"
                                        f"燃尽即删：删掉这条基线条目）")
    result.total = len(result.new) + len(result.stale_overdue)
    return result


def main() -> int:  # pragma: no cover —— standalone 跑法：python3 scripts/root_dep_gate.py <base>
    import sys
    base = Path(sys.argv[1] if len(sys.argv) > 1 else ".")
    # 按**归属**取仓（matrix-tools#396）：共享多 org 工作区下，BASE 里同时躺着
    # oagentkit / yi-nology 的克隆 ⇒ 逐个目录扫会把外来仓的第三方依赖全判成
    # 「新增直接第三方依赖」（实测 200+ 条假红）。⇒ 只扫属于本矩阵域的仓。
    import sys as _sys
    _sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    from matrix_scope import canonical_matrix_dirs
    from matrix import NON_MATRIX_ROOTS, FROZEN_ROOTS
    repos = [p.name for p in canonical_matrix_dirs(Path(base))
             if p.name not in NON_MATRIX_ROOTS and p.name not in FROZEN_ROOTS]
    result = run(base, repos)
    for u in result.unreadable:
        print(f"unreadable: {u}")
    for n in result.new:
        print(f"NEW: {n}")
    for w in result.heavy_watch:
        print(f"heavy-watch: {w}")
    for st in result.stale:
        print(f"stale(可删): {st}")
    for st in result.stale_undetermined:
        print(f"stale(首次发现日不可考): {st}")
    for st in result.stale_overdue:
        print(f"STALE-OVERDUE: {st}")
    return 1 if (result.unreadable or result.new or result.stale_overdue) else 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
