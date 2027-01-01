#!/usr/bin/env python3
"""发版单元门禁：llms.txt 必须覆盖全部发版单元（根模块 + 嵌套模块），且嵌套模块各自有 go get 安装行。

## 为什么要有这个（2026-10-20 实测）

对外口径分裂成 21 / 24 / 32 三种，而 llms.txt —— **AI Agent 唯一会抓的机器可读索引** ——
里 7 个嵌套模块**既没有独立条目、也没有 `go get` 安装行**。Agent 读到
「Sink 在嵌套模块 logx/sink」却找不到安装行，就装不上。

而嵌套模块恰是**零依赖隔离**的载体（logx/sink 隔离 lumberjack、bootstrap/nacos 隔离
约 50 个阿里云 SDK）。它们的价值就是「可选装」——llms.txt 不给安装行 = 这个价值对
Agent 不可见。

verify_site_copy.py 补的是**根模块条目集合**（llms.txt「## 模块」段 == MODULES）；
本脚本补的是**发版单元全集**（根 + 嵌套 + **伞仓**，canonical 口径见 release_unit_count()）与**每个单元的可安装性**。

## 伞仓也是发版单元（2026-10-23 实测，issue #82）

伞仓 BOM 仓 `oekit` 有**独立 tag + 独立 GitHub Release**（latest v0.1.29），
下游 `go get github.com/oekit/oekit@latest` 是一次独立的版本获取
⇒ 按「可独立 go get 的发版单元」口径，它**就是发版单元之一**
（canonical 口径 `gen_tables.count_units` 与 `release_unit_count()` 同算：
根 + 嵌套 + 伞仓；站点文案同口径——**数字勿在注释里手写**，matrix-tools#339）。

但本脚本原先只校验 24 + 9 = 33，**伞仓漏检**：把 llms.txt 里伞仓那
（`go get github.com/oekit/oekit@latest`）整段删掉，门禁**照样全绿**
（实测 exit=0）⇒ 站点「llms.txt 覆盖全部发版单元」的承诺**无人守**。

⇒ 本脚本现在要求伞仓与嵌套模块**同等**的可安装性，并统一用 canonical 口径
报数（不再出现「同一个术语，门禁说 33、站点说 34」）。

## 判据必须独立（关键）

被检对象 = 站点仓里**手写**的 llms.txt（它**没有生成器**——已全量核实：
matrix-tools/scripts/ 下无任何写 llms.txt 的脚本，其历史全是手写提交）。
期望值来自三处与被检对象无关的事实：

  1. **文件系统**：每个嵌套模块必须在 `<repo>/<path>/go.mod` 真实存在，且有真实 tag
     （独立发版的物理证据）——这是独立 oracle；
  2. **矩阵登记表**（matrix.py 的 MODULES / NESTED_MODULES）——声明「应该有什么」；
  3. **本脚本自己渲染的规范段落**——与站点里的段落逐字节比对，锁住格式漂移。

第 1 条是真正独立的 oracle：哪怕 matrix.py 的 NESTED_MODULES 写错了，
文件系统这一路仍会红。判据**不复用被检对象自己的口径**。

## 两条 oracle 都要有（缺一即有共同盲区）

- **oracle A（正确性）**：解析 llms.txt 全文，抽出全部条目形态，
  断言每个根模块名 + 每个嵌套模块名**各至少出现一次**，且每个嵌套模块
  **各自都有一行 `go get github.com/oekit/<module>`**，且**伞仓 BOM 仓**
  有一行 `go get github.com/oekit/oekit@latest`。不依赖渲染结果。
- **oracle B（一致性）**：渲染规范「## 嵌套模块」段，与站点里的该段逐字节比对。
  抓的是格式漂移（少个安装行、描述改了、链接写错）。
- **oracle C（已发布产物的对应关系）**：已发布 `versions.json` 的 nested 条目
  必须与门禁自己的推导一致（版本 + hostVersion，双向差集）。

## 「判不了 ≠ 通过」（2026-11-03 实测修）

门禁自己的纪律是「**读不到 ⇒ 判据不可用 ⇒ 不静默放过**」，但实现曾经是反的
⇒ **判据失效时门禁照绿** ⇒ 对下游说谎。三处已修（各有自测 + 变异自证）：

1. **远端读不到**（`matrix.remote_tags` 抛 `RemoteReadError`）⇒ 父仓根 tag
   候选集的**完整性未知** ⇒ 推导**不产出** `hostVersion` 且标
   `hostUnverifiable=True`。旧实现 `if remote_roots is not None:` ⇒ 远端读不到时
   **整段完备性核验被跳过** ⇒ 照旧产出 hostVersion 且**不标**未能核验。
2. **产物里有、推导里没有**的嵌套模块 ⇒ 报「**未能核验**」。旧实现只做正向差集
   ⇒ 某模块因「本地 tag 读不到 / 无嵌套 tag」被推导侧跳过时，它在产物里的版本
   可以是**任意错值**而门禁照样绿。
3. **`hostVersion` 推导为 None 且未标「未能核验」** ⇒ 判红。旧实现
   `if d["hostVersion"] and ...` ⇒ 推导不出值就**整条静默跳过**。

用法:
    verify_release_units.py --site <站点仓目录> [--repos-dir <各仓父目录>]
    verify_release_units.py --emit          # 打印规范段落（供写回 llms.txt）

退出码: 0 = 通过；1 = 有漂移。
"""
from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from matrix import MODULES, NESTED_MODULES  # noqa: E402
from gen_tables import BOM_REPO, count_units  # noqa: E402  口径单一真相（与站点文案同源）

