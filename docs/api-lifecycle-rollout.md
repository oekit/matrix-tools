# API 生命周期清单接入台账（matrix-tools#397）

**为什么要有这张表**：#397 的缺口口径是「17/18 个有跨 org 消费方的模块尚未接入清单」，
而 audit 里这一条是「⚠ 可见不阻塞」——缺口只会被**报出来**，不会被**消掉**。
⇒ 数字没有收敛路径时，它就只是一个每次重报的常量。

本表给这个数字一条**可追踪的收敛路径**：谁已接入（钉在哪个版本）、谁没接入（排在哪一批）。

> **当前进度（2026-12-08 audit 实测）：已接入 9 模块 / 18 份清单，未接入 9**——
> 缺口自 #397 立账时的 17/18 收敛到 9/18。实时值以 `python3 scripts/audit.py`
> 的输出为准（「api-lifecycle 清单 N/23」与缺口段逐行清单）。

## 口径

- **总模块数 18**：矩阵内**有跨 org 消费方**的模块数（audit 的 `_cross_org_modules` 键数，
  按矩阵内根模块归类，嵌套模块 require 计入父模块）。**这个数字随消费方变化，不要手写引用**——
  以 `python3 scripts/audit.py` 的实时输出为准。
- **消费方数**：audit 反向依赖核查段逐行核对所得（「跨 org 消费方 N 个中 M 个落后」取 N）；
  audit 对消费方多的模块用「列举前 5 个 + 等 N 个」的截断式展示，此处取 N（总数）。
- **生产包数**：门禁 `discover_packages` 口径——非测试、非 vendor、非 internal 的含 `.go`
  目录数，嵌套模块 `go.mod` 边界截断。已接入行 = 根 + 嵌套各份清单覆盖的生产包合计
  （即门禁逐份调用所核对的量）；未接入行 = 根模块接入时需覆盖的量，嵌套模块接入时
  各自成册另计。工作量口径，非门禁判据。
- **清单份数**：各仓根模块 + 各嵌套模块目录下的 `api-lifecycle.yaml` 文件数
  （嵌套模块独立成册，见下文）。

## 已接入（9 模块 / 18 份清单）

| 模块 | 跨 org 消费方 | 生产包数 | 接入版本 | CI 接线 | 门禁判据源 |
|---|---|---|---|---|---|
| pkg | 29 | 45 | v0.61.0（2026-11-24，早于本轮批次） | `pkg/.github/workflows/ci.yml` 的 `api-lifecycle` job | `pkg/data/matrix_tools_ref`（不可变 SHA） |
| concurrency | 24 | 21 | **v0.43.2**（2026-12-06） | `concurrency/.github/workflows/ci.yml` 的 `api-lifecycle` job | `concurrency/data/matrix_tools_ref`（不可变 SHA） |
| logx | 19 | 6（根 2 + 4 嵌套各 1） | **v0.15.0**（2026-12-06；嵌套清单随 hlog v0.1.14 / sink v0.1.4 / hertzlog v0.2.1 / kitexlog v0.1.14） | `logx/.github/workflows/ci.yml` 的 `api-lifecycle` job（根模块 + 4 个嵌套模块各一次） | `logx/data/matrix_tools_ref`（不可变 SHA） |
| core | 9 | 9（根 8 + hertzbridge 1） | **v0.23.0**（2026-12-08；hertzbridge 清单随 transport/hertzbridge v0.1.2） | `core/.github/workflows/ci.yml` 的 `api-lifecycle` job（根模块 + 嵌套各一次） | `core/data/matrix_tools_ref`（不可变 SHA） |
| metrics | 9 | 4 | 已入 main，待随版发布（最新 tag v0.4.3 早于接入） | `metrics/.github/workflows/ci.yml` 的 `api-lifecycle` job | `metrics/data/matrix_tools_ref`（不可变 SHA） |
| bootstrap | 8 | 4（根 2 + nacos 1 + obs 1） | 根与 obs 清单已入 main 待随版发布（v0.9.1 / obs v0.2.28 早于接入）；nacos 清单随 **nacos/v0.3.28**（2026-12-07） | `bootstrap/.github/workflows/ci.yml` 的 `api-lifecycle` job（根模块 + nacos/obs 各一次） | `bootstrap/data/matrix_tools_ref`（不可变 SHA） |
| registry | 6 | 7（根 5 + nacos 1 + nacosimpl 1） | **v0.11.4**（2026-12-08；nacos 随 v0.4.1、nacosimpl 随 v0.3.3） | `registry/.github/workflows/ci.yml` 的 `api-lifecycle` job（根模块 + nacos/nacosimpl 各一次） | `registry/data/matrix_tools_ref`（不可变 SHA） |
| middleware | 5 | 4 | **v0.30.0**（2026-12-08） | `middleware/.github/workflows/ci.yml` 的 `api-lifecycle` job | `middleware/data/matrix_tools_ref`（不可变 SHA） |
| data | 1 | 13 | **v0.28.0**（2026-12-08） | `data/.github/workflows/ci.yml` 的 `api-lifecycle` job | `data/data/matrix_tools_ref`（不可变 SHA） |

