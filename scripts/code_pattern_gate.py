#!/usr/bin/env python3
"""代码模式机检（gate B1）——四条硬规则的机器执行 + 存量基线 ratchet。

背景（为什么 2026-11-29 才有这道门禁）：
  rules.py HARD_RULES_MD 里的四条硬规则——
    · 生命周期：「组件 Close 统一 `Close(ctx) error` 签名 + sync.Once 幂等」
    · 错误处理：「所有 error 禁止 `_` 忽略」
    · 并发安全：「禁止裸 `go func`：用 `github.com/oekit/concurrency/async`
      的 GoSafe 系列（panic 被 recover）」
    · Option：「函数选项模式 `XxxOption`（禁止裸 `Option`，多包 co-import 冲突）」
  ——此前**只有 prose、零机检**。2026-11-28 存量审计实测：51 个 Close 方法仅
  29% 合规、58 处 `_ =`（13 仓）、32 处裸 go func、1 处裸 Option。零机检 =
  零执行（与 dep_gate 2026-11-27 定性的「零执行承诺」同族）。

**ratchet 口径（不是 day-one red）**：
  make audit 是 23 仓必跑 CI、无旁路，必须在当前 main 全绿 ⇒ 存量违例全部
  登记在 scripts/code_pattern_baseline.json；门禁只对**不在基线里**的新增违例
  判红。基线条目按 (repo, file, rule, key) 匹配——**不含行号**（行号漂移不改键），
  key 取符号名（R1/R3/R4）或行内容哈希（R2）。违例修掉 ⇒ 删对应条目（燃尽台账）；
  基线**失效条目只 ⚠ 提示不判红**——对侧仓把存量修掉是好消息，不该打红无关的
  matrix-tools PR（判据只盯「不在基线里的新违例」，与本文件顶部口径一致）。
  新增违例想合法落库只有两条路：修代码，或在 PR 里把**带理由**的条目加进基线
  （人工审阅，不是自动放行）。

四条规则（判据 / 为什么是硬规则 / 合法压制方式）见各 check_r* 函数上方的注释块。

范围：MODULES 23 仓的**非测试** .go（`_test.go` 豁免——规则当前只覆盖生产代码，
测试里的裸形态是夹具写法，见 R3 注释）；排除 .git / vendor / testdata 与
`// Code generated ... DO NOT EDIT.` 头的生成文件。BOM 伞仓（oekit/oekit 的
matrix.go 数据快照）与站点仓（无 Go）不在本门禁面。

退出码契约（与 dep_gate 同款）：
  0 = EXIT_OK          全部违例都在基线里（或零违例）
  1 = EXIT_VIOLATION   有不在基线里的新违例
  2 = EXIT_UNREADABLE  判不了（仓 / 基线读不到）——判不了 ≠ 通过（#79）

用法：
    python3 scripts/code_pattern_gate.py           # 对真矩阵跑，人类可读报告
    python3 scripts/code_pattern_gate.py --dump    # 当前违例 JSON（基线维护用，只读）
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))  # import matrix（唯一事实源）

import matrix  # noqa: E402

EXIT_OK = 0
EXIT_VIOLATION = 1
EXIT_UNREADABLE = 2

BASELINE_PATH = HERE / "code_pattern_baseline.json"

# 生成文件头（stdlib codegen 与 protoc/gotmpl 同款标记，取前 6 行匹配）
_GENERATED_MARKERS = ("Code generated", "DO NOT EDIT")


# ---------- Go 注释剥离（行结构保持：注释换成空格，行数不变） ----------
#
# 为什么必须先剥注释（三处都会被注释骗）：
#   R2：`// _ = foo` 是注释不是忽略；R3：`// go func()` / doc.go 里的示例
#   不是真 goroutine；R1：方法体注释里写着 "sync.Once 幂等" 不等于代码里真有
#   守卫（data/twolevel 实测：注释宣称幂等、方法体本身无 Once——正是要点名的）。
# 只剥注释、**保留字符串字面量**：R2 的 key 取行内容哈希，字符串内容是区分
# 不同忽略行的信息（剥掉会把 `_ = fmt.Errorf("a")` 与 `("b")` 撞成同一条）。
_GO_TOKEN_RE = re.compile(
    r"//[^\n]*"          # 行注释
    r"|/\*.*?\*/"        # 块注释（Go 无嵌套）
    r"|`[^`]*`"          # 原始字符串（可能跨行、内含 // 与 /*）
    r"|\"(?:[^\"\\]|\\.)*\""   # 解释字符串
    r"|'(?:[^'\\]|\\.)*'",     # 字符串/字符字面量
    re.S)


def _blank(m: re.Match) -> str:
    s = m.group(0)
    if s.startswith("//") or s.startswith("/*"):
        return re.sub(r"[^\n]", " ", s)     # 保行数：块注释跨行时不吞换行
    return s


def strip_go_comments(text: str) -> str:
    """把 Go 注释换成等长空格（行号对齐）；字符串原样保留。"""
    return _GO_TOKEN_RE.sub(_blank, text)


def strip_go_literals(text: str) -> str:
    """把字符串/字符字面量换成等长空格（行号对齐）；注释原样保留。

    R1 的幂等守卫只看**代码**：注释里宣称不算（strip_go_comments），字符串里
    恰好写着 `"closed once"` 也不算（本函数）——否则日志文案能骗过守卫判据。
    """
    def _keep_comments(m: re.Match) -> str:
        s = m.group(0)
        if s.startswith("//") or s.startswith("/*"):
            return s
        return re.sub(r"[^\n]", " ", s)
    return _GO_TOKEN_RE.sub(_keep_comments, text)


def go_comment_text(text: str) -> str:
    """只留注释、代码换空格（行号对齐）——「文档化豁免注释」「//nolint」的判据面。"""
    def _keep(m: re.Match) -> str:
        s = m.group(0)
        if s.startswith("//") or s.startswith("/*"):
            return s
        return re.sub(r"[^\n]", " ", s)
    return _GO_TOKEN_RE.sub(_keep, text)


