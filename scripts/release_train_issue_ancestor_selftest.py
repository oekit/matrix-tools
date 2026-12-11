#!/usr/bin/env python3
"""检查面 I（matrix-tools#318）自测：--issue 的修复必须是待打 tag 的祖先。

**为什么要有这个自测**：timertask#217 实锤的**声称劈叉**——prewrite CHANGELOG
（声称含 #197）→ 同分钟 tag v0.5.3 → 修复 PR 16 分钟后才合入 main ⇒
消费者按 CHANGELOG 定位 `go get @v0.5.3` 拿不到声称的修复；回执
「已在 v0.5.3 修复并发布」不实。检查面 I 在打 tag 前拦这个形态，
本自测断言拦得住。

**口径**（与实现一致，每条独立）：
  ① 同仓引用 PR 仍 OPEN ⇒ 红（先合再 tag）
  ② 同仓 MERGED 且是 HEAD 祖先 ⇒ 放行
  ③ 同仓 MERGED 但**不是**祖先 ⇒ 红（声称劈叉——tag 里没有）
  ④ 定位不到引用 PR ⇒ ⚠ 放行（纯手改/直推，判不了 ≠ 红）
  ⑤ 跨仓 OPEN ⇒ 仅提示（本仓无祖先关系可判）
  ⑥ 跨仓 MERGED ⇒ 放行（合了即认）
  ⑦ 引用 PR 全 CLOSED 未合 ⇒ ⚠ 放行（改道直推可能）
  ⑧ timeline/PR 状态读不到 ⇒ 红（fail closed——读不到 ≠ 没有）
  ⑨ **调用点**：main() 真的调了 check_issue_fix_ancestor（ast 断言，
     不依赖文本排版——「函数对、调用点错」是纯函数自测的天然盲区）
  ⑩ timeline 请求是 GET 形态（per_page=100 走 URL、不走 -F）——否则检查面 I
     整个空跑假绿（2026-12-06 实测）
  ⑪ **跨仓引用（引用方 PR 落在被发版仓内）**：PR 状态必须按 **PR 自己的仓**
     查（用引用方 issue 的仓 ⇒ 跨仓 PR 恒查不到 ⇒ fail closed ⇒ 发版链误杀；
     2026-12-12 实测：pkg v0.79.0 被 concurrency#470 时间线上的 pkg PR #757
     卡死）

**变异自证**（--mutate，构造退化 ⇒ 对应用例必须转红）：
  M1 OPEN 不拦（删 ① 的 append）⇒ 用例①转红
  M2 祖先判定恒真（删 ③ 的非零分支）⇒ 用例③转红
  M3 取数形态退回 -F（POST）⇒ 形态断言⑩转红
  M4 查 PR 状态用错仓（退回引用方 issue 的仓）⇒ 用例⑪转红

**无副作用、不联网**：gh/git 全部 monkeypatch stub。

用法：python3 scripts/release_train_issue_ancestor_selftest.py [--mutate]
"""
from __future__ import annotations

import ast
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import release_train  # noqa: E402


class _Stub:
    """可编程的 sh/issue_fix_prs/pr_merge_state 三件套。"""

    def __init__(self, prs=None, states=None, ancestor_rc=0):
        self.prs = prs or {}
        self.states = states or {}
        self.ancestor_rc = ancestor_rc
        self.git_calls: list[list[str]] = []
        # 记录 PR 状态查询用的**仓**——跨仓引用必须按 PR 自己的仓查（⑪）。
        self.state_calls: list[tuple[str, int]] = []

    def sh(self, args, cwd=None, check=True, **kw):
        class R:
            def __init__(self, rc, out=""):
                self.returncode = rc
                self.stdout = out
        if args[:2] == ["git", "rev-parse"]:
            return R(0, "deadbeef\n")
        if args[:2] == ["git", "merge-base"]:
            self.git_calls.append(args)
            return R(self.ancestor_rc)
        raise AssertionError(f"未预期的 sh 调用: {args}")

    def fix_prs(self, repo, num):
        return self.prs.get(f"{repo}#{num}", [])

    def merge_state(self, repo, num):
        self.state_calls.append((repo, num))
        return self.states[num]


