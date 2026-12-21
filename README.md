# Meeting Wrapped Skill · 1.7.0

从单一用户的 Moonix 记录制作以本人表达为主的会议回顾。默认复用随包前端，输出离线网页、分享卡 PNG、逐章截图和 ZIP；不预设任何 MBTI，也不把团队背景当作个人表达。

## 安装与使用

完整复制 `skills/meeting-wrapped/` 到支持 Agent Skills 的客户端，例如项目中的 `.agents/skills/meeting-wrapped/`。保留 assets、references、scripts、examples，不能只复制 SKILL.md。随包字体约22MB，构建会裁剪，报告通常远小于字体源文件。

> 使用 meeting-wrapped，结合我在 Moonix 的全部可访问记录，制作自启动以来的个人会议回顾。使用随包前端和构建脚本。

需要已授权的 Moonix 只读工具或用户提供的导出。仓库不提供 MCP 服务、不自动配置认证。连接不可用、数据缺失时如实说明，不声称已经读过数据。

## 默认流程

Agent 先按 [SKILL.md](skills/meeting-wrapped/SKILL.md) 获取与核实数据，按 [数据 Schema](skills/meeting-wrapped/references/report-data.schema.json) 准备私有输入，复用随包 HTML/CSS/JS，不从风格描述另写页面。

```bash
python -m pip install fonttools playwright
python -m playwright install chromium
python skills/meeting-wrapped/scripts/build_report.py skills/meeting-wrapped/examples/demo.json /tmp/moonix-demo.html
python skills/meeting-wrapped/scripts/verify_delivery.py skills/meeting-wrapped/examples/demo.json /tmp/moonix-demo.html
# 真实报告：把 demo.json 换成私有工作区的 report-data.json。
```

构建会同时生成 `moonix-demo.html`、`moonix-demo-images/` 和 `moonix-demo-bundle.zip`。图片目录含独立分享卡、开场及 01–06 六张完整章节截图。截图保留初始选项，展开和切换请用网页。ZIP 包含网页及这八张 PNG，验收脚本检查各文件是否齐全、一致。请为不同用户选择独立的私有输出目录。

Python 3.9+；默认内嵌裁剪字体需要 fonttools。没有该包时可用 `--system-fonts`，使用设备字体且不联网。禁止静默内嵌整套字体，HTML 超4MiB会报错。不要通过删事实或截字绕过限制。

默认内嵌由用户提供AI矢量文件导出的 Moonix SVG。`--logo /path/to/exact-logo.svg` 可覆盖。Logo透明，深色分享卡仅作样式反白，不拉伸、不重画。字体附OFL，品牌标识权利归原权利人。

## 核心数据

录音时长与条数、个人待办与标记完成、话题种类与每小时话题数分三组展示。电脑横排，手机每组一行。工作与生活共 12 类、36 个子话题。详见[固定话题分类和计算方法](skills/meeting-wrapped/references/topics.md)。

## 当前阅读与交互

开场后固定六章。01 我的会议人格 → 02 我的节奏 → 03 我的主旋律 → 04 我的碎碎念 → 05 分享给我的好朋友 → 06 To be continued。章节标题和正文共用连续底色。核心数据与时间图表同属 02，主题进展归入 03。

- 已删除特别时刻独立章节、独立发言风格、独立问答章节和下次会议。
- 时间为一张图，切换月/星期七天/四个时段，节奏型并入时段；最早最晚标注、范围说明和最长录音都在此处。
- 最长录音入口：“你还记得你录制最长的一次是哪一次吗？”。长于四五小时仅提示核对，不断言遗忘，不剔除。
- 只分享会议人格，包含年份和“数据来源于 Moonix”；只从分享区之前的已展示文案选句。
- 保留原版草木绿、纸白、暮紫；配色、换句与分享图标位于标题区，PNG导出同步构图与选句。
- 短 caption 与隐藏 note 分字段；正文避免术语与解释墙，重要分母可见，细则和多个来源合并到同一个 i。

每次同时交付网页和图片，不默认制作 PDF。ChatGPT内置查看器不一定接受HTML或执行脚本，不能以浏览器测试通过冒充客户端真机兼容性。

同一位手动标记的搭档与本人均能可靠识别并发言，至少两场会议、跨两个日期时，03 末尾可显示一张「和你一起的人」小卡。按接话次数排行，有人缺少完整数据时统一按同场场次比较。单日有交流的其他标注搭档也列在榜下，默认展开。横条显示相对频率，悬停、聚焦或点按查看互动故事。互动示例包含四人，基础示例保持六章原样。详见 SKILL.md 的筛选规则。

## 配乐

随包的 assets/canon.mp3 是帕赫贝尔《D 大调卡农》的自编钢琴节选，约 80 秒，以 FluidSynth 和 TimGM6mb 钢琴音色渲染。原曲已进入公有领域。网页内嵌单声道 MP3，约增加 525 KiB，无外部请求。页首音符可暂停和继续。浏览器可能要求首次点按后才能出声。运行 `python skills/meeting-wrapped/scripts/check_music.py /tmp/moonix-demo.html` 检查播放。

