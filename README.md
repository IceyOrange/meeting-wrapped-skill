# Meeting Wrapped Skill

从单一用户的 Moonix 记录出发，制作有依据、可分享的个人会议回顾。覆盖工作主旋律、阶段里程碑、时间节奏、发言洞察、MeetingBTI 与小彩蛋，默认交付离线可打开的单文件 HTML。

## 安装

将 `skills/meeting-wrapped` 整个目录复制到支持 `SKILL.md` 的客户端技能目录，例如 Codex 项目中的 `.agents/skills/meeting-wrapped/`。保留 `references/` 相对路径。

## 使用

> 使用 meeting-wrapped，结合我在 Moonix 的所有可访问记录，制作自启动以来的个人会议回顾。

需要已授权的 Moonix 只读连接器，或用户提供的记录导出。这个仓库本身不提供 MCP 服务，也不会自动配置 OAuth。工具缺失时先说明访问限制；数据缺失时降级，不补造数字。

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
- [报告与交互](skills/meeting-wrapped/references/report-design.md)：视觉、引用浮层、四色人格卡、字母填色、字体排版和验收。

本仓库只包含通用方法，不包含真实用户的录音、逐字稿、个人报告或授权材料。Impeccable 为可选的外部设计工具，未将其源码或运行时打包进本仓库。