def _run(repo="timertask", prs=None, states=None, ancestor_rc=0, issues=("timertask#197",)):
    stub = _Stub(prs, states, ancestor_rc)
    old = (release_train.issue_fix_prs, release_train.pr_merge_state, release_train.sh)
    release_train.issue_fix_prs = stub.fix_prs
    release_train.pr_merge_state = stub.merge_state
    release_train.sh = stub.sh
    failures: list[str] = []
    try:
        release_train.check_issue_fix_ancestor(
            repo, Path("/tmp"), list(issues), failures)
    finally:
        release_train.issue_fix_prs, release_train.pr_merge_state, release_train.sh = old
    return failures, stub


def assertions() -> list[str]:
    bad: list[str] = []
    f, _ = _run(prs={"timertask#197": [209]},
                states={209: {"state": "OPEN", "mergeCommit": {}}})
    if not any("仍 OPEN" in x for x in f):
        bad.append("① 同仓 OPEN PR 应拦（先合再 tag）")
    f, s = _run(prs={"timertask#197": [209]},
                states={209: {"state": "MERGED",
                              "mergeCommit": {"oid": "abc123def456"}}},
                ancestor_rc=0)
    if f:
        bad.append(f"② MERGED+祖先应放行，却红了：{f}")
    if not any(a[3] == "abc123def456" for a in s.git_calls):
        bad.append("② 应对 mergeCommit 跑 merge-base --is-ancestor")
    f, _ = _run(prs={"timertask#197": [209]},
                states={209: {"state": "MERGED",
                              "mergeCommit": {"oid": "abc123def456"}}},
                ancestor_rc=1)
    if not any("不是待打 tag 的祖先" in x for x in f):
        bad.append("③ MERGED 但非祖先应拦（声称劈叉）")
    f, _ = _run(prs={})
    if f:
        bad.append(f"④ 定位不到 PR 应放行（判不了 ≠ 红）：{f}")
    f, _ = _run(repo="core", issues=("timertask#197",),
                prs={"timertask#197": [209]},
                states={209: {"state": "OPEN", "mergeCommit": {}}})
    if f:
        bad.append(f"⑤ 跨仓 OPEN 应仅提示不红：{f}")
    f, _ = _run(repo="core", issues=("timertask#197",),
                prs={"timertask#197": [209]},
                states={209: {"state": "MERGED",
                              "mergeCommit": {"oid": "abc"}}})
    if f:
        bad.append(f"⑥ 跨仓 MERGED 应放行：{f}")
    f, _ = _run(prs={"timertask#197": [209]},
                states={209: {"state": "CLOSED", "mergeCommit": {}}})
    if f:
        bad.append(f"⑦ 全 CLOSED 未合应放行（改道直推可能）：{f}")
    bad += _cross_repo_case_assertions()
    return bad


def _cross_repo_case_assertions(run=None) -> list[str]:
    """⑪ 跨仓引用（引用方 PR 落在**被发版仓**内）的断言。

    2026-12-12 实测形态：oekit/pkg 的 PR 正文写 `Refs: oekit/concurrency#470`
    ⇒ concurrency#470 的 timeline 上出现 pkg 的 PR 号 ⇒ 实现若拿**引用方 issue
    的仓**去查该 PR 的状态 ⇒ `gh pr view <N> --repo concurrency` 必然读不到
    ⇒ fail closed ⇒ **发版链在最后一步被误杀**（pkg v0.79.0 实测卡死）。

    断言两条：
      - 该 PR 已合 ⇒ 放行（它就在被发版仓的历史里，祖先关系可判且成立）；
      - 查状态的**仓**必须是 **PR 自己的仓**（不是引用方 issue 的仓）。
    """
    bad: list[str] = []
    if run is None:
        def run():
            return _run(repo="pkg", issues=("concurrency#470",),
                        prs={"concurrency#470": [(757, "pkg")]},
                        states={757: {"state": "MERGED",
                                      "mergeCommit": {"oid": "pkg757sha0000"}}})
    failures, stub = run()
    if failures:
        bad.append(f"⑪ 跨仓引用（PR 落在被发版仓内）应放行，却红了：{failures}")
    if not any(call == ("pkg", 757) for call in stub.state_calls):
        bad.append("⑪ 引用 PR 的状态必须在 **PR 自己的仓**查（用引用方 issue 的仓 ⇒ "
                   "跨仓 PR 恒查不到 ⇒ fail closed ⇒ 发版链误杀）")
    return bad


