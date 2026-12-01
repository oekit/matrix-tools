#!/usr/bin/env python3
"""生成模块版本矩阵 versions.json（最新 tag / 矩阵内依赖地板 / 破坏性前缀索引）。

用法：
  python3 scripts/gen_versions.py            # 写 docs/public/versions.json（需 SITE）
  python3 scripts/gen_versions.py --stdout   # 打到标准输出
  python3 scripts/gen_versions.py --md       # 同时渲染 markdown 片段到 stdout

输出结构（每模块）：
  {
    "module": "logx",
    "latest": "v0.5.0",
    "nested": [{"path": "hlog", "latest": "v0.1.1"}, ...],
    "matrixDeps": ["core"],
    "breakingIndex": [{"version": "v0.4.0", "line": "…"}, ...]
  }
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(__file__).rsplit("/", 2)[0])
from matrix import (MODULES, ORG, BOM_REPO, repo_dir, ensure_file_clean,  # noqa: E402
                    sibling_deps, remote_tags)

BASE = os.path.abspath(
    os.environ.get("MATRIX_BASE", os.path.join(os.path.dirname(__file__), "..", ".."))
)
SITE = os.environ.get("MATRIX_SITE", str(Path(BASE) / "oekit.github.io"))

# ---------- 破坏性变更抽取（matrix-tools#31） ----------
#
# 旧实现只做「行内含 breaking 关键词」匹配，于是漏掉了 CHANGELOG 里绝大多数
# 破坏性条目——典型如 registry v0.4.0 的
#   ### Breaking
#   - **SPI 包提升至模块根**（与 bootstrap/gormx/... 收平先例一致）：
# 条目行内根本没有 "breaking" 字样（关键词在段标题里），整条被漏收。
# 实测 24 个模块中 5 个模块 15 条 Breaking 记录未进矩阵，registry/nns 的
# breakingIndex 甚至是空数组——下游照矩阵升版直接构建断裂。
#
# 现在的口径是五路**确定性信号**并用：
#   A) 段标题即语义信号：`### Breaking` / `### BREAKING` / `### 不兼容` /
#      `### 破坏性`，以及 conventional commits 的破坏性标记段（标题以 `!` 结尾，
#      如 httpx 的 `### refactor(urlguard)!`）——段内条目一律是破坏性变更；
#   B) 行内信号：条目正文含 breaking / 不兼容 / 破坏性（`- **BREAKING** ...` 风格），
#      用于没有 Breaking 段的模块（pkg / concurrency / core 等）；
#   C) 本仓自身的包路径提升：条目**加粗前缀**同时含「提升」与「模块根」
#      （`**核心包提升到模块根**`）——跨仓一致的确定性措辞，覆盖 bootstrap/hertz/
#      httpx/middleware 等「结构重置但未标 Breaking 段」的仓；
#   D) 条目加粗前缀含 `!`（conventional commits 破坏性标记，如 `**feat!**`）。
#   E) **顶格独立成行的破坏性标记**（`**BREAKING**: ...`，不带 bullet 前缀）——
#      标记行本身即一条条目，其后条目同属该次破坏性变更。gormx v0.6.0 与
#      hertz v0.7.0 的主键类型泛型化正是这种写法，见下方 STANDALONE_BREAK_RE。
#   F) 本仓自身的路径级移除：公开符号整体迁出、删除重复层/废弃转发层、拆为
#      独立子模块、目录正名——**符号或路径在本仓消失**，下游 import 直接断。
#      覆盖 `**refactor(...)**` 段里那些正文不含 breaking 关键词、段标题也
#      不是 Breaking 的条目（logx v0.2.0 嵌套多模块、logx v0.4.0 Sink 迁至
#      logx/sink、logx v0.4.0 Manager 迁至 core/lifecycle、
#      middleware v0.5.0 删除 contrib/ 与 traceid/hmw/）。
#      F 路的两个护栏（缺一不可，否则会收进大量噪音）：
#        ① 路径归属：条目里出现的 oekit 路径标识（`github.com/oekit/<repo>`
#           或 `<repo>/`）必须命中**本仓**。`redisx v0.4.0 import 路径正名
#           data/data/cache → data/cache` 讲的是 data 仓，破坏归属 data，
#           收进 redisx 是错的；
#        ② 方向：只认「移除/迁出/删除/拆分/正名」，不认「迁入/新增」——
#           `timertask redis/v0.2.0 自根包迁入嵌套模块` 是新增位置，不是破坏
#           （根包侧的移除已由 timertask v0.2.0 那条收录）。
#      F 路判定在**合并续行之后**做——路径标识常在续行里（logx v0.2.0 的
#      `github.com/oekit/logx/hlog` 就在第二行），只看首行会漏。
# 六路按 (version, 条目文本) 去重。
#
# 已知边界（机器判不了，不自动收录）：`**refactor(...)**` / `**feat(...)**` /
# `### Changed` 段里的破坏性变更——语义要看人。audit 会把这类「疑似未标注」
# 打成 ⚠ 提示（不阻塞），不静默吞掉。
BREAK_WORD_RE = re.compile(r"(?i)breaking|不兼容|破坏性")
# 否定短语（#330）：「签名不变，零 breaking」一类**明示排除破坏性**的条目，
# 其正文里的 "breaking" 一词只是否定句式的一部分——先剥掉否定短语再做信号 B
# 关键词匹配，否则「零 breaking」自己把自己匹配进破坏性索引。剥除只作用于
# 信号 B：显式 Breaking 段（信号 A）/ 顶格 **BREAKING** 标记（信号 E）/
# conventional `!` 标记（信号 D）都是作者刻意标注，不受否定短语影响。
BREAK_NEGATION_RE = re.compile(r"(?i)零\s*breaking|无\s*breaking|非\s*breaking|非破坏[性]?|零破坏[性]?|不构成\s*breaking")
LINE_CAP = 500


def _cap_line(line: str) -> str:
    """条目文本截断契约（#313）：超过 LINE_CAP 截断并追加 …——下游可从值
    本身判断是否截断（此前 [:200] 无标记静默截断，注释却声称「原文」）。"""
    return line if len(line) <= LINE_CAP else line[:LINE_CAP] + "…"
VERSION_HEAD_RE = re.compile(r"^##\s*\[([^\]]+)\]")
VERSION_HEAD_PLAIN_RE = re.compile(r"^##\s+(v\d+\.\d+\.\d+)\b")
SECTION_HEAD_RE = re.compile(r"^###\s*(.*)$")
ITEM_RE = re.compile(r"^(\s*)-\s+(.*)$")
# 版本头里的「子路径/版本」：**保留完整子路径**（不截到最后一段）。
#
# 旧写法 `[A-Za-z0-9_.-]*/?v\d+\.\d+\.\d+` 只吃**最后一段** ⇒
# `## [observability/tracing/instrumentation/kitexotel/v0.1.0]` 被归一成
# "kitexotel/v0.1.0" ⇒ 与嵌套 tag 前缀
# `observability/tracing/instrumentation/kitexotel/v0.7.7` **对不上** ⇒
# 嵌套模块的 breaking 定位不到具体模块（下游只看到宿主仓里一条看不懂的标签）。
# ⇒ 版本头的路径前缀 = **相对仓根的完整子路径**（与嵌套 tag 前缀同形）。
SEMVER_PATH_RE = re.compile(
    r"(?:[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)*/)?v\d+\.\d+\.\d+")
# 段标题以 `!` 结尾 = conventional commits 的破坏性标记（feat!/refactor!/fix!）
BREAK_SECTION_BANG_RE = re.compile(r"!\s*$")
# 条目加粗前缀：`**核心包提升到模块根**` / `**主包提升至模块根**` / `**SPI 包提升至模块根**`
# ——本仓自身的 import 路径变更（下游构建必断），是跨仓一致的确定性措辞。
# 判据要求「加粗前缀」而非正文任意位置：`- 依赖升级：registry v0.4.0（SPI 包提升至模块根）`
# 讲的是**别仓**的破坏性变更，本仓并无破坏，收进来是噪音。
BOLD_PREFIX_RE = re.compile(r"^\*\*([^*]+)\*\*")
# ---------- E 路：路径级移除 ----------
# 动作词只认「移除/迁出/删除/拆分/正名」——即符号或路径在**本仓**消失。
# 「迁入」「新增」是新位置而非破坏，不触发 E 路。
E_ACTION_RE = re.compile(
    r"(迁至|迁出|"
    r"删除重复层|删除废弃转发层|删除旧适配别名|"
    r"嵌套多模块|各自持有独立 go\.mod|拆为独立|"
    r"目录正名|import 路径正名)"
)
# 路径归属：条目里出现的 oekit 路径标识。`github.com/oekit/<name>` 或 `<name>/`。
E_PATH_RE = re.compile(r"github\.com/oekit/([a-z0-9-]+)|(?<![\w/])([a-z0-9-]+)/")

# G 路：org 限定的**完整**路径（本仓的路径消失 → 必是破坏性）。
# 只认完整限定形式——裸写 `<repo>/<pkg>` 无法判定它指向哪个仓的哪个路径。
G_OWN_PATH_RE = re.compile(r"github\.com/oekit/([a-z0-9][a-z0-9-]*(?:/[a-z0-9][a-z0-9-]*)*)")

# GitHub 的**页面**路径不是 import 路径——`[#8](https://github.com/oekit/<repo>/issues/8)`
# 这类 issue 链接若当成包路径，会让「凡是带 issue 链接的条目」全被误判成路径移除
# （实测：一次性误收 31 条 feat/fix/docs 进来）。
G_URLISH = {"issues", "pull", "pulls", "requests", "blob", "tree", "releases",
            "actions", "wiki", "compare", "discussions", "labels", "milestones",
            "projects", "security", "graphs", "network", "settings"}
# G2：旧 → 新 的路径映射（箭头是**结构性**标记，与中文措辞无关，比词表稳）
G_ARROW_RE = re.compile(r"`?([A-Za-z0-9_./-]+)`?\s*(?:→|->)\s*`?([A-Za-z0-9_./-]+)`?")
# 跟随依赖升级：本仓 API 未变，破坏性归属被依赖仓。
E_DEP_UPGRADE_RE = re.compile(r"^\**(依赖升级|build|fix\(deps\)|实现细节|docs|注|说明|doc)")
# 疑似破坏性但机器判不了的信号（仅用于 audit 提示，不进 breakingIndex）
# 排除 feat——新增功能本身不破坏兼容（`**feat!**` 已被破坏性标记单独收走）。
SUSPECT_ITEM_RE = re.compile(r"^\*\*[^*]*(refactor|fix|change|remove|rename|drop|migrat)[^*]*\*\*", re.I)
SUSPECT_SECTION_RE = re.compile(r"(?i)^(changed|变更|行为变更)\b")
SUSPECT_TEXT_RE = re.compile(r"(结构重置|目录正名|路径变更|历史与旧版本号)")

# ---------- 信号 E：独立成行的破坏性标记（matrix-tools#31 复审补漏） ----------
#
# 上面四路信号都建立在「条目是 `- ` 开头的 bullet」这个前提上，但 CHANGELOG 里
# 还有另一种同样常见的写法——**破坏性标记独占一行，不带 bullet 前缀**：
#
#     ## [v0.6.0] — 2026-10-19
#
#     **BREAKING**: crud/gormrepo 主键类型泛型化（#7 问题 1）——接口全链路加 `ID comparable`
#     泛型参数，文本主键（TEXT PRIMARY KEY）/UUID 等项目可直接实现 crud 契约，不再被写死 int64。
#
#     - crud：`Reader[T]`/`Writer[T]`/... → `[T, ID comparable]`；...
#     - gormrepo：`GormRepository[T]` → `[T, ID comparable]`；...
#
# gormx v0.6.0 与 hertz v0.7.0 的主键类型泛型化正是这种写法。旧实现按
# `line.strip().startswith("-")` 过滤，**整段（含标记行与其后全部条目）被漏收**——
# 而这两条恰恰是下游必断的泛型签名变更（`Reader[T]` → `Reader[T, ID comparable]`）。
# 漏收后 gormx 的 breakingIndex 是空数组，矩阵对下游说谎。
#
# 口径：标记行本身即一条破坏性条目；其后紧跟的条目同属该次破坏性变更，
# 沿用到下一个版本头 / `###` 段头为止（与显式 `### Breaking` 段同一生命周期）。
# 标记行必须**顶格**（不以空白开头）才作数——缩进的 `**breaking**：...` 多为
# 上一条 bullet 的续行（logx 即如此），由信号 B 随父条目一并收录。
STANDALONE_BREAK_RE = re.compile(r"^\*\*[^*]*(?:breaking|不兼容|破坏性)[^*]*\*\*", re.I)


def has_breaking_annotation(section: str) -> bool:
    """版本节是否含「有意识的破坏性变更标注」——BREAKING 标注的**单一判据源**
    （matrix-tools#292：release_train apidiff 门禁 / breakingIndex / audit 三处
    此前各自为政，裸关键词 search 被「无破坏性变更」等无关字样豁免、漏全小写）。

    只认确定性标注形态，不认正文裸词：
      A) 破坏性段标题（### Breaking / ### 不兼容 / 标题带 `!`）——_is_break_section；
      E) 顶格粗体破坏性标记行——STANDALONE_BREAK_RE；
      B) 条目行内加粗破坏性标记——`- **BREAKING** ...`。
    """
    if not section:
        return False
    for raw in section.splitlines():
        line = raw.strip()
        if line.startswith("###") and _is_break_section(line[3:]):
            return True
        if STANDALONE_BREAK_RE.match(raw):
            return True
        m = ITEM_RE.match(raw)
        if m:
            bold = BOLD_PREFIX_RE.match(m.group(2).strip())
            if bold and BREAK_WORD_RE.search(bold.group(1)):
                return True
    return False
# 隐式破坏性段里要排除的「别仓说明」类条目：讲的是依赖地板 / 消费方波次，
# 不是本仓自身的破坏性变更（与信号 C 同一判据）。
#   hertz v0.7.0: `- gormx 地板 v0.5.5 → **v0.6.0**`
#   gormx v0.6.0: `- 消费方波次：data v0.14.0（...）、hertz v0.7.0（...）`
DEP_NOTE_RE = re.compile(
    r"^(?:[A-Za-z0-9_./-]+\s+)?(?:地板\b|依赖|消费方波次|消费方|升级：)")


def _is_dep_note(body: str) -> bool:
    """条目是否只是「别仓的变更说明」（依赖地板 / 消费方波次）。"""
    head = body.strip()
    bold = BOLD_PREFIX_RE.match(head)
    prefix = bold.group(1) if bold else ""
    # 判据落在**加粗前缀或行首**上：`- 依赖升级：registry v0.4.0（...）` 讲别仓，
    # 但 `- 新增 WithIDParser` 讲本仓自身——不能只看正文里有没有「依赖」二字。
    if prefix and DEP_NOTE_RE.match(prefix):
        return True
    return bool(DEP_NOTE_RE.match(head)) and not bold


def _remote_tags(repo: str) -> list[str]:
    """读远端仓库的全部 tag（#5 根因修复：本地 clone 的 tag 可能没 fetch，
    生成「generatedAt 很新但内容陈旧」的 versions.json——比明显陈旧更有害）。

    #79：失败**不再**静默回退本地 tag——那恰好把本函数要防的形态原样放回来，
    且无任何告警（产物 versions.json 与 BOM 会因此静默陈旧并流向消费方）。
    改为统一走 matrix.remote_tags：origin 失败 ⇒ 换 canonical HTTPS ⇒
    仍失败则抛 RemoteReadError（读不到 ≠ 没有）。
    """
    return _sort_tags_desc(remote_tags(repo, BASE))


def _sort_tags_desc(tags: list[str]) -> list[str]:
    def key(t: str):
        # 取最后一段做 semver 排序（嵌套前缀 hlog/v0.1.2 → v0.1.2）
        ver = t.rsplit("/", 1)[-1]
        m = re.match(r"v(\d+)\.(\d+)\.(\d+)", ver)
        if not m:
            return (0, 0, 0, t)
        return (-int(m.group(1)), -int(m.group(2)), -int(m.group(3)), t)
    return sorted(tags, key=key)


def latest_version(repo: str) -> str | None:
    for t in _remote_tags(repo):
        if "/" not in t:  # 根模块 tag
            return t
    return None


def _ensure_tags(repo: str, wanted: list[str]) -> None:
    """确保本地 clone 有这些 tag（缺则 `git fetch --tags`）。

    为什么需要：hostVersion 靠 **commit 祖先关系**推导，而 ls-remote 只给
    tag 名、给不出 commit ⇒ 必须读本地 git。而 `git pull` **不带 --tags**
    ⇒ 嵌套 tag 常常只在本地缺失 ⇒ 推导静默失败（host_version 返回 None）
    ⇒ 产物丢掉 hostVersion 字段，且没有任何输出说明原因（2026-10-28 实测：
    logx/hlog 的 hostVersion 消失、矩阵门禁随即判红）。

    ⚠️ **wanted 必须是「候选集所需的全部 tag」，不只是被推导的那个**
    （matrix-tools#223）：`host_version` 的候选集 = 该仓**全部父仓根 tag**
    （`vX.Y.Z` 形态），取其中「commit 是嵌套 tag 祖先」的最新者。
    ⇒ 只 ensure 嵌套 tag 本身时，**父仓根 tag 仍可能只在本地缺失** ⇒
    候选集少一个 ⇒ `max()` 落到**上一个**版本 ⇒ **静默降级成旧值**
    （实测：本地缺 `v0.8.2` ⇒ 返回 `v0.8.1`，**零告警**）。
    ⇒ 错值比丢字段更隐蔽（丢字段门禁立刻判红，错值会被当成事实）。

    ⇒ 因此这里检查的是「wanted 全部在本地」，且调用方必须把
    **父仓根 tag 一并传进来**（见 `nested_versions`）。
    """
    d = repo_dir(repo, BASE)
    try:
        have = set(subprocess.check_output(
            ["git", "-C", str(d), "tag", "--list"], text=True,
            stderr=subprocess.DEVNULL).split())
    except Exception:  # noqa: BLE001 — git 不可用时不该让生成器崩
        return
    if not [t for t in wanted if t not in have]:
        return
    try:
        subprocess.run(["git", "-C", str(d), "fetch", "--tags", "--quiet", "origin"],
                       capture_output=True, text=True, timeout=180)
    except Exception:  # noqa: BLE001 — 拿不到就由调用方报「读不到」
        pass


def _local_tag_names(repo: str) -> set[str]:
    """本地 clone 里真实存在的 tag 名集合（读不到 ⇒ 空集，调用方须自行判「读不到」）。"""
    try:
        return set(subprocess.check_output(
            ["git", "-C", str(repo_dir(repo, BASE)), "tag", "--list"], text=True,
            stderr=subprocess.DEVNULL).split())
    except Exception:  # noqa: BLE001 — git 不可用时不该让生成器崩
        return set()


def _remote_root_tags(repo: str) -> list[str]:
    """远端该仓的**父仓根 tag**（`vX.Y.Z` 形态，无 "/"）——候选集的全集。

    这是「候选集应该有多大」的**权威答案**：远端 tag 列表由 `matrix.remote_tags`
    读（canonical HTTPS 优先，读不到抛 RemoteReadError ⇒ 绝不用本地 tag 顶替）。
    """
    return [t for t in _remote_tags(repo)
            if "/" not in t and re.fullmatch(r"v\d+\.\d+\.\d+", t)]


def _local_tag_meta(repo: str) -> dict[str, tuple[str, int]]:
    """本地 clone 的 tag → (commit sha, commit unix 时间)。

    嵌套模块的「对应父仓版本」要靠 **commit 祖先关系**推：ls-remote 只给 tag 名，
    给不出 commit，所以这一路必须读本地 git。
    """
    d = repo_dir(repo, BASE)
    try:
        out = subprocess.check_output(
            ["git", "-C", str(d), "for-each-ref",
             "--format=%(refname:short)|%(objectname)|%(*objectname)",
             "refs/tags"], text=True, stderr=subprocess.DEVNULL)
    except Exception:  # noqa: BLE001 — git 不可用时不该让生成器崩
        return {}
    meta: dict[str, tuple[str, int]] = {}
    for line in out.splitlines():
        parts = line.split("|")
        if len(parts) < 3:
            continue
        name, obj, deref = parts[0], parts[1], parts[2]
        meta[name] = (deref or obj, 0)
    # commit 时间戳：一次 git log 批量取（annotated tag 用 %(*ct) 拿被指向的 commit）
    try:
        rows = subprocess.check_output(
            ["git", "-C", str(d), "for-each-ref",
             "--format=%(refname:short)|%(creatordate:unix)|%(*creatordate:unix)",
             "refs/tags"], text=True, stderr=subprocess.DEVNULL)
        for line in rows.splitlines():
            p = line.split("|")
            if len(p) < 3 or p[0] not in meta:
                continue
            ct = p[2] if p[2] else p[1]
            try:
                meta[p[0]] = (meta[p[0]][0], int(ct))
            except ValueError:
                pass
    except Exception:  # noqa: BLE001
        pass
    return meta


def _is_ancestor(repo: str, a: str, b: str) -> bool:
    """a 是 b 的祖先（a 更早）。"""
    try:
        return subprocess.run(
            ["git", "-C", str(repo_dir(repo, BASE)), "merge-base", "--is-ancestor", a, b],
            capture_output=True, text=True).returncode == 0
    except Exception:  # noqa: BLE001
        return False


def _ver_key(v: str) -> tuple:
    m = re.match(r"v(\d+)\.(\d+)\.(\d+)", v)
    return tuple(int(x) for x in m.groups()) if m else (0, 0, 0)


def host_version(repo: str, nested_tag: str, meta: dict[str, tuple[str, int]],
                 expected_roots: list[str] | None = None) -> str | None:
    """嵌套发布对应的**父仓版本**（判据：commit 祖先关系，客观事实）。

    语义：父仓根 tag 的 commit 是该嵌套发布 commit 的祖先 ⇒ 该嵌套发布发生在
    那个父仓版本「之后、下一个父仓版本之前」。取满足条件里**最新**的父仓版本，
    即「这次嵌套发布所处的父仓版本区间」。

    例：logx/sink v0.1.0 的 commit 晚于 logx v0.4.0 的 commit、早于 v0.4.1
    ⇒ hostVersion = logx v0.4.0。

    限制（写在这里，也写进注释）：只能表达「**现在**仍成立」的对应关系——
    嵌套模块被移除后又重新加回时，历史对应关系会与当前源码树不一致；本字段
    描述的是发布历史的事实，不是当前源码树的事实。

    ★ **完备性断言**（matrix-tools#223）：`expected_roots` 是**远端**该仓的
    父仓根 tag 全集（权威）。本地 `meta` 必须**覆盖**它，否则候选集不完整 ⇒
    `max()` 会落到**上一个**版本 ⇒ **静默降级成旧值**（错值比丢字段更隐蔽：
    丢字段门禁立刻判红，错值会被当成事实）。
    ⇒ 覆盖不全时**一律 fail closed**（返回 None + 显式告警），**绝不**返回旧值。

    ⚠️ 为什么「远端有、本地缺」必须算**不完备**而不是「取次新」：
    候选集少一个 tag，**可能**正好少了「正确答案那个」——本地缺 `v0.8.2` 时
    返回 `v0.8.1`，而正确答案是 `v0.8.2` ⇒ 这不是「退化」，是**错**。
    """
    sha = meta.get(nested_tag, (None, 0))[0]
    if not sha:
        # **读不到 ≠ 没有**（#79/#96 同族）：本地 clone 缺这个 tag 时，
        # 静默返回 None ⇒ 产物里嵌套条目**丢掉 hostVersion 字段** ⇒
        # 下游看不到「这次嵌套发布对应哪个父仓版本」，而门禁按 tag 日期
        # 推导出别的值 ⇒ 发布后矩阵永远判红，且没有任何输出说明原因。
        # ⇒ 这里明确喊出来（调用方已先 fetch --tags，落到这里说明真的拿不到）。
        print(f"⚠️ 嵌套 tag {nested_tag} 在本地 clone 里找不到 ⇒ 无法推导对应父仓版本"
              f"（本地缺 tag ⇒ 请 `git fetch --tags`；本地产物将缺 hostVersion）")
        return None
    # ★ **完备性断言**（#223）：本地候选集必须覆盖远端父仓根 tag 全集。
    #   不覆盖 ⇒ 候选集缺项 ⇒ max() 可能落到次新值 ⇒ **静默降级成错值**。
    #   ⇒ 这里 fail closed（返回 None + 显式告警），把「缺 hostVersion 字段」
    #   这个**可被门禁抓到**的形态，换掉「字段在、值是错的」这个抓不到的形态。
    if expected_roots is not None:
        local_roots = {n for n in meta
                       if "/" not in n and re.fullmatch(r"v\d+\.\d+\.\d+", n)}
        missing = sorted(set(expected_roots) - local_roots)
        if missing:
            print(f"⚠️ {repo}: 本地 clone 缺父仓根 tag {missing} ⇒ "
                  f"hostVersion 的候选集不完整 ⇒ **拒绝推导**（返回 None，"
                  f"本地产物将缺 hostVersion 字段）"
                  f"——否则会静默降级成旧值（错值比缺字段更隐蔽）")
            return None
    cands: list[tuple[tuple, tuple, str]] = []
    for name, (s, ct) in meta.items():
        if "/" in name or not re.fullmatch(r"v\d+\.\d+\.\d+", name):
            continue
        if _is_ancestor(repo, s, sha):
            cands.append(((_ver_key(name), ct), _ver_key(name), name))
    if not cands:
        return None
    return max(cands)[2]


def nested_versions(repo: str, breaking_by_module: dict[str, list[dict]] | None = None) -> list[dict]:
    """嵌套模块条目：[{path, latest, hostVersion?, breakingIndex}]。

    ⚠️ `breakingIndex` = **该嵌套模块自己**的破坏性变更（改造C）：
    嵌套模块的 breaking 此前**只**折叠在宿主仓的 breakingIndex 里（且版本号
    带斜杠标签）⇒ 下游定位不到具体模块。现在嵌套条目**自带** breakingIndex，
    版本号形态 = 「相对仓根的完整子路径/版本」（如
    `observability/tracing/instrumentation/kitexotel/v0.1.0`）⇒ 与嵌套
    tag 前缀同形，与 BOM 的 Module.Path 一一对应。
    """
    if breaking_by_module is None:
        breaking_by_module = breaking_index_by_module(repo)
    by_path: dict[str, str] = {}
    for tag in _remote_tags(repo):
        # 格式: hlog/v0.1.1；多层嵌套也成立（Go 的子目录模块 tag 规则要求
        # tag 带**完整子路径**）：observability/tracing/instrumentation/kitexotel/v0.1.0
        # ⇒ 必须 rsplit（按最后一个 "/" 切），split 会把多层路径切错。
        if "/" not in tag:
            continue
        path, ver = tag.rsplit("/", 1)
        if path not in by_path:
            by_path[path] = ver
    if not by_path:
        return []
    meta = _local_tag_meta(repo)
    out: list[dict] = []
    # ★ **候选集全集**（#223）：`host_version` 的候选集 = 该仓**全部父仓根 tag**
    #   ⇒ 必须 ensure 它们全在本地，否则候选集缺项 ⇒ max() 落到次新值
    #   ⇒ **静默降级成旧值**（实测：缺 v0.8.2 ⇒ 返回 v0.8.1，零告警）。
    #   这里用**远端** tag 列表做全集（权威读，读不到会抛而不是用本地顶替）。
    try:
        expected_roots = _remote_root_tags(repo)
    except Exception as e:  # noqa: BLE001 — 远端读不到 ⇒ 判据不可信 ⇒ 不猜
        print(f"⚠️ {repo}: 远端 tag 读不到（{e}）⇒ 无法确定 hostVersion 的候选集全集"
              f" ⇒ 本地产物将缺 hostVersion 字段")
        expected_roots = None
    for p, v in sorted(by_path.items()):
        # 已被撤回的嵌套模块（tag 还在、目录已删）**不登记**——矩阵说的是
        # 「现在可按需取用的东西」，登记一个已废弃的模块会让下游装到废弃品
        # （实测：data/all 已由 data v0.5.0 声明 retract，目录已不存在）。
        if not (repo_dir(repo, BASE) / p).is_dir():
            continue
        item: dict = {"path": p, "latest": v,
                      "breakingIndex": list(breaking_by_module.get(p, []))}
        nested_tag = f"{p}/{v}"
        # **先确保本地有这些 tag**：hostVersion 靠 **commit 祖先关系**推导，
        # 而 ls-remote 只给 tag 名、给不出 commit ⇒ 必须读本地 git。
        # 本地 clone 若缺 tag（`git pull` 不带 --tags ⇒ 嵌套 tag 常常缺），
        # 推导会**静默失败**（返回 None）⇒ 产物丢掉 hostVersion 字段。
        # ⚠️ wanted 必须含**父仓根 tag 全集**（#223）：候选集 = 父仓根 tag，
        # 只 ensure 嵌套 tag ⇒ 父仓根 tag 仍可能缺 ⇒ 候选集缺项 ⇒ 静默降级。
        _ensure_tags(repo, [nested_tag] + (expected_roots or []))
        meta = _local_tag_meta(repo)
        hv = host_version(repo, nested_tag, meta, expected_roots=expected_roots)
        if hv:
            item["hostVersion"] = hv
        out.append(item)
    return out


def _normalize_version(raw: str) -> str | None:
    """CHANGELOG 版本头 → 规范化版本串。

    `## [v0.4.2] — 2026-10-19` → "v0.4.2"
    `## [hlog/v0.1.3 + kitexlog/v0.1.3] — ...` → "hlog/v0.1.3 + kitexlog/v0.1.3"
    `## [Unreleased]` → None（未发布，不进索引）
    """
    raw = raw.strip()
    if not raw or raw.lower() in ("unreleased", "未发布", "unreleased/未发布"):
        return None
    parts = SEMVER_PATH_RE.findall(raw)
    if not parts:
        return None
    return parts[0] if len(parts) == 1 else " + ".join(parts)


def _is_break_section(title: str) -> bool:
    """段标题是否构成「该段条目一律是破坏性变更」的确定性信号。"""
    title = title.strip()
    if BREAK_WORD_RE.search(title):
        return True
    return bool(BREAK_SECTION_BANG_RE.search(title))


def _resolve_own(repo: str, base: str | None = None, org_qualified: bool = False):
    """把条目里的路径引用解析成「相对工作区根」的路径，或 None（不是本仓的）。

    org_qualified=True  → `github.com/oekit/<repo>/<rest>`：要求 <repo> 命中本仓，
                           否则归属别仓（redisx 的 data/data/cache 讲的是 data 仓）。
    org_qualified=False → 短形式 `<a>/<b>…`：<a> 若是已知仓名且不是本仓 → 归属别仓，
                           否则视为**本仓的相对路径**（hertz 的 `observability/...`）。
    """
    root = Path(base or BASE)
    if org_qualified:
        if repo not in MODULES:
            return None
        return root / repo
    return root / repo


def _has_dead_own_path(text: str, repo: str, base: str | None = None) -> bool:
    """G 路：本仓的路径在**当前源码树里已不存在** → 下游 import 直接断 → 必是破坏性。

    E 路靠**动作词表**判「这是路径移除」，但 CHANGELOG 的措辞不受控：
      · hertz v0.5.1 写「**子包收成一级**」「**适配器扁平化**」「**可观测路径收拢**」
      · bootstrap v0.5.0 写「**healthz 路径同步**」
    这些措辞都不在 E_ACTION_RE 里 → 实测 4 条死路径
    （hertz/hertz/health/redischeck、hertz/observability/tracing/instrumentation/hertzotel
      与 hertztracer、bootstrap/bootstrap/healthz）**全都没进 breakingIndex**，
    而下游 import 那些路径会直接构建失败、矩阵却对下游说「无破坏性变更」。

    本路判据是**客观事实**而非措辞，两条：
      G1 条目里出现**本仓的完整 org 路径**（github.com/oekit/<repo>/…）且该路径已不存在；
      G2 条目形如 `旧 → 新`，且**新路径解析到本仓后存在、旧路径解析到本仓后不存在**。

    G2 的双向判定是关键：它天然排除了「别仓的路径」与「第三方路径」——
      · redisx 的 `data/data/cache` → `data/cache`：新路径在 redisx 下不存在 → 跳过（归属 data 仓）
      · llm 的 `eino/schema` → …：新路径在 llm 下不存在 → 跳过（第三方路径）
      · hertz 的 `hertz/health` → `health`：新路径在 hertz 下存在、旧的不存在 → 收录 ✓

    方向性也天然自带：迁入的条目引用的是**新**路径（新路径是活的 → 不触发）。
    """
    if not repo:
        return False
    root = Path(base or BASE)

    # ---- G1：本仓的完整 org 路径已不存在 ----
    for m in G_OWN_PATH_RE.finditer(text):
        rel = m.group(1).rstrip("/")
        if not rel or rel.split("/")[0] != repo:
            continue          # 归属别仓
        segs = rel.split("/")
        if len(segs) >= 2 and segs[1] in G_URLISH:
            continue          # issue/pull 链接不是 import 路径
        if not (root / rel).exists():
            return True

    # ---- G2：旧 → 新 双向判定 ----
    for old, new in G_ARROW_RE.findall(text):
        o = old.strip().strip("`").rstrip("/")
        n = new.strip().strip("`").rstrip("/")
        if not o or not n:
            continue
        if any(s in G_URLISH for s in o.split("/")[1:2]) or any(s in G_URLISH for s in n.split("/")[1:2]):
            continue          # issue/pull 链接不是 import 路径
        o_rel, n_rel = _rel_for_arrow(o, repo, root), _rel_for_arrow(n, repo, root)
        if o_rel is None or n_rel is None:
            continue
        if not o_rel.exists() and n_rel.exists():
            return True
    return False


def _rel_for_arrow(path: str, repo: str, root: Path):
    """把箭头两侧的路径解析成相对工作区根的 Path；不属本仓则 None。"""
    if path.startswith("github.com/oekit/"):
        rest = path[len("github.com/oekit/"):].rstrip("/")
        if not rest or rest.split("/")[0] != repo:
            return None          # 归属别仓
        return root / rest
    # 短形式：首段若是**别的**仓名 → 归属别仓
    head = path.split("/", 1)[0]
    if head in MODULES and head != repo:
        return None
    return root / repo / path


def _is_path_removal(text: str, repo: str) -> bool:
    """E 路：本仓自身的路径级移除（符号或路径在本仓消失 → 下游 import 断）。

    `text` 必须是**合并续行后的完整条目**——路径标识常在续行里
    （logx v0.2.0 的 `github.com/oekit/logx/hlog` 就在第二行），
    只看首行会漏。

    两个护栏缺一不可：
      ① 路径归属——条目里出现的 oekit 路径标识必须命中**本仓**。
         `redisx v0.4.0 import 路径正名 data/data/cache → data/cache` 讲的是
         data 仓，破坏归属 data，收进 redisx 是错的；
      ② 方向——只认「移除/迁出/删除/拆分/正名」，不认「迁入/新增」。
         `timertask redis/v0.2.0 自根包迁入嵌套模块` 是新增位置，不是破坏
         （根包侧的移除已由 timertask v0.2.0 那条收录）。

    `repo` 为空（无法判定归属）时一律不收——宁可漏，不误收。
    """
    if not repo:
        return False
    if not E_ACTION_RE.search(text):
        return False
    if E_DEP_UPGRADE_RE.match(text.strip()):
        return False
    names = set()
    for m in E_PATH_RE.finditer(text):
        names.add(m.group(1) or m.group(2) or "")
    names.discard("")
    # 路径标识里必须出现本仓，否则是「跟随别仓」的变更
    return repo in names


def parse_changelog_breaking(text: str, repo: str = "") -> tuple[list[dict], list[dict]]:
    """解析 CHANGELOG 文本 → (破坏性条目, 疑似破坏性条目)。

    破坏性条目形如 {"version": "v0.4.0", "line": "…"}。
    疑似条目（`**refactor(...)**` / `### Changed` 段——机器判不了语义）单独返回，
    供 audit 打提示，不进 breakingIndex。
    `repo` 供 E 路判定路径归属（谁的仓）。
    """
    items: list[dict] = []
    suspects: list[dict] = []
    seen: set[tuple[str, str]] = set()
    seen_suspect: set[tuple[str, str]] = set()
    cur_version: str | None = None
    in_break = False
    implicit_break = False
    in_suspect_section = False
    buf: list[str] = []
    keep = False
    suspect = False

    def flush():
        nonlocal buf, keep, suspect
        if buf:
            line = re.sub(r"\s+", " ", " ".join(s.strip() for s in buf)).strip()
            # 信号 E 在**合并续行后**判定：路径标识常在续行里
            # G 路在**合并续行后**判定：路径标识常在续行里
            if cur_version and (keep or _is_path_removal(line, repo)
                               or _has_dead_own_path(line, repo)):
                key = (cur_version, line)
                if key not in seen:
                    seen.add(key)
                    items.append({"version": cur_version, "line": _cap_line(line)})
            elif cur_version and suspect:
                key = (cur_version, line)
                if key not in seen_suspect:
                    seen_suspect.add(key)
                    suspects.append({"version": cur_version, "line": _cap_line(line)})
        buf = []
        keep = False
        suspect = False

    for raw_line in text.splitlines():
        m = VERSION_HEAD_RE.match(raw_line)
        if m:
            flush()
            cur_version = _normalize_version(m.group(1))
            in_break = implicit_break = in_suspect_section = False
            continue
        m = VERSION_HEAD_PLAIN_RE.match(raw_line)
        if m:
            flush()
            cur_version = m.group(1)
            in_break = implicit_break = in_suspect_section = False
            continue
        m = SECTION_HEAD_RE.match(raw_line)
        if m:
            flush()
            title = m.group(1)
            in_break = _is_break_section(title)
            # 显式 `### Breaking` 段内的一切条目都算数，包括「别仓说明」——
            # 是作者**刻意**放进 Breaking 段的。隐式段（信号 E）才排除。
            implicit_break = False
            in_suspect_section = bool(SUSPECT_SECTION_RE.match(title.strip()))
            continue
        # 信号 E：顶格独立成行的破坏性标记（`**BREAKING**: ...`）——标记行本身
        # 即一条条目，并开启隐式破坏性段（沿用到下一个版本头 / `###` 段头）。
        m = STANDALONE_BREAK_RE.match(raw_line)
        if m:
            flush()
            in_break = implicit_break = True
            in_suspect_section = False
            buf = [raw_line.strip()]
            keep = True
            continue
        m = ITEM_RE.match(raw_line)
        if m:
            flush()
            body = m.group(2)
            buf = [body]
            # 信号 A：处于 Breaking 段内；信号 B：条目正文自带破坏性关键词；
            # 信号 C：本仓自身的包路径提升（加粗前缀含「提升」+「模块根」）
            bold = BOLD_PREFIX_RE.match(body.strip())
            prefix = bold.group(1) if bold else ""
            keep = (
                in_break
                or bool(BREAK_WORD_RE.search(BREAK_NEGATION_RE.sub("", body)))
                or ("提升" in prefix and "模块根" in prefix)
                # 信号 D：conventional commits 的破坏性标记（`**feat!**` / `**fix!**`）
                or ("!" in prefix)
            )
            # 隐式段（信号 E）里的「别仓说明」不算本仓的破坏性变更
            if keep and implicit_break and _is_dep_note(body):
                keep = False
            suspect = (not keep) and (
                in_suspect_section or bool(SUSPECT_ITEM_RE.match(body.strip()))
            )
            continue
        # 续行（缩进的非条目行）：并入当前条目
        if buf and raw_line.strip() and raw_line[:1] in (" ", "\t"):
            buf.append(raw_line)
            continue
        # 版本段首行的自由描述（如「仓库结构重置后的首个版本…」）——机器判不了
        # 是不是破坏性，记为疑似供 audit 提示
        if not buf and cur_version and raw_line.strip() and not raw_line.startswith("#") \
                and SUSPECT_TEXT_RE.search(raw_line):
            suspects.append({"version": cur_version, "line": _cap_line(re.sub(r"\s+", " ", raw_line.strip()))})
        flush()

    flush()
    return items, suspects


def _prefix_version(v: str, prefix: str) -> str:
    """给版本号加嵌套模块前缀（`hlog/v0.1.3`）。已是 path/version 形式的不重复加。"""
    if not prefix:
        return v
    out = []
    for part in v.split(" + "):
        p = part.strip()
        out.append(p if "/" in p else f"{prefix}{p}")
    return " + ".join(out)


def _scan_changelog(path: Path, prefix: str = "", repo: str = "") -> list[dict]:
    """扫一个 CHANGELOG.md 的破坏性条目（版本号按 prefix 加嵌套模块前缀）。"""
    if not path.exists():
        return []
    text = path.read_text(encoding="utf-8")
    items, _ = parse_changelog_breaking(text, repo=repo)
    for it in items:
        it["version"] = _prefix_version(it["version"], prefix)
    return items


def _nested_module_dirs(root: Path) -> list[tuple[Path, str]]:
    """仓内**全部深度**的嵌套模块目录 → [(目录, 相对仓根的完整子路径)]。

    ⚠️ **必须扫任意深度**（实测 2026-11-03）：旧写法 `root.glob("*/go.mod")`
    只扫**一层** ⇒ 深度 4 的 kitexotel
    （`observability/tracing/instrumentation/kitexotel`）**没有自己的
    go.mod 被认成嵌套模块** ⇒ 它的**独立 CHANGELOG 脱离判据**（它的破坏性
    变更一条都进不了索引）。

    ⚠️ 子路径必须是**相对仓根的完整子路径**（不是 `sub.name` 最后一段）：
    嵌套 tag 的前缀是完整子路径（`observability/tracing/instrumentation/
    kitexotel/v0.7.7`）⇒ 用最后一段做前缀会与 tag 对不上，breaking 落不到
    正确标签上。

    排除 `.git` / `vendor`：依赖仓的 vendor 不是本仓的嵌套模块。
    """
    out: list[tuple[Path, str]] = []
    for gomod in sorted(root.glob("**/go.mod")):
        if gomod.parent == root:
            continue          # 仓根本身不是嵌套模块
        if ".git" in gomod.parts or "vendor" in gomod.parts:
            continue
        out.append((gomod.parent, gomod.parent.relative_to(root).as_posix()))
    return out


def _dedupe_breaking(items: list[dict]) -> list[dict]:
    """按 (version, line) 去重（保序）。

    为什么需要：同一条破坏性变更可能**同时**出现在宿主仓 CHANGELOG 的嵌套段
    与嵌套模块自己的 CHANGELOG 里（两份 CHANGELOG 镜像同一段内容）⇒
    不去重 ⇒ 同一次破坏性变更在索引里出现两次（下游看到重复条目）。
    """
    seen: set[tuple[str, str]] = set()
    out: list[dict] = []
    for it in items:
        key = (it.get("version", ""), it.get("line", ""))
        if key in seen:
            continue
        seen.add(key)
        out.append(it)
    return out


def _split_by_module(items: list[dict]) -> dict[str, list[dict]]:
    """breaking 条目按**模块**拆分：{"": 根模块条目, "<相对子路径>": 嵌套条目}。

    归属判据 = **版本号的前缀**（= 该模块相对仓根的子路径）：嵌套条目的
    版本号形如 `obs/v0.2.14`，前缀 `obs` ⇒ 归属嵌套模块 `obs`；
    根模块条目没有前缀 ⇒ 归属 ""（宿主仓根模块）。

    ⚠️ 复合版本号（`a/v1.0.0 + b/v2.0.0`，罕见）按**首段**归属，并在
    注释里记一笔——当前数据里不存在这种形态（实测 0 条）。
    """
    out: dict[str, list[dict]] = {}
    for it in items:
        v = str(it.get("version", ""))
        head = v.split(" + ")[0]
        prefix = head.rsplit("/", 1)[0] if "/" in head else ""
        out.setdefault(prefix, []).append(it)
    return out


def breaking_index(repo: str) -> list[dict]:
    """扫 CHANGELOG.md，收集 breaking 事件 → {version, line}。

    范围 = 根模块 CHANGELOG + 各嵌套模块的 CHANGELOG（**任意深度**的子目录
    含 go.mod 者）。嵌套模块的版本号带**相对仓根的完整子路径**前缀
    （如 `redis/v0.2.0`、`observability/tracing/instrumentation/kitexotel/
    v0.1.0`）——嵌套模块的破坏性变更同样是下游必断的（如 timertask v0.2.0
    把 Redis 后端迁至嵌套模块），只扫根 CHANGELOG 会漏掉它们。

    ⚠️ 本函数是**全量集合**（根模块 + 嵌套模块）——audit 的双向门禁
    （`check_breaking_index`：逐条比对「产物 vs 解析器输出」）与 breaking
    oracle（要求**每个** CHANGELOG 段的破坏性标记都被索引覆盖）都按这个
    口径。**按模块拆分**请用 :func:`breaking_index_by_module`。
    """
    root = repo_dir(repo, BASE)
    items = _scan_changelog(root / "CHANGELOG.md", repo=repo)
    for sub, rel in _nested_module_dirs(root):
        # 嵌套模块的路径标识是 `github.com/oekit/<root>/<rel>`，归属判据认根仓名；
        # 前缀用**完整子路径**（与嵌套 tag 前缀同形）
        items.extend(_scan_changelog(sub / "CHANGELOG.md", prefix=f"{rel}/", repo=repo))
    return _dedupe_breaking(items)


def breaking_index_by_module(repo: str) -> dict[str, list[dict]]:
    """breaking 条目**按模块**拆分：{"": 根模块, "<相对子路径>": 嵌套模块}。

    键是**相对仓根的子路径**（根模块用空串）⇒ 调用方自己拼完整模块路径
    （`github.com/oekit/<repo>` / `github.com/oekit/<repo>/<子路径>`）。
    """
    return _split_by_module(breaking_index(repo))


# ---------- 疑似破坏性的**人工裁决登记**（matrix-tools#323） ----------
#
# 机器判不了语义（`**refactor(...)**` / `### Changed` 段等），audit 只能打 ⚠
# 提示人看。人看过之后必须给结论：条目**真破坏**（消费方要改代码/配置/集成，
# 或运行时契约不兼容）还是**不破坏**（内部重构/依赖地板升级/契约对齐修复/
# 版本线重置基线说明/保留 Deprecated 别名的迁移）。
#
# 登记表 = `scripts/breaking_suspects_known.json`，每条按
# (repo, version, line_prefix) **精确锚定** CHANGELOG 里的疑似条目：
#   - verdict=not-breaking ⇒ 不再重复提示（已裁决）；
#   - verdict=breaking     ⇒ **仍然提示**（「已裁决为破坏性但源仓未标 BREAKING」），
#     待源仓补标注后由本生成器收入 breakingIndex——不静默吞掉真破坏；
#   - 锚点失配/命中多条 ⇒ audit 判红（CHANGELOG 改了，裁决必须重新核）。
#
# 为什么不直接手改 breakingIndex：产物必须与解析器输出逐条一致（audit 双向
# 门禁）；手改会报「多出 CHANGELOG 里没有的条目」。真破坏的收口路径是源仓
# 补 BREAKING 标注 → 重新生成产物。
ADJUDICATIONS_PATH = Path(__file__).with_name("breaking_suspects_known.json")
ADJUDICATION_VERDICTS = {"breaking", "not-breaking"}


def _norm_ws(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip()


def load_breaking_adjudications(path=None) -> list[dict]:
    """读人工裁决登记表；形状/必填字段不合法 ⇒ 抛 ValueError（fail-loud）。"""
    p = Path(path) if path else ADJUDICATIONS_PATH
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except FileNotFoundError as e:
        raise ValueError(f"breaking 裁决登记表不存在：{p}") from e
    known = data.get("known")
    if not isinstance(known, list):
        raise ValueError(f"{p}: 缺 known 数组")
    out = []
    seen = set()
    for i, item in enumerate(known):
        if not isinstance(item, dict):
            raise ValueError(f"{p}: known[{i}] 不是对象")
        missing = [k for k in ("repo", "version", "line_prefix", "verdict", "reason")
                   if not str(item.get(k) or "").strip()]
        if missing:
            raise ValueError(f"{p}: known[{i}] 缺字段 {missing}")
        verdict = item["verdict"]
        if verdict not in ADJUDICATION_VERDICTS:
            raise ValueError(f"{p}: known[{i}] verdict={verdict!r} 不在 "
                             f"{sorted(ADJUDICATION_VERDICTS)}")
        prefix = _norm_ws(item["line_prefix"])
        if len(prefix) < 12:
            raise ValueError(f"{p}: known[{i}] line_prefix 过短（<12 字符，锚点会误伤）")
        key = (item["repo"], item["version"], prefix)
        if key in seen:
            raise ValueError(f"{p}: known[{i}] 与前面的条目重复：{key}")
        seen.add(key)
        out.append({
            "repo": item["repo"],
            "version": item["version"],
            "line_prefix": prefix,
            "verdict": verdict,
            "reason": item["reason"].strip(),
            "ref": str(item.get("ref") or "").strip(),
        })
    return out


def _adjudication_match(entry: dict, suspect: dict, repo: str) -> bool:
    return (entry["repo"] == repo
            and entry["version"] == suspect.get("version", "")
            and _norm_ws(suspect.get("line", "")).startswith(entry["line_prefix"]))


def _raw_breaking_suspects(repo: str) -> list[dict]:
    """未经过人工裁决过滤的疑似条目（audit 的锚点校验用这个口径）。"""
    root = repo_dir(repo, BASE)
    out = []
    sources = [(root / "CHANGELOG.md", "")] + [
        (sub / "CHANGELOG.md", f"{rel}/") for sub, rel in _nested_module_dirs(root)
    ]
    for path, prefix in sources:
        if not path.exists():
            continue
        _, suspects = parse_changelog_breaking(path.read_text(encoding="utf-8"), repo=repo)
        for s in suspects:
            s["version"] = _prefix_version(s["version"], prefix)
        out.extend(suspects)
    return out


def breaking_suspects(repo: str, adjudications_path=None) -> list[dict]:
    """扫 CHANGELOG.md，收集「疑似破坏性但机器判不了」的条目（供 audit 提示）。

    已裁决为 `not-breaking` 的条目按登记表精确锚定后不再返回；已裁决为
    `breaking` 的条目**照样返回**，并附 `adjudication` 字段——audit 必须把它
    显示为「真破坏但源仓未标注」，不能静默吞掉。

    锚点**必须唯一命中**：一个 line_prefix 同时命中多条 ⇒ 不据此过滤/标注
    （宁可多提示，不可误吞），由 audit 的 check_breaking_adjudications 判红。
    """
    out = _raw_breaking_suspects(repo)
    if not out:
        return out
    known = load_breaking_adjudications(adjudications_path)
    # 登记条目**自身**必须唯一命中一条疑似条目；命中 0/多条 ⇒ 该条目不参与
    # 过滤/标注（否则一个短前缀会把多条疑似条目一起吞掉）。命中多条由
    # unanchored_breaking_adjudications 报出，audit 判红。
    counts = [0] * len(known)
    for s in out:
        for i, e in enumerate(known):
            if _adjudication_match(e, s, repo):
                counts[i] += 1
    usable = [e for i, e in enumerate(known) if counts[i] == 1]
    kept = []
    for s in out:
        hits = [e for e in usable if _adjudication_match(e, s, repo)]
        if len(hits) == 1:
            if hits[0]["verdict"] == "not-breaking":
                continue
            s = dict(s)
            s["adjudication"] = {"verdict": hits[0]["verdict"],
                                 "reason": hits[0]["reason"],
                                 "ref": hits[0]["ref"]}
        kept.append(s)
    return kept


def unanchored_breaking_adjudications(adjudications_path=None) -> list[dict]:
    """裁决登记表里**锚点失配/命中多条**的条目（audit 判红用）。

    - matched=0：CHANGELOG 条目被改写/删除，登记表与事实脱节；
    - matched>1：line_prefix 太短或条目重复，会误伤多条。

    仓不可读时跳过——那是「未核对」，由 audit 的逐仓判红单独记账；
    登记表本身读不到 ⇒ ValueError（不静默当空表）。
    """
    known = load_breaking_adjudications(adjudications_path)
    by_repo: dict[str, list[dict] | None] = {}
    for repo in {e["repo"] for e in known}:
        try:
            by_repo[repo] = _raw_breaking_suspects(repo)
        except FileNotFoundError:
            by_repo[repo] = None
    out = []
    for e in known:
        suspects = by_repo.get(e["repo"])
        if suspects is None:
            continue
        n = sum(1 for s in suspects if _adjudication_match(e, s, e["repo"]))
        if n != 1:
            out.append({**e, "matched": n})
    return out


def _warn_unreadable(repo: str, reason: str, impact: str) -> None:
    """**读不到 ⇒ 明确告警**（改造D；写 stderr，别污染 --stdout 的 JSON）。

    为什么要单独告警：旧实现 `except FileNotFoundError: continue` /
    `if not d.exists(): continue` / `except Exception: deps = []` 三处
    **静默**跳过 ⇒ 该模块**从产物整个消失**（或依赖静默变空）且**零告警**
    ⇒ 读的人以为「矩阵里没这个模块」/「它没有依赖」，实际是「没读到」。
    「读不到 ≠ 没有」（#79）——这条纪律在生成器侧同样成立。

    告警文案必须点名**仓库 + 原因 + 影响面**（缺了哪个模块 / 哪个字段是空的）。
    """
    print(f"⚠️  {repo}: {reason} ⇒ {impact}——这是**未核对**，不是「没有」；"
          f"请确认检出完整后重跑 gen_versions.py", file=sys.stderr)


def build() -> dict:
    modules = []
    for r in MODULES:
        try:
            d = repo_dir(r, BASE)
        except FileNotFoundError as e:
            _warn_unreadable(r, f"仓检出失败（{e}）", "该模块**不在**本次产物里")
            continue
        if not d.exists():
            _warn_unreadable(r, f"仓目录不存在（{d}）", "该模块**不在**本次产物里")
            continue
        try:
            deps = sibling_deps(r, BASE)
        except Exception as e:  # noqa: BLE001
            # ⚠️ **读不到 ≠ 没有依赖**（改造D）：旧写法静默 `deps = []`
            # ⇒ 产物里这个模块的依赖列**看起来就是「零依赖」** ⇒ 下游照它
            # 升版会拉到不兼容组合，且**零告警**。
            _warn_unreadable(r, f"依赖读取失败（{e}）",
                              "matrixDeps 记为空（**读不到**，不是「零依赖」）")
            deps = []
        items = breaking_index(r)
        modules.append(
            {
                "module": r,
                "latest": latest_version(r),
                "nested": nested_versions(r, breaking_by_module=_split_by_module(items)),
                "matrixDeps": deps,
                # 全量集合（根 + 嵌套）：audit 的双向门禁按这个口径逐条比对
                "breakingIndex": items,
            }
        )
    return {
        "generatedAt": __import__("datetime").datetime.now(
            __import__("datetime").timezone.utc
        ).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "org": ORG,
        "modules": modules,
        # 消费方已验证组合（matrix-tools#272）：伞仓 BOM 最新 tag 的 go.mod
        # 是**矩阵 CI 逐轮验证过的兼容组合**——BOM 打 tag 的前提是全部地板
        # 齐平且矩阵 CI 绿。消费方升级「12 次考古」从此有权威起点：
        # 对齐这一个组合 = 对齐一套互洽版本（github.com/oekit/<bom> 一次 get
        # 是同款承诺的 Go module 形态）。读不到 BOM 组合 ⇒ 字段为空列表
        # 且 _warn_unreadable 显式提示（读不到 ≠ 没有组合）。
        "verifiedCombos": _verified_combos(),
    }


def _verified_combos() -> list[dict]:
    """伞仓 BOM 最新 tag 的 require 表 → [{tag, modules}]（matrix-tools#272）。"""
    try:
        bom_latest = latest_version(BOM_REPO)
        if not bom_latest:
            _warn_unreadable(BOM_REPO, "伞仓没有任何 vX.Y.Z tag",
                             "verifiedCombos 记为空（**读不到**，不是「没有组合」）")
            return []
        d = repo_dir(BOM_REPO, BASE)
        gm = subprocess.run(
            ["git", "-C", str(d), "show", f"{bom_latest}:go.mod"],
            capture_output=True, text=True, timeout=60)
        if gm.returncode != 0:
            _warn_unreadable(BOM_REPO, f"伞仓 tag {bom_latest} 的 go.mod 读不出"
                             f"（{gm.stderr.strip()[:80]}）",
                             "verifiedCombos 记为空（**读不到**，不是「没有组合」）")
            return []
        modules = {f"github.com/{ORG}/{m}": v
                   for m, v in re.findall(
                       r"github\.com/{}/([A-Za-z0-9._/-]+)\s+(v\d+\.\d+\.\d+)".format(ORG),
                       gm.stdout)}
        return [{"tag": bom_latest, "modules": modules}]
    except Exception as e:  # noqa: BLE001 —— 读不到显式提示，不当「没有组合」
        _warn_unreadable(BOM_REPO, f"伞仓组合读取失败（{e}）",
                         "verifiedCombos 记为空（**读不到**，不是「没有组合」）")
        return []


def to_md(data: dict) -> str:
    lines = [
        "| 模块 | 最新版本 | 嵌套模块 | 矩阵内依赖 |",
        "|---|---|---|---|",
    ]
    for m in data["modules"]:
        nested = "、".join(f"{n['path']}@{n['latest']}" for n in m["nested"]) or "—"
        deps = "、".join(m["matrixDeps"]) or "—"
        lines.append(f"| {m['module']} | `{m['latest'] or '—'}` | {nested} | {deps} |")
    return "\n".join(lines)


def main() -> int:
    data = build()
    text = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
    if "--stdout" in sys.argv:
        sys.stdout.write(text)
    else:
        # **文件级**守卫（不是整树）：只判本生成器要写的那个文件。
        # 整树守卫会��共享工作区里别人的在途改动（并行会话留下的 llms.txt 等）
        # 卡死整条发版链——实测 2026-10-30 release_post 的站点步骤就死在这。
        ensure_file_clean(SITE, "docs/public/versions.json", "gen_versions")
        out = Path(SITE) / "docs" / "public" / "versions.json"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text, encoding="utf-8")
        print(f"✓ wrote {out}")
    if "--md" in sys.argv:
        sys.stdout.write(to_md(data) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
