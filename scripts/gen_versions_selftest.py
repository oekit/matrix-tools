#!/usr/bin/env python3
"""gen_versions 的自测：嵌套 CHANGELOG 扫全深度 + 完整子路径前缀（改造C）
+ 读不到仓必须告警（改造D）。

**这个文件防什么**

1. **改造C：嵌套 CHANGELOG 只扫一层 ⇒ 深度 4 的 kitexotel 脱离判据**
   （实测 `glob("*/go.mod")` 只给一层、`glob("**/go.mod")` 才给到
   `observability/tracing/instrumentation/kitexotel`）⇒ 它的独立 CHANGELOG
   一条 breaking 都进不了索引。

2. **改造C：版本号前缀必须是「相对仓根的完整子路径」**
   （旧写法用 `sub.name` 只取最后一段 ⇒ 与嵌套 tag 前缀
   `observability/tracing/instrumentation/kitexotel/v0.7.7` 对不上；
   版本头归一时也会把完整子路径截成最后一段）。

3. **改造C：站点 nested 条目自带 breakingIndex**（嵌套的 breaking 不再只能
   在宿主仓里找）。

4. **改造D：读不到仓/读不到依赖 ⇒ 明确告警**（不许静默消失、静默变空）。

**变异自证（--mutate）**：把实现**改回旧写法**（源码级替换 → 临时目录里
加载变异体）⇒ 对应用例必须**精确转红**。

**无副作用、不联网**：全部在临时目录里造 fixture 仓（`git init` + commit +
tag；「远端」用本地 bare 仓当 origin，fetch 不出网）。

用法：
  python3 scripts/gen_versions_selftest.py             # 正常模式
  python3 scripts/gen_versions_selftest.py --mutate     # 变异自证
"""
from __future__ import annotations

import contextlib
import importlib.util
import io
import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))

import gen_versions  # noqa: E402

# 用例级结果收集（供 --mutate 比对「精确转红集合」）
_RESULTS: dict[str, bool] = {}
_FAILURES: list[str] = []

DEEP = "a/b/c/d"          # 深度 4 的嵌套模块（真实形态：observability/tracing/instrumentation/kitexotel）
NESTED_TAG = f"{DEEP}/v0.1.1"   # 嵌套自身条目版本（v0.1.0 首版按 #343 不计 breaking）


def _record(cid: str, good: bool, msg: str = "") -> bool:
    _RESULTS[cid] = good
    if not good and msg:
        _FAILURES.append(msg)
    return good


def git(repo: Path, *args: str) -> str:
    r = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True)
    if r.returncode != 0:
        raise AssertionError(f"git {' '.join(args)} 失败：{r.stderr.strip()[:200]}")
    return r.stdout.strip()


def make_repo(root: Path, name: str = "demo", *, with_deep: bool = True) -> Path:
    """造一个含**深度 4 嵌套模块**的 fixture 仓（带自己的 go.mod + CHANGELOG）。

    ⚠️ 必须写 README.md：`matrix.repo_dir` 用「go.mod 或 README.md 存在」
    判定「这个目录就是个仓」⇒ 认不出夹具时后续判据会静默失效。
    """
    d = root / name
    d.mkdir(parents=True, exist_ok=True)
    git(d, "init", "-q", "-b", "main")
    git(d, "config", "user.email", "selftest@example.invalid")
    git(d, "config", "user.name", "selftest")
    (d / "go.mod").write_text("module example.invalid/demo\n\ngo 1.24.0\n",
                              encoding="utf-8")
    (d / "README.md").write_text("# fixture\n", encoding="utf-8")
    # ⚠️ 版本节引用的 tag 必须**真的打**（#331 起未打 tag 的版本节不进索引）；
    #    嵌套自身条目放 v0.1.1（#343 起嵌套首版 v0.1.0 不计 breaking）
    (d / "CHANGELOG.md").write_text(
        "# Changelog\n\n"
        "## [v0.2.0] — 2026-11-01\n\n"
        "### Breaking\n"
        "- **根模块破坏**：Foo 签名改了\n\n"
        f"## [{DEEP}/v0.2.0] — 2026-11-01\n\n"
        "### Breaking\n"
        "- **宿主仓里的嵌套段破坏**：Bar 路径变了\n",
        encoding="utf-8")
    if with_deep:
        sub = d / DEEP
        sub.mkdir(parents=True, exist_ok=True)
        (sub / "go.mod").write_text(
            f"module example.invalid/demo/{DEEP}\n\ngo 1.26.0\n", encoding="utf-8")
        (sub / "CHANGELOG.md").write_text(
            "# Changelog\n\n"
            "## [v0.1.1] — 2026-11-01\n\n"
            "### Breaking\n"
            "- **嵌套自己的破坏**：Baz 没了\n",
            encoding="utf-8")
    git(d, "add", "-A")
    git(d, "commit", "-q", "-m", "init")
    git(d, "tag", "v0.1.0")
    git(d, "tag", "v0.2.0")
    if with_deep:
        git(d, "tag", f"{DEEP}/v0.1.0")
        git(d, "tag", f"{DEEP}/v0.1.1")
        git(d, "tag", f"{DEEP}/v0.2.0")
    return d


def make_origin(root: Path, src: Path) -> Path:
    """本地 bare 仓当 origin（不出网）。"""
    origin = root / "origin.git"
    subprocess.run(["git", "init", "-q", "--bare", str(origin)], check=True)
    git(src, "remote", "add", "origin", str(origin))
    git(src, "push", "-q", "origin", "main", "--tags")
    return origin


@contextlib.contextmanager
def _base_at(mod, base: str):
    """把 mod.BASE 指向临时根（让 repo_dir 能定位夹具仓）。"""
    orig = mod.BASE
    mod.BASE = base
    try:
        yield
    finally:
        mod.BASE = orig


@contextlib.contextmanager
def _patched(mod, **attrs):
    """临时替换模块属性（用例里避开网络）。"""
    old = {k: getattr(mod, k) for k in attrs}
    for k, v in attrs.items():
        setattr(mod, k, v)
    try:
        yield
    finally:
        for k, v in old.items():
            setattr(mod, k, v)


def _versions(items) -> list[str]:
    return [it["version"] for it in items]


# ── 改造C：深度 + 完整子路径前缀 ──────────────────────────────────────────
def case_C1_nested_changelog_any_depth(gv=gen_versions) -> None:
    """**改造C 牙齿**：深度 4 的嵌套模块的**独立 CHANGELOG** 必须进索引。

    旧写法（`glob("*/go.mod")` 只扫一层）⇒ 这条根本收不到 ⇒ 必须转红。
    """
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        make_repo(root)
        with _base_at(gv, str(root)):
            items = gv.breaking_index("demo")
        vers = _versions(items)
        ok = f"{DEEP}/v0.1.1" in vers
        _record("C1", ok,
                f"深度 4 嵌套模块的独立 CHANGELOG 必须进索引，实得 {vers}")
        # 宿主仓 CHANGELOG 里的嵌套段也要在（版本头带**完整子路径**）
        ok2 = f"{DEEP}/v0.2.0" in vers
        _record("C2", ok2,
                f"版本头里的完整子路径不得被截成最后一段，实得 {vers}")


