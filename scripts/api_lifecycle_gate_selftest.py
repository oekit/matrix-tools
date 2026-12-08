#!/usr/bin/env python3
"""API 生命周期门禁自测：判据脚本自己先得能证明「它抓得住自己要防的东西」。

**为什么要有这道自测**：门禁脚本坏掉的形态很安静——判据写错（集合比对方向
反了、标记识别放宽了、漏登记判成了幽灵登记）时，它会**全绿通过**，而真实漂移
就在那儿。本自测用「变异体」反向证明：故意注入每一种漂移，断言门禁**精确**
判红；再断言未变异的干净态判绿。

自测覆盖的漂移形态（每一条都是清单/包注释/生产包集合之间的一种不一致）：

| 形态 | 期望 |
|---|---|
| 漏登记（新增包未进清单） | 判红 |
| 幽灵登记（清单里的包已不存在） | 判红 |
| level 与包注释标记不一致 | 判红 |
| 包注释标记缺失 | 判红 |
| 包注释标记出现多处 | 判红 |
| reason 为空 | 判红 |
| since 形态非法 | 判红 |
| level 不在词表 | 判红 |
| Deprecated 缺 replacement | 判红 |
| replacement 指向不存在的符号 | 判红 |
| replacement 形态非法（缺符号名 / 缺模块路径 / 未导出 / 指别的仓） | 判红 |
| replacement 指向真实存在的导出符号 | 判绿 |
| 非 Deprecated 却带 replacement | 判红 |
| 清单字段名拼错 | 判红 |
| 清单 version 不是 1 | 判红 |
| symbols 缺 remove / remove 形态非法 | 判红 |
| remove 逾期（当前模块最新 tag ≥ remove 且符号仍在） | 判红 |
| remove 未逾期（当前模块最新 tag < remove） | 判绿 |
| remove 期限无法核对（无 tag 且未显式声明） | 判红（判不了 ≠ 通过） |
| 嵌套模块内 `// Deprecated:` 不得越界红到父清单，且嵌套模块自身必抓 | 父绿 / 嵌套未登红 / 嵌套登记后绿 |
| 嵌套模块 `remove` 期限按嵌套 tag 线判定（不读父模块 tag / 无嵌套 tag 不回退） | 父高嵌低判绿 / 嵌达期限必红 / 无嵌 tag 判红 |
| 可选 `docs/api-compat.md` 一致性（`--check-compat-doc`） | 默认不破坏 / 开启后一致绿·since 漂移红·缺表红 |
| 通用化：replacement 的 selfModule 取自目标仓 go.mod | 指对判绿 / 指错判红 |
| 干净态 | 判绿 |
| 清单文件不存在 | 退出码 2（判不了 ≠ 通过） |

**无副作用、不联网**：只在临时目录里造最小仓，不碰真实仓库。
用法：python3 scripts/api_lifecycle_gate_selftest.py
"""
from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from api_lifecycle_gate import check, latest_top_tag, parse_manifest  # noqa: E402

FAILURES = []


def build_repo(root: Path, packages, entries, version="1", module="github.com/oekit/pkg"):
    """造一个最小 pkg 仓：go.mod（selfModule 事实源）+ 每包 doc.go + 清单。"""
    root.mkdir(parents=True, exist_ok=True)
    (root / "go.mod").write_text(f"module {module}\n\ngo 1.26\n", encoding="utf-8")
    for pkg, level in packages.items():
        d = root / pkg
        d.mkdir(parents=True, exist_ok=True)
        marker = f"// 生命周期: {level}——测试用标记。"
        (d / "doc.go").write_text(
            f"// Package {pkg.split('/')[-1]} 测试包。\n//\n{marker}\npackage {pkg.split('/')[-1]}\n",
            encoding="utf-8",
        )
    lines = ["# 测试清单", "", f"version: {version}", "", "packages:"]
    for e in entries:
        lines.append(f"  - pkg: {e['pkg']}")
        lines.append(f"    level: {e.get('level', 'Experimental')}")
        lines.append(f"    since: {e.get('since', 'v0.1.0')}")
        lines.append(f"    reason: {e.get('reason', '测试用理由')}")
        if e.get("replacement"):
            lines.append(f"    replacement: {e['replacement']}")
    (root / "api-lifecycle.yaml").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return root


def expect_red(name, mutate):
    """注入变异 ⇒ 必须判红。"""
    tmp = Path(tempfile.mkdtemp(prefix="apilife_"))
    try:
        repo = tmp / "pkg"
        build_repo(repo, {"alpha": "Stable", "beta": "Experimental"},
                   [{"pkg": "alpha", "level": "Stable"}, {"pkg": "beta", "level": "Experimental"}])
        mutate(repo)
        probs = check(repo)
        if not probs:
            FAILURES.append(f"{name}: 期望判红，实际判绿（门禁没抓住这种漂移）")
            print(f"  ✗ {name}: 期望判红，实际判绿")
        else:
            print(f"  ✓ {name}: 判红（{probs[0][:60]}）")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def expect_green(name):
    tmp = Path(tempfile.mkdtemp(prefix="apilife_"))
    try:
        repo = tmp / "pkg"
        build_repo(repo, {"alpha": "Stable", "beta": "Experimental"},
                   [{"pkg": "alpha", "level": "Stable"}, {"pkg": "beta", "level": "Experimental"}])
        probs = check(repo)
        if probs:
            FAILURES.append(f"{name}: 期望判绿，实际判红：{probs}")
            print(f"  ✗ {name}: 期望判绿，实际判红 {probs}")
        else:
            print(f"  ✓ {name}: 判绿")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def edit_manifest(repo: Path, fn):
    p = repo / "api-lifecycle.yaml"
    p.write_text(fn(p.read_text(encoding="utf-8")), encoding="utf-8")