# ---------- 违例与基线的数据形状 ----------

@dataclass(frozen=True)
class Violation:
    """一条违例。key 是**稳定键**（不含行号）：基线按 (repo, file, rule, key) 匹配。"""
    repo: str
    file: str        # 相对仓根的 posix 路径
    rule: str        # R1 / R2 / R3 / R4a / R4b
    key: str         # 符号名或行内容哈希——行号漂移不改键
    line: int        # 仅用于报告（人要看位置），不参与匹配
    detail: str      # 违例说明（进 audit issues 的正文）
    hint: str = ""   # 一行原文/签名（基线可读性用）
    count: int = 1   # 同键重复出现次数（同函数多个 go func 等）

    @property
    def bk(self) -> tuple[str, str, str, str]:
        return (self.repo, self.file, self.rule, self.key)

    def message(self) -> str:
        times = f"（×{self.count}）" if self.count > 1 else ""
        return (f"{self.repo}: 代码模式[{self.rule}] {self.file}:{self.line} "
                f"{self.detail}{times}——修代码，或按 code_pattern_gate.py 口径"
                f"在 scripts/code_pattern_baseline.json 登记带理由的存量条目")


@dataclass
class ScanResult:
    new: list[Violation] = field(default_factory=list)      # 不在基线 ⇒ 判红
    total: int = 0                                          # 扫到的违例总数（含基线内）
    baselined: int = 0                                      # 命中基线的条目数
    stale: list[str] = field(default_factory=list)          # 基线失效（违例已修）——⚠ 不判红
    unreadable: list[str] = field(default_factory=list)     # 判不了 ⇒ gate_unavailable 判红
    by_rule: Counter = field(default_factory=Counter)       # 违例按规则计数（报告用）
    by_repo: Counter = field(default_factory=Counter)       # 违例按仓计数（报告用）


class BaselineError(RuntimeError):
    """基线读不到 / 格式坏了——判不了，调用方必须转 gate_unavailable（#79）。"""


# ---------- 通用小工具 ----------

def _line_key(line: str) -> str:
    """R2 的稳定键：归一化空白后的行内容哈希（行号/缩进/行尾注释漂移不改键）。"""
    norm = re.sub(r"\s+", " ", line.strip())
    return hashlib.sha1(norm.encode("utf-8")).hexdigest()[:12]


def _split_decl(acc: str) -> tuple[str, int | None]:
    """把 `func … {` 累积串切成 (签名, 方法体起始下标)；括号深度 0 处的 `{` 才是体。"""
    depth = 0
    for k, ch in enumerate(acc):
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
        elif ch == "{" and depth == 0:
            return acc[:k], k
    return acc, None


def _paren_slice(s: str, start: int) -> tuple[str | None, int | None]:
    """s[start] == '(' 时取出括号内容与闭合下标。"""
    if start >= len(s) or s[start] != "(":
        return None, None
    depth = 0
    for k in range(start, len(s)):
        if s[k] == "(":
            depth += 1
        elif s[k] == ")":
            depth -= 1
            if depth == 0:
                return s[start + 1:k], k
    return None, None


def _join_func_decl(lines: list[str], i: int) -> tuple[str, int]:
    """从第 i 行（`func` 起始行）累积到「括号配平且见到 `{`」，返回 (全文, 所在行)。

    gofmt 后绝大多数签名单行完成；跨行签名（参数换行）靠配平续行。
    """
    acc = lines[i]
    j = i
    while ("{" not in acc or _paren_unbalanced(acc)) and j + 1 < len(lines) and j - i < 8:
        j += 1
        acc += " " + lines[j].strip()
    return acc, j


def _paren_unbalanced(s: str) -> bool:
    depth = 0
    for ch in s:
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth < 0:
                return True
    return depth != 0