def case_C2_nested_prefix_is_full_subpath(gv=gen_versions) -> None:
    """**改造C 牙齿**：嵌套 CHANGELOG 的版本号前缀 = **相对仓根的完整子路径**。

    旧写法用 `sub.name`（只取最后一段）⇒ 变成 "d/v0.1.0" ⇒ 与嵌套 tag
    前缀对不上 ⇒ 必须转红。
    """
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        make_repo(root)
        with _base_at(gv, str(root)):
            items = gv.breaking_index("demo")
        vers = _versions(items)
        ok = f"{DEEP}/v0.1.1" in vers and "d/v0.1.1" not in vers
        _record("C3", ok,
                f"嵌套条目的前缀必须是完整子路径（{DEEP}/v0.1.1），实得 {vers}")


def case_C3_split_by_module(gv=gen_versions) -> None:
    """条目按**模块**拆开：根模块一条、嵌套模块一条（互不串门）。"""
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        make_repo(root)
        with _base_at(gv, str(root)):
            by = gv.breaking_index_by_module("demo")
        root_vers = _versions(by.get("", []))
        deep_vers = _versions(by.get(DEEP, []))
        ok = root_vers == ["v0.2.0"] and deep_vers == [f"{DEEP}/v0.2.0", f"{DEEP}/v0.1.1"]
        _record("C4", ok,
                f"按模块拆分必须干净：根={root_vers} 嵌套={deep_vers}")


def case_C4_site_nested_entry_has_breaking_index(gv=gen_versions) -> None:
    """**改造C**：站点 nested 条目自带 breakingIndex（嵌套的 breaking 不再
    只在宿主仓里找得到）。

    需要一个「远端」⇒ 用本地 bare 仓当 origin（不出网）。
    """
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        src = make_repo(root)
        make_origin(root, src)
        with _base_at(gv, str(root)):
            nested = gv.nested_versions("demo")
        ok_shape = bool(nested) and "breakingIndex" in nested[0]
        _record("C5", ok_shape,
                f"nested 条目必须带 breakingIndex，实得键集合 "
                f"{sorted(nested[0].keys()) if nested else '（无嵌套条目）'}")
        if not nested:
            return
        vers = _versions(nested[0]["breakingIndex"])
        ok_content = f"{DEEP}/v0.1.1" in vers and "v0.2.0" not in vers
        _record("C6", ok_content,
                f"nested 条目的 breakingIndex 必须是**该嵌套模块自己的**条目，"
                f"实得 {vers}")


def case_C5_module_level_breaking_index_keeps_full_set(gv=gen_versions) -> None:
    """模块级 breakingIndex 仍是**全量集合**（根 + 嵌套）。

    ⚠️ 这是与 audit 的**双向逐条比对**门禁（`check_breaking_index`）的契约：
    产物里的模块级 breakingIndex 必须与 `breaking_index(repo)` **逐条一致**
    ⇒ 少一条就报「漏收」。按模块拆开的视图请用 nested 条目与
    `breaking_index_by_module`。
    """
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        src = make_repo(root)
        make_origin(root, src)
        with _base_at(gv, str(root)), _patched(
                gv, MODULES=["demo"],
                latest_version=lambda r: "v0.2.0"):
            data = gv.build()
            live = gv.breaking_index("demo")
        mod_entry = data["modules"][0]
        idx = _versions(mod_entry["breakingIndex"])
        live_vers = _versions(live)
        ok = sorted(idx) == sorted(live_vers)
        _record("C7", ok,
                f"模块级 breakingIndex 必须与 breaking_index(repo) 逐条一致"
                f"（audit 双向门禁口径），实得产物={idx} 解析器={live_vers}")
        ok_all = set(idx) == {"v0.2.0", f"{DEEP}/v0.2.0", f"{DEEP}/v0.1.1"}
        _record("C8", ok_all, f"模块级 breakingIndex 应含根 + 嵌套全部条目，实得 {idx}")


# ── 改造D：读不到 ⇒ 明确告警 ─────────────────────────────────────────────
def case_D1_missing_repo_warns(gv=gen_versions) -> None:
    """读不到仓 ⇒ **必须告警**（不许静默从产物里消失）。"""
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        err = io.StringIO()
        with _base_at(gv, str(root)), _patched(gv, MODULES=["ghost"]), \
                contextlib.redirect_stderr(err):
            data = gv.build()
        out = err.getvalue()
        ok = "ghost" in out and "⚠️" in out
        _record("D1", ok, f"读不到仓必须告警（点名仓库 + ⚠️），实得 stderr={out[:200]!r}")
        _record("D2", data["modules"] == [], "读不到的模块不得出现在产物里")


def case_D2_deps_read_failure_warns(gv=gen_versions) -> None:
    """依赖读不到 ⇒ 必须告警「不是零依赖」（不许静默 deps=[]）。"""
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        # 只有 README.md、没有 go.mod ⇒ repo_dir 认得出它，但 sibling_deps 读不到
        d = root / "demo"
        d.mkdir()
        (d / "README.md").write_text("# fixture\n", encoding="utf-8")
        err = io.StringIO()
        with _base_at(gv, str(root)), _patched(
                gv, MODULES=["demo"],
                latest_version=lambda r: "v0.1.0",
                nested_versions=lambda r, breaking_by_module=None: []), \
                contextlib.redirect_stderr(err):
            gv.build()
        out = err.getvalue()
        # 判据必须点名**依赖**这一路（不能被别的告警——如 #331 起远端 tag
        # 读不到的「门禁不启用」提示——顶替；实测宽判据漏掉静默置空变异）
        ok = "demo" in out and "⚠️" in out and ("依赖读取失败" in out or "零依赖" in out)
        _record("D3", ok,
                f"依赖读不到必须告警且说明「不是零依赖」，实得 stderr={out[:240]!r}")


# ── 疑似破坏性条目的人工裁决登记（matrix-tools#323） ─────────────────────
def make_suspect_repo(root: Path, bullets: list[str], name: str = "demo") -> Path:
    """造一个只有「疑似破坏性」条目的 fixture 仓（无 Breaking 段/关键词）。"""
    d = root / name
    d.mkdir(parents=True, exist_ok=True)
    git(d, "init", "-q", "-b", "main")
    git(d, "config", "user.email", "selftest@example.invalid")
    git(d, "config", "user.name", "selftest")
    (d / "go.mod").write_text("module example.invalid/demo\n\ngo 1.24.0\n",
                              encoding="utf-8")
    (d / "README.md").write_text("# fixture\n", encoding="utf-8")
    body = "\n".join(f"- {b}" for b in bullets)
    (d / "CHANGELOG.md").write_text(
        "# Changelog\n\n## [v0.2.0] — 2026-11-01\n\n" + body + "\n",
        encoding="utf-8")
    return d


def _ledger(root: Path, entries: list[dict]) -> Path:
    p = root / "breaking_suspects_known.json"
    p.write_text(json.dumps({"known": entries}, ensure_ascii=False, indent=2) + "\n",
                 encoding="utf-8")
    return p