NL = chr(10)


def build_deprecated_repo(root: Path, replacement: str):
    """造一个只有 alpha 一个包的仓：alpha 带 Deprecated 标记 + 若干真实导出符号。"""
    root.mkdir(parents=True, exist_ok=True)
    (root / "go.mod").write_text("module github.com/oekit/pkg\n\ngo 1.26\n", encoding="utf-8")
    d = root / "alpha"
    d.mkdir(parents=True, exist_ok=True)
    (d / "doc.go").write_text(
        "// Package alpha 测试包。" + NL + "//" + NL
        + "// 生命周期: Deprecated——测试用标记。" + NL + "package alpha" + NL,
        encoding="utf-8")
    (d / "sym.go").write_text(
        "package alpha" + NL + NL
        + "func Exported() {}" + NL + NL
        + "type ExportedType struct{}" + NL + NL
        + "var ExportedVar = 1" + NL + NL
        + "const ExportedConst = 2" + NL + NL
        + "type (" + NL + "GroupedA struct{}" + NL + "GroupedB int" + NL + ")" + NL,
        encoding="utf-8")
    lines = ["# 测试清单", "", "version: 1", "", "packages:",
             "  - pkg: alpha", "    level: Deprecated", "    since: v0.1.0",
             "    reason: 测试用理由", "    replacement: " + replacement]
    (root / "api-lifecycle.yaml").write_text(NL.join(lines) + NL, encoding="utf-8")
    return root


