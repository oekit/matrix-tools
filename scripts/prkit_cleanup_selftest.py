#!/usr/bin/env python3
"""prkit 落地失败收尾自测（matrix-tools#379）。

**防的是什么**：land_pr 的 edit() 失败时必须把仓库**归位**——回 main、
工作树干净、分支删掉、异常原样抛出。

2026-12-02 实测（hertz 地板对齐）：edit() 内部的失败收尾用 SystemExit 退出，
而 land_pr 的清理只 catch Exception ⇒ SystemExit 漏掉 ⇒ 仓库被留在
docs/align-floors 分支上、7 个 go.mod 处于「已改未提交」态 ⇒ 下一轮
land_pr 的「工作树不干净 ⇒ 拒绝落 PR」把整个波次卡死。

判据（edit 抛 SystemExit 时）：
  1. SystemExit 原样抛出（不吞异常）；
  2. 仓库归位 main；
  3. 工作树干净——**含未跟踪文件**（reset --hard 不删未跟踪）；
  4. 分支被删（不留孤儿分支）。
"""
from __future__ import annotations

import os
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import prkit  # noqa: E402

FAILURES: list[str] = []


def check(cond: bool, msg: str) -> None:
    if not cond:
        FAILURES.append(msg)


def git(args, cwd):
    return subprocess.run(["git"] + args, cwd=str(cwd), capture_output=True, text=True)


def make_repo(root: Path) -> Path:
    origin = root / "origin.git"
    work = root / "work"
    work.mkdir(parents=True, exist_ok=True)
    git(["init", "--bare", "-b", "main", str(origin)], root)
    git(["init", "-b", "main", str(work)], root)
    git(["config", "user.email", "selftest@example.com"], work)
    git(["config", "user.name", "selftest"], work)
    (work / "README.md").write_text("init\n", encoding="utf-8")
    git(["add", "."], work)
    git(["commit", "-m", "init"], work)
    git(["remote", "add", "origin", str(origin)], work)
    git(["push", "-u", "origin", "main"], work)
    return work


def case_systemexit_cleanup() -> None:
    with tempfile.TemporaryDirectory() as td:
        work = make_repo(Path(td))

        def boom():
            # 半截产物：已跟踪文件的改动 + 新建的未跟踪文件
            (work / "README.md").write_text("半改\n", encoding="utf-8")
            (work / "half.txt").write_text("半截产物\n", encoding="utf-8")
            raise SystemExit(3)

        raised: BaseException | None = None
        try:
            prkit.land_pr(work, "oekit/selftest", "docs/x", "msg", "title", "body",
                          edit=boom, auto_merge=False)
        except BaseException as e:  # noqa: BLE001
            raised = e
        check(isinstance(raised, SystemExit), f"SystemExit 必须原样抛出，实际 {raised!r}")
        br = git(["rev-parse", "--abbrev-ref", "HEAD"], work).stdout.strip()
        check(br == "main", f"仓库必须归位 main，实际 {br!r}")
        st = git(["status", "--porcelain"], work).stdout.strip()
        check(st == "", f"工作树必须干净（含未跟踪文件），实际 {st!r}")
        brs = git(["branch", "--list", "docs/x"], work).stdout.strip()
        check(brs == "", f"分支必须被删，实际 {brs!r}")


FAKE_GH = """#!/bin/bash
# 假 gh：复刻「该 head 分支已有 open PR」时 gh pr create 的行为。
case "$1 $2" in
  "pr create")
    echo 'a pull request for branch "docs/x" into branch "main" already exists' >&2
    exit 1 ;;
  "pr list")
    echo "443|https://github.com/oekit/selftest/pull/443" ;;
  "pr view")
    echo "CLEAN" ;;
  "pr merge")
    echo "auto-merge scheduled" ;;
  *) exit 0 ;;
esac
"""


def case_reuse_existing_pr() -> None:
    """同名分支已有 open PR ⇒ land_pr 必须续用它（并照样排程 auto-merge）。

    2026-12-02 实测：hertz 地板对齐在主干重构后重跑，gh pr create 报「already
    exists」⇒ 旧实现直接 SystemExit ⇒ 波次断在半路（失败收尾把本地分支删了、
    auto-merge 也没排程）。
    """
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        bindir = root / "bin"
        bindir.mkdir()
        gh = bindir / "gh"
        gh.write_text(FAKE_GH, encoding="utf-8")
        gh.chmod(0o755)
        old_path = os.environ.get("PATH", "")
        os.environ["PATH"] = str(bindir) + os.pathsep + old_path
        try:
            work = make_repo(root)

            def edit():
                (work / "new.md").write_text("x\n", encoding="utf-8")
                return ["new.md"]

            url = prkit.land_pr(work, "oekit/selftest", "docs/x", "msg", "title",
                                "body", edit=edit, auto_merge=True)
        finally:
            os.environ["PATH"] = old_path
        check(url.startswith("https://github.com/oekit/selftest/pull/443"),
              f"必须续用既有 PR，实际 {url!r}")
        check("auto-merge" in url,
              f"续用时必须照样排程 auto-merge，实际 {url!r}")


def main() -> None:
    case_systemexit_cleanup()
    case_reuse_existing_pr()
    if FAILURES:
        print("✗ 自测失败：")
        for f in FAILURES:
            print(f"  - {f}")
        raise SystemExit(1)
    print("✓ prkit 收尾自测通过：edit 失败（SystemExit）后仓库归位 main、"
          "工作树干净、分支已删、异常原样抛出；同名分支已有 open PR 时续用并排程 auto-merge")


if __name__ == "__main__":
    main()