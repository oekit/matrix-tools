#!/usr/bin/env python3
"""重新生成各仓 README 的「矩阵总览」表；缺段落的仓自动在文末追加。
用法：python3 scripts/gen_tables.py [--push]

导入安全：本模块被 audit.py / doc_wave.py import 复用渲染函数——写入逻辑
必须在 main() 里，不能落在模块顶层（2026-10-19 修复：顶层循环曾使每次
audit 都静默改写全矩阵 README、矩阵表新鲜度检查自我满足）。"""
from __future__ import annotations
import os
import re
import sys

sys.path.insert(0, str(__file__).rsplit("/", 2)[0])
from matrix import MODULES, NON_MATRIX_ROOTS, FROZEN_ROOTS, DESC, repo_dir, ensure_clean_all, sibling_deps, sh  # noqa: E402

BASE = os.path.abspath(os.environ.get("MATRIX_BASE", os.path.join(os.path.dirname(__file__), "..", "..")))
PUSH = "--push" in sys.argv

# 门面 BOM 仓：它有根 go.mod，但**不是矩阵模块**（只是各模块版本地板的快照）。
BOM_REPO = "oekit"

# 站点文案里表示「模块数量」的单位 → 口径键。**单一真相**：门禁
# verify_site_copy.py 与文案生成器都从这里取，改一处全生效。
# 只认这几个精确措辞：站点里还有「23 个基础工具包」（pkg 内部包数）这类数字，
# 模糊匹配会误判（误报多的门禁会被绕过）。
COUNT_UNITS = {
    "独立发版的 Go 模块仓库": "matrix_modules",
    "独立发版的 Go 模块": "matrix_modules",
    "独立发版的仓库": "matrix_modules",
    "活跃模块仓库": "matrix_modules",
    "活跃模块": "matrix_modules",
    "模块": "matrix_modules",
    "嵌套模块": "nested_modules",
    "发版单元": "release_units",
}


