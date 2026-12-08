# API 生命周期口径书（单源规范）

> 本文档是 oekit 矩阵 `api-lifecycle.yaml`、包注释 `// 生命周期: <级别>` 标记、
> 各仓 `docs/api-compat.md` 与门禁脚本 `scripts/api_lifecycle_gate.py` 的**单一裁决口径**
> （matrix-tools#409）。各模块仓的清单头部与 `docs/api-compat.md` 应直接引用本页，
> 不再各自重述或重新发明字段语义。

## 一、三档级别与 breaking 定义

```
breaking = 改已有导出符号的签名 / 改可观测语义 / 改默认值 / 删导出符号
```

不算 breaking（additive 允许）：新增导出符号、新增接口方法且给零值默认实现、
新增错误值、不改变可观测行为的内部重写或性能优化、向文档已声明语义收敛的 bug 修复。

| 级别 | 承诺边界 | 演进纪律 |
|---|---|---|
| **Stable** | 同一 minor 线内只允许 additive | 跨 minor 需要破坏性变更时，先降级为 `Experimental` 并在 CHANGELOG 公告后再改（降级是承诺兑现方式，直接改才是违约） |
| **Experimental** | 不承诺兼容，可随时改、删、拆 | 适用于零生产下游、`internal/` 内部件、测试辅助件与接口尚未定型的包 |
| **Deprecated** | 本身仍按 Stable 兼容 | 必须给真实存在的 `replacement`；删除只发生在 minor 版本边界且 CHANGELOG 标注 BREAKING |

定级核两把尺（两个事实均写入 `reason`）：**实测下游生产消费方计数** + **历史 breaking 与判据成熟度**。
生产消费方为零的包默认标 `Experimental`。

## 二、`since` 字段单一复算公式

2026-12-08 台账审计发现跨仓 `since` 曾出现三种互相打架的风味（「包首次落地 tag」/
「首次成册当时版」/「最后 breaking 后的下一发布版」），且部分仓的 `api-lifecycle.yaml`
与 `docs/api-compat.md` 表格自相矛盾。自本口径起全矩阵收敛为**唯一公式**：

> **`since` = 当前级别承诺的起点 = 该包最后一次已公告 breaking 之后的下一个已发布版本；若该包自落地以来从未有过 breaking，则取该包首次落地的已发布版本。**

口径细则：

1. **版本线归属**：根模块按顶层 `vX.Y.Z` 算；嵌套模块 `<rel>` 按 `<rel>/vX.Y.Z` 算，
   写入 `api-lifecycle.yaml` 时剥去前缀记 `vX.Y.Z`（例如 `nacos/v0.3.28` 记 `v0.3.28`）。
2. **级别变更**：包从 `Experimental` 晋升为 `Stable` 或从 `Stable` 降级为 `Experimental` 时，
   `since` 更新为**新级别生效的发布版本**。
3. **两文件同源**：`api-lifecycle.yaml` 与 `docs/api-compat.md` 承诺表中的 `level`、`since`
   必须逐条一致（见下方 `--check-compat-doc` 校验）。

### 可复算命令

```sh
# 1) 查包首次落地的已发布 tag（根模块：PREFIX=""；嵌套模块如 nacos：PREFIX="nacos/"）
PREFIX=""          # 嵌套模块改为 "nacos/" 或 "transport/hertzbridge/"
PKG_DIR="config"   # 根包填 "."
sha=$(git log --diff-filter=A --format=%H -- "$PKG_DIR" | tail -1)
git tag --contains "$sha" --sort=v:refname \
  | grep -E "^${PREFIX}v[0-9]+\.[0-9]+\.[0-9]+$" | head -1

# 2) 若该包在 CHANGELOG 中存在已公告的最后一次 breaking 版本 LAST_BREAKING（如 v0.15.0），
#    取其之后的下一个已发布版本作为 since：
LAST_BREAKING="${PREFIX}v0.15.0"
git tag --list --sort=v:refname \
  | grep -E "^${PREFIX}v[0-9]+\.[0-9]+\.[0-9]+$" \
  | awk -v b="$LAST_BREAKING" 'found { print; exit } $0 == b { found=1 }'
```

若 `LAST_BREAKING` 已是当前最新已发布 tag（尚未发下一版），则在发版落地时将 `since` 记为该新版本号；
写入 `api-lifecycle.yaml` 时统一去掉 `${PREFIX}` 前缀，只留 `vX.Y.Z`。

