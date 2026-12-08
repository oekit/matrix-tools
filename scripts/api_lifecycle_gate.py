#!/usr/bin/env python3
"""API 生命周期门禁：清单 ↔ 包注释标记 ↔ 生产包集合，三处一致才绿。

为什么门禁住治理仓（本脚本）而不是各模块仓
-------------------------------------------------
pkg 是**零第三方依赖仓**（CI 强制 `go list -m all` 只允许本模块一行），
解析 YAML 需要 pyyaml ⇒ 门禁若住在 pkg 仓就破这条红线。
⇒ 判定逻辑放本仓（matrix-tools），模块仓只留声明面：
   - `api-lifecycle.yaml`（定级 + 理由 + 定级版本 + symbol 删除期限）
   - 各包注释里的 `// 生命周期: <级别>` 标记
   - `docs/api-compat.md`（口径书）
消费方的依赖图不受任何影响。这与 oekit/oekit 的 BOM 门禁同范式：
「判据脚本住在治理仓，本仓只有产物」。

通用化（2026-12-05）：脚本不再硬编码 pkg 的 module 路径——`--repo` 指向哪个
仓，就从那个仓的 `go.mod` `module` 行读 selfModule（replacement 只能指向本仓
内的符号）。同一份判据可直接服务后续接入清单的模块仓。

为什么用行解析而不是 yaml 库
-----------------------------
matrix-tools **刻意不引 pyyaml**（见 dependabot_dirs.py 的同款纪律：
「不该为这一个门禁引入 pyyaml 依赖」）。本清单的 YAML 子集极简且结构固定
（`packages:` 下每条 `- pkg:` + 缩进的 `level:`/`since:`/`reason:`），
行解析足够，且**拼错字段名会直接判红**（行解析找不到该字段即报缺字段），
比 yaml 库的静默忽略更安全。

判据（集合级 + 期限）
--------------------
1. 覆盖：清单 ↔ 生产包集合，双向判差（漏登记 / 幽灵登记都不许）；
2. 标记：清单 level ↔ 包注释标记，级别必须一致且**恰好一处**；
3. 自洽：每条登记的 reason 必填、since 形如 vX.Y.Z、level 在词表内；
4. 替代指向：replacement 指向的符号必须真实存在（对齐 kernel 的 checkReplacements）；
5. 删除期限：symbols 条目的 `remove`（承诺删除的最晚版本，vX.Y.Z）必填且
   形态合法；**当前模块最新 tag ≥ remove 而符号仍在 ⇒ 红**（到期未删即违约）。
   退出路径：删除符号并同步移除登记（删除走 BREAKING + CHANGELOG）。
   最新 tag 从目标仓 `git tag` 按模块版本线读取（仓根模块认顶层 `vX.Y.Z`，
   嵌套模块 `<rel>` 认 `<rel>/vX.Y.Z` 且不回退到父模块 tag）；读不到时可用
   `--latest-tag` 显式声明，未声明则「判不了 ≠ 通过」判红。

用法：
  python3 scripts/api_lifecycle_gate.py --repo <Go 模块仓路径> [--latest-tag vX.Y.Z] [--check-compat-doc] [--compat-doc <路径>]
  退出码：0=一致 / 1=真漂移 / 2=读不到事实（判不了 ≠ 通过）
"""
from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
from pathlib import Path

LEVELS = {"Experimental", "Stable", "Deprecated"}
MANIFEST_NAME = "api-lifecycle.yaml"
MARKER_RE = re.compile(r"^生命周期[:：]\s*(Experimental|Stable|Deprecated)\b")
VERSION_RE = re.compile(r"^v(\d+)\.(\d+)\.(\d+)$")

# 生产包排除项（每条都要写明理由，不允许调用方传参放宽）
SKIP_DIRS = {"testdata", "vendor", "node_modules", ".git"}


class Entry:
    __slots__ = ("pkg", "level", "since", "reason", "replacement", "remove", "symbol")

    def __init__(self, pkg: str, symbol: str = ""):
        self.pkg = pkg
        self.symbol = symbol      # 非空 ⇒ symbol 级条目（// Deprecated: 注册面）
        self.level = ""
        self.since = ""
        self.reason = ""
        self.replacement = ""
        self.remove = ""          # symbol 级：承诺删除的最晚版本（vX.Y.Z）


