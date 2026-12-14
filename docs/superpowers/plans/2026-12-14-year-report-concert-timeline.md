# 年报演出时间线与 P11 色块图实现计划

> **面向 AI 代理的工作者：** 按本计划逐任务实现；以 390×844 的真实浏览器截图核对新页面与 P11 色块图。

**目标：** 将个人演出记录幂等写入 SQL Server ODS，接入年报并在四季页之后增加年度现场时间线，同时修正用户截图中 P11 矩形树图未铺满画布的问题。

**架构：** 演出记录由 UTF-8 JSON 清单维护，通过独立导入脚本按稳定 event_key upsert 到 dbo.ods_jumusic_concert。年报数据查询按年份取回已参加和计划中的记录，Python contract 计算统计并生成 P33；Vue 页面消费 contract 渲染时间线。P11 继续使用 ECharts treemap，但显式给出布局边界并按真实页面截图调整。

**技术栈：** Python、pymssql、SQL Server、Vue 3、ECharts 6、Vite。

---

## 文件职责

- 创建 `scripts/year_report/sql/ods_jumusic_concert.sql`：可单独执行的 ODS 表 DDL。
- 创建 `scripts/year_report/data/concert_events.json`：可编辑的演出源数据，保存五条 2026 初始记录。
- 创建 `scripts/year_report/import_concert_events.py`：输入校验、表初始化、事务内幂等 upsert。
- 修改 `scripts/year_report/year_report_queries.py`：新增按年读取演出数据集。
- 修改 `scripts/year_report/build_year_report.py`：将查询结果保留在报告 JSON 中，供 contract builder 消费。
- 修改 `scripts/year_report/year_report_contract_builder.py`：从数据库/JSON 读取演出记录并构造 P33；在 P11 图表 summary 上保留完整颜色桶。
- 创建 `tools/year-report-app/src/pages/P33ConcertTimelinePage.vue`：时间线和统计展示。
- 修改 `tools/year-report-app/src/lib/pageRegistry.js`、`reportTheme.js`：注册 P33 组件与章节主题。
- 修改 `tools/year-report-app/src/pages/P11CoverColorPage.vue`：让 treemap 使用完整图表边界和合适的色块分布。

## 任务 1：ODS 表和可重入导入

- [ ] 创建 SQL Server DDL：`event_key nvarchar(100)` 主键、`event_datetime datetime2(0)`、`event_name nvarchar(300)`、`city nvarchar(100)`、`venue nvarchar(300)`、`event_status varchar(20)`、`etl_created_at`、`etl_updated_at`；状态 CHECK 约束仅允许 attended/planned/cancelled。
- [ ] 建立 JSON 清单，写入 2026 年 5 场记录，状态为 4 场 attended、1 场 planned。
- [ ] 实现 CLI 导入：校验全量输入后再连接数据库；按 event_key 使用带锁的存在性判断执行 UPDATE/INSERT；一份文件使用一个事务；重复导入打印插入/更新计数；异常回滚并返回非零退出码。
- [ ] 支持 `--input`、`--db-url`、`--dry-run`；数据库连接参数复用项目 `JUMUSIC_DB_*` 约定，不在脚本里写默认账密。

## 任务 2：年报查询与 contract 数据

- [ ] 在 `year_report_queries.py` 增加 `data_p33_concert_events`（many）和年份范围查询，按 event_datetime 升序返回 event_key、时间、名称、城市、场馆、状态。
- [ ] 在 `build_year_report.py` 收集该 dataset，并将 `concert_events` 作为报告顶层字段写入 JSON。
- [ ] 在 `year_report_contract_builder.py` 的 DB raw-report 路径补充同一查询，让 DB 直出与 JSON 输入两条路径返回相同字段。
- [ ] 页面构建函数只纳入 attended/planned，按时间排序；统计 attended 行数和 attended 城市去重数；取消项不显示。
- [ ] 分配 P33 页面元数据，并将 `MOBILE_PAGE_ORDER` 排为 P15、P33、P16；空列表仍生成空状态页。

## 任务 3：时间线页面

- [ ] 创建 Vue 页面，显示“已参加场次”“到访城市”两项统计；按日期展示演出卡片、城市、场馆和状态标签；planned 单独显示“计划中”。
- [ ] 沿用 ReportPageShell、设计宽高与全局主题变量；为 5 项记录控制行高与空白，让页面在 390×844 内完整显示。
- [ ] 注册 P33 和专属主题色；页面标题使用“年度现场回忆”。

## 任务 4：P11 treemap 视觉修正

- [ ] 为 ECharts treemap 显式设置 left/top/width/height，避免默认绘图区缩小后偏在左侧。
- [ ] 保留真实颜色权重、悬停详情和图例统计；不将 treemap 中的“其他颜色”虚构成单一实际主色。
- [ ] 通过 390×844 浏览器截图确认色块图填满卡片、图例不溢出、页面摘要可见；根据截图继续微调后重截。

## 任务 5：可视化验证与交付

- [ ] 用 5 条本地演出记录构造 contract 截图数据，不连接远程 MSSQL；确认 P33 数字为 4 场/3 城且 12 月 27 日标为计划中。
- [ ] 执行 `npm run build` 确认 Vue 页面可构建。
- [ ] 在浏览器 390×844 视口分别截取 P11 与 P33 页面，检查层级、留白、状态可读性和页面完整度；交付截图供用户审阅。
- [ ] 检查 `git diff --check` 和分支状态，只提交本计划及本功能文件。