def _entry(prefix: str, verdict: str = "not-breaking") -> dict:
    return {"repo": "demo", "version": "v0.2.0", "line_prefix": prefix,
            "verdict": verdict, "reason": "selftest 裁决理由", "ref": "test#1"}


def case_E1_adjudicated_not_breaking_filtered(gv=gen_versions) -> None:
    """not-breaking 裁决 ⇒ 按 (repo, version, prefix) 精确锚定后不再提示。"""
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        make_suspect_repo(root, ["**fix(cache)**: only internal refactor, no API change"])
        ledger = _ledger(root, [_entry("**fix(cache)**: only internal refactor")])
        with _base_at(gv, str(root)):
            kept = gv.breaking_suspects("demo", adjudications_path=ledger)
            stale = gv.unanchored_breaking_adjudications(adjudications_path=ledger)
        ok = kept == [] and stale == []
        _record("E1", ok,
                f"not-breaking 裁决必须精确过滤且锚点唯一：kept={kept} stale={stale}")


def case_E2_adjudicated_breaking_stays_visible(gv=gen_versions) -> None:
    """breaking 裁决 ⇒ 条目**仍然返回**（附理由），不许被「已登记」吞掉。"""
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        make_suspect_repo(root, ["**fix(policy)**: default key changed, migrate config"])
        ledger = _ledger(root, [_entry("**fix(policy)**: default key changed", "breaking")])
        with _base_at(gv, str(root)):
            kept = gv.breaking_suspects("demo", adjudications_path=ledger)
            stale = gv.unanchored_breaking_adjudications(adjudications_path=ledger)
        ok = (len(kept) == 1 and kept[0].get("adjudication", {}).get("verdict") == "breaking"
              and stale == [])
        _record("E2", ok,
                f"breaking 裁决必须仍然可见并带理由（不许静默吞掉）：kept={kept} stale={stale}")


def case_E3_stale_anchor_detected(gv=gen_versions) -> None:
    """CHANGELOG 改写导致锚点失配 ⇒ 必须能被 unanchored 判出来（不许静默沿用旧裁决）。"""
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        make_suspect_repo(root, ["**fix(cache)**: only internal refactor, no API change"])
        ledger = _ledger(root, [_entry("**fix(absent)**: anchor no longer exists")])
        with _base_at(gv, str(root)):
            kept = gv.breaking_suspects("demo", adjudications_path=ledger)
            stale = gv.unanchored_breaking_adjudications(adjudications_path=ledger)
        ok = len(kept) == 1 and len(stale) == 1 and stale[0]["matched"] == 0
        _record("E3", ok,
                f"锚点失配必须判出且不过滤：kept={kept} stale={stale}")


def case_E4_ambiguous_prefix_not_filtered(gv=gen_versions) -> None:
    """一个前缀命中多条 ⇒ 不得据此过滤（宁可多提示），且必须判红。"""
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        make_suspect_repo(root, [
            "**fix(cache)**: shared prefix alpha",
            "**fix(cache)**: shared prefix beta",
        ])
        ledger = _ledger(root, [_entry("**fix(cache)**: shared prefix")])
        with _base_at(gv, str(root)):
            kept = gv.breaking_suspects("demo", adjudications_path=ledger)
            stale = gv.unanchored_breaking_adjudications(adjudications_path=ledger)
        ok = (len(kept) == 2 and len(stale) == 1 and stale[0]["matched"] == 2)
        _record("E4", ok,
                f"锚点命中多条必须不过滤且判红：kept={kept} stale={stale}")


def case_E5_invalid_verdict_fails_loud(gv=gen_versions) -> None:
    """verdict 非法 ⇒ 加载期必须报错（不许静默当 not-breaking 过滤）。"""
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        ledger = _ledger(root, [_entry("**fix(cache)**: whatever", "maybe")])
        raised = False
        try:
            gv.load_breaking_adjudications(ledger)
        except ValueError:
            raised = True
        _record("E5", raised, "非法 verdict 必须在加载期抛 ValueError")


# ── 变异体（--mutate）：把实现改回旧写法 ───────────────────────────────────
def _load_mutated(name: str, replacements: list[tuple[str, str]]):
    """把 gen_versions.py 按 replacements 改回旧写法 ⇒ 临时目录里加载变异体。"""
    src = (HERE / "gen_versions.py").read_text(encoding="utf-8")
    for old, new in replacements:
        if old not in src:
            raise AssertionError(f"变异锚点不存在（源码已变？）：{old[:80]!r}")
        src = src.replace(old, new, 1)
    tmp = Path(tempfile.mkdtemp())
    p = tmp / f"{name}.py"
    p.write_text(src, encoding="utf-8")
    spec = importlib.util.spec_from_file_location(name, p)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def _mutate_glob_one_level():
    """改造C 退回旧写法：嵌套 CHANGELOG 只扫一层（`*/go.mod`）。"""
    return _load_mutated("gv_mut_glob", [(
        'for gomod in sorted(root.glob("**/go.mod")):',
        'for gomod in sorted(root.glob("*/go.mod")):',
    )])


# ── 数据质量门（oekit#330/#331/#332/#342/#343/#313） ─────────────────────
def _write_repo(root: Path, name: str, changelog: str, *,
                subdirs: dict[str, str] | None = None,
                subfiles: dict[str, str] | None = None,
                tags: list[str] | None = None,
                with_origin: bool = True,
                sub_changelogs: dict[str, str] | None = None) -> Path:
    """造一个可精确控制 CHANGELOG/子模块/tag 的 fixture 仓。

    `subdirs`：{相对子路径: go 指令后的 go.mod 模块行}——建嵌套单元；
    `subfiles`：{子路径/文件名: 内容}——嵌套单元的 .go 源码（R5 声明面用）；
    `sub_changelogs`：{子路径: CHANGELOG 文本}——嵌套自己的 CHANGELOG；
    `tags`：要打的 tag；`with_origin`：推到本地 bare origin（不出网）。
    """
    d = root / name
    d.mkdir(parents=True, exist_ok=True)
    git(d, "init", "-q", "-b", "main")
    git(d, "config", "user.email", "selftest@example.invalid")
    git(d, "config", "user.name", "selftest")
    (d / "go.mod").write_text("module example.invalid/demo\n\ngo 1.24.0\n",
                              encoding="utf-8")
    (d / "README.md").write_text("# fixture\n", encoding="utf-8")
    (d / "CHANGELOG.md").write_text(changelog, encoding="utf-8")
    for sub, modline in (subdirs or {}).items():
        sd = d / sub
        sd.mkdir(parents=True, exist_ok=True)
        (sd / "go.mod").write_text(
            f"module example.invalid/demo/{sub}\n\n{modline}\n", encoding="utf-8")
    for rel, content in (subfiles or {}).items():
        f = d / rel
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(content, encoding="utf-8")
    for sub, cl in (sub_changelogs or {}).items():
        f = d / sub / "CHANGELOG.md"
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(cl, encoding="utf-8")
    git(d, "add", "-A")
    git(d, "commit", "-q", "-m", "init")
    for t in (tags or []):
        git(d, "tag", t)
    if with_origin:
        origin = root / f"{name}-origin.git"
        subprocess.run(["git", "init", "-q", "--bare", str(origin)], check=True)
        git(d, "remote", "add", "origin", str(origin))
        git(d, "push", "-q", "origin", "main", "--tags")
    return d