def count_units(repos_dir: str | None = None) -> dict:
    """各口径的计数。

    `repos_dir` 给了 → **独立 oracle**：直接扫文件系统里的 go.mod，不看任何生成物。
    这是「声明的模块数是否还对得上现实」的判据；不给则只给声明口径。

    三个口径不一样，别选一个当「唯一正确值」：
      根矩阵模块数 = len(MODULES)（站点文案用这个，与「矩阵总览」表同口径）
      根 go.mod 数  = 24 或 25（23 矩阵模块 + 门面 BOM 仓 oekit；完整工作区
                     另有矩阵外根仓 kitex-examples，见 matrix.NON_MATRIX_ROOTS）
                     ⚠️ matrix-tools#396：**只统计属于本矩阵域的仓**（按 origin
                     归属判定，见 scripts/matrix_scope.py）⇒ 共享多 org 工作区里
                     的外来克隆（oagentkit / yi-nology 的仓）不再计入；
                     改名前残留克隆（authx → kitx）按现名去重，不多算一个根模块。
      嵌套模块数    = 12（快照，真相源=verify_release_units.release_unit_count()）（仓根以下任意深度的 go.mod，各自独立发版）
      发版单元总数 = 36（快照，真相源=verify_release_units.release_unit_count()）
                     （伞仓有自己的 tag 与 GitHub Release，v0.1.11 等——下游
                      `go get github.com/oekit/oekit@latest` 是一次独立的版本
                      获取，按「可独立 go get 的发版单元」口径必须计入）
    """
    counts = {
        "matrix_modules": len(MODULES),
        "root_gomods": None,
        "nested_modules": None,
        "total_gomods": None,
        "release_units": None,
    }
    if not repos_dir:
        return counts
    from pathlib import Path
    from matrix_scope import scoped_root_dirs, scoped_name
    base = Path(repos_dir).resolve()
    # 按**现名**去重（matrix-tools#396）：同一仓在工作区里可能同时留着改名前后的
    # 两个目录（authx → kitx）⇒ 不去重会多算一个根模块。
    _seen_names: set[str] = set()
    _roots: list[Path] = []
    for _p in scoped_root_dirs(base):
        _n = scoped_name(_p)
        if _n in _seen_names:
            continue
        if _n in FROZEN_ROOTS:
            # 已并回冻结的旧顶层仓（2027-01-02 三条 RFC）：归档只读，不属于矩阵，
            # 不进根 go.mod/嵌套计数（否则本地工作区比 CI 多算冻结克隆，假红）。
            continue
        _seen_names.add(_n)
        _roots.append(_p)
    roots = _roots
    # 伞仓数从**文件系统扫出的** root_gomods 里数出来，不写死常量——
    # 保持 count_units 的「独立 oracle」性质（只看文件系统，不看任何生成物）。
    # ⚠️ 不能简单用 root_gomods - matrix_modules（matrix-tools#339 实测：完整
    # 工作区里的矩阵外根仓 kitex-examples 会被当成第 2 个伞仓 ⇒ release_units
    # 37≠36 假红；CI 克隆不含它所以一直侥幸绿）。矩阵外已知根仓显式排除。
    # ⚠️ 改名前残留克隆（kitx → authx，matrix-tools#396）按**现名**去重：
    # 同一仓在工作区里可能同时留着改名前后的两个目录 ⇒ 不去重会多算一个伞仓。
    # 嵌套模块 = 仓根**以下**任意深度的 go.mod（Go 的子目录模块规则允许多层路径，
    # 如 kitex/observability/tracing/instrumentation/kitexotel）⇒ 必须递归扫，
    # 只扫「仓根下一层」会漏数多层嵌套模块（实测：kitex v0.7.0 拆出多层嵌套模块
    # 后，单层 glob 数出 10、真实是 11，站点文案据此判漂移）。
    # 排除：仓根本身、.git、vendor/third_party/testdata/examples（与共享 CI 的
    # 嵌套模块发现口径一致），以及 tests——tracing/tests 是 #122 的测试隔离
    # 模块（hertz 契约例外面的测试独立 go.mod，**无独立 tag、不可 go get**），
    # 属非发版目录，与 vendor 同类；计入会让「文件系统推导 38」与
    # 「声明口径 NESTED_MODULES 12 → 37」分裂（audit 口径分裂报错的根因）。
    skip = {".git", "vendor", "third_party", "testdata", "examples", "tests"}
    nested = 0
    for r in roots:
        for g in r.glob("**/go.mod"):
            if g.parent == r:
                continue                       # 仓根本身
            if any(part in skip for part in g.parts):
                continue
            nested += 1
    counts["root_gomods"] = len(roots)
    counts["nested_modules"] = nested
    counts["total_gomods"] = len(roots) + nested
    # 伞仓数从**文件系统扫出的** root_gomods 里数出来，不写死常量——
    # 保持 count_units 的「独立 oracle」性质（只看文件系统，不看任何生成物）。
    # ⚠️ 不能简单用 root_gomods - matrix_modules（matrix-tools#339 实测：完整
    # 工作区里的矩阵外根仓 kitex-examples 会被当成第 2 个伞仓 ⇒ release_units
    # 37≠36 假红；CI 克隆不含它所以一直侥幸绿）。矩阵外已知根仓显式排除。
    _known = set(MODULES) | set(NON_MATRIX_ROOTS)
    bom_units = sum(1 for p in roots if scoped_name(p) not in _known)
    counts["release_units"] = counts["matrix_modules"] + nested + bom_units
    return counts


def render_count_sentence(counts: dict) -> str:
    """规范计数句——文案要改时照抄这句，不用自己算。

    口径齐全时把三个数都写出来（读者不必猜哪个是哪个）；缺嵌套口径时只写根模块数。
    """
    n = counts["matrix_modules"]
    if counts.get("release_units") is None:
        return f"{n} 个独立发版的 Go 模块"
    return (f"{n} 个独立发版的 Go 模块（根模块），另有 {counts['nested_modules']} 个嵌套模块"
            f"各自独立发版，合计 {counts['release_units']} 个发版单元")

def deps_link(repo: str) -> str:
    deps = sibling_deps(repo, BASE)
    return "、".join(f"[{d}](https://github.com/oekit/{d})" for d in deps) or "—"