def _top_level_body(lines: list[str], start: int) -> list[str]:
    """顶层 func 的方法体：gfmt 后闭合 `}` 顶格（列 0）。找不到闭合则保守取窗口。"""
    for k in range(start + 1, len(lines)):
        if lines[k] == "}":
            return lines[start:k + 1]
    return lines[start:start + 200]


def _brace_body(lines: list[str], start: int) -> list[str]:
    """从 start 行（含 `go func…{`）花括号配对到闭合——嵌套字面量也算进体。"""
    depth = 0
    started = False
    for i in range(start, min(len(lines), start + 600)):
        for ch in lines[i]:
            if ch == "{":
                depth += 1
                started = True
            elif ch == "}":
                depth -= 1
                if started and depth <= 0:
                    return lines[start:i + 1]
    return lines[start:start + 60]     # 不闭合：保守取窗口（漏 recover 只会多报）


def _recv_type(recv: str) -> str:
    """`(w *WorkerManager)` → `*WorkerManager`：去掉接收者变量名，压掉类型内空白。

    接收者形如 `(变量名 类型)` 或 `(类型)`——不剥变量名的话，稳定键会带上
    变量名（`w*WorkerManager.Close`），改个变量名就换键 ⇒ 基线失配。
    """
    inner = recv[1:-1].strip()
    m = re.match(r"^(\w+)\s+(?=\S)", inner)   # 前导「标识符 + 空白」= 接收者变量名
    typ = inner[m.end():] if m else inner
    return re.sub(r"\s+", "", typ)


def _enclosing_func_symbol(code_lines: list[str], upto: int) -> str:
    """向上找最近的顶层 `func` 声明 → `(*T).name` / `name`（R3 的稳定键）。"""
    for i in range(upto, -1, -1):
        l = code_lines[i]
        if not l.startswith("func "):
            continue
        acc, _ = _join_func_decl(code_lines, i)
        decl, _ = _split_decl(acc)
        m = re.match(r"func\s+(?P<recv>\([^)]*\))?\s*(?P<name>\w+)", decl)
        if not m:
            continue
        recv = m.group("recv")
        if recv:
            return f"{_recv_type(recv)}.{m.group('name')}"
        return m.group("name")
    return "<toplevel>"


def _is_generated(raw_lines: list[str]) -> bool:
    head = "\n".join(raw_lines[:6])
    return any(marker in head for marker in _GENERATED_MARKERS)


# ---------- 文件收集 ----------

def _go_files(root: Path) -> list[Path]:
    out: list[Path] = []
    for p in sorted(root.rglob("*.go")):
        if ".git" in p.parts or "vendor" in p.parts or "testdata" in p.parts:
            continue
        out.append(p)
    return out


# ---------- R1：Close 契约 ----------
#
# 规则（rules.py HARD_RULES_MD「生命周期」）：「组件 Close 统一 `Close(ctx) error`
# 签名 + sync.Once 幂等」。为什么是硬规则：关停路径拿不到 ctx ⇒ 无法给排空设上界
# （redisx v0.14.0 / network v0.10.0 两次 breaking 换来的教训：无 ctx 的 Close
# 只能无界阻塞或放弃排空）；没有幂等守卫 ⇒ 重复调用双释放（close 已关的 channel
# 直接 panic、Drain 二次调用挂死）。
#
# 判据两条：
#   R1-sig  非测试 .go 里名为 Close 的方法，签名不是 `Close(ctx context.Context)
#           error`（ctx 允许命名为 ctx / _ / 省略）⇒ 违例，除非命中
#           CLOSE_EXEMPTIONS 显式豁免表（每条带理由，见下）。
#   R1-once canonical 形态但方法体（剥注释后）无 sync.Once / CompareAndSwap /
#           .Do(func 守卫 ⇒ 违例（重复调用可能双释放）。
#
# 合法压制方式（三选一，都是显式的）：
#   ① CLOSE_EXEMPTIONS 豁免表——只收「签名被外部接口/生态钉死」的形态
#      （io.Closer、kitex 套件、测试辅助），改签名属 breaking 且无消费方需要；
#   ② 存量进基线（带理由，燃尽中）——签名不达标但整改属 breaking 的老代码；
#   ③ 修代码：加 ctx、加 Once。**没有**行内注释逃生口（Close 是契约面，
#      注释豁免会让「统一签名」退化成各自声明）。
#
# 范围裁决：只查**方法名恰好为 Close** 的方法；`CloseTimeout(d)`（bootstrap/
# worker.go）是另一命名的等待辅助，不在本规则面（它不承担资源释放契约）。
_CLOSE_DECL_RE = re.compile(r"^func\s+(?P<recv>\([^)]*\))?\s*Close\s*\(")
# canonical 签名：单参 context.Context（名 ctx / _ / 省略），返回 error
_CANON_PARAM_RE = re.compile(r"^(?:(?:ctx|_)\s+)?context\.Context$")
# 幂等守卫（剥注释与字符串字面量后的**代码 token** 里出现才算）：sync.Once 系 /
# 原子 CAS。不能用裸 (?i)once 子串判——`nonce()`、`ONCE` 常量、日志文案
# `"closed once"` 都会被误认成守卫（假绿）。
_ONCE_GUARD_RE = re.compile(
    r"\b[A-Za-z0-9_]*Once(?:Func|Value|Values)?\b"  # sync.Once / closeOnce / OnceFunc
    r"|\bonce\b"                                     # 字段或局部变量 once
    r"|\bCompareAndSwap\b"                           # 原子 CAS 守卫
    r"|\.Do\s*\(\s*func")                          # x.Do(func(){...})