def fail_closed_assertions() -> list[str]:
    """⑧ 读不到 ⇒ 红（fail closed）。"""
    bad: list[str] = []
    import ghsafe

    def boom(repo, num):
        raise ghsafe.GhReadError("gh api timeline 正文为空")

    old = (release_train.issue_fix_prs, release_train.sh)
    stub = _Stub()
    release_train.issue_fix_prs = boom
    release_train.sh = stub.sh          # 实现先跑 rev-parse——sh 也得 stub
    try:
        failures: list[str] = []
        release_train.check_issue_fix_ancestor(
            "timertask", Path("/tmp"), ["timertask#197"], failures)
        if not failures:
            bad.append("⑧ timeline 读不到应 fail closed")
    finally:
        release_train.issue_fix_prs, release_train.sh = old
    return bad


def call_site_assertions() -> list[str]:
    """⑨ main() 必须真的调 check_issue_fix_ancestor（ast 断言）。"""
    bad: list[str] = []
    tree = ast.parse(Path(release_train.__file__).read_text(encoding="utf-8"))
    called = any(
        isinstance(n, ast.Call) and isinstance(n.func, ast.Name)
        and n.func.id == "check_issue_fix_ancestor"
        for n in ast.walk(tree))
    if not called:
        bad.append("⑨ main() 未调用 check_issue_fix_ancestor——检查面 I 没接线")
    return bad


def _api_shape_check(issue_fix_prs_fn) -> list[str]:
    """**运行时**捕获 `issue_fix_prs` 传给 gh 的实参，判定取数形态。

    为什么用运行时捕获而不是读源码：变异自证 M3 会在**变异后的模块命名空间**里
    跑这条断言——读磁盘原文件会永远读到未变异的版本 ⇒ 变异自证假绿
    （2026-12-06 实测踩到：源码片段版 M3 转不了红）。
    ⇒ 断言对象必须是**被调用的那个函数对象**。

    判定两条：
      - 实参里必须带 `per_page=100`（分页不能丢）；
      - 实参里**不得**出现 `-F` / `--field`（gh 见到就转 POST ⇒ 端点 404）。
    """
    import ghsafe
    captured: dict = {}
    orig = ghsafe.gh_json

    def fake(args, **kw):
        captured["args"] = list(args)
        return []

    ghsafe.gh_json = fake
    try:
        issue_fix_prs_fn("matrix-tools", "397")
    except Exception:  # noqa: BLE001 —— 取数失败不影响形态判定
        pass
    finally:
        ghsafe.gh_json = orig
    args = captured.get("args")
    if not args:
        return ["⑩ issue_fix_prs 没有调用 gh_json——取数路径已变，请回写自测"]
    frag = " ".join(str(a) for a in args)
    bad: list[str] = []
    if "per_page=100" not in frag:
        bad.append("⑩ timeline 请求未带 per_page=100（分页参数丢失）")
    if "-F" in args or "--field" in args:
        bad.append("⑩ timeline 请求用了 -F/--field（gh 会转 POST）"
                   "——GitHub timeline 端点只收 GET ⇒ 恒 404 ⇒ 恒空清单 ⇒ 检查面 I 空跑假绿")
    return bad


def api_shape_assertions() -> list[str]:
    """⑩ **timeline 请求必须是 GET 形态**（2026-12-06 实锤的空跑假绿）。

    为什么这条断言不能省：上面 ①–⑨ 全部把 `issue_fix_prs` 换成了 stub ⇒
    它们验证的是**判定逻辑**，不是**取数形态**。而 2026-12-06 实测发现：
    `gh api ... -F per_page=100` 会被 gh **转成 POST** ⇒ GitHub timeline 端点
    恒 404 ⇒ 取数恒空 ⇒ 判定逻辑永远走「定位不到引用它的 PR ⇒ 跳过」分支
    ⇒ **检查面 I 整个在空跑，且所有自测照样全绿**（假绿中的假绿）。

    变异自证（M3）：把 URL 改回 `-F` 形态 ⇒ 本条必须转红。
    """
    return _api_shape_check(release_train.issue_fix_prs)


