# Changelog — oekit/matrix-tools

oekit 模块矩阵的自动化工具：生成器 + 全量审计 + 定时巡检。
本仓此前无版本化（工具仓，随用随改）；v0.1.0 起建立版本记录，
以便回执类流程能指向「哪个版本落地了哪次变更」。

## [v0.9.0] — 2026-12-24

v0.8.0 以来的发版链/门禁/审计工具大版本（76 个 feat/fix）：

**发版链（release_train / gen_releases / gen_matrix_go）**
- 检查面 G：打 tag 的模块 require 必须是最新已发布版本（#212）——地板旧值焊进发布产物的堵法
- 检查面 I 的 timeline 取数恒 404 修复——#318 祖先检查此前一直在空跑假绿
- 嵌套模块发版全套修复：无独立 CHANGELOG 仓形态（logx）、嵌套回执读根面（#208/#214）、多段嵌套提示错（#216）、写回门禁 --all 覆盖嵌套（假干净）
- 远端 tag 读取加重试（网络抖动不再打死发版后置链）；gen_releases 无 CHANGELOG 仓回退不崩
- BOM 生成器 Go 地板取不到就报错不兜底假地板（#100）；GitHub Release 对账/回填 + 重渲染工具（#213）
- CHANGELOG 门禁预校验必须在所属仓目录跑；快照豁免名单登记 7 个手动 tag

**门禁与 breaking 索引**
- breakingIndex 补信号：独立 **BREAKING** 标记行、路径级移除（refactor 段真 breaking）、信号 G「死路径」客观判据 + oracle 门禁
- API 生命周期门禁补 replacement 符号存在性校验；跨 org 地板覆盖 yi-nology + 私有仓兜底
- 地板类断言落到 git 对象层逐字节核验（CHANGELOG 地板声称不再能假发布）

**审计与 DESC 口径**
- pkg 子包口径四轮追平（31→33 合 1：distlock/reflectx/seqgate/procx）+「N 合 1」数字改由 DESC 派生（写死数字两轮没跟上）
- count_units 排除 tests 目录（38 vs 37 口径分裂根因）；发版单元 31→32（伞仓独立计）；嵌套模块版本行改由 git tag 推导
- DESC seqgate 子句追平 kernel#724（「逐字不变」已被 pkg#770 推翻，#776）

**流程工具化**
- 全 org 铺开 PR 流程（main 禁直推）+ pr_flow.py 收口
- 迭代流程工具化：并行会话协调 + 发版收尾一条命令 + 波次/地板/关单自动化
- 归属校验降级为非阻塞提示（实测判据不成立）；consumer 探针按模块前缀比 + 嵌套排除任意深度

## [v0.8.0] — 2026-12-12

- fix(desc): pkg 子包口径 40→41 合 1——seqgate 新增（pkg#766）
  pkg v0.80.0 把 seqgate 收进公开子包清单（40→41），matrix.py 的 DESC 随之更新
  （包名清单补 seqgate、说明段补 seqgate 释义），产物 skills/oekit/{modules.md,pkg.md}
  一并重生成。口径与物理事实一致：干净克隆下 subpkg_claims.truth() 读 pkg 仓
  算出 actual_n=41（seqgate 在列）。站点侧同步（oekit/oekit.github.io#373）：
  站点文案对齐到 41 合 1，并把 data/matrix_tools_ref 钉到本版的提交。

## [v0.7.0] — 2026-12-09

- fix(desc): pkg 子包口径 39→40 合 1——envx 新增（pkg#722）
  pkg v0.76.0 把 envx 收进公开子包清单（39→40），matrix.py 的 DESC 随之更新
  （包名清单补 envx、说明段补 envx 释义），产物 skills/oekit/{modules.md,pkg.md}
  一并重生成。口径与物理事实一致：干净克隆下 subpkg_claims.truth() 读 pkg 仓
  算出 actual_n=40（envx 在列）。站点侧同步（oekit/oekit.github.io#361）：
  站点文案与 versions.json 对齐到 40 合 1，并把 data/matrix_tools_ref 钉到
  本版的提交。
- fix(gate): 豁免 k8s:v0.3.5 tag 快照缺段（先打后补，oekit/k8s#206/#207）
  k8s v0.3.5 的发布顺序是「先打 tag、后补版本节」⇒ tag 快照的 CHANGELOG
  顶部停在 v0.3.4 ⇒ 快照面缺段是**永久事实**（tag 不可变）。按既有口径走
  HISTORIC_SNAPSHOT_EXEMPT 名单（名单只增不减，先例 pkg:v0.58.2 /
  core:v0.13.2 / data:v0.20.5），不删 tag、不重打 tag。
- chore(gate): 根模块第三方依赖基线补 tracing 的 otel/metric
  tracing/hookotel/recorder.go 用到 go.opentelemetry.io/otel/metric，属根定位
  必需；同仓根模块已登记 13 项同族 otel require，拆成嵌套模块会与已登记口径
  分裂。连带重生成 skills 产物。
- docs: api-lifecycle 台账收口至 18/18 有跨 org 消费方模块全接入（39 份清单）
- docs: README 脚本清单与 MATRIX_BASE 口径更新；api-lifecycle 台账推进到
  9 模块/18 份清单
- fix(gate): 修复 api-lifecycle 嵌套模块 Deprecated 越界与 tag 版本线读取，
  补单源口径书（#409）
- fix(selftest): 变异自证的时间竞争假红 ⇒ 用例14 不再拿秒级收口时刻做逐字节
  比对（#407）
- fix(audit): consumer/scenario/compat 的 | tee 开 pipefail，退出码不再被吞
  （#404）（#405）

## [v0.6.0] — 2026-12-06