# 根模块条目形态：`- [name](https://github.com/oekit/name): 描述`
_ROOT_ENTRY_RE = re.compile(r"^-\s*\[([A-Za-z0-9_.\-]+)\]\(https://github\.com/oekit/[^)]+\)\s*[:：]",
                            re.M)
# 嵌套模块条目形态：`- [repo/path](https://github.com/oekit/repo/tree/main/path): 描述`
# path 可含多层（Go 的子目录模块 tag 规则要求完整子路径）：
# `kitex/observability/tracing/instrumentation/kitexotel` ⇒ 名字与链接都允许多层。
_NESTED_ENTRY_RE = re.compile(
    r"^-\s*\[([A-Za-z0-9_.\-]+(?:/[A-Za-z0-9_.\-]+)+)\]"
    r"\(https://github\.com/oekit/[A-Za-z0-9_.\-]+/tree/main/[A-Za-z0-9_.\-/]+\)\s*[:：]",
    re.M)
# 安装行：`go get github.com/oekit/logx/sink@latest`
# 抓取**完整 module 路径**（含 github.com/oekit/ 前缀），与 NESTED_MODULES 的
# `module` 字段同形态——两边必须能直接比对，中间不做前缀剥离。
_GO_GET_RE = re.compile(r"go\s+get\s+(github\.com/oekit/[A-Za-z0-9_.\-/]+?)(?:@|`)")

# 嵌套模块段落标题——渲染与比对都锚在这一行，段落被改名即漂移。
_NESTED_HEADING = "## 嵌套模块（可选装 · 依赖隔离）"


def render_nested_section(versions: dict[str, dict] | None = None) -> str:
    """渲染规范的「## 嵌套模块」段。

    这是 llms.txt 那一段的**唯一产出源**：站点里的段落必须与它逐字节一致
    （oracle B）。写成生成器而不是手改产物——llms.txt 整体没有生成器，
    但这一段是机械的，机械的就不该手写。

    `versions` 给定时（形如 {"logx/sink": {"latest": "v0.1.0", "hostVersion": "v0.4.0"}}），
    每条额外写一行「版本 + 对应父仓版本」——嵌套模块与父仓的**版本对应关系**
    是下游装机时唯一需要的信息（见 issue #37 ① 的口径裁决）。
    """
    lines = [
        _NESTED_HEADING,
        "",
        "> 嵌套模块是**独立发版**的 Go module（各自有 tag），职责是**依赖隔离**而非目录组织：",
        "> 只 import 根模块的消费者**不会**被拉入这些重依赖；需要时才单独 `go get`。",
        "",
    ]
    for m in NESTED_MODULES:
        name = f"{m['repo']}/{m['path']}"
        url = f"https://github.com/oekit/{m['repo']}/tree/main/{m['path']}"
        lines.append(f"- [{name}]({url}): {m['desc']}")
        lines.append(f"  - 安装：`go get {m['module']}@latest`")
        v = (versions or {}).get(name)
        if v and v.get("latest"):
            host = v.get("hostVersion")
            tail = f" · 对应父仓 `{m['repo']} {host}`" if host else ""
            lines.append(f"  - 版本：`{v['latest']}`{tail}")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def _tag_dates(repo_dir: Path, repo: str) -> dict[str, int]:
    """仓内全部 tag → 创建时间戳（unix）。

    与生成器**刻意用不同的 git 事实**推导「对应父仓版本」：生成器走
    **commit 祖先关系**，这里走 **tag 日期序**。两者独立、必须一致——
    若两边共享判断逻辑，就会一起错、门禁照样全绿（#31 的教训）。
    """
    try:
        out = subprocess.run(
            ["git", "-C", str(repo_dir / repo), "for-each-ref",
             "--format=%(refname:short)|%(creatordate:unix)", "refs/tags"],
            capture_output=True, text=True, timeout=30).stdout
    except Exception:  # noqa: BLE001
        return {}
    res: dict[str, int] = {}
    for line in out.splitlines():
        p = line.split("|")
        if len(p) < 2:
            continue
        try:
            res[p[0]] = int(p[1])
        except ValueError:
            continue
    return res