def _scan(mod, repo: str, base: str):
    """(keep, drops)——keep=breakingIndex 条目，drops=剔除明细+原因。"""
    with _base_at(mod, base):
        keep = mod.breaking_index(repo)
        drops = mod.breaking_exemptions(repo)
    return keep, drops


LONG_LINE = ("- **BREAKING**：这个条目特别长，特意构造超过两百个字符的正文——"
             + "内容内容" * 48)


def case_F1_negation_weak_keyword_excluded(gv=gen_versions) -> None:
    """**#330 牙齿**：「签名不变，零 breaking」的弱关键词条目不入 breakingIndex。

    旧写法裸关键词命中 "breaking" 子串 ⇒ 假破坏项进索引 ⇒ 必须转红。
    """
    with tempfile.TemporaryDirectory() as td:
        _write_repo(Path(td), "demo", (
            "# C\n\n## [v0.2.0] - 2026-11-01\n\n"
            "- refactor：`Foo.Close` 防重入收编组件自身 sync.Once（签名不变，零 breaking）\n"
        ), tags=["v0.2.0"])
        keep, drops = _scan(gv, "demo", str(Path(td)))
        vers = _versions(keep)
        ok = vers == [] and len(drops) == 1 and drops[0]["reason"].startswith("negation:")
        _record("F1", ok, f"零 breaking 条目必须剔除且带 negation 原因，实得 keep={vers} drops={drops}")


def case_F2_negation_bold_marker_wins(gv=gen_versions) -> None:
    """加粗 **BREAKING** 前缀是刻意标注：正文含「零 breaking」也照收（判据②）。"""
    with tempfile.TemporaryDirectory() as td:
        _write_repo(Path(td), "demo", (
            "# C\n\n## [v0.2.0] - 2026-11-01\n\n"
            "- **BREAKING**：Foo 签名改了（此前误写零 breaking，以本标注为准）\n"
        ), tags=["v0.2.0"])
        keep, drops = _scan(gv, "demo", str(Path(td)))
        ok = _versions(keep) == ["v0.2.0"] and drops == []
        _record("F2", ok, f"刻意标注必须赢过否定语，实得 keep={_versions(keep)} drops={drops}")


def case_F3_negation_break_section_wins(gv=gen_versions) -> None:
    """显式 ### Breaking 段（信号 A）是刻意标注：段内条目否定语不推翻。"""
    with tempfile.TemporaryDirectory() as td:
        _write_repo(Path(td), "demo", (
            "# C\n\n## [v0.2.0] - 2026-11-01\n\n### Breaking\n"
            "- 段内条目（签名不变，零 breaking）——作者放进 Breaking 段即刻意标注\n"
        ), tags=["v0.2.0"])
        keep, drops = _scan(gv, "demo", str(Path(td)))
        ok = _versions(keep) == ["v0.2.0"] and drops == []
        _record("F3", ok, f"### Breaking 段内否定语不得剔除，实得 keep={_versions(keep)} drops={drops}")


def case_F4_signature_unchanged_alone_not_negation(gv=gen_versions) -> None:
    """「签名不变」单独出现不是否定语（data v0.20.0 真破坏条目含这四个字）。"""
    with tempfile.TemporaryDirectory() as td:
        _write_repo(Path(td), "demo", (
            "# C\n\n## [v0.2.0] - 2026-11-01\n\n"
            "- ⚠️ breaking：壳移除 `OpenPureGoSQLite`——迁移：改 import 后调用（签名不变）\n"
        ), tags=["v0.2.0"])
        keep, drops = _scan(gv, "demo", str(Path(td)))
        ok = _versions(keep) == ["v0.2.0"] and drops == []
        _record("F4", ok, f"「签名不变」不得当否定语误杀真条目，实得 keep={_versions(keep)} drops={drops}")


def case_F5_unbolded_cc_bang_is_strong(gv=gen_versions) -> None:
    """行首未加粗 `refactor!:` 是刻意标注：hertz v0.19.0 形态（零 breaking 并存）照收。"""
    with tempfile.TemporaryDirectory() as td:
        _write_repo(Path(td), "demo", (
            "# C\n\n## [v0.2.0] - 2026-11-01\n\n"
            "- refactor!: 根模块嵌套化瘦身——import 路径全不变零 breaking\n"
        ), tags=["v0.2.0"])
        keep, drops = _scan(gv, "demo", str(Path(td)))
        ok = _versions(keep) == ["v0.2.0"] and drops == []
        _record("F5", ok, f"未加粗 conventional `!:` 必须算刻意标注，实得 keep={_versions(keep)} drops={drops}")


def case_G1_untagged_version_excluded(gv=gen_versions) -> None:
    """**#331 牙齿**：Breaking.Version 引用远端不存在的 tag ⇒ 不入账。

    bootstrap v0.6.10 / workflow v0.3.6 形态：CHANGELOG 有版本节、从未打 tag。
    判据裁决：该版本无 tag ⇒ 条目不上 breakingIndex（不映射最近真实 tag——
    消费者按 Version 去 tag 快照对账会 404，映射等于把变更安到没发生过的版本）。
    """
    with tempfile.TemporaryDirectory() as td:
        _write_repo(Path(td), "demo", (
            "# C\n\n## [v0.2.0] - 2026-11-06\n\n"
            "- **BREAKING**：从未打 tag 的版本节里的破坏（v0.2.0 无 tag）\n\n"
            "## [v0.1.0] - 2026-11-01\n\n"
            "- **BREAKING**：真发版 v0.1.0 的破坏\n"
        ), tags=["v0.1.0"])
        keep, drops = _scan(gv, "demo", str(Path(td)))
        vers = _versions(keep)
        ok = (vers == ["v0.1.0"] and len(drops) == 1
              and drops[0]["reason"] == "untagged:v0.2.0")
        _record("G1", ok, f"未打 tag 版本的条目必须剔除，实得 keep={vers} drops={drops}")


def case_G2_unreadable_remote_keeps_entries(gv=gen_versions) -> None:
    """**读不到 ≠ 没有**：远端 tag 读不到 ⇒ tag 门不启用 + 显式告警（#79 口径），
    条目**全保留**——「不剔除」不是「豁免」，绝不假装已核对。"""
    with tempfile.TemporaryDirectory() as td:
        _write_repo(Path(td), "demo", (
            "# C\n\n## [v0.2.0] - 2026-11-06\n\n"
            "- **BREAKING**：某破坏\n"
        ), tags=["v0.2.0"], with_origin=False)
        orig = gv.remote_tags

        def boom(*_a, **_k):
            raise gv.RemoteReadError("demo: 远端 tag 读不到（#79）")

        import io as _io
        import contextlib as _cl
        err = _io.StringIO()
        with _base_at(gv, str(Path(td))), _patched(gv, remote_tags=boom), \
                _cl.redirect_stderr(err):
            keep, drops = gv.breaking_index("demo"), gv.breaking_exemptions("demo")
        out = err.getvalue()
        ok = (_versions(keep) == ["v0.2.0"] and drops == []
              and "读不到" in out and "不启用" in out)
        _record("G2", ok, f"读不到必须保留条目且告警，实得 keep={_versions(keep)} "
                          f"drops={drops} stderr={out[:160]!r}")


