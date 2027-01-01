#!/usr/bin/env python3
"""matrix_scope——「哪些仓属于 oekit 矩阵」的归属判定单源（matrix-tools#396）。

背景
----
审计口径此前把 **BASE 目录下的每一个带根 go.mod 的目录**当成「矩阵目录」用：

- `gen_tables.count_units(repos_dir)` 扫每个带根 go.mod 的目录 ⇒ root_gomods
  把**外来克隆**也算进来；
- `verify_site_copy.check_ghost_roots(repos_dir, counts)` 凡有根 go.mod 且不在
  MODULES/BOM_REPO/NON_MATRIX_ROOTS 里 ⇒ 判「矩阵外幽灵根」红。

在**共享多 org 工作区**（同一目录下同时躺着 oekit 矩阵 23 仓 + oagentkit 13 仓 +
yi-nology 若干 + 伞仓/站点）下 ⇒ 本地必红 30 项假漂移（11 项站点计数 + 19 项幽灵根），
而 CI 只 clone 矩阵仓 ⇒ 门禁在 CI 永远绿 ⇒ **同一份真相，两种环境两个结论**。

口径
----
判据从「BASE 下有什么目录」改成「**哪些仓属于 oekit 矩阵**」：

1. **归属按 origin 判定**（不是按目录名白名单）：仓的 `git remote get-url origin`
   指向 `github.com/oekit/*` ⇒ 本矩阵域；指向别的 org ⇒ **外来克隆**，不进计数、
   不判幽灵根。⇒ 外来 org 的仓数会变、会新增，都不需要改判据。
2. **读不到 origin 的目录**：不是 git 仓（如 Gitea tarball 解压）或 origin 不可解析
   ⇒ **判不了 ≠ 通过** ⇒ 不计入本矩阵域（否则会把第三方 tarball 当幽灵根）。
   ⚠️ 这一条是**保守**方向：宁可少算，不假红。
3. **本 org 但未在矩阵登记的目录 ⇒ 仍判红**（真幽灵）：归属过滤**只放过外来 org**，
   不放过本 org 的未登记目录。

已知边界
--------
- `kitx` 是本 org（origin = github.com/oekit/kitx）的**改名前残留克隆**（GitHub 上
  已 301 重定向到 oekit/kitx）⇒ 归属判定把它算本矩阵域 ⇒ 它不在 MODULES ⇒ 判幽灵根。
  ⇒ 这是**真问题**（工作区里躺着一个本 org 的未登记根仓），由 matrix_scope 显式登记
  `KNOWN_STALE_CLONES`：改名前的目录名 ⇒ 归到它的现名（kitx）。
  ⇒ 登记面是「改名事实」而非「目录名白名单」，每条带改名理由。
- `bianque` 无 git 仓（第三方 Gitea tarball）⇒ 按第 2 条不计入。

用法
----
    from matrix_scope import scoped_root_dirs
    roots = scoped_root_dirs(base)          # 本矩阵域的根仓目录
    scoped_root_dirs(base, include_foreign=True)  # 需要「外来克隆也算」的诊断场景
"""
from __future__ import annotations

import re
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys_path_inserted = False  # 占位：本模块不 import matrix，避免顶层循环

# 本矩阵域的 origin 归属（矩阵域 = oekit org）。
MATRIX_ORG = "oekit"

# origin URL 形态 ⇒ (owner, repo)
_ORIGIN_PATTERNS = (
    re.compile(r"^(?:https?://|git@|ssh://git@)github\.com[/:](?P<owner>[^/]+)/(?P<repo>[^/]+?)(?:\.git)?/?$"),
    re.compile(r"^(?:git@|ssh://git@)github\.com:(?P<owner>[^/]+)/(?P<repo>[^/]+?)(?:\.git)?$"),
)

# 改名前残留克隆：目录名 → 现名（登记的是**改名事实**，不是目录名白名单）。
# 每条带理由，便于复核「这条豁免到底豁免了什么」。
KNOWN_STALE_CLONES: dict[str, tuple[str, str]] = {
    # 目录名: (现名, 理由)
    "authx": ("kitx", "oekit/authx 已 301 重定向到 oekit/kitx（改回 kitx 前的残留克隆）"),
}