def render_table_for(repo: str) -> str:
    """渲染本仓视角的矩阵总览段（供 audit 比对）。"""
    lines = ["| 模块 | 内容 | 矩阵内依赖 |", "|---|---|---|"]
    for r in MODULES:
        link = f"[{r}](https://github.com/oekit/{r})"
        deps = "、".join(f"[{d}](https://github.com/oekit/{d})" for d in sibling_deps(r, BASE)) or "—"
        from matrix import DESC as D
        lines.append(f"| {link} | {D[r]} | {deps} |")
    tail = ""
    if repo == "bootstrap":
        tail = "\n\n> 依赖严格自底向上；微库已于 2026-10 合并为 [pkg](https://github.com/oekit/pkg)，旧微库仓已删除。"
    return f"## 矩阵总览（{len(MODULES)} 活跃模块，自动生成）\n\n" + "\n".join(lines) + tail

def render_global() -> str:
    lines = ["| 模块 | 内容 | 矩阵内依赖 |", "|---|---|---|"]
    for r in MODULES:
        lines.append(f"| [{r}](https://github.com/oekit/{r}) | {DESC[r]} | {deps_link(r)} |")
    return f"## 矩阵总览（{len(MODULES)} 活跃模块，自动生成）\n\n" + "\n".join(lines)

def table_rows(section: str) -> str:
    return "\n".join(l for l in section.splitlines() if l.startswith("|"))


def readme_table_section(d) -> str:
    t = (d / "README.md").read_text()
    m = re.search(r"## 矩阵总览.*?(?=\n## |\Z)", t, flags=re.S)
    return m.group(0).strip() if m else ""


def table_drift(d) -> bool:
    """矩阵表是否过期（audit 同款行级比对）。"""
    return table_rows(readme_table_section(d)) != table_rows(render_global())


def apply_table(repo: str) -> bool:
    """单仓重写矩阵总览段，返回是否发生变化。"""
    d = repo_dir(repo, BASE)
    readme = d / "README.md"
    before = readme.read_text()
    # 行级扫描定位全部矩阵段（标题行 + 其后连续的空行/表格行）。
    # 此前用非贪婪正则只替换第一段，历史遗留的旧段永远残留
    # （2026-10-16 发现 22 仓均有重复矩阵段），改为全删后写入一份。
    lines = before.splitlines(keepends=True)
    spans: list[tuple[int, int]] = []
    i = 0
    while i < len(lines):
        if lines[i].startswith("## 矩阵总览"):
            j = i + 1
            while j < len(lines) and (lines[j].strip() == "" or lines[j].startswith("|")):
                j += 1
            spans.append((i, j))
            i = j
        else:
            i += 1
    if not spans:
        readme.write_text(before.rstrip() + "\n\n" + render_table_for(repo) + "\n")
        return True
    first_span, rest = spans[0], spans[1:]
    drop: set[int] = set()
    for s, e in rest:
        drop.update(range(s, e))
    out = []
    for x, line in enumerate(lines):
        if x in drop:
            continue
        if first_span[0] <= x < first_span[1]:
            if x == first_span[0]:
                out.append(render_global() + "\n")
            continue
        out.append(line)
    t = "".join(out)
    assert t.count("## 矩阵总览") == 1, f"{repo}: 矩阵段去重失败"
    changed = t != before
    if changed:
        readme.write_text(t)
    return changed


def main() -> None:
    ensure_clean_all([repo_dir(r, BASE) for r in MODULES], "gen_tables")
    for repo in MODULES:
        changed = apply_table(repo)
        print(f"{'✎' if changed else '='} oekit/{repo}", flush=True)

    if PUSH:
        for repo in MODULES:
            d = repo_dir(repo, BASE)
            if sh(["git", "status", "--porcelain", "README.md"], d).stdout.strip():
                sh(["git", "add", "README.md"], d)
                sh(["git", "commit", "-q", "-m", "docs: 矩阵总览表重新生成（matrix-tools）"], d)
                sh(["git", "push", "-q"], d)
                print(f"⬆ oekit/{repo}")
    print("完成")


if __name__ == "__main__":
    main()