def case_H1_version_qualified_owner(gv=gen_versions) -> None:
    """**#332 牙齿（R3）**：「（nacosimpl v0.2.0）删 nacosimpl.GetPodIP」只留在
    nacosimpl 自己名下——registry 根与 nacos 的条目剔除，nacosimpl 的保留。"""
    cl = ("# C\n\n## [v0.5.15] - 2026-11-12\n\n"
          "- **BREAKING**（nacosimpl v0.2.0，0.x minor）删 nacosimpl.GetPodIP 纯转发导出\n\n"
          "## [nacos/v0.1.14] - 2026-11-12\n\n"
          "- **BREAKING**（nacosimpl v0.2.0，0.x minor）删 nacosimpl.GetPodIP 纯转发导出\n\n"
          "## [nacosimpl/v0.2.0] - 2026-11-12\n\n"
          "- **BREAKING**（nacosimpl v0.2.0，0.x minor）删 nacosimpl.GetPodIP 纯转发导出\n")
    with tempfile.TemporaryDirectory() as td:
        _write_repo(Path(td), "demo", cl,
                    subdirs={"nacosimpl": "go 1.24.0", "nacos": "go 1.24.0"},
                    tags=["v0.5.15", "nacos/v0.1.0", "nacos/v0.1.14",
                          "nacosimpl/v0.1.0", "nacosimpl/v0.2.0"])
        keep, drops = _scan(gv, "demo", str(Path(td)))
        vers = sorted(_versions(keep))
        ok = (vers == ["nacosimpl/v0.2.0"]
              and len([d for d in drops if d["reason"] == "owner:nacosimpl"]) == 2)
        _record("H1", ok, f"自述归属 nacosimpl 的条目只留 nacosimpl，实得 keep={vers} drops={drops}")


def case_H2_upstream_break_owner(gv=gen_versions) -> None:
    """**#332（R2）**：「上游 nns v0.12.0 BREAKING」——破坏归上游仓，本单元剔除。"""
    with tempfile.TemporaryDirectory() as td:
        _write_repo(Path(td), "demo", (
            "# C\n\n## [nacos/v0.3.27] - 2026-11-30\n\n"
            "- refactor(nacos): 缝迁 nnsnacos.New——上游 nns v0.12.0 **BREAKING**（nns#289）："
            "nns.New 迁入嵌套模块；本模块 WithNNS 对外 API 零变化\n"
        ), subdirs={"nacos": "go 1.24.0"},
            tags=["nacos/v0.3.26", "nacos/v0.3.27"])
        keep, drops = _scan(gv, "demo", str(Path(td)))
        ok = (_versions(keep) == []
              and bool(drops) and drops[0]["reason"] == "owner:上游 nns")
        _record("H2", ok, f"上游 BREAKING 条目必须剔除，实得 keep={_versions(keep)} drops={drops}")


def case_H3_root_subpackage_qualifier(gv=gen_versions) -> None:
    """**#332（R4）**：嵌套单元条目引用**根模块子包**的符号（local.Clock）⇒ 剔除；
    同文本在根模块条目里保留（local 至今是根模块子包）。"""
    cl_root = ("# C\n\n## [v0.5.0] - 2026-11-12\n\n"
               "- chore: 地板对齐。**BREAKING**：local.Clock 接口新增 NewTimer——外部 Clock 需补方法\n")
    cl_nested = ("# C\n\n## [redis/v0.2.20] - 2026-11-12\n\n"
                 "- chore: 地板对齐。**BREAKING**：local.Clock 接口新增 NewTimer——外部 Clock 需补方法\n")
    with tempfile.TemporaryDirectory() as td:
        _write_repo(Path(td), "demo", cl_root,
                    subdirs={"redis": "go 1.24.0"},
                    subfiles={"local/clock.go": "package local\n\ntype Clock interface{ Now() int64 }\n"},
                    sub_changelogs={"redis": cl_nested},
                    tags=["v0.5.0", "redis/v0.2.19", "redis/v0.2.20"])
        keep, drops = _scan(gv, "demo", str(Path(td)))
        vers = sorted(_versions(keep))
        ok = (vers == ["v0.5.0"]
              and any(d["reason"] == "owner:根模块" and d["version"] == "redis/v0.2.20"
                      for d in drops))
        _record("H3", ok, f"根模块子包符号的嵌套条目必须剔除、根条目保留，"
                          f"实得 keep={vers} drops={drops}")


def case_H4_root_entry_own_subpackage_kept(gv=gen_versions) -> None:
    """R4 反向不误杀：根模块条目提及**自己的**子包符号 ⇒ 保留。"""
    with tempfile.TemporaryDirectory() as td:
        _write_repo(Path(td), "demo", (
            "# C\n\n## [v0.6.0] - 2026-12-01\n\n"
            "- **BREAKING**（refactor）：local.Clock 归一 timex.Clock（类型别名）\n"
        ), subfiles={"local/clock.go": "package local\n\ntype Clock interface{ Now() int64 }\n"},
            tags=["v0.6.0"])
        keep, drops = _scan(gv, "demo", str(Path(td)))
        ok = _versions(keep) == ["v0.6.0"] and drops == []
        _record("H4", ok, f"根条目提及自有子包不得剔除，实得 keep={_versions(keep)} drops={drops}")


def case_I1_mirror_symbol_excluded(gv=gen_versions) -> None:
    """**#342 牙齿（R5）**：根模块变更被整段镜像进嵌套段、符号不在嵌套声明面
    ⇒ 嵌套条目剔除，根条目保留。"""
    mirrored = ("- **BREAKING**：BaseLogger.Level 字段改 AtomicLevel 原子存储——"
                "直接读写 .Level 的代码需改 Level.Load()/SetLevel()\n")
    with tempfile.TemporaryDirectory() as td:
        _write_repo(Path(td), "demo", (
            "# C\n\n## [v0.10.0] - 2026-11-12\n\n" + mirrored +
            "## [kitexlog/v0.1.12] - 2026-11-12\n\n" + mirrored
        ), subdirs={"kitexlog": "go 1.24.0"},
            subfiles={"kitexlog/logger.go": "package kitexlog\n\nfunc NewLogger() {}\n"},
            tags=["v0.10.0", "kitexlog/v0.1.0", "kitexlog/v0.1.11", "kitexlog/v0.1.12"])
        keep, drops = _scan(gv, "demo", str(Path(td)))
        vers = sorted(_versions(keep))
        ok = (vers == ["v0.10.0"]
              and len([d for d in drops if d["reason"] == "mirror-symbol"]) == 1)
        _record("I1", ok, f"镜像复制条目必须剔除、根条目保留，实得 keep={vers} drops={drops}")


