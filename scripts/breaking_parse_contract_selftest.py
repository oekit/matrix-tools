#!/usr/bin/env python3
"""breaking 解析契约自测（oekit/oekit#330/#313 故障注入对照）。

验证 parse_changelog_breaking 的三条契约：
  1. 否定短语守卫（#330）：「签名不变，零 breaking」不进破坏性索引——
     剥除否定短语后关键词信号 B 不再误命中；显式 **BREAKING** 标记（信号 E）
     与 Breaking 段（信号 A）不受否定短语影响。
  2. 截断契约（#313）：条目超过 LINE_CAP 截断并追加 …（下游可判截断）；
     未超限的条目逐字保留。
  3. 真破坏条目（无否定短语）照常收录——守卫不制造漏报。

变异对照：把守卫/截断改成旧行为（直接 BREAK_WORD_RE.search(body) / [:200]
无标记）即至少一条断言红。
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from gen_versions import (  # noqa: E402
    BREAK_NEGATION_RE,
    LINE_CAP,
    parse_changelog_breaking,
)

FAILURES: list[str] = []


def check(cond: bool, msg: str) -> None:
    if not cond:
        FAILURES.append(msg)


def items_of(text: str) -> list[str]:
    return [it["line"] for it in parse_changelog_breaking(text, repo="demo")[0]]


# ---------- 1) 否定短语守卫（#330） ----------
zero_breaking = """# Changelog

## [v0.16.9] — 2026-12-01

- refactor：`PeriodLimit.Close` 防重入收编组件自身 sync.Once（签名不变，零 breaking）。方法文档此前宣称 sync.Once 幂等。
"""
got = items_of(zero_breaking)
check(got == [], f"零 breaking 条目误入索引：{got}")

# 无否定短语的 breaking 关键词条目照常收录（守卫不制造漏报）
real_break = """# Changelog

## [v0.2.0] — 2026-12-01

- **BREAKING**：删除 Batch 旧类型，下游迁移 Pipeline。
"""
got = items_of(real_break)
check(len(got) == 1 and "删除 Batch" in got[0], f"真破坏条目漏收：{got}")

# 同条目既有真标记又有否定短语（局部说明）→ 仍收录
mixed = """# Changelog

## [v0.3.0] — 2026-12-01

- **BREAKING**：`Close()` 改 `Close(ctx) error`（停机可取消；本次零 breaking 的旧别名已删）。
"""
got = items_of(mixed)
check(len(got) == 1, f"真标记+局部否定短语漏收：{got}")

# 显式 Breaking 段（信号 A）里的否定短语不影响收录
section_form = """# Changelog

## [v0.4.0] — 2026-12-01

### Breaking

- `Open` 改 `OpenContext`（旧名零 breaking 期已删除）。
"""
got = items_of(section_form)
check(len(got) == 1, f"显式 Breaking 段漏收：{got}")

# ---------- 2) 截断契约（#313） ----------
long_body = "- **BREAKING**: " + "很长的变更说明" * (LINE_CAP // 4 + 10)
long_changelog = f"# Changelog\n\n## [v0.5.0] — 2026-12-01\n\n{long_body}\n"
got = items_of(long_changelog)
check(len(got) == 1, "超长条目未被收录")
check(len(got[0]) == LINE_CAP + 1 and got[0].endswith("…"),
      f"截断契约失效：len={len(got[0]) if got else None} tail={got[0][-3:] if got else ''}")

short_changelog = "# Changelog\n\n## [v0.6.0] — 2026-12-01\n\n- **BREAKING**：短条目保持逐字原文。\n"
got = items_of(short_changelog)
check(got == ["**BREAKING**：短条目保持逐字原文。"], f"未超限条目被改动：{got}")

# ---------- 3) 否定短语正则本身 ----------
check(BREAK_NEGATION_RE.search("签名不变，零 breaking") is not None, "否定短语漏配")
check(BREAK_NEGATION_RE.search("零breaking") is not None, "无空格否定短语漏配")
check(BREAK_NEGATION_RE.search("非破坏性重构") is not None, "中文否定短语漏配")
check(BREAK_NEGATION_RE.search("**BREAKING** 新增 X") is None, "真标记被否定正则误配")

# ---------- 变异自检：守卫失效时用例 1 必红 ----------
stripped = BREAK_NEGATION_RE.sub("", "签名不变，零 breaking")
check(BREAK_WORD := __import__("gen_versions").BREAK_WORD_RE.search(stripped) is None,
      "守卫剥除后仍命中关键词——守卫无效")

if FAILURES:
    print(f"❌ {len(FAILURES)} 项失败：")
    for f in FAILURES:
        print(f"  - {f}")
    sys.exit(1)
print("✓ breaking 解析契约自测全绿（#330 守卫 / #313 截断契约 / 无漏报）")