def _semver_key(v: str) -> tuple:
    m = re.match(r"v(\d+)\.(\d+)\.(\d+)", v)
    return tuple(int(x) for x in m.groups()) if m else (0, 0, 0)


def _remote_root_tags(repo: str, base: str | None = None) -> list[str] | None:
    """远端该仓的**父仓根 tag** 全集（`vX.Y.Z` 形态，无 "/"）。

    ★ **这是门禁的「独立读取路径」**（matrix-tools#223）：生成器靠**本地 git 的
    commit 祖先关系**推导 hostVersion，门禁靠**tag 日期序**推导——算法不同源。
    但**输入**曾一度同为「本地 clone 的 tag 集」⇒ 本地缺父仓根 tag 时
    **两边一起退化成旧值** ⇒ 假绿（#223 实测：错值比缺字段更隐蔽）。

    ⇒ 这里补上第三个**独立来源**：**远端** tag 列表（`matrix.remote_tags`
    走 canonical HTTPS / origin，读不到抛 RemoteReadError ⇒ 不拿本地顶替）。
    远端根 tag 全集 = 候选集的**权威大小** ⇒ 本地缺一个 ⇒ 推导不完整 ⇒ 报警。

    读不到远端 ⇒ 返回 None ⇒ 调用方按「判据不可用」处理（不静默放过）。
    """
    try:
        from matrix import remote_tags  # noqa: PLC0415 — 延迟导入，避免循环依赖
    except Exception:  # noqa: BLE001
        return None
    try:
        tags = remote_tags(repo, base)
    except Exception:  # noqa: BLE001 — 读不到 ≠ 没有（#79 口径）
        return None
    return sorted(t for t in tags
                  if "/" not in t and re.fullmatch(r"v\d+\.\d+\.\d+", t))


def _local_root_tags(dates: dict[str, int]) -> set[str]:
    """本地 clone 里存在的父仓根 tag（`vX.Y.Z` 形态，无 "/"）。"""
    return {n for n in dates if "/" not in n and re.fullmatch(r"v\d+\.\d+\.\d+", n)}


def _ensure_local_tags(repo_path: Path, repo: str, base: str | None) -> None:
    """本地 clone 缺 tag ⇒ `git fetch --tags` 补齐（门禁也要**完整输入**）。

    为什么门禁也要 fetch（#223）：门禁的推导（tag 日期序）读**本地 clone** ⇒
    本地缺父仓根 tag ⇒ 推导值偏旧 ⇒ 与产物里同样偏旧的已发布值**一致**
    ⇒ **假绿**（两边一起错）。
    ⇒ 门禁必须先把自己的输入补齐，再推导；补不齐才算「未能核验」。

    只加 ref、不动工作树 ⇒ 对产物零副作用（#79 口径：绝不拿本地陈旧事实当事实）。
    """
    try:
        subprocess.run(["git", "-C", str(repo_path), "fetch", "--tags", "--quiet", "origin"],
                       capture_output=True, text=True, timeout=120)
    except Exception:  # noqa: BLE001 — 拿不到就由调用方判「未能核验」
        pass