## 三、嵌套模块边界规则

自带 `go.mod` 的子目录（如 `bootstrap/nacos`、`core/transport/hertzbridge`）是**独立 Go 模块**：
独立 module 路径、独立 `<rel>/vX.Y.Z` tag 线、独立发版节奏。

- **独立成册**：父模块 `api-lifecycle.yaml` 不收嵌套模块的包，嵌套模块在各自目录维护自己的 `api-lifecycle.yaml`，CI 对每个模块各调用一次门禁。
- **双扫描同边界**：`api_lifecycle_gate.py` 的包发现（`discover_packages`）与 `// Deprecated:` 扫描（`scan_deprecated_symbols`）共享同一嵌套截断逻辑，遇到非根子目录的 `go.mod` 即停止深入——嵌套模块内的 `// Deprecated:` 只归嵌套模块清单管，绝不越界红到父模块。
- **独立版本线**：`latest_top_tag` 根据 `--repo` 相对 `git rev-parse --show-toplevel` 的子路径 `<rel>` 选择版本线：
  - 仓根（`rel == "."`）：只认顶层 `vX.Y.Z`；
  - 嵌套模块（`rel != "."`）：只认 `<rel>/vX.Y.Z` 并剥去前缀比较 semver；若无对应嵌套 tag 返回缺失错误（判不了 ≠ 通过），**绝不回退到父模块 tag**。

## 四、符号级退役登记（`symbols:` + `// Deprecated:`）

生产源码中凡出现紧邻导出声明的 `// Deprecated:` 注释，必须在所属模块的 `api-lifecycle.yaml`
`symbols:` 段登记四件套（门禁双向判差，缺一即红）：

| 字段 | 口径 |
|---|---|
| `pkg` + `symbol` | 包相对路径（根包写 `.`）与导出符号名 |
| `since` | `// Deprecated:` 标记首次发布的版本（本模块版本线 `vX.Y.Z`） |
| `remove` | **承诺删除的最晚版本**（本模块版本线 `vX.Y.Z`，必填且不得早于 `since`） |
| `reason` | 退役理由与迁移成本说明（必填） |
| `replacement` | 本模块符号 `<selfModule>[/<pkg>].<Exported>` 或标准库 `stdlib:<pkg>.<Exported>` |

**到期门禁**：当前模块版本线最新 tag `≥ remove` 且符号仍在源码中 ⇒ 门禁判红。
唯一合法退出路径是**删除符号并同步移除 `symbols:` 条目**（走 BREAKING + CHANGELOG），不允许只改大 `remove` 续期。

## 五、门禁运行与 `docs/api-compat.md` 一致性校验

```sh
# 根模块与嵌套模块分别跑门禁（判据源钉在各仓 data/matrix_tools_ref 的 40 位 SHA）
python3 scripts/api_lifecycle_gate.py --repo <模块目录>

# 可选开启 api-lifecycle.yaml ↔ docs/api-compat.md 承诺表一致性校验
# （校验包集合、level 与 since；嵌套模块会自动向上查找仓根 docs/api-compat.md）
python3 scripts/api_lifecycle_gate.py --repo <模块目录> --check-compat-doc
```

`--check-compat-doc` 识别两种标准 Markdown 承诺表（列头含 `包`、`级别`、`since`，多模块仓加 `模块` 列）：

```markdown
<!-- 单模块仓 -->
| 包 | 级别 | since | 说明 |
|---|---|---|---|
| `.`（根包） | Stable | v0.29.0 | ... |

<!-- 多模块仓（推荐：显式列明模块名，根模块写「根模块」，嵌套模块写相对路径） -->
| 模块 | 包 | 级别 | since | 说明 |
|---|---|---|---|---|
| 根模块 | `.` | Stable | v0.5.0 | ... |
| nacos | `.` | Stable | v0.5.0 | ... |
```

## 六、各仓引用模板

在各仓 `api-lifecycle.yaml` 头部与 `docs/api-compat.md` 开头加入引用即可，无需逐仓重复完整定义：

```yaml
# 口径单源见 oekit/matrix-tools/docs/api-lifecycle-guide.md
# （三档分级、breaking 定义、since 复算公式、嵌套模块边界与 symbols remove 纪律）。
```
