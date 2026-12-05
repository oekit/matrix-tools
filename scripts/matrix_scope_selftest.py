#!/usr/bin/env python3
"""matrix_scope 自测——「哪些仓属于 oekit 矩阵」的归属判定回归（合成夹具，零网络）。

为什么要有这道自测（matrix-tools#396）：这道判据决定**哪些仓进计数、哪些仓判幽灵根**
⇒ 它绿错了（假绿）⇒ 外来 org 的克隆会被算进 root_gomods、把 release_units 算成 68
（本该 47）⇒ 本地审计必红 30 项假漂移；它红错了（假红）⇒ 真幽灵根被放过。
两个方向都必须有夹具钉死，且要证明「归属过滤没有把真幽灵一起放过」。

覆盖面：
  S1  origin=github.com/oekit/* ⇒ 本矩阵域
  S2  origin=github.com/别的org/* ⇒ **外来克隆**，不计入
  S3  origin 读不到（不是 git 仓）⇒ 判不了 ⇒ 不计入（判不了 ≠ 通过，保守方向）
  S4  origin URL 形态多样（https / ssh / git@）⇒ 都解析得出 owner
  S5  scoped_root_dirs：外来 org 目录不进结果
  S6  scoped_name：改名前残留克隆（kitx）归到现名（authx）
  S7  check_ghost_roots：本 org 未登记目录 ⇒ **仍判红**（过滤只放过外来 org）
  S8  check_ghost_roots：外来 org 目录 ⇒ 不红
  S9  count_units：外来 org 的仓不进 root_gomods / release_units
  S10 变异自证：把归属过滤短路（外来 org 也算本矩阵域）⇒ S5/S8 必须从绿转红
  S11 变异自证：把「本 org 未登记 ⇒ 判红」短路 ⇒ S7 必须从红转绿
  S12 canonical_matrix_dirs：参与计数/扫描的权威名单（第三方 tarball 不进、
     无 origin 但 oekit module 行进、改名前克隆按现名去重）

用法：python3 scripts/matrix_scope_selftest.py
"""
from __future__ import annotations

import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))

import matrix_scope as ms  # noqa: E402

FAILURES: list[str] = []


def check(cond: bool, msg: str) -> None:
    if not cond:
        FAILURES.append(msg)
        print(f"  ✗ {msg}")
    else:
        print(f"  ✓ {msg}")


def make_repo(base: Path, name: str, origin: str | None) -> Path:
    """造一个带根 go.mod 的仓目录，按需设 origin。"""
    d = base / name
    d.mkdir(parents=True, exist_ok=True)
    (d / "go.mod").write_text(f"module github.com/oekit/{name}\n\ngo 1.26.0\n",
                               encoding="utf-8")
    subprocess.run(["git", "-C", str(d), "init", "-q"], check=True)
    if origin:
        subprocess.run(["git", "-C", str(d), "remote", "add", "origin", origin],
                       check=True)
    return d


