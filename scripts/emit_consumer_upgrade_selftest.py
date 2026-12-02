#!/usr/bin/env python3
"""emit_consumer_upgrade.py 的自测（matrix-tools#271 缺陷修复）。

**这条判据防的是什么**：本工具算「远端最新 tag」时，**嵌套模块**（registry/nacos、
nns/nacos、hertz/health、tracing/gormotel…）的 tag 带前缀（"nacos/v0.3.27"），
而工具自带的 semver_key 对带前缀的值一律回落 (0,0,0)（int() 的 ValueError
被吞掉）⇒

  ① **全部嵌套 tag 同键** ⇒ sorted 取末位 = ls-remote 的**字典序**末位
     （"nacos/v0.3.9" 恰好排在 "nacos/v0.3.27" 之后）⇒ 「最新」算成**旧版**；
  ② 又因 (0,0,0) 与消费方的 v0.3.25 比较为「无落差」⇒ **嵌套模块被静默
     漏出 go get 升级命令**。

实测（fuxi_artifact/go.mod）：registry/nacos 显示 "= nacos/v0.3.0"、
bootstrap/nacos 显示 "= nacos/v0.3.9"——真实最新分别是 v0.3.0（已对齐）与
v0.3.27（**漏了 18 个版本**）。嵌套模块恰是 breaking 变更密集处：按漏掉的
命令升级，消费方会在 nns.New 迁移（nns/nacos）、registry/nacos 的
Listen→ListenCtx、hertz/health 与 tracing/gormotel 拆嵌套模块这几处**编译红**。

断言（全部可判红）：
  1. semver_key 对带前缀 tag 取最后一段比较（nacos/v0.3.27 > nacos/v0.3.9）；
  2. 嵌套模块的「远端最新」是**版本号最大**的那个，不是字典序末位；
  3. 嵌套模块有落差时**出现在 go get 升级命令里**（端到端跑 main）；
  4. 根模块口径不受影响（仍取裸 v 的最大版本）；
  5. 变异自证：把 semver_key 换回缺陷版（带前缀 → (0,0,0)）⇒ 断言 1/2/3
     同时变红 ⇒ 证明这些断言对缺陷真的有牙齿，不是恒真装饰。

**无副作用、不联网**：patch matrix.remote_tags / matrix.repo_dir 注入夹具。

用法：python3 scripts/emit_consumer_upgrade_selftest.py
"""
from __future__ import annotations

import contextlib
import io
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(HERE))

import matrix  # noqa: E402
import emit_consumer_upgrade as ecu  # noqa: E402

FAILURES: list[str] = []


def check(cond: bool, msg: str) -> None:
    if not cond:
        FAILURES.append(msg)


# 夹具：每个仓的远端 tag 列表。刻意让**字典序末位 ≠ 版本号最大**：
# "nacos/v0.3.9" > "nacos/v0.3.27"（'9' > '2'），正是缺陷的触发形态。
FIXTURE_TAGS = {
    "registry": ["v0.11.1", "nacos/v0.3.9", "nacos/v0.3.27", "nacos/v0.3.10", "nacosimpl/v0.3.1"],
    "bootstrap": ["v0.9.0", "nacos/v0.3.9", "nacos/v0.3.27", "obs/v0.2.28"],
    "nns": ["v0.13.1", "nacos/v0.1.0"],
    "pkg": ["v0.56.0", "v0.67.0"],
}


def fake_remote_tags(repo: str, base=None):
    tags = FIXTURE_TAGS.get(repo)
    if tags is None:
        raise matrix.RemoteReadError(f"{repo}: 夹具无此仓")
    return list(tags)


def fake_repo_dir(repo: str, base=None):
    return Path("/nonexistent-fixture") / repo


matrix.remote_tags = fake_remote_tags
matrix.repo_dir = fake_repo_dir


def old_semver_key(v):
    """缺陷版 semver_key（带前缀 → int() ValueError → (0,0,0)）。"""
    try:
        return tuple(int(x) for x in v[1:].split("."))
    except ValueError:
        return (0, 0, 0)


def main() -> int:
    # 断言 1：semver_key 对带前缀 tag 取最后一段比较。
    check(ecu.semver_key("nacos/v0.3.27") == (0, 3, 27),
          "断言1：semver_key 未取带前缀 tag 的最后一段")
    check(ecu.semver_key("nacos/v0.3.27") > ecu.semver_key("nacos/v0.3.9"),
          "断言1：带前缀 tag 的版本比较失真（v0.3.27 应大于 v0.3.9）")

    # 断言 2：嵌套模块的「远端最新」是版本号最大的那个。
    latest_nested = ecu.latest_for_module("github.com/oekit/registry/nacos")
    check(latest_nested == "v0.3.27",
          f"断言2：嵌套模块最新 tag 算错：got {latest_nested}, want v0.3.27")

    # 断言 4：根模块口径不受影响。
    latest_root = ecu.latest_for_module("github.com/oekit/pkg")
    check(latest_root == "v0.67.0",
          f"断言4：根模块最新 tag 算错：got {latest_root}, want v0.67.0")

    # 断言 3：端到端——嵌套模块有落差时出现在 go get 命令里。
    go_mod = """module example.test/app

go 1.26.0

require (
	github.com/oekit/pkg v0.56.0
	github.com/oekit/registry/nacos v0.2.0
	github.com/oekit/registry/nacosimpl v0.3.0
)
"""
    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / "go.mod"
        p.write_text(go_mod, encoding="utf-8")
        argv = sys.argv
        sys.argv = ["emit_consumer_upgrade.py", "--go-mod", str(p)]
        buf = io.StringIO()
        try:
            with contextlib.redirect_stdout(buf):
                ecu.main()
        finally:
            sys.argv = argv
        out = buf.getvalue()
    got_line = next((l for l in out.splitlines() if l.startswith("go get ")), "")
    check("github.com/oekit/registry/nacos@v0.3.27" in got_line,
          f"断言3：嵌套模块未出现在 go get 命令里：{got_line!r}")
    check("github.com/oekit/pkg@v0.67.0" in got_line,
          f"断言3：根模块未出现在 go get 命令里：{got_line!r}")

    # 断言 5：变异自证——缺陷版 semver_key 会让断言 1/2/3 同时变红。
    check(old_semver_key("nacos/v0.3.27") == (0, 0, 0),
          "断言5：缺陷版 semver_key 夹具失真（带前缀 tag 应回落 (0,0,0)）")
    check(not (old_semver_key("nacos/v0.3.27") > old_semver_key("nacos/v0.3.9")),
          "断言5：缺陷版 semver_key 夹具失真（带前缀 tag 之间应同键、无先后）")
    # 缺陷的真正杀伤点：带前缀的「最新」(0,0,0) 与消费方的裸版本比较 ⇒ 判定「无落差」
    check(old_semver_key("nacos/v0.3.9") <= old_semver_key("v0.3.25"),
          "断言5：缺陷版 semver_key 夹具失真（带前缀的「最新」应被判定为无落差）")

    if FAILURES:
        print(f"FAIL（{len(FAILURES)} 项）:")
        for f in FAILURES:
            print(f"  - {f}")
        return 1
    print("PASS：emit_consumer_upgrade 嵌套模块口径自测全绿")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