def case_I2_declared_symbol_mirrored_kept(gv=gen_versions) -> None:
    """R5 反向不误杀：镜像条目描述的符号**在嵌套模块声明** ⇒ 保留
    （嵌套模块自己的真破坏也走同款镜像发布形态）。"""
    mirrored = "- **BREAKING**：SubThing.Delete 契约改为幂等\n"
    with tempfile.TemporaryDirectory() as td:
        _write_repo(Path(td), "demo", (
            "# C\n\n## [v0.9.0] - 2026-11-01\n\n" + mirrored +
            "## [sub/v0.1.5] - 2026-11-01\n\n" + mirrored
        ), subdirs={"sub": "go 1.24.0"},
            subfiles={"sub/thing.go": "package sub\n\ntype SubThing struct{}\n\n"
                      "func (s *SubThing) Delete() error { return nil }\n"},
            tags=["v0.9.0", "sub/v0.1.4", "sub/v0.1.5"])
        keep, drops = _scan(gv, "demo", str(Path(td)))
        vers = sorted(_versions(keep))
        ok = vers == ["sub/v0.1.5", "v0.9.0"] and drops == []
        _record("I2", ok, f"符号在嵌套声明面存在的镜像条目不得剔除，实得 keep={vers} drops={drops}")


def case_I3_unmirrored_nested_entry_kept(gv=gen_versions) -> None:
    """R5 护栏：嵌套条目**没有**根模块同文本镜像 ⇒ 镜像门不参与（保留）。"""
    with tempfile.TemporaryDirectory() as td:
        _write_repo(Path(td), "demo", (
            "# C\n\n## [sub/v0.1.5] - 2026-11-01\n\n"
            "- **BREAKING**：BaseLogger.Level 字段改 AtomicLevel——嵌套自己的表述（无根镜像）\n"
        ), subdirs={"sub": "go 1.24.0"},
            subfiles={"sub/logger.go": "package sub\n\nfunc New() {}\n"},
            tags=["sub/v0.1.4", "sub/v0.1.5"])
        keep, drops = _scan(gv, "demo", str(Path(td)))
        ok = _versions(keep) == ["sub/v0.1.5"] and drops == []
        _record("I3", ok, f"无根镜像的嵌套条目不得经 R5 剔除，实得 keep={_versions(keep)} drops={drops}")


def case_J1_split_first_release_excluded(gv=gen_versions) -> None:
    """**#343 牙齿（R1）**：拆分首发的嵌套模块 v0.1.0 记根模块拆包事件 ⇒ 不计
    breaking（生来即此 API）；根模块同事件条目保留（旧路径消费方真的受影响）。"""
    split = ("- refactor(core)!: hertzbridge 拆为嵌套模块——hertz 出根 go.mod；"
             "BREAKING（模块图）：go get 根模块不再携带 hertzbridge。"
             "同 train 首发嵌套 hertzbridge/v0.1.0\n")
    with tempfile.TemporaryDirectory() as td:
        _write_repo(Path(td), "demo", (
            "# C\n\n## [v0.19.0] - 2026-11-28\n\n" + split +
            "## [hertzbridge/v0.1.0] - 2026-11-28\n\n" + split
        ), subdirs={"hertzbridge": "go 1.24.0"},
            tags=["v0.19.0", "hertzbridge/v0.1.0"])
        keep, drops = _scan(gv, "demo", str(Path(td)))
        vers = sorted(_versions(keep))
        ok = (vers == ["v0.19.0"]
              and any(d["reason"] == "first-release"
                      and d["version"] == "hertzbridge/v0.1.0" for d in drops))
        _record("J1", ok, f"拆分首发条目必须剔除、根条目保留，实得 keep={vers} drops={drops}")


def case_J2_later_nested_version_kept(gv=gen_versions) -> None:
    """R1 反向不误杀：嵌套单元**非首发版**的自身破坏照收（#343 不扩大化）。"""
    with tempfile.TemporaryDirectory() as td:
        _write_repo(Path(td), "demo", (
            "# C\n\n## [obs/v0.2.0] - 2026-11-28\n\n"
            "- **BREAKING**：obs 自己的 Option 签名改了\n"
        ), subdirs={"obs": "go 1.24.0"},
            tags=["obs/v0.1.0", "obs/v0.2.0"])
        keep, drops = _scan(gv, "demo", str(Path(td)))
        ok = _versions(keep) == ["obs/v0.2.0"] and drops == []
        _record("J2", ok, f"非首发版嵌套破坏必须保留，实得 keep={_versions(keep)} drops={drops}")


def case_K1_truncation_appends_ellipsis(gv=gen_versions) -> None:
    """**#313 牙齿**：超长条目仍截到 200，但以「…」收尾（可从值本身辨认截断）。"""
    with tempfile.TemporaryDirectory() as td:
        _write_repo(Path(td), "demo", "# C\n\n## [v0.1.0] - 2026-11-01\n\n"
                                      + LONG_LINE + "\n", tags=["v0.1.0"])
        keep, _drops = _scan(gv, "demo", str(Path(td)))
        line = keep[0]["line"] if keep else ""
        ok = len(line) == 200 and line.endswith("…") and len(_drops) == 0
        _record("K1", ok, f"超长条目应截为 199 字符 + 「…」（总长 200），"
                          f"实得 len={len(line)} endswith…={line.endswith('…') if line else False}")


def case_K2_short_line_untouched(gv=gen_versions) -> None:
    """#313 反向：不超长条目原样保留，不得追加「…」。"""
    with tempfile.TemporaryDirectory() as td:
        _write_repo(Path(td), "demo", (
            "# C\n\n## [v0.1.0] - 2026-11-01\n\n- **BREAKING**：短条目原文\n"
        ), tags=["v0.1.0"])
        keep, _drops = _scan(gv, "demo", str(Path(td)))
        line = keep[0]["line"] if keep else ""
        ok = line == "**BREAKING**：短条目原文"
        _record("K2", ok, f"短条目必须原样保留（无「…」），实得 {line!r}")