def parse_manifest(path: Path):
    """行解析 api-lifecycle.yaml。返回 (version, entries)；解析失败返回 None。

    行解析的一个刻意特性：**字段名拼错会判红**（找不到该字段 ⇒ 缺字段），
    而不是被静默忽略后让整条判据空转。
    """
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError:
        return None
    version = 0
    entries = []
    cur = None
    in_packages = False
    in_symbols = False
    for raw in lines:
        line = raw.rstrip()
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if not line.startswith(" "):
            in_packages = stripped == "packages:"
            in_symbols = stripped == "symbols:"
            if stripped.startswith("version:"):
                try:
                    version = int(stripped.split(":", 1)[1].strip())
                except ValueError:
                    return None
            cur = None
            continue
        if not in_packages and not in_symbols:
            continue
        if in_symbols:
            # symbol 级条目：- pkg: X / symbol: Y + since/remove/reason/replacement
            m = re.match(r"^-\s*pkg:\s*(\S+)\s*$", stripped)
            if m:
                cur = Entry(m.group(1))
                entries.append(cur)
                continue
            if cur is None:
                continue
            m = re.match(r"^(symbol|since|remove|reason|replacement):\s*(.*)$", stripped)
            if m:
                key, val = m.group(1), m.group(2).strip()
                if key == "symbol":
                    cur.symbol = val
                elif key == "since":
                    cur.since = val
                elif key == "remove":
                    cur.remove = val
                elif key == "reason":
                    cur.reason = val
                elif key == "replacement":
                    cur.replacement = val
                else:
                    return None
                continue
            if cur.reason and stripped and not stripped.startswith("-"):
                cur.reason += " " + stripped
            continue
        m = re.match(r"^-\s*pkg:\s*(\S+)\s*$", stripped)
        if m:
            cur = Entry(m.group(1))
            entries.append(cur)
            continue
        if cur is None:
            continue
        m = re.match(r"^(level|since|reason|replacement):\s*(.*)$", stripped)
        if m:
            key, val = m.group(1), m.group(2).strip()
            if key == "level":
                cur.level = val
            elif key == "since":
                cur.since = val
            elif key == "reason":
                cur.reason = val
            elif key == "replacement":
                cur.replacement = val
            else:
                return None  # 未知字段：清单拼错字段名必须判红
            continue
        # 续行（reason 的多行折叠写法）
        if cur.reason and stripped and not stripped.startswith("-"):
            cur.reason += " " + stripped
    return version, entries


def _walk_module_dirs(root: Path):
    """遍历本模块内的全部目录（含根目录，不含跳过目录与嵌套模块子树）。

    返回 (cur_dir, rel_posix, filenames) 序列：
    - 过滤 SKIP_DIRS（testdata/vendor/node_modules/.git）与点目录；
    - 遇到非根子目录含 go.mod（嵌套模块 = 独立模块）时清空 dirnames 并跳过；
    - 根目录的 rel_posix 为 "."（与 api-lifecycle.yaml 的 `pkg: .` 同口径）。

    discover_packages 与 scan_deprecated_symbols 共享同一遍历边界（matrix-tools#409）：
    避免嵌套模块里的 `// Deprecated:` 越界收进父模块导致与父清单幽灵判据死锁，
    同时确保根包的 rel_posix 统一为 "."。
    """
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS and not d.startswith("."))
        cur = Path(dirpath)
        rel = cur.relative_to(root).as_posix()
        if rel != "." and (cur / "go.mod").is_file():
            # 嵌套模块 = 独立模块 ⇒ 本模块不收它的包与符号（且不再往里走）
            dirnames[:] = []
            continue
        yield cur, rel, filenames


def discover_packages(root: Path) -> list:
    """枚举本模块的全部生产包目录（相对路径，/ 分隔，字典序）。

    口径：每个**含生产 .go 文件**的目录都算（含 internal/、嵌套子包）。
    排除 testdata/vendor 等非源码目录与 .git。

    ★ 两条 module 边界规则（matrix-tools#397，logx 接入时补齐）：

    1. **根包算一个包**（相对路径 "."）：此前 rel == "." 被 continue 掉 ⇒
       一个仓的**根包**（Go 模块的根目录就是包）从来没进过清单覆盖面。
       而根包往往是消费面最大的那个（实测 logx 根包 31 个跨 org 消费仓、
       339 处 import；子包 hertzlog 只有 1 个消费仓）⇒ 跳过根包 = 
       「承诺面最大的那半边没承诺」。

    2. **嵌套模块（自带 go.mod 的子目录）不计入本模块**：Go 的嵌套模块是
       **独立的模块**（自己的 module 路径、自己的 tag 线、自己的发版节奏）——
       把它的包当本模块的包登记，等于给一个不属于本模块的 import 路径写
       兼容承诺。⇒ 嵌套模块各自成册（自己的 api-lifecycle.yaml + 自己的
       门禁调用），本模块的清单不收它的包。
    """
    out = []
    for _cur, rel, filenames in _walk_module_dirs(root):
        if any(f.endswith(".go") and not f.endswith("_test.go") for f in filenames):
            out.append(rel)
    return sorted(out)


def read_module(root: Path) -> str:
    """从目标仓 go.mod 读 module 行；读不到返回空串（调用方按「判不了」处理）。

    通用化后的唯一 selfModule 事实源——不再硬编码 github.com/oekit/pkg。
    """
    try:
        lines = (root / "go.mod").read_text(encoding="utf-8").splitlines()
    except OSError:
        return ""
    for ln in lines:
        m = re.match(r"^module\s+(\S+)\s*$", ln.strip())
        if m:
            return m.group(1)
    return ""


def version_tuple(v: str):
    """vX.Y.Z ⇒ (X, Y, Z)；形态不合法返回 None（与 VERSION_RE 同口径）。"""
    m = VERSION_RE.match(v)
    if not m:
        return None
    return tuple(int(x) for x in m.groups())


