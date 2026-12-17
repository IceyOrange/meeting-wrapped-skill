# Meeting Wrapped Skill

从单一用户的 Moonix 记录出发，制作有依据、可分享的个人会议回顾。覆盖工作主旋律、阶段里程碑、时间节奏、发言洞察、MeetingBTI 与小彩蛋，默认交付离线可打开的单文件 HTML。

## 安装

将 `skills/meeting-wrapped` 整个目录复制到支持 `SKILL.md` 的客户端技能目录，例如 Codex 项目中的 `.agents/skills/meeting-wrapped/`。保留 `assets/`、`references/`、`scripts/`、`examples/` 的完整目录结构。字体资源约22MB，供离线构建使用。

## 使用

> 使用 meeting-wrapped，结合我在 Moonix 的所有可访问记录，制作自启动以来的个人会议回顾。

需要已授权的 Moonix 只读连接器，或用户提供的记录导出。这个仓库本身不提供 MCP 服务，也不会自动配置 OAuth。工具缺失时先说明访问限制；数据缺失时降级，不补造数字。

## 让不同 Agent 使用同一套前端

默认视觉与呈现契约 **1.5.0**。统计短说明与详细算法已分字段：正文有长度限制，详细 note 仅在 i 内展示；时间图必须声明次数/时长、样本数与分组边界。1.0 数据请按 [迁移说明](skills/meeting-wrapped/references/statistics-contract.md) 更新。Agent 应先读 [前端视觉契约](skills/meeting-wrapped/references/frontend-spec.md)，按 schema 填写真实数据，然后复用随包 HTML/CSS/JS；不从风格描述重新设计页面。

```bash
python skills/meeting-wrapped/scripts/test_build.py
python skills/meeting-wrapped/scripts/build_report.py skills/meeting-wrapped/examples/demo.json /tmp/meeting-wrapped-demo.html
# 真实报告：将 examples/demo.json 换成位于私有工作区的 report-data.json。
```

可选的浏览器验收（已安装 Playwright 与 Chromium 时）：

```bash
python skills/meeting-wrapped/scripts/check_frontend.py
# 只有明确更新默认视觉版本时才重做参考图：
python skills/meeting-wrapped/scripts/check_frontend.py --update-reference
```

构建只依赖 Python 3.9+。默认需 `fonttools` 裁剪字体；未安装时使用 `--system-fonts` 轻量模式，不嵌入完整字体。模板支持必备模块与可选里程碑、节奏、极值和想法回声；发言洞察只融入人格依据。结构化输入会校验来源引用、字段和四维字母一致性。

对照 [手机参考图](skills/meeting-wrapped/examples/reference-mobile.png) 与 [桌面参考图](skills/meeting-wrapped/examples/reference-desktop.png)。参考图和 [demo.json](skills/meeting-wrapped/examples/demo.json) 均为虚构数据，不能用于真实报告。字体、断点、组件和交互保持一致；不同内容长度与浏览器引擎仍可能改变具体换行。

## 设计要点

- 以会议与几条工作主旋律为核心，严格区分本人贡献、团队进展和未完成计划。
- 使用真实统计口径，保留长会议；发言指标注明本人识别覆盖和样本限制。
- MeetingBTI 是只读会议风格画像，不预设任何四字母类型；方法就地说明，正文与分享卡简洁自信。
- 四维采用协调的整卡四色；说明与同段多个来源合为一个圆圈 i，就地悬浮查看，不跳页。
- 清楚的章节标题与当前位置导航，手机和桌面自然换行。
- 重要信息默认展示，减少不必要换行；末尾用原话、回应和生活小句构成清楚的收束。

## 文件