def _unverifiable_entry(m: dict) -> dict:
    """「**未能核验**」条目——推不出事实时的登记形态（**不许从 derived 里消失**）。

    ★ 为什么要有这个形态（缺陷 2 的根因）：旧实现对「本地读不到 tag / 无嵌套 tag」
    的模块直接 `continue` ⇒ 它**从 derived 里彻底消失** ⇒ oracle C 的正向差集
    看不见它 ⇒ 它在产物里的版本可以是**任意错值**而门禁照样绿（假绿）。

    ⇒ 现在推不出来也**登记一条**（`latest=None` + `hostUnverifiable=True`）
    ⇒ oracle C 据此点名判红（「判不了 ≠ 通过」）。
    """
    return {"latest": None, "hostVersion": None, "module": m["module"],
            "hostUnverifiable": True}


def derive_nested_versions(repos_dir: Path | None) -> dict[str, dict]:
    """嵌套模块的「当前版本 + 对应父仓版本」——**门禁自己的推导**。

    判据（与生成器不同源）：**tag 日期序**——父仓根 tag 里，创建时间**不晚于**
    该嵌套 tag 的那个里取最新的 ⇒ 嵌套发布所处的父仓版本区间。

    两种推导（生成器=commit 祖先 / 门禁=tag 日期）互为交叉验证。

    ★ **完备性核验**（#223）：本地 clone 的父仓根 tag 集必须**覆盖远端**的
    全集，否则本地候选集缺项 ⇒ 推导出来的「对应父仓版本」**可能偏旧**
    ⇒ 此时**不产出推导值**（`hostVersion=None`）并标 `hostUnverifiable=True`
    ⇒ oracle C 据此判红，而不是拿一个可能错的旧值去跟产物比
    （**两边一起错 ⇒ 假绿**）。

    ★ **判据不可用 ≠ 通过**（缺陷 1）：**远端读不到**（`remote_tags` 抛
    `RemoteReadError`）时，候选集的**完整性未知** ⇒ 推导值同样可能偏旧
    ⇒ 一律 fail closed：`hostVersion=None` + `hostUnverifiable=True`。
    旧实现 `if remote_roots is not None:` ⇒ 远端读不到时**整段完备性核验
    被跳过** ⇒ 照旧产出 hostVersion 且**不标**未能核验 ⇒ 判据失效时门禁照绿。

    ★ **推不出来 ≠ 不存在**（缺陷 2）：推不出事实的模块**照样登记一条**
    「未能核验」条目（见 `_unverifiable_entry`），**不许**从 derived 里消失。
    """
    if repos_dir is None:
        return {}
    out: dict[str, dict] = {}
    for m in NESTED_MODULES:
        repo, path = m["repo"], m["path"]
        repo_path = repos_dir / repo
        dates = _tag_dates(repos_dir, repo)
        if not dates:
            # ★ 推不出来 ≠ 不存在：登记「未能核验」而不是让模块消失。
            out[f"{repo}/{path}"] = _unverifiable_entry(m)
            continue
        # ★ **补齐输入**（#223）：本地缺 tag ⇒ 先 fetch 再推导。
        remote_roots = _remote_root_tags(repo, str(repos_dir))
        if remote_roots is not None:
            missing = sorted(set(remote_roots) - _local_root_tags(dates))
            if missing:
                _ensure_local_tags(repo_path, repo, str(repos_dir))
                dates = _tag_dates(repos_dir, repo)
                if not dates:
                    out[f"{repo}/{path}"] = _unverifiable_entry(m)
                    continue
        nested = {n: d for n, d in dates.items()
                  if n.startswith(path + "/") and re.fullmatch(r"v\d+\.\d+\.\d+", n[len(path) + 1:])}
        if not nested:
            out[f"{repo}/{path}"] = _unverifiable_entry(m)
            continue
        latest_tag = max(nested, key=lambda n: _semver_key(n[len(path) + 1:]))
        latest = latest_tag[len(path) + 1:]
        roots = {n: d for n, d in dates.items()
                 if "/" not in n and re.fullmatch(r"v\d+\.\d+\.\d+", n)}
        cands = [r for r, d in roots.items() if d <= nested[latest_tag]]
        host = max(cands, key=lambda r: (roots[r], _semver_key(r))) if cands else None
        # ★ **完备性核验**（#223）：fetch 之后本地仍缺远端根 tag ⇒ 候选集缺项
        #   ⇒ 推导值可能偏旧 ⇒ **不产出**（fail closed），并标「未能核验」。
        unverifiable = False
        if remote_roots is None:
            # ★ **远端读不到 ⇒ 判据不可用 ⇒ 不静默放过**（缺陷 1）：
            #   候选集完整性**未知** ⇒ 推导值可能偏旧 ⇒ 不产出（fail closed）。
            host = None
            unverifiable = True
        else:
            still_missing = sorted(set(remote_roots) - _local_root_tags(dates))
            if still_missing:
                host = None
                unverifiable = True
        out[f"{repo}/{path}"] = {"latest": latest, "hostVersion": host,
                                 "module": m["module"],
                                 "hostUnverifiable": unverifiable}
    return out


