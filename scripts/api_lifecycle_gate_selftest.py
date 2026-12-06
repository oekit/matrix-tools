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
| remove 逾期（最新顶层 tag ≥ remove 且符号仍在） | 判红 |
| remove 未逾期（最新顶层 tag < remove） | 判绿 |
| remove 期限无法核对（无 tag 且未显式声明） | 判红（判不了 ≠ 通过） |
| 通用化：replacement 的 selfModule 取自目标仓 go.mod | 指对判绿 / 指错判红 |
| 干净态 | 判绿 |
| 清单文件不存在 | 退出码 2（判不了 ≠ 通过） |

**无副作用、不联网**：只在临时目录里造最小仓，不碰真实仓库。
用法：python3 scripts/api_lifecycle_gate_selftest.py
"""
from __future__ import annotations

import shutil
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from api_lifecycle_gate import check, parse_manifest  # noqa: E402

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