# ── 用例表 ────────────────────────────────────────────────────────────────
CASES = [
    ("C1 改造C：嵌套 CHANGELOG 扫全深度（深度 4 不脱离判据）",
     case_C1_nested_changelog_any_depth, ["C1"]),
    ("C2 改造C：版本头保留完整子路径（不被截成最后一段）",
     case_C1_nested_changelog_any_depth, ["C2"]),
    ("C3 改造C：嵌套条目前缀 = 相对仓根的完整子路径",
     case_C2_nested_prefix_is_full_subpath, ["C3"]),
    ("C4 改造C：条目按模块拆开（根/嵌套互不串门）",
     case_C3_split_by_module, ["C4"]),
    ("C5 改造C：站点 nested 条目自带 breakingIndex",
     case_C4_site_nested_entry_has_breaking_index, ["C5"]),
    ("C6 改造C：nested 的 breakingIndex 只含该嵌套模块自己的条目",
     case_C4_site_nested_entry_has_breaking_index, ["C6"]),
    ("C7 契约：模块级 breakingIndex 与 breaking_index(repo) 逐条一致（audit 口径）",
     case_C5_module_level_breaking_index_keeps_full_set, ["C7"]),
    ("C8 契约：模块级 breakingIndex 含根 + 嵌套全部条目",
     case_C5_module_level_breaking_index_keeps_full_set, ["C8"]),
    ("D1 改造D：读不到仓 ⇒ 明确告警", case_D1_missing_repo_warns, ["D1"]),
    ("D2 改造D：读不到的模块不静默进产物", case_D1_missing_repo_warns, ["D2"]),
    ("D3 改造D：依赖读不到 ⇒ 告警「不是零依赖」", case_D2_deps_read_failure_warns, ["D3"]),
    ("E1 裁决登记：not-breaking 精确锚定后不再提示", case_E1_adjudicated_not_breaking_filtered, ["E1"]),
    ("E2 裁决登记：breaking 仍然可见（不静默吞掉）", case_E2_adjudicated_breaking_stays_visible, ["E2"]),
    ("E3 裁决登记：锚点失配必须判出且不过滤", case_E3_stale_anchor_detected, ["E3"]),
    ("E4 裁决登记：锚点命中多条不得过滤且必须判红", case_E4_ambiguous_prefix_not_filtered, ["E4"]),
    ("E5 裁决登记：非法 verdict 加载期 fail-loud", case_E5_invalid_verdict_fails_loud, ["E5"]),
    ("F1 #330：零 breaking 弱关键词条目剔除（negation 原因）",
     case_F1_negation_weak_keyword_excluded, ["F1"]),
    ("F2 #330：加粗 BREAKING 标注赢过否定语", case_F2_negation_bold_marker_wins, ["F2"]),
    ("F3 #330：### Breaking 段内否定语不推翻（刻意标注）",
     case_F3_negation_break_section_wins, ["F3"]),
    ("F4 #330：「签名不变」单独出现不是否定语（不误杀真条目）",
     case_F4_signature_unchanged_alone_not_negation, ["F4"]),
    ("F5 #330：未加粗 conventional `!:` 算刻意标注（hertz v0.19.0 形态）",
     case_F5_unbolded_cc_bang_is_strong, ["F5"]),
    ("G1 #331：未打 tag 版本的条目剔除（不映射最近 tag）",
     case_G1_untagged_version_excluded, ["G1"]),
    ("G2 #331：远端读不到 ⇒ 门禁不启用 + 告警 + 条目全保留（#79）",
     case_G2_unreadable_remote_keeps_entries, ["G2"]),
    ("H1 #332：版本限定自述归属只留自述单元（nacosimpl.GetPodIP）",
     case_H1_version_qualified_owner, ["H1"]),
    ("H2 #332：上游 BREAKING 条目剔除（owner:上游）",
     case_H2_upstream_break_owner, ["H2"]),
    ("H3 #332：嵌套条目引用根模块子包符号剔除、根条目保留（local.Clock）",
     case_H3_root_subpackage_qualifier, ["H3"]),
    ("H4 #332：根条目提及自有子包不误杀", case_H4_root_entry_own_subpackage_kept, ["H4"]),
    ("I1 #342：根变更镜像进嵌套段且符号不在嵌套声明面 ⇒ 剔除",
     case_I1_mirror_symbol_excluded, ["I1"]),
    ("I2 #342：符号在嵌套声明面存在的镜像条目保留（不误杀）",
     case_I2_declared_symbol_mirrored_kept, ["I2"]),
    ("I3 #342：无根镜像的嵌套条目不参与镜像门（保留）",
     case_I3_unmirrored_nested_entry_kept, ["I3"]),
    ("J1 #343：拆分首发 v0.1.0 不计嵌套 breaking、根条目保留",
     case_J1_split_first_release_excluded, ["J1"]),
    ("J2 #343：非首发版嵌套自身破坏照收（不扩大化）",
     case_J2_later_nested_version_kept, ["J2"]),
    ("K1 #313：超长条目截 200 并以「…」收尾", case_K1_truncation_appends_ellipsis, ["K1"]),
    ("K2 #313：不超长条目原样保留（无「…」）", case_K2_short_line_untouched, ["K2"]),
]


def run_suite(gv=gen_versions) -> None:
    for _title, fn, ids in CASES:
        try:
            fn(gv)
        except Exception as e:  # noqa: BLE001 — 变异体把实现改崩也算「没抓住」
            for cid in ids:
                _record(cid, False, f"用例执行抛异常（变异体可能把实现改崩了）：{e!r}")


def _mutate_prefix_last_segment():
    """改造C 退回旧写法：嵌套前缀用 `sub.name`（只取最后一段）。"""
    return _load_mutated("gv_mut_prefix", [(
        'for it in its:\n'
        '            it["version"] = _prefix_version(it["version"], f"{rel}/")',
        'for it in its:\n'
        '            it["version"] = _prefix_version(it["version"], f"{sub.name}/")',
    )])


# ── 数据质量门（#330/#331/#332/#342/#343/#313）的变异体 ───────────────────
def _mutate_negation_off():
    """#330 退回旧写法：否定语不再剔除（「零 breaking」假项回索引）。"""
    return _load_mutated("gv_mut_neg", [(
        "                if neg and not strong and not objective:",
        "                if False:",
    )])


def _mutate_negation_overrides_strong():
    """#330 反向变异：否定语连刻意标注也推翻（矛盾书写被误杀）。"""
    return _load_mutated("gv_mut_neg_strong", [(
        "                if neg and not strong and not objective:",
        "                if neg and not objective:",
    )])


def _mutate_untagged_gate_off():
    """#331 退回旧写法：不再按远端 tag 过滤（未发布版本回索引）。"""
    return _load_mutated("gv_mut_tag", [(
        "        missing = [p for p in parts if p not in tagset]",
        "        missing = []",
    )])


def _mutate_first_release_off():
    """#343 退回旧写法：嵌套首发版拆包事件重新计为 breaking。"""
    return _load_mutated("gv_mut_fr", [(
        "        if unit and first_tag.get(unit) and head == f\"{unit}/{first_tag[unit]}\":",
        "        if False:",
    )])


def _mutate_owner_r3_off():
    """#332 退回旧写法：版本限定自述归属不再剔除（GetPodIP 假项回根/邻位）。"""
    return _load_mutated("gv_mut_r3", [(
        "            if re.search(rf\"(?<![\\w/]){re.escape(p)}\\s+v\\d+\\.\\d+\\.\\d+\", text):",
        "            if False:",
    )])


def _mutate_owner_r4_off():
    """#332 退回旧写法：根子包限定（local.Clock）方向不再剔除。"""
    return _load_mutated("gv_mut_r4", [(
        "            if unit and owner == (\"root\",):\n"
        "                dropped.append({**it, \"reason\": \"owner:根模块\"})\n"
        "                continue",
        "            if False:\n"
        "                dropped.append({**it, \"reason\": \"owner:根模块\"})\n"
        "                continue",
    )])


def _mutate_mirror_symbol_off():
    """#342 退回旧写法：镜像复制条目重新入嵌套索引（BaseLogger.Level ×4）。"""
    return _load_mutated("gv_mut_mirror", [(
        "                if len(unknown) == len(chains):",
        "                if False:",
    )])


def _mutate_truncation_no_ellipsis():
    """#313 退回旧写法：截断不追加省略号（200 字符处戛然而止）。"""
    return _load_mutated("gv_mut_trunc", [(
        '        return line[:BREAK_LINE_MAX - 1] + "…"',
        '        return line[:BREAK_LINE_MAX]',
    )])