def _git_rel_prefix(repo: Path):
    """计算 repo 相对 git 仓根（--show-toplevel）的 POSIX 路径前缀 ⇒ (rel, top, 失败原因)。

    - 仓根返回 (".", top_path, "")；
    - 子目录（如 nacos 或 transport/hertzbridge）返回 ("nacos", top_path, "")；
    - 非 git 仓或 git 不可用返回 (None, None, 失败原因)。
    """
    try:
        r = subprocess.run(["git", "-C", str(repo), "rev-parse", "--show-toplevel"],
                           capture_output=True, text=True, timeout=15)
    except (OSError, subprocess.SubprocessError) as e:
        return None, None, "git 不可用（%s）" % e
    if r.returncode != 0:
        return None, None, (r.stderr.strip().splitlines()[0] if r.stderr.strip()
                            else "git rev-parse 退出码 %d" % r.returncode)
    top_str = r.stdout.strip()
    if not top_str:
        return None, None, "git rev-parse --show-toplevel 返回空"
    top_path = Path(top_str).resolve()
    try:
        rel = repo.resolve().relative_to(top_path).as_posix()
    except ValueError:
        return None, None, "无法确定模块相对 git 仓根路径（%s vs %s）" % (repo, top_str)
    return rel, top_path, ""


def latest_top_tag(repo: Path):
    """当前模块版本线的最新 tag（vX.Y.Z）⇒ (tag, 失败原因)。

    按 `--repo` 相对 git 仓根（`git rev-parse --show-toplevel`）的路径选择版本线：
    - 仓根模块（rel == "."）：只匹配顶层 `vX.Y.Z`（忽略 `<子目录>/vX.Y.Z`）；
    - 嵌套模块（rel != "."，如 `nacos` 或 `transport/hertzbridge`）：只匹配
      `<rel>/vX.Y.Z` 并剥去前缀返回 `vX.Y.Z`；若仓内无对应嵌套 tag 返回 None，
      **不回退到父模块顶层 tag**（嵌套模块与父模块是独立版本线——matrix-tools#409）。

    tag 读不到的原因显式返回（浅克隆未取 tag / 非 git 目录 / git 不可用）：
    调用方按「判不了 ≠ 通过」处理，而不是静默跳过期限判据。
    """
    rel, _top, rel_err = _git_rel_prefix(repo)
    if rel_err:
        return None, rel_err
    try:
        r = subprocess.run(["git", "-C", str(repo), "tag", "--list"],
                           capture_output=True, text=True, timeout=15)
    except (OSError, subprocess.SubprocessError) as e:
        return None, "git 不可用（%s）" % e
    if r.returncode != 0:
        return None, (r.stderr.strip().splitlines()[0] if r.stderr.strip()
                      else "git tag 退出码 %d" % r.returncode)
    if rel == ".":
        tags = [t.strip() for t in r.stdout.splitlines() if version_tuple(t.strip())]
        if not tags:
            return None, "仓内没有 vX.Y.Z 顶层 tag（浅克隆请先 fetch tag）"
        return max(tags, key=version_tuple), ""
    prefix = rel + "/"
    vers = []
    for raw_tag in r.stdout.splitlines():
        t = raw_tag.strip()
        if t.startswith(prefix):
            ver = t[len(prefix):]
            if version_tuple(ver):
                vers.append(ver)
    if not vers:
        return None, "仓内没有 %s/vX.Y.Z 嵌套模块 tag（浅克隆请先 fetch tag；不回退到父模块 tag）" % rel
    return max(vers, key=version_tuple), ""


def scan_markers(root: Path, pkg: str):
    """扫描一个包的包注释标记 ⇒ [(级别, 文件名)]。

    标记只认**紧邻 package 声明之前的连续注释块**（即真正的 package doc）——
    散落在文件中间的同型注释不算标记（那不是 godoc 承载处）。
    """
    d = root / pkg
    hits = []
    for f in sorted(d.glob("*.go")):
        if f.name.endswith("_test.go"):
            continue
        try:
            src = f.read_text(encoding="utf-8")
        except OSError:
            continue
        lines = src.splitlines()
        pkg_idx = None
        for i, ln in enumerate(lines):
            if re.match(r"^package\s+\w+", ln):
                pkg_idx = i
                break
        if pkg_idx is None:
            continue
        # 往上收集紧邻 package 的连续注释行
        j = pkg_idx - 1
        block = []
        while j >= 0 and lines[j].lstrip().startswith("//"):
            block.append(lines[j])
            j -= 1
        block.reverse()
        for c in block:
            t = c.lstrip().lstrip("/").strip()
            m = MARKER_RE.match(t)
            if m:
                hits.append((m.group(1), f.name))
    return hits


def split_replacement(repl, self_module: str):
    """拆「import 路径.符号名」⇒ (包相对路径, 符号名)；形态非法返回 None。

    对齐 kernel 的 splitReplacement：末段取符号名（用 rfind 而非 split——
    包路径本身可含点），import 路径必须落在本仓 module 之下，符号必须是导出名。
    """
    i = repl.rfind(".")
    if i <= 0 or i == len(repl) - 1:
        return None
    import_path = repl[:i]
    name = repl[i + 1:]
    head = name[:1]
    if not head.isalpha() or not head.isupper():
        return None  # 导出符号：首字母大写（未导出 / 下划线开头一律不算）
    # ★ 根包符号（matrix-tools#397，logx 接入时补齐）：根包的 import 路径
    #   **就是 module 路径本身**（没有「module/子包」这一层）——
    #   `github.com/oekit/logx.Info` 指向根包的 Info，不是某个子包的。
    #   ⇒ 根包符号的 rel 是 ""（空），由调用方按「仓根目录」解释。
    if import_path == self_module:
        return "", name
    if not import_path.startswith(self_module + "/"):
        return None
    rel = import_path[len(self_module) + 1:]
    if not rel or ".." in rel:
        return None
    return rel, name


