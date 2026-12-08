# API 生命周期清单接入台账（matrix-tools#397）

**为什么要有这张表**：#397 的缺口口径是「17/18 个有跨 org 消费方的模块尚未接入清单」，
而 audit 里这一条是「⚠ 可见不阻塞」——缺口只会被**报出来**，不会被**消掉**。
⇒ 数字没有收敛路径时，它就只是一个每次重报的常量。

本表给这个数字一条**可追踪的收敛路径**：谁已接入（钉在哪个版本）、谁没接入（排在哪一批）。

## 口径

- **总模块数 18**：矩阵内**有跨 org 消费方**的模块数（audit 的 `_cross_org_modules` 键数，
  按矩阵内根模块归类，嵌套模块 require 计入父模块）。**这个数字随消费方变化，不要手写引用**——
  以 `python3 scripts/audit.py` 的实时输出为准。
- **消费方数**：audit 缺口段逐行核对所得；audit 对消费方多的模块用「列举前 5 个 + 等 N 个」
  的截断式展示，此处取 N（总数）。
- **生产包数**：仓内非测试、非 vendor 的含 `.go` 的目录数（工作量口径，非门禁判据）。

## 已接入（3）

| 模块 | 跨 org 消费方 | 生产包数 | 接入版本 | CI 接线 | 门禁判据源 |
|---|---|---|---|---|---|
| pkg | 1 | 38 | 早于本轮 | `pkg/.github/workflows/ci.yml` 的 `api-lifecycle` job | `pkg/data/matrix_tools_ref`（不可变 SHA） |
| concurrency | 23 | 21 | **v0.43.2**（2026-12-06） | `concurrency/.github/workflows/ci.yml` 的 `api-lifecycle` job | `concurrency/data/matrix_tools_ref`（不可变 SHA） |
| logx | 18 | 5 | 见下方「第二批」 | `logx/.github/workflows/ci.yml` 的 `api-lifecycle` job（根模块 + 4 个嵌套模块各一次） | `logx/data/matrix_tools_ref`（不可变 SHA） |

### 接入的共同范式（照抄这三条，别再各自发明）

1. **声明面在本仓**：`api-lifecycle.yaml`（逐包 level + reason + since）、
   各生产包 package doc 里的 `// 生命周期: <级别>` 标记、`docs/api-compat.md` 口径书；
2. **判据在治理仓**：`matrix-tools/scripts/api_lifecycle_gate.py` 校验「清单 ↔ 包注释 ↔ 生产包集合」
   三处一致，消费方依赖图不受影响；
3. **判据源钉不可变 SHA**：本仓 `data/matrix_tools_ref` 声明 matrix-tools 的 commit SHA，
   CI 按该 SHA 取源；文件缺失/为空/形态非法 ⇒ **直接判红**，绝不隐式退回可变的 `main`
   （matrix-tools#398 已把 pkg 从「分支名回退」改到这套范式）。

### 嵌套模块单独成册（logx 的教训）

logx 有 4 个嵌套模块（hertzlog / hlog / kitexlog / sink），各有自己的 `go.mod`、module 路径、
tag 线。**Go 的嵌套模块规则决定了父模块的 import 图根本到不了它们** ⇒ 把它们登记进父模块
的清单，等于给不属于那个模块的 import 路径写兼容承诺。

⇒ 嵌套模块**各自独立成册**（各自目录下有一份 `api-lifecycle.yaml`）、**各自一次门禁调用**
（门禁的 replacement 只允许指向本模块内的符号）。

## 未接入（15）

按**消费面大小**排优先级（消费面 = 对外承诺面；消费方为零的模块承诺面不存在，
排在最后而不是不排——「有外部消费面的模块必须有承诺面」是这条纪律的核心）。

| 批次 | 模块 | 跨 org 消费方 | 生产包数 |
|---|---|---|---|
| 第二批 | core | 9 | 9 |
| 第二批 | metrics | 9 | 3 |
| 第二批 | bootstrap | 8 | 3 |
| 第二批 | registry | 6 | 6 |
| 第二批 | tracing | 6 | 4 |
| 第二批 | middleware | 5 | 3 |
| 第三批 | hertz | 4 | 17 |
| 第三批 | gormx | 4 | 11 |
| 第三批 | kitex | 3 | 14 |
| 第三批 | network | 3 | 7 |
| 第三批 | redisx | 3 | 7 |
| 第四批 | authx | 2 | 9 |
| 第四批 | data | 1 | 12 |
| 第四批 | nns | 1 | 4 |
| 第四批 | workflow | 1 | 0（根包单包，19 个 go 文件全在根目录） |

## 批次划分的理由

- **第一批（concurrency + logx）**：消费方最多的两个（23 + 18），也是公开面最大的两个。
  logx 额外承担了「嵌套模块边界」的前置工作（门禁扩展在 matrix-tools v0.5.0）。
- **第二/三批**：按消费方数递减。hertz 的生产包数最多（17）但消费方只有 4 ⇒
  工作量在第三批——**承诺面按消费方排，工作量只作参考**。
- **第四批**：消费方 ≤ 2 的模块。

## 定级不拍脑袋（接入时的两把尺）

逐包核**实测跨 org 消费方** + **历史 breaking 次数**两把尺，两个数都写进清单的 `reason`：

- 消费方为零 ⇒ 一律 `Experimental`（「已上架待取货」的件先标明不承诺兼容，
  有下游接手时再转 Stable）；
- 消费面广且判据面已定型（破坏性变更已完成对外公告、此后未再动判据面）⇒ `Stable`。

## 门禁怎么才算有牙齿（别只写清单不接门禁）

每批接入必须能自证「故意新增一个未登记的生产包 ⇒ 门禁红」——否则是空跑。
concurrency 首批的实测：新增未登记包 `probe/` ⇒ 退出码 1，点名「生产包未登记进 api-lifecycle.yaml」，
清理后复绿。

## 相关

- #392：`api_lifecycle_gate.py` 通用化（不再硬编码 pkg 的 module 路径）
- #397：本单（清单分批接入 + 本台账）
- #398：判据源改用 `data/matrix_tools_ref` 不可变 SHA 范式
- #409：嵌套模块两处休眠红/绿路径修复 + 单源口径书（`docs/api-lifecycle-guide.md`）