# R1-sig 显式豁免表：(repo, 相对文件, 符号) → 理由。
# 只收三类（逐条写明为什么「现状即正确」，不收「以后再改」）：
#   A. io.Closer 形态：`Close() error` 正是 stdlib io.Closer 签名，类型要挂进
#      stdlib/第三方接口管道（io.WriteCloser、连接池、流源），加 ctx 是 breaking
#      且没有消费方需要 ctx；
#   B. 测试辅助：供消费方单测用的桩/适配件（utest MockConn），不是组件生命周期；
#   C. 流式写出器 / 套件形态：返回值带载荷或属于外部生态（kitex）的清理契约。
CLOSE_EXEMPTIONS: dict[tuple[str, str, str], str] = {
    # —— A 类：io.Closer 形态（Close() error 即 stdlib 接口签名）——
    ("pkg", "resumable/resumable.go", "*chunkStream.Close"):
        "A 类 io.Closer：分块读写流段，须满足 io.ReadCloser 进 stdlib 管道；"
        "内部流不是组件，加 ctx 无消费方",
    ("logx", "sink/sink.go", "*MultiSink.Close"):
        "A 类 io.Closer：日志 sink 挂 io.WriteCloser 管道，签名被 stdlib 接口钉死",
    ("logx", "sink/sink.go", "*FileSink.Close"):
        "A 类 io.Closer：文件 sink 挂 io.WriteCloser 管道，签名被 stdlib 接口钉死",
    ("logx", "sink/sink.go", "*RotatingSink.Close"):
        "A 类 io.Closer：轮转 sink 挂 io.WriteCloser 管道，签名被 stdlib 接口钉死",
    ("network", "streamx/event.go", "*SliceSource.Close"):
        "A 类 io.Closer：流式 Source 实现 io.ReadCloser 契约，签名被接口钉死",
    ("network", "streamx/hub.go", "*Hub.Close"):
        "A 类 io.Closer：流 hub 实现 io.Closer 契约，签名被接口钉死",
    ("network", "streamx/sse_sink.go", "sseFuncAdapter.Close"):
        "A 类 io.Closer：函数适配器薄壳，转发给同文件 SSESink（已豁免同款理由）",
    ("network", "streamx/sse_sink.go", "*SSESink.Close"):
        "A 类 io.Closer：SSE sink 挂 io.WriteCloser 管道，签名被 stdlib 接口钉死",
    ("hertz", "sse/sse.go", "*Stream.Close"):
        "A 类 io.Closer：hertz SSE 流实现 io.ReadCloser，签名被接口钉死",
    # —— B 类：测试辅助 ——
    ("hertz", "adaptor/utest.go", "*MockConn.Close"):
        "B 类测试辅助：utest 的 net.Conn 桩，供消费方单测，不是组件生命周期面",
    # —— C 类：流式写出器 / 外部生态套件形态 ——
    ("pkg", "pack/pack.go", "*Writer.Close"):
        "C 类流式写出器：Close 返回 *Manifest 载荷（写出结果随收尾交付），"
        "是 pack 自有协议而非资源关停签名",
    ("kitex", "config.go", "*GovernanceConfig.Close"):
        "C 类 kitex 套件：closed 标志幂等 + 返回 error；kitex 治理生态无 ctx "
        "关停口径，签名对齐 kitex 自身套件面",
    ("kitex", "suite.go", "*ClientSuite.Close"):
        "C 类 kitex 套件：closeOnce 幂等 + 文档承诺可重复调用；kitex client "
        "套件生态无 ctx 关停口径",
}