- fix(#402): 地板断言门禁读已发布 Release 正文**不翻页** ⇒ **75 个发布面从未被扫**，而报告末行仍宣称「结论覆盖全体，不是子集上的 0」——`floor_claim_check.py` 读 `repos/oekit/<repo>/releases?per_page=100` 只取 REST 第一页（单页上限 100 ⇒ 伞仓 oekit 158 个 release、pkg 114 个、bootstrap 103 个，最老的那批永远取不到；**同仓另一处消费方 `gen_releases.py` 早就用 `--paginate` 修过同一个坑**）。改为**显式翻页**取数（`_release_pages`：逐页取到尾页不满一页为止；触顶 50 页则标「可能截断」），并把**覆盖面自述**接到截断上（`coverage_statement()`：未扫描的仓 / Release 取数触顶 / Release 读不到 任一成立 ⇒ 一律说「**未覆盖全体**」；触顶直接**判红**，不许拿子集冒充全体）。新增离线自测 M16（两页 100+7 必须合并成 107 条）/ M17（触顶必须被标成可能截断）/ M18（覆盖面自述对截断与读不到敏感）+ 变异自证（退回只取第一页 ⇒ M16/M17 **精确**转红）。实跑：pkg 的 Release 正文面由 100 → 113（旧实现只到第一页）

## [v0.5.0] — 2026-12-06

- feat(#397): api-lifecycle 门禁支持**根包与嵌套模块边界**——`discover_packages` 纳入根包 `.`（此前 `rel == "."` 被 continue 掉 ⇒ 一个 Go 模块的根目录本身就是一个包，从没进过覆盖面；而根包往往是消费面最大的那个——实测 logx 根包 31 个跨 org 消费仓、339 处 import，承诺面最大的那半边没承诺）；自带 go.mod 的嵌套模块不再计入本模块（Go 的嵌套模块规则决定父模块的 import 图到不了它们 ⇒ 混算等于把嵌套模块的承诺算到父模块头上）；`split_replacement` 支持根包符号（import 路径 == module 路径时 rel 为空串）。这是 logx 接入的前置
- test(#397): `api_lifecycle_gate_selftest.py` 补「根包+嵌套模块边界判绿」+ 变异自证「根包漏登记 ⇒ 判红」两条用例
- fix(#318): **检查面 I 的 timeline 取数恒 404 ⇒ 祖先检查一直在空跑假绿**——`release_train.issue_fix_prs` 用 `gh api ... -F per_page=100` 读 issue timeline，而 `gh api` 见到 `-F` 会把请求**转成 POST**，GitHub 的 timeline 端点只收 GET ⇒ 每次 404 ⇒ 取数恒空 ⇒ 判定逻辑永远走「定位不到引用它的 PR ⇒ 跳过祖先校验」分支 ⇒ **#318 的「修复必须是待打 tag 的祖先」从未生效**。改用 URL 查询串；实测修复后 `matrix-tools#395` 能检出引用 PR #400（此前恒 []）。①–⑨ 自测全部 stub 掉 `issue_fix_prs`（只验判定逻辑、不验取数形态）⇒ 自测照样全绿，故新增**运行时捕获**形态断言 ⑩（带 per_page=100 / 不得出现 `-F`）+ 变异自证 M3（取数退回 `-F` ⇒ 断言 ⑩ 必须转红）
- docs(#397): 补 API 生命周期清单「**已接入 / 未接入**」台账（`docs/api-lifecycle-rollout.md`）——#397 的缺口口径「17/18」在 audit 里是「⚠ 可见不阻塞」，缺口只会被报出来不会被消掉 ⇒ 数字没有收敛路径时它只是一个每次重报的常量；台账给出可追踪的收敛路径（已接入 3：pkg / concurrency v0.43.2 / logx；未接入 15 按消费面大小排第二/三/四批），并写明共同范式三条与「嵌套模块单独成册」的教训

## [v0.4.0] — 2026-12-06

- fix(#395): 棘轮基线残留 6 条清理——`scripts/root_dep_baseline.json` 删 hertz 5 条（bytedance/gopkg、hertz-contrib/obs-opentelemetry/tracing、hertz-contrib/tracer、opentracing/opentracing-go、vmihailenco/msgpack/v5）+ kitex 1 条（nacos-group/nacos-sdk-go/v2）。这 6 条登记着**远端根 go.mod 里已不存在**的依赖 ⇒ 那些本该被棘轮拦下的重依赖**加回根 go.mod 不判红**（实测：加回 msgpack/opentracing/nacos 三条 ⇒ new=[] rc=0；对照组加回 uuid ⇒ rc=1 ⇒ 夹具有牙齿，是基线残留构成永久豁免）。hertz#430 / kitex#376 两张挂账单的工作早已闭环，**豁免面没闭环**
- feat(#395): 残留从「只 ⚠」升级为**可判红**的面——`root_dep_gate` 新增观察期（`STALE_GRACE_DAYS=14`，基线可写 `stale_grace_days` 覆盖）：残留条目留在基线里 = 那些重依赖被永久豁免 ⇒ 燃尽即删，超期不删即红。此前 `stale` 只进报告不进退出码（脚本 `:196` 判据 `1 if (unreadable or new) else 0`）⇒ 提案 2 落地
- fix(#395): 首次发现日的来源改为**可推导**——`stale_first_seen()` 优先读基线 `stale_since` 手工登记，缺省则用 `git log -S<模块> -- go.mod` 推**根 go.mod 移除该依赖的提交日**。此前「未登记 ⇒ 从今天起算」= 观察期**永远不触发**（判据没有牙齿）；现在读不到才落 `stale_undetermined`（明确标注「未核对」，不静默放过、也不假红）
- fix(#395): `stale_overdue` **接进审计退出码**——`audit.py` 此前只把 `unreadable`/`new` 收进 issues，残留超期仅打印 ⇒ 「有牙齿」的判据在真实链路上**接不进门禁**（判据写了但门禁不红 = 没有牙齿）。判红项改走单一出口 `root_dep_gate.audit_issues()`
- fix(#395): `root_dep_gate` 的 standalone 跑法改为**按归属**取仓（`matrix_scope.canonical_matrix_dirs`）——共享多 org 工作区下逐目录扫会把外来克隆的第三方依赖全判成新增（实测 200+ 条假红）
- test(#395): `root_dep_gate_selftest.py` 扩到 T1–T16（新增 T10–T13 残留观察期三态 + 变异自证、T14 首次发现日 git 推导、T15/T16 `audit_issues` 单出口 + 变异自证），实跑 26 项全绿
- fix(#396): audit 站点口径面的**归属过滤**——新增 `scripts/matrix_scope.py`（归属判定的单源）：按 origin 判定「哪些仓属于 oekit 矩阵域」，外来 org 克隆（oagentkit 13 仓 / yi-nology 若干）与读不到 origin 的第三方 tarball **不进计数、不判幽灵根**；**本 org 未登记的目录仍判红**（过滤只放过外来 org，不放过真幽灵）；改名前残留克隆（kitx → authx）按 `KNOWN_STALE_CLONES` 归现名并按现名去重。此前 `gen_tables.count_units` 与 `verify_site_copy.check_ghost_roots` 把 `MATRIX_BASE` 整个目录当矩阵目录用 ⇒ 共享工作区本地必红 30 项假漂移（11 项站点计数 + 19 项幽灵根），而 CI 只 clone 矩阵仓 ⇒ **同一份真相两种环境两个结论**
- fix(#396): 无 origin 目录（第三方 Gitea tarball，如 `bianque`）改按 `go.mod` 的 `module` 行判归属——提案 2 点明的已知缺口（不能按 origin 判，否则被误判成幽灵根）
- test(#396): 新增 `scripts/matrix_scope_selftest.py`（S1–S12 + 2 条变异自证，含真幽灵夹具仍判红、外来 org 不红、改名前克隆归现名、`canonical_matrix_dirs` 三态），接线进 `audit.yml` selftest job
- fix(#399): 站点「N 合 1」声明的**兜底归属**——`verify_site_copy.check_subpackage_counts` 在「同行无模块提及」且**全文范围内只有一个模块声明了「N 合 1」**时，把该声明归给唯一候选模块并纳入校验；候选不唯一时自动退回「未判定」（只记账不判红，猜错比不判更糟）。此前 `README.md:54` 的「39 合 1」（代码块注释行）永远不受保护——变异自证坐实：改成 41 仍 rc=0（假绿），而同行有 `[pkg]` 提及的第 49 行改成 41 ⇒ rc=1
- test(#399): `verify_site_copy_selftest.py` 改 V10 语义（候选不唯一时才不判红）+ 新增 V11a/V11b/V11c + M3 变异自证
## [v0.3.0] — 2026-11-23

- feat: 子包口径的**提取层**（`scripts/subpkg_claims.py`）——「某模块有多少公开子包」这件事**只算一次**：DESC 声明面 + 仓内真实目录两路合成「数字 + 出处」；判定层（`desc_count_selftest.py` / `verify_site_copy.py`）只比对、不自己算 ⇒ 两张脸不可能各算各的（与 oagentkit 侧同形）
- feat: 站点手写面的「N 合 1」包数判据（`verify_site_copy.check_subpackage_counts`）——站点 CI 只有 VitePress 构建 + 死链检查，`llms.txt` / `docs/guide/*.md` 里的「pkg 38 合 1」过期**无人拦**（原判据只管模块规模 24/12/37 与集合，不管每模块包数）；本判据接进 `audit.py` 的站点面（CI 跑得到），站点仓自己的 Content gate 也会 checkout matrix-tools 跑它
- feat: 归属判定按**区间间隙**取最近的模块提及——站点一行常有多个模块（能力层表格行 pkg · concurrency · core · kitx），按起点算会把 pkg 的声明归给 concurrency（实测踩过）
- fix: 未归属的「N 合 1」（同行无模块提及，如代码块注释）**只记账不判红**——主语不确定时判红是**假红**（本仓既有判据对泛用行文也是「跳过而非误报」），但**不许静默**：照样列进报告
- test: `verify_site_copy_selftest.py` 补 V8/V9/V10 三条用例 + 第二条变异自证（短路「数字 ≠ 事实」分支 ⇒ V8b 必须从红转绿，证明它真在比数字）
- test: `desc_count_selftest.py` 改用提取层，变异自证迁到提取层模块（**变异对象与实现同处一处**，否则变异改的是副本、判据没被变异到）
- 实证：新判据上线即抓出**站点真实存量漂移**——`oekit.github.io` README 的能力层表格行与快速开始注释仍写「23 合 1」（实际 38）⇒ 站点 PR #256 修复（**判据的第一个真实猎物**）

## [v0.2.9] — 2026-11-14

- fix: 伪版本 require 正则接受 Go 伪版本形态（#306）——`vX.Y.Z-0.<时间戳>-<sha>` 对矩阵表/地板门禁/align_floors 不再隐身（hertz→core 现场实证），`strip_pseudo` 保守比较口径
- fix: `verify_version_line` 多层嵌套 tag 解析（#305）——kitexotel 4 层/thrift2openapi 2 层版本线进倒挂判定（18 枚 tag 不再失明）
- fix: `ledger_write` PR 判别走 REST 面 `has("pull_request")`（#308）——`gh issue view --json isPullRequest` 字段不存在致 fail-closed 全阻断，selftest stub 按真实 gh 字段清单
- fix: `handoff` open PR 字段集改真 gh 支持面（#309）——`headRefName` 死档删除，分支提示不再静默全灭
- fix: `flake_scan` git 前置逐条查 returncode + 读 in-flight 登记（#313）——陈旧/错分支测试结果不再冠以「全矩阵扫描」进报告
- feat: `release_train` 检查面 I（#318）——`--issue` 绑定修复必须是待打 tag 祖先（timertask#217 prewrite→tag→等合入声称劈叉在上游拦截），REST timeline 定位引用 PR（不走 search 索引）
- feat: `release_train` lint 版本 preflight（oagentkit/matrix-tools#212 同源）——本机 golangci-lint ≠ CI default 即 fail-loud；版本检测裸 `version`+正则（`--format` 在 v2.x CLI 不存在会静默失效）
- feat: `emit_consumer_upgrade` 下游升级命令生成器（#271）——下游消费方 oekit 地板升级命令单行输出
- fix: audit 残留引用判据带 `github.com/` 前缀——裸 org 名不再误伤注释事实陈述
- docs: pkg DESC 31→33 合 1（distlock/reflectx 收编，#316）+ GO_FLOOR_BASE_MAX 1.24→1.26（#307）+ 架构图/svg/模块表随真相源重渲染（伞仓 #193/#194、站点 #223）

## [v0.2.8] — 2026-11-12

- feat: AI 入口 skill 体系（PR #302）——`skills/oekit` 场景选型表（34 场景 × 组合提示 × 红线：限流进程内 vs 分布式、锁 redisx/etcdx 同形互换、配置 core/pkg 分工等跨模块判据单点化）+ `skills/oekit-release`、`oekit-sweep` 流程 skill（release_train / issue_sweep 程序化教训提炼）+ Makefile `install-skills` 用户级软链
- feat: `scripts/rules.py` 硬规则速览单源——自 gen_agents BODY 字节级提取（旧 BODY 逐字节比对相等），gen_agents 冷启动模板与 skill 红线同源；存量仓 AGENTS.md 不受影响（gen_agents 仅冷启动）
- feat: `scripts/gen_skill.py` 渲染器——skill 四件（SKILL/rules/modules/pkg）+ `--site` 站点《选型速查》指南同源渲染（site#196）+ `--check` 漂移比对 + 写入型生成器干净树守卫；`gen_skill_selftest.py` 接线 audit.yml
- feat: audit 新门禁六项——渲染新鲜度（重渲染比对）/ 场景表 mods 死键 / LAYERS 恰好覆盖 MODULES / pkg 速查目录死键 / 兄弟 skill frontmatter 一致性 / 站点 selection.md 新鲜度；站点指南清单补 `selection`

## [v0.2.7] — 2026-11-11

- fix: changelog 文案 lint 空括号判据锚定占位形态——Go 方法名后缀 `Err()`/`Strict()`/`Close()` 空括号不再误报（#286）

- fix: gen_matrix_go 幽灵/误打 tag 跳过——嵌套 tag 落点缺该模块 go.mod 时不再把整个 BOM 生成卡死（#294）：`tag_has_gomod` 判据 + `select_nested_tags` 抽取，幽灵 tag（#290 事故形态：`workflow:v0.2.12`、`tracing:redis/v0.2.19`——别仓的 tag 被打到本仓、落点根本没有那个模块）跳过并告警、不标记 seen、同子路径继续回退更老的真发版点；tag 未 fetch 到仍不下结论（#79「读不到≠没有」），#100「取不到地板绝不兜底」契约原样保留（跳过不是兜底：幽灵 tag 本来就不是有效数据点，选它才是把假数据写进产物）。selftest 新增 G1（纯幽灵子路径不进 BOM）/ G2（幽灵与真 tag 并存取真）/ G3（缺 tag 不下结论）+ 变异体「幽灵 tag 不跳过」精确转红 {G1,G2}（变异自证 6/6）

- fix: 同族误报一并锚定（#289）：`recover()`/`min()` 等无参函数名后缀空括号同样不判残缺（实测 4 tag 全假阳性），独立占位空括号（含半角带空白形态）照拦；与 #286 合并成同一判据（后视排除标识符/成员访问收尾），回归钉 I4e/I4e2/I4f/I4g 四向

- fix: release_train apidiff 检查面 H 的 changelog_section 三参显式 None（#291）——两参调用判 BREAKING 标注必 TypeError，#270 的实现陷在「要么崩、要么 skip」两态，门禁从未产出过一次真实判定；自测 A8/A8b 钉调用形状

- fix: BREAKING 标注判据统一到 gen_versions.has_breaking_annotation 单一判据源（#292：段标题/顶格粗体/条目加粗前缀三形态，case-insensitive）——此前 apidiff 裸 search 被「无破坏性变更」等无关字样假豁免、全小写 breaking 假红，三口径分裂

- fix: land_generator_change 三重缺陷收口（#293）——advisory 键不再被 PRODUCTS 守卫拒（默认运行即崩的存量）、advisory 触发面取消 diff 过滤（矩阵事实输入变更无旁路）、check 模式 todo/advisory 任一非空统一非零退出（原退出码倒挂）

- chore: 幽灵 tag/抢跑 tag 豁免登记进 HISTORIC_SNAPSHOT_EXEMPT（#290 事故四例 + nns#126-#129 收口）：`workflow:v0.2.12`、`tracing:redis/v0.2.19`、`data:v0.21.0`、`workflow:v0.10.1`、`nns:v0.6.0`——tag 快照不可变走名单口径，各条带事故/收口注释

- chore: workflow v0.2.12 发布序列倒挂登记进 version_line_known.json（#290 旁支：误贴 tag 被接受为最新，版本行判据不判倒挂）

- fix(matrix): DESC 真相源全口径 31 合 1（pkg 的 config/tarx/resumable 收口段 + k8s 失权语义回填）——README/AGENTS 文案统一由 gen_tables/refresh_agents_desc 派生，doc_wave 精简版措辞废弃

- fix: gen_matrix_go classify_check 消息取判定行（本 PR 顺手修）——audit 拼 stdout+stderr 后取最后一行被 stderr 过程告警顶掉，真因「BOM 陈旧」被吞、排查方向被指去 #290；过滤 `[gen_matrix_go]` 告警 + 剥行首判定符，A7 补回归

- ci: issue_sweep 自测接线进 audit.yml selftest job（#260 接线门禁——吸收 #278 工具面时漏接）

关联问题单：matrix-tools#286 #289 #290 #291 #292 #293 #294。

## [v0.2.6] — 2026-11-10

- fix: doc_wave 退出码语义——单仓失败记录后继续跑完（半更新消灭），失败/受影响却一无所成 ⇒ 退出码 1（#275）
- fix: land_generator_change 登记 tables/version-lines/agents-desc 三类 advisory 产物——「无产物待落地」绿灯只在 doc_wave --plan 归零后给出，否则落地顺序指引 + 退出码 1（#276）
- fix: ledger --issue 的 repo 段允许前导点——oekit/.github 等特殊仓名的 issue 可入账，. 与 .. 路径形态仍拒绝（#280）
- fix: verify_site_copy/gen_tables 口径表过期数字（7/32、11/36 互不一致）统一 12/37 并标注真相源 release_unit_count()（#279）

## [v0.2.5] — 2026-11-10

- fix: audit 版本事实源默认读**远端** tag + 本地 tag 陈旧比对（#269）——`git fetch origin main` 不更新 tag 的历次假红从源头消除；handoff 同步动作补 `--tags --prune`
- feat: reverse_floors.py 反向依赖地板核查（#267）——「谁依赖我」：跨 org 消费方 go.mod require vs 本侧远端最新，按**集合**判定落后；404/读不到/登记过期三口径分立；audit 以 ⚠ 可见不阻塞；release_train 收尾提示核查下游（#267 的④）
- fix: 台账写入器 org 全键化 `org/repo#N`——记错 org 不再静默落账（#268）；`gh issue view` 读 `isPullRequest` ⇒ PR 一律拒绝记成 issue；`--org` 与串里 org 冲突显式报错；新增 `--amend-issue` 主语修正通道；收口复核加键-org 一致性与 PR 主语形态自查；release-only 键同步全键化 `（发版）org/repo@tag`
- feat: release_train 检查面 H——apidiff 相邻 tag API 面对比（#270）：导出面有不兼容变更而版本节无 BREAKING 标注 ⇒ 红；`--skip-apidiff "理由"` 逃生；判定核自测含双实弹形态与变异自证
- feat: reverse_floors `--emit <go.mod>` 下游消费方精确 `go get` 升级命令（#271，全量钉最新 / `--diff` 只钉落差；tag 读不到不进命令且显式警告）；gen_versions 新增 `verifiedCombos`——伞仓 BOM 最新 tag 的互洽组合（#272）
- fix: audit 阶段5 Release 对账改用 release_repos()（MODULES+伞仓，#273）；gen_releases bom_release_notes 缺省 read_at 补 nested 参数（TypeError 实测 BOM Release 造不出）
- fix: pkg DESC 27→28 合 1 并补 procx（desc_count 存量漂移）；audit 阶段1 预取先过滤本地缺仓（audit_fail_loud 用例1 复绿）
- test: audit_tag_source_selftest / release_train_apidiff_selftest 新增并接线 audit.yml；ledger_write_selftest +5 用例 +4 变异体

## [v0.2.4] — 2026-11-08

### fix: 发版/地板工具链 11 连修（PR #263）+ audit 门禁 9 连修 + DESC 27 合 1（PR #264）

#240 tag 可达性巡检 / #241 align_floors 拒 BOM 仓+require 骤降护栏 / #242 闭合规划器读 main 工作树 /
#243 维护轮 issue 步骤重写 / #245 sumdb 收录窗口退避 / #249 GOTOOLCHAIN 钉面 / #250 嵌套安装行判据 /
#251 BOM 纳入 release_repos / #252 BOM Release 正文渲染 / #257 ledger --summary / #258 --issue 形状校验；
#246 地板判据读 origin/main / #248 GOPROXY 硬设 / #253 站点三产物集合相等 / #254 空跑 fail-loud /
#255 --unit 只判点名 / #259 缺段模板+文案 lint / #260 接线门禁 / #261 proxy 复核 fail-closed。

## [v0.2.3] — 2026-11-08

### feat(audit): BOM 兼容地板门禁（矩阵内+oagentkit 消费方）+ 测试覆盖报警 + gen_agents 治理模板轮

- `check_bom_floor_gate`：各仓每个 go.mod 的 oekit require ≥ oekit/oekit BOM 快照地板；oagentkit 14 仓读远端 go.mod 纳入同一门禁（oekit/oekit#163）
- `warn_test_coverage`：测试/生产文件比 < 0.5 报警不阻断（oekit#157 裁决）
- gen_agents 模板：错误处理降级 / Option 非法值总则 / 超时区间 / ErrKey（matrix-tools#237：oekit#150/#155/#159/#161 裁决）
- tag 快照豁免名单 +5（2026-11-08 发版潮补段窗口）
- `audit_bom_floor_gate_selftest.py`：8 组判据含变异自证，挂进 CI selftest job

## [v0.2.2] — 2026-11-06
- #234：新增 **tag 快照 CHANGELOG 门禁**（`changelog_tag_snapshot_gate.py` + audit 阶段 5.5 + selftest 双模式）——覆盖门禁此前只读 main 分支面：tag 打在 CHANGELOG 提交**之前**时，快照顶部停在上一版，被钉版本完全无文档，而 main 面看起来永远正常（后来补上了）⇒ 逃逸。2026-11-06 抽验实录：oagentkit 系四模块（toolgate v0.12.6 / queue v0.6.6 / tools v0.11.1 / llm v0.19.0）tag 快照 CHANGELOG 顶部段全停在上一版，oekit 系同批四仓均含自身版本段——漏检集中在 oagentkit 系，正是 org 侧覆盖缺口。判据：对每仓「最新顶层 tag + 每嵌套前缀最新 tag」读 **ref=tag 快照**（gh api contents，ghsafe 读层）；顶层 tag 须含 `## [vX.Y.Z]` 段头，嵌套 tag 走「根面 `[sub/vX.Y.Z]` 优先、嵌套文件回退（带前缀/裸版本头均算）」读法（对齐 changelog_section）。退出码契约 0/1/2：读不到=2（判不了 ≠ 通过，audit 侧 gate_unavailable 判红，#79 口径）。selftest：注入读取层 11 用例（逃逸主形态/嵌套三态/无文件/读失败=不可用/无 tag 合法/多前缀全核）+ --mutate 三变异精确转红（只查顶层、字串匹配放水、吞错 fail-open）

首跑即判出 4 项真实漂移（3 项历史逃逸：logx hertzlog/v0.1.0、sink/v0.1.0、data all/v0.1.1——入 `HISTORIC_SNAPSHOT_EXEMPT` 豁免名单（tag 不可删改，名单只许增不许删）；**1 项是当轮发版事故**：nacos/v0.3.11 快照缺段（CHANGELOG 改动的 replace 锚文本与真实段头形态不符静默失效，bootstrap#78 补记收口）——门禁上线即抓住发版流程自己的逃逸，防复发价值当场兑现

关联问题单：matrix-tools#234。

## [v0.2.1] — 2026-11-04
- #231：台账写入器**记不进「无 issue 锚点」的发版** ⇒ 工具仓/umbrella 仓/纯重构类发版永远进不了账

  **为什么这是 patch**：补的是**工具能力缺口**（不改变既有行为、更不是 breaking）⇒ 按 0.x 口径走 patch。

  **现象**：`--issue` 强制 `repo#N` 形态 ⇒ **没有 issue 锚点**的发版（工具仓自身发版、
  umbrella 仓 BOM 发版、纯重构发版）**根本记不进去**。
  实测（2026-11-03）：后台巡检的台账在 hertz v0.8.13 之后**断了 8 次发版**，
  其中 **5 次**（hertz v0.9.0 / matrix-tools v0.1.58 / matrix-tools v0.2.0 /
  oekit v0.1.81 / oekit v0.2.0）**正是无锚点的那类** ⇒ 不是「忘了记」，是**记不进去**。

  **修法**：新增显式通道 `--release-only --repo <repo> --tag <tag>`：
  ① **事实回读不打折**：tag 必须存在 **且** GitHub Release 必须存在
     （tag 推了但 Release 没建 ⇒ 消费方拿不到变更记录 ⇒ 不能记成「已发版」）；
  ② 给了 `--pr` 则 PR 必须已合并；
  ③ 台账键用 `（发版）<repo>@<tag>` ⇒ 与真实 issue 键**不同形态、不撞**；
  ④ **`--run-end` 也复核这类键** —— 旧复核逻辑按 `repo#N` 解析键 ⇒ 解析不出数字 ⇒
     **直接跳过** ⇒「记了没人核」＝白记。

  **另外**：封存保证（已收口轮次不许追加）抽成**公共函数** ⇒ 新旧通道受**同一条**约束；
  同一发版**重复记入被拒绝**（台账幂等）；修正通道也认 `（发版）<repo>@<tag>` 形态的键。

  **自测**：用例 15–23（正常写入 / Release 不存在拒绝 / tag 不存在拒绝 / PR 未合拒绝 /
  **收口复核（Release 消失 ⇒ 报漂移）** / 往已收口轮次追加拒绝 / 缺 `--repo` 拒绝 /
  与 `--issue` 互斥 / 重复记入拒绝）；变异自证 3 → **7** 个，全部**精确**转红
  （新增**调用点级**变异与**键形态**变异）。

## [v0.2.0] — 2026-11-03
- **判据不可用即红**：审计/门禁在「读不到远端 / 推导不出 / 崩了」时从「静默放过」改为判红

  **为什么这是 breaking**：此前多条门禁在判据失效时**照旧判绿** ⇒ 矩阵对下游说谎。
  本版把「判不了」与「通过」严格分开 ⇒ 门禁变严 ⇒ 按 0.x 口径走 minor。

  **① audit 崩溃不再等于「零漂移」**（`.github/workflows/audit.yml` + `scripts/audit.py`）
  审计脚本异常退出时报告是空的 ⇒ CI 的 `grep -c '❌'` 数出 0 ⇒ 门禁判**绿**。
  现在：审计自身崩溃 ⇒ 退出码 **2**（与「有漂移」的 1 区分）⇒ CI 判**红**；
  CI 侧改为**判退出码**（0=通过 / 1=真漂移 / 2=基础设施失败）并加
  `grep -q '✓ 矩阵审计通过'` 兜底；且「审计没跑完」时**不许**把上一轮的真实漂移 issue 关掉。

  **② 三处门禁不可用从只告警改为判红**（`scripts/audit.py`）
  release 对账不可用 / BOM 检查跳过 / llms.txt 标识符判据不可用 ⇒ 原先只 `⚠` 不阻断，
  现在一律计入 issues（口径与既有的 `classify_check` 一致：**判不了 ≠ 通过**）。

  **③ 发版单元门禁：远端读不到 ⇒ 不再整段跳过**（`scripts/verify_release_units.py`）
  原实现里 `remote_roots is None`（远端 tag 读不到）就**跳过完备性核验**，
  注释承诺的「不静默放过」与实现相反 ⇒ 现在一律 fail closed：
  标 `hostUnverifiable` 且**不产出** hostVersion。

  **④ 发版单元门禁：反向差集与 None 判定**（`scripts/verify_release_units.py`）
  产物里有、推导里没有的嵌套模块（因本地 tag 读不到而被 continue 掉）曾被静默放过 ⇒
  现在点名报「未能核验」；`hostVersion`/`latest` 推导为 None 且未标未能核验 ⇒ 判红。

  **⑤ 消费面探针：根模块装不上不再静默放过**（`scripts/consumer_probe.py`）
  24 个根模块里任何一个装不上（代理抖动/网络）时，探针仍打印「✅ 消费面承诺全部成立」⇒
  现在根模块与嵌套模块同一判据：装不上 ⇒ 一律报。

  **⑥ 地板声明检查：读不到 origin/main 时如实报「未扫描」**（`scripts/floor_claim_check.py`）
  原实现静默返回空清单 ⇒ 嵌套面覆盖率 0 且无任何告警 ⇒ 现在该仓记入 `nested_unreadable`。

  **⑦ 地板声明检查：以矩阵登记表为期望集合**（`scripts/floor_claim_check.py`）
  扫描范围此前取决于工作区目录 ⇒ CI 里少 clone 一个仓 ⇒ 该仓断言一条都不查、报告照样干净
  ⇒ 现在按 `matrix.MODULES` 逐仓输出「已扫 / 未扫描」，末尾结论在有未扫描仓时
  降级为「未覆盖全体」。

  **⑧ 发版链：Release 没建出来不许报成功**（`scripts/release_train.py`）
  `gh release create` 失败时只打印 `⚠` ⇒ train 仍打印「✓ train 完成」且退出码 0
  ⇒ 现在统计失败数，>0 ⇒ 退出码非 0 且不打印成功。

  **依据**：全部为实测复现（每个缺陷都有独立反例夹具 + 变异自证：把实现改回旧写法，
  对应自测**精确转红**，改回来即通过）。

- **BOM 快照带 breaking 索引**：`oekit` 仓的 BOM 产物从「只钉版本」升级为「钉版本 + 声明每个模块自己的破坏性变更」（BREAKING）

  **为什么是 breaking**：矩阵里有 **108 条** breaking 记录（19 个仓），而 BOM 产物
  （`matrix.go`）里 breaking 信息**为零** ⇒ `go get github.com/oekit/oekit@latest` 的消费方
  **无法知道这组版本里哪些模块 breaking 了** ⇒ 矩阵对下游说谎。
  现在每个模块自带 `Breaking []Breaking`（嵌套模块只归自己，不再折叠进宿主），
  并新增 `BreakingOf` / `HasBreaking` / `BreakingModules` 三个查询 API。

  **迁移位**：本条对**下游 Go 消费方**是编译期破坏（见下条）；对工具链/站点口径是纯增量。

- **BOM 的导出面降级为不可变**（BREAKING）：`oekit.Matrix` / `oekit.Versions` 由**导出的可变全局**改为**返回副本的函数**

  **为什么是 breaking**：`Versions` 是包级导出 map、`VersionOf` 直接读它无锁 ⇒ 实测
  `go run -race` 报 **DATA RACE**（`runtime.mapaccess2_faststr()` vs `oekit.VersionOf`）
  ⇒ 消费方并发读写会 `fatal error: concurrent map read and map write`（**不可 recover，直接崩进程**）；
  `Matrix` 同样可被消费方 `append`/改写元素。
  ⇒ 现在只暴露 `Matrix()` / `Versions()`（返回副本）与 `VersionOf`（不变），并发读干净。

  **迁移位**：`oekit.Versions["github.com/oekit/pkg"]` → `oekit.Versions()["github.com/oekit/pkg"]`；
  `len(oekit.Matrix)` → `len(oekit.Matrix())`；无键字面量 `oekit.Module{...}` → 改用键名字面量
  （结构体新增了 `Breaking` 字段）。

- **fix(gen_matrix_go)**：嵌套模块的 Go 地板取错文件 ⇒ 对外报错的 go 地板**比真实低报**

  此前 `go_floor()` 用 `git show {tag}:go.mod`，而嵌套 tag 形如 `obs/v0.2.14` ⇒ 取到的是
  **宿主仓根目录**的 go.mod（`module github.com/oekit/bootstrap`, go 1.24.0），不是 `obs/go.mod`
  （`module github.com/oekit/bootstrap/obs`, go 1.26.0）⇒ 下游用 Go 1.25 构建会在该模块处直接失败。
  全量 35 条里**仅 bootstrap/obs、timertask/redis 两条不符**（其余 9 个嵌套恰好宿主与嵌套同版本，掩盖了 bug）。
  现在按 tag 前缀读嵌套自己的 go.mod，并新增 **proxy `.mod` 复核**（不符 ⇒ 判红；读不到 ⇒ 记「未核对」不判红，
  不拿网络抖动当漂移）。

- **fix(gen_versions)**：嵌套 CHANGELOG 只扫一层 ⇒ **深度 4 的 kitexotel 独立 CHANGELOG 脱离判据**

  `glob("*/go.mod")` 只给出一层（kitex 实测只给 `istio/go.mod`，`glob("**/go.mod")` 还给
  `observability/tracing/instrumentation/kitexotel/go.mod`）⇒ 解析器与「独立 oracle」同款深度口径、
  **共同失明**（违背 audit.py 自己写的「判据不复用被检对象逻辑」纪律）。
  现在改全深度 + 前缀用**相对仓根的完整子路径**（与嵌套 tag 前缀同形），且站点 **nested 条目自带 breakingIndex**
  （此前 nested 完全没有这个键 ⇒ 嵌套模块的 breaking 被折叠进宿主，下游定位不到具体模块）。

- **fix(gen_versions)**：仓/依赖读不到时该模块**从产物整个消失**且无任何告警 ⇒ 现在写 stderr 明确告警
  （点名仓库 + 原因 + 影响面），不再静默 `continue` / 静默 `deps=[]`。

  **依据**：全部为实测复现（每个修复都有独立反例夹具 + 变异自证：把实现改回旧写法，
  对应自测**精确转红**，改回来即通过）。BOM 产物实测：breaking 从 **0 条 → 108 条**，
  `bootstrap/obs` 与 `timertask/redis` 的 Go 地板 `1.24.0 → 1.26.0`。

## [v0.1.58] — 2026-11-03
- 规范：把「嵌套模块发版」的**四条**约束写进 README 的「发版链（顺序不可反）」小节

  **为什么写进规范而不只靠工具行为**：这四条都是**流程/形态约束**，工具行为只是碰巧让其中两条成立
  ⇒ 不写下来 ⇒ 下一个接手的人（或下一个会话）分两条 train 发、用错分支名形态、
  或在有依赖链时一次发完，就踩。

  **① 嵌套模块的 CHANGELOG 节名按形态记**（仓根记全名、嵌套模块自己的记短名）
  ⇒ `changelog_check.py` 规则 3 **必须按形态分别判定** ⇒ 这条**已实现**
  （`oekit/.github` #57，main `55d39ba`）。
  ⚠️ **但仍残留一个洞**：#57 仍用 `git describe --exact-match` 取 tag ⇒ **同 commit 上有多个 tag
  时只返回任意一个**（实测优先返回嵌套 tag 名）⇒ 另一个模块的短名节**从不被校验** ⇒ 缺了也判绿
  （**假绿**）。实测：registry HEAD 停在 `nacos/v0.1.3` + `nacosimpl/v0.1.4` 同 commit 上，
  删掉 `nacosimpl/CHANGELOG.md` 的 `## [v0.1.4]` ⇒ 判 ✓（假绿）⇒ 修法 = 改用
  `git tag --points-at HEAD` 取**全部** tag 并逐个按形态判定。
  ⚠️ **另订正一条曾流传的错误规则**：「同仓的 train 发成功后重跑会被凭空拦下」⇒ **实测为假**——
  规则 3 要求同名节**存在**（不是「最新」）⇒ 已发布版本的短名节**留在文件里** ⇒ 重跑判**绿**
  （实测：#57 与 #58 两版口径下，bootstrap / registry / timertask / kitex 各相关面**全绿**）。

  **② 同一仓的多个嵌套模块仍建议放同一条 train** —— ⚠️ **这条已不是「硬拦」**：
  实测 bootstrap HEAD 停在 `nacos/v0.3.10`（另一个模块的 tag）上，查 `obs/CHANGELOG.md`
  ⇒ #57 判**绿**（修复前会判红：「HEAD 处于 tag nacos/v0.3.10，但无同名小节 ## [nacos/v0.3.10]」）
  ⇒ 「分两条 train 必被拦」**已不成立**。仍建议同一条 train 的理由是**流程层面**：
  ① 同仓嵌套模块版本号**同轨**、不被两次发布节奏拉开；② 仓根全名节与各模块短名节**一次落盘**，
  不会短暂出现「一边有、一边无」；③ 少一轮 train ⇒ 少一轮 tag/查重/Release。
  ⇒ **性质**：**流程约定**，不是工具强制 ⇒ 违反它**不会被门禁拦住**。

  **③ 分支名形态**（`release_train` 自动开 PR 时用）：`chore/rel-<tag>` 在深层嵌套下会拼出
  **多层路径**（`chore/rel-observability/tracing/instrumentation/kitexotel/v0.7.7`）
  ⇒ 与同仓既有的 `chore/rel-<首段>` 短分支构成 **git 引用 D/F 冲突**（实测 `fatal: … exists;
  cannot create 'refs/heads/chore/rel-nacos'`）。目标形态应是**单层且唯一**：
  `chore/rel-<模块名>-<版本号>`（仓内既有惯例：`chore/rel-nacosimpl-v0.1.1`、`chore/rel-redis-v0.2.2`）。
  ⇒ **只取版本号不够**：`registry` 的 `nacos/v0.1.3` 与 `nacosimpl/v0.1.3` **同版本号**
  ⇒ 只取版本号会撞名 ⇒ 而 `open_pr` 是按**分支名**查已有 open PR ⇒ 撞名会**复用别的模块的 PR**。

  **④ 一轮闭合在有依赖链时不能一次发完，必须分阶段**：**被依赖方先发 → 依赖方抬地板 → 依赖方再发**，
  且**抬升必须晚于被依赖方的发布**。
  ⇒ **为什么**：tag **不可重推** ⇒ 地板落后只能靠**再发一个新 tag** 补 ⇒ 一次发完 =
  依赖方**生而带旧地板** = 消费方解析到旧地板 = **自造欠账**；
  而**提前抬升**到还没发布的版本 ⇒ `go mod` **解析失败**（「依赖可解析」门禁 fail closed）。
  ⇒ **本次实测时序**（2026-11-03，取数 03:53Z）：`registry nacos/v0.1.3`+`nacosimpl/v0.1.4`
  @22:50:24Z → `bootstrap` 抬地板 `8635da9` @22:59:25Z → `bootstrap nacos/v0.3.10`+`obs/v0.2.14`
  @23:10:35Z（**tag 快照里已经是** `registry/nacos v0.1.3`+`registry/nacosimpl v0.1.4`）；
  `logx kitexlog/v0.1.8` @22:39:55Z → `kitex` 抬地板 `7cad224` @23:02:57Z
  → `kitex …/kitexotel/v0.7.6` @23:16:26Z（**tag 快照里已经是** `logx/kitexlog v0.1.8`）。
  ⇒ **依赖链**：`registry/nacos`+`registry/nacosimpl` → `bootstrap/nacos`；
  `logx/kitexlog` → `kitex/…/kitexotel`。⚠️ **父仓冻结**：本波已发的仓
  （logx / registry / timertask）**本波不得再发新版**。
  ⇒ ⚠️ **「闭合」是局部口径**：指本轮这条依赖链上各模块的最新产物互相一致，**不是**全 org 清零
  ⇒ 实测（取数 2026-11-03T04:2xZ）25 个仓里 **19 个**根仓的**已发布产物**带旧地板、合计 **62 条**
  （零欠账 6 个：core / logx / oekit / pkg / registry / timertask）⇒ 该指标**滚动**：
  **每发一次任何依赖的版就新增一批实例** ⇒ 清零后仍会重新出现 ⇒ 全 org 口径的「闭合」**不可达**
  ⇒ ⇒ **本波目标写成「按依赖链推进一轮 + 每轮重扫欠账清单」，别写「闭合」**。
  ⇒ ★ **发布的拓扑序 = 叶子仓根模块 → 该仓嵌套模块 → 下游仓根产品**（通用形态；本波实测时序：
  `registry` 根 v0.5.3 @21:18Z → `registry` 一对 @22:50Z → `bootstrap` 抬地板 @22:59Z
  → `bootstrap` 一对 @23:10Z）⇒ **硬约束 =「依赖可解析」门禁**（`check_requires_resolvable`：
  被 tag 模块 go.mod 的每条 `github.com/oekit/*` require 必须已发布或本 train 一起发）
  ⇒ ⚠️ 门禁用 `parse_go_mod_requires` ⇒ **只认 require、不认 replace** ⇒ 嵌套模块 go.mod 里
  那条**被 `replace ... => ../` 指向本地的父仓根版本仍然要查** ⇒ **父仓根版本没发布就不能发嵌套模块**
  ⇒ 门禁 fail closed（下游同样解析失败：Go 忽略依赖里的 replace，#148）。

  **影响面**：只改 `README.md` 的「发版链（顺序不可反）」小节（新增两段约束说明）+ 本版本节。
  **不改任何判据、不改任何脚本行为、不改任何已发布内容。**

  **依据**：全部为实测（7 个有独立 CHANGELOG 的嵌套模块逐个跑判据；旧版 vs 新版判据对照；
  D/F 冲突复现；假绿夹具；**发布时序与 tag 快照的 go.mod 地板逐个核对**）。

- **更正：5 个已发布版本节里的跨仓地板宣称，对该节所代表模块而言不成立**（2026-11-03 实测）
  ⇒ 共 **8 处**（**4 处真缺陷 + 4 处落点错位**）。**登记在此，是因为本仓是「地板宣称」门禁的所有者**
  （`changelog_claim_vs_gomod.py` / `floor_claim_check.py`）⇒ 由门禁所有者声明既往违反自家口径的已发布面。
  ⚠️ **本条为更正**：下列原句**逐字引用**，**该说法不成立**；正确说法以**该模块自己** `go.mod` 的实际
  require 为准（父仓靠 `replace` 引用本地路径 ⇒ **不进 require 清单**）。

  - `bootstrap` 根面 `## [obs/v0.2.14]`：初版此处写「把父仓 bootstrap v0.6.8 与 logx v0.8.2、registry v0.5.3、registry/nacos v0.1.3、registry/nacosimpl v0.1.4 的地板带进已发布产物」，
    **该说法对 `obs` 不成立** —— `obs` 产物实际只带 `bootstrap v0.6.8`、`core v0.12.1`、`logx v0.8.2`、
    `metrics v0.1.10`、`tracing v0.3.2`、`concurrency v0.23.3`（indirect），**不含 registry 系依赖**
    （该句对 `bootstrap/nacos` **成立** —— `nacos` 产物确实带 `registry v0.5.3`/`registry/nacos v0.1.3`/`registry/nacosimpl v0.1.4`）。
  - `registry` 根面 `## [nacos/v0.1.3]`：初版此处写「把父仓 registry v0.5.3 与 logx v0.8.2 的地板带进已发布产物」，
    其中 `registry v0.5.3` 一项**不成立** —— `nacos` 产物实际只有 `core v0.12.1` + `logx v0.8.2`。
  - `registry` 根面 `## [nacos/v0.1.2]` 与 `## [v0.5.3]`：初版此处写「把父仓 registry v0.5.2 与 logx v0.8.1 的地板带进已发布产物」，
    该抬升**属于 `nacosimpl`**（`nacosimpl` 在 `nacosimpl/v0.1.2` 快照里 require `registry v0.5.1` + `logx v0.8.0` + `core v0.12.1`）；
    `nacos` 与仓根 `registry` 都不依赖 `logx`/`registry` ⇒ 写在 `nacos` 节与仓根节属**落点错位**。
  - `timertask` 根面 `## [v0.2.7]`：初版此处写「把父仓 timertask v0.2.7 与 concurrency v0.23.3、logx v0.8.2 的地板带进已发布产物」，
    其中 `concurrency v0.23.3`、`logx v0.8.2` 两项**不成立**（仓根产物只依赖 `pkg v0.31.2`）——
    这两项抬升**属于 `redis`**（`redis` 在 `redis/v0.2.6` 快照里 require `concurrency v0.23.2` + `logx v0.8.0` + `timertask v0.2.6`）。

  ⚠️ **仅针对已发布面**：已发布节与已发布 Release 正文一律**不可回改**（tag 快照不可变）⇒ 只能**向前更正**；
  **新的版本节在写入前就会被拦**（逐模块核对宣称与该模块 `go.mod` 的 require ⇒ 拦截口径当前 **0 处**）。

## [v0.1.57] — 2026-11-03
- #227：只发嵌套模块时的发版**分支名**用完整 tag ⇒ 深层嵌套模块拼出**多层引用**
  ⇒ git 引用 D/F 冲突 + 同仓同版本号撞分支名 ⇒ `open_pr` 复用别的模块的 PR

  **现象**：`release_train.py` 在「只发嵌套模块」路径用**完整 tag** 拼分支名
  （`rel_slug = "+".join(t for _n, _d, t in specs)`）⇒ 深层嵌套模块的分支名变成
  `chore/rel-observability/tracing/instrumentation/kitexotel/v0.7.7`
  ⇒ ① 与同仓既有的 `chore/rel-<首段>` 短分支构成 **git 引用 D/F 冲突**
  （实测 `fatal: cannot lock ref 'refs/heads/chore/rel-observability'`）；
  ② 分支名看不出是**哪个模块**的批次。

  **另一侧的风险（为什么不能只取版本号）**：只取版本号会**丢掉模块身份** ⇒ 两种撞名 ——
  ① 同仓不同模块**同版本号**（`registry` 的 `nacos/v0.1.3` vs `nacosimpl/v0.1.3`）；
  ② 同仓**根发版**与**嵌套发版**同版本号 ⇒ 根发版本来就合法地长成 `chore/rel-v0.7.8`
  ⇒ 与嵌套发版的 slug **完全同形**。⇒ 而 `open_pr` 是按**分支名**查已有 open PR
  ⇒ **撞名会复用别的模块（或别种形态）的 PR** ⇒ 复用后会在**别的模块**的 PR 里写版本节。

  **修法**：**只取末两段**（模块名 + 版本号）⇒ 单层、唯一、可读
  （`…/kitexotel/v0.7.7` ⇒ `kitexotel-v0.7.7`；`nacos/v0.3.10`+`obs/v0.2.14`
  ⇒ `nacos-v0.3.10+obs-v0.2.14`）；**根发版路径不动**（`rel_slug = main_tag` 本来就该是
  「只有版本号」）⇒ 只在嵌套发版路径用 slug；**提交标题保留完整 tag**
  （`rel_title_tag` 不由 slug 派生）⇒ 不丢路径信息。
  ⇒ 与仓内既有单层惯例一致（`chore/rel-nacosimpl-v0.1.1`、`chore/rel-redis-v0.2.2`、
  `chore/rel-hlog-v0.1.4`）。

  **影响面**：只改**分支名**（`ensure_changelog` 的 `rel_slug`）+ 新增一个纯函数自测
  + `audit.yml` 增一个 selftest job。**不改任何判据、不改任何已发布内容、不改任何版本节内容。**

  **验证**：新增 `scripts/release_train_slug_selftest.py`（纯函数 + AST 静态解析，**无副作用、
  不联网**）—— ① 单层（不含 `/`）/ 模块身份不丢 / 含版本号 / 不同模块同版本号不撞名；
  ② ★ **调用点断言**（用 `ast` 解析源码，不依赖排版）：`rel_slug` 必须由 `branch_slug(...)` 生成、
  `rel_title_tag` 不得由 `rel_slug` 派生 ⇒ **「函数对、调用点错」这类退化抓得到**
  （纯函数自测的天然盲区）。
  ⇒ **变异自证 3/3 精确转红**：M1 退回「完整 tag」⇒ 6 条断言转红；M2 退回「只有版本号」⇒ 4 条转红；
  **M3 调用点退回旧写法（函数保持正确）⇒ 1 条转红**。
  ⇒ 既有自测无回归（15 项全绿）。
## [v0.1.56] — 2026-11-03
- #216：只发嵌套模块的提示里「模块=版本」错——多段嵌套丢首段 + 多模块时「修法示例命令行」不可照抄

  **现象**：`release_train.py` 的「只发嵌套模块」提示（`nested_only_gate`）有两处错。

  **(a) 多段嵌套模块丢首段**：原来用 `_t.split('/', 1)[1]` 取版本号 ⇒

      tag = observability/tracing/instrumentation/kitexotel/v0.7.6
      split('/', 1)[1] = tracing/instrumentation/kitexotel/v0.7.6   # ← 丢了首段 observability/

  ⇒ 提示里出现**不存在的模块名**（单段嵌套 `redis=v0.2.7` 不受影响 ⇒ 只在多段命中）。

  **(b) 多模块时「修法示例命令行」不可照抄**：`only` 这一个串**同时**当下标分隔（文案用 `、`）
  和命令行参数用 ⇒ 多模块时是**一个 token**（`nacos=v0.3.10、obs=v0.2.14`）⇒
  `spec.split("=", 1)` 得到 `ver = "v0.3.10、obs=v0.2.14"` ⇒ 被版本号格式校验
  `v\d+\.\d+\.\d+` **直接拒掉**（退出码 2）⇒ **示例命令照抄就跑不了**。
  ⇒ (b) 的命中面比 (a) 更大（与嵌套段数无关，多模块同时发就命中）。

  **修法**：① 版本号改用 `rsplit('/', 1)[-1]`（**只取版本号**，单段/多段都对）；
  ② **两个消费者各用一个串** —— 文案串（`、` 分隔）与命令行串（**空格**分隔，
  符合 spec 逐个解析的形态）。

  **影响面**：只发嵌套模块时命中（`nested_only_gate` 只在「本次 train 没有父仓 `main=`」时进入）。
  **不会打出错 tag** —— 真正打 tag 用的是 `specs` 里的真实 tag（走 `git tag -a <tag>`），
  不经过这串文案 ⇒ 影响的是**提示文案**与**修法示例**：误导人去照抄一条跑不通的命令。

  **验证**：`scripts/release_train_selftest.py` 新增用例 5，覆盖三种形态
  （单段嵌套 / 多段嵌套 / 多模块混排）：提示里必须出现「模块名=版本号」、旧实现的错形态
  必须**不出现**、**从文案里抠出示例命令行的 spec 段**逐个验版本号格式与模块名
  ⇒ 「照抄能跑」成为**可测判据**（不靠人读）。判据**独立重算**期望值，不复用被测函数内部表达式。

  **变异自证**：把 `only` / `only_specs` 两行退回旧实现 ⇒ 用例 5 **4 条断言精确转红**，
  且其余用例保持原状（变异范围精确）。既有自测
  （`release_train_requires_selftest` / `changelog_section_selftest` / `close_issue_selftest` /
  `close_issue_locate_selftest` / `rerender_receipt_selftest` / `check_writeback_selftest` /
  `maintenance_check_selftest`）全绿、无回归；`py_compile` 通过。

- **口径**：本仓各版本节里的覆盖面与数字均为**发布时刻的快照**，会随每次发版而过期
  ⇒ **引用任何覆盖面数字必须带基线**（哪次 run / 哪个 `origin/main` commit）；
  **已发布节里的读数不要直接抄**。

  ⚠️ 这条口径此前只记在 **v0.1.42 节**（第四屏）⇒ 读者在第一屏看不到、下一个接手的人
  看不到 ⇒ 等于「靠口口相传」。此处（**最新节 = 第一屏**）重述一次，让它随每次发版
  自动出现在读者第一眼的位置。

  ⚠️ **本条不改任何已发布内容**：已发布版本节与已发布 Release 正文**逐字不动**
  （改了它们就与已发布产物不一致 ⇒ 违反「Release 正文 = 版本节逐字副本」）⇒
  只在**尚未发布的新节**里写这句。

## [v0.1.55] — 2026-11-03
- #212：新增**检查面 G** —— 打 tag 的模块，其 oekit require 必须是该依赖的**最新已发布版本**（产物快照不得带旧地板）

  **现象**：`release_train.py` 的门禁只查「依赖**可解析**」（#148 的
  `check_requires_resolvable`：每条 oekit require 的版本，要么已在远端发布，
  要么本 train 一起发）⇒ **不查「地板是不是最新」** ⇒ **一个带旧地板的产物照样能发出去**。

  ⇒ 后果：**已发布产物带旧地板** ⇒ 消费方 `go get <mod>@<tag>` 拿到的是
  **那个 tag 的 go.mod**（旧地板）⇒ 抬了工作树也不改变消费方拿到的内容
  ⇒ 而已发布的 tag **不可重推** ⇒ 只能发新号补 ⇒ **欠一版**。
  实测（2026-11-02/03）：`hlog/v0.1.8` 的快照 require `logx v0.8.1`
  ≠ 父仓最新 `v0.8.2`；`nacosimpl/v0.1.3` 的快照 require `registry v0.5.2` ≠ `v0.5.3`。

  **修法**（新增 `check_requires_latest`，紧贴打 tag 判，不只在建版本节时判）：

  ① **三档判定**（不能一刀切）：
     · **已是最新**（require == 最新已发布版本）⇒ 放行；
     · **落后一档**（require < 最新）⇒ **拒绝**（产物带旧地板 ⇒ 欠一版）；
     · **前瞻引用**（require > 最新，指向未发布版本）⇒ **拒绝**
       （Go 不允许 require 未发布版本），**除非**该依赖**在本 train 内且先于本模块打 tag**。

  ② **「最新已发布版本」按完整子路径前缀取**（根形态 `vX.Y.Z` /
     嵌套形态 `<sub>/vX.Y.Z`）⇒ 不能只取最后一段（否则取到别的模块的版本当基准）。

  ③ **顺序也要判**（#212 验收：「顺序颠倒 ⇒ 拒绝并指向顺序」）：Go 不允许
     require 未发布版本 ⇒ 待发依赖的 tag **晚于**本模块创建 ⇒ 本模块的产物
     就 require 了一个**尚未发布**的版本 ⇒ 下游解析失败 ⇒ 报错点名「顺序」。

  ④ **「同 train 内」的键用完整 tag**（`(目标仓, 完整 tag)`）⇒ 形态与
     `required_tag_form` 的产出**完全一致** ⇒ 可直接比对；且能区分**版本号相同**的
     两个模块（实测形态：父仓 `timertask v0.2.7` + 嵌套 `timertask/redis v0.2.7`
     ⇒ 只看版本号会**撞键** ⇒ 判定用到错的模块下标）。

  ⑤ **远端读不到 ⇒ fail closed**（读不到 ≠ 已发布，#85 口径，与 #148 同姿态）。

  **对 #212 的一条修正**（实测推翻了它）：「父仓本轮发新版 ⇒ 嵌套产物必然落后一档」
  **不成立** —— 落后与否取决于**打 tag 的先后顺序**，不是「父仓本轮是否发新版」。
  若父仓 tag **先于**嵌套 tag（哪怕同一 commit、同一 train）⇒ 嵌套产物 require 的
  就是父仓**新号** = 当时最新 ⇒ **不落后** ⇒ 故门禁要判**顺序**。

  **验证**：新增 `scripts/release_train_latest_selftest.py`（**11 条断言**全绿：
  已是最新⇒放行 / 落后一档⇒拒绝并点名 / 前瞻引用⇒拒绝 / 同 train 内且先于本模块⇒放行 /
  同 train 内但顺序颠倒⇒拒绝并指向顺序 / 父仓与嵌套同版本号⇒不撞键 /
  跨仓与嵌套路径都参与判定（完整子路径前缀）/ 远端读不到⇒fail closed）；
  **变异自证 6/6 精确转红**（变异**改的是 `release_train.py` 的真实源码**，
  不是 mock 判据）：退回「只看可解析」⇒ 落后/前瞻用例转红 / 落后一档被当放行 ⇒ 转红 /
  前缀被截成最后一段 ⇒ 转红 / 远端读不到 fail-open ⇒ 转红 / 不判顺序 ⇒ 转红 /
  「同 train 内」的键撞名 ⇒ 转红。
  对真实仓全量回放（**61 个 module**）⇒ **0 项失败**（不误伤当前工作树）。
  已登记 `audit.yml` selftest job。

## [v0.1.52] — 2026-11-03
- #211：台账允许往**已收口**的轮次里追加条目 ⇒ 封存保证与时间窗都被打破

  **现象**：`ledger_write.py` 的 `cmd_add_entry()` 往**最新一轮**追加记录，
  但**不检查该轮是否已收口**（`finished_at` 已置位）⇒ 两个后果：

  ① **封存保证被打破**：`--run-end` 的职责是「把这一轮每条事实**再回读一遍**」
  ⇒ **收口之后追加的条目从未经过那次复核**；
  ② **时间窗与事实不符**：轮次的 `started_at`/`finished_at` 早于它所记录的事实
  ⇒ 读者会把这一轮的工作时间算错
  （实测 2026-11-02：第 516 轮 `started_at=22:43:54Z`/`finished_at=22:43:56Z`，
  而它记录的 `registry#49` 的 tag 发布时刻是 `22:50:24Z` ⇒ **早 6 分半**）。

  **修法**（三个面一起）：

  ① **封存保证**：`cmd_add_entry()` 追加前判「最新一轮若 `finished_at` 已置位
  ⇒ **拒绝写入**」，明确提示先 `--new-run` 开新一轮
  （取严：台账是审计线索，宁可多一条 `--new-run`，也不要让封存轮次名不副实）。

  ② **收口范围**（本轮实测发现的第二个面）：旧 `--run-end` 只收**最新一轮**
  （`latest_run` = `runs[-1]`）⇒ **更早的未收口轮次永久悬空**、其记录
  **从未被复核**（实测 2026-11-03：3 轮悬空，其中一轮是上一轮自己开的）
  ⇒ 现在收口**所有未收口轮次**（`finished_at` 为空者），逐轮复核；已收口的**不动**。

  ③ **修正通道**（第三个面）：台账**没有**修正能力 ⇒ 一条错记录
  （例如「已关单」但 issue 实际被别的会话关错）⇒ 收口复核**永远**判红
  ⇒ 该轮**永久无法收口** ⇒ 悬空轮次堆积。
  本轮真实事故：并发会话误关 issue ⇒ 台账回读成 `closed=True` 而现实是
  `closed=False` ⇒ 收口被漂移拦下 ⇒ 只能绕过工具手改台账 JSON。
  ⇒ 新增 `--amend`（`--amend-closed/--amend-open/--amend-tag/--amend-pr/
  --amend-note/--amend-board`）：只允许改**事实类字段**（不许改 `issue`/`org`
  ——那会换掉记录的主语）；修正**必须留痕**（`amended_at` + `amended_from` 记原值）；
  修正确实**回读 GitHub 核对**，与现实冲突 ⇒ 拒绝（事实不可知时拒绝写入）。

  **时间窗自洽**：条目写入时记 `fact_at`（事实被观察到的那一刻）⇒
  收口时核对「轮次时间窗不早于所记录事实」⇒ 不自洽显式报出来
  （**不静默改历史**——那会篡改「当时发生了什么」的记录）。

  **验证**：`scripts/ledger_write_selftest.py` 由 6 条扩到 **13 条**全绿
  （新增：往已收口轮次追加 ⇒ 拒绝且台账未被改 / `--new-run` 后追加 ⇒ 正常写入 /
  `--run-end` 收口**全部**未收口轮次 / `--amend` 生效且留痕 /
  amend 与现实冲突 ⇒ 拒绝 / amend 目标不存在 ⇒ 拒绝 / 写入记 `fact_at`）；
  **变异自证 3/3 精确转红**（退回旧写法：① 不查 `finished_at` ⇒ 用例 7 转红；
  ② 只收最新一轮 ⇒ 用例 9 转红；③ `amend` 退化成追加 ⇒ 用例 10/11/12 转红）。
  变异**改的是被测脚本的真实源码**（不是 mock 判据）⇒ 证明「退回旧行为」必被抓住。
  既有自测无回归；已登记 `audit.yml` selftest job。
## [v0.1.51] — 2026-11-03
- #223：`hostVersion` 在本地缺父仓根 tag 时**静默降级成旧值**（不是丢字段——那个抓得到，这个抓不到）

  **现象**（2026-11-03 实测，工具真实代码）：`gen_versions.host_version()` 靠
  **commit 祖先关系**推导「嵌套发布对应哪个父仓版本」。它读**本地 clone**
  （`ls-remote` 只给 tag 名、给不出 commit ⇒ 必须读本地 git）。

  ```
  本地 meta 有 hlog/v0.1.8（嵌套 tag）: True
  本地 meta 有 v0.8.2（父仓根 tag）: False
  ⇒ host_version 返回: 'v0.8.1'   （正确答案应是 'v0.8.2'）
  ⇒ 告警输出：无（零 ⚠️）
  ```

  ⇒ 产物里 `hostVersion` **字段在、值是旧的** ⇒ **错得比「字段缺失」更隐蔽**：
  字段缺失时门禁立刻判红（2026-10-28 实测：logx/hlog 的 hostVersion 消失、
  矩阵门禁随即判红），而**错值会被当成事实**。

  **根因（三层，逐层叠加）**：
  ① **候选集漏项**：`_ensure_tags(repo, [nested_tag])` 的 wanted 只含**嵌套 tag 本身**，
  而 `host_version` 的候选集恰恰是**该仓全部父仓根 tag**（`vX.Y.Z` 形态）
  ⇒ 父仓根 tag 不在 wanted 里 ⇒ 本地缺时不补 ⇒ 候选集少最新那个 ⇒
  `max()` 落到**上一个**版本 ⇒ 静默降级。
  ② **触发是常态**：`git pull --ff-only` **不带 `--tags`** ⇒ 新发的父仓根 tag
  只在本地缺失 ⇒ 不是罕见路径。
  ③ **两边一起错 ⇒ 假绿**：生成器（祖先关系）与门禁（tag 日期序）**算法不同源**
  （#31 的纪律），但**输入曾一度同为「本地 clone 的 tag 集」** ⇒ 本地缺父仓根 tag
  时**两边一起退化成同一个旧值** ⇒ oracle C 判「已发布值 == 门禁推导值」⇒ **照样绿**。

  **修法**：
  ① **生成侧**：`host_version()` 增 `expected_roots` 参数 = **远端**该仓的父仓根
  tag 全集（权威来源：`matrix.remote_tags`，读不到抛错 ⇒ 不用本地顶替）。
  本地候选集**不覆盖**它 ⇒ **fail closed**（返回 None + 显式告警，点名缺哪个 tag）
  ⇒ **绝不返回旧值**。
  同时 `_ensure_tags` 的 wanted 补入**父仓根 tag 全集** ⇒ 常态路径下**先补齐再推导**，
  多数情况直接推出正确值，根本不需要 fail closed。
  ② **门禁侧**：`derive_nested_versions()` 引入**第三个独立来源**——**远端**根 tag 全集
  （此前两侧都只读本地 clone）。本地缺 ⇒ 先 `git fetch --tags` 补齐；补不齐 ⇒
  标 `hostUnverifiable=True` 且**不产出推导值**。
  ③ **oracle C**：旧写法 `if d["hostVersion"] and ...` ⇒ **推导不出值时整条静默跳过**
  ⇒ 现在「未能核验」显式**判红**（读不到 ≠ 没有，不能当通过，#79 口径）。

  **影响面**：`versions.json` 的 `hostVersion` 字段推导（站点产物）+ 发版单元门禁
  的 oracle C（嵌套模块对应关系核验）。**不改任何已发布产物**——本节只描述修法。

  **验证**：新增 `scripts/host_version_selftest.py`（真 Git 仓 fixture：真 tag、
  真 commit、真祖先关系；远端事实用注入的假列表 ⇒ **无副作用、不联网**）——
  8 条断言全绿；**变异自证 3/3 精确转红**：
  ① 生成侧退回旧写法（删完备性断言）⇒ 用例 A/A_warns/A_no_stale **精确转红**
  （实测旧写法返回 `'v0.8.1'`）；② oracle C 退回旧写法（推导不出值就跳过）⇒ 用例 C 转红；
  ③ 门禁侧退回旧写法（不核完备性）⇒ 用例 B/B_flag 转红。
  既有自测 **27/27 全绿、无回归**；自测已登记 `audit.yml` selftest job。

## [v0.1.48] — 2026-11-03
- #217：git 网络子进程无界挂死——`sh()`/`fetch`/`ls-remote` 无限等，拖死一切后台任务

  **现象**（2026-11-03 实录三连）：到 GitHub 的链路抖动时（本机 ssh 走
  ssh.github.com:443，链路在「通/黑洞」间反复），已建立的 SSH 连接静默挂死：
  `release_post` 的 BOM 后置任务卡 `git pull` 180s 无输出被杀、`audit` 门禁任务
  180s 被杀、`gen_matrix_go` 单跑卡 `ensure_local_tag` 的 `git fetch --tags`
  120s 被杀；`release_train` 的 `git fetch` 实录卡 10 分钟靠杀进程解围。

  **根因**：matrix-tools 的 git 网络子进程**无超时、无 SSH keepalive**——`sh()`
  无 timeout（fetch/pull/push 全从它走）、`ensure_local_tag` 的 fetch 无 timeout、
  各处子进程不带 `GIT_SSH_COMMAND` ⇒ 连上后黑洞就无限等。

  **修法**：①`matrix.git_env()` 注入 `ConnectTimeout=10 / ServerAliveInterval=10
  ×2 / BatchMode` + `GIT_TERMINAL_PROMPT=0`（**用户已设则尊重不覆盖**）；②`sh()`
  默认 `timeout=300`，超时 fail-loud RuntimeError（挂死不是慢，重试是调用方决策；
  `timeout=None` 显式不设限）；③`ensure_local_tag` fetch `timeout=120`，超时并入
  既有「fetch 失败」语义（真因由 go_floor 报，绝不兜底假地板）；④`_ls_remote_tags`
  与 `gen_diagram` push 同步带 env/超时。

  **影响面**：`matrix.sh()` 所有调用方（release_train/prkit/refresh_versions 等
  的 fetch/pull/push 一律有界）、BOM 生成器的补 tag fetch、gen_diagram 的 push。

  **验证**：新增 `scripts/git_env_selftest.py`（假 git + PATH 前置，不联网、无副作用）
  7 例全绿；**双变异自证**——拆 timeout 接线 ⇒ 仅 B1 精确转红、拆 keepalive 注入 ⇒
  A1/B3/C/D 精确转红（其余不受影响）；既有自测无回归（remote_reads 14/14、tag_cache、
  gen_matrix_go、toolchain、changelog_section）；真实验收 `gen_matrix_go --check`
  71s 有界跑完（此前网络黑洞下被杀）。自测已登记 audit.yml selftest job。

- #218：产物版本号从本地陈旧 tag 起跳 ⇒ 版本回退（实录：BOM #120 把 `const Version`
  从 v0.1.70 写回 v0.1.54）

  **现象**：oekit BOM 仓 PR #120 的 diff 实证把 `matrix.go` 的 `const Version` 从
  **v0.1.70 改回 v0.1.54**（版本回退），尽管同 PR 的 pkg v0.31.2→v0.32.0 内容更新
  是对的。根因＝`bump_patch(latest_tag("oekit"))` 读**本地** tag（本地 v0.1.53、
  远端已 v0.1.70；`git pull` 不带 tag、浅克隆、长期不 fetch 都会造成）⇒ bump 算出
  **撞旧号**的版本 ⇒ 写进产物。`refresh_versions.sync_repo`（README/AGENTS 版本行
  写入方）与 `release_post` step 1/2 是同款本地起跳。

  **修法**：①上述三处版本号一律 `latest_tag(..., remote=True)`（#79 口径：读不到
  fail-loud，绝不拿本地陈旧 tag 顶着写）；②**机械守卫**：bom_next 撞已存在的远端
  tag ⇒ 拒跑（`remote_tag_exists`）——专防「谁又改回本地读」：本地陈旧时 bump 必
  撞旧号，撞号即拦，绝不把回退版本写进产物。

  **事故现场处置**：BOM 以 **v0.1.71**（远端起跳）重生成落 oekit#121（已合）+
  tag + Release，版本序列已修正。

  **验证**：remote_reads_selftest 14/14（latest_tag remote 路径既有判据）不变；
  撞号守卫按实录事故形态（本地 v0.1.53 ⇒ bump v0.1.54 撞远端既有 tag）应拒跑。

## [v0.1.47] — 2026-11-03
- #213：缺一个「重渲染已发布 Release 正文」的工具（回执有 rerender_receipt，Release 侧没有）

  **现象**：回执侧有 `scripts/rerender_receipt.py`（预览 / `--apply` / 只编辑原评论 /
  幂等跳过）⇒ 但**已发布的 GitHub Release 正文**没有对应工具 ⇒ 读路径一改
  （#214：嵌套 tag 改读根面），**已发布的 Release 正文就陈旧了**，却只能手工逐个
  `gh release edit`。

  **实测**：本轮 8 个嵌套 tag 全部命中该形态 ⇒ **6 个嵌套 tag 的 Release 正文
  「变更记录」只有一句发布关系说明**（内容为空）⇒ 读者在 Release 页面读不到这一版
  改了什么，而同一版的根 CHANGELOG 节里写着完整描述。

  现有的 `gen_releases.py` **只补建缺失的 Release**（`--apply` 只对「远端没有 Release
  的 tag」生效）⇒ **不会重渲染已有正文**。

  **修法**：新增 `scripts/rerender_release_body.py`：

  - **只编辑已有 Release 的正文**（`gh release edit <tag> --notes-file`）⇒ 不新建
    Release、不改 tag、不改 issue 状态；
  - **正文来源 = `gen_releases.build_notes()`**（与发版时**同一份代码**）⇒ 不另造一套
    渲染口径，避免「工具渲染的」与「发版时渲染的」分叉；
  - **默认只预览**（打印「当前正文 vs 新正文」的逐行差异），`--apply` 才写；
  - **幂等**：正文逐字节一致 ⇒ 明确报「无需改动」并跳过（**不许**重复改写已发布内容）
    ⇒ 判据是**逐字节相等**而非弱特征（#154 的教训）；
  - **fail closed**：tag 不存在 / Release 不存在 / 渲染不出「变更记录」段 ⇒ 报错退出、
    **不写**（**不许写出空正文**——空正文比陈旧更糟：读者连「有改了什么」都看不到）；
  - **必须逐条留痕**：写进哪个 tag、旧正文备份落盘（可回滚）；
  - **只对明确点名的 tag 生效** ⇒ 不允许「全仓所有 Release 重刷」这种默认动作。

  **实测生效**：本轮已用它把 6 条陈旧的 Release 正文重渲染完成（registry
  `nacos/v0.1.3`+`nacosimpl/v0.1.4`、bootstrap `nacos/v0.3.10`+`obs/v0.2.14`、
  timertask `redis/v0.2.7`、kitex `…/kitexotel/v0.7.6`）⇒ 正文「变更记录」现在含
  完整变更描述；重跑报「正文已一致 ⇒ 无需改动」（幂等）。

  **影响面**：新增脚本一个（`scripts/rerender_release_body.py`）+
  自测一个（`scripts/rerender_release_body_selftest.py`）+ `audit.yml` 接入该自测；
  **不改** `gen_releases.py` 的渲染口径、不改发版流程、不改退出码语义。

  **验证**：自测 10 条全绿（默认只预览 / `--apply` 才写 / 幂等 / 幂等判据非弱特征 /
  三种 fail closed / 正文来源同一份代码 / 参数解析 / 只对点名 tag 生效）；变异自证
  3/3 全部**精确**转红（写入门槛去掉 ⇒ 1 条转红；幂等判据放宽 ⇒ 3 条转红；
  fail closed 去掉 ⇒ 1 条转红）。

## [v0.1.46] — 2026-11-03
- #214：嵌套 tag 的回执/Release 应读承载变更描述的那一面（根面优先）——#208 的读路径续修

  **现象**：`gen_releases.changelog_section()` 对嵌套 tag **优先读** `<sub>/CHANGELOG.md`
  的 `[vX.Y.Z]`，而那一面按仓内约定**只写发布关系说明**（「跟随父仓发版（release_train
  嵌套 train）」），**变更描述记在根 CHANGELOG 的 `[<sub>/vX.Y.Z]` 节**。

  ⇒ 回执（`close_issue.py`）与 Release 正文（`build_notes`）读到的都是「只有发布关系
  说明」那一面 ⇒ 回执的「本条修复」= 一句发布关系说明 ⇒ **读者读不到「这条到底改了什么」**。

  **实测**：本轮 8 个嵌套 tag 全部命中该形态；4 条已发布回执
  （`registry#49`、`bootstrap#70`、`timertask#68`、`kitex#86`）降级（号绑上了，
  entries=1，但绑到的是发布关系说明）；另有 6 个嵌套 tag 的 Release 正文「变更记录」
  是空的。

  **根因**：**读路径**与**写路径**各修一半——#208（v0.1.45）让嵌套面**写**得如实了，
  但回执/Release 仍然**读**嵌套面 ⇒ 写对了没人读。

  **修法**：嵌套 tag 的读取改为 ① **先读根 CHANGELOG 的 `[<sub>/vX.Y.Z]`**（承载变更
  描述的那一面）→ ② **再回退** `<sub>/CHANGELOG.md` 的 `[vX.Y.Z]`（历史形态）→ ③ 都没有
  则返回 None（调用方回退 CHANGELOG 链接）。根 tag 行为不变。

  ⚠️ 改优先级不是措辞问题：已发布产物（Release 正文 + 回执）都照这一面渲染 ⇒ 改优先级
  **连已发布的回执一起修好**（重渲染即可，**不必改已发布文件**）。

  ⚠️ 写回门禁的 `--nested` 是「**显式指定目标**」，不是「自动选择」⇒ **不许**被
  「口径统一」顺手翻转（两处读法相同 ≠ 语义相同）⇒ 已用变异自证钉住。

  **影响面**：只改 `scripts/gen_releases.py` 的 `changelog_section()`；新增
  `scripts/changelog_section_selftest.py`；`audit.yml` 的 selftest job 接入该自测
  （含变异自证）。不改判据、不改退出码语义、不改 tag/Release 流程。

  **验证**：新自测覆盖 5 类形态全绿；变异自证 3/3 全部**精确**转红（含「写回门禁被
  顺手翻转」⇒ 1 条转红）；既有自测（`release_train_selftest` /
  `release_train_requires_selftest` / `close_issue_selftest` /
  `rerender_receipt_selftest` / `close_issue_locate_selftest` /
  `maintenance_check_selftest`）全绿、无回归；`py_compile` 全绿。

## [v0.1.45] — 2026-11-03
- #208：只发嵌套模块时，嵌套 CHANGELOG 写进**假陈述**（父模块一并发布）+ 嵌套回执定位不到条目（fail-closed 门禁验错了那一份）

  **① 假陈述**：只发嵌套模块（父仓本次**不发**新版）时，`format_bullets()` 的嵌套分支写
  「随本次 train 的父模块一并发布（release_train 嵌套 train）」⇒ 这句话进了**已发布产物**
  （Release 正文 + CHANGELOG）⇒ 读者以为父仓也一起发了。⇒ 改为如实说明
  「随本次 train 一并发布（只发嵌套模块，父模块本次不发版）」。

  **② 嵌套回执定位不到条目**：回执（`close_issue.py`）读版本节走
  `gen_releases.changelog_section()` ⇒ **嵌套 tag 优先读 `<sub>/CHANGELOG.md`**
  （文件不存在才回退根面）；而嵌套分支**丢弃 `--changelog` 的 bullet** ⇒ 嵌套版本节里
  没有 issue 号 ⇒ 定位器 `entries=0` ⇒ 回执降级成「提到本 issue 但没绑到具体条目」
  ⇒ 读者读不到「这条到底改了什么」。⇒ 现在把 issue 引用写进嵌套面的 **bullet**。

  **③ fail-closed 门禁验错了那一份**：`check_new_section_binding()`（#162）**只验根面**
  ⇒ 嵌套面（真正被回执读取的那一份）从没被验过 ⇒ 门禁给出的是**假保证**。
  ⇒ 改为**逐面校验**（根面 + 嵌套面），任一面绑不上就中止发版。

  **④ 顺带修一处假绿**：`release_train_selftest.py` 的用例3f 断言「只发嵌套 ⇒ 应当被
  拦下」——那是 **#203 把守卫改成条件守卫之前**的旧行为；它之所以还绿，是因为 fixture
  不是 git 仓、命令因**别的原因**退出 1 ⇒ **蒙对的**。⇒ 改为断言「require 全已发布时
  **不得**被一刀切拦下」（放行/拒绝两分档由 `release_train_requires_selftest.py` 的
  用例 11-14 覆盖，那层有牙齿）。

  **影响面**：只改 `scripts/release_train.py`（`format_bullets` /
  `check_new_section_binding` / `ensure_changelog` 的「版本节已存在」分支）与
  `scripts/release_train_selftest.py`；不改判据（check f 依赖可解析）、不改
  tag/检查/Release 流程、不改退出码语义。

  **验证**：自测新增用例 4g/4h/4i/4j 全绿；变异自证 2/2 全部转红（嵌套面退回旧行为
  ⇒ 3 条转红；门禁只校验根面 ⇒ 1 条转红）；`release_train_requires_selftest.py`、
  `close_issue_selftest.py`、`rerender_receipt_selftest.py` 仍全绿；`py_compile` 通过。

- #210：README「跨仓地板漂移不是漂移（audit 不检查）」与实现矛盾 ⇒ 订正口径

  该句写于 2026-10-19（pull-based 落地时），此后 2026-11-02 落了两道新门禁：
  `audit.scan_repo_floors()`（跨仓**根模块**形态）与 `audit.scan_repo_nested_floors()`
  （跨仓**嵌套模块**形态）——其注释自证：「嵌套模块对**别的**根模块的地板（如 bootstrap/nacos →
  concurrency）**同样是漂移**，且嵌套模块自己发版**不会自动带起**它对别仓的根模块地板」。

  ⇒ README 改为把两件事分开说：「下游**不必**跟着发新版」（pull-based 仍成立）+
    「**工作树**地板必须跟到最新」（audit 三道门禁会判红）+「**已发布产物**的滞后只能靠发新 tag 修」。

  顺带按复核班的裁定给 **v0.1.40 节**的旧读数加**免责句**（「覆盖面临每发一版增长，
  引用前必须重跑 `floor_claim_check.py` 取当前值」）——**数字不改**：那几处是 v0.1.40
  发布时刻的真值，改了就是篡改发布记录。

  **影响面**：只改 `README.md` 的说明文字；不改判据、不改脚本、不改发版流程。

## [v0.1.44] — 2026-11-03
- #205：`floor_claim_check_selftest --mutate` 的输出会让人误读成「自测挂了」（退出码其实是 0）

  **现象**：`--mutate` 会在每个变异体注入后跑一遍用例集，那些 ❌ 是**故意打红**的
  （用例**应当**转红 ⇒ 正是变异被抓住的证据）；但汇总行原写「**自测结果：❌ 有用例未通过**」
  ⇒ 「**红 ≠ 失败**」这条口径**没有自带在输出里** ⇒ 人读 CI 日志（selftest job）会误判成
  「自测失败」，而 CI 判的其实是**退出码**（0 ⇒ 绿）。

  与「输出必须自带口径」「0 告警不是证据」同族：**工具输出必须自解释，不能要求读的人
  知道上下文**。

  **修法**：新增 `_MUTATE_MODE` + `_mark()` ⇒ `--mutate` 下失败标记用 🔴（**预期红**），
  正常模式仍用 ❌ ⇒ 一眼能分「故意打红」与「真失败」；汇总行在 `--mutate` 下改成自解释文案
  「变异注入中（以下 🔴 为**预期红**，不代表自测失败；CI 判的是退出码，不是符号）」；
  **退出码语义不变**（CI 判退出码，不判符号）。

  **影响面**：只改 `scripts/floor_claim_check_selftest.py` 的**输出措辞与符号**；
  不改任何判据、不改用例、不改 `--mutate` 的转红集合比对逻辑。

  **验证**：正常模式 19 处 ✅ / 0 处 ❌；`--mutate` 3 个变异体各打一条自解释汇总行、
  末行「✓ 变异自证 3/3 全部精确转红」、退出码 0；`--live` 全绿；`py_compile` 通过。

  **复核来源**：复核班在干净临时克隆里 checkout PR #201 的 head（`a8a1159`）实跑确认
  正常模式 18 条全绿、`--mutate` 3/3 精确转红、退出码 0 ⇒ **实现与判据本身成立**，
  本条只针对**输出可读性**。

## [v0.1.43] — 2026-11-03
- #202：修 release_train「只发嵌套模块 ⇒ 无条件拒绝」的一刀切守卫——改为条件守卫（复用仓里已有的依赖可解析性判据）

  **缺陷本体**：#195 引入的守卫是**无条件**的——「本次 train 只有嵌套模块、没有父仓 `main=`」⇒ 直接拒绝，
  且文案写「若父仓本次无需发版（地板已就位），**不要**单独发嵌套模块」⇒ **这句逻辑是反的**：
  地板已就位恰恰是「可以单独发嵌套模块」的**前提**。

  **为什么这是死结**：要修的那批问题是「**仓库树已抬地板，但已发布产物还带旧地板**」——
  消费方 `go get <mod>@<tag>` 拿到的是**那个 tag 的 go.mod** ⇒ 抬了工作树**不会**改变消费方拿到的地板
  ⇒ 凡是产物落后都必须发新 tag（tag 不可重推）⇒ 而「只发嵌套模块」正是这条修法的**唯一形态**
  （工作树已抬 ⇒ 不需要发父仓新版本）⇒ 一刀切守卫把唯一修法堵死 ⇒ 只能带 `main=` ⇒
  父仓每发一版，**已发的子 tag 就又落后一次** ⇒ 要发两轮。

  **实测复现**（2026-11-03，main `606b300`）：`python3 scripts/release_train.py logx hlog=v0.1.7`
  ⇒ 直接拒绝。逐条 `git ls-remote` 核各待发嵌套模块的 require 远端 tag ⇒ **require 全部已发布**
  （logx v0.8.2 / registry v0.5.3 / core v0.12.1 / bootstrap v0.6.8 / nns v0.5.6 / metrics v0.1.10 /
  tracing v0.3.2 / pkg v0.31.2 / concurrency v0.23.3 / kitex v0.7.5）⇒ 只发嵌套**安全**；
  **真正需要同 train 的只有 `timertask/redis`**（require `timertask v0.2.7` 未发布）
  ⇒ 一刀切会误杀其余全部安全用例。

  **修法**：抽出 `nested_only_gate(repo, specs, tag_exists=None)`，**复用同脚本已有的精确判据**
  `check_requires_resolvable`（matrix-tools#148：每条 oekit require 要么**已在远端发布**、
  要么**本次 train 一起发**）⇒ 只有确有未发布 require 才拒绝；报错点名**哪个 require /
  期望的 tag 形态 / 修法**；**远端读不到 ⇒ fail closed**（读不到 ≠ 已发布，#85 口径）。
  ⇒ 纪律：「**精确判据 + 一刀切 = 误伤**」——守卫应复用仓里已有的精确判据，而不是另写一套更粗的。

  **顺带修分支名退化**：`chore/rel-{main_tag}` 在 `main_tag` 为空时会变成 `chore/rel-`
  ⇒ 无法区分批次 ⇒ 改用 `rel_slug`（多模块用 `+` 连接）。

  **自测（守卫层此前零覆盖）**：补用例 11–14（require 已发布⇒放行 / 未发布⇒拒绝且报错点名 /
  远端读不到⇒fail closed / train 带 `main=`⇒守卫不介入）；并给该自测新增 `--mutate` 变异自证模式
  ——原 docstring 声称「必须能在下列变异下转红」，但脚本里**从无任何机制验证过**（属「声称 ≠ 事实」）
  ⇒ **6 个变异体全部精确转红**（一刀切守卫 / 恒放行 / fail-open / 门禁恒绿 / tag 形态截断 /
  replace 块当 require）⇒ 已挂进 `audit.yml` 的 selftest job。

  **自证盲区一处（变异自证抓出用例自身的缺口）**：用例 5/5b 原用**单层**嵌套路径 `logx/hlog`
  ⇒「只取最后一段」这个退化对它**完全无效**（最后一段 == 完整子路径）⇒ 补用例 5c/5d
  （多层嵌套 `kitex/observability/tracing/instrumentation/kitexotel`）才抓得住
  ⇒ 纪律：**测「路径形态」的用例，路径必须有多层**。

  **端到端实测**：logx hlog / logx kitexlog / registry nacos / registry nacosimpl / bootstrap nacos
  **放行**；`timertask redis=v0.2.7` **正确拒绝**并报错点名「远端无 timertask@v0.2.7」。

  **影响面**：只改 `scripts/release_train.py` + 其自测 + CI 配置；不改发版流程语义、
  不影响任何既有 train 用法（父仓 + 嵌套同 train、只发父仓一律照旧）。

## [v0.1.42] — 2026-11-03
- #196：修工具自身的两处「输出/文档与事实对不上」——核验器注释读数过期 + release_train 只发嵌套模块漏出双空格文案与空分支名

  **① 地板类断言核验器的注释读数与工具自身输出对不上**

  `scripts/floor_claim_check.py` 的 `EXTRACTION_SCOPE` 注释块（工具自己的「提取口径披露」）写
  「宽口径候选 **10 条**、其余 **8 条**」，而工具**运行时**实际输出 **23 条 / 21 条**
  （同一份代码、同一份语料）⇒ 相差很大。

  根因：**覆盖面随已发布 Release 正文数增长**（每发一版 +1 个来源面）⇒ 宽口径候选数跟着涨；
  实测**同一分钟内**就跑出了 587 → 588 来源面、宽口径 21 → 23 条 ⇒ 注释里的数字是**某一刻的
  快照**，但长得像**恒定事实** ⇒ 读者会直接抄 ⇒ 而这正是本工具存在的意义（别让不可复现的数字
  冒充事实）。

  修法：注释数字更新为当前快照（23 / 21 / 588 来源面）并**显式标注快照基线**；加一句显式警告
  ——**每发一版覆盖面必增 ⇒ 引用前必须重跑本工具取当前值，别直接抄这里的数字**；并记下实测到的
  漂移速度（同一分钟 21→23 条）作为「为什么不能抄」的证据。

  ⚠️ **版本节本身也记这条**：本节的数字同样是快照（v0.1.40 / v0.1.41 节里写的覆盖面读数也
  已随发版而过期）⇒ **引用覆盖面数字必须带基线**（哪次 run / 哪个 origin/main commit）。

  **② `release_train.py` 只发嵌套模块时漏出双空格文案与空分支名**

  只给嵌套模块、不给 `main=`（`registry nacos=v0.1.2`）会一路漏下去，三处坏形态：
  **版本节文案出双空格**（`f"跟随 {repo} {main_tag} 发版"` 在 `main_tag` 为空 ⇒
  `"跟随 registry  发版"`）；**自动生成的分支名没有版本号**（`chore/rel-` ⇒ 无法区分批次）；
  **嵌套模块脱离父仓单独发版** ⇒ 下游解析失败（matrix-tools#148：父仓版本没发布就发嵌套模块，
  消费方直接解析失败）。

  修法：**加显式守卫（fail closed）**——只给嵌套模块就直接拒绝并给出正确用法；
  ⚠️ **守卫位置要紧**：放在 `preflight_gate` **之前**（用法错误要先于工作区检查报出，否则用户
  看到的是「须在 main 上（当前 ）」这类与真正问题无关的报错，实现时实测踩到）。
  另修 `format_bullets` 措辞：`main_tag` 为空时**不编造父模块版本号**，改说「随本次 train 的父模块
  一并发布」；`main_tag` 有值时文案**逐字不变**。

  **自测（新增 3e / 3f，按纪律「变异能转红才是」）**：3e = `main_tag` 为空时产出不得含双空格 /
  不得写父仓版本号；3f = 只发嵌套模块必须被守卫拦下且报错提到 `main=`（子进程跑真脚本 + 临时
  fixture 工作区 ⇒ 离线、不联网、不碰工作区）。**变异自证两条都精确转红**（守卫条件改
  `if False and ...` ⇒ 3f 转红；恢复旧的双空格写法 ⇒ 3e 转红 3 条断言）⇒ 有牙齿，不是摆设。

  **回归**：父仓 + 嵌套同 train、只发父仓、`format_bullets` 有 `main_tag` 时的文案 ⇒ **全部照旧**
  （旧有断言 3c/3d 仍绿）；`release_train_selftest.py` 全绿 + 既有绑定判据变异自证 2/2 仍转红；
  全 org 扫描结论不变（提取 2 条断言、均 IDENTICAL、为假 0、读不到 0）。

  边界：只改 `scripts/floor_claim_check.py`（**仅注释**）、`scripts/release_train.py` + 其自测；
  不改发版流程语义、不影响任何既有 train 用法。

  **③ `release_train` 必须支持「嵌套模块没有独立 CHANGELOG」的仓形态（发版链真实阻塞）**

  `insert_top()` 直接 `path.read_text()` ⇒ 对**不存在的** CHANGELOG 路径抛
  `FileNotFoundError` ⇒ **logx 仓根本发不了版**（版本节 PR 落不下去）。

  根因：`release_train` 假定每个嵌套模块都有自己的 `CHANGELOG.md`（仓根写 `## [<sub>/<ver>]`
  + 子目录写 `## [<ver>]`）⇒ 但这**不是全 org 的统一形态**——logx 的四个嵌套模块
  （hlog / kitexlog / sink / hertzlog）**全部没有**独立 CHANGELOG（版本节只记在根，形态
  `## [hlog/v0.1.6]`）⇒ `wanted_sections()` 产出的子目录面全部指向不存在的文件 ⇒ 必炸。
  （校验面 d 本身是对的：嵌套模块的 tag 核对读的是**仓根** CHANGELOG ⇒ logx 形态下根里写
  `## [hlog/v0.1.7]` 就能满足 ⇒ 只差「不要去读那个不存在的子文件」。）

  修法：`insert_top()` **文件不存在 ⇒ 返回 False（跳过该面），不新建空文件**。
  ⚠️ **不新建**是有意的：新建会造出「嵌套模块有独立 CHANGELOG」的**假形态** ⇒ 与 logx 的
  既有惯例不一致 ⇒ 反而制造新的漂移（audit 的嵌套 CHANGELOG 门禁口径会打架）。

  **自测（新增 3g）**：对不存在的路径调 `insert_top()` ⇒ 不得抛异常、须返回 False、且不得创建
  文件。**变异自证**：恢复旧的 `path.read_text()` ⇒ 3g **精确转红**（FileNotFoundError + 返回值
  断言双红）⇒ 有牙齿。
  ⚠️ 留档：3g 第一版只断言返回值，变异时**整个自测被异常中断**（而不是断言失败）⇒ 按「变异没
  转红 ⇒ 先查用例有没有触发条件」的纪律，改成**捕获异常**再判定 ⇒ 变异才真正被抓住。

  回归：`release_train_selftest.py` 全绿 + 既有绑定判据变异自证 2/2 仍转红；已有 CHANGELOG 的仓
  （registry / bootstrap / kitex / timertask）行为**逐字不变**。

## [v0.1.41] — 2026-11-03

### fix(tools)：地板类断言核验器的复核修正 + 全 org 扫描挂进 PR 门禁（PR #191）

`scripts/floor_claim_check.py` 随 v0.1.40 交付后被**独立复核**，查出 3 处缺陷 + **1 处我自己
写下的假断言**。本版逐条落地。

**① 仓级计数 bug ⇒ 输出自相矛盾（假干净）**

`scan()` 里 `in_claims` 在**文件**循环内重置，而「N 个仓无此类断言」在**仓**级读的是**最后一个
来源面**留下的值 ⇒ 一个仓只要最后一个来源面没断言就算成「无断言」。实测：全 org 扫描输出
「**其中 25 个仓无此类断言；提取断言 2 条**」⇒ 同屏自相矛盾，且与「为假 0」叠读成「所有仓都没
这类断言 ⇒ 没有假断言」= **假干净**。
⇒ 改为**仓级累加**（每个仓重置）⇒ 全 org 复跑报 **24**（25 仓 − 有断言的那一个）。

**② 发布面硬编码本地脚本 ⇒ CI 里第二个发布面零覆盖**

旧实现读共享克隆里的本地脚本绝对路径 ⇒ CI 里该文件不存在 ⇒ **25 个仓的 Release 正文全部读不到**
⇒ 第二个对外可见面覆盖率为 0（不静默：会进 `releases_unreadable` 并打印 ⚠️）。
⇒ 改走仓内标准读取层 `scripts/ghsafe.py::gh_json`（自带重试 / 「读到空 ≠ 事实为空」/ 错误语义），
CI 里靠 audit job 已有的 `GH_TOKEN`。

**③ ★ 我那句 CI 约束是假断言 —— 已就地更正**

v0.1.40 版本节写「CI 只 checkout 本仓且 `fetch-tags: false` ⇒ 全 org 扫描不进 PR 门禁」。
**独立复核实测推翻**：`fetch-tags: false` 在本仓 workflow 里 **grep 全 0**（**它根本不是
`actions/checkout` 的开关** —— checkout 没有这个参数名）；且 audit job **逐仓 plain
`git clone` 全矩阵**（实测新克隆 core 带 **14 个 tag**，含 v0.6.0 / v0.9.2 / v0.12.1）
⇒ **核验层要的 tag 树在 CI 里就在** ⇒ 真障碍不是「读不到 tag」，
而是「读不到 Release 正文」（见 ②）。
> ⚠️ **本段机制措辞再订正（2026-11-03 二次复核）**：上一版此处写「`actions/checkout@v7`
> **默认即带 tag**」——**这句本身不准确**：`actions/checkout` 的 `fetch-depth` **默认为 1
> = 浅克隆 ⇒ 不带 tag**（实测：`git clone --depth 1` ⇒ core **0 个 tag**；plain
> `git clone` ⇒ 14 个 tag）⇒ **checkout 本身确实拿不到别仓 tag**。⇒ 真正让 tag 树在 CI 里
> 存在的是 **audit job 逐仓 plain `git clone`**（绕开 checkout），**不是** checkout 的默认行为。
> ⇒ **结论方向不变**（全 org 扫描**能**进 PR 门禁，已真挂上，见 ④），**变的是机制归因**。
⇒ **已发布内容里的假话要就地更正**：`main` 上 v0.1.40 节的该段已改写为如实表述（并注明「本段
初版为假，已就地更正」），v0.1.40 的 **Release 正文**同步更正；**tag 快照不动**（本仓红线）。
⇒ 讽刺点：这正是本护栏要抓的那类错误（可证伪的断言没按当前事实取证）—— **自己先被抓到了**。

**④ 全 org 扫描真挂进 PR 门禁**

audit job 新增一步跑扫描（`MATRIX_BASE=$PWD/repos`）：**发现「为假」的断言 ⇒ 退出码 1 ⇒ PR 直接红**；
读不到的面按「读不到 ≠ 成立」单列 ⚠️ 不阻断。
⇒ 此前只有**离线自测**在 CI 里 ⇒ 「工具已合入」不等于「护栏已生效」；本版才是真的生效。

**⑤ `--no-releases` 离线档** —— 让自测能在**不联网**的 fixture 工作区上跑 `scan()`。

自测：**15 条**用例（含新增的仓级聚合用例，用 fixture 工作区钉住）⇒ **变异自证精确转红**。

## [v0.1.40] — 2026-11-03

- #187：新增地板类断言核验器——把「逐字节未变」「零行为风险」落到 git 对象层去核

  各仓 CHANGELOG 里有一类**可证伪**的地板断言（「`core/lifecycle` 逐字节未变，抬地板只带动
  修复传递」这类话）。它**可以**被机器核（两版本该包路径的文件清单 + blob sha 全一致才算
  成立），但此前**没有任何门禁**去核 ⇒ 假断言能随版本节 + GitHub Release 对外发布。

  已真实发生过一次：`logx v0.8.1` 版本节第 2 条写着「logx 唯一用到的 core/lifecycle
  **逐字节未变**」——**实测为假**（core v0.9.2 → v0.12.1 之间 `lifecycle/manager.go` **+5 行**：
  `Listen` 补 `defer signal.Stop(ch)` ⇒ 第二次 Ctrl-C / 容器 SIGTERM 不再终止进程；且经
  `logx/shutdown` 的 `type Manager = lifecycle.Manager` **类型别名转发**穿透到 logx 用户）。
  **根因不是笔误**：那句断言的原始出处 `logx#22` 在 core v0.6.0 → v0.9.2 区间**经核成立**，
  被**照抄**到新区间却没重新取证 ⇒ 「可证伪的断言」必须按**当前**依赖区间取证。

  新增 `scripts/floor_claim_check.py`：把断言落到 git 对象层去核 ⇒ `IDENTICAL`（成立）/
  `DIFFERS`（**为假**）/ `UNVERIFIABLE`（读不到 ⇒ **不并入绿**）。三条口径纪律：

  **① 否定语境不是断言**：断言词若出现在**被否定的引用**里（「初版此处写「…逐字节未变…」
  **不成立**」）⇒ 不算待核断言。**不是可选优化** —— 那条被更正过的 bullet 里**原文引用了旧假句**
  并声明其不成立 ⇒ 不过滤的话，护栏上线第一件事就是把「刚更正对的那条」判成假（自己打自己）。
  判定作用域限定在**引用段**与**同一子句**内 ⇒ 同一 bullet 里「一条活的 + 一条被否定的」仍能
  提取到活的那条（自测 M9b 专门盯这条）。

  **② 读不到 ≠ 成立** ⇒ `UNVERIFIABLE` 单列，不并入绿。

  **③ 「0 告警」不是证据，「变异能转红」才是** ⇒ 自测每条用例写死期望判定。

  CI 约束（**本段初版为假，已就地更正**）：初版写「CI 只 checkout 本仓且 `fetch-tags: false`
  ⇒ 全 org 扫描不进 PR 门禁」——**复核班实测推翻**：`fetch-tags: false` 在本仓 workflow 里
  **grep 全 0**（**它不是 `actions/checkout` 的开关名**）；且 `audit.yml` 的 audit job
  **逐仓 plain `git clone` 全矩阵**（实测新克隆 core 带 **14 个 tag**，含 v0.6.0 / v0.9.2 /
  v0.12.1）⇒ **核验层要的 tag 树在 CI 里就在** ⇒ 真障碍不是「读不到 tag」，而是「读不到
  **Release 正文**」（旧实现硬编码本地脚本路径）⇒ 已改走仓内标准读取层 `ghsafe.gh_json`
  ⇒ 全 org 扫描**已挂进 PR 门禁**（见 v0.1.41）。门禁里仍保留**离线自测**（自造 fixture
  git 仓，不联网、不依赖工作区）⇒ 它的作用是证明**判据本身有牙齿**，与真实语料扫描是两件事。
  > ⚠️ **机制措辞订正（2026-11-03 二次复核）**：初版更正写「`actions/checkout@v7` 默认即带
  > tag」——**不准确**：`fetch-depth` 默认 1（浅克隆）⇒ checkout **本身不带 tag**（实测
  > `--depth 1` ⇒ core 0 个 tag）⇒ 让 tag 树进 CI 的是 audit job 的 **plain `git clone`**。
  > **结论方向不变**（全 org 扫描能进 PR 门禁），**变的是机制归因**。

  验收：离线自测 **14 条用例全绿**、变异自证精确转红；`--live` 加跑 ⇒ 嵌套模块 CHANGELOG
  枚举 **7 份**（全 org 真实值，嵌套侧不是假干净）、已更正那版的 Release 正文 ⇒ 提取
  **0 条**断言；真实语料全 org 扫描：25 仓 / 586 文件（25 根 + 7 嵌套）/ 554 个 Release 正文
  ⇒ 提取 **2 条**断言（同一句的两个发布面）⇒ 判定均 **IDENTICAL（真）**、**假断言 0**、
  `nested_unreadable=0`、`releases_unreadable=0`（无静默跳过）；宽口径候选 21 条、单列
  19 条（属**别的断言类**，人工判读）⇒ 口径随结论一起披露，不静默漏掉。

  > ⚠️ **本节数字是 v0.1.40 发布时刻的快照**——覆盖面随已发布 Release 正文数增长
  > （每发一版 +1 个来源面）⇒ 宽口径候选数也跟着涨。⇒ **引用前必须重跑**
  > `python3 scripts/floor_claim_check.py` 取当前值，**别直接抄这里的数字**
  > （脚本里 `EXTRACTION_SCOPE` 那份基线同样带此警告）。

关联：issue #187（本次交付）、另一仓那次假断言的更正链（该仓 v0.8.1 版本节与 Release 正文已同步）。

## [v0.1.39] — 2026-11-03

### fix(tools)：写回门禁的 --all 必须覆盖嵌套模块的 CHANGELOG（PR #185）

`scripts/check_writeback.py` 的 `--all`（全库 dry-run）报「✓ 全库 dry-run 干净（0 处告警）」
时，**嵌套模块的版本节根本没进扫描** ⇒ 这是**假干净**（违反工具自己的「读不到 ≠ 没有」原则）。

嵌套模块的版本节住在**自己的** `CHANGELOG.md` 里，全 org 共 **7 份**：`bootstrap/nacos`、
`bootstrap/obs`、`kitex/istio`、`kitex/observability/tracing/instrumentation/kitexotel`、
`registry/nacos`、`registry/nacosimpl`、`timertask/redis`。
⇒ 而 `--all` 原先**只扫根 `CHANGELOG.md`** ⇒ 嵌套侧的写回（那才是真落笔的地方）从未被检查。

三处改动：

1. **`--all` 自动枚举嵌套模块的 CHANGELOG**
   判据 = 子目录里有 `CHANGELOG.md`，**不要求**有 `go.mod` —— 门禁输入可能是只装了
   CHANGELOG 的快照布局（`MATRIX_BASE`：根放占位 go.mod、嵌套目录只放 CHANGELOG.md）
   ⇒ 若把 `go.mod` 当必要条件，嵌套模块在快照布局下**一个都发现不了**
   ⇒ 门禁又变回「假干净」（实现时实测踩过：注入的违规新代码也没抓到）。
   已排除 `vendor` / `testdata` / `node_modules` / `.git` / `.github` 等目录。
2. **嵌套模块的版本号限定成 `<sub>/<ver>`**
   allowlist 的约束键含 `version` ⇒ 不限定的话 `registry/nacos` 的 `v0.1.0` 与
   `registry/nacosimpl` 的 `v0.1.0` **撞键** ⇒ 一个模块的告警会被另一个模块的豁免
   条目放过去（fail-open）。单条模式（`--num`）同步限定 ⇒ 两种模式**同一个键**
   ⇒ 用 `--all` 归档一次即可，单条复核不会再出现「归档完了还是红的」。
3. **按约束键去重**
   根里的镜像节与嵌套文件里的节**真镜像**时会被扫两遍 ⇒ 同一条告警出现两次 ⇒
   输出虚胖、归档表也虚胖 ⇒ 按 allowlist 入库用的**同一套约束键**去重。
   ⚠️ 根镜像与嵌套节**内容可以完全不同**（实测 `bootstrap/nacos` v0.3.7：根 = 父模块
   地板变更、嵌套 = `#33` 补记）⇒ 不能靠「跳过镜像」去重。

自测：新增 C18–C21 四个用例 + 变异 M6 ⇒ 变异自证 **6/6 全部精确转红**（红得精确：
不该红的用例必须还绿着）。

验收（合入后 main 上重跑）：全 org **25 仓** `--all` **0 条未豁免告警**
（findings 合计 50 条**全部**命中 allowlist）、**7 个嵌套模块**全部进扫描、
allowlist **二次归档逐字不变**（**76 条**、约束键集合一致、**已有条目的 reason 零改写**）
⇒ 幂等。

关联：PR #185（实现）、matrix-tools#180（门禁本体）、v0.1.38（allowlist 归档全视角）。

## [v0.1.38] — 2026-11-02

### fix(tools)：写回门禁的 allowlist 归档只取单侧视角 + 只覆盖 matrix-tools 自己（PR #183）

`scripts/check_writeback.py`（v0.1.37 随 matrix-tools#180 引入）是「落笔 ⇒ 跑门禁 ⇒
才允许提交」的写回前置门禁。复核时实测撞到它**归档侧**的两个缺口——门禁本身抓得对，
但**归档**没把历史形态记全 ⇒ 「归档完了还是红的」。

**缺口①：归档只取单侧视角 ⇒ 多号 bullet 的另一侧盖不住**

`--write-allowlist` 原先只按 `--all` 把「自己的号」取成 bullet 绑定的**第一个**号
⇒ 一条 bullet 覆盖本仓多个 issue（**合法的历史形态**）只会报出**一侧**。
⇒ 用 `--all` 的结果归档 allowlist，键里的 `num` 对不上另一侧 ⇒ 单条模式改以另一个号
为目标时**照样红** ⇒「归档完了还是红的」。

实测样本：`concurrency v0.5.0` 的 `FanInErr` 那条 bullet 同时带 `#9` 与 `#7`
（写回 #9 时落的那条）；`pkg v0.22.0` 的「（#63、#64、#65）」、`pkg v0.26.0` 的
#104~#107 同型。

⇒ 新增 `all_perspective_findings()`：**每个绑定号都当一次「自己的号」**再取并集
（外加只看跨仓号那一路）⇒ 两侧都归档。**报告**口径不变（`--all` 仍报一侧），
只有**归档**改成全视角。

**缺口②：去重按整条（含 reason）⇒ 同一条目重复入库**

allowlist 去重原先按整条 JSON 比 ⇒ 同一条目只差 `reason` 写得不一样就会**重复入库**
⇒ 表越滚越大、越滚越难读。
⇒ 去重改按**约束键** `allowlist_key()`（repo / version / num / category / bullet，
**不含 reason**）⇒ 同键条目互相等价，reason 不同不重复入库。

**另补齐业务仓的历史既有形态**

首跑只把 allowlist 归到了 matrix-tools 自身（17 条）⇒ **业务仓**的历史真实形态
会被当成「新增的写错」误报 ⇒ 门禁在业务仓恒红、形同虚设。
⇒ 实测全 org **25 个**有 `CHANGELOG.md` 的仓（32 次 dry-run，含 bootstrap/nacos、
bootstrap/obs、kitex/istio、kitexotel、registry/nacos、registry/nacosimpl、
timertask/redis 等嵌套节）⇒ **35 处**历史既有形态告警（跨仓归属引用 27 处：
`oekit/oekit#104`、`matrix-tools#6`、`pkg#4`、`oekit/metrics#31`…；本仓多号 bullet
8 处）⇒ **逐条核过全部是历史上真实存在的形态**（不是写错）⇒ 归档进 allowlist
（17 → **76 条**）。

实测（合入后 main 上重跑）：32 次 `--all` **0 处**告警；matrix-tools#169 的 **46 条**
目标逐条**单条模式** **0 告警 / 0 目标缺失**；二次归档 **0 新增**（原地写回后
allowlist 文件**逐字不变** ⇒ 幂等）；注入变异 **4/4 全被抓**（门禁仍有牙齿）。

自测：新增 2 用例（C16 多号 bullet 的归档必须覆盖**两侧**、C17 按**约束键**去重）
+ 2 变异（M4「归档只取一侧视角」⇒ C16 转红；M5「去重按整条（含 reason）」⇒ C17 转红）
⇒ 变异自证 **5/5 全部精确转红**（每条变异的**转红集合都写死**并逐条核对：
不该红的用例必须还绿着）。

关联：PR #183（实现）、matrix-tools#180（门禁本体）。

## [v0.1.37] — 2026-11-02

- #180：写回版本节前加前置门禁——目标 bullet 里混进别仓/本仓其它的号就告警（张冠李戴的入口）

  批量把 issue 号写回 CHANGELOG 版本节时，今天实测踩到一个真实缺陷：修复 PR 的标题
  为了关联/致敬**带了别的仓的 issue 号**（实测形态：`chore(tracing): 测试依赖的 sqlite
  驱动换成纯 Go 实现…（关联 gormx 的 36 号）`）——直接抄进版本节的 bullet 首行 ⇒
  那个号被**绑到 tracing 的那条 bullet** ⇒ 那个 issue 的回执**张冠李戴**。

  改法：新增 `scripts/check_writeback.py`——**落笔 ⇒ 跑门禁 ⇒ 才允许提交/推送**。
  给定「本仓 + 目标版本节 + 要写回的本条号 N」，**只查目标 bullet**（首行 + 缩进续行），
  混进下列三类号就告警：

  - `cross_repo`：别仓的号（`otherrepo#M`）⇒ 张冠李戴风险
    （⚠️ 定位器弱形态加左边界之后，这种强形态引用不会再被当成本仓的号绑定，
    但仍会**被人读成**「这条讲的是别仓那个号」⇒ 仍要告警，防人工抄错）；
  - `same_repo_other`：本仓的其它号（强形态 `repo#M`，M ≠ N）
    ⇒ 写 N 会让**两个 issue 共用一条目** ⇒ 归属歧义；
  - `bare_other`：裸弱形态 `#M`（M ≠ N、无仓名前缀）⇒ 归属不可判定
    （按定位器弱形态那版的口径，它**会被当成本仓的号绑定**）。

  **不告警**：`PR #M` / `PRs #M` / `pull/149` 这类 **PR 引用**
  （定位器会**先剥离 PR 引用再判**：PR 与 issue 共用编号空间）；
  **顶格段落 / 缩进非 bullet 段落**（不产生条目绑定 ⇒ 不构成张冠李戴——
  matrix-tools 自己的惯例正是把血缘号**顶格**声明）。

  判据**不共享**定位器的实现：不 import `gen_releases.locate_issue_entries` /
  `mentions_issue` / `_pr_only_mentions` ⇒ 门禁**自己**扫、自己判形态
  （否则就是「用被检对象验被检对象」：定位器一改口径、门禁跟着变 ⇒ 门禁形同虚设）。

  配套：allowlist（按 repo / version / 号 / bullet 片段豁免，路径可配；
  **首跑先归 allowlist** ⇒ 后续只报**新增**的形态）、`--json` 机器可读输出
  （供批量写回流程消费）、退出码**有告警 ⇒ 非 0**（fail closed 友好）。

  实测（真实语料：已发布 main 的 CHANGELOG）：`--all` dry-run 报出 **17** 处，
  逐条核过**全部**是**历史上真实存在**的形态（跨仓引用 10 处 + 续行里漏出的
  别的号 7 处）⇒ 首跑归进 allowlist；归完再跑 ⇒ **0 处告警**（17 处全部豁免）
  ⇒ 后续只报**新增**的形态。

  自测：新增 17 组用例（跨仓号 / 本仓其它号 / 裸号 / PR 引用不告警 /
  顶格段落不告警 / **上游文本含目标短语但不在目标位置** / 续行漏号 /
  allowlist / `--all` dry-run / `--json` 形状 / CLI 端到端 / 嵌套节 /
  版本节读不到 ⇒ 退出码 2 / 判据不共享定位器实现 / allowlist 读不懂 ⇒ 报错退出）
  ⇒ 变异自证 3（子串 `in` 判存在 / 不做 bullet 块限定 / 门禁完全失效）
  ⇒ **3/3 精确转红**（每条变异的**转红集合都写死**并逐条核对：
  不该红的用例必须还绿着）。

血缘（**顶格声明**：这些号**故意不放 bullet 里**——放在 bullet 的首行或续行里都会被
定位器当成那条 bullet 的绑定项 ⇒ 那些 issue 的回执若引用本版就会**张冠李戴**）：
定位器弱形态加左边界 #172、续行里不许出现别的 issue 号 #154、
批量写回清单 #169、幂等判据改用动作痕迹标记 #170。

关联问题单：matrix-tools#180。

## [v0.1.36] — 2026-11-02

- #175：rerender 的 apply 路径加 fail closed 门禁——定位不到本条就不改已发布的评论

  `scripts/rerender_receipt.py` 原来**只看「产物长什么样」，不看「有没有定位到本条」**：
  定位不到时照样把 warn 形态写进**已发布**的评论 ⇒ 两种后果：

  - **可能把本来能对上的回执改成更差的形态**：上游已写回版本节、只是**本地
    checkout 陈旧**（渲染读本地工作树、不是 tag 快照 ⇒ 忘了 `git pull --ff-only`
    就会读到改前的节）⇒ 定位器在陈旧的节里找不到 ⇒ 写出「无法从版本节判定」；
  - **批量作业里必然双重写**：写回前的回执先写一次 warn、回头写回版本节后
    **再重写**一遍 ⇒ 同一评论被改两次。

  改法：apply 前判「产物是否**绑定到了本条**」⇒ 没有 ⇒ **不改**、保持原评论，
  并明确报「定位不到本条 ⇒ 未改动」（返回失败 ⇒ 批量作业看得见，不静默跳过）。

  判据 = **变更内容段的第一行**形如 `**本条修复**（…）：`：

  - **行锚定**（不是子串 `in`）：warn 文案与版本节叙述里都可能出现「本条修复」
    四字 ⇒ 子串判据会**假绿放行**（该拦的没拦）；
  - **只看第一行**：warn 形态的变更内容段后面会附**整段版本节** ⇒ 版本节里某行
    以 `**本条修复**` 开头时，「有没有这一行」会假绿；
  - **只看变更内容段**：头部/尾部（Release 行、合入证据行）不参与判断。

  逃生口 `--allow-unlocated`：确实要写「无法定位」形态时**显式要求** ⇒ 责任在
  调用方。预览（默认）会提示「门禁会拦下」——不许静默拦住。

  实测（真实语料：已发布 main + 写回合入**前**的 CHANGELOG 快照；判据用行锚定正则）：
  写回前 **13/13** 被拦下、已发布 main 上 **0/13** ⇒ **零误伤**。

  自测：新增 5 组用例（门禁拦下 / 逃生口 / 零误伤 / 子串判据假绿 / CLI 端到端）
  ⇒ 变异自证 7 ⇒ **9 条，9/9 精确转红**（含「门禁完全失效」「门禁改用子串判据」）。

血缘（**顶格声明**：这些号**故意不放 bullet 里**——放在 bullet 的首行或续行里都会被
定位器当成那条 bullet 的绑定项 ⇒ 那些 issue 的回执若引用本版就会**张冠李戴**）：
幂等判据改用动作痕迹标记 #170、回执文案不做事实断言 #158、定位能力 #153、
「续行里不许出现别的 issue 号」#154、批量写回清单 #169。

关联问题单：matrix-tools#175。

## [v0.1.35] — 2026-11-02

- #172：定位器弱形态 `#N` 加左边界——跨仓同号不再被当成本仓的号绑定（避免回执张冠李戴）

  定位器（`gen_releases.mentions_issue`）的**弱形态**判据是「行里出现 `#N`」，
  **不检查 `#` 前面是不是别的仓名** ⇒ 一行里写的 `pkg#46` 会被当成
  **matrix-tools 自己的 #46**（该仓的编号空间）⇒ 同号 issue 的回执可能**张冠李戴**。

  实测（已发布 main）：matrix-tools 自己的 **v0.1.6** 版本节里有一行
  「- 本轮实测：pkg#46 / pkg#48 / concurrency#56 三条回执全部没落地」，
  用已发布的定位器问「#46 在这一节里绑到哪」⇒ `entries = 1`，绑到的正是
  那条讲 pkg#46 的 bullet。issue 号在 org 内**大量重号**（每仓都有 #46/#56/#85…）
  ⇒ 极易踩中。

  改法：弱形态加**左边界**（`#` 前面不能是词字符或 `#`）——
  `（#46）` / `见 #46、#47` / `#46：修好了` 仍命中（前面是标点/空格）；
  `pkg#46` / `concurrency#56` 不再命中（前面是字母）；
  `##1620` 不再命中；强形态 `<repo>#N` 由强形态分支单独命中，不受影响。

  两处口径统一：`mentions_issue()` 与 `_pr_only_mentions()` 共用同一个
  `weak_issue_re()` ⇒ 不会「一边改了另一边没改」（口径分裂正是
  **定位能力** #153、**续行里不许出现别的 issue 号** #154、
  **回执文案不做事实断言** #158 这一族的根因）。

  回归（全 org 25 仓 522 个版本节 × 121 个候选号，旧实现 vs 新实现对照）：
  绑定发生变化的组合 **37 处**，逐条裁定**全部**是「跨仓号被当本仓号」的误绑
  被消除，**零**真绑定被误伤、**零**处绑定发生位移。

  自测：新增 9 组断言 + 2 组变异（跨仓号被当本仓号 ⇒ 转红；
  pr_only 认跨仓号造成口径分裂 ⇒ 转红），变异自证 **9/9 全部转红**，
  且逐条核过每个变异**真的改了被检行为**（不是「变异无效」被误记成「断言没牙齿」）。
  既有 8 个 selftest 全 PASS。

  ⚠️ 一处对 issue 正文的更正：issue 正文写「`_pr_only_mentions()` 对 `pkg#46`
  也会返回 True」——**实测不成立**（它的第一道检查是「抹掉 PR 引用后还在 ⇒
  它是 issue 引用 ⇒ return False」⇒ 跨仓号会通过这道检查 ⇒ 旧逻辑同样不把
  跨仓号判成 pr_only）⇒ 真正要保证的是**口径一致性**，不是「pr_only 也错」。

## [v0.1.34] — 2026-11-02

- fix(tools): rerender_receipt 的幂等判据改用「动作痕迹」标记——不再与「定位结果」耦合（#170）

  旧判据是「正文含 `**本条修复**`」⇒ 两个方向的坑都在这一处：

  - **与「定位结果」耦合**：`entries=0`（定位不到、产物走 warn 分支）时，产物
    **压根不含**这四个字 ⇒ 重跑**不跳过** ⇒ 同一评论被**重复 PATCH**
    （内容相同，但批量重跑会重复写、还会连带覆盖旧正文备份）；
  - **子串**匹配 ⇒ 旧回执**引用的版本节正文里**出现这四个字时 ⇒ 被误判成
    「已重渲染」⇒ **静默跳过** ⇒ **该改的没改**。

  改法：幂等判据换成与渲染结果**无关**的**动作痕迹**（正文末尾写一行
  `<!-- rerendered-by matrix-tools -->`，GitHub 不渲染、读者看不见），
  「已含该标记 ⇒ 跳过」⇒ **两个分支都幂等**；重渲时先剥旧标记再写新的 ⇒
  标记**恰好一份**（`--force` 也不会叠成两份）。

  ⚠️ 刻意**不**给 warn 分支补「**本条修复**」标记：那个标记的含义是
  「定位到了本条」，而 warn 分支**没有定位到** ⇒ 加上就是**假标记**。

  自测：新增 3 组用例（warn 形态幂等 / 误跳过回归 / 标记恰好一份）+ 2 组过渡用例；
  变异自证 4 条 ⇒ **7 条，7/7 精确转红**。

关联问题单：matrix-tools#170。

## [v0.1.33] — 2026-11-02

- feat(tools): 新增 rerender_receipt.py——历史回执按 issue 号重渲染，只编辑原评论（#163）

  #153 给回执加了「按 issue 号在版本节里定位本条修复」，但**只对今后新发的回执生效**：
  #153 之前发的那批（pre-#153 形态）把**整段版本节**当「变更内容」⇒ 版本节捆绑多条
  修复时，读者分不清哪一条是自己的。

  本版给出**把历史回执改写成新形态的能力**：

  - `scripts/rerender_receipt.py`：用**已发布的**定位器
    （`gen_releases.locate_issue_entries`）+ Release 正文这一第二证据源，
    重渲染一条**已有**回执的「变更内容」段；
  - **只编辑原评论**（`PATCH /repos/{o}/{r}/issues/comments/{id}`）——
    **不新发评论、不关单、不改 issue 状态**；
  - 默认**只预览**，`--apply` 才真改；改前把旧正文**备份**落盘
    （改已发布的评论必须有后路）；
  - **幂等**：已是新形态（正文含「**本条修复**」）⇒ 跳过（除非 `--force`）；
  - **不许猜**：没有回执、或有多条回执（不同版本）⇒ 明确报错（后者需 `--tag` 消歧）。

  测试：`scripts/rerender_receipt_selftest.py`（假 gh，不联网、无副作用）7 组用例 +
  **4 组变异自证**（4/4 精确转红），已注册进 `audit.yml` 的 `selftest` job。

- docs(changelog): 13 个 issue 号按发布事实写回各自版本节的 bullet 首行（#163）

  定位器**只能把 issue 号绑到一条 bullet**；而 matrix-tools 有 13 个历史版本节
  压根没点名自己的 issue ⇒ 那 13 条历史回执即使重渲染，也只能说「未绑定到具体条目」
  ⇒ 读者仍然分不清。

  写回位置依据：issue → 它的修复 PR（issue 时间线的交叉引用）→ PR 标题 →
  版本节里承载该修复的那组 `###` → 该组「改法 / 改动」里的对应 bullet；
  号一律只落在**首行**（续行里出现别的 issue 号会让回执张冠李戴）。
  三个组内本无 bullet 的版本节把承载修法的那行改写成 bullet，
  **文字一字未改**。

  验收用**已发布的定位器**逐条跑：恰好这 13 条由「绑不到（entries=0）」变为
  「绑到（entries=1）」，**无一条既有绑定发生移动**；已发布的 tag 快照不动。

血缘（**顶格声明**：这些号**故意不放 bullet 里**——放在 bullet 的首行或续行里都会被定位器
当成那条 bullet 的绑定项 ⇒ 那些 issue 的回执若引用本版就会**张冠李戴**）：
定位能力 #153、Release 正文第二证据源 #158、「续行里不许出现别的 issue 号」#154、
本轮写回涉及的三条历史回执 #115 / #125 / #148。

关联问题单：matrix-tools#163。

## [v0.1.32] — 2026-11-02

- fix(tools): release_train --issue 绑不到条目就别发版——fail closed，不再静默丢弃（#162）

  发版侧的「关联问题单」**只在版本节不存在时**才写进版本节；版本节**已存在**时
  只打印一行提示就继续 ⇒ 那些 issue 引用被**静默丢弃** ⇒ 版本照发、回执照发
  ⇒ 回执按 issue 号定位不到本条修复 ⇒ 回执讲成别的修复。

  触发形态：**同一版里修了两条 issue**（先为一条建了版本节，第二条的引用就丢了）；
  或版本节被别的 PR（docs 补记）先建出来。

  修法：新增绑定判据，用**回执同款**定位器判每条 issue 在目标版本节里是否**绑到
  具体条目**（只在「关联问题单」行里点名**不算**）；版本节已存在、建节、dry-run
  **三条路径都 fail closed**——绑不到就**中止发版**并给出可执行提示（把号写进对应
  bullet；该版本已发布时按**发布事实**补记，**已发布的 tag 快照本身不动**）。

  ⚠️ 判据必须与回执**同口径**（弱形态只认数字），不另立更严的规则——否则两边分裂。

  影响面：只影响**显式带 `--issue`** 的发版（既有批量发版脚本都不带 ⇒ 不触发）；
  存量版本节逐节核过，**没有任何一节的引用是未绑定的** ⇒ 存量无需补救。

  测试：selftest 追加 10 组判据 + 2 条变异自证（2/2 全部转红），并覆盖「送检正文
  要带 `- ` 前缀」这个坑（少了前缀会把正常写法误判成没绑到 ⇒ 误伤发版）。

关联问题单：matrix-tools#162。

## [v0.1.31] — 2026-11-02

- fix(tools): 回执「定位不到」的警告不许做事实断言——删掉「不含本条修复」（#158）

  定位判据只读 **CHANGELOG 版本节**；版本节里定位不到本 issue 时，旧实现写
  「下方是该版本的**全部**变更，**不含本条修复**」——「不含本条修复」是关于
  **该版本内容**的事实断言，而「版本节没点名」**推不出**它：一版可以捆绑多条
  修复、版本节只点名其中一部分 ⇒ 修复就在这一版里 ⇒ 这句话可能与事实相反。

  修法：**把「不知道」写成「不知道」**——警告只陈述**能判定的部分**
  （「本条修复的位置无法从版本节判定」），并新增 **Release 正文**这一证据源：
  Release 正文点名了本 issue ⇒ 明说「本条修复**很可能就在这一版里**
  （版本节漏记）」；读不到 Release 正文 ⇒ 当作「不知道」，不猜、不阻塞回执。
  PR 形态分支同理：原写「本 issue 的修复**不在这一节**」⇒ 改为「**没有被这一节点名**」。

  测试：selftest 追加 3 组判据 + 3 条变异自证（变异自证 4/4 → **7/7 全部转红**）。

关联问题单：matrix-tools#158。

## [v0.1.30] — 2026-11-02

- fix(tools): 回执的「变更内容」按 issue 号定位——引的是别的修复时明说（#153）

### 现象

`close_issue.py` 的回执里，「变更内容」整段取自**被引用版本的 CHANGELOG 版本节**
⇒ 若那一节没有记这条 issue 的修复，回执的「变更内容」就**与本 issue 无关**，
而脚本**静默**照发照关单——读者照着回执找不到「这条到底改了什么」。

### 根因：issue 号写在哪，两边分裂

回执读 **CHANGELOG 版本节**，而本仓现状是 **Release 正文的「合入记录」行点名
issue**、版本节里不写 ⇒ 回执永远定位不到本条对应的那一节。

### 影响面（全 org 已发回执逐条比对）

| 情形 | 条数 |
|---|---|
| 回执引用的版本节**提到**该 issue 号 | 122 |
| 回执引用的版本节**未**提到该 issue 号 | **32（21%）** |

⇒ ⇒ 硬阻断式门禁会把 32 条合法回执全挡住 ⇒ 本次**只提示不阻断**。

### 修法

- **回执侧**（`gen_releases.locate_issue_entries` + `close_issue.build_change_content`）：
  把版本节切成条目块（一条 bullet 及其缩进续行），按 issue 号定位属于本条的条目。
  定位到 ⇒ 该条目单独列出，其余变更折叠在 `<details>` 里；定位不到 ⇒ **明说**
  是哪一种定位不到（压根没提 / 只在叙述文字里提到、没绑到具体条目 / 这个号只以 PR
  形态出现过），并声明下方是**该版本的全部变更**、不含本条。三种说法必须分开——
  混成一句就是在替版本节编话。
  PR 引用要**逐号剥离**再判定：本矩阵 PR 与 issue **共用编号空间**
  （matrix-tools#151 既是 issue 也是 PR）⇒ 把 PR 号当 issue 号会让回执**张冠李戴**，
  比不提示更糟；`PR #148、#153` 这种连号列举也按 PR 引用整段剥离。
- **发版侧**（`release_train.py --issue`）：把「关联问题单：`<repo>#<N>`。」写进版本节
  ⇒ **统一 issue 号的落点**（回执读的是 CHANGELOG；Release 正文的「合入记录」行
  它读不到）。不点名 issue ⇒ 回执只能提示「该版本节未提到本 issue」。

### 测试

新增 `scripts/close_issue_locate_selftest.py`（纯函数、不联网、不碰 GitHub），覆盖
定位到 / 三种定位不到、PR 号与 issue 号的区分、数字边界（`#1530` ≠ `#153`）、同行
混合形态（`PR #149 修了 #153`）。变异验证：定位器恒不命中 / 恒命中 / PR 号被当
issue 引用 / 两种说法被合并——四种变异全部被新断言抓住并转红。已接入 CI
（audit.yml 的 selftest job）。

- fix(tools): 回执幂等判据换成回执的结构特征——提到版本号不再等于「回执已发」（#154）
  ⚠️ 本条随 v0.1.30 一起发布（修复在 v0.1.30 的 tag 内，`git tag --contains 5ea5c33`
  可证）：v0.1.30 的版本节当时只点名了**另一条** issue，把本条漏在版本记录之外
  ⇒ 回执按 issue 号定位时定位不到本条 ⇒ 此处**按发布事实补记**（已发布的 tag
  快照本身不动）。本条的判据与自证见 `close_issue.py` 的 `receipt_posted` 文档串与
  `scripts/close_issue_selftest.py` 的用例 12 / 13。
  ⚠️ 续行里**不许再出现别的 issue 号**——回执按号定位是**逐条目**判的，续行提到
  别的号会让那一条被误判成本条的命中。

关联问题单：matrix-tools#153、matrix-tools#154。

## [v0.1.29] — 2026-11-02

### docs(changelog)：补记 v0.1.21 版本节漏记的 6 处 fix（PR #151）

⚠️ **这 6 处 fix 随 PR #122 / #123 / #124 / #126 / #127 / #128 已合入，实际随 v0.1.21
一起发布**；v0.1.21 的版本节当时只记了 align_floors 两处，把这 6 处漏在版本记录之外
⇒ 回执无法从 CHANGELOG 指向「哪版落地了它」（matrix-tools#125 与 matrix-tools#115
的修复都随 v0.1.21 发布，但那一节里查不到）⇒ 此处补记。

补记方式：**按发布事实把条目写回 v0.1.21 的版本节**（PR #151）——`git tag --contains`
可证这 6 处修复确实在 v0.1.21 的 tag 内，写回只是让版本记录与发布事实一致；已发布的
tag 快照本身不动。本版除本节外无其它变更。

补记的 6 处：

- #113 / #114 `release_train` 的 CHANGELOG 预校验形同虚设 + 多条 bullet 静默丢弃
- #119 `close_issue` 在 PR 未合入时写「已合入修复 ✅」并关单（假声明）
- #116 / #117 `DEFAULT_BASE` 指向已不存在的旧工作区 + pkg 子包口径漂移（23 → 24）
- #125 `gen_versions` 取不到嵌套 tag 时静默丢掉 hostVersion 字段
- #115 `release_post` 的站点 versions.json PR 不排 auto-merge（半截链没人收）
- #118 dependabot 目录门禁漏了反向检查（嵌套模块存在却没登记）

关联问题单：matrix-tools#125、matrix-tools#115。

## [v0.1.28] — 2026-11-02

### fix(tools)：发版门禁补「依赖可解析」——父仓地板未发布不许发嵌套模块

**现象**：`release_train.py` 的文档自己写着「嵌套同 train（嵌套小节自动写入根与子
CHANGELOG，**父模块地板须已就位**）」，但**没有任何代码检查这一条** ⇒ 只发嵌套模块、
不发父仓这件事会被静默放行。

**为什么危险：本地全绿 ≠ 消费方能用**。嵌套模块对父仓有
`replace github.com/oekit/<父仓> => ../`（指向本地源码），于是：

- 本仓 `go mod tidy -diff` → **绿**
- 本仓 `go build ./...` → **绿**
- `release_train.py` 既有检查面（tag 查重 / tidy / build / CHANGELOG / gofmt / lint）→ **全绿**

但 Go **忽略依赖里的 replace 指令**（replace 只在主模块的 go.mod 生效）⇒ 下游消费方
解析该嵌套模块时，会照着它的 go.mod 去**模块代理**取父仓的 require 版本 ⇒ 该版本若
尚未发布 ⇒ 消费方直接 `unknown revision`，根本装不上。破坏只在消费方显形，本仓这一侧
全程无任何症状。

**实测证据**（file:// 模块代理模拟）：

| 场景 | 嵌套模块 require 父仓 | 父仓该版本已发布 | 消费方 `go mod tidy` |
|---|---|---|---|
| A | `v1.9.9` | 否 | **失败**：no such file or directory |
| B（对照组） | `v1.0.0` | 是 | **成功**（exit 0） |

对照组 B 证明这套模拟本身有牙齿（不是「怎么跑都失败」）；A 证明嵌套模块的
`replace ... => ../` 没有保护住下游。

**影响面**（全矩阵 24 模块逐条扫）：**只有一处**——`timertask/redis` require
`timertask v0.2.7` 未发布（timertask 远端最新仍是 v0.2.6）。已发布的 `redis/v0.2.6`
require 的是 `v0.2.6`（已发布）⇒ **今天没有存量破坏**；但 main 上的地板已前向引用到
v0.2.7（timertask PR #62，配套 #55 / #58 同型）⇒ **下一次发 timertask/redis 就会踩中**。
其余 23 模块的全部 oekit require 都能解析到已发布的 tag ⇒ 本门禁不拦任何现有合法发版。

- #148：**修法**：新增发版检查面 f——被 tag 模块的每条 `github.com/oekit/*` require，要么
  **已发布**，要么**本 train 一起发版**，两者都不是就不打这个 tag。四个实现要点：

1. **只认 require，不认 replace**（replace 块里也是「路径 版本」的形状，混进来读到的
   就不是事实）；
2. **tag 形态按 Go 的子目录模块规则算**：根模块 `github.com/oekit/<repo>` ⇒ tag
   `<version>`；子目录模块 `github.com/oekit/<repo>/<sub...>` ⇒ tag `<sub...>/<version>`，
   且子路径是**完整子路径**（`logx/hlog` 的 tag 是 `hlog/v0.1.6`，不是 `v0.1.6`）；
3. **planned_tags 按 (仓, tag) 配对**——同名 `v0.2.6` 在别的仓是另一个东西；
4. **远端读不到 ⇒ fail closed**（读不到 ≠ 已发布，#85 口径）。

**自证**：新增 `scripts/release_train_requires_selftest.py`（纯函数、不联网、临时目录
造 fixture）覆盖 10 组用例；**变异自证 4/4 逐条转红**（门禁恒绿 / 嵌套 tag 形态退化 /
fail-open / replace 块当 require）；另在真实 timertask 仓做活体证明（只发嵌套 ⇒ 判红，
父仓同 train ⇒ 放行）。该自测已接进 CI 的 `selftest` job ⇒ 判据的证明由 CI 持续跑，
不再只是一次性的人工结论。README 脚本表与自测清单已同步。

## [v0.1.27] — 2026-11-02

### docs(changelog)：补记 v0.1.26 版本节漏掉的两处 fix（PR #144）

⚠️ **这两处 fix 随 PR #144 已合入，实际随 v0.1.26 一起发布**；v0.1.26 的版本节
当时只记了 #145/#146 的内容，把 PR #144 漏在版本记录之外 ⇒ 回执无法从 CHANGELOG
指向「哪版落地了它」⇒ 此处补记（本版除本节外无其它变更）。

### fix(tools)：align_floors 判地板读的是**本地** tag ⇒ 远端已发新版也判「零漂移」

**现象**：2026-11-02 巡检（oekit/oekit#102 地板对齐维护轮）发现——middleware v0.13.6
已发远端，但本地 clone 没有该 tag ⇒ `align_floors.py --plan` 按**本地** tag 判 ⇒
**漏掉** hertz 的 `middleware v0.13.5 → v0.13.6`（以及 BOM 那处）⇒ 清单少 1 处，
而工具自报「✓ 全矩阵地板零漂移」。

**为什么危险**：本仓已有两处同类教训——bootstrap#50 的 `// indirect` 行漏抬、
kitex#65 的嵌套 go.sum 滞后——两次都是「工具说对齐了，实际没对齐」。
**假绿比报错更危险**：巡检会据此判「本轮无漂移」⇒ 地板漂移永久留在矩阵里。

**修法**：`plan_repo` 改用 `latest_tag(dep, base, remote=True)`（走
`matrix.remote_tags`，与 `gen_versions._remote_tags` 同源）；读不到远端就抛
`RemoteReadError`，`main()` 捕获后以**退出码 2** 报「判不了」——
**读不到 ≠ 没有漂移**，绝不静默降级成本地 tag（matrix-tools#79 的口径）。
配套开远端 tag 缓存（`enable_tag_cache`）：全矩阵 24 仓 × 多个依赖，
同一依赖只读一次远端，否则每次 ls-remote 都走 HTTPS，慢一个量级。

### fix(tools)：remote_tags 一律先试 canonical ⇒ 读到的可能是**别的仓**的 tag

**形态**：`remote_tags` 一律先试 `https://github.com/<org>/<repo>.git`
（canonical = 按 org + 仓名**猜**出来的 URL），失败才回退 clone 自己的 origin。
可这两者**不是一回事**的情形很常见：本地镜像 / 离线夹具、fork、改名后的仓。

⇒ 这两种情形下 canonical 优先会**读到另一个仓的 tag**。实测：selftest 的假 `pkg` 仓
读到的是**真 oekit/pkg** 的 tag（v0.5.0 → v0.31.1）⇒ 夹具既依赖网络
（违背「不联网」的设计）又判错了对象。

**读到的 tag 是「存在但不是事实」，比读不到更糟**——读不到会抛 `RemoteReadError`
（fail-closed），读错会静默给出一个看起来正常的答案。

**修法**：origin 是**本地路径**（`file://` 或绝对路径）时 **origin 优先**；其余情形
（HTTP(S)/SSH origin）仍是 canonical 优先（走 gh 的 token、实测 HTTPS ≈1.2s/仓 ⇒
审计快约 5 倍）。**真实矩阵仓行为零变化**（origin 就是 org 的 HTTPS 地址）。
配套：`maintenance_check_selftest.py` 的假仓补一个**本地 bare origin** ⇒ 夹具读的
是「这个假仓自己的」tag，且全程不联网。

## [v0.1.26] — 2026-11-02

### feat(tools)：审计新增阶段——「各仓自身 go.mod 地板 vs 远端最新 tag」

审计此前只查**嵌套模块对其父仓**的 require 方向，**根仓对别仓嵌套模块**的
require 地板没人看 ⇒ 这一类漂移只能靠人翻出来（oekit/oekit#104 的 13 处 /
6 个仓就是如此）。

新增阶段逐仓解析自己的 `go.mod`，把每条 `github.com/oekit/<repo>` 的 require
版本与该仓**远端最新 tag** 对比；落后即判红。判据自己解析 require 行、自己读
远端 tag、自己按数字比版本 ⇒ **不与被检对象共享判断逻辑**。

自测：`audit_floor_gate_selftest.py`（含变异自证）。

### feat(tools)：地板对齐与审计门禁覆盖**别仓嵌套模块**（oekit/oekit#104）

`oekit/oekit#104`（跨仓嵌套模块地板对齐）的真实成因是三道门禁都**看不见**
「根仓 require 别仓嵌套模块」这一类地板：

1. `check_nested_module_floors` 只管「子→父」方向；
2. `align_floors.py` 的 `FLOOR_REQ_RE` 只匹配根模块形态；
3. 阶段 6 只核对 BOM 快照的新鲜度。

⇒ 13 处漂移（nacosimpl v0.1.0→v0.1.1、hlog v0.1.4→v0.1.6 …，跨 6 仓）只能靠人翻出来。

本次补上两个方向：

**1. align_floors.py（整改工具）**

- `FLOOR_REQ_RE` 扩成同时匹配根模块与嵌套模块两种形态；
- 取目标版本时按形态分流：根模块走 `latest_tag`，嵌套模块走新增的 `matrix.latest_nested_tag`。

**2. matrix.latest_nested_tag / nested_tag_prefix（新增）**

- 嵌套 tag 前缀 = 该模块在父仓里的**完整子路径**（不是最后一段）：
  `logx/hlog` → `hlog/v0.1.6`；`kitexotel` → `observability/tracing/instrumentation/kitexotel/v0.7.4`；
- 版本比较**按数字**（拆元组）——字符串排序会把 `v0.9.0` 排到 `v0.31.0` 之后；
- 前缀表来自 `matrix.NESTED_MODULES` 登记表，不手写。

**3. audit.py（判据）**

- 新增 `check_nested_floors_of_other_repo`：各仓对**别仓嵌套模块**的 require 地板，不得落后该嵌套模块的远端最新 tag；
- **判据独立于被检对象**：自己解析 require 行、自己按前缀过滤远端 tag、自己按数字比版本 ⇒ 三处逻辑都不与 `align_floors.py` 共享；
- 嵌套模块的 module 路径表从**各仓自己的 go.mod** 推导 ⇒ 不依赖登记表，登记表漏登记时照样看得见。

**自测（两个新文件，均含变异自证）**

- `align_floors_nested_selftest.py`：6 组判据 + 3 项变异自证；
- `audit_nested_floor_gate_selftest.py`：6 组判据 + 2 项变异自证。

外部变异实测：正则退回「只匹配根模块」/ 前缀取最后一段 / 版本比较退回字符串排序 ⇒ 三条全部被抓住，且是**优雅判红**而非崩异常。

⚠️ 变异自证里踩到的真坑（已修）：正则捕获组数与解包顺序耦合 ⇒ 正则被改回 4 组形态时 `ver` 拿到 `None` ⇒ `parse_semver(None)` 抛 `TypeError` ⇒ 自测**崩在异常**而不是判红（异常不算「抓住变异」）⇒ 判据加了显式形状校验。

### ci(tools)：三个新自测接进 audit workflow

`audit.yml` 的 selftest job 新增三步：`align_floors_nested_selftest.py` /
`audit_floor_gate_selftest.py` / `audit_nested_floor_gate_selftest.py` ⇒ 门禁自带
的变异自证随每次 CI 跑，不靠人记得跑。

## [v0.1.25] — 2026-10-31

### fix(tools)：真实 gh 的 EOF 报错格式没被识别成瞬时错误——读取层遇 EOF 直接打死整条链

**现象**：2026-10-30 巡检链查 CI 状态时 `gh run view` 报：

```
failed to get run: Get "https://api.github.com/repos/oekit/matrix-tools/actions/runs/...?...": EOF
```

退出码 1 ⇒ 整个「Check both scans progress」判失败；但本地扫描部分**实际成功**、
CI 部分随后单独查也是 success —— **一次 GitHub API 的间歇性 EOF 打死了整条链**。

**根因一（读取层）**：`ghsafe.TRANSIENT_RE` 只匹配 `unexpected EOF`，而**真实 gh
的报错格式是 `: EOF`（没有 "unexpected"）** ⇒ 命中不了 ⇒ **不重试、直接抛**。
⇒ 正则改成「可选的 unexpected + EOF」，两种格式都判瞬时：

```python
TRANSIENT_RE = re.compile(r"(?:\bunexpected\s+)?\bEOF\b", re.IGNORECASE)
```

**根因二（close_issue 的判读层与投递层）**：三个判读（`issue_state` /
`receipt_posted` / `pr_meta`）与投递路径**直接 `subprocess.run` 调 gh，不走
ghsafe** ⇒ 即使格式被识别也**没人重试**。更隐蔽的是 `issue_state()` 失败时返回
**空串** ⇒ 空串**同时**表示「未关闭」与「读不到」⇒ 读不到时会把**已关闭**的 issue
错走 `gh issue close --comment` ⇒ GitHub 对已关闭 issue **静默不贴评论** ⇒
**回执丢失**（只靠末尾复核兜住，失败得晚且难查）。

⇒ 三个判读与投递路径都改走 `ghsafe.run_gh`（带瞬时重试），并把「读不到」与
「事实为空」**拆开**：

| 判读 | 读不到时 |
|---|---|
| `issue_state` | **明确报错**（绝不据此选投递路径） |
| `receipt_posted` | **明确报错**（不知道发没发过 ⇒ 不敢重投，否则评论区堆重复回执） |
| `pr_meta` | 保持「证据缺失 ⇒ 回执退化」（软失败，符合原设计） |
| 投递路径 | EOF 自动重试（安全：首次其实成功只是响应丢了时，末尾复核会认出「回执已在」） |

**变异验证**（自测新增用例 1c / 1d + 假 gh 的**定向** EOF 注入）：

- **变异 A**：TRANSIENT_RE 退回只匹配 `unexpected EOF` ⇒ **用例 1c 红** ✅
- **变异 B**：`issue_state` 退回「失败返回空串」⇒ **用例 1d 红**（读不到状态时
  不得走 close 路径，否则已关闭 issue 的回执被静默丢掉）✅
- **修复后**：13 个 matrix-tools 自测全绿 ✅

额外核对 TRANSIENT_RE 精度：EOF / 502 ⇒ 重试；404 / 权限不足 / 资源不存在 ⇒
立即失败。

**踩坑记录**：假 gh 里 `grep -q "$TARGET"` 且 TARGET 以 `-` 开头（如 `--json state`）
时，grep 会把它当**选项**而不是 pattern ⇒ 注入静默不生效 ⇒ 用例**假绿**
⇒ 必须 `grep -q -e "$TARGET"`。

## [v0.1.24] — 2026-10-30

### fix(tools)：父仓地板变了，嵌套模块的 go.sum 必须跟着 tidy——否则 CI 必红而工具说「已对齐」

**现象**：kitex#65（地板对齐 PR）的 CI 在 tidy 门禁**连续两次**判红：

```
diff current/go.sum tidy/go.sum
-github.com/oekit/bootstrap v0.6.5 h1:...
+github.com/oekit/bootstrap v0.6.6 h1:...
```

而工具自报「✓ kitex 已写入并 tidy」。

**根因**：嵌套模块对父仓有 `replace github.com/oekit/kitex => ../../../..`
⇒ 父仓 go.mod 的 require 一变，**子模块的依赖图随之变化**：即便子模块
**自己不直接 require** 那个依赖（kitexotel 不 require bootstrap），它的 go.sum
里也会换掉那个依赖的哈希（经父仓传递进来）。

⇒ 旧实现只对「计划里有 ups 的 go.mod」跑 tidy：kitexotel **压根不在计划里**
⇒ 它的 go.sum 永远滞后于父仓 ⇒ CI 的 `go mod tidy -diff` 门禁必红，
而工具自报「已写入并 tidy」——又一次**假绿**。

**修法**：抽出 `apply_repo`，改成
1. **先改完全部 go.mod**（tidy 要用改后的父仓内容解析，反序会算出旧依赖图）；
2. 再对仓内**每个** go.mod（根 + 全部嵌套模块，含没有 ups 的）跑 tidy。

**实测**：修好后 kitex 的改动从 2 个文件变成 3 个——根 go.mod/go.sum **+
observability/tracing/instrumentation/kitexotel/go.sum**（之前漏的就是它）；
kitex / kitexotel / istio 三个模块的 `go mod tidy -diff` 均干净。

**变异验证**（自测新增契约断言，两向都验）：
- tidy 循环退回「只遍历 plans」⇒ 自测红 ✅
- 顺序反了（先 tidy 后改 go.mod）⇒ 自测红 ✅

> ⚠️ 这是 align_floors 的**第三个**同族假绿坑（#129 漏扫深层嵌套模块、
> #130 抬不动 `// indirect` 行、本次嵌套模块 go.sum 不跟随父仓）。共同形状：
> **判定（plan）与执行（apply）共用同一套不完整的规则** ⇒ 两边一起漏 ⇒
> 工具报成功而实际没改。

### feat(tools)：巡检链加 flaky 扫描——CI 的 -count=1 永远看不见的那类缺陷

**背景**：矩阵 CI 的 test-script 默认 `go test -race -count=1` ⇒ **只跑一轮**。
而有一类缺陷**第一轮恒绿、第二轮起才红** ⇒ **CI 永远不会报**。2026-10-30
实测三例，全是同一形态（**进程级全局状态在测试间/轮次间未隔离**）：

- **logx**：caller 跳过注册表只增不删 ⇒ 用例自己注册的探针文件留在全局 ⇒
  第二轮起探针帧被自己跳过（logx#52 已修）
- **concurrency**：GetBreaker 的 sharedBreakers 全局 ⇒ 冲突回调只在「首次
  创建」时有对比对象 ⇒ 第二轮起指纹相同 ⇒ 回调不触发（concurrency#119 已修）
- **redisx**：兜底期断言把**后台探活**那次 EVAL 也算进业务计数 ⇒ 计数 +1
  ⇒ 断言误判（redisx#67 已修，实测 100 轮红 14 次）

**修法**：新增 `scripts/flake_scan.py`（全矩阵并发跑 `-race -count=N`，收集
`--- FAIL` 用例名），并接进 `maintenance.yml`：
- 扫描**不阻塞**维护轮主流程（它是"发现"不是"判红"）⇒ `continue-on-error`
  + 吞退出码，结果写进 `flake-report.txt` 供 issue 正文引用；
- 「关单」与「开单」的条件都加上「且无 flaky 用例」——**地板零漂移 ≠ 健康**；
- issue 正文新增独立一段，点明这类缺陷的特征与典型成因。

### fix(tools)：flaky 扫描在「没 Go」/「编译不过」时会静默失效

**背景**：上面把扫描接进巡检链后发现那个 workflow **只装了 Python、没装 Go**
⇒ 扫描步骤里的 `go test` 根本跑不起来。

**为什么这比报错危险**：扫描工具当时只按 `--- FAIL` 行收集失败用例
⇒ go 命令不存在 ⇒ 每个仓的 go test 立刻失败、输出里**没有** `--- FAIL` 行
⇒ 工具报「✓ 全矩阵无失败用例」⇒ **看起来扫过了，实际一个测试都没跑**。
（与 align_floors 的三个假绿同族：判据没覆盖真实失败面。）

**修法（三处）**：
1. `maintenance.yml` 加 `setup-go`（Go 地板口径：业务层 1.24/1.25/1.26 均可，取 1.26）；
2. `flake_scan.py` 启动即检查 go 是否可用（用 `shutil.which`——用
   `subprocess.run(["go", ...])` 会在 go 不存在时抛 FileNotFoundError ⇒
   检测本身崩掉、报 traceback，更看不出是环境问题），**不可用 ⇒ 退出码 2**
   并明说「不是『无失败用例』」；
3. **构建/编译失败与用例失败分开报**：`go test` 编译不过时退出码非 0 但
   没有 `--- FAIL` 行 ⇒ 旧逻辑把它记成「该仓无失败」⇒ 同样是把
   「没测成」说成「测过了」。现在单独报 `build failed` 并让整体退出码非 0。

## [v0.1.23] — 2026-10-30

### fix(tools)：gen_versions 的干净守卫收窄到文件级——别人的在途改动不该卡死发版链

**现象（2026-10-30 实测）**：`release_post.py` 的站点步骤失败在

```
gen_versions 失败：gen_versions: 工作树不干净，拒绝执行：oekit.github.io
```

而站点仓当时**只有一行未提交改动**，是 `docs/public/llms.txt`——与本生成器
**要写的文件毫无关系**（共享工作区里并行会话的在途产物）。

⇒ 整条发版链（版本行 PR → versions.json → BOM → audit）断在站点这一步，
而 git 的脏树状态本该只由**在途的人**处理。

**根因**：`gen_versions` 用的是 `ensure_clean_all([SITE])` —— 判**整棵树**。
但它只写 `docs/public/versions.json` 一个文件 ⇒ 别的文件脏，与它无关。

**修法**：判据收窄成**文件级**（新增 `matrix.ensure_file_clean`）——只看
「我自己要写的那个文件」有没有未提交改动：

- 别人的在途改动（llms.txt 等）⇒ **放行**（本生成器不碰它）；
- 我要写的 versions.json 自己有未提交改动 ⇒ **挡住**（生成会静默覆盖别人的内容
  ⇒ 那才是真事故）。

守卫**没有整体放松**：放松的是「无关文件的脏」，守住的是「自己要写的文件」。

**顺带**：`release_post` 的站点步骤原来静默 `git checkout --` 掉 versions.json
的未提交改动 ⇒ 现在会**说出来**。⚠️ 只重置 versions.json 这**一个生成物**——
站点的 llms.txt 是**手写文件**（`verify_site_copy.py` 明说它没有生成器），
它的未提交改动是别人的在途工作，**不许重置**。

**自测**：`toolchain_selftest.py` 加用例 4（临时 git 仓造两个场景）——
场景 A：别的文件脏 ⇒ 必须放行；场景 B：自己要写的文件脏 ⇒ 必须挡住。
**变异验证**：把判据退回整树检查 ⇒ 用例 4a 转红（实测退出码 1）。

## [v0.1.22] — 2026-10-30

### fix(tools)：merge_pr 的回退会在 checks 未绿时立即合——绕过「PR 必须 CI 全绿」

`merge_pr` 的 auto-merge 回退是**无条件立即合**：

```python
r = sh(["gh", "pr", "merge", ..., "--auto"], ...)   # 失败
r2 = sh(["gh", "pr", "merge", ...], ...)            # ← 无条件立即合
```

⇒ 在**没有分支保护**（或保护里没挂 required checks）的仓上，那条回退等于
「不等 CI 就合」⇒ 破坏本矩阵「PR 必须 CI 全绿才能合」的约定；而且它**不报错**
（命令成功退出）⇒ 事后才发现时已经合进去了。

修法：判据提成纯函数 `may_merge_without_checks(merge_state)`——只有
`mergeStateStatus == CLEAN`（**没有任何 required check 挂起**）才允许立即合；
`BLOCKED` / `BEHIND` / `DIRTY` / **状态读不到** ⇒ 明确返回「等 CI 绿后再合」，
合并动作留给人或下一次调用。「读不到 ⇒ 不许合」是刻意的：**判不了 ≠ 没问题**。

### fix(tools)：gen_changelog 从来没跑起来过，修好后又发现它没有闸门

**① 它从来没跑起来过。** 旧版第 3 行是

```python
sys.path.insert(0, str(pathlib.Path(__file__).rsplit("/", 2)[0]))
```

`pathlib.Path` **没有** `rsplit`（那是 `str` 的方法）⇒ 一执行就 AttributeError。
全仓 46 个脚本里只有它这么写（其余都是 `str(__file__).rsplit`）⇒ 而 README
一直把它列在「可用工具」里 ⇒ 照着跑只会拿到 AttributeError。

**② 跑起来也不能没有闸门。** 旧版一跑就把全矩阵 24 个仓的 CHANGELOG.md
**整文件覆写**，且覆写出来的是「每个 tag 的 subject 一行」⇒ **release_train
写的详实条目被替换掉**。实测损失：

| 仓 | 现有 | 生成后 | 丢了多少 |
|---|---|---|---|
| hertz | 218 行 / 10699 字符 | 100 行 / 1459 字符 | **87%** |
| kitex | 173 行 / 7015 字符 | 108 行 / 1737 字符 | 75% |
| pkg | 382 行 | 172 行 | 详实的 CLI 设计说明被换成 tag 首行 |

而且三个仓现在有**三种不同的抬头**（pkg 没有抬头、logx 是 ekit v0.34.0、
bootstrap 是 Keep a Changelog）⇒ 旧版一跑就统一成第四种，还给 pkg 补上一个
它没有的抬头。

修法：跟矩阵既有约定对齐（align_floors / doc_wave / pr_flow 都是「默认只报告，
`--apply` 才落地」）——缺省**只报告**哪些仓会被改、会不会丢内容、丢多少；
`--apply` 才真写；`--push` 还要求 `--apply`；顺带把可执行部分收进 `main()`，
模块可被 import。「丢内容」的判据用**字符数**而不是行数——详实条目是长句，
行数少不代表没丢。

### refactor(tools)：local_dir 上提共享层——两份逐字相同的实现

`handoff.py` 与 `preflight.py` 各有一份**逐字相同**的 `local_dir` 实现。
重复的代价不是「多几行」——是**改目录名规则时只改一处**，另一处悄悄落后。
事实层的东西（路径解析）就该有一份 ⇒ 上提到 `matrix.py`（与 `repo_dir` 并列）。

### test(tools)：工具链闸门自测

新增 `scripts/toolchain_selftest.py`，钉住本轮的三道闸门：

1. `may_merge_without_checks`：只有 CLEAN 放行；`BLOCKED` / `BEHIND` /
   `DIRTY` / **状态读不到** 都必须挡；
2. `changelog_write_allowed`：`--push` 不带 `--apply` 必须被拦；另外
   **import 它本身**就是一道判据——旧版那行崩溃在 import 期就炸，import 成功
   即证明崩溃行没了（不扫源码：docstring 里本就该写清这个坑的历史，扫源码会被
   文档误伤——2026-10-30 实测先写成扫源码，结果被自己的文档字符串判红）；
3. `local_dir`：行为（认 `<base>/<name>`、兼容 `ekit-<name>`、找不到返回
   None）+ **源码级**断言（handoff.py / preflight.py 里不许再自己定义一份）。

三处**变异验证**（改坏判据 ⇒ 自测必须转红，实测均转红、退出码 1）：
放宽 merge 判据 ⇒ 用例 1b 转红；去掉 `push and not apply_` ⇒ 用例 2b 转红；
在 handoff.py 塞回一份 local_dir 定义 ⇒ 用例 3b 转红。

### docs(tools)：脚本表补全到 46 个并分类

脚本表只列了 22/46 ⇒ 另外 23 个（含全部 `verify_*` 守卫与 12 个自测）在文档里
查不到，新人不知道它们是干什么的、该不该跑。现在按**什么时候跑**分四组：
日常 / 发版链 / 维护轮·跨仓文档 / 一次性·危险，另列自测与守卫库。
同时把「本地用法」对齐新闸门（原来写着 `gen_changelog.py --push`，现在会被拒）。

## [v0.1.21] — 2026-10-29

### fix(tools)：release_train 的 CHANGELOG 预校验形同虚设 + 多条 bullet 静默丢弃

两条静默失效（#113 / #114）：

- #113：本地预校验的脚本路径写的是旧 org 名（`profile/scripts/changelog_check.py`，
  共享脚本仓早已改名为 `.github`）⇒ 路径恒不存在 ⇒ `if not exists: return`
  ⇒ 预校验被静默跳过 ⇒ **本地放行、CI 才拦**，本地预校验形同虚设。
  改法：新增 `find_changelog_check()`（`CHANGELOG_CHECK` 环境变量 → `<上级>/.github/scripts/`
  → 本仓 `scripts/`），找不到时**明确告警**而不是静默 return。
- #114：`--changelog` 可多次给出（每多一条就是一条 bullet），但版本节只写
  `bullets[0]` ⇒ 其余静默丢弃 ⇒ 发版说明缺条目。
  改法：抽出纯函数 `format_bullets()`，用 `"\n- ".join(bullets)` 全部写入。

新增 `scripts/release_train_selftest.py` 并注册进 `audit.yml` 的 selftest job：
两条反证——只取 `bullets[0]` ⇒ 用例 3 转红；路径换回旧 org 名 ⇒ 用例 1c 转红。

### fix(tools)：close_issue 在 PR 未合入时写「已合入修复 ✅」并关单——假声明

`--pr` 指向**未合入**的 PR 时，旧实现仍写「已合入修复 ✅」并把 issue 关掉 ⇒
「已合入」是假声明，且问题在修复落地前就从看板上消失（#119）。

2026-10-28 实测：close_issue.py "gormx#36" --no-release --pr 39 —— 当时 PR #39
是 OPEN（CI 已绿、未合入），回执写成「已合入修复 ✅（无 SemVer 发布）」，issue 被 closed。

根因：合入状态判定只看「目标本身是不是 PR」——目标是 issue 时无条件写「已合入修复 ✅」，
`--pr` 指向的 PR 状态根本没查 ⇒ 与脚本自述的「不做假声明」相矛盾。

修法：合入状态只看 `--pr` 指向的 PR，与目标类型无关；pending（未合入）⇒ 回执写
「已提交修复（PR 尚未合入）」且**只发回执、绝不关单**（由 PR 正文的 Closes #N 在
合入时关）；「读不到 PR 状态」按未合入处理（fail-closed）。

新增 selftest 用例 11（目标是 issue + `--pr` 指向未合入 PR）：回执不得含「已合入修复」、
必须含「已提交修复」、绝不能调 `gh issue close`；变异验证：去掉 pending 判定 ⇒
用例 11 转红。

### fix(tools)：DEFAULT_BASE 指向早已不存在的旧工作区 + pkg 子包口径漂移（23 → 24）

三条同根因缺陷（工具自己骗人 / 口径漂移且无人能发现）：

- #116：`matrix.py` 的 DEFAULT_BASE 兜底写的是早已不存在的旧工作区路径 ⇒
  任何没显式给 MATRIX_BASE 的调用都撞上「repo X 不存在于 … 的任何已知布局中」
  ⇒ handoff 读不到仓却报「无在途」（读不到 ≠ 事实为空，却报成「没有在途」）。
  改法：按脚本自身位置推导（matrix-tools 的上级目录就是矩阵检出根；CI 里
  matrix-tools 单独 clone 时上级是 runner 工作区，仓在 `<base>/repos/<name>`，
  `repo_dir` 的第三个候选正好命中）。
- #117：`matrix.py` 的 DESC 里 pkg 写「微工具集 23 合 1」，实际有 24 个公开子包
  （多出 v0.27.0 起的 shellx）⇒ 同一模块两套口径，且没有门禁能发现：
  矩阵表新鲜度检查比的是「README 的表 == DESC」，两边一起过期时照样通过。
  改法：DESC 改 24 合 1 并补 shellx；新增 `scripts/desc_count_selftest.py` 拿仓里的
  真实目录当第三只眼，断言声明的数字与包名清单都等于实际公开子包。
- 同族第三处：`regen_readme.py` 写死了同一个旧工作区路径 ⇒ 本机直接 ImportError。

配套修法（CI 自抓到的真 bug）：`public_subpackages()` 在仓读不到时返回 None
（不是空集）⇒ 跳过该仓并打印「跳过 N 个仓：本地无兄弟仓检出」——CI 里 matrix-tools
是**独立 clone**，自测若假设兄弟仓都在旁边会恒红且报的是假问题。

### fix(tools)：gen_versions 取不到嵌套 tag 时静默丢掉 hostVersion 字段

**「读不到 ≠ 没有」**（#79/#96 同族）在产物生成侧的残留：hostVersion 靠
**commit 祖先关系**推导，而 ls-remote 只给 tag 名、给不出 commit ⇒ 必须读本地 git。
而 `git pull` **不带 --tags** ⇒ 嵌套 tag 常常只在本地缺失 ⇒ `host_version()`
静默返回 None ⇒ 产物里嵌套条目**丢掉 hostVersion 字段**（#125）。

2026-10-28 实测（oekit 矩阵）：生成站点 versions.json 时本地 logx clone 缺
hlog/v0.1.6 等嵌套 tag ⇒ logx/hlog、logx/kitexlog 的 hostVersion 消失 ⇒
下游看不到「这次嵌套发布对应哪个父仓版本」；而矩阵门禁按 **tag 日期序**推出别的值
⇒ 发布后矩阵永远判红，且**没有任何输出**说明产物缺字段的原因。

两处修：

- 生成前 `_ensure_tags()`：缺的 tag 先 `git fetch --tags`（读不到就让调用方报）；
- #125：`host_version()` 取不到 sha 时**明确告警**（打印本地缺哪个 tag），不再静默丢字段。

### fix(tools)：release_post 的站点 versions.json PR 不排 auto-merge——半截链没人收

release_post 对**模块仓**的版本行 PR 与 **BOM** PR 都排了 auto-merge，唯独**站点**
versions.json 那步没有 ⇒ 站点 PR CI 全绿后**静默悬着**，半截链没人收（#115）。

实测 2026-10-28：站点 PR #104 全绿却一直 OPEN，只能手工合。

- #115：修法：`land_pr(..., auto_merge=True)` ⇒ 与另两条路径一致。

### fix(tools)：dependabot 目录门禁漏了反向检查——嵌套模块存在却没登记

旧门禁只查「**登记了**却不存在 / 目录里没有 go.mod」这一侧 ⇒「**存在却没登记**」
零覆盖 ⇒ 嵌套模块的依赖**永远不会被 dependabot 提议升级**，而且**没有任何报错**
（#118）。

2026-10-28 实测：全矩阵 6 个嵌套模块未登记（bootstrap/nacos、bootstrap/obs、
registry/nacos、registry/nacosimpl、kitex/istio、kitex 的 kitexotel）⇒
共 130 项间接依赖冻结；形态是「直接依赖都是最新、落后全在间接依赖」。

三处修：

1. `check_dirs()` 拆成两个方向：`check_registered_dirs()`（原判据，措辞不变）
   + `check_nested_registered()`（新：仓内每个含 go.mod 的子目录，含多层路径，
   都必须在 gomod 条目里出现；排除 vendor/testdata/third_party/examples/隐藏目录）；
2. `nested_module_dirs()`：扫仓内所有嵌套模块的相对路径（支持 a/b/c 多层）；
3. 自测补两条反证：嵌套模块未登记 ⇒ 必须抓到；多层嵌套模块（a/b/c）同样要认出来
   （变异测试实测：掐掉反向检查 ⇒ 两条用例都红 ⇒ 不是空转检查）。

配套：bootstrap / registry / kitex 三仓的 dependabot.yml 已补登记（各开一条 PR）。

### fix(tools)：align_floors 看不见嵌套模块——第 4 层的 kitexotel 被漏扫

`align_floors.py` 扫 go.mod 用的是 `glob("*/go.mod")`，只覆盖**一层**子目录。
而嵌套模块的路径深度并不固定：`bootstrap/nacos`、`logx/sink` 是一层，
`kitex/observability/tracing/instrumentation/kitexotel` 在**第四层**。

⇒ 深层嵌套模块被漏 ⇒ 父仓地板抬升后，子模块 go.mod 仍指向旧版本。
子模块对父仓有 `replace ... => ../../..`，父仓一动，子模块的间接依赖集合
随之变化 ⇒ CI 的 `go mod tidy -diff` 门禁必然判红（kitex#58 的真实成因）。

修法：改用 `rglob` 递归扫描，排除 `.git` / `vendor` / `node_modules` /
`testdata`（vendor 下的 go.mod 属于第三方依赖，被扫到会写出错误的 require 行）。
新增 `align_floors_selftest.py` 钉住「深层嵌套模块必须扫得到、vendor 必须排除」，
并接入 audit.yml 的 selftest job。

### fix(tools)：align_floors 抬不动 indirect 行——工具说「零漂移」实际没对齐

`plan_repo` 与 `apply_edits` 用的 require 行正则**以 `$` 收尾、不匹配行尾的
`// indirect` 标记**。go.mod 的间接依赖行形如：

```
	github.com/oekit/concurrency v0.23.0 // indirect
```

而矩阵里**嵌套模块**的依赖几乎全是 indirect 形态（bootstrap/nacos、
bootstrap/obs、timertask/redis …）⇒ 嵌套模块的地板既扫不到、也抬不动。

**为什么这比报错更危险**：plan 阶段用同一个正则 ⇒ 嵌套模块根本不会进入计划
⇒ 工具自报「✓ 全矩阵地板零漂移」而实际没对齐 ⇒ **假绿**一路走到 CI 门禁
才炸（bootstrap#50 就是这么红的）。

修法：新增 `FLOOR_REQ_RE`（容忍 ` // indirect` 标记），plan 与 apply 两侧都用它；
`apply_edits` 改为按整行计数、逐行替换（同一模块可能同时有直接依赖行与 indirect
行，两行都要抬），并加断言：计划里有的行在文件里找不到 ⇒ 直接报错，不再静默跳过。

不改 `matrix.OEKIT_REQ_RE`：它的语义是「这个仓**直接**依赖哪些矩阵模块」
（dep_matrix 的依赖矩阵在用），地板扫描是另一件事——「所有 oekit 依赖行（含间接）」。

自测扩了两条断言，两向变异均验：正则退回 ⇒ 自测报「indirect 依赖行未扫到」；
apply_edits 退回 ⇒ 自测触发断言「计划与实际不一致」。

### 修好后的效果

工具第一次看见真实的全矩阵地板漂移——修这两处之前，四轮维护轮共 49 个地板 PR
里有一批**只抬了根模块、漏了嵌套模块**，被假绿掩盖；修好后首次暴露 5 仓真实漂移
（etcdx、httpx、nns-endpoint、bootstrap、kitex-examples）。

## [v0.1.20] — 2026-10-27

### fix(tools)：consumer 探针判据粒度对齐——kitex 父仓被判假阳性，深层嵌套模块排除失效

2026-10-27 跑消费面探针时，kitex 父仓被判出两条「父←子隔离」违规：

```
kitex: go.mod 仍直接 require 子模块 kitex/observability/tracing/instrumentation/kitexotel 扛的重依赖 […]
kitex: go.mod 仍直接 require 子模块 kitex/istio 扛的重依赖 […]
```

但 kitex 的 `go.mod` 是**对的** —— 父仓自己就 import 了 kitex 自己的包。

#### 根因（两处，都只在真实 org 数据上暴露，夹具看不出）

**一、判据粒度错配（假阳性）**

源码里写的是**子包路径** `github.com/cloudwego/kitex/server`，
go.mod 里 require 的是**模块路径** `github.com/cloudwego/kitex`。
判据拿**全等**去比这两个字符串 ⇒ 永远匹配不上 ⇒ 判定「父仓没 import 它」⇒ 报出假阳性。

取证：kitex 父仓根级文件（`bootstrap.go` / `config.go` / `retry.go` / `chainmw/` /
`kitexmeta/` / `nns/` / `registry/` / `internal/` 等共 80 处）确实 import 了
`github.com/cloudwego/kitex/server`。

**二、嵌套模块排除只覆盖第一层（假阴性）**

排除逻辑只看 `rel.parts[0]/go.mod`。kitexotel 在
`observability/tracing/instrumentation/kitexotel`（**深度 4**），`observability/` 没有 go.mod
⇒ kitexotel 的 import 被算成**父仓**的 ⇒ 父仓「看起来自己 import 了重依赖」
⇒ 这条判据对最深的嵌套模块**完全失效**（`istio/` 在第一层，被正确排除了）。

#### 改动

- #109：新增 `_imports_module(imports, mod)`：按**模块前缀**判（`ip == mod or ip.startswith(mod + "/")`）；
- 新增 `_under_nested_module(repo_dir, rel)`：逐级向上找 `go.mod`，覆盖**任意深度**；
- 顺带修 stdout 行缓冲：重定向/管道时 Python 默认块缓冲 ⇒ 34 个单元逐个
  `go list -m all` 的那几分钟里日志全是 0 字节 ⇒ 进程被杀/超时时一个字都留不下。

#### 自测（判据失效必须红）

新增两条**判据用例**，都自带反证样本：

- ⑦ 父仓 import 的是该模块的**子包**时不该报 ⇒ 若前缀比退回全等，**立刻变红**；
- ⑧ **深层**嵌套模块的 import 不该算成父仓的。

变异验证：前缀比退回全等 ⇒ ⑦ 红；还原 ⇒ 全绿。

实测修正后 kitex 仓的两条假阳性违规消失，真实违规仍报得出。

### fix(ci)：consumer job 跨仓写回 oekit.github.io 必须用 PAT——这个 job 从未绿过，真违规从未被报出

`Matrix audit` 的 `consumer` job 长期是红的，站点消费面画像**冻结在 2026-10-21**：

```
could not read Username for 'https://github.com'
fatal: could not read Username for 'https://github.com'
```

#### 根因

1. 该 job 用**无凭据**的 HTTPS URL clone `oekit.github.io` ⇒ `git push` 要凭据时无人应答；
2. `GH_TOKEN` / `GITHUB_TOKEN` 环境变量只对 **gh CLI** 生效，**git 不认这两个变量**；
3. token 来源选错：`secrets.GITHUB_TOKEN` **只对本仓（matrix-tools）有效** ⇒ 拿它推
   `oekit.github.io` 必然 403/无凭据。跨仓写回必须用 **classic PAT**
   （`OEKIT_PROJECT_TOKEN` 在本 org 各仓都有，带 repo scope）；
4. ⚠️ 更糟的一层：push 失败发生在 **"Open consumer issue" 之前** ⇒ 步骤失败即中断后续
   ⇒ **真违规从来没人被报过**（这个 job 看上去在跑，实际只跑到写回就死了）。

#### 改动

- #110：token 取 `secrets.MATRIX_AUDIT_TOKEN || secrets.OEKIT_PROJECT_TOKEN || secrets.GITHUB_TOKEN`；
- push 显式塞 `http.extraheader`：

  ```bash
  AUTH_HEADER="AUTHORIZATION: basic $(printf 'x-access-token:%s' "$GH_TOKEN" | base64 | tr -d '\n')"
  git -c "http.https://github.com/.extraheader=$AUTH_HEADER" push --force origin chore/deps-profile
  ```

  用 extraheader 而不是改 remote URL ⇒ token 不落进 `.git/config`，也不进 `git remote -v` 的输出；
- push 失败时 `::error::` 给出**可执行诊断**（指明该用哪个 secret、为什么 GITHUB_TOKEN 不行）；
- `set -euo pipefail`：让管道里的失败不被吞。

#### 影响面

`consumer_probe` 的判据只喂给 CI 的 `consumer` job 与本地画像生成 ⇒
不影响发版链（`matrix.py` / `audit.py` / `release_post.py`）。

## [v0.1.19] — 2026-10-27

### fix(tools)：远端 tag 读取加重试——一次网络抖动曾打死整条发版后置链

2026-10-27 跑 gormx v0.6.2 的发版后置链（`release_post.py gormx`）时，链在**第三步**
（站点 `versions.json`）死掉：

```
gen_versions 失败：matrix.RemoteReadError: middleware: 远端 tag 读不到
（已试 https://github.com/oekit/middleware.git）——读不到 ≠ 没有，
不能用本地 tag 顶替（#79）
```

⇒ 版本行 PR 已经开了（gormx#33），而**站点与 BOM 都没开**，只能整条链重跑一遍。
实测手动 `git ls-remote` 同一个仓当场可读 ⇒ 是**瞬时**网络抖动，不是真读不到。

#### 根因

`matrix._ls_remote_tags()` 对每个 URL 只试**一次**，`remote_tags()` 再换 origin URL
兜底一次 ⇒ 两次都撞上瞬时抖动就抛 `RemoteReadError`。而「读不到 ≠ 没有」是 #79 的
核心口径（**不能**降级成本地 tag）⇒ 失败得抛，于是一次抖动就把整条链打断。

远端读失败**大多数是瞬时的**（代理抽风 / DNS 抖动 / 连接被重置），不该和
「这个仓真的读不到」用同一种处理。

#### 改动

- `_ls_remote_tags(url, timeout=60, attempts=3)`：每个 URL 最多试 3 次，
  退避 0.5s / 1s / 2s；
- ⚠️ **重试只吸收瞬时抖动，不改 #79 的口径**：全试完仍失败照样抛
  `RemoteReadError`，**绝不**降级成本地 tag（读到空 ≠ 读不到）。

`remote_tags` 是**所有**远端读的事实入口——审计（`audit.py`）、BOM 生成
（`gen_matrix_go.py`）、站点版本表（`gen_versions.py`）、Release 对账
（`gen_releases.py`）都走它 ⇒ 一次抖动原本能打断其中任何一条链。

#### 自测（判据失效必须红）

`scripts/tag_cache_selftest.py` 补 2 例（该文件已接进 CI 的 `selftest` job）：

- **反证 7**：远端读遇到瞬时失败必须重试，不能一次就死（前两次失败、第三次成功
  ⇒ 应读成功，尝试次数 == 3）；
- **反证 8**：全试完仍失败 ⇒ **仍然抛 `RemoteReadError`**（#79 口径不变），
  且尝试次数 == 2 URL × 3 次（证明重试真的发生了）。

**变异验证**：`attempts` 从 3 改成 1（等价于去掉重试）⇒ 反证 7、8 双双变红；
改回 3 ⇒ 7/7 全绿。

## [v0.1.18] — 2026-10-25

### fix(tools)：审计加实时进度行 + BOM「读不到」与「陈旧」分开报

修后台审计任务「Re-run audit for final truth」（`bg_19b83328`，900s 超时）暴露出来的
两个问题：**超时后日志里一个字都没有**，以及**「读不到」被当成「漂移」报出来**。

#### 一、超时后日志全丢

该任务的输出日志只有 **59 字节**——运行时那句
`Background bash failed: Command timed out after 900 seconds`，审计自己的输出全丢。
两个原因叠在一起：

1. **stdout 块缓冲**：Python 的 stdout 在重定向/管道时是块缓冲的。实测一次 48s 的
   审计写进日志文件时，**整个运行期间文件都是 0 字节**，只在进程退出那一刻一次性
   落盘 ⇒ 跑到一半被 kill/超时 ⇒ 什么都没有。
2. **命令形状**：`... | grep -E "..." | tail -15`（管道两端都缓冲，中间还要等进程
   结束才吐）+ 开头的 `sleep 90`（白等 90s 预算）。

改动：

- `scripts/audit.py`：stdout 改**行缓冲**（`sys.stdout.reconfigure(line_buffering=True)`）
  ⇒ 印一行落一行，进程被 kill 也留下已印的部分。
- `scripts/audit.py`：新增 `progress()`，**进度行写 stderr**（stderr 默认行缓冲）。
  写 stderr 而不是 stdout 是刻意的：CI 里 `audit.py > audit-report.txt` 收集的是
  stdout（那份文件会被贴进漂移 issue），进度进的是**日志**（CI 上实时可见），
  **报告文件格式一个字不变** ⇒ `grep -c '❌'` 的漂移计数不受影响。
  进度分 7 个阶段：预取远端事实 / 逐仓检查（24 仓逐个报）/ 站点仓 / 独立门禁 /
  Release 对账 / BOM 新鲜度 / 出报告。
- `scripts/gen_releases.py`：Release 对账是 24 次**串行** GitHub API 调用，是整条
  审计最长的阶段 ⇒ 逐仓进度写 stderr。

改前/改后实测（同一台机器、同一网络条件）：

| | 运行期间日志大小 | 进程被杀时留下什么 |
|---|---|---|
| 改前 | **0 字节**（T+10/20/30/40s 全是 0） | 什么都没有 |
| 改后 | **1346 字节**（T+10s 已有进度） | 「跑到哪一步」清清楚楚 |

#### 二、「读不到」不该混进「漂移」

兄弟会话那条同名任务（`bg_b4bfd6cf`，local 模式）报出 2 项漂移，其中一条：

```
❌ matrix.RemoteReadError: registry: 远端 tag 读不到（已试 https://github.com/oekit/registry.git）——读不到 ≠ 没有，不能用本地 tag 顶替（matrix-tools#79）
```

那是 **BOM 子进程**崩了、audit 取它输出的**最后一行**当漂移消息——读的人根本看不出
这是**读取失败**而不是**产物陈旧**（违反 #79 的口径）。

改动：

- `scripts/gen_matrix_go.py`：新增**退出码契约**（契约的**生产方**是子进程、
  **消费方**是 audit.py，口径只此一处）：`0 = 一致` / `1 = 真漂移（产物陈旧）` /
  `2 = 读不到远端 tag（判不了 ≠ 通过）`。`main()` 捕获 `RemoteReadError` ⇒ 打印干净、
  带修复步骤的消息并返回 2，**不再抛裸 traceback**。
- `scripts/gen_matrix_go.py`：新增 `classify_check(rc, out)`，把退出码翻译成
  (`ok` | `stale` | `unreadable`, 消息)；audit.py 直接调用它，**不靠猜消息文本**。
- `scripts/audit.py`：BOM 子进程退出码 2 ⇒ 报成「BOM 新鲜度**未核对**（读不到远端
  tag，判不了 ≠ 通过）」，不再混进「漂移」。
- `scripts/gen_matrix_go_selftest.py`：新增 2 例（现 7 例）——「读不到 ⇒ 退出码 2 +
  干净消息（不是裸 traceback）」与「退出码分类（0/1/2 ⇒ 一致/真漂移/未核对）」；
  已接线进 `.github/workflows/audit.yml` 的 selftest job。

#### 三、该任务重跑（修正命令形状）

去掉 `sleep 90`、去掉 `| grep | tail`，日志直接落盘：

```
[Re-run audit for final truth — 修正命令形状后重跑]
退出码=0 耗时=54s
[audit] 阶段 6/7 oekit BOM 新鲜度（子进程）
[audit] 阶段 7/7 出报告
远端 tag 读取：24/24 仓成功（0 读失败）
✓ 矩阵审计通过（24 模块 + 站点）
```

审计结论与报告格式**不变**；BOM 产物零变化（`--check` 仍报
`✓ oekit BOM 与远端 tag 一致（v0.1.44，35 模块）`）。
## [v0.1.17] — 2026-10-25

### perf(tools)：远端 tag 读取加进程内缓存 + 并发预取——审计 281s → 48s

后台审计任务（`Final audit run`）反复以 `Command timed out after 900 seconds` +
**输出为空**收场：活没干完，工具只看到「超时」两个字。

**根因不是审计逻辑变了，是同一份远端事实被重复读了几十遍。**

`audit.py` 对同一个仓的「远端最新 tag」问了**四个**地方（README 安装行 / AGENTS.md
当前版本行 / 站点 versions.json / 嵌套模块的父模块地板），而
`matrix.remote_tags()` **没有任何缓存**（每次都真的打一次 `git ls-remote`）⇒
24 仓 × 4 处 = **96 次** HTTPS 读；`gen_releases` 的 Release 对账还要**每个仓的完整
tag 列表**（再 24 次）；audit 把 BOM 生成器当**子进程**跑（再 48 次）⇒ 一次审计
合计 ≈ **168 次**远端读。

实测（同一台机器）：单次读 1.0–2.1s（网络拥塞时 5–10s）⇒ 审计要跑 **281s**，
网络一拥塞就直奔 900s。

改动：

- `matrix.py`：新增**默认关**的进程内远端 tag 缓存
  （`enable_tag_cache` / `disable_tag_cache` / `clear_tag_cache`）——同一进程内同仓
  只读一次；**失败态也缓存**（读不到的仓恰恰最慢：要依次试 canonical HTTPS 和
  origin，两条都失败才抛，重读多遍是最贵的一档），但重抛的是**同一个错误**，
  **不**把「读不到」说成「没有 tag」（#79 的口径不变）。
  **默认关是刻意的**：BOM / versions.json 的快照必须反映**生成那一刻**的远端事实，
  发布类脚本（release_train / gen_versions / gen_matrix_go）永远读最新；只有
  **一次性**的核对流程（audit）才显式开启。
- `matrix.py`：新增 `prefetch_remote_tags()`——**并发**预取各仓远端 tag
  （实测 24 仓串行 34.6s ⇒ 并发 **6.1s**）；失败按传入顺序回调 ⇒ 报告里漂移条目的
  顺序是确定的（并发下按完成顺序回调会让每次跑的报告顺序都不一样）。
- `scripts/audit.py`：开头 `enable_tag_cache()` + 并发预取，之后 4 个调用点与
  Release 对账全部命中缓存（≈168 次 ⇒ 24 次）；读失败**只记一条漂移**（同一仓被问
  四次，记 4 遍会让人以为有 4 个问题）。
- `scripts/gen_matrix_go.py`：每仓读**两次**远端 tag（`latest_version` +
  `_remote_tags`）⇒ 改成读一次、本轮复用；并复用上面的缓存 + 并发预取。
  读失败仍直接抛（fail-loud，#100 的口径）。
- `scripts/tag_cache_selftest.py`（新）：**反证怎么构造**——把缓存去掉 / 把并发
  改成串行，本自测必须失败。5 例覆盖：同仓连读 4 次只打 1 次网络 / 读失败重抛同一
  个错误且不重打网络、也不变成空列表 / 缓存默认关 / prefetch 必须并发
  （`threading.Barrier` 卡住，退化成串行必炸）/ 预取的失败回调顺序确定。
  变异实测：去掉缓存 ⇒ 3/5 例红；把 prefetch 改成串行 ⇒ 并发那例红。
  已接线进 `.github/workflows/audit.yml` 的 selftest job。

实测（同一台机器、同一网络条件，`audit.py --remote-tags`）：

| | 耗时 | 远端读次数 |
|---|---|---|
| 改前 | **281s** | ≈168 |
| 改后 | **48s / 49s**（连跑两次） | 24（并发） |

**5.8×**。审计结论**不变**：`远端 tag 读取：24/24 仓成功（0 读失败）` +
`✓ 矩阵审计通过（24 模块 + 站点）`。GitHub Actions 上的 audit job 耗时 **21s**。

**产物零变化**：`gen_matrix_go.py --check` 改前改后是同一句话——
`✓ oekit BOM 与远端 tag 一致（v0.1.44，35 模块）`。

## [v0.1.16] — 2026-10-25

### fix(tools)：BOM 生成器的 Go 地板取不到就报错——v0.1.42 曾把 hertz 的 1.26.0 写成 1.24.0

`gen_matrix_go.py` 生成 BOM 时**版本取远端 tag、Go 地板取本地 clone**，两路口径分裂：

- 版本：`gen_versions.latest_version` → `_remote_tags`（**远端**）
- 地板：`git -C <dir> show <tag>:go.mod`（**本地 clone 的 git 对象**）

本地 clone 还没 fetch 到那个 tag 时（多仓并行发版、clone 刚建、网络不稳），
`git show` 直接失败 ⇒ 落到旧实现的兜底分支 `return m.group(1) if m else "1.24.0"`。

**关键点**：兜底值 `1.24.0` 不是「未知」而是**一个具体的、看起来合法的地板**——它和
「真的是 1.24.0 的仓」在产物里长得一模一样，下游无从分辨。地板**低报比不报更危险**：
不报会让人去查，报一个具体数字会让人以为那就是事实（按 BOM 选型的消费方会以为
Go 1.24 装得下，拉下 hertz v0.8.5 构建直接失败）。

已污染一个发布物：BOM **v0.1.42** 把 hertz 写成 `Go: "1.24.0"`，而 hertz v0.8.4 /
v0.8.5 的 `go.mod` 都是 `go 1.26.0`（触发条件：生成时本地 hertz clone 尚未 fetch 到
`v0.8.5`）。v0.1.42 已发布、tag 不可撤，只能补发 v0.1.43 修正——**但根因仍在**，
下一个 BOM 版本只要再撞上「本地 clone 缺 tag」就会重犯。

改动：

- #100：`scripts/gen_matrix_go.py`：`go_floor()` **fail-loud**——取不到 `go.mod`、或 `go.mod`
  里没有 `go` 指令 ⇒ 抛 SystemExit，错误消息里带可执行的修复步骤（`git fetch --tags`）
  与 issue 编号；**不再有任何默认地板**。这与 `matrix.remote_tags` 已有的口径一致
  （「读到空」≠「事实为空」，#79）。
- `scripts/gen_matrix_go.py`：新增 `ensure_local_tag()`——取地板前若本地缺该 tag，
  补一次 `git fetch --tags`（**只在真缺时做**，稳态零额外网络开销；fetch 失败不抛，
  真因仍由 `go_floor` 报，它的消息里带 git 的原始 stderr，更可诊断）。
- `scripts/gen_matrix_go_selftest.py`（新）：**反证怎么构造**——把「取不到就报错」
  改回「兜底」，自测必须失败。5 例覆盖：正常路径取到真地板 / 本地缺 tag 必须抛错
  （且消息里不含任何看起来合法的地板值）/ `go.mod` 无 `go` 指令同样抛错 /
  `ensure_local_tag` 能从 origin 补取 / 稳态不做额外 fetch。无副作用、不联网、
  不依赖工作区布局（临时目录造 fixture 仓，「远端」用本地 bare 仓当 origin）。
  已接线进 `.github/workflows/audit.yml` 的 selftest job。
- 兼容性：happy path **零行为变化**——`gen_matrix_go.py --check` 实跑仍报
  `✓ oekit BOM 与远端 tag 一致（v0.1.43，35 模块）`；产物格式零变化（仍是 `Go:` 字段），
  只有「取不到」时从「写假值」变成「报错退出」。

**变异验证（实跑）**：把兜底改回 `return m.group(1) if m else "1.24.0"` ⇒ 反证 1、2
两条用例立刻 FAIL（`应当抛 SystemExit，却正常返回了`）；还原后 5 例全绿。

关联 oekit/matrix-tools#100（产物侧已由 BOM v0.1.43 修正）。

## [v0.1.15] — 2026-10-24

### fix(tools)：维护轮门禁此前从未生效——读不到仓却报「零漂移」，且维护轮标签不存在

月度 workflow `maintenance.yml`（2026-10-19 加入，cron `0 4 5 * *`）**至今 0 次运行、
0 个维护轮 issue**，而**真实地板漂移是 20 仓**（阈值 8）——门禁到期不报，
且没人知道信号丢了。三个根因互相叠加：

1. **`maintenance_check.py` 不认 `MATRIX_BASE`**，CI 布局下 24 仓全部「读不到」。
   脚本硬编码 `BASE = parent.parent.parent`，而 `matrix.repo_dir(repo, base)` 的语义是
   `base or os.environ.get("MATRIX_BASE", ...)`——**base 非空就把环境变量短路掉**。
   于是 docstring 里写的 `MATRIX_BASE=repos python3 scripts/maintenance_check.py` 是无效的；
   CI 里仓克隆在 `$GITHUB_WORKSPACE/repos/<name>`，`repo_dir` 的三个候选一个都不命中
   ⇒ 24 仓全抛 `FileNotFoundError` ⇒ 被 `except Exception` 吞掉 ⇒ `MAINTENANCE_COUNT=0`。
2. **后果是反向的**：`count == '0'` 走的正是「**关闭**维护轮 issue」分支
   ⇒ 门禁方向反了——到期不报、反而关单。
3. **标签 `matrix-maintenance` 在本仓不存在** ⇒ 即使走对分支，`issues.create` 也会
   422 Validation Failed，issue 依然开不出来。（`matrix-drift` 存在，所以 `audit.yml`
   的漂移 issue 开得出来——这就是两个 workflow 表现不一致的原因。）

连带：`align_floors.py` 是同一行硬编码，而它是维护轮**唯一**的整改工具
⇒ 定位错 ⇒ 整改命令打到错误目录。

改动：

- #96：`scripts/maintenance_check.py`：base 解析认 `MATRIX_BASE`（与 `audit.py` 同口径），
  `--base` 可显式覆盖，新增 `--repos` 单仓盘点；**「读不到」与「真的没漂移」分开**——
  读不到的仓计入 `MAINTENANCE_UNDETERMINED`，且**不再打印「✓ 全矩阵地板零漂移」**
  （与 audit 在 #79 对 remote tag 的处理同口径：读不到 ≠ 事实为空）。
- `scripts/align_floors.py`：同样认 `MATRIX_BASE` / 新增 `--base`。
- `.github/workflows/maintenance.yml`：显式传 `--base "$PWD/repos"`；
  `set -o pipefail` 让脚本崩溃传导为步骤失败（而不是被 `tee` 吞成 0）；
  关闭分支收紧为 `count == '0' && undetermined == '0'`——**只有确定没有漂移才关单**；
  计数缺失（脚本崩了）⇒ 明确失败、**不**改动任何维护轮 issue；
  开 issue 前确保标签存在（自愈，不依赖仓外的带外设置）。
- `scripts/maintenance_check_selftest.py`（新）：一道没人验证过的门禁，很可能自己就是
  个假绿。自测用**临时目录 + 临时 git 仓**（不联网、不碰真仓）复刻 CI 布局，证明仓能
  被认出、漂移能被算出来、仓读不到时**不许**输出「零漂移」、`align_floors.py` 同样认
  `MATRIX_BASE`。**改前红 4/5、改后绿 5/5**（同一命令行，失败原因只能是 bug 本身）。
- `.github/workflows/audit.yml`：自测接入既有 `selftest` job。
- `README.md`：补维护轮 workflow 说明与两个工具的 base 口径。

### feat(tools)：维护轮盘点新增 `--repos` 单仓盘点

`maintenance_check.py` 新增 `--repos`，只盘点指定仓（逗号分隔，缺省全矩阵）。
与 `align_floors.py` 的 `--repos` 同款用法——维护轮整改通常是逐仓推进，
全矩阵盘点每次都要重跑 24 仓。

## [v0.1.14] — 2026-10-24

### fix(tools)：嵌套模块支持多层子目录路径——五处「单层目录」假设在 kitex v0.7.0 后全部算错

kitex v0.7.0 把 `observability/tracing/instrumentation/kitexotel` 与 `istio` 拆成嵌套模块（kitex#37）。
Go 的子目录模块 tag 规则要求 tag 带**完整子路径** ⇒ 这类嵌套模块的 tag 是
`observability/tracing/instrumentation/kitexotel/v0.1.0`；而工具链有五处解析按「单层目录」写，
在多层时**算错**：

| 位置 | 旧假设 | 修法 |
|---|---|---|
| `gen_versions.py` | `nested_versions` 用 `tag.split("/", 1)` | 改 `rsplit`（split 会把多层路径切成 path=observability / ver=tracing/…/v0.1.0） |
| `gen_matrix_go.py` | `NESTED_ONLY_TAGS` 正则只放行单层路径 | 正则放宽为允许多层，版本号改 `rsplit` 取最后一段 |
| `release_train.py` | 嵌套模块的 CHANGELOG 取 `module_dir.parent/CHANGELOG.md`（假定在仓根下一层） | 上溯到仓根（含 `.git` 的那层）——多层时原指向不存在的目录，发版被凭空拦下 |
| `verify_release_units.py` | llms.txt 嵌套条目正则只放行单层路径 | 名字与链接正则同步放宽 |
| `audit.py` | 嵌套模块父仓地板门禁的 glob 只扫「仓根下一层」 | 放宽为递归（`**/go.mod`，排除仓根本身） |

对既有 9 个单层嵌套模块**零行为变化**：`gen_matrix_go --check` 与 `gen_versions` 重跑后产物逐字节一致。

### fix(tools)：count_units 数嵌套模块改为递归扫（多层子目录路径不再漏数）

`count_units` 用 `r.glob("*/go.mod")` 只扫「仓根下一层」⇒ 多层嵌套模块被漏数：
实测文件系统里有 **11** 个嵌套模块，单层 glob 只数出 **10** ⇒ 站点文案据此判漂移
（真实 11 / 36，误判 10 / 35）。

改为递归扫 `**/go.mod`，排除仓根本身与 `.git` / `vendor` / `third_party` / `testdata` / `examples`
（与共享 CI 的嵌套模块发现口径一致）。口径数字同步更新：**嵌套模块 11、发版单元 36**（24 根 + 11 嵌套 + 1 伞仓）。

### feat(tools)：NESTED_MODULES 登记表补齐 kitex v0.7.0 拆出的两个嵌套模块

`matrix.py` 的 `NESTED_MODULES` 登记表是「应该有什么」的唯一声明。缺登记会让三类判据失真：

| 判据 | 缺登记时的表现 |
|---|---|
| `verify_release_units.py` 发版单元口径 | 门禁口径 34 ≠ 文件系统推导 36 ⇒ 判「口径分裂」红 |
| `check_section_consistency` llms.txt 逐字节比对 | 规范渲染少两条 ⇒ 站点段漂移红 |
| `check_llms_units` 嵌套模块安装行 | kitexotel / istio 无 `go get` 安装行 ⇒ Agent 装不上 |

补登记 2 条（`kitexotel`、`istio`，含 module 路径与 desc），计数口径同步：嵌套模块 9 → 11、发版单元 34 → 36。

### docs(matrix)：DESC 同步——pkg 补 PeekGetter/stale-if-error 契约、data 门面同步壳转发面

真相源 `matrix.py` 的 `DESC` 与已发布的矩阵表对齐（两处均为**已发布事实的登记**，非新增宣称）：

- **pkg**：补 v0.23.0 起 Peek 非删除式读（可选接口 `PeekGetter` 外置——读到过期条目只算不命中、不删除它，
  stale-if-error 兜底需要那份过期真值留在表内；`SingleFlightCache` 包装 `LocalCache` 时曾因前置检查走
  `Get` 惰性删除而静默废掉 `StaleIfError`，pkg#72）；
- **data**：补 v0.18.0 起 cache 壳 `PeekGetter` 别名 + cachetest 壳 2 个 stale-if-error 契约入口（套件 13 → 15 场景）。

### fix(tools)：登记表的伞仓计数注释去掉过期绝对数

PR #94 把嵌套模块 9 → 11、发版单元 34 → 36，但 `BOM_RELEASE_UNIT` 旁的注释仍写着
「裁决定死 34」——裁决本身（**伞仓必须计入发版单元口径**）没变，变的是总数随嵌套模块增减。
注释里的绝对数会再次过期且误导（读者会以为 34 是定值）⇒ 改为只写裁决、不写绝对数。

## [v0.1.13] — 2026-10-23

### feat(tools)：新增「发布序列倒挂」门禁——版本号回退的旁支发布进不了矩阵也撤不掉

全矩阵 24 个模块仓里，**4 个仓有 5 个已发布版本的 tag 发布时刻晚于同一版本线上
更高的版本**——版本号在时间线上**回退**了：

| 仓 | 旁支版本 | 发布时刻 | 此前已发布的更高版本 | 其发布时刻 | 间隔 |
|---|---|---|---|---|---|
| kitex | `v0.3.9` | 10-15 19:32 | `v0.4.1` | 10-15 16:48 | +2h43m |
| kitex | `v0.3.10` | 10-16 08:39 | `v0.4.1` | 10-15 16:48 | +15h50m |
| redisx | `v0.3.1` | 10-16 10:20 | `v0.4.0` | 10-16 10:17 | **+3m** |
| middleware | `v0.5.1` | 10-17 16:52 | `v0.6.0` | 10-17 16:08 | +44m |
| network | `v0.1.1` | 10-17 16:53 | `v0.5.1` | 10-17 16:51 | **+2m** |

这些版本**都已发布**（tag 在远端、GitHub Release 在、Go module proxy 上可解析）
⇒ 删不得也挪不得（重推 = 已缓存消费方集体中毒，.github#5）。矩阵
（versions.json / llms.txt）只登记 `latest` 与 `breakingIndex`，**不登记它们**
⇒ 对外口径与远端事实不一致。

#### 现有门禁为什么放行

共享 CI 的 `changelog_check.py` 规则 1 查的是「**CHANGELOG 小节**按 semver 严格
递减」——那是**文档序**；倒挂是**发布序**（事实序）。network 的小节顺序
`v0.5.5 … v0.5.0 → v0.1.1` 逐节递减 ⇒ **门禁绿**，而事实序是 `v0.5.1` 先发布、
`v0.1.1` 后发布。**实测 4/4 仓的 changelog_check 全绿**。

#### 新增

- #88：`scripts/verify_version_line.py`——独立 oracle：自己解析 semver、自己读 git
  原始输出（`git for-each-ref --sort=creatordate`），刻意不复用任何现有解析
  逻辑（共享逻辑就有共同盲区，matrix-tools#31 复审原则）；**版本线 =
  (路径前缀, module 路径)**——module 路径变更是「新模块」，新旧两条线各自单调
  （redisx 活例：旧路径 `github.com/oekit/redis` 与新路径 `…/redisx`）；
  某仓一个 tag 都没有 ⇒ 判不了，不当通过。
- `scripts/version_line_known.json`——已登记的 5 处旁支版本，逐条写明事实与处置；
  **未登记的新倒挂仍然判红**（例外表是显式人工放行口，不是漏报口子）。
- `scripts/verify_version_line_selftest.py`——变异自测 **7 例**：版本号回退必须
  抓到且参照是此前已发布的最高版本 / 正常递增不误报 / 嵌套版本线独立 /
  module 路径变更后新线起点不误判 / 同一路径内的回退仍抓到 / 例外表只放行登记的
  那一处 / 无 tag 判不了。

接入 `audit.py`（聚合层 ⇒ 随之进 CI 的 PR 门禁与周巡检）；`audit.yml` 的
selftest job 加入新自测。

#### 自测

```
✅ 自测1：版本号回退被抓到（得到 ['v0.1.5']，参照 v0.3.0）
✅ 自测2：正常递增不误报（得到 []）
✅ 自测3：嵌套版本线独立（得到 []）
✅ 自测3b：module 路径变更后新线起点不误判（得到 []）
✅ 自测3c：同一路径内的回退仍被抓到（得到 ['v0.1.0']）
✅ 自测4：例外表只放行登记的那一处（known=['v0.1.5'] unknown=['v0.1.6']）
✅ 自测5：无 tag ⇒ 判不了（unreadable=1）
```

#### 明确不做

- **不删、不重推任何已发布 tag**（= 已缓存消费方集体中毒）
- 不改已发布版本的内容语义（各仓只补事实声明：network#24 / kitex#33 /
  middleware#46 / redisx#31）

关：#88

## [v0.1.12] — 2026-10-23

### fix(tools)：「远端 tag 是否存在」三条读路径语义统一——发版查重读失败即当「不存在」

#79 把「读到空 ≠ 事实为空」在 GitHub API 侧（ghsafe）与 git 传输侧
（matrix.remote_tags）都做实了，但「远端有没有这个 tag」这条**事实**还有另外
两条读取路径——发版查重与关单守卫——仍是旧语义：只看 `git ls-remote` 的 stdout
非空 ⇒ 读失败 = 「不存在」。

#### 变异实测（修复前）

同一个**确实存在于远端**的 tag，只因**读法**不同就从「存在」翻成「不存在」：

| 读法 | 读成功 | 读失败 |
|---|---|---|
| `release_train.tag_exists_remote` | `True` | **`False`** |
| `matrix.tag_exists` | `True` | **`False`** |

#### 三处漏洞

1. **发版查重 fail-open**：`release_train` 检查面 a「同名 tag 查重」在读失败时
   返回 False ⇒ 「这个 tag 不存在」⇒ **门禁静默放行**。docstring 第 11 行写着
   这条检查的理由：「重推 = 代理/sumdb 缓存集体中毒，.github#5」——恰在最需要
   它的时刻（SSH 掉线 / 网络抖动）放行。
   真正拦住重推的是 `git push` 自身（实测同名 tag 无 `--force` 推送被拒：
   `! [rejected] v1.0.0 -> v1.0.0 (already exists)`，远端 tag 指向不变）⇒
   **不会真的重推成功**，但脚本会在 `git tag -a` 之后崩在 push、留下半截本地
   tag，报错是「already exists」而不是「查重时读不到远端」——排查被带偏。
2. **关单守卫误报**：`close_issue` 的「tag 必须已存在于远端」守卫 fail-closed
   （不会凭空发回执），但报的是「tag 不在远端」——**事实说反了**。这条信息会把人
   推向 `--force`（脚本文案里就写着「确实要引用未发版本需 --force」），而真实
   原因可能只是网络抖了一下 ⇒ 守卫生效的路径被误诊成「刻意的越权」。
3. **第三种语义留在公共函数里**：`matrix.tag_exists` 同样只看 stdout 非空
   （当前无调用方，`release_post.py` 只是 import 未用）。

#### 改法

- #85：`matrix.remote_tag_exists`：这条事实的**唯一**读法（走 `matrix.remote_tags`：
  canonical HTTPS 优先 → origin 兜底 → 失败抛 `RemoteReadError`）；
  `matrix.tag_exists` 收口到它，不再自带语义。
- `release_train.tag_exists_remote` 改走它；`check_module` 接住 `RemoteReadError`
  ⇒ **fail-closed**（不进打 tag 环节），错误信息写明「读不到 ≠ 不存在」。
- `close_issue.tag_on_remote` 改走它；读不到 ⇒ 报「读不到远端 tag（不是不存在）」
  并明确不要用 `--force` 绕过；`--force` 是刻意的越权 ⇒ 显式跳过核对、不发读
  请求（保持自测离线）。

#### 自测与变异测试

- `scripts/remote_reads_selftest.py` 加 6 组用例（I/J/K/L/M/N）：三条读路径各自
  的「读失败必抛」与「读成功必判存在」。该脚本已接进 `audit.yml` 的 selftest job
  ⇒ 自动进 CI 覆盖。
- 变异测试：M1 release_train 退回旧语义 ⇒ **K 转红**；M2 close_issue 退回旧语义
  ⇒ **M 转红**；M3 matrix 退回旧语义 ⇒ **I 转红**；3/3 转红，还原后 **14/14 全绿**。
- 其余自测（close_issue / dependabot_dirs / ghsafe / verify_release_units）全绿；
  `audit.py --remote-tags` 通过（24/24 仓远端 tag 读取成功）。

影响面：只改**读取层**，不碰任何生成器输出（versions.json / BOM 内容不变）⇒
不需要「先落产物再合生成器」的顺序。

## [v0.1.11] — 2026-10-23

### fix(tools)：发版单元门禁漏检伞仓 BOM 仓——llms.txt 覆盖 34 个发版单元的承诺无人守

站点承诺 llms.txt 是「**34 个发版单元**」的机器可读索引（24 根 + 9 嵌套 + 1 伞仓
`oekit`），canonical 口径 `gen_tables.count_units` 也这么算。但发版单元门禁
`verify_release_units` 只校验 24 + 9 = 33，**伞仓压根没进判据**。

伞仓 `oekit` 是货真价实的独立发版单元：有独立 tag（latest v0.1.29）、独立
GitHub Release，下游 `go get github.com/oekit/oekit@latest` 是一次独立的版本获取。

#### 变异实测（修复前）

把站点 `docs/public/llms.txt` 里伞仓那段（`go get github.com/oekit/oekit@latest`）
整段删掉后重跑门禁：

    ✅ 发版单元门禁通过（33 个发版单元 = 24 根 + 9 嵌套；9 条嵌套安装行齐全）
    exit=0

同样的变异对嵌套模块是**红的** ⇒ 门禁的牙没长在伞仓上。而站点
`docs/guide/ai-agent.md` 正对外承诺「llms.txt 覆盖 34 个发版单元（… + **1 个 BOM
伞仓 `oekit`**）」⇒ 这条承诺**无人守**（llms.txt 是 AI Agent 唯一会抓的机器可读索引）。

#### 改法

- #82：`check_llms_units` 增加**伞仓 oracle**：llms.txt 必须含
  `go get github.com/oekit/oekit@latest` 安装行，与嵌套模块同等要求。该函数已被
  `audit.py` 导入（`scripts/audit.py:23`）⇒ 改动自动进 CI 覆盖面（audit.yml 的
  audit job：PR 门禁 + 周巡检），无需新增 CI 接线。
- `check_filesystem_oracle` 增加伞仓的物理证明：目录在 ⇒ 必须真有独立 `vX.Y.Z`
  tag（与嵌套模块同款判据）；目录没检出不报（本地少 clone 一个不该假红）。
- 口径统一到 canonical：新增 `release_unit_count()` = 24 根 + 9 嵌套 + 1 伞仓 = 34。
  伞仓数不写死常量（判定依据是 `BOM_REPO` 不在矩阵登记表里，它若哪天被收进矩阵
  模块，口径自动变 0，不会两处各说各话）。
- 门禁额外做**口径交叉核对**：完整检出时拿文件系统推导（`count_units`）与
  canonical 口径对比，不一致即判红——同一个术语不许对外报出两个数。

#### 自测与变异测试

- 新增 `scripts/verify_release_units_selftest.py`（纯内存 fixture；不联网、不依赖
  工作区布局、无副作用），4 组用例：合法 fixture 零问题、**删掉伞仓安装行必须判红**
  （原始形态）、删掉嵌套安装行必须判红、删掉根模块条目必须判红；另钉住 34 这个口径。
- 变异回归：修复前同一变异 `exit=0`（绿）→ 修复后 `exit=1` 并点名伞仓。
- 接入 `audit.yml` 的 selftest job（与 close_issue / dependabot_dirs / ghsafe /
  remote_reads 四个既有 selftest 并列）。

## [v0.1.10] — 2026-10-23

### fix(tools)：git 传输侧「读到空 ≠ 事实为空」——ls-remote 失败不再静默降级

#75 把「读到空 ≠ 事实为空」在 **GitHub API 侧**做实了（`ghsafe.py`），但矩阵的
「版本事实」还有**第二条**读取路径——**git 传输**（`git ls-remote --tags`），
它此前是裸 `except`，失败即静默降级，且没有任何告警。

两处漏洞：

1. **`gen_versions._remote_tags`**：读失败 ⇒ 直接返回**本地 clone 的 tag**。
   而这个函数的 docstring 写明它存在的理由正是「本地 clone 的 tag 可能没 fetch，
   生成 generatedAt 很新但内容陈旧的 versions.json——比明显陈旧更有害」
   ⇒ 回退到本地 tag 恰好把它要防的 bug 原样放回来。产物 `versions.json`
   （站点对外的版本事实）与 `oekit` BOM（`go get github.com/oekit/oekit@latest`
   一次拉齐的 MVS 地板）都由它喂数据 ⇒ 降级会直接**流向消费方**。
2. **`matrix.latest_tag(remote=True)`**：读失败 ⇒ 返回 `None`，而四个调用方一律
   `if lt:` 跳过 ⇒ 该仓整条检查**静默消失**，报告照样印「✓ 矩阵审计通过」。
   这正是 `audit.yml` 注释里记的 #26 形态：23/24 仓被跳过，报告仍显示通过。

#### 改法

- #79：新增 `matrix.remote_tags`：canonical HTTPS **优先**、clone origin URL 兜底
  ——两条路协议独立（SSH 抽风不影响结论；实测 SSH ≈6.5s/仓、HTTPS ≈1.2s/仓，
  优先 HTTPS 顺带把审计跑快约 5 倍）；两条都失败 ⇒ 抛 `RemoteReadError`。
- `matrix.latest_tag(remote=True)`：读不到 ⇒ 抛错，不再返回 `None`。
  `None` 只保留给「该仓真的一个 tag 都没有」。
- `gen_versions._remote_tags`：统一走 `matrix.remote_tags`，删掉静默本地回退
  （`_local_tags` 随之退役）。
- audit：四个调用点改走 `remote_latest()`，读失败**记为漂移**（该仓这一版没被
  核对过，不能算通过），不再静默跳过；报告加一行覆盖证据——
  「远端 tag 读取：N/24 仓成功（M 读失败）」。按 #75 建立的「零发现必须自带
  覆盖证据」口径：结论行「✓ 矩阵审计通过」在读不到时长得一模一样，不能自证
  「真的读了远端事实」。

#### 加剧因素：origin 协议混用

`_remote_tags` 用各 clone 自己的 origin URL。本机 27 个仓：SSH 22 / HTTPS 5。
实测 25 个含 go.mod 的仓：**SSH ≈6.5s/仓、HTTPS ≈1.2s/仓（慢 5.4 倍）**；
更要紧的是**可用性不对称**（HTTPS 走 gh 的 token，SSH 依赖本机 key/agent）
⇒ 一条 SSH 链路抽风时，**21/25 个仓的版本事实静默退化成陈旧本地 tag，
audit 照样报绿**。本轮实测未触发降级（25/25 仓 `ls-remote` 全部成功，
远端 tag 数 == 本地 tag 数）⇒ 本轮 audit 的绿是可信的——**但那是运气，不是机制**。

#### 自测与变异测试

- 新增 `scripts/remote_reads_selftest.py`（假 git + 临时目录；不联网、不依赖工作区
  布局、无副作用），8 组用例：origin 失败走 HTTPS、两条都失败必抛错、
  exit 0 + 空 stdout 是合法空事实、`latest_tag` 取最高版本、canonical 优先于
  origin、HTTPS 失败回落 origin、`gen_versions._remote_tags` 不回退本地 tag。
- 变异测试（红在**断言**层而非编译/导入层）：M1 `remote_tags` 退回「失败回退本地
  tag」⇒ B 转红；M2 `latest_tag` 退回「失败返回 None」⇒ D 转红；M3
  `gen_versions._remote_tags` 退回「失败回退本地 tag」⇒ F 转红。**3/3 转红**，
  还原后 8/8 全绿。
- 已接进 `audit.yml` 的 `selftest` job（与 `ghsafe_selftest.py` 同层）。

#### 影响面

只改**读取层**，不碰任何生成器输出——实测 `gen_versions.py --stdout` 与已发布
`versions.json` **完全一致**（忽略 `generatedAt`），`gen_matrix_go.py --check`
亦一致 ⇒ **不需要「先落产物再合生成器」的顺序**。但它改的是**门禁自己**，
所以必须带自测 + 变异测试，否则等于给门禁换了个没牙齿的实现。

详见 PR #80 / #81。

## [v0.1.9] — 2026-10-22

### fix(tools)：读到空 ≠ 事实为空——GitHub 偶发返回空集合，导致 audit 假漂移与 PR 被误关

2026-10-22 巡检实测：**GitHub API 会间歇性返回空集合**（20~30% 的请求）——
不是限速、不是权限、不是客户端解析错，服务端这一次就返回了空：

- `GET /repos/{o}/{r}/releases` ⇒ 实测 10 次里 2 次返回 `200` + `[]`（5 字节）；
  **同一 URL 用 curl 带 token 直连同样复现** ⇒ 排除 gh 客户端与本地网络；
- `POST /graphql`（ProjectV2 items）⇒ 实测 10 次里 2 次返回 `totalCount=0, nodes=[]`；
- `gh api --paginate ... --jq '.[].tag_name'` ⇒ 读到 `[]` ⇒ jq 过滤后**零行输出**
  ⇒ 调用方看到的就是「exit 0 + 空输出」。

「读到空」被当成「事实为空」，三处都会得出**完全相反**的结论：

- **audit 报假漂移**：旧 `existing_releases` 把空当成「一个 Release 都没有」
  ⇒ 实测 11 个仓被报「N 个 tag 缺 Release」，而逐仓用可靠路径复核的真实 parity 是
  **24/24 全绿**（每个仓 tags == releases，missing 全空）；
- **PR 被当成 issue 关掉**：`target_is_pr` 读空 ⇒ JSON 解析失败 ⇒ 判成「不是 PR」
  ⇒ 对**未合入**的 PR 调 `gh issue close`——v0.1.8 刚修掉的坑从这条缝复活；
- **分支保护被当成没有**：`current_protection` 读空 ⇒ 也返回 None
  ⇒ 把「读不到现状」当成「这仓没有保护」⇒ 按错误现状去改配置。

#### 新增 `scripts/ghsafe.py`：远端读取层

- **命令非零** 与 **正文为空/不可解析** 分开表达（`GhCommandError` / `GhReadError`）
  ——调用方不能再一起 `except` 成「没有」；
- **空结果不采信**：要读到空得**连续 4 轮都是空**才认，中途任何一轮拿到非空就立刻返回；
- **读不到就报错**，不猜：宁可脚本失败，也不把「读不到」当成「没有」。

#### 配套改动

- `gen_releases.existing_releases` ⇒ 空则**换条独立路径重读**（GraphQL ↔ REST 交叉验证），
  连续 4 轮都空才认「事实为空」——真没建过 Release 的仓仍会被**如实报成真漂移**
  （不能因为修假红而漏真红）；
- `gen_releases._has_token` ⇒ 改用 `gh auth status` 判认证：旧实现只看 env 变量，
  看不见「gh 已登录（keyring / hosts.yml）」这种常态 ⇒ 本机明明有认证却被当匿名，
  于是走了最容易抖的 REST 路径，而实测 10/10 稳定的 GraphQL 路径没被用上；
- `close_issue.target_is_pr` ⇒ 读不到就**中止**（绝不当成「不是 PR」）；
- `pr_flow.current_protection` ⇒ 404 才当「无保护」，读不到就显式失败。

#### 自测与变异测试

新增 `scripts/ghsafe_selftest.py`（假 gh；12 组用例 + 3 条重试次数断言），
已接进 `audit.yml` 的 selftest job。假 gh 复刻真实故障的三种形态：
「前 N 次 exit 0 + 空正文、之后才有数据」「永远空」「命令失败（403/404）」。

变异测试（红在**断言**层而非编译/导入层）：

- `gh_json` 的空正文退回旧语义（直接返回 `{}`）⇒ A/B/H 转红，
  其中 H 红在 `IS_ISSUE`（正是「PR 被当 issue 关掉」那个面）→ 12/15；
- `existing_releases` 退回「读一次，空就是空」⇒ E/F 的重试次数断言转红 → 11/15；
- 还原 ⇒ 15/15（exit 0）。

#### 效果

`python3 scripts/audit.py` ⇒ **✓ 矩阵审计通过（24 模块 + 站点）**（exit 0），
与逐仓复核的真实 parity（24/24）一致；假漂移 11 项消失。

## [v0.1.8] — 2026-10-22

### fix(tools)：回执链三个硬缺陷——无发布的改动没有回执通道、PR 被当成 issue 去 close、重跑重复发

三个缺陷同源于一件事：**回执是巡检链的最后一环，却只在「发了版」这一条路径上存在**。
2026-10-22 实测：上一轮一次性处理 25 个条目（各仓一条入板并发组修复），
合入后 25 个条目**全部零回执**、看板却已 Done ⇒ 回执静默丢失、无任何门禁会报。

- **新增 `--no-release` 模式**（不发 SemVer 的改动也能发回执）
  - 此前脚本硬要求 `--tag`，回执内容围绕「版本 + CHANGELOG 小节 + Release 链接」组织
    ⇒ CI 基础设施 / 文档 / 治理配置这类**不构成发版单元**的改动
    **没有任何可用的回执通道** ⇒ 巡检链走到最后一步只能跳过
  - 回执形态：变更内容（`--note`）+ 合入证据（PR 链接 / merge commit / 合入时间 / CI 结论）
    + 显式声明「无 SemVer 发布」并说明**为什么**不发
  - `--tag` 与 `--no-release` **恰好二选一**（都传或都不传都判红）
- **目标是 PR 时只发回执、绝不 close**
  - GitHub 的 `issues` 端点与 `gh issue view` 对 **PR 编号**都能解析，
    而 PR 的 state 是 `MERGED`/`OPEN`（不是 issue 的 `CLOSED`/`OPEN`）
  - ⇒ 旧逻辑会对 PR 调 `gh issue close`：**对未合入的 PR 就是「不合并直接关掉」**；
    且关单后校验 `state == "closed"` 对 PR 永远不成立 ⇒ 脚本必然误判红
  - 实测：上一轮那 25 个「issue」**实际都是 PR**（`is_pr=true`）
  - PR 尚未合入时回执写「已提交修复（PR 尚未合入）」而**不**写「已合入修复」——不做假声明
- **幂等**：回执已在 ⇒ 跳过投递直接收工，避免重跑在评论区堆一串重复回执
- **回执判据收紧**：从「提到该 tag」升级为「**同时**提到全部 needle」
  （发版模式 = tag；无发布模式 = 「无 SemVer 发布」+ PR 号）
  ——「issue 上有任何评论就算数」在旧回执残留 / 评论发到别的 issue 时都会假绿
- **合入证据自动取证**：`gh pr view` + `gh pr checks` 取 PR 链接 / merge commit /
  合入时间 / CI 结论；**取不到证据不让整条回执失败**——投递是硬要求，证据完整是软要求
- **自测扩到 10 组用例**，并用**变异测试**证明自身有效：12 个变异点
  （判据退化 / 删掉无发布分支 / 跳过投递 / 丢标记 / 丢证据行 / needle 变弱 /
  PR 被 close / 去掉幂等 / 未合入却声明「已合入」…）**全部红在断言层**，无一漏网
  - 首轮自测有 **2 个变异点漏网**：「PR #70 出现在回执里」这条弱断言被默认正文
    「见 PR #70。」满足了 ⇒ 改传 `--note` 并把断言卡在「**合入**」证据行上
  - 另修一处**用例间串扰**：临时记录文件名由参数派生，用例4 与用例10 参数相同
    ⇒ 共享记录文件 ⇒ 用例10 误判成「重复发布了评论」⇒ 临时文件名加**唯一 case 标签**

## [v0.1.7] — 2026-10-22

### feat(audit)：dependabot 目录存在性门禁——已 retract 的嵌套模块残留条目会让 dependabot 每周必失败

- 判据：各仓 `.github/dependabot.yml` 里 **gomod ecosystem** 的 `directory:` 条目，
  指向的目录必须**存在**且含 `go.mod`；两种失败分开报（目录不存在 = 残留登记该删 /
  目录在但无 go.mod = 路径写错该改）
- 背景见 [oekit/data#39](https://github.com/oekit/data/issues/39)：`all/` 聚合嵌套
  模块在 v0.5.0 门面化时已 retract 并删目录，但 dependabot.yml 里的 `directory: /all`
  残留登记让该条 job **每周必失败**（`dependency_file_not_found: No go.mod files found`）
  且**不会自愈**——它不报 build 错（不在 go 编译链路上），只在 dependabot 自己的
  run 里红，且每周一次
- 判据抽到 `scripts/dependabot_dirs.py`（单一事实源，行解析而非 yaml 库——CI 的
  python 环境是裸装的，不该为这一个门禁引入 pyyaml 依赖），配
  `scripts/dependabot_dirs_selftest.py` 自测并挂进 `audit.yml` 的 selftest job
- 自测用**变异测试**证明自身有效：分别掐掉「gomod 生态过滤」「go.mod 存在性检查」
  「目录存在性检查」三处逻辑，自测各自必须失败（实测发现：只断言「报错点名了 /all」
  时，掐掉「目录存在性检查」自测照样绿——目录都不存在时「没有 go.mod」那条分支也
  同时成立 ⇒ 报错措辞必须断言到「不存在的目录」这一层）

### fix(tools)：发版收尾链三处硬失败——自动归位 main、lease 强推、--help 守卫

- `prkit.sync_main`：现场不在 main 且工作树干净 ⇒ 自动归位 main（原来直接
  `SystemExit`，整条收尾链退出 1——2026-10-22 实测站点仓停在 `docs/version-bump`）
- `prkit.push_branch`：远端同名分支含不在 main 上的提交 ⇒ 按 lease 强推复位
  （原来普通 push 报 `non-fast-forward`，整条链退出 1；lease 失配则拒绝，不覆盖他人工作）
- `release_post --help`：只打印不动作（原来会真跑一条收尾链——2026-10-22 实测误触发
  生成了一份陈旧的站点 PR 与 BOM PR）
- `matrix.tag_exists` / `matrix.declared_version`：版本号事实核对的两个事实源
  （查**远端** tag / 仓内**声明**版本；两者不一致 = 版本号断点，消费方永久拉不到
  且无门禁会报）

## [v0.1.6] — 2026-10-21

### fix(close_issue)：回执投递路径的大小写 bug——state 归一化为小写

- 上一轮（v0.1.5）补了「回执没落地要判红」，**判据这半边是对的**：本轮实测确实
  抓到了回执丢失（脚本如实报「回执未落地」）。但**投递路径那半边仍然是坏的**——
  所以判据每轮都在报同一个失败，而回执依然没落地
- 根因：真实 `gh issue view --json state --jq .state` 返回的是**大写** `CLOSED` /
  `OPEN`，而脚本比较的是小写 `"closed"` ⇒「issue 已关闭 ⇒ 改走 `gh issue comment`
  单独补发」这条分支**永远走不到** ⇒ 一律调 `gh issue close --comment` ⇒ 真实 gh
  对已关闭 issue 打印 `! Issue ... is already closed`、**以 0 退出、且不贴评论**
  ⇒ 回执静默丢失
- 本轮实测：pkg#46 / pkg#48 / concurrency#56 三条回执全部没落地（三条 issue 上
  评论数均为 0）——**判据红得对，投递是坏的**
- #65：修法：`issue_state` 读取时归一化成小写（`.lower()`），比较口径不变

### test(close_issue)：自测 fixture 改用真实 gh 的取值形态

- `close_issue_selftest.py` 的假 gh 把 state 取值写成小写 `closed`，而真实 gh 返回
  大写 ⇒ **自测在一组现实里不存在的取值上通过**，真实调用里却失效——**自测本身
  成了盲区**（与「门禁与被检对象共享逻辑」同类错误：验证的是假想输入下的行为，
  不是现实输入下的行为）
- fixture 改用真实取值 `CLOSED` / `OPEN`；另加一条小写容错用例
- 反证自检实测：掐掉 `.lower()` 后自测必然失败（用例1 报「回执未落地」、退出码非 0），
  恢复后通过

## [v0.1.5] — 2026-10-21

### fix(close_issue)：回执必须真落地——已关闭 issue 走 comment 补发，判据不信退出码

- 现象：issue 往往已被 PR 正文的 `Closes #N` 在合入时**自动关闭**；随后
  `gh issue close --comment` 对已关闭 issue 只打印「! Issue ... is already closed」
  并**以 0 退出**，评论**根本不会发**——而旧脚本只看退出码，于是每轮都打印
  「✓ 已回执并关闭」，**回执一条都没落**（本轮 3 个 issue 的回执全丢，已手工补发）
- 修法：先读 issue 状态——已关闭走 `gh issue comment` 单独补回执，未关闭才走
  close+comment；收尾**复核**回执真的落在 issue 上（存在提到该 tag 的评论），
  否则判红；关单同样复核状态确实变成 closed
- 判据是「回执真的落地」，不是「命令返回成功」——这是本条与旧实现的根本差别
- 自测：`scripts/close_issue_selftest.py`（带反证）——用假 gh 复刻真实 gh 的静默
  失败，断言①已关闭 issue 也会补发回执 ②回执未落地时判红不假绿；反证已验：
  把「已关闭 → 改走 `gh issue comment`」回退成旧写法，自测必失败
- 接线：并入 `.github/workflows/audit.yml` 的 `selftest` job（pull_request 触发）——
  共享的 `python-ci.yml` 刻意不执行脚本本体，自测放本仓 workflow 才算数；
  不接线的话这就是一条「没人跑的承诺」

## [v0.1.4] — 2026-10-20

### fix(audit)：breakingIndex oracle 不再要求覆盖「未发布」内容

- 现象：audit 报「hertz: CHANGELOG 有破坏性标记但 breakingIndex 未覆盖（bullet，
  Unreleased）」——但那**不是**矩阵漏收：hertz 的 `## [Unreleased]` 段尚未发布
  （最新 tag v0.7.1），矩阵描述的是**已发布**版本线，未发布内容进矩阵反而是提前剧透
- 根因：oracle 的 `_oracle_markers()` 无条件收下所有版本段里的标记，只有「段标题」
  分支才跳过非 semver 版本头，`bullet` / `standalone` 分支**没跳** → 误报
- 修法：新增 `ORACLE_PUBLISHED_RE`（只认 `vX.Y.Z`），oracle 只收**已发布版本段**
  里的标记；生成器侧口径本就正确（`_normalize_version` 对 Unreleased 返回 None）
- 实测：全矩阵 oracle 标记 33 → 32，**只少 hertz 那 1 条未发布的**，其余覆盖未丢
- 这条误报会**卡住全组织的 matrix-tools PR 门禁**（PR 模式下 drift≠0 即红）

## [v0.1.3] — 2026-10-20

### feat(nested)：嵌套模块加 `hostVersion`——与父仓的版本对应关系（#37 ① 口径落地）

- 背景：嵌套模块**不与父仓同号**（口径裁决见 issue #37 ①）——0.x semver 里 minor
  号就是破坏性轴，强行同号等于对下游说「这里可能不兼容」而实际零内容变更；
  且同号不构成兼容性保证（`logx v0.7.1` 与 `logx/sink v0.7.1` 是两个独立 module，
  Go 不做任何检查）。改为**显式登记对应关系**
- `gen_versions.py`：`nested[]` 新增 `hostVersion` = 该嵌套发布所处的**父仓版本区间**
  （判据：**commit 祖先关系**——父仓根 tag 的 commit 是该嵌套发布 commit 的祖先
  ⇒ 该发布落在那个父仓版本之后、下一个父仓版本之前）。客观 git 事实，不依赖
  CHANGELOG 措辞
- `verify_release_units.py`：门禁**自带**一套推导（**tag 日期序**——父仓根 tag
  里创建时间不晚于该嵌套 tag 的取最新者），与生成器**不同源**；两者交叉比对：
  共享判断逻辑就会一起错、门禁照样全绿（#31 的教训）
- 门禁新增 oracle C：已发布 `versions.json` 的 `nested[]` 必须与门禁推导一致
  （版本 + hostVersion 双向）；且产物里登记的嵌套模块**目录必须还活着**
- 顺带修掉一个真 bug：`versions.json` 一直登记着 `data/all v0.1.1`——该嵌套模块
  已由 data v0.5.0 声明 **retract**、目录已删除，矩阵却仍把它当可按需取用的模块
  报给下游。生成器现在**跳过目录已不存在的嵌套模块**（撤回≠删除 tag，已发布物不动）

## [v0.1.2] — 2026-10-20

### fix(release-train)：CHANGELOG 门禁预校验必须在 CHANGELOG 所属仓的目录里跑

- `changelog_check.py` 用 `git describe --exact-match --tags HEAD` 判断「HEAD 处于 tag」，
  但 `release_train.py` 调用它时**没切目录** → 拿到的是**调用方所在仓**的 tag
- 实测踩过：从 matrix-tools 目录校验 data 的 CHANGELOG 时，matrix-tools 的 HEAD 恰好
  有 tag `v0.1.1` → 误报「data 的 HEAD 处于 tag v0.1.1，但无同名小节」——
  data 根本没有 v0.1.1 这个 tag，**报错指向的仓和版本号都是错的**，发版被凭空拦下
- 修法：`validate_changelog` 传 `cwd=` CHANGELOG 所属仓根目录（从 CHANGELOG 路径向上
  找 `.git`），嵌套模块的 CHANGELOG 同样正确定位到自己的仓

## [v0.1.1] — 2026-10-19

### feat(land-order)：跨仓生成器变更的落地顺序工具化（#34）

- 新增 `scripts/land_generator_change.py`：跑生成器 → diff 产物 → 按序开产物 PR
  （站点 `versions.json` → oekit BOM）→ 打印「产物 PR 已开，可合生成器 PR 了」。
  默认只检查（跑生成器 + diff + 列待落地产物），`--apply` 才推分支开 PR
- 产物里**只有时间戳变化**时不算实质变更——否则脚本每次都报「产物有变化」，
  排查者会学会忽略这个输出，工具就废了
- `audit.py`：门禁的「漏收/多出」报错**带上落地顺序提示**（指向 #34 与新脚本）
- `README.md`：新增「跨仓生成器变更的落地顺序」章节——三种顺序的后果对照表
  （最易漏的是 B：用旧生成器落产物）、四步正确顺序、脚本用法

### feat(breaking-index)：补路径级移除信号 + 归属校验门禁（#36）

- `refactor` 段里的**路径级移除**（如「`github.com/oekit/x/y` → `github.com/oekit/x`」）
  是真 breaking，但条目正文未必带关键词——补信号识别这类路径迁移
- 补**归属校验门禁**：条目声明的版本必须归属到正确的 module（防止嵌套模块的
  条目被错记到父模块）

### chore

- 产物同步至 82 条 breakingIndex（含嵌套模块 CHANGELOG 与路径级移除信号）

## [v0.1.0] — 2026-10-19

### feat(breaking-index)：breakingIndex 改以各仓 CHANGELOG 的 Breaking 段为源

- 旧实现只做**行内关键词匹配**（`breaking|不兼容|破坏性`），漏掉绝大多数已标注条目——
  关键词在**段标题**里，条目行内没有（典型如 registry v0.4.0 的
  `- **SPI 包提升至模块根**`）。实测 24 模块中 5 模块 15 条 Breaking 未收录，
  registry/nns/tracing 的 breakingIndex 曾是**空数组**，而这正是下游必断的变更
- #31：解析口径改为五路**确定性信号**并用：
  - A) 段标题即语义信号（`### Breaking` / `### BREAKING` / `### 不兼容` / `### 破坏性`），
     段内条目一律收录；conventional 破坏性标记段（标题以 `!` 结尾）同理
  - B) 条目正文含 breaking/不兼容/破坏性（覆盖无 Breaking 段的模块）
  - C) 条目**加粗前缀**同时含「提升」与「模块根」（本仓自身 import 路径变更；
     判据卡在加粗前缀，避免把「依赖升级：registry v0.4.0（SPI 包提升至模块根）」
     这类别仓变更收进来）
  - D) 加粗前缀含 `!`（`**feat!**` 等 conventional 破坏性标记）
  - E) **顶格独立成行**的破坏性标记（`**BREAKING**: ...`，不带 `- ` bullet 前缀）——
     gormx v0.6.0 与 hertz v0.7.0 的主键类型泛型化正是这种写法，旧解析器按
     `startswith("-")` 过滤 → 标记行与其后**全部**条目一起漏收
- 嵌套模块的 CHANGELOG 一并扫描（版本号带路径前缀，如 `redis/v0.2.0`）——
  嵌套模块的破坏性变更同样是下游必断的
- 条目边界含多行续行与缩进子条目（跨行条目只取首行会把变更说明截断）

### feat(audit)：新增 breakingIndex 完整性门禁 + 独立 oracle

- 条目级**全量双向比对**：CHANGELOG 标注的破坏性条目必须在 versions.json 里逐条在位；
  versions.json 里的条目必须能在 CHANGELOG 里找到（反向防手改漂移）
- 刻意**不按已发布 tag 过滤**——那会在「本地没 fetch 到那些 tag」时把条目误判为
  未发布而跳过，是**门禁假通过**的典型形态（规则照常在报告里，一件坏事不判）
- 另加一路**独立 oracle**：判据**刻意不复用解析器逻辑**——上面的双向门禁两边共享
  同一套判断，解析器一旦有盲区两边一起漏、门禁照样全绿。oracle 直接扫 CHANGELOG
  原文找肉眼可见的标记形态，再要求 breakingIndex 必须覆盖到，验的是
  「原文里写着的破坏性，矩阵有没有如实告诉下游」
- 机器判不了的疑似破坏性（`**refactor(...)**` / `### Changed` 段）打成 ⚠ 提示，
  不阻塞 CI，也不静默吞掉

### fix(diagram)：pkg 芯片微库清单补齐并校正计数

- pkg 芯片此前停在「20 合 1」——漏了 v0.15.0 新增的 `urlguard`
- 补齐 `urlguard` / `cli` / `pack`，计数校正为 **23 合 1**；明暗两版 SVG 同步重生成
  （oekit 主仓 + 站点仓共 4 份产物）

### chore(desc)：matrix.py 的 DESC 口径同步

- `pkg`：23 合 1 + `cli`/`pack` 新子包 + `stringx.Masker` + `LocalCache` 可选形状
- `timertask`：Redis 后端迁嵌套模块 `timertask/redis` + 新增 `local` cron 调度器子包
- `data`：门面壳跟随源仓演进（cache 壳补 LocalCache 可选形状、cachetest 壳补 5 个
  契约套件入口、timertask 壳的 Redis 形态随源仓迁出）