def main() -> int:
    with tempfile.TemporaryDirectory() as td:
        base = Path(td)

        # S1/S2/S3/S4：归属判定
        oek = make_repo(base, "oekitrepo", "https://github.com/oekit/oekitrepo.git")
        other = make_repo(base, "otherrepo", "https://github.com/otherorg/otherrepo.git")
        nogo = make_repo(base, "norepo", None)

        check(ms.is_matrix_scoped(oek), "S1 oekit origin 属本矩阵域")
        check(not ms.is_matrix_scoped(other), "S2 外来 org origin 不属本矩阵域")
        check(not ms.is_matrix_scoped(nogo), "S3 读不到 origin 不计入（判不了 ≠ 通过）")

        check(ms.parse_origin("https://github.com/oekit/pkg.git") == ("oekit", "pkg"),
              "S4a https 形态解析")
        check(ms.parse_origin("git@github.com:oekit/pkg.git") == ("oekit", "pkg"),
              "S4b git@ 形态解析")
        check(ms.parse_origin("ssh://git@github.com/oekit/pkg.git") == ("oekit", "pkg"),
              "S4c ssh 形态解析")
        check(ms.parse_origin("") is None, "S4d 空 origin 解析不出来")
        check(ms.parse_origin("git.enjoye.top/enjoydream/bianque") is None,
              "S4e 非 github origin 解析不出来")

        # S5：scoped_root_dirs 过滤外来 org
        scoped = [p.name for p in ms.scoped_root_dirs(base)]
        check(scoped == ["oekitrepo"], f"S5 scoped_root_dirs 只留本矩阵域（实得 {scoped}）")

        # S6：改名前残留克隆归现名
        check(ms.scoped_name(base / "kitx") == "authx", "S6 改名前克隆归现名（kitx→authx）")
        check(ms.scoped_name(base / "pkg") == "pkg", "S6b 普通仓名不变")

        # S7/S8：幽灵根判据（真幽灵仍红 / 外来 org 不红）
        from verify_site_copy import check_ghost_roots  # noqa: E402
        from gen_tables import count_units  # noqa: E402

        counts = count_units(str(base))
        ghosts = check_ghost_roots(base, counts)
        check(any("oekitrepo" in g for g in ghosts),
              f"S7 本 org 未登记目录仍判红（实得 {ghosts}）")
        check(not any("otherrepo" in g for g in ghosts),
              f"S8 外来 org 目录不判红（实得 {ghosts}）")

        # S9：外来 org 的仓不进 root_gomods / release_units
        check(counts.get("root_gomods") == 1,
              f"S9 外来 org 不计入 root_gomods（实得 {counts.get('root_gomods')}）")
        # release_units = matrix_modules + nested + bom_units。
        # 夹具里：oekitrepo（本 org，未登记 ⇒ 计作 1 个伞仓单元）+
        #          otherrepo（外来 org）+ norepo（无 origin）
        # ⇒ bom_units = 1（**只有** oekitrepo 进来；外来/无 origin 都不进）。
        # 关键断言：外来 org 的仓**不抬** release_units —— 若归属过滤失效，
        # otherrepo 也会被算成伞仓 ⇒ release_units 多 1 ⇒ 本断言转红。
        import matrix as _mx  # noqa: E402
        check(counts.get("release_units") == len(_mx.MODULES) + 1,
              f"S9b release_units 不被外来 org 抬高（实得 {counts.get('release_units')}，"
              f"期望 {len(_mx.MODULES) + 1}：23 矩阵模块 + 1 个本 org 未登记仓）")

        # S10：变异自证——短路归属过滤（外来 org 也算本矩阵域）
        orig_scoped = ms.is_matrix_scoped
        ms.is_matrix_scoped = lambda repo_dir, org=ms.MATRIX_ORG: True
        try:
            scoped_m = [p.name for p in ms.scoped_root_dirs(base)]
            check(scoped_m == ["norepo", "oekitrepo", "otherrepo"],
                  f"S10 变异后外来 org 混进矩阵域（实得 {scoped_m}）")
            counts_m = count_units(str(base))
            check(counts_m.get("root_gomods") == 3,
                  "S10b 变异后 root_gomods 被抬高（变异生效）")
        finally:
            ms.is_matrix_scoped = orig_scoped
        counts_n = count_units(str(base))
        check(counts_n.get("root_gomods") == 1,
              "S10c 变异撤销后 root_gomods 复原（判据有牙齿）")

        # S11：变异自证——短路「本 org 未登记 ⇒ 判红」
        # ⚠️ 被测对象是**模块内的引用**（verify_site_copy.check_ghost_roots 内部
        # 调 matrix_scope.scoped_root_dirs）⇒ 变异必须打在真对象上，
        # 否则「变异生效」是假象（踩过的坑：变异打在被测对象的副本上）。
        import matrix_scope as _ms2  # noqa: E402
        orig_scoped_dirs = _ms2.scoped_root_dirs

        def scoped_shortcut(base_dir, org=_ms2.MATRIX_ORG, include_foreign=False):
            # 变异：把「归属过滤」彻底短路（谁都算矩阵域）⇒ 外来 org 也进判定面
            return orig_scoped_dirs(base_dir, org, include_foreign=True)

        _ms2.scoped_root_dirs = scoped_shortcut
        try:
            g_mut = check_ghost_roots(base, counts)
            check(any("otherrepo" in g for g in g_mut),
                  f"S11 变异后外来 org 混进幽灵根判定（变异生效，实得 {g_mut}）")
        finally:
            _ms2.scoped_root_dirs = orig_scoped_dirs
        g_back = check_ghost_roots(base, counts)
        check(any("oekitrepo" in g for g in g_back)
              and not any("otherrepo" in g for g in g_back),
              f"S11b 变异撤销后真幽灵仍红、外来 org 仍不红（判据有牙齿，实得 {g_back}）")

        # S12: canonical_matrix_dirs —— 「应当参与计数/扫描的仓」的权威列表
        #   与 scoped_root_dirs 的区别：后者含改名前残留克隆与未登记真幽灵
        #   （幽灵根判定必须看见它们）；本列表是「参与计数/扫描」的名单。
        #   ⚠️ 无 origin 的目录按 go.mod 的 module 行判归属（matrix-tools#396
        #   提案 2 明确点出的缺口：第三方 tarball 不能按 origin 判）。
        third = base / "thirdparty"
        third.mkdir(parents=True, exist_ok=True)
        (third / "go.mod").write_text("module git.enjoye.top/enjoydream/third\n\ngo 1.26.0\n",
                                      encoding="utf-8")
        # 无 origin + oekit module 行 ⇒ 属本矩阵域（判据自洽）
        ekn = base / "ekitnorepo"
        ekn.mkdir(parents=True, exist_ok=True)
        (ekn / "go.mod").write_text("module github.com/oekit/ekitnorepo\n\ngo 1.26.0\n",
                                   encoding="utf-8")
        canon = [p.name for p in ms.canonical_matrix_dirs(base)]
        check("thirdparty" not in canon,
              f"S12 第三方 tarball（无 origin + 非 oekit module）不进名单（实得 {canon}）")
        check("ekitnorepo" in canon,
              f"S12b 无 origin 但 oekit module 行 ⇒ 进名单（实得 {canon}）")
        # ⚠️ norepo 的 go.mod 是 github.com/oekit/norepo ⇒ 无 origin 但 module 行
        #   属本 org ⇒ 按新口径**进**名单（与 S3 的 scoped_root_dirs 口径不同：
        #   那里「读不到 origin」= 判不了 ⇒ 不计入；这里有 module 行可依据）。
        check("otherrepo" not in canon,
              f"S12c 外来 org 不进名单（实得 {canon}）")

        # S12d: 改名前残留克隆按现名去重（kitx 与 authx 只算一个）
        make_repo(base, "authx", "https://github.com/oekit/authx.git")
        make_repo(base, "kitx", "https://github.com/oekit/kitx.git")
        canon2 = [p.name for p in ms.canonical_matrix_dirs(base)]
        check(canon2.count("authx") == 1 and "kitx" not in canon2,
              f"S12d 改名前克隆按现名去重（实得 {canon2}）")

    print()
    if FAILURES:
        print(f"✗ matrix_scope 自测失败 {len(FAILURES)} 项：")
        for f in FAILURES:
            print("  -", f)
        return 1
    print("✓ matrix_scope 自测全绿（11 组用例 + 2 条变异自证）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