def check_r1(repo: str, rel: str, raw_lines: list[str], code_lines: list[str],
             is_test: bool, exemptions: dict[tuple[str, str, str], str]) -> list[Violation]:
    """R1：Close 契约（签名 + 幂等守卫）。判据与豁免理由见文件内规则注释块。"""
    if is_test:
        return []                       # 规则当前只覆盖生产代码（_test.go 豁免）
    out: list[Violation] = []
    for i, l in enumerate(code_lines):
        if not _CLOSE_DECL_RE.match(l):
            continue
        acc, j = _join_func_decl(code_lines, i)
        decl, _ = _split_decl(acc)
        m = re.match(r"func\s+(?P<recv>\([^)]*\))?\s*Close\s*\(", decl)
        if not m:
            continue
        pm = re.search(r"\bClose\s*\(", decl)
        params, pend = _paren_slice(decl, pm.start() + len(pm.group(0)) - 1) \
            if pm else (None, None)
        if params is None:
            continue                    # 形状解析不了：不猜（下面按非 canonical 报会误伤）
        returns = decl[pend + 1:].strip() if pend is not None else ""
        recv = m.group("recv")
        symbol = f"{_recv_type(recv)}.Close" if recv else "Close"
        canonical = bool(_CANON_PARAM_RE.match(params.strip())) and returns == "error"
        hint = re.sub(r"\s+", " ", decl).strip()
        if not canonical:
            if (repo, rel, symbol) in exemptions:
                continue                # 显式豁免表（理由在 CLOSE_EXEMPTIONS 里）
            out.append(Violation(
                repo, rel, "R1", symbol, i + 1,
                f"Close 签名 `{hint}` ≠ `Close(ctx context.Context) error`"
                f"（rules.py 生命周期硬规则）",
                hint=hint))
            continue
        # canonical 形态：查幂等守卫（只看代码，注释宣称的不算——data/twolevel 实测）
        body = strip_go_literals(
            strip_go_comments("\n".join(_top_level_body(code_lines, j))))
        if _ONCE_GUARD_RE.search(body):
            continue
        out.append(Violation(
            repo, rel, "R1", symbol, i + 1,
            "Close(ctx) error 方法体无 sync.Once / 原子守卫——重复调用可能双释放"
            "（rules.py「+ sync.Once 幂等」）",
            hint=hint))
    return out


# ---------- R2：`_ =` 忽略 error ----------
#
# 规则（rules.py HARD_RULES_MD「错误处理」）：「handler 层统一 mw.Fail(ctx, c, err)
# 出口；**所有 error 禁止 `_` 忽略**」。为什么是硬规则：`_ = err` 把「关失败 /
# 写失败 / 参与者撤失败」静默成永不 surfacing 的状态——audit/巡检里 58 处存量
# 正是 2026-11-28 审计点名的形态；错误被丢掉后，「门禁全绿但资源没关上」这种
# 假绿就是从这里来的。
#
# 判据：非测试、非生成 .go 里 `^\s*_ = `（剥注释后判定——`// _ = x` 是注释不算）。
#
# 合法压制方式：
#   ① 行内 `//nolint` 注释——**新代码的逃生口**：显式承认这里有意忽略并写理由
#      （`_ = f() //nolint:errcheck // 关闭失败不影响主流程，best-effort`），
#      不需要进基线；
#   ② 存量进基线（带理由，燃尽中）——本规则**保守全量入基线**：机器判不了
#      「赋值目标是不是 error」（需要类型信息），宁可多登记不误放。
# 豁免面：`_test.go`（测试夹具里的忽略是写法习惯）与 `// Code generated` 头的
# 生成文件（改了也会被重新生成覆盖）。
_R2_RE = re.compile(r"^\s*_ = ")


def check_r2(repo: str, rel: str, raw_lines: list[str], code_lines: list[str],
             is_test: bool, is_gen: bool) -> list[Violation]:
    """R2：`_ =` 忽略返回值。判据与逃生口见规则注释块。"""
    if is_test or is_gen:
        return []
    out: list[Violation] = []
    comments = go_comment_text("\n".join(raw_lines)).splitlines()
    for i, cl in enumerate(code_lines):
        if not _R2_RE.match(cl):
            continue
        raw_l = raw_lines[i] if i < len(raw_lines) else ""
        cmt = comments[i] if i < len(comments) else ""
        if "//nolint" in cmt:
            continue                    # 行内 nolint = 显式承认，新代码的合法逃生口
        code_part = _GO_TOKEN_RE.sub(_blank, raw_l)
        key = _line_key(code_part)
        text = code_part.strip()
        out.append(Violation(
            repo, rel, "R2", key, i + 1,
            f"`_ =` 忽略返回值（rules.py「所有 error 禁止 `_` 忽略」）：{text[:80]}",
            hint=text[:100]))
    return out


# ---------- R3：裸 go func ----------
#
# 规则（rules.py HARD_RULES_MD「并发安全」）：「禁止裸 `go func`：用
# github.com/oekit/concurrency/async 的 GoSafe 系列（panic 被 recover）」。
# 为什么是硬规则：裸 goroutine 里的 panic 没有 recover ⇒ 整个进程崩在后台，
# 且崩在无人等的位置（关停/观测路径最恶时机）；GoSafe 是本组织自己给出的
# 收编单源，不用它 = 承诺零执行。
#
# 判据：非测试 .go 里 `go func(`，其**函数体**（花括号配对，≈ 规格的 30 行窗口）
# 不含 `recover(` ⇒ 违例。
#
# 合法压制方式：
#   ① 包级豁免：concurrency/async 包本身就是 GoSafe 实现（收编发生在 guarded
#      单源里，字面 `recover(` 不在本函数体）；
#   ② 文件级「文档化豁免注释」：文件注释里含 `豁免`/`exempt`（先例 core#150：
#      引 concurrency 会撑大依赖面，改用仓内 pkg/errors.Recovered 内联收编——
#      必须写清理由与替代收编）；
#   ③ 存量进基线（带理由，燃尽中）。
# 范围裁决（记录在案）：`_test.go` 豁免——规则当前只覆盖生产代码，测试夹具里的
# 裸 go func 是写法习惯；**纯 channel 转发的 goroutine 不自动豁免**（转发也可能
# panic 于 send-on-closed，进基线人工裁决）。
_GO_FUNC_RE = re.compile(r"\bgo\s+func\s*\(")
_EXEMPT_COMMENT_RE = re.compile(r"豁免|exempt", re.I)