> 消费方数为 2026-12-08 audit 实测，随消费方漂移——引用前重跑 audit，勿照抄本表。

### 接入的共同范式（照抄这三条，别再各自发明）

1. **声明面在本仓**：`api-lifecycle.yaml`（逐包 level + reason + since）、
   各生产包 package doc 里的 `// 生命周期: <级别>` 标记、`docs/api-compat.md` 承诺表
   （字段语义单源见 [`api-lifecycle-guide.md`](api-lifecycle-guide.md)，各仓只引用不重述）；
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

## 未接入（9）

按**消费面大小**排优先级（消费面 = 对外承诺面；消费方为零的模块承诺面不存在，
排在最后而不是不排——「有外部消费面的模块必须有承诺面」是这条纪律的核心）。

| 批次 | 模块 | 跨 org 消费方 | 生产包数 |
|---|---|---|---|
| 第二批（收尾） | tracing | 6 | 3（根模块；gormotel/redisotel 嵌套接入时各自成册另计） |
| 第三批 | hertz | 4 | 12（根模块；另有 crudh/validatorh/redischeck/render/hertzotel/hertztracer 6 个嵌套各自成册） |
| 第三批 | gormx | 4 | 10 |
| 第三批 | kitex | 3 | 11（根模块；另有 istio/kitexotel/nacosgov/thrift2openapi 4 个嵌套各自成册） |
| 第三批 | network | 3 | 7 |
| 第三批 | redisx | 3 | 8 |
| 第四批 | authx | 2 | 10 |
| 第四批 | workflow | 2 | 1（根包单包） |
| 第四批 | nns | 1 | 4（根模块；nacos 嵌套接入时各自成册另计） |

## 批次划分的理由

- **第一批（concurrency + logx）**：消费方最多的两个（接入时实测 23 + 18），也是公开面最大的两个。
  logx 额外承担了「嵌套模块边界」的前置工作（门禁扩展在 matrix-tools v0.5.0）。✅ 已完成。
- **第二批（core + metrics + bootstrap + registry + middleware）**：✅ 已完成
  （2026-12-06 ~ 12-08；原第四批的 data 亦提前随 v0.28.0 接入）；**tracing 为本批收尾**。
- **第三批**：hertz / gormx / kitex / network / redisx，按消费方数递减。hertz 根模块外的
  嵌套成册工作量最大（6 个嵌套模块）但消费方只有 4 ⇒ 工作量在第三批——
  **承诺面按消费方排，工作量只作参考**。
- **第四批**：消费方 ≤ 2 的模块（authx / workflow / nns）。

## 定级不拍脑袋（接入时的两把尺）

逐包核**实测跨 org 消费方** + **历史 breaking 次数**两把尺，两个数都写进清单的 `reason`：

- 消费方为零 ⇒ 一律 `Experimental`（「已上架待取货」的件先标明不承诺兼容，
  有下游接手时再转 Stable）；
- 消费面广且判据面已定型（破坏性变更已完成对外公告、此后未再动判据面）⇒ `Stable`。

## 单源口径书与 compat-doc 一致性校验

三档级别定义、breaking 边界、`since` 复算公式、嵌套模块边界规则与 `symbols:`
退役纪律的**单一裁决口径**收口在单源口径书
[`docs/api-lifecycle-guide.md`](api-lifecycle-guide.md)（matrix-tools#409）。
各仓 `api-lifecycle.yaml` 头部与 `docs/api-compat.md` 直接引用该页，
不再各自重述或重新发明字段语义（引用模板见口径书第六节）。

门禁支持可选开关 `--check-compat-doc`：校验 `api-lifecycle.yaml` 与该仓
`docs/api-compat.md` 承诺表逐条一致（包集合 / level / since；嵌套模块自动向上
查找仓根 `docs/api-compat.md`，多模块仓表格加「模块」列）。新接入的仓建议
随 CI 一并开启——标准表格式与正反示例见口径书第五节。

## 门禁怎么才算有牙齿（别只写清单不接门禁）

每批接入必须能自证「故意新增一个未登记的生产包 ⇒ 门禁红」——否则是空跑。
concurrency 首批的实测：新增未登记包 `probe/` ⇒ 退出码 1，点名「生产包未登记进 api-lifecycle.yaml」，
清理后复绿。

## 相关

- #392：`api_lifecycle_gate.py` 通用化（不再硬编码 pkg 的 module 路径）
- #397：本单（清单分批接入 + 本台账）
- #398：判据源改用 `data/matrix_tools_ref` 不可变 SHA 范式
- #409：嵌套模块两处休眠红/绿路径修复 + 单源口径书（`docs/api-lifecycle-guide.md`）