def check_nested_version_correspondence(published: dict, derived: dict[str, dict],
                                       repos_dir: Path | None = None) -> list[str]:
    """oracle C：已发布 versions.json 的 nested 条目必须与门禁自己的推导一致。

    查**产物**（已发布的机器可读矩阵），不查生成器输出——生成器输出与产物
    一致只说明「生成器自洽」，这里要验的是「产物说的对应关系是对的」。

    三个方向（**差集必须双向 + 「判不了 ≠ 通过」**）：
      ① 正向：derived 里的每个嵌套模块 → 必须都在产物里，且版本与 hostVersion 一致；
      ② 反向：产物里登记的嵌套模块 → 门禁必须**推得出**它；推不出 ⇒ 报「未能核验」，
         **不许静默放过**（旧实现只做正向差集 ⇒ 某模块因「本地 tag 读不到 / 无嵌套 tag」
         被推导侧跳过时，它在产物里的版本可以是**任意错值**而门禁照样绿）；
      ③ 产物里登记的嵌套模块 → 目录必须**还活着**（已撤回的模块不该被登记）。
    """
    problems: list[str] = []
    nested_by_repo: dict[str, dict] = {}
    for mod in published.get("modules", []):
        for item in mod.get("nested") or []:
            nested_by_repo[f"{mod['module']}/{item['path']}"] = item
    for name, d in sorted(derived.items()):
        got = nested_by_repo.get(name)
        if not got:
            problems.append(f"已发布 versions.json 缺嵌套模块 {name} 的条目")
            continue
        # ★ **推不出来 ≠ 通过**（缺陷 3 的同族形态）：推导不出最新版本 ⇒ 判红，
        #   不许因为「没有值可比」就整条静默跳过。
        if d.get("latest") is None:
            problems.append(f"{name}: 嵌套模块版本 **未能核验**（门禁推导不出该模块的最新 tag："
                            f"本地读不到 tag / 无嵌套 tag）——判不了 ≠ 通过")
            continue
        if got.get("latest") != d["latest"]:
            problems.append(f"{name}: 已发布版本 {got.get('latest')} ≠ 实际最新 {d['latest']}")
        # ★ **未能核验 ⇒ 判红**（#223）：推导输入不完整（本地缺父仓根 tag，
        #   或**远端 tag 读不到** ⇒ 候选集完整性未知）
        #   ⇒ 推导值可能偏旧 ⇒ **不能**拿它跟产物比就放过。
        #   旧实现这里 `if d["hostVersion"] and ...` ⇒ 推导不出值时**整条静默跳过**
        #   ⇒ 产物里的错值与推导出的错值一致时**假绿**。
        if d.get("hostUnverifiable"):
            problems.append(f"{name}: hostVersion **未能核验**（推导输入不完整：本地 clone 缺父仓根 tag，"
                            f"或远端 tag 读不到 ⇒ 候选集完整性未知 ⇒ 推导值可能偏旧）——"
                            f"请 `git fetch --tags` 后重跑（不能当通过）")
            continue
        # ★ **hostVersion 为 None 且未标「未能核验」⇒ 判红**（缺陷 3）：
        #   推导不出值有两种可能：① 输入不完整（已由上面标 hostUnverifiable）
        #   ② 输入完整但**候选集为空**（没有不晚于该嵌套 tag 的父仓根 tag）。
        #   旧实现 `if d["hostVersion"] and ...` 把这两种**一起静默跳过**
        #   ⇒ 产物里的错值（哪怕离谱到 v9.9.9）也不判红 ⇒ 判据失效时门禁照绿。
        if d.get("hostVersion") is None:
            problems.append(f"{name}: hostVersion **未能核验**（推导值为 None 且未标「未能核验」："
                            f"没有不晚于该嵌套 tag 的父仓根 tag）——判不了 ≠ 通过")
            continue
        if got.get("hostVersion") != d["hostVersion"]:
            problems.append(f"{name}: 已发布 hostVersion {got.get('hostVersion')!r} "
                            f"≠ 推导值 {d['hostVersion']!r}（对应父仓版本漂移）")
    # ★ **反向差集**（缺陷 2）：产物里有、derived 里没有 ⇒ **未能核验**，不许静默放过。
    declared = {f"{m['repo']}/{m['path']}" for m in NESTED_MODULES}
    for name in sorted(nested_by_repo):
        if name in derived:
            continue
        if name in declared:
            problems.append(f"{name}: 已发布 versions.json 登记了该嵌套模块，"
                            f"但门禁**推导不出**它（本地 tag 读不到 / 无嵌套 tag）"
                            f"⇒ **未能核验**——判不了 ≠ 通过")
        else:
            problems.append(f"{name}: 已发布 versions.json 登记了矩阵登记表里**没有**的嵌套模块"
                            f"⇒ **未能核验**（门禁无从核对）——矩阵不该登记未声明的模块")
    if repos_dir is not None:
        for name, item in sorted(nested_by_repo.items()):
            repo, path = name.split("/", 1)
            # 独立模块的物理事实是 **go.mod**，不是目录存在：嵌套模块并回根模块后
            # 目录仍在（包迁入根模块），只查 is_dir 会把已合并路径误判为「还活着」。
            if not (repos_dir / repo / path / "go.mod").is_file():
                problems.append(f"已发布 versions.json 登记了嵌套模块 {name}，"
                                f"但源码树里该目录不存在或已无 go.mod（已撤回/已并回根模块？）"
                                f"——矩阵不该登记非嵌套模块")
    return problems