def check_r3(repo: str, rel: str, raw_lines: list[str], code_lines: list[str],
             is_test: bool) -> list[Violation]:
    """R3：裸 go func（函数体无 recover）。判据与豁免面见规则注释块。"""
    if is_test:
        return []
    if repo == "concurrency" and rel.startswith("async/"):
        return []                       # GoSafe 实现本体（收编单源在 guarded 里）
    comments = go_comment_text("\n".join(raw_lines))
    if _EXEMPT_COMMENT_RE.search(comments):
        return []                       # 文件级文档化豁免（理由必须写在注释里）
    out: list[Violation] = []
    seen: dict[str, int] = {}
    for i, cl in enumerate(code_lines):
        if not _GO_FUNC_RE.search(cl):
            continue
        body = "\n".join(_brace_body(code_lines, i))
        if "recover(" in body:
            continue                    # 函数体内有 recover ⇒ panic 已被收编
        symbol = _enclosing_func_symbol(code_lines, i)
        hint = cl.strip()
        if symbol in seen:
            # 同一函数里多处裸 go func：同键去重（count 记录），行号取首见处
            idx = next(k for k, v in enumerate(out) if v.key == symbol)
            old = out[idx]
            out[idx] = Violation(old.repo, old.file, old.rule, old.key, old.line,
                                 old.detail, old.hint, old.count + 1)
            continue
        seen[symbol] = i
        out.append(Violation(
            repo, rel, "R3", symbol, i + 1,
            f"裸 go func（{symbol} 的函数体无 recover；rules.py 并发安全硬规则"
            f"——用 async.GoSafe 系列）",
            hint=hint))
    return out


# ---------- R4：裸 Option + 静默 opts[0] ----------
#
# 规则（rules.py HARD_RULES_MD「Option 与命名」）：「函数选项模式 `XxxOption`
# （禁止裸 `Option`，多包 co-import 冲突）」+「Option 非法值总则：运行期不可恢复
# 错误显式上抛，不静默」。
#
# R4a 判据：非测试 .go 里 `type Option`（裸名；`XxxOption` 不算）⇒ 违例。
#   合法压制：存量进基线（改名属 breaking，先例 pkg#355 把 cache.Option 改名
#   CheckerOption 的波及面）；新代码直接命名 XxxOption——没有注释逃生口。
#
# R4b 判据：函数的**变参**（`opts ...T`）在函数体里被 `[0]` 下标取值、且同函数
#   没有 `for … range opts` 循环 ⇒ 违例：调用方传了第二个选项却被静默丢弃
#   （Option 总则③「不静默」的直接违反；gopool NewPool 曾实测踩中，#399 修复）。
#   只查变参：`f(a, b)` 的静默面在调用方语法里，切片入参的多值语义由调用方
#   自己构造——实测存量四例全在变参形态，先盯住确定性最高的面。
#   合法压制：存量进基线（带理由）；新代码用 `for range` 逐个应用或显式拒绝
#   多参（nns-endpoint 的 panic fail-fast 是可接受形态，登记说明即可）。
_R4A_TYPE_BLOCK_RE = re.compile(r"^type\s*\(\s*$")
_R4A_RE = re.compile(r"^type\s+Option(?=[\s\[=])")
_R4A_BLOCK_ITEM_RE = re.compile(r"^\s+Option(?=[\s\[=])")