def expect_replacement(name, replacement, want_red):
    """replacement 形态与符号存在性判定：want_red=True 期望判红。"""
    tmp = Path(tempfile.mkdtemp(prefix="apilife_repl_"))
    try:
        repo = tmp / "pkg"
        build_deprecated_repo(repo, replacement)
        probs = check(repo)
        red = bool(probs)
        if red != want_red:
            FAILURES.append("%s: 期望%s，实际%s（probs=%s）"
                            % (name, "判红" if want_red else "判绿",
                               "判红" if red else "判绿", probs))
            print("  ✗ %s: 期望%s，实际%s" % (name, "判红" if want_red else "判绿",
                                             "判红" if red else "判绿"))
        else:
            detail = ("判红（%s）" % probs[0][:60]) if red else "判绿"
            print("  ✓ %s: %s" % (name, detail))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main() -> int:
    print("=== API 生命周期门禁自测 ===")
    expect_green("干净态")

    expect_red("漏登记（新增包未进清单）",
               lambda r: (r / "gamma").mkdir() or ((r / "gamma" / "doc.go").write_text(
                   "// Package gamma 测试包。\npackage gamma\n", encoding="utf-8")))
    expect_red("幽灵登记（清单里的包不存在）",
               lambda r: edit_manifest(r, lambda s: s.replace("  - pkg: beta\n", "  - pkg: ghost\n")))
    expect_red("level 与包注释不一致",
               lambda r: edit_manifest(r, lambda s: s.replace(
                   "  - pkg: alpha\n    level: Stable", "  - pkg: alpha\n    level: Experimental")))
    expect_red("包注释标记缺失",
               lambda r: (r / "beta" / "doc.go").write_text(
                   "// Package beta 测试包。\npackage beta\n", encoding="utf-8"))
    expect_red("包注释标记多处",
               lambda r: (r / "beta" / "doc.go").write_text(
                   "// 生命周期: Experimental——标记一。\n//\n// 生命周期: Experimental——标记二。\npackage beta\n",
                   encoding="utf-8"))
    expect_red("reason 为空",
               lambda r: edit_manifest(r, lambda s: s.replace("    reason: 测试用理由", "    reason:")))
    expect_red("since 形态非法",
               lambda r: edit_manifest(r, lambda s: s.replace("    since: v0.1.0", "    since: 0.1")))
    expect_red("level 不在词表",
               lambda r: edit_manifest(r, lambda s: s.replace("    level: Stable", "    level: GA")))
    expect_red("Deprecated 缺 replacement",
               lambda r: edit_manifest(r, lambda s: s.replace(
                   "  - pkg: alpha\n    level: Stable", "  - pkg: alpha\n    level: Deprecated")))
    expect_red("非 Deprecated 却带 replacement",
               lambda r: edit_manifest(r, lambda s: s.replace(
                   "    reason: 测试用理由", "    reason: 测试用理由\n    replacement: github.com/oekit/pkg/alpha.X")))
    expect_red("清单字段名拼错",
               lambda r: edit_manifest(r, lambda s: s.replace("    since: v0.1.0", "    sice: v0.1.0")))
    expect_red("清单 version 不是 1",
               lambda r: edit_manifest(r, lambda s: s.replace("version: 1", "version: 2")))

    # ── replacement 形态与符号存在性（对齐 kernel checkReplacements）──
    expect_replacement("replacement 指向真实导出符号（func）",
                       "github.com/oekit/pkg/alpha.Exported", False)
    expect_replacement("replacement 指向真实导出符号（type）",
                       "github.com/oekit/pkg/alpha.ExportedType", False)
    expect_replacement("replacement 指向真实导出符号（var）",
                       "github.com/oekit/pkg/alpha.ExportedVar", False)
    expect_replacement("replacement 指向真实导出符号（const）",
                       "github.com/oekit/pkg/alpha.ExportedConst", False)
    expect_replacement("replacement 指向括号分组里的符号",
                       "github.com/oekit/pkg/alpha.GroupedA", False)
    expect_replacement("replacement 指向不存在的符号",
                       "github.com/oekit/pkg/alpha.Missing", True)
    expect_replacement("replacement 指向未导出符号",
                       "github.com/oekit/pkg/alpha.exported", True)
    expect_replacement("replacement 指向别的仓",
                       "github.com/other/pkg/alpha.Exported", True)
    expect_replacement("replacement 形态缺符号名",
                       "github.com/oekit/pkg/alpha", True)
    expect_replacement("replacement 形态缺模块路径",
                       "alpha.Exported", True)
    expect_replacement("replacement 指向不存在的包目录",
                       "github.com/oekit/pkg/ghost.Exported", True)

    # ── symbol 级 // Deprecated: 注册面（2026-11-28 治理审计）──
    def build_sym_repo(root: Path, manifest_extra: str, with_marker: bool = True,
                       module: str = "github.com/oekit/pkg"):
        """造 alpha 包：一个带 // Deprecated: 标记的导出符号（可选）+ 可追加的 symbols 段。"""
        root.mkdir(parents=True, exist_ok=True)
        (root / "go.mod").write_text(f"module {module}\n\ngo 1.26\n", encoding="utf-8")
        d = root / "alpha"
        d.mkdir(parents=True, exist_ok=True)
        (d / "doc.go").write_text(
            "// Package alpha 测试包。" + NL + "//" + NL
            + "// 生命周期: Stable——测试用标记。" + NL + "package alpha" + NL,
            encoding="utf-8")
        marker = ("// OldWay 旧入口。" + NL + "//" + NL
                  + "// Deprecated: 已迁移到 NewWay（测试用）。" + NL) if with_marker else ""
        (d / "sym.go").write_text(
            "package alpha" + NL + NL + marker
            + "func OldWay() {}" + NL + NL
            + "func NewWay() {}" + NL,
            encoding="utf-8")
        manifest = ("# 测试清单" + NL + NL + "version: 1" + NL + NL
                    + "packages:" + NL
                    + "  - pkg: alpha" + NL
                    + "    level: Stable" + NL
                    + "    since: v0.1.0" + NL
                    + "    reason: 测试用理由" + NL)
        if manifest_extra:
            manifest += manifest_extra
        (root / "api-lifecycle.yaml").write_text(manifest, encoding="utf-8")
        return root

    def expect_sym(name, manifest_extra, with_marker, want_red, mutate=None,
                   latest_tag="v0.1.0", module="github.com/oekit/pkg"):
        tmp = Path(tempfile.mkdtemp(prefix="apilife_"))
        try:
            repo = build_sym_repo(tmp / "pkg", manifest_extra, with_marker, module=module)
            if mutate:
                mutate(repo)
            probs = check(repo, latest_tag=latest_tag)
            if want_red and not probs:
                FAILURES.append(f"{name}: 期望判红，实际判绿")
                print(f"  ✗ {name}: 期望判红，实际判绿")
            elif not want_red and probs:
                FAILURES.append(f"{name}: 期望判绿，实际判红：{probs}")
                print(f"  ✗ {name}: 期望判绿，实际判红 {probs}")
            else:
                print(f"  ✓ {name}: {'判红' if want_red else '判绿'}"
                      + (f"（{probs[0][:56]}）" if probs else ""))
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    SYM_OK = ("symbols:" + NL
              + "  - pkg: alpha" + NL
              + "    symbol: OldWay" + NL
              + "    since: v0.2.0" + NL
              + "    remove: v0.9.0" + NL
              + "    reason: 已迁移到 NewWay（测试用）" + NL
              + "    replacement: github.com/oekit/pkg/alpha.NewWay" + NL)

    expect_sym("symbol 标记+登记+替代指向齐全（判绿）", SYM_OK, True, False)
    expect_sym("symbol 有标记无登记（判红——退役必须注册移除计划）", "", True, True)
    expect_sym("symbol 有登记无标记（判红——登记与标记必须同处）", SYM_OK, False, True)
    expect_sym("symbol 登记缺 replacement（判红）",
               SYM_OK.replace("    replacement: github.com/oekit/pkg/alpha.NewWay" + NL, ""),
               True, True)
    expect_sym("symbol 登记缺 reason（判红）",
               SYM_OK.replace("    reason: 已迁移到 NewWay（测试用）" + NL, ""),
               True, True)
    expect_sym("symbol 登记指向不存在的符号（判红）",
               SYM_OK.replace("symbol: OldWay", "symbol: Ghost")
                     .replace("replacement: github.com/oekit/pkg/alpha.NewWay",
                              "replacement: github.com/oekit/pkg/alpha.NewWay"),
               True, True)
    expect_sym("symbol since 形态非法（判红）",
               SYM_OK.replace("since: v0.2.0", "since: 0.2"),
               True, True)
    expect_sym("symbol 替代指向 stdlib 形态（判绿）",
               SYM_OK.replace("replacement: github.com/oekit/pkg/alpha.NewWay",
                              "replacement: stdlib:alpha.NewWay"),
               True, False)
    expect_sym("symbol stdlib 替代形态非法（判红）",
               SYM_OK.replace("replacement: github.com/oekit/pkg/alpha.NewWay",
                              "replacement: stdlib:Alpha.NewWay"),
               True, True)
    expect_sym("symbol 幽灵包登记（判红）",
               SYM_OK.replace("- pkg: alpha", "- pkg: ghost"),
               True, True)

    # ── remove 删除期限（承诺删除的最晚版本）──
    expect_sym("remove 逾期（最新 tag ≥ remove 且符号仍在）判红",
               SYM_OK, True, True, latest_tag="v0.9.0")
    expect_sym("remove 未逾期（最新 tag < remove）判绿",
               SYM_OK, True, False, latest_tag="v0.8.9")
    expect_sym("缺 remove（判红——退役登记必须给删除期限）",
               SYM_OK.replace("    remove: v0.9.0" + NL, ""),
               True, True)
    expect_sym("remove 形态非法（判红）",
               SYM_OK.replace("remove: v0.9.0", "remove: 0.9"),
               True, True)
    expect_sym("remove 早于 since（判红——期限不得早于退役起点）",
               SYM_OK.replace("since: v0.2.0", "since: v0.5.0")
                     .replace("remove: v0.9.0", "remove: v0.3.0"),
               True, True, latest_tag="v0.1.0")
    expect_sym("remove 期限无法核对（非 git 仓且未声明最新 tag）判红",
               SYM_OK, True, True, latest_tag=None)

    # ── 通用化：selfModule 取自目标仓 go.mod，replacement 判据随仓变化 ──
    expect_sym("通用化：replacement 落在目标仓 module 下（判绿）",
               SYM_OK.replace("github.com/oekit/pkg/alpha.NewWay",
                              "example.com/acme/lib/alpha.NewWay"),
               True, False, module="example.com/acme/lib")
    expect_sym("通用化：replacement 指到别的 module（判红）",
               SYM_OK.replace("github.com/oekit/pkg/alpha.NewWay",
                              "example.com/acme/lib/alpha.NewWay"),
               True, True)

    # 清单不存在 ⇒ 退出码 2（判不了 ≠ 通过）
    tmp = Path(tempfile.mkdtemp(prefix="apilife_"))
    try:
        empty = tmp / "pkg"
        empty.mkdir()
        (empty / "alpha").mkdir()
        (empty / "alpha" / "doc.go").write_text("package alpha\n", encoding="utf-8")
        probs = check(empty)
        if not probs:
            FAILURES.append("清单不存在: 期望报出读不到清单，实际无问题")
            print("  ✗ 清单不存在: 期望判红")
        else:
            print(f"  ✓ 清单不存在: 判红（{probs[0][:60]}）")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    # ── 根包 + 嵌套模块边界（matrix-tools#397，logx 接入时补齐）──
    #
    # 根包：Go 模块的根目录本身就是一个包（相对路径 "."）。此前 rel == "."
    # 被 continue 掉 ⇒ 根包从来没进过覆盖面——而根包往往消费面最大
    # （实测 logx 根包 31 个跨 org 消费仓 / 339 处 import）。
    tmp = Path(tempfile.mkdtemp(prefix="apilife_"))
    try:
        repo = tmp / "logx"
        repo.mkdir(parents=True, exist_ok=True)
        (repo / "go.mod").write_text("module github.com/oekit/logx" + NL + NL + "go 1.26" + NL,
                                    encoding="utf-8")
        (repo / "doc.go").write_text(
            "// Package logx 根包。" + NL + "//" + NL
            + "// 生命周期: Stable——测试用标记。" + NL + "package logx" + NL,
            encoding="utf-8")
        (repo / "sub").mkdir(exist_ok=True)
        (repo / "sub" / "doc.go").write_text(
            "// Package sub 子包。" + NL + "//" + NL
            + "// 生命周期: Experimental——测试用标记。" + NL + "package sub" + NL,
            encoding="utf-8")
        # 嵌套模块：自带 go.mod ⇒ 独立模块 ⇒ 不进本模块的包集合
        (repo / "nested").mkdir(exist_ok=True)
        (repo / "nested" / "go.mod").write_text("module github.com/oekit/logx/nested" + NL,
                                              encoding="utf-8")
        (repo / "nested" / "doc.go").write_text(
            "// Package nested 嵌套模块的包。" + NL + "//" + NL
            + "// 生命周期: Experimental——测试用标记。" + NL + "package nested" + NL,
            encoding="utf-8")
        (repo / "api-lifecycle.yaml").write_text(
            "version: 1" + NL + NL + "packages:" + NL
            + "  - pkg: ." + NL
            + "    level: Stable" + NL
            + "    since: v0.1.0" + NL
            + "    reason: 根包（测试用）" + NL
            + "  - pkg: sub" + NL
            + "    level: Experimental" + NL
            + "    since: v0.1.0" + NL
            + "    reason: 子包（测试用）" + NL,
            encoding="utf-8")
        probs = check(repo, latest_tag="v0.1.0")
        if probs:
            FAILURES.append("根包+嵌套模块边界：期望判绿，实际判红：" + str(probs))
            print("  ✗ 根包+嵌套模块边界: 期望判绿，实际判红 " + str(probs))
        else:
            print("  ✓ 根包+嵌套模块边界: 判绿（根包计入、嵌套模块不计入）")
        # 变异自证：清单漏登记根包 ⇒ 必须判红（证明根包真的进了覆盖面）
        p = repo / "api-lifecycle.yaml"
        p.write_text(p.read_text(encoding="utf-8").replace("  - pkg: ." + NL, ""),
                     encoding="utf-8")
        probs2 = check(repo, latest_tag="v0.1.0")
        if not any("未登记" in x for x in probs2):
            FAILURES.append("根包漏登记：期望判红（未登记），实际无：" + str(probs2))
            print("  ✗ 根包漏登记: 期望判红")
        else:
            print("  ✓ 根包漏登记: 判红（" + probs2[0][:56] + "）")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    # ── 嵌套模块两处休眠红/绿路径回归（matrix-tools#409）──
    #
    # 洞 1：嵌套模块内出现 `// Deprecated:` 时，scan_deprecated_symbols 不得越过
    # 嵌套模块的 go.mod 边界把退役符号收缴到父模块清单（否则父清单无法合规登记，
    # 形成死锁）；而对嵌套模块本身运行时，必须正确发现并要求登记（含根包与子包）。
    tmp = Path(tempfile.mkdtemp(prefix="apilife_409_h1_"))
    try:
        parent = tmp / "parent"
        parent.mkdir(parents=True, exist_ok=True)
        (parent / "go.mod").write_text("module github.com/oekit/parent" + NL + NL + "go 1.26" + NL,
                                       encoding="utf-8")
        (parent / "doc.go").write_text(
            "// Package parent 根包。" + NL + "//" + NL
            + "// 生命周期: Stable——测试用标记。" + NL + "package parent" + NL,
            encoding="utf-8")
        (parent / "api-lifecycle.yaml").write_text(
            "version: 1" + NL + NL + "packages:" + NL
            + "  - pkg: ." + NL
            + "    level: Stable" + NL
            + "    since: v0.1.0" + NL
            + "    reason: 父模块根包（测试用）" + NL,
            encoding="utf-8")
        # 嵌套模块（自带 go.mod），根包与子包均含 // Deprecated:
        nested = parent / "nested"
        nested.mkdir(parents=True, exist_ok=True)
        (nested / "go.mod").write_text("module github.com/oekit/parent/nested" + NL + NL + "go 1.26" + NL,
                                       encoding="utf-8")
        (nested / "doc.go").write_text(
            "// Package nested 嵌套模块根包。" + NL + "//" + NL
            + "// 生命周期: Experimental——测试用标记。" + NL + "package nested" + NL,
            encoding="utf-8")
        (nested / "sym.go").write_text(
            "package nested" + NL + NL
            + "// OldNested 旧入口。" + NL + "//" + NL
            + "// Deprecated: 请改用 NewNested。" + NL
            + "func OldNested() {}" + NL + NL
            + "func NewNested() {}" + NL,
            encoding="utf-8")
        (nested / "sub").mkdir(exist_ok=True)
        (nested / "sub" / "doc.go").write_text(
            "// Package sub 嵌套模块子包。" + NL + "//" + NL
            + "// 生命周期: Experimental——测试用标记。" + NL + "package sub" + NL,
            encoding="utf-8")
        (nested / "sub" / "sym.go").write_text(
            "package sub" + NL + NL
            + "// OldDeep 旧子包入口。" + NL + "//" + NL
            + "// Deprecated: 请改用 NewDeep。" + NL
            + "func OldDeep() {}" + NL + NL
            + "func NewDeep() {}" + NL,
            encoding="utf-8")
        nested_base_yaml = (
            "version: 1" + NL + NL + "packages:" + NL
            + "  - pkg: ." + NL
            + "    level: Experimental" + NL
            + "    since: v0.1.0" + NL
            + "    reason: 嵌套模块根包（测试用）" + NL
            + "  - pkg: sub" + NL
            + "    level: Experimental" + NL
            + "    since: v0.1.0" + NL
            + "    reason: 嵌套模块子包（测试用）" + NL
        )
        (nested / "api-lifecycle.yaml").write_text(nested_base_yaml, encoding="utf-8")

        # H1-a：对父模块运行——不得把嵌套模块（含其子包）里的 Deprecated 报红到父清单
        p_parent = check(parent, latest_tag="v0.1.0")
        if p_parent:
            FAILURES.append("洞1-父模块隔离：嵌套模块内有 Deprecated 时父模块期望判绿，实际判红：" + str(p_parent))
            print("  ✗ 洞1-父模块隔离: 期望判绿，实际判红 " + str(p_parent))
        else:
            print("  ✓ 洞1-父模块隔离: 判绿（嵌套模块内 // Deprecated: 不越界红到父清单）")

        # H1-b：对嵌套模块本身运行（未登记 symbols）——必须精准发现并报红（根包与子包都抓到）
        p_nested_unreg = check(nested, latest_tag="v0.1.0")
        got_root = any("OldNested" in x and "symbols 段无登记" in x for x in p_nested_unreg)
        got_sub = any("OldDeep" in x and "symbols 段无登记" in x for x in p_nested_unreg)
        if not (got_root and got_sub):
            FAILURES.append("洞1-嵌套自身发现：期望报出 OldNested 与 OldDeep 无登记，实际：" + str(p_nested_unreg))
            print("  ✗ 洞1-嵌套自身发现: 未同时抓到 OldNested 与 OldDeep " + str(p_nested_unreg))
        else:
            print("  ✓ 洞1-嵌套自身发现: 判红（嵌套根包 OldNested 与子包 OldDeep 均被要求登记）")

        # H1-c：嵌套模块合规登记 symbols 后——必须判绿（验证根包 pkg: . 与 scan_deprecated_symbols 口径一致）
        (nested / "api-lifecycle.yaml").write_text(
            nested_base_yaml + NL + "symbols:" + NL
            + "  - pkg: ." + NL
            + "    symbol: OldNested" + NL
            + "    since: v0.1.0" + NL
            + "    remove: v0.9.0" + NL
            + "    reason: 已迁移到 NewNested（测试用）" + NL
            + "    replacement: github.com/oekit/parent/nested.NewNested" + NL
            + "  - pkg: sub" + NL
            + "    symbol: OldDeep" + NL
            + "    since: v0.1.0" + NL
            + "    remove: v0.9.0" + NL
            + "    reason: 已迁移到 NewDeep（测试用）" + NL
            + "    replacement: github.com/oekit/parent/nested/sub.NewDeep" + NL,
            encoding="utf-8")
        p_nested_ok = check(nested, latest_tag="v0.1.0")
        if p_nested_ok:
            FAILURES.append("洞1-嵌套合规登记：期望判绿，实际判红：" + str(p_nested_ok))
            print("  ✗ 洞1-嵌套合规登记: 期望判绿，实际判红 " + str(p_nested_ok))
        else:
            print("  ✓ 洞1-嵌套合规登记: 判绿（嵌套模块根包与子包 symbols 登记均一致）")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    # 洞 2：嵌套模块台账带 symbols remove 期限时，latest_top_tag 必须按嵌套路径前缀
    # `<rel>/vX.Y.Z` 读嵌套线 tag（无对应嵌套 tag 返回 None，绝不回退到父模块 tag）。
    def _git(cwd: Path, *args: str):
        subprocess.run(["git", "-C", str(cwd), *args], check=True, capture_output=True, text=True)

    def _build_nested_git_repo(root: Path, parent_tags: list[str], extra_tags: list[str]):
        """造带真实 git tag 的多模块仓：根模块 + nacos + transport/hertzbridge。"""
        root.mkdir(parents=True, exist_ok=True)
        _git(root, "init")
        _git(root, "config", "user.name", "selftest")
        _git(root, "config", "user.email", "selftest@example.com")
        # 根模块（也带一个 Deprecated 符号，remove: v0.5.0）
        (root / "go.mod").write_text("module github.com/oekit/parent" + NL + NL + "go 1.26" + NL,
                                     encoding="utf-8")
        (root / "doc.go").write_text(
            "// Package parent 根包。" + NL + "//" + NL
            + "// 生命周期: Stable——测试用标记。" + NL + "package parent" + NL,
            encoding="utf-8")
        (root / "sym.go").write_text(
            "package parent" + NL + NL
            + "// OldRoot 旧根入口。" + NL + "//" + NL
            + "// Deprecated: 请改用 NewRoot。" + NL
            + "func OldRoot() {}" + NL + NL
            + "func NewRoot() {}" + NL,
            encoding="utf-8")
        (root / "api-lifecycle.yaml").write_text(
            "version: 1" + NL + NL + "packages:" + NL
            + "  - pkg: ." + NL
            + "    level: Stable" + NL
            + "    since: v0.1.0" + NL
            + "    reason: 根包（测试用）" + NL + NL
            + "symbols:" + NL
            + "  - pkg: ." + NL
            + "    symbol: OldRoot" + NL
            + "    since: v0.1.0" + NL
            + "    remove: v0.5.0" + NL
            + "    reason: 已迁移到 NewRoot（测试用）" + NL
            + "    replacement: github.com/oekit/parent.NewRoot" + NL,
            encoding="utf-8")
        # 单层嵌套 nacos + 深层嵌套 transport/hertzbridge（均带 remove: v0.5.0）
        for rel, pkg_name in [("nacos", "nacos"), ("transport/hertzbridge", "hertzbridge")]:
            mod_dir = root / rel
            mod_dir.mkdir(parents=True, exist_ok=True)
            mod_path = f"github.com/oekit/parent/{rel}"
            (mod_dir / "go.mod").write_text(f"module {mod_path}{NL}{NL}go 1.26{NL}", encoding="utf-8")
            (mod_dir / "doc.go").write_text(
                f"// Package {pkg_name} 嵌套测试包。{NL}//{NL}"
                f"// 生命周期: Stable——测试用标记。{NL}package {pkg_name}{NL}",
                encoding="utf-8")
            (mod_dir / "sym.go").write_text(
                f"package {pkg_name}{NL}{NL}"
                f"// OldWay 旧入口。{NL}//{NL}"
                f"// Deprecated: 请改用 NewWay。{NL}"
                f"func OldWay() {{}}{NL}{NL}"
                f"func NewWay() {{}}{NL}",
                encoding="utf-8")
            (mod_dir / "api-lifecycle.yaml").write_text(
                "version: 1" + NL + NL + "packages:" + NL
                + "  - pkg: ." + NL
                + "    level: Stable" + NL
                + "    since: v0.1.0" + NL
                + "    reason: 嵌套模块根包（测试用）" + NL + NL
                + "symbols:" + NL
                + "  - pkg: ." + NL
                + "    symbol: OldWay" + NL
                + "    since: v0.1.0" + NL
                + "    remove: v0.5.0" + NL
                + "    reason: 已迁移到 NewWay（测试用）" + NL
                + f"    replacement: {mod_path}.NewWay" + NL,
                encoding="utf-8")
        _git(root, "add", ".")
        _git(root, "commit", "-m", "init")
        for tag in parent_tags + extra_tags:
            _git(root, "tag", tag)
        return root

    # H2-a：只有父模块 tag v0.9.1、没有 nacos/v* tag ⇒ 不得回退到父 tag，判不了 ≠ 通过
    tmp = Path(tempfile.mkdtemp(prefix="apilife_409_h2a_"))
    try:
        repo = _build_nested_git_repo(tmp / "repo", ["v0.9.1"], [])
        t_nacos, err_nacos = latest_top_tag(repo / "nacos")
        if t_nacos is not None or not err_nacos:
            FAILURES.append(f"洞2-无嵌套tag不回退：期望 (None, err)，实际 ({t_nacos!r}, {err_nacos!r})")
            print(f"  ✗ 洞2-无嵌套tag不回退: 返回了 {t_nacos!r}（误读父模块 tag）")
        else:
            p = check(repo / "nacos", latest_tag=None)
            if not any("无法核对" in x for x in p):
                FAILURES.append("洞2-无嵌套tag判红：期望报无法核对，实际：" + str(p))
                print("  ✗ 洞2-无嵌套tag判红: 未报无法核对 " + str(p))
            else:
                print("  ✓ 洞2-无嵌套tag不回退: 返回 None 且门禁判红（不回退父 tag v0.9.1）")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    # H2-b：父 tag 高于 remove（v0.9.1 ≥ v0.5.0）、嵌套 tag 低于 remove（nacos/v0.3.28、
    # transport/hertzbridge/v0.1.1 < v0.5.0）⇒ 不得假红（并验证同名兄弟前缀不串线）
    tmp = Path(tempfile.mkdtemp(prefix="apilife_409_h2b_"))
    try:
        repo = _build_nested_git_repo(
            tmp / "repo",
            ["v0.9.1"],
            ["nacos/v0.3.9", "nacos/v0.3.28", "nacosimpl/v0.9.0",
             "transport/v0.9.9", "transport/hertzbridge/v0.1.1"],
        )
        t_nacos, _ = latest_top_tag(repo / "nacos")
        t_hb, _ = latest_top_tag(repo / "transport" / "hertzbridge")
        p_nacos = check(repo / "nacos", latest_tag=None)
        p_hb = check(repo / "transport" / "hertzbridge", latest_tag=None)
        if t_nacos != "v0.3.28" or p_nacos:
            FAILURES.append(f"洞2-父高嵌低(nacos)：期望 tag=v0.3.28 且判绿，实际 tag={t_nacos!r}, probs={p_nacos}")
            print(f"  ✗ 洞2-父高嵌低(nacos): tag={t_nacos!r}, probs={p_nacos}")
        else:
            print("  ✓ 洞2-父高嵌低(nacos): tag=v0.3.28 且判绿（父 tag v0.9.1 不导致假红）")
        if t_hb != "v0.1.1" or p_hb:
            FAILURES.append(f"洞2-父高嵌低(深层路径)：期望 tag=v0.1.1 且判绿，实际 tag={t_hb!r}, probs={p_hb}")
            print(f"  ✗ 洞2-父高嵌低(深层路径): tag={t_hb!r}, probs={p_hb}")
        else:
            print("  ✓ 洞2-父高嵌低(深层路径): tag=v0.1.1 且判绿（多级前缀 transport/hertzbridge 正确隔离）")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    # H2-c：父 tag 低于 remove（v0.2.0 < v0.5.0）、嵌套 tag 达到/超过 remove
    # （nacos/v0.5.0 == v0.5.0、transport/hertzbridge/v0.6.0 > v0.5.0）⇒ 嵌套必须真红，
    # 而父模块自身按顶层 v0.2.0 判绿（不被嵌套线高版本干扰）
    tmp = Path(tempfile.mkdtemp(prefix="apilife_409_h2c_"))
    try:
        repo = _build_nested_git_repo(
            tmp / "repo",
            ["v0.2.0"],
            ["nacos/v0.5.0", "transport/hertzbridge/v0.6.0"],
        )
        t_nacos, _ = latest_top_tag(repo / "nacos")
        t_hb, _ = latest_top_tag(repo / "transport" / "hertzbridge")
        t_root, _ = latest_top_tag(repo)
        p_nacos = check(repo / "nacos", latest_tag=None)
        p_hb = check(repo / "transport" / "hertzbridge", latest_tag=None)
        p_root = check(repo, latest_tag=None)
        if t_nacos != "v0.5.0" or not any("已到/超过 remove 期限" in x for x in p_nacos):
            FAILURES.append(f"洞2-嵌达期限必红(nacos)：期望 tag=v0.5.0 且逾期判红，实际 tag={t_nacos!r}, probs={p_nacos}")
            print(f"  ✗ 洞2-嵌达期限必红(nacos): tag={t_nacos!r}, probs={p_nacos}")
        else:
            print("  ✓ 洞2-嵌达期限必红(nacos): tag=v0.5.0 达到 remove v0.5.0 判红（即使父 tag 仅 v0.2.0）")
        if t_hb != "v0.6.0" or not any("已到/超过 remove 期限" in x for x in p_hb):
            FAILURES.append(f"洞2-嵌超期限必红(深层路径)：期望 tag=v0.6.0 且逾期判红，实际 tag={t_hb!r}, probs={p_hb}")
            print(f"  ✗ 洞2-嵌超期限必红(深层路径): tag={t_hb!r}, probs={p_hb}")
        else:
            print("  ✓ 洞2-嵌超期限必红(深层路径): tag=v0.6.0 超过 remove v0.5.0 判红")
        if t_root != "v0.2.0" or p_root:
            FAILURES.append(f"洞2-父模块不串嵌套线：期望 tag=v0.2.0 且判绿，实际 tag={t_root!r}, probs={p_root}")
            print(f"  ✗ 洞2-父模块不串嵌套线: tag={t_root!r}, probs={p_root}")
        else:
            print("  ✓ 洞2-父模块不串嵌套线: 根模块 tag=v0.2.0 且判绿（不受嵌套 tag v0.5.0/v0.6.0 干扰）")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    # ── 可选 docs/api-compat.md 一致性校验（--check-compat-doc，matrix-tools#409）──
    tmp = Path(tempfile.mkdtemp(prefix="apilife_409_doc_"))
    try:
        repo = tmp / "svc"
        _git(repo if repo.exists() else (repo.mkdir(parents=True) or repo), "init")
        _git(repo, "config", "user.name", "selftest")
        _git(repo, "config", "user.email", "selftest@example.com")
        (repo / "go.mod").write_text("module github.com/oekit/svc" + NL + NL + "go 1.26" + NL, encoding="utf-8")
        (repo / "doc.go").write_text(
            "// Package svc 根包。" + NL + "//" + NL
            + "// 生命周期: Stable——测试用标记。" + NL + "package svc" + NL,
            encoding="utf-8")
        (repo / "api-lifecycle.yaml").write_text(
            "version: 1" + NL + NL + "packages:" + NL
            + "  - pkg: ." + NL
            + "    level: Stable" + NL
            + "    since: v0.4.0" + NL
            + "    reason: 根包（测试用）" + NL,
            encoding="utf-8")
        sub_mod = repo / "nacos"
        sub_mod.mkdir()
        (sub_mod / "go.mod").write_text("module github.com/oekit/svc/nacos" + NL + NL + "go 1.26" + NL, encoding="utf-8")
        (sub_mod / "doc.go").write_text(
            "// Package nacos 嵌套包。" + NL + "//" + NL
            + "// 生命周期: Experimental——测试用标记。" + NL + "package nacos" + NL,
            encoding="utf-8")
        (sub_mod / "api-lifecycle.yaml").write_text(
            "version: 1" + NL + NL + "packages:" + NL
            + "  - pkg: ." + NL
            + "    level: Experimental" + NL
            + "    since: v0.2.0" + NL
            + "    reason: 嵌套包（测试用）" + NL,
            encoding="utf-8")
        (repo / "docs").mkdir()
        compat_ok = (
            "# API 兼容口径" + NL + NL
            + "| 模块 | 包 | 级别 | since | 说明 |" + NL
            + "|---|---|---|---|---|" + NL
            + "| 根模块 | `.`（根包） | Stable | v0.4.0 | 根包 |" + NL
            + "| nacos | `.` | Experimental | v0.2.0 | 嵌套 |" + NL
        )
        (repo / "docs" / "api-compat.md").write_text(compat_ok, encoding="utf-8")

        # 一致时根模块与嵌套模块（自动向上定位仓根 docs/api-compat.md）均判绿
        p_doc_root = check(repo, check_compat_doc=True)
        p_doc_nested = check(sub_mod, check_compat_doc=True)
        if p_doc_root or p_doc_nested:
            FAILURES.append(f"compat-doc 一致：期望双绿，实际 root={p_doc_root}, nested={p_doc_nested}")
            print(f"  ✗ compat-doc 一致: root={p_doc_root}, nested={p_doc_nested}")
        else:
            print("  ✓ compat-doc 一致: 判绿（根模块与嵌套模块均与 docs/api-compat.md 对齐）")

        # 注入 since 漂移：默认模式仍绿（不破坏既有仓），--check-compat-doc 必须判红
        (repo / "docs" / "api-compat.md").write_text(
            compat_ok.replace("v0.4.0", "v0.1.0"), encoding="utf-8")
        p_default = check(repo)
        p_strict = check(repo, check_compat_doc=True)
        if p_default:
            FAILURES.append("compat-doc 默认关闭：默认模式不应因 api-compat.md 漂移判红：" + str(p_default))
            print("  ✗ compat-doc 默认关闭: 默认模式误判红 " + str(p_default))
        elif not any("since" in x and "不一致" in x for x in p_strict):
            FAILURES.append("compat-doc since 漂移：期望 --check-compat-doc 判红，实际：" + str(p_strict))
            print("  ✗ compat-doc since 漂移: 未抓到漂移 " + str(p_strict))
        else:
            print("  ✓ compat-doc since 漂移: 默认不破坏，--check-compat-doc 精准判红")

        # 缺表 ⇒ 判不了 ≠ 通过（判红）
        (repo / "docs" / "api-compat.md").write_text("# 无承诺表文档" + NL, encoding="utf-8")
        p_notbl = check(repo, check_compat_doc=True)
        if not any("未找到" in x for x in p_notbl):
            FAILURES.append("compat-doc 缺表：期望判红（判不了 ≠ 通过），实际：" + str(p_notbl))
            print("  ✗ compat-doc 缺表: 未判红 " + str(p_notbl))
        else:
            print("  ✓ compat-doc 缺表: 判红（判不了 ≠ 通过）")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    # 解析器对畸形清单返回 None（不静默放过）
    tmp = Path(tempfile.mkdtemp(prefix="apilife_"))
    try:
        bad = tmp / "pkg"
        bad.mkdir()
        (bad / "api-lifecycle.yaml").write_text("version: notanumber\npackages:\n", encoding="utf-8")
        parsed = parse_manifest(bad / "api-lifecycle.yaml")
        if parsed is not None:
            FAILURES.append("畸形清单: 期望解析失败返回 None")
            print("  ✗ 畸形清单: 期望解析失败")
        else:
            print("  ✓ 畸形清单: 解析失败被识破")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    print()
    if FAILURES:
        print(f"❌ 自测失败 {len(FAILURES)} 项：")
        for f in FAILURES:
            print(f"  - {f}")
        return 1
    print("✅ 自测全绿：门禁对每种漂移形态都判得住，干净态判绿")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