def _strip_code(src):
    """去注释与字符串字面量 ⇒ 只留代码骨架（注释里的「type Foo」不算声明）。"""
    out = []
    in_block = False
    bs = chr(92)
    for raw in src.splitlines():
        buf = []
        i = 0
        n = len(raw)
        while i < n:
            ch = raw[i]
            if in_block:
                if ch == "*" and i + 1 < n and raw[i + 1] == "/":
                    in_block = False
                    i += 2
                    continue
                i += 1
                continue
            if ch == "/" and i + 1 < n and raw[i + 1] == "/":
                break
            if ch == "/" and i + 1 < n and raw[i + 1] == "*":
                in_block = True
                i += 2
                continue
            if ch == '"' or ch == "'" or ch == "`":
                quote = ch
                i += 1
                while i < n:
                    if quote != "`" and raw[i] == bs:
                        i += 2
                        continue
                    if raw[i] == quote:
                        i += 1
                        break
                    i += 1
                buf.append(" ")
                continue
            buf.append(ch)
            i += 1
        out.append("".join(buf))
    return out


def _first_word(text):
    """取首个标识符（泛型参数 [T] 与其后的类型都切掉）。"""
    head = text.split("[")[0].strip()
    parts = head.split()
    return parts[0] if parts else ""


def declared_names(pkg_dir):
    """包目录内**顶层**导出声明名（func / type / var / const）⇒ (名字集合, 读不到的文件)。

    与 kernel 的 go/ast 判据的差别：本实现是行解析——gofmt 保证顶层声明在第 0 列，
    括号分组（type (…)、var (…)、const (…）按「分组内首条的缩进」取条目名。
    读不到 .go 文件 ⇒ 记进 unreadable（判不了 ≠ 通过，不静默放过）。
    """
    names = set()
    unreadable = []
    for f in sorted(pkg_dir.glob("*.go")):
        if f.name.endswith("_test.go"):
            continue
        try:
            src = f.read_text(encoding="utf-8")
        except OSError:
            unreadable.append(f.name)
            continue
        in_group = False
        group_indent = -1
        for raw in _strip_code(src):
            if not raw.strip():
                continue
            indent = len(raw) - len(raw.lstrip())
            line = raw.strip()
            if in_group:
                if line.startswith(")"):
                    in_group = False
                    continue
                if group_indent < 0:
                    group_indent = indent
                if indent != group_indent:
                    continue  # 分组内的嵌套字面量 / 结构体字段，不是声明名
                body = line.split("=")[0]
                for part in body.split(","):
                    nm = _first_word(part)
                    if nm and nm[0].isalpha():
                        names.add(nm)
                continue
            if indent != 0:
                continue
            if line.startswith("func "):
                rest = line[5:].strip()
                if rest.startswith("("):
                    close = rest.find(")")
                    if close < 0:
                        continue
                    rest = rest[close + 1:].strip()
                nm = _first_word(rest.split("(")[0])
                if nm and nm[0].isalpha():
                    names.add(nm)
                continue
            if line in ("type (", "var (", "const ("):
                in_group = True
                group_indent = -1
                continue
            hit = False
            for kw in ("type ", "var ", "const "):
                if line.startswith(kw):
                    nm = _first_word(line[len(kw):])
                    if nm and nm[0].isalpha():
                        names.add(nm)
                    hit = True
                    break
            if hit:
                continue
    return names, unreadable


def scan_deprecated_symbols(root: Path):
    """扫描本模块内 symbol 级 `// Deprecated:` 标记 ⇒ {(包相对路径, 符号名): 文件名}。

    口径：`// Deprecated:` 出现在**紧邻声明之前的注释块**里（Go 官方退役
    惯例），从标记行向下找第一条非注释非空行，取其声明名（func/type/var/
    const，含接收者方法）。散落在函数体内部同型注释不算（不是 godoc 承载处）。

    边界：复用 `_walk_module_dirs` 与 `discover_packages` 同一遍历规则——遇到
    嵌套模块（子目录含 go.mod）立即截断，绝不越界收缴嵌套模块里的 Deprecated；
    根包的相对路径保持为 "."，与 `api-lifecycle.yaml` 的 `pkg: .` 同口径。

    读不到的文件记进 unreadable（判不了 ≠ 通过）。
    """
    hits = {}
    unreadable = []
    for cur, rel_pkg, filenames in _walk_module_dirs(root):
        for fn in sorted(filenames):
            if not fn.endswith(".go") or fn.endswith("_test.go"):
                continue
            f = cur / fn
            try:
                lines = f.read_text(encoding="utf-8").splitlines()
            except OSError:
                unreadable.append(str(f.relative_to(root)))
                continue
            for i, ln in enumerate(lines):
                if not re.match(r"^\s*//\s*Deprecated:", ln):
                    continue
                # 向下找声明行（跳过注释/空行，最多 40 行——godoc 块不会更长）
                for j in range(i + 1, min(i + 40, len(lines))):
                    nxt = lines[j]
                    if not nxt.strip() or nxt.lstrip().startswith("//"):
                        continue
                    m = re.match(r"^func\s+(?:\([^)]*\)\s*)?([A-Za-z_][A-Za-z0-9_]*)", nxt)
                    if not m:
                        m = re.match(r"^(?:type|var|const)\s+([A-Za-z_][A-Za-z0-9_]*)", nxt)
                    if m:
                        key = (rel_pkg, m.group(1))
                        if key in hits and hits[key] != str(f.relative_to(root)):
                            # 同一符号两处 Deprecated 标记：仍登记，判据按「至少一处」放行，
                            # 但重复本身由 manifest 双向判据兜住（不在此处判红）。
                            pass
                        hits[key] = str(f.relative_to(root))
                    break
    return hits, unreadable