- [SKILL.md](skills/meeting-wrapped/SKILL.md)：主工作流程。
- [数据口径](skills/meeting-wrapped/references/data-methods.md)：统计、发言、极值及里程碑规范。
- [前端视觉契约](skills/meeting-wrapped/references/frontend-spec.md)：精确设计变量、字号、组件结构、断点与默认实现。
- [统计与文案呈现](skills/meeting-wrapped/references/statistics-contract.md)：短口径/详细说明分层，图表统计量、样本、分母与构建约束。
- [数据 Schema](skills/meeting-wrapped/references/report-data.schema.json)：结构化内容格式。
- [默认前端](skills/meeting-wrapped/assets/report.template.html)：配套 CSS、JS 与离线字体。
- [报告与交互](skills/meeting-wrapped/references/report-design.md)：视觉、引用浮层、四色人格卡、字母填色、字体排版和验收。

本仓库只包含通用方法，不包含真实用户的录音、逐字稿、个人报告或授权材料。Impeccable 为可选的外部设计工具，未将其源码或运行时打包进本仓库。

## 身份与完整性回归

当前 Moonix speaker 为手动整理。声纹不可用时，仍会审阅明确的 speaker/本人映射、person_id、别名与本人文字；手动整理习惯可作为人格的辅助观察，不能直接将规整程度等同 J。详见 [Speaker 与人格](skills/meeting-wrapped/references/speaker-and-personality.md)。

```bash
python -m unittest discover -s skills/meeting-wrapped/scripts -p 'test_*.py'
python skills/meeting-wrapped/scripts/check_scenarios.py
python skills/meeting-wrapped/scripts/check_frontend.py
```

后两项需已安装 Playwright/Chromium。回归覆盖全部16类型、各可选模块缺失、明确降级、最少数据与手机/桌面；不会把通过结构测试当成人格推断真实有效的证明。Speaker 工具接受归一化输入，实际字段仍由 Agent 按服务 schema 转换，不会自动修改原始记录。

## 本人表达优先与可选问答（1.3）

Agent 需先建立有出处的本人表达库，再逐维分析；无标记时主动尝试有锚点的跨对话归属，不能把风格相似当确定身份。详见 [本人表达与趣味交互](skills/meeting-wrapped/references/personal-voice-and-delight.md)。每个维度必须带个人表达 evidence；更新旧输入时需补充证据。

新增可选会议记忆问答，提供对错反馈、来源说明与重答；demo题全部虚构。其余可选玩法包括原话揭晓、主题漫游和生活彩蛋，不默认全部加入。地方表达仅作为少量有真实话题触发的作者文案，不冒充用户原话。

## 1.4：轻量阅读与兼容交付

移除问答、下次会议和独立发言风格；一张时间图切换月份/七天/四时段，统一开始次数。分享提供会议人格/会议高光、已展示金句和三种皮肤，注明年份与Moonix来源。

```bash
python skills/meeting-wrapped/scripts/build_report.py private-data.json report.html --logo /path/to/exact-moonix-logo.jpg
python skills/meeting-wrapped/scripts/export_reading.py report.html /private/output
```

第二条需Playwright/Chromium，生成无脚本reading.html、reading.pdf和六张PNG分享卡。ChatGPT内置查看器可能不接受HTML或脚本，应优先提供PDF/PNG作为阅读后备，不承诺移动端原生浏览器兼容性等于ChatGPT内置查看器兼容性。Logo须提供可读取的文件路径；只收到图片预览但未挂载源文件时，不得假称已嵌入原Logo。

已内置由用户提供AI直接导出的Moonix SVG/PNG标识；默认构建自动内嵌。AI工程文件与私有元数据未打包。

### 文件体积与手机读取

默认嵌入裁剪字体需要fonttools。缺少时构建明确失败，不再嵌入整套字体造成几十MB HTML；可以安装fonttools或使用`--system-fonts`（纯Python标准库、使用设备字体，字形可能随系统变化）。HTML超过4MiB会被拒绝，应精简引用摘录或调整字体，而非偷偷截断事实。

`export_reading.py ... --quote-index N`可按页面既有金句选项导出PNG，0表示各卡原句。PNG不会保留不可点击的i图标。

## 1.5当前默认

只生成网页。时间节奏新增按节奏型、时段最早/最晚圆标和最长录音展开入口；长录音只是可能忘记结束，不自动删除。分享配置在卡片下方，Logo透明、深底反白。export_reading.py保留为历史可选工具，默认任务不再运行或交付PDF。
