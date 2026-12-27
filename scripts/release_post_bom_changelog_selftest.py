#!/usr/bin/env python3
"""release_post BOM bump 写 CHANGELOG 版本节的自测（matrix-tools#440）。

防的是什么：oekit/oekit#467 起 CI 强制「CHANGELOG 顶部版本节 ↔ matrix.go
const Version」一致，而 release_post 的 BOM bump 只跑 gen_matrix_go（改
go.mod/matrix.go）不写 CHANGELOG.md ⇒ 每个 BOM PR 合入即把 oekit/oekit CI
弄红（v0.18.9/v0.18.10 连续两次）。

断言（每条都要能判红）：
  1. bom_changelog_section：由 go.mod 前后实际 require diff 生成——升版箭头、
     新增、移除、计数、标题、日期都正确；组合不变时写「一致」且保持模块数；
  2. insert_bom_changelog：插在顶部版本节之前、preamble 保留、无旧节时追加；
     同版本已存在 ⇒ 原样返回（幂等）；
  3. write_bom_changelog：临时目录真实写文件，首次返回 True 且顶部为新区段，
     第二次返回 False 且内容不变；
  4. 接线契约：release_post.py 的 edit_bom 调 write_bom_changelog 且把
     CHANGELOG.md 纳入提交文件清单（源码契约）。

**无副作用、不联网**：纯函数 + tempfile；不建 git 仓不打 API。

用法：python3 scripts/release_post_bom_changelog_selftest.py
"""
from __future__ import annotations

import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(HERE))

import release_post  # noqa: E402

FAILURES: list[str] = []


def check(cond: bool, msg: str) -> None:
    if not cond:
        FAILURES.append(msg)


OLD_GOMOD = """module github.com/oekit/oekit

go 1.26.0

require (
\tgithub.com/oekit/bootstrap v0.9.4
\tgithub.com/oekit/pkg v0.93.1
\tgithub.com/oekit/oldmod v0.1.0
\tgithub.com/oekit/stable v0.5.0
)
"""

NEW_GOMOD = """module github.com/oekit/oekit

go 1.26.0

require (
\tgithub.com/oekit/bootstrap v0.9.5
\tgithub.com/oekit/pkg v0.93.2
\tgithub.com/oekit/newmod v0.2.0
\tgithub.com/oekit/stable v0.5.0
)
"""

PRE_TEXT = "# Changelog — oekit/oekit\n\nBOM 仓说明。\n\n## [v0.18.10] — 2026-12-27\n\n- chore(bom): 快照 v0.18.10。\n"


def case_section() -> None:
    sec = release_post.bom_changelog_section("v0.18.11", "v0.18.10",
                                              OLD_GOMOD, NEW_GOMOD, today="2026-12-28")
    check(sec.startswith("## [v0.18.11] — 2026-12-28"), f"版本节标题/日期不对: {sec[:60]!r}")
    check("4 个模块版本入账" in sec, f"应计 4 条变更（2 升版+1 新增+1 移除）: {sec!r}")
    check("bootstrap **v0.9.4 → v0.9.5**" in sec, "缺 bootstrap 升版条")
    check("pkg **v0.93.1 → v0.93.2**" in sec, "缺 pkg 升版条")
    check("newmod **v0.2.0**（新增）" in sec, "缺新增标注")
    check("oldmod（移除，原 **v0.1.0**）" in sec, "缺移除标注")
    check("stable" not in sec, "未变化模块不应出现在变更清单")
    check("（4 模块）" in sec, f"模块总数应为新 go.mod 的 4: {sec!r}")
    check("gen_matrix_go 重新生成 go.mod + matrix.go" in sec, "缺生成器说明")

    same = release_post.bom_changelog_section("v0.18.11", "v0.18.10",
                                               OLD_GOMOD, OLD_GOMOD, today="2026-12-28")
    check("一致" in same and "上一版 v0.18.10" in same,
          f"组合不变时应写「与上一版 v0.18.10 一致」: {same!r}")
    check("→" not in same and "入账" not in same, "组合不变时不应有变更箭头/入账")
    check("（4 模块）" in same, f"组合不变时应保留模块数: {same!r}")

    empty = release_post.bom_changelog_section("v0.1.1", None, "", "", today="2026-12-28")
    check("一致" in empty and "（0 模块）" in empty, f"空 go.mod 应落零模块一致: {empty!r}")


def case_insert() -> None:
    sec = "## [v0.18.11] — 2026-12-28\n\n- chore(bom): 快照 v0.18.11。"
    out = release_post.insert_bom_changelog(PRE_TEXT, "v0.18.11", sec)
    check(out.index("## [v0.18.11]") < out.index("## [v0.18.10]"),
          "新区段必须插在顶部旧区段之前")
    check(out.startswith("# Changelog — oekit/oekit\n\nBOM 仓说明。"), "preamble 被改坏了")
    check("- chore(bom): 快照 v0.18.10。" in out, "旧区段内容丢失")
    check(release_post.insert_bom_changelog(out, "v0.18.11", sec) == out,
          "同版本重复插入必须幂等")

    bare = "# Changelog\n\n只有 preamble 没有版本节\n"
    out2 = release_post.insert_bom_changelog(bare, "v0.18.11", sec)
    check("## [v0.18.11]" in out2 and out2.startswith("# Changelog"),
          "无旧版本节时应追加到末尾且保留 preamble")


def case_write() -> None:
    with tempfile.TemporaryDirectory() as td:
        d = Path(td)
        (d / "CHANGELOG.md").write_text(PRE_TEXT, encoding="utf-8")
        ok1 = release_post.write_bom_changelog(d, "v0.18.11", "v0.18.10",
                                               OLD_GOMOD, NEW_GOMOD, today="2026-12-28")
        text1 = (d / "CHANGELOG.md").read_text(encoding="utf-8")
        check(ok1 is True, "首次写入应返回 True")
        check(text1.index("## [v0.18.11]") < text1.index("## [v0.18.10]"),
              "写入后顶部不是新区段")
        ok2 = release_post.write_bom_changelog(d, "v0.18.11", "v0.18.10",
                                               OLD_GOMOD, NEW_GOMOD, today="2026-12-28")
        text2 = (d / "CHANGELOG.md").read_text(encoding="utf-8")
        check(ok2 is False, "同版本二次写入应返回 False（幂等）")
        check(text2 == text1, "同版本二次写入不应改内容")


def case_wiring() -> None:
    src = (ROOT / "scripts" / "release_post.py").read_text(encoding="utf-8")
    check("write_bom_changelog(oekit, bom_next, bom_prev" in src,
          "edit_bom 未调用 write_bom_changelog（#440 未接线）")
    check('("go.mod", "matrix.go", "CHANGELOG.md")' in src,
          "edit_bom 的提交文件清单缺 CHANGELOG.md（#440 未接线）")


def main() -> None:
    case_section()
    case_insert()
    case_write()
    case_wiring()
    if FAILURES:
        print("✗ 自测失败：")
        for f in FAILURES:
            print(f"  - {f}")
        raise SystemExit(1)
    print("✓ release_post BOM CHANGELOG 自测通过：go.mod diff 生成版本节 / "
          "插到顶部幂等 / 真实写文件 / edit_bom 接线")


if __name__ == "__main__":
    main()