def mutate() -> bool:
    """变异自证：把「OPEN 拦截」或「非祖先拦截」删掉 ⇒ 对应用例必须转红。"""
    src = Path(release_train.__file__).read_text(encoding="utf-8")
    mutations = [
        ("M1 OPEN 不拦",
         "f\"{ref}: 修复 PR #{pr} 仍 OPEN——先合入再 tag，\"",
         "f\"\""),
        ("M2 非祖先不拦",
         "f\"{ref}: 修复 PR #{pr}（{sha[:8]}）已合但**不是待打 tag 的祖先**——\"",
         "f\"\""),
        # M3（2026-12-06）：取数形态退化回 -F ⇒ 恒 POST ⇒ 恒 404 ⇒ 恒空清单
        #   ⇒ 检查面 I 空跑假绿。形态断言 ⑩ 必须转红。
        ("M3 取数退回 -F（POST 形态）",
         "f\"repos/{ORG}/{repo}/issues/{num}/timeline?per_page=100\"",
         "f\"repos/{ORG}/{repo}/issues/{num}/timeline\", \n                                 \"-F\", \"per_page=100\""),
        # M4（2026-12-12）：查 PR 状态的仓退回「引用方 issue 的仓」⇒ 跨仓 PR
        #   恒查不到 ⇒ fail closed ⇒ 发版链误杀。用例 ⑪ 必须转红。
        ("M4 查 PR 状态用错仓（退回引用方 issue 的仓）",
         "pr, pr_repo = item if isinstance(item, tuple) else (item, r)",
         "pr, pr_repo = item if isinstance(item, tuple) else (item, r)\n            pr_repo = r"),
    ]
    ok = True
    for name, old, new in mutations:
        if old not in src:
            print(f"  [mutate] {name}: 锚文本找不到——实现已变，请回写自测")
            ok = False
            continue
        patched = src.replace(old, new)
        ns: dict = {"__file__": str(Path(release_train.__file__))}
        exec(compile(patched, "release_train_mutated", "exec"), ns)
        case = ("timertask#197", [209])
        if "M1" in name:
            bad = _run_mut(ns, case, {"state": "OPEN", "mergeCommit": {}})
            if not bad:
                print(f"  [mutate] {name}: 用例①仍绿 ⇒ 自测抓不到退化")
                ok = False
        elif "M3" in name:
            # 形态退化：判定逻辑不变（①–⑨ 照样绿）⇒ 只有形态断言 ⑩ 能抓住
            bad = _api_shape_check(ns["issue_fix_prs"])
            if not bad:
                print(f"  [mutate] {name}: 形态断言⑩仍绿 ⇒ 自测抓不到取数形态退化")
                ok = False
        elif "M4" in name:
            # 查错仓：判定逻辑其余不变 ⇒ 只有跨仓用例 ⑪ 能抓住
            def run_m4():
                stub = _Stub({"concurrency#470": [(757, "pkg")]},
                             {757: {"state": "MERGED",
                                    "mergeCommit": {"oid": "pkg757sha0000"}}}, 0)
                ns["issue_fix_prs"] = stub.fix_prs
                ns["pr_merge_state"] = stub.merge_state
                ns["sh"] = stub.sh
                failures: list[str] = []
                ns["check_issue_fix_ancestor"](
                    "pkg", Path("/tmp"), ["concurrency#470"], failures)
                return failures, stub
            bad = _cross_repo_case_assertions(run_m4)
            if not bad:
                print(f"  [mutate] {name}: 用例⑪仍绿 ⇒ 自测抓不到退化")
                ok = False
        else:
            bad = _run_mut(ns, case, {"state": "MERGED",
                                      "mergeCommit": {"oid": "abc123def456"}}, rc=1)
            if not bad:
                print(f"  [mutate] {name}: 用例③仍绿 ⇒ 自测抓不到退化")
                ok = False
        print(f"  [mutate] {name}: 已验证转红")
    return ok


def _run_mut(ns, case, state, rc=0):
    """在变异后的模块命名空间里跑对应用例，返回失败清单。"""
    stub = _Stub({case[0]: case[1]}, {case[1][0]: state}, rc)
    ns["issue_fix_prs"] = stub.fix_prs
    ns["pr_merge_state"] = stub.merge_state
    ns["sh"] = stub.sh
    failures: list[str] = []
    ns["check_issue_fix_ancestor"]("timertask", Path("/tmp"), [case[0]], failures)
    return failures


def main() -> int:
    bad = (assertions() + fail_closed_assertions() + call_site_assertions()
           + api_shape_assertions())
    if "--mutate" in sys.argv:
        if not mutate():
            bad.append("变异自证失败")
    if bad:
        print("✗ 检查面 I（#318）自测未过：")
        for b in bad:
            print(f"  - {b}")
        return 1
    print("✓ 检查面 I（#318）自测通过：OPEN 拦 / 祖先放行 / 非祖先拦 / "
          "定位不到放行 / 跨仓口径 / 跨仓 PR 按自己的仓查 / fail-closed / "
          "调用点接线 全部符合契约")
    return 0


if __name__ == "__main__":
    sys.exit(main())