def _origin_of(repo_dir: Path) -> str:
    """读仓的 origin URL。读不到返回空串（判不了 ≠ 通过）。"""
    try:
        r = subprocess.run(
            ["git", "-C", str(repo_dir), "remote", "get-url", "origin"],
            capture_output=True, text=True, timeout=15)
    except (OSError, subprocess.SubprocessError):
        return ""
    if r.returncode != 0:
        return ""
    return r.stdout.strip()


def parse_origin(url: str) -> tuple[str, str] | None:
    """origin URL ⇒ (owner, repo)；解析不出来返回 None。"""
    if not url:
        return None
    for pat in _ORIGIN_PATTERNS:
        m = pat.match(url)
        if m:
            return m.group("owner"), m.group("repo")
    return None


def owner_of(repo_dir: Path) -> str | None:
    """仓的归属 owner。读不到 origin ⇒ None（判不了）。"""
    parsed = parse_origin(_origin_of(repo_dir))
    if parsed is None:
        return None
    return parsed[0]


def is_matrix_scoped(repo_dir: Path, org: str = MATRIX_ORG) -> bool:
    """这个目录属于本矩阵域吗？

    - origin 指向 `github.com/<org>/*` ⇒ 是；
    - origin 指向别的 org ⇒ 不是（外来克隆）；
    - origin 读不到 / 解析不出 ⇒ 不是（判不了 ≠ 通过，保守方向）。
    """
    owner = owner_of(repo_dir)
    return owner is not None and owner.lower() == org.lower()


def scoped_name(repo_dir: Path) -> str:
    """仓在矩阵域里的**现名**（改名前残留克隆 ⇒ 归到现名）。"""
    name = repo_dir.name
    if name in KNOWN_STALE_CLONES:
        return KNOWN_STALE_CLONES[name][0]
    return name


def canonical_matrix_dirs(base: Path, org: str = MATRIX_ORG) -> list[Path]:
    """BASE 下属于本矩阵域的根仓目录（**按现名去重后的权威列表**）。

    与 scoped_root_dirs 的区别：后者返回「所有本 org 的目录」（含改名前残留克隆
    与未登记的真幽灵），用于**幽灵根判定**——那里必须看见它们才判红。
    本函数返回「应当参与计数/扫描的仓」：
      - origin 指向 github.com/<org>/* ⇒ 本矩阵域；
      - origin 读不到（第三方 tarball 解压、无 .git）⇒ 按 go.mod 的 module 行
        判定：module 路径属 github.com/<org>/ 才算本矩阵域，否则是第三方件；
      - 改名前残留克隆（authx → kitx）按**现名**归并，与现名目录去重
        （同名冲突时优先取目录名 == 现名的那个）。
    """
    base = Path(base)
    picked: dict[str, Path] = {}
    try:
        entries = sorted(base.iterdir())
    except OSError:
        return []
    for p in entries:
        if not p.is_dir() or not (p / "go.mod").is_file():
            continue
        owner = owner_of(p)
        if owner is not None:
            if owner.lower() != org.lower():
                continue          # 外来 org 的克隆
        else:
            # 读不到 origin ⇒ 只能按 go.mod 的 module 行判归属
            mod = _module_path(p)
            if not mod.lower().startswith(f"github.com/{org.lower()}/"):
                continue          # 第三方件（判不了 ≠ 本矩阵域）
        name = scoped_name(p)
        prev = picked.get(name)
        if prev is None or prev.name != name:
            picked[name] = p
    return [picked[k] for k in sorted(picked)]


def _module_path(repo_dir: Path) -> str:
    """读 go.mod 的 module 行（读不到返回空串）。"""
    try:
        for line in (repo_dir / "go.mod").read_text(encoding="utf-8").splitlines():
            m = re.match(r"^module\s+(\S+)\s*$", line.strip())
            if m:
                return m.group(1)
    except OSError:
        return ""
    return ""


def scoped_root_dirs(base: Path, org: str = MATRIX_ORG,
                     include_foreign: bool = False) -> list[Path]:
    """BASE 下属于本矩阵域的根仓目录（按 origin 归属过滤）。

    `include_foreign=True` ⇒ 额外返回外来 org 的克隆（诊断场景用；
    默认 False —— 外来克隆不进计数、不判幽灵根）。
    """
    base = Path(base)
    out: list[Path] = []
    try:
        entries = sorted(base.iterdir())
    except OSError:
        return out
    for p in entries:
        if not p.is_dir() or not (p / "go.mod").is_file():
            continue
        if include_foreign or is_matrix_scoped(p, org):
            out.append(p)
    return out