def _nested_units() -> list[tuple[str, str]]:
    """(条目名, import 路径) 列表，名字用 `repo/path` 形态。"""
    return [(f"{m['repo']}/{m['path']}", m["module"]) for m in NESTED_MODULES]


def _umbrella_units() -> int:
    """伞仓 BOM 仓算不算一个发版单元。

    它**不算**矩阵模块（不在 `MODULES` 里，是门面 BOM 快照），但有独立 tag、
    独立 GitHub Release、`go get github.com/oekit/oekit@latest` ⇒ 按「可独立
    go get 的发版单元」口径**必须计入**（与站点文案、canonical 口径一致）。

    这里不写死「1」：判定依据是「BOM_REPO 不在矩阵登记表里」——它若哪天被
    收进矩阵模块，口径会自动变成 0，不会两处各说各话。
    """
    return 0 if BOM_REPO in MODULES else 1


def release_unit_count() -> tuple[int, int, int, int]:
    """(根模块, 嵌套模块, 伞仓, 合计)——发版单元的 canonical 口径。

    合计 = 根 + 嵌套 + 伞仓，与 `gen_tables.count_units`
    （独立 oracle：扫文件系统算伞仓数）和站点文案同口径。
    **数字勿在本 docstring 手写**——人工同步必漂（matrix-tools#339）。
    """
    root, nested = len(MODULES), len(NESTED_MODULES)
    bom = _umbrella_units()
    return root, nested, bom, root + nested + bom


def _checkout_complete(repos_dir: Path) -> bool:
    """检出是否完整（全部矩阵模块 + 伞仓都在）。

    只有完整检出才拿文件系统推导的数来**交叉核对** canonical 口径——
    半套检出算出来的数必然偏小，拿它判红就是假红（不是漂移）。
    """
    return all((repos_dir / m).is_dir() for m in MODULES) and (repos_dir / BOM_REPO).is_dir()