def check_replacements(repo, entries, self_module):
    """Deprecated 条目的替代指向必须真实存在（对齐 kernel checkReplacements）。

    判据：形态是「<selfModule>/<包>.<导出符号>」，包目录存在，且该包生产代码里
    确有同名导出顶层声明。指到不存在的符号 = 把调用方引向悬崖，比不给替代更糟。
    """
    probs = []
    for e in entries:
        if not e.replacement:
            continue
        parts = split_replacement(e.replacement, self_module)
        if parts is None:
            probs.append("%s: replacement %r 不是「%s/<包>.<导出符号>」形态"
                         % (e.pkg, e.replacement, self_module))
            continue
        rel, sym = parts
        d = repo / rel
        if not d.is_dir():
            probs.append("%s: replacement 指向的包目录 %s 不存在——替代指向必须指到真的符号"
                         % (e.pkg, rel))
            continue
        names, unreadable = declared_names(d)
        for fn in unreadable:
            probs.append("%s: 包目录 %s 里的 %s 读不到——符号存在性**未核对**（判不了 ≠ 通过）"
                         % (e.pkg, rel, fn))
        if sym not in names:
            probs.append("%s: replacement 指向的符号 %s 不存在——替代指向必须指到真的符号"
                         % (e.pkg, e.replacement))
    return probs


def _clean_md_cell(cell: str) -> str:
    """去掉 Markdown 表格单元格外层的空白、粗体（**）与反引号（`）。"""
    s = cell.strip()
    while (len(s) >= 4 and s.startswith("**") and s.endswith("**")) or (
        len(s) >= 2 and s.startswith("`") and s.endswith("`")
    ):
        if s.startswith("**") and s.endswith("**"):
            s = s[2:-2].strip()
        elif s.startswith("`") and s.endswith("`"):
            s = s[1:-1].strip()
    return s


def _extract_md_pkg(cell: str) -> str:
    """从 Markdown 表格的包列提取规范包路径（如 `` `.`（根包） `` -> `.`）。"""
    m = re.search(r"`([^`]+)`", cell)
    if m:
        return m.group(1).strip()
    s = _clean_md_cell(cell)
    s = re.sub(r"[（(].*$", "", s).strip()
    return s


def _split_md_row(line: str) -> list[str] | None:
    s = line.strip()
    if not s.startswith("|") or s.count("|") < 2:
        return None
    if s.endswith("|"):
        s = s[1:-1]
    else:
        s = s[1:]
    return [c.strip() for c in s.split("|")]


def _is_md_sep_row(cells: list[str]) -> bool:
    return bool(cells) and all(re.match(r"^:?-{2,}:?$", c) for c in cells)


def parse_compat_doc_table(doc_path: Path, module_rel: str = "."):
    """解析 docs/api-compat.md 中的「包 / 级别 / since」承诺表。

    支持两种表形态（见 docs/api-lifecycle-guide.md）：
    - 单模块 / 合并表：`| 包 | 级别 | since | ... |`（嵌套模块行可标 `（嵌套模块）`）
    - 多模块表：`| 模块 | 包 | 级别 | since | ... |`（根模块写作 `根模块` / `root` / `.`）

    返回 (rows, err)，其中 rows 为 [(pkg, level, since)]；读不到或未找到承诺表返回
    (None, 失败原因)（判不了 ≠ 通过）。
    """
    try:
        lines = doc_path.read_text(encoding="utf-8").splitlines()
    except OSError:
        return None, "读不到 %s（判不了 ≠ 通过）" % doc_path
    root_aliases = {"根模块", "root", ".", ""}
    rows = []
    found_table = False
    i = 0
    n = len(lines)
    while i < n:
        hdr = _split_md_row(lines[i])
        if hdr is None or i + 1 >= n:
            i += 1
            continue
        sep = _split_md_row(lines[i + 1])
        if sep is None or not _is_md_sep_row(sep):
            i += 1
            continue
        norm = [_clean_md_cell(c).lower() for c in hdr]
        pkg_col = next((idx for idx, c in enumerate(norm) if c in ("包", "pkg")), None)
        lvl_col = next((idx for idx, c in enumerate(norm) if c in ("级别", "level")), None)
        since_col = next((idx for idx, c in enumerate(norm) if c == "since"), None)
        mod_col = next((idx for idx, c in enumerate(norm) if c in ("模块", "module")), None)
        i += 2
        if pkg_col is None or lvl_col is None or since_col is None:
            continue
        found_table = True
        need = max(c for c in (pkg_col, lvl_col, since_col, mod_col) if c is not None)
        while i < n:
            cells = _split_md_row(lines[i])
            if cells is None:
                break
            i += 1
            if len(cells) <= need:
                continue
            if mod_col is not None:
                mod_val = _clean_md_cell(cells[mod_col])
                if module_rel == ".":
                    if mod_val not in root_aliases:
                        continue
                elif mod_val != module_rel:
                    continue
                pkg = _extract_md_pkg(cells[pkg_col])
            else:
                raw_pkg = cells[pkg_col].strip()
                token = _extract_md_pkg(raw_pkg)
                is_nested_row = "嵌套模块" in raw_pkg
                if module_rel == ".":
                    if is_nested_row:
                        continue
                    pkg = token
                else:
                    if token == module_rel:
                        pkg = "."
                    elif token.startswith(module_rel + "/"):
                        pkg = token[len(module_rel) + 1:]
                    else:
                        continue
            lvl = _clean_md_cell(cells[lvl_col])
            sn = _clean_md_cell(cells[since_col])
            rows.append((pkg, lvl, sn))
    if not found_table:
        return None, "%s 未找到含「包 / 级别 / since」列的承诺表（判不了 ≠ 通过）" % doc_path.name
    return rows, ""