def check_r4(repo: str, rel: str, raw_lines: list[str], code_lines: list[str],
             is_test: bool) -> list[Violation]:
    """R4a 裸 Option 声明 + R4b 静默 opts[0]。判据见规则注释块。"""
    if is_test:
        return []
    out: list[Violation] = []
    # R4a：顶格声明 + type ( … ) 块内声明
    in_block = False
    for i, l in enumerate(code_lines):
        if _R4A_TYPE_BLOCK_RE.match(l):
            in_block = True
            continue
        if in_block and l.startswith(")"):
            in_block = False
            continue
        hit = _R4A_RE.match(l) or (in_block and _R4A_BLOCK_ITEM_RE.match(l))
        if hit:
            out.append(Violation(
                repo, rel, "R4a", "type Option", i + 1,
                "裸 Option 类型（rules.py「函数选项模式 XxxOption，禁止裸 Option，"
                "多包 co-import 冲突」）",
                hint=l.strip()))
    # R4b：顶层 func 的变参 [0] 且无 for range
    for i, l in enumerate(code_lines):
        if not l.startswith("func "):
            continue
        acc, _j = _join_func_decl(code_lines, i)
        decl, _ = _split_decl(acc)
        pm = re.search(r"\b(\w+)\s*\(", decl)
        if not pm:
            continue
        params, _pend = _paren_slice(decl, pm.end() - 1)
        if not params:
            continue
        name_m = re.match(r"func\s+(?:\([^)]*\)\s*)?(\w+)", decl)
        fname = name_m.group(1) if name_m else "?"
        body = strip_go_comments("\n".join(_top_level_body(code_lines, i)))
        for v in re.findall(r"(\w+)\s+\.\.\.", params):
            if not re.search(rf"\b{re.escape(v)}\[0\]", body):
                continue
            if re.search(rf"\bfor\b[^\n]*\brange\s+{re.escape(v)}\b", body):
                continue                # for range 逐个应用 ⇒ 不会静默丢
            out.append(Violation(
                repo, rel, "R4b", f"{fname}({v})", i + 1,
                f"变参 {v} 只取 [0] 且无 for range——调用方多传的参数被静默丢弃"
                f"（rules.py Option 总则③「不静默」）",
                hint=re.sub(r"\s+", " ", decl)[:100]))
    return out


# ---------- 单文件分发 ----------

def check_file(repo: str, rel: str, raw: str,
               exemptions: dict[tuple[str, str, str], str]) -> list[Violation]:
    """一个 .go 文件跑四条规则。raw 严格 UTF-8 解码后进来（解码失败由调用方记判不了）。"""
    raw_lines = raw.splitlines()
    if _is_generated(raw_lines):
        return []                       # 生成文件改了也会被重新生成覆盖
    code_lines = strip_go_comments(raw).splitlines()
    # 行数对齐兜底（strip 不增删换行；splitlines 两侧应等长，不等时以代码面为准）
    if len(code_lines) < len(raw_lines):
        raw_lines = raw_lines[:len(code_lines)]
    is_test = rel.endswith("_test.go")
    out: list[Violation] = []
    out += check_r1(repo, rel, raw_lines, code_lines, is_test, exemptions)
    out += check_r2(repo, rel, raw_lines, code_lines, is_test, _is_generated(raw_lines))
    out += check_r3(repo, rel, raw_lines, code_lines, is_test)
    out += check_r4(repo, rel, raw_lines, code_lines, is_test)
    return out


# ---------- 扫描与基线 ----------

def scan(base, repos, exemptions: dict[tuple[str, str, str], str] | None = None
         ) -> tuple[list[Violation], list[str]]:
    """扫一批仓 → (违例, 判不了清单)。读不到的仓进判不了（gate_unavailable 判红）。"""
    ex = CLOSE_EXEMPTIONS if exemptions is None else exemptions
    found: list[Violation] = []
    unreadable: list[str] = []
    for repo in repos:
        try:
            root = matrix.repo_dir(repo, str(base))
        except FileNotFoundError as e:
            unreadable.append(f"{repo}: 仓检出失败（{e}）")
            continue
        try:
            paths = _go_files(root)
        except OSError as e:
            unreadable.append(f"{repo}: 源码目录读取失败（{e}）")
            continue
        if not paths:
            unreadable.append(f"{repo}: 一个 .go 文件都没有——检出可能残缺（判不了 ≠ 通过）")
            continue
        for p in paths:
            rel = p.relative_to(root).as_posix()
            try:
                raw = p.read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError) as e:
                unreadable.append(f"{repo}/{rel}: 读取失败（{e}）")
                continue
            try:
                found += check_file(repo, rel, raw, ex)
            except Exception as e:  # noqa: BLE001 —— 单文件扫描异常也是「判不了」，不许静默跳过
                unreadable.append(f"{repo}/{rel}: 扫描异常（{type(e).__name__}: {e}）")
    # 同键去重（同文件同键的重复出现合并 count），排序保证报告确定性
    merged: dict[tuple, Violation] = {}
    for v in sorted(found, key=lambda v: (v.repo, v.file, v.line, v.rule)):
        if v.bk in merged:
            old = merged[v.bk]
            merged[v.bk] = Violation(old.repo, old.file, old.rule, old.key, old.line,
                                     old.detail, old.hint, old.count + v.count)
        else:
            merged[v.bk] = v
    return sorted(merged.values(), key=lambda v: (v.repo, v.file, v.line, v.rule)), unreadable


def load_baseline(path: Path) -> list[dict]:
    """读存量基线。读不到 / 格式坏了 ⇒ BaselineError（调用方必须判红，#79）。"""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except OSError as e:
        raise BaselineError(f"基线文件读不到：{path}（{e}）") from e
    except json.JSONDecodeError as e:
        raise BaselineError(f"基线文件 JSON 坏了：{path}（{e}）") from e
    entries = data.get("entries") if isinstance(data, dict) else None
    if not isinstance(entries, list):
        raise BaselineError(f"基线文件缺 entries 列表：{path}")
    seen: set[tuple] = set()
    for n, e in enumerate(entries):
        if not isinstance(e, dict) or not all(isinstance(e.get(k), str)
                                              for k in ("repo", "file", "rule", "key")):
            raise BaselineError(f"基线第 {n} 条形状不对（需 repo/file/rule/key 字符串）：{e!r}")
        bk = (e["repo"], e["file"], e["rule"], e["key"])
        if bk in seen:
            raise BaselineError(f"基线重复条目（同 repo/file/rule/key）：{bk}")
        seen.add(bk)
    return entries