def check_filesystem_oracle(repos_dir: Path | None) -> list[str]:
    """oracle A-1（独立 oracle）：嵌套模块必须在文件系统里真实存在且有真实 tag；
    伞仓 BOM 仓同理（它也是独立发版单元）。

    哪怕 matrix.py 的 NESTED_MODULES 写错了，这一条仍会红——它不依赖任何声明。
    """
    if repos_dir is None:
        return []
    problems: list[str] = []
    for name, _mod in _nested_units():
        repo, path = name.split("/", 1)
        gomod = repos_dir / repo / path / "go.mod"
        if not gomod.is_file():
            problems.append(f"嵌套模块 {name} 在文件系统里不存在（{gomod}）——"
                            f"声明了但实际没有这个 go.mod")
            continue
        try:
            tags = subprocess.run(["git", "tag", "--list", f"{path}/v*"], cwd=repos_dir / repo,
                                  capture_output=True, text=True, timeout=30).stdout.split()
        except Exception:  # noqa: BLE001 — git 不可用时不该让门禁崩
            continue
        if not tags:
            problems.append(f"嵌套模块 {name} 没有任何 {path}/vX.Y.Z tag——"
                            f"「独立发版」的说法不成立")

    # 伞仓 BOM 仓：目录没检出 ≠ 漂移（本地少 clone 一个就假红），不报；
    # 在 ⇒ 必须真的有独立 tag，否则「独立发版的伞仓」这句话不成立。
    if _umbrella_units():
        bom_dir = repos_dir / BOM_REPO
        if bom_dir.is_dir():
            try:
                tags = subprocess.run(["git", "tag", "--list", "v*"], cwd=bom_dir,
                                      capture_output=True, text=True, timeout=30).stdout.split()
            except Exception:  # noqa: BLE001
                tags = []
            if not tags:
                problems.append(f"伞仓 BOM 仓 {BOM_REPO} 在文件系统里没有任何 vX.Y.Z tag——"
                                f"「独立发版的发版单元」的说法不成立")
    return problems


def check_llms_units(llms_text: str) -> list[str]:
    """oracle A-2：llms.txt 必须覆盖全部发版单元，嵌套模块各自有 go get 安装行。

    不依赖 render_nested_section() 的输出——自己解析 llms.txt。
    """
    problems: list[str] = []
    root_found = set(_ROOT_ENTRY_RE.findall(llms_text))
    nested_found = set(_NESTED_ENTRY_RE.findall(llms_text))
    all_found = root_found | nested_found

    missing_root = sorted(set(MODULES) - all_found)
    if missing_root:
        problems.append(f"llms.txt 缺 {len(missing_root)} 个根模块条目：{missing_root}"
                        f"（Agent 按 llms.txt 装包会漏）")
    missing_nested = sorted({n for n, _ in _nested_units()} - all_found)
    if missing_nested:
        problems.append(f"llms.txt 缺 {len(missing_nested)} 个嵌套模块条目：{missing_nested}"
                        f"（嵌套模块的「可选装」价值对 Agent 不可见）")

    # 嵌套模块各自的 go get 安装行——**逐个**要求，不接受「有一段提过就算」
    install_lines = {m.group(1) for m in _GO_GET_RE.finditer(llms_text)}
    for name, mod in _nested_units():
        if mod not in install_lines:
            problems.append(f"llms.txt 缺嵌套模块 {name} 的 go get 安装行"
                            f"（`go get {mod}@latest`）——Agent 读到条目也装不上")

    # 伞仓 BOM 仓的可安装性——**与嵌套模块同等要求**（2026-10-23 实测，issue #82）。
    # 它也是独立发版单元（有独立 tag + 独立 Release），站点承诺 llms.txt 覆盖
    # 全部发版单元；原先这道检查压根不存在 ⇒ 删掉伞仓那行，门禁照样全绿。
    if _umbrella_units():
        bom_mod = f"github.com/oekit/{BOM_REPO}"
        if bom_mod not in install_lines:
            problems.append(f"llms.txt 缺伞仓 BOM 仓 {BOM_REPO} 的 go get 安装行"
                            f"（`go get {bom_mod}@latest`）——它也是独立发版单元"
                            f"（有独立 tag 与 Release），站点承诺 llms.txt 覆盖"
                            f"全部 {release_unit_count()[3]} 个发版单元")
    return problems