def _resolve_compat_doc(repo: Path, compat_doc: Path | None):
    """确定要核对的 api-compat.md 路径及当前模块相对路径 ⇒ (doc_path, module_rel)。"""
    rel, top_path, rel_err = _git_rel_prefix(repo)
    if not rel_err:
        module_rel = rel
        if compat_doc is not None:
            return compat_doc, module_rel
        local_doc = repo / "docs" / "api-compat.md"
        if local_doc.is_file():
            return local_doc, module_rel
        if rel != "." and top_path is not None:
            top_doc = top_path / "docs" / "api-compat.md"
            if top_doc.is_file():
                return top_doc, module_rel
        return local_doc, module_rel
    # 非 git 环境（如本地临时目录自测）
    doc_path = compat_doc if compat_doc is not None else (repo / "docs" / "api-compat.md")
    module_rel = "."
    if compat_doc is not None and compat_doc.parent.name == "docs":
        try:
            cand = repo.resolve().relative_to(compat_doc.resolve().parent.parent).as_posix()
            if not cand.startswith(".."):
                module_rel = cand
        except ValueError:
            pass
    return doc_path, module_rel


def check_compat_doc_consistency(repo: Path, entries: list, compat_doc: Path | None = None) -> list:
    """可选门禁（--check-compat-doc）：核对 api-lifecycle.yaml ↔ docs/api-compat.md 表格一致。

    校验每一条包级登记的 pkg 集合、level 与 since，防止 yaml 与口径书表格劈叉（matrix-tools#409）。
    默认不启用，避免已合仓在未对齐 docs/api-compat.md 前升判据源时突然爆红。
    """
    doc_path, module_rel = _resolve_compat_doc(repo, compat_doc)
    rows, err = parse_compat_doc_table(doc_path, module_rel=module_rel)
    if err:
        return ["docs/api-compat.md 一致性校验失败：%s" % err]
    probs = []
    doc_map = {}
    for pkg, lvl, sn in rows:
        if pkg in doc_map:
            probs.append("%s: %s 承诺表中重复登记" % (pkg, doc_path.name))
            continue
        doc_map[pkg] = (lvl, sn)
    yaml_map = {e.pkg: (e.level, e.since) for e in entries if not e.symbol and e.pkg}
    for pkg, (y_lvl, y_since) in sorted(yaml_map.items()):
        if pkg not in doc_map:
            probs.append("%s: api-lifecycle.yaml 已登记但 %s 承诺表缺失" % (pkg, doc_path.name))
            continue
        d_lvl, d_since = doc_map[pkg]
        if d_lvl != y_lvl:
            probs.append("%s: %s 级别 %r 与 api-lifecycle.yaml %r 不一致"
                         % (pkg, doc_path.name, d_lvl, y_lvl))
        if d_since != y_since:
            probs.append("%s: %s since %r 与 api-lifecycle.yaml %r 不一致"
                         % (pkg, doc_path.name, d_since, y_since))
    for pkg in sorted(doc_map):
        if pkg not in yaml_map:
            probs.append("%s: %s 承诺表登记了但 api-lifecycle.yaml 中不存在" % (pkg, doc_path.name))
    return probs