def _mutate_normalize_truncates_path():
    """改造C 退回旧写法：版本头归一时把完整子路径截成最后一段。"""
    return _load_mutated("gv_mut_norm", [(
        'SEMVER_PATH_RE = re.compile(\n'
        '    r"(?:[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)*/)?v\\d+\\.\\d+\\.\\d+")',
        'SEMVER_PATH_RE = re.compile(r"[A-Za-z0-9_.-]*/?v\\d+\\.\\d+\\.\\d+")',
    )])


def _mutate_silent_missing_repo():
    """改造D 退回旧写法：读不到仓 ⇒ 静默跳过（零告警）。"""
    return _load_mutated("gv_mut_silent", [(
        """        except FileNotFoundError as e:
            _warn_unreadable(r, f"仓检出失败（{e}）", "该模块**不在**本次产物里")
            continue""",
        """        except FileNotFoundError:
            continue""",
    )])


def _mutate_silent_deps():
    """改造D 退回旧写法：依赖读不到 ⇒ 静默 deps=[]（零告警）。"""
    return _load_mutated("gv_mut_silent_deps", [(
        """        except Exception as e:  # noqa: BLE001
            # ⚠️ **读不到 ≠ 没有依赖**（改造D）：旧写法静默 `deps = []`
            # ⇒ 产物里这个模块的依赖列**看起来就是「零依赖」** ⇒ 下游照它
            # 升版会拉到不兼容组合，且**零告警**。
            _warn_unreadable(r, f"依赖读取失败（{e}）",
                              "matrixDeps 记为空（**读不到**，不是「零依赖」）")
            deps = []""",
        """        except Exception:
            deps = []""",
    )])


def _mutate_adjudication_filter_off():
    """裁决登记退回旧行为：not-breaking 也不过滤（提示照旧）。"""
    return _load_mutated("gv_mut_adj_off", [(
        """        if len(hits) == 1:
            if hits[0]["verdict"] == "not-breaking":
                continue""",
        """        if len(hits) == 1:
            if False:
                continue""",
    )])


def _mutate_adjudication_ambiguity_ignored():
    """裁决登记退回旧行为：命中多条也当唯一命中（前缀太短会误伤多条）。"""
    return _load_mutated("gv_mut_adj_amb", [(
        "    usable = [e for i, e in enumerate(known) if counts[i] == 1]",
        "    usable = list(known)",
    )])


def _mutate_unanchored_detection_off():
    """锚点校验退回旧行为：失配/多条都不判（旧裁决静默失效）。"""
    return _load_mutated("gv_mut_adj_stale", [(
        "        if n != 1:",
        "        if False:",
    )])


MUTATIONS = [
    # ⚠️ 期望集合必须**按该缺陷的实际影响面列全**（同 host_version_selftest 的纪律）：
    #   「嵌套 CHANGELOG 只扫一层」这一个缺陷，会同时打红 C1（深度 4 收不到）、
    #   C3（嵌套条目前缀缺了）、C4（拆分后嵌套模块少一条）、C6（nested 条目少一条）、
    #   C8（模块级少一条）——它们是同一缺陷的五个面，**必然同时转红**。
    ("改造C 退回旧写法：嵌套 CHANGELOG 只扫一层（*/go.mod）",
     _mutate_glob_one_level, {"C1", "C3", "C4", "C6", "C8"}),
    ("改造C 退回旧写法：嵌套前缀用 sub.name（只取最后一段）",
     _mutate_prefix_last_segment, {"C1", "C3", "C4", "C6", "C8"}),
    ("改造C 退回旧写法：版本头归一截断完整子路径",
     _mutate_normalize_truncates_path, {"C2", "C4", "C8"}),
    ("改造D 退回旧写法：读不到仓 ⇒ 静默跳过",
     _mutate_silent_missing_repo, {"D1"}),
    ("改造D 退回旧写法：依赖读不到 ⇒ 静默置空",
     _mutate_silent_deps, {"D3"}),
    ("裁决登记退回旧行为：not-breaking 不过滤（提示照旧）",
     _mutate_adjudication_filter_off, {"E1"}),
    ("裁决登记退回旧行为：命中多条也当唯一（会误伤多条）",
     _mutate_adjudication_ambiguity_ignored, {"E4"}),
    ("锚点校验退回旧行为：失配/多条都不判（旧裁决静默失效）",
     _mutate_unanchored_detection_off, {"E3", "E4"}),
    ("#330 退回旧写法：否定语不剔除（零 breaking 假项回索引）",
     _mutate_negation_off, {"F1"}),
    ("#330 反向变异：否定语连刻意标注也推翻（误杀矛盾书写）",
     _mutate_negation_overrides_strong, {"F2", "F3", "F5"}),
    ("#331 退回旧写法：不按远端 tag 过滤（未发布版本回索引）",
     _mutate_untagged_gate_off, {"G1"}),
    ("#343 退回旧写法：嵌套首发版拆包事件重新计 breaking",
     _mutate_first_release_off, {"J1"}),
    ("#332 退回旧写法：版本限定自述归属不剔除（GetPodIP 假项回位）",
     _mutate_owner_r3_off, {"H1"}),
    ("#332 退回旧写法：根子包限定方向不剔除（local.Clock）",
     _mutate_owner_r4_off, {"H3"}),
    ("#342 退回旧写法：镜像复制条目重新入嵌套索引",
     _mutate_mirror_symbol_off, {"I1"}),
    ("#313 退回旧写法：截断不追加省略号",
     _mutate_truncation_no_ellipsis, {"K1"}),
]


def main() -> int:
    if "--mutate" in sys.argv:
        ok = True
        for name, mutate, expect in MUTATIONS:
            _RESULTS.clear()
            _FAILURES.clear()
            mod = mutate()
            try:
                run_suite(mod)
            finally:
                sys.modules.pop(getattr(mod, "__name__", ""), None)
            got = {cid for cid, good in _RESULTS.items() if not good}
            if got == expect:
                print(f"✓ 变异「{name}」被抓住（精确转红 {sorted(got)}）")
            else:
                ok = False
                print(f"✗ 变异「{name}」转红集合**不精确** ⇒ "
                      f"期望 {sorted(expect)}，实际 {sorted(got)}")
                for f_ in _FAILURES:
                    print("      -", f_)
        if ok:
            print(f"✓ 变异自证 {len(MUTATIONS)}/{len(MUTATIONS)} 全部**精确**转红")
            return 0
        print(f"✗ 变异自证未过：{len(MUTATIONS)} 个变异体里至少一个转红集合不精确")
        return 1

    _RESULTS.clear()
    _FAILURES.clear()
    run_suite(gen_versions)
    failed = [cid for cid, good in _RESULTS.items() if not good]
    for cid, good in _RESULTS.items():
        print(f"  {'✓' if good else '✗'} {cid}")
    if failed:
        print(f"\n❌ selftest 失败 {len(failed)}/{len(_RESULTS)}")
        for f_ in _FAILURES:
            print("  -", f_)
        return 1
    print(f"\n✓ gen_versions selftest 全绿（{len(_RESULTS)} 个断言面 / "
          f"{len(CASES)} 个用例）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