def apply_baseline(violations: list[Violation], entries: list[dict]
                   ) -> tuple[list[Violation], int, list[str]]:
    """基线比对 → (新增违例, 命中条目数, 失效条目说明)。

    失效 = 基线条目在本轮违例里找不到对应（违例已修/文件已改名）——**只提示不判红**：
    对侧仓的燃尽是好消息，不该打红无关的 matrix-tools PR；条目删除靠 ⚠ 行催办。
    """
    base_keys = {(e["repo"], e["file"], e["rule"], e["key"]) for e in entries}
    hit: set[tuple] = set()
    new: list[Violation] = []
    for v in violations:
        if v.bk in base_keys:
            hit.add(v.bk)
        else:
            new.append(v)
    stale = [f"{e['repo']} {e['file']} [{e['rule']}] {e['key']}"
             + (f"——{e['reason']}" if e.get("reason") else "")
             for e in entries
             if (e["repo"], e["file"], e["rule"], e["key"]) not in hit]
    return new, len(hit), stale


def run(base, repos, baseline_path=None,
        exemptions: dict[tuple[str, str, str], str] | None = None) -> ScanResult:
    """判据主体：扫描 → 基线比对 → 结构化结果（audit 直接取用，不猜消息文本）。"""
    result = ScanResult()
    violations, unreadable = scan(base, repos, exemptions)
    result.unreadable.extend(unreadable)
    result.total = len(violations)
    result.by_rule = Counter(v.rule for v in violations)
    result.by_repo = Counter(v.repo for v in violations)

    bpath = Path(baseline_path) if baseline_path else BASELINE_PATH
    entries: list[dict] | None = None
    try:
        entries = load_baseline(bpath)
    except BaselineError as e:
        result.unreadable.append(str(e))
    if entries is not None:
        result.new, result.baselined, stale = apply_baseline(violations, entries)
        # 只有**全仓都读到**才谈「违例已修」：部分检出时基线失配可能只是没扫到，
        # 报失效会误导（空 base 夹具上会把整张基线刷成失效噪音）。
        if not result.unreadable:
            result.stale = stale
    else:
        result.new = []                # 判不了就不猜：不把全部违例冒充「新增」
    return result


def result_rc(result: ScanResult) -> int:
    if result.unreadable:
        return EXIT_UNREADABLE
    if result.new:
        return EXIT_VIOLATION
    return EXIT_OK


# ---------- CLI ----------

def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="代码模式机检（Close/_ = /go func/裸 Option 四条硬规则 + 存量基线 ratchet）")
    ap.add_argument("--base", default=None, help="矩阵检出根（默认 matrix.DEFAULT_BASE）")
    ap.add_argument("--baseline", default=None, help="基线文件路径（默认 scripts/code_pattern_baseline.json）")
    ap.add_argument("--dump", action="store_true",
                    help="把**当前全部违例**以 JSON 打印（基线维护/燃尽核对用；只读，不写任何文件）")
    args = ap.parse_args(argv)

    base = args.base or matrix.DEFAULT_BASE
    try:
        result = run(base, list(matrix.MODULES), baseline_path=args.baseline)
    except Exception as e:  # noqa: BLE001 —— 未预期异常也按「判不了」给出退出码 2
        print(f"❌ 代码模式机检不可用：{type(e).__name__}: {e}——判不了 ≠ 通过")
        return EXIT_UNREADABLE

    if args.dump:
        violations, _unreadable = scan(base, list(matrix.MODULES))
        print(json.dumps(
            [{"repo": v.repo, "file": v.file, "rule": v.rule, "key": v.key,
              "line": v.line, "detail": v.detail, "hint": v.hint}
             for v in violations],
            ensure_ascii=False, indent=2))
        return EXIT_OK

    for u in result.unreadable:
        print(f"❌ 判不了（#79）：{u}")
    for v in result.new:
        print(f"❌ {v.message()}")
    for s in result.stale:
        print(f"⚠ 基线失效（违例已修/文件已改，删掉该条目）：{s}")
    if result.total:
        print(f"违例 {result.total} 条（存量基线 {result.baselined} / 新增 {len(result.new)}）"
              f"——按规则：{dict(sorted(result.by_rule.items()))}")
    rc = result_rc(result)
    if rc == EXIT_OK:
        print("✅ 代码模式机检通过：无基线外新违例"
              + (f"（存量基线 {result.baselined} 条燃尽中）" if result.baselined else ""))
    return rc


if __name__ == "__main__":
    sys.exit(main())