def check(repo: Path, latest_tag: str | None = None,
          check_compat_doc: bool = False, compat_doc: Path | None = None) -> list:
    probs = []
    manifest_path = repo / MANIFEST_NAME
    if not manifest_path.exists():
        return ["读不到 %s：目标仓里没有 API 生命周期清单" % MANIFEST_NAME]
    parsed = parse_manifest(manifest_path)
    if parsed is None:
        return ["%s 解析失败（清单格式或字段名有误）" % MANIFEST_NAME]
    # selfModule 的唯一事实源 = 目标仓 go.mod（不再硬编码 pkg）：replacement
    # 只允许指向本仓内的符号，通用化后同一判据可直接服务其它模块仓。
    self_module = read_module(repo)
    if not self_module:
        return ["读不到 go.mod 的 module 行——replacement 的仓内判据无法核对（判不了 ≠ 通过）"]
    version, entries = parsed
    if version != 1:
        probs.append("清单 version = %d，本门禁只认 1" % version)
    # 自洽性（包级——symbol 级条目在下方 symbols 段单独判）
    seen = set()
    for e in entries:
        if e.symbol:
            continue
        if not e.pkg:
            probs.append("清单里有一条登记没有 pkg")
            continue
        if e.pkg in seen:
            probs.append("%s: 清单里重复登记" % e.pkg)
        seen.add(e.pkg)
        if e.level not in LEVELS:
            probs.append("%s: level %r 不在词表（Experimental/Stable/Deprecated）" % (e.pkg, e.level))
        if not VERSION_RE.match(e.since):
            probs.append("%s: since %r 不是 vX.Y.Z 形态" % (e.pkg, e.since))
        if not e.reason:
            probs.append("%s: reason 为空——定级理由每条必填，没有理由的承诺无从复核" % e.pkg)
        if e.level == "Deprecated" and not e.replacement:
            probs.append("%s: Deprecated 必须给 replacement，否则调用方没有迁移路径" % e.pkg)
        if e.level != "Deprecated" and e.replacement:
            probs.append("%s: 只有 Deprecated 条目才能带 replacement" % e.pkg)
    # 覆盖：清单 ↔ 生产包集合（双向；symbol 条目不参与包覆盖——它不给包定级）
    actual = discover_packages(repo)
    manifest_set = {e.pkg for e in entries if not e.symbol}
    actual_set = set(actual)
    for d in actual:
        if d not in manifest_set:
            probs.append("%s: 生产包未登记进 %s——新增包必须显式定级" % (d, MANIFEST_NAME))
    for e in entries:
        if e.pkg not in actual_set:
            probs.append("%s: 清单登记的包不存在（或已无生产 .go 文件）——删包要同步删登记" % e.pkg)
    # 标记：清单 level ↔ 包注释标记
    for e in entries:
        if e.symbol or e.pkg not in actual_set:
            continue
        hits = scan_markers(repo, e.pkg)
        if len(hits) == 0:
            probs.append("%s: 包注释里没有「生命周期: <级别>」标记——在 package doc 里加一行，与清单 level 一致" % e.pkg)
        elif len(hits) > 1:
            files = "、".join(f for _, f in hits)
            probs.append("%s: 生命周期标记出现 %d 次（%s）——一个包只允许一处" % (e.pkg, len(hits), files))
        elif hits[0][0] != e.level:
            probs.append("%s: 包注释标记 %s 与清单 level %s 不一致（判据面在 %s）" % (e.pkg, hits[0][0], e.level, hits[0][1]))
    # 替代指向：符号必须真实存在（对齐 kernel checkReplacements）
    # 只判包级条目——symbol 级的替代常指向 stdlib（形态不同，在下方单独判）
    probs.extend(check_replacements(repo, [e for e in entries if not e.symbol], self_module))
    # ---- symbol 级退役登记（2026-11-28 治理审计：symbol 级 Deprecated 不进
    # 清单 ⇒ CI 看不见，Stable 包里的退役符号没有注册的移除计划）----
    sym_entries = [e for e in entries if e.symbol]
    # 删除期限的最新 tag 事实：只在存在合法 remove 时需要读；读不到就显式判红
    # （判不了 ≠ 通过），而不是把「没取到 tag」当成「还没到期」。
    latest = latest_tag
    if latest is None and any(e.remove and VERSION_RE.match(e.remove) for e in sym_entries):
        latest, tag_err = latest_top_tag(repo)
        if tag_err:
            probs.append("remove 期限判据无法核对当前模块最新 tag：%s——无 tag 环境可显式传 "
                         "--latest-tag（判不了 ≠ 通过）" % tag_err)
    seen_sym = set()
    for e in sym_entries:
        k = (e.pkg, e.symbol)
        if k in seen_sym:
            probs.append("%s.%s: symbols 段重复登记" % k)
        seen_sym.add(k)
        if e.pkg not in actual_set:
            probs.append("symbols %s.%s: 包不在生产包集合（幽灵登记）" % k)
            continue
        # symbol 段不设 level：源码的 // Deprecated: 标记本身就是退役信号，
        # level 只在包级（packages 段）承担定级职责——两处都设反而有两个事实源。
        if not VERSION_RE.match(e.since):
            probs.append("symbols %s.%s: since %r 不是 vX.Y.Z 形态" % (k + (e.since,)))
        if not e.reason:
            probs.append("symbols %s.%s: reason 为空——退役理由必填" % k)
        if not e.replacement:
            probs.append("symbols %s.%s: 退役符号必须给 replacement（迁移路径）" % k)
        elif e.replacement.startswith("stdlib:"):
            # stdlib 形态：stdlib:<小写包路径>.<导出符号>（如 stdlib:slices.Contains）。
            # stdlib 符号存在性不在此验（本机 go doc 依赖工具链版本，判据不绑环境）；
            # 形态校验防拼错，真实指向由 godoc 文本与迁移文档承载。
            body = e.replacement[len("stdlib:"):]
            m = re.match(r"^[a-z][a-z0-9_]*(?:/[a-z][a-z0-9_]*)*\.[A-Z][A-Za-z0-9_]*$", body)
            if not m:
                probs.append("symbols %s.%s: stdlib replacement 形态非法（要 stdlib:<小写包>.<导出符号>，如 stdlib:slices.Contains）" % k)
        else:
            parts = split_replacement(e.replacement, self_module)
            if parts is None:
                probs.append("symbols %s.%s: replacement %r 不是「%s/<包>.<导出符号>」也不带 stdlib: 前缀"
                             % (k + (e.replacement, self_module)))
            else:
                rel, sym = parts
                d2 = repo / rel
                if not d2.is_dir():
                    probs.append("symbols %s.%s: replacement 指向的包目录 %s 不存在" % (k + (rel,)))
                else:
                    names2, unreadable2 = declared_names(d2)
                    for fn2 in unreadable2:
                        probs.append("symbols %s: 包目录 %s 的 %s 读不到——替代指向未核对（判不了 ≠ 通过）" % (e.pkg, rel, fn2))
                    if sym not in names2:
                        probs.append("symbols %s.%s: replacement 指向的符号 %s 不存在" % (k + (e.replacement,)))
        # 符号本体必须真实存在（登记与源码同处；删源码时同步删本条登记）
        names, unreadable = declared_names(repo / e.pkg)
        for fn in unreadable:
            probs.append("symbols %s: 包目录 %s 的 %s 读不到——符号存在性未核对（判不了 ≠ 通过）" % (e.pkg, e.pkg, fn))
        sym_exists = e.symbol in names
        if not sym_exists:
            probs.append("symbols %s.%s: 符号不存在——登记必须指向真的符号（删符号时同步删本条登记）" % k)
        # 删除期限：remove = 承诺删除的**最晚**版本。当前模块最新 tag ≥ remove 而
        # 符号仍在 ⇒ 到期未删即违约（红）。提前删合法，但删除动作仍须走
        # BREAKING + CHANGELOG；退出路径 = 删符号 + 删登记，不允许只改 remove 续期。
        if not e.remove:
            probs.append("symbols %s.%s: 缺 remove（承诺删除的最晚版本）——退役登记必须给删除期限" % k)
        elif not VERSION_RE.match(e.remove):
            probs.append("symbols %s.%s: remove %r 不是 vX.Y.Z 形态——删除期限必须写明确的发布版本"
                         % (k + (e.remove,)))
        else:
            if VERSION_RE.match(e.since) and version_tuple(e.remove) < version_tuple(e.since):
                probs.append("symbols %s.%s: remove %s 早于 since %s——删除期限不得早于退役起点"
                             % (k + (e.remove, e.since)))
            if latest is not None and sym_exists and version_tuple(latest) >= version_tuple(e.remove):
                probs.append("symbols %s.%s: 已到/超过 remove 期限（当前模块最新 tag %s ≥ %s）而符号仍在"
                             "——到期未删即门禁红；退出路径：删除符号并同步移除本条登记"
                             "（删除走 BREAKING + CHANGELOG），不允许只改 remove 续期"
                             % (k + (latest, e.remove)))
    # 双向：源码里的 // Deprecated: 标记必须每处都有登记
    dep_hits, dep_unreadable = scan_deprecated_symbols(repo)
    for f in dep_unreadable:
        probs.append("symbol 退役扫描：%s 读不到——标记面未核对（判不了 ≠ 通过）" % f)
    for (pkg, sym), fn in sorted(dep_hits.items()):
        if (pkg, sym) not in seen_sym:
            probs.append("%s/%s: 源码有 // Deprecated: 标记（%s）但 symbols 段无登记——退役必须注册移除计划（since/remove/reason/replacement）" % (pkg, sym, fn))
    for (pkg, sym) in sorted(seen_sym):
        if (pkg, sym) not in dep_hits:
            probs.append("symbols %s/%s: 登记了但源码无 // Deprecated: 标记——登记与标记必须同处（先标再登）" % (pkg, sym))
    if check_compat_doc or compat_doc is not None:
        probs.extend(check_compat_doc_consistency(repo, entries, compat_doc=compat_doc))
    return probs


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="API 生命周期门禁（任意 Go 模块仓）")
    ap.add_argument("--repo", required=True,
                    help="Go 模块仓路径（仓根，含 api-lifecycle.yaml + go.mod）")
    ap.add_argument("--latest-tag",
                    help="显式声明当前模块最新 tag（vX.Y.Z）——无 git/tag 环境用；"
                         "不传则从 --repo 的 git tag 按模块版本线读取")
    ap.add_argument("--check-compat-doc", action="store_true",
                    help="可选开启：校验 api-lifecycle.yaml 与 docs/api-compat.md 表格的 "
                         "level / since 一致（默认关闭，避免未对齐历史仓突然爆红）")
    ap.add_argument("--compat-doc",
                    help="显式指定 api-compat.md 路径（隐含开启 --check-compat-doc）")
    args = ap.parse_args(argv)
    repo = Path(args.repo).resolve()
    if not repo.is_dir():
        print("读不到仓：%s" % repo, file=sys.stderr)
        return 2
    if not (repo / MANIFEST_NAME).exists():
        print("读不到 %s（%s）——判不了 ≠ 通过" % (MANIFEST_NAME, repo), file=sys.stderr)
        return 2
    if not read_module(repo):
        print("读不到 go.mod 的 module 行（%s）——判不了 ≠ 通过" % repo, file=sys.stderr)
        return 2
    if args.latest_tag is not None and not VERSION_RE.match(args.latest_tag):
        print("--latest-tag %r 不是 vX.Y.Z 形态——判不了 ≠ 通过" % args.latest_tag,
              file=sys.stderr)
        return 2
    compat_doc_path = Path(args.compat_doc).resolve() if args.compat_doc else None
    probs = check(repo, latest_tag=args.latest_tag,
                  check_compat_doc=args.check_compat_doc,
                  compat_doc=compat_doc_path)
    if not probs:
        print("✅ API 生命周期门禁通过：%s" % repo)
        return 0
    print("❌ API 生命周期门禁不通过（%d 项）" % len(probs), file=sys.stderr)
    for p in probs:
        print("  - %s" % p, file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