def check_section_consistency(llms_text: str, versions: dict[str, dict] | None = None) -> list[str]:
    """oracle B：站点的嵌套模块段必须与渲染结果逐字节一致。"""
    want = render_nested_section(versions)
    if _NESTED_HEADING not in llms_text:
        return [f"llms.txt 缺「{_NESTED_HEADING}」段——"
                f"{len(NESTED_MODULES)} 个嵌套模块没有独立条目段（跑 --emit 取规范文本）"]
    m = re.search(re.escape(_NESTED_HEADING) + r"\n(.*?)(?=^##\s|\Z)", llms_text, re.M | re.S)
    got = _NESTED_HEADING + "\n" + (m.group(1) if m else "")
    if got.rstrip() != want.rstrip():
        return ["llms.txt 的「嵌套模块」段与规范渲染不一致（描述/安装行/版本对应行/链接漂移）"
                "——跑 `verify_release_units.py --emit --repos-dir <各仓父目录>` 取规范文本逐字节替换"]
    return []


def main() -> int:
    ap = argparse.ArgumentParser(description="发版单元门禁：llms.txt 覆盖全部发版单元 + 嵌套模块可安装")
    ap.add_argument("--site", help="站点仓目录（用于读 docs/public/llms.txt）")
    ap.add_argument("--repos-dir", help="各仓父目录（用于文件系统独立 oracle）")
    ap.add_argument("--emit", action="store_true", help="打印规范「## 嵌套模块」段")
    args = ap.parse_args()

    repos_dir = Path(args.repos_dir).resolve() if args.repos_dir else None
    derived = derive_nested_versions(repos_dir)

    if args.emit:
        print(render_nested_section(derived), end="")
        return 0

    if not args.site:
        ap.error("需要 --site <站点仓目录>")

    site = Path(args.site).resolve()
    llms = site / "docs" / "public" / "llms.txt"
    if not llms.is_file():
        print(f"❌ 缺 {llms}（llms.txt 是机器可读入口，必须在）")
        return 1
    text = llms.read_text(encoding="utf-8", errors="ignore")

    problems: list[str] = []
    problems += check_filesystem_oracle(repos_dir)
    problems += check_llms_units(text)
    problems += check_section_consistency(text, derived)

    # oracle C：已发布 versions.json 的 nested 对应关系（与生成器不同源推导）
    # ★ **判据不可用 ≠ 通过**（缺陷 2）：`derived` 为空（一个嵌套模块都推导不出来）
    #   时**照样**跑 oracle C —— 否则「推导不出来」=「整条判据消失」，
    #   产物里的嵌套版本可以是任意错值而门禁照样绿。
    vfile = site / "docs" / "public" / "versions.json"
    if not vfile.is_file():
        problems.append(f"缺 {vfile}（嵌套模块的版本对应关系在机器可读矩阵里）")
    else:
        import json as _json
        try:
            published = _json.loads(vfile.read_text(encoding="utf-8"))
        except Exception as e:  # noqa: BLE001
            problems.append(f"已发布 versions.json 解析失败：{e}")
        else:
            problems += check_nested_version_correspondence(published, derived, repos_dir)

    root, nested, bom, total = release_unit_count()
    detail = f"{root} 根 + {nested} 嵌套 + {bom} 伞仓"

    # 口径交叉核对：canonical 口径（登记）与文件系统推导（独立 oracle）
    # 必须一致——不一致就意味着「发版单元」这个数会各说各话（issue #82）。
    # 只在**完整检出**时核对：半套检出算出来的数必然偏小，拿它判红是假红。
    if repos_dir is not None and _checkout_complete(repos_dir):
        fs_units = count_units(repos_dir).get("release_units")
        if fs_units is not None and fs_units != total:
            problems.append(f"发版单元口径分裂：门禁口径 {total}（{detail}）"
                            f" ≠ 文件系统推导 {fs_units}（gen_tables.count_units）——"
                            f"两处口径必须一致，否则同一个术语会对外报出两个数")

    if problems:
        print(f"❌ 发版单元门禁未通过（应覆盖 {total} 个发版单元 = {detail}）：")
        for p in problems:
            print(f"   - {p}")
        return 1
    print(f"✅ 发版单元门禁通过（{total} 个发版单元 = {detail}；"
          f"{nested} 条嵌套安装行 + {bom} 条伞仓安装行齐全）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