## 找回容易漏掉的原话

按[原文与记忆复查](skills/meeting-wrapped/references/context-review.md)逐条检查记录详情中的 memories，用来源片段回看上下文，并复查没有记忆标记的记录。01 [精选最多 6 条本人表达](skills/meeting-wrapped/references/voice-editing.md)，去掉口头重复时保留可查原文。用字母填色和图例表示判断把握，不显示百分比。05 从全部本人表达中精选最多 12 条适合分享的短句。03 可出 0–5 道回忆题。检索索引仅用于私有工作区。

## 身份与人格

当前 speaker 为手动整理，优先用明确映射、姓名和 person_id；不可靠声纹false不是本人沉默。无标记时先找身份锚点，再尝试跨对话文本归属，不能仅凭相同话题或口头禅认人。

每维必须有个人表达 evidence；团队背景、整理规整程度不能单独定型。必须算出 EI、SN、TF、JP 各自的 score.fillPercent 才能生成报告。分享与正文类型一致，不允许在页面改字母。

## 规范与参考

- [前端视觉契约](skills/meeting-wrapped/references/frontend-spec.md)：变量、字体、布局、断点与固定分享模板。
- [固定分享模板](skills/meeting-wrapped/references/share-templates.md)：三套原版直接填数据，换句与配色同步导出，不使用生图背景。
- [统计与文案呈现](skills/meeting-wrapped/references/statistics-contract.md)：短说明、分母、时间归类与数据校验。
- [数据口径](skills/meeting-wrapped/references/data-methods.md)：计算、归属与结果边界。
- [Speaker 与人格](skills/meeting-wrapped/references/speaker-and-personality.md)、[本人表达与趣味](skills/meeting-wrapped/references/personal-voice-and-delight.md)。
- [手机参考图](skills/meeting-wrapped/examples/reference-mobile.png)、[桌面参考图](skills/meeting-wrapped/examples/reference-desktop.png)、[虚构演示数据](skills/meeting-wrapped/examples/demo.json)。

示例与参考图全部为虚构数据，不能复制其中的类型、数字或原话进入真实报告。Impeccable可用于保留既定视觉的审查、润色；未打包其源码或运行时。

## 检查

```bash
python -m unittest discover -s skills/meeting-wrapped/scripts -p 'test_*.py'
python skills/meeting-wrapped/scripts/check_resilience.py
python skills/meeting-wrapped/scripts/check_scenarios.py
python skills/meeting-wrapped/scripts/check_frontend.py
# 明确更新默认视觉后：
python skills/meeting-wrapped/scripts/check_frontend.py --update-reference
```

浏览器检查需 Playwright 与 Chromium。覆盖全部16类型、缺维拦截、最少数据、可选章节缺失、节奏类型、时长边界、触屏、三种配色、换句与PNG导出。见 [测试范围](skills/meeting-wrapped/references/test-coverage.md)。结构测试不证明人格结论准确，Chromium模拟也不等于真机Safari测试。

真实录音、逐字稿、个人报告、截图与授权材料不得进入公开仓库。

每次点击配色随机切换月相，盈亏过渡 620ms，减少动态效果时直接切换。换句保留月相，导出同步。月相仅作装饰。

允许展示 HTML 但禁用脚本的查看器可读到内嵌摘要。完整交互需支持 JavaScript。分享卡各自保留当前选句，切换配色共用月相。下载按钮在悬停、聚焦或触按时在本地准备一份文件，点击时再次核对内容。参考 [Predict behavior](https://rauchg.com/2014/7-principles-of-rich-web-applications#predict-behavior)。

### MeetingBTI 场景复核

新报告先按[本人证据与场景复核](skills/meeting-wrapped/references/speaker-and-personality.md)给每条个人表达标注 choice。构建器对照本人归属、会议场景和日期复核四维，自动调整填色。旧数据需补齐 choice。再从[16 型的 32 套文案](skills/meeting-wrapped/references/persona-copy.md)中选写贴合本人经历的一套。两种以上场景可用时可展开「换个场景看你」。这是会议行为解读，尚未通过独立人格测评验证。

[互动样例](skills/meeting-wrapped/examples/interactive.json) 展示本人原话、不同场景、话题变化和回忆小题。使用构建示例时将 demo.json 换为 interactive.json。运行 scripts/check_interactive.py 检查交互。某维打平时可做[主辅功能联合复核](skills/meeting-wrapped/references/jung.md)，不随机填字母。

### 直接展示会议人格

01 根据个人表达直接展示结果，不提供补答或手动改型。按月视图根据首尾自然月跨度切换，满三个自然月使用热力图。03 的回忆题需要带日期的来源和能核对答案的 eventExcerpt。运行 `python skills/meeting-wrapped/scripts/check_completion.py` 检查人格与月视图边界。
