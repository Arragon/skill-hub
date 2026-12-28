# Skill Hub 评估与修改记录

2026-12-28 核对 [原始基线 b03393f](https://github.com/Arragon/skill-hub/tree/b03393f8c9db1f8c159c5dfb6502ed6160c26433) 的 107 条登记。16 个本地包已修订，89 个外部引用中更新 4 个固定版本，另有 2 个仅供参考。所有调用 ID 保留。本记录说明当时的评估与检查，当前用法以 [ENTRY](../ENTRY.md) 和 [登记表](../catalog.json) 为准。

## 哪些可以省去

- 通用判断不需要常驻。`guide-me`、`verify`、`think-twice`、`razor`、`experiment` 和 `premortem` 各有不同的检查对象，适合单独点名。普通任务不需要串行跑六遍。保留有用的追问条件、证据要求与停止条件。
- 手动库无需 `superpowers:using-superpowers` 的会话启动机制。保留入口供明确查阅。`superpowers:verification-before-completion` 与日常验收有重叠，只有需要按该流程复核时才有额外价值。`intent` 的路由也不必与 UI 套件同时使用。
- `notion:notion-database-designer` 和 `notion:notion-weekly-project-digest` 在[本次核对的公开目录](https://github.com/openai/plugins/tree/e9ae26d8afef9899c8e7cf6b3d50b1755d337cf3/plugins/notion/skills)仍无同名入口。它们只提供来源线索，不能执行。已安装的同名副本不能替代。
- [unify-design v1.0.1](../public/unify-design/v1.0.1/README.md) 是独立分享的版本化样例，未登记。保留原链接与内容。

没有可证明各客户端真实使用频率的调用日志。保留固定引用只产生按需读取和维护成本。不能仅凭用途接近或上游换名就断定旧 ID 已无人调用。

## 自维护技能逐项判断

末列是用于复核技能行为的假设输入与预期，不能当成模型实测或真实业务记录。

| 入口 | 处理 | 原因和改动 | 代表性校验条件 |
| --- | --- | --- | --- |
| [guide-me](../skills/guide-me/SKILL.md) | 保留为短流程 | 原流程容易把方案当成待推翻的假设。先确认用户是否已指定做法，只追问会改变方向的问题。 | 两种解释都应先取同一份日志时，直接指出取证位置。 |
| [verify](../skills/verify/SKILL.md) | 保留为短流程 | 重复了一般性检索原则。集中核对版本、时间、反例和同源转载。 | 公告支持但账号没有开通时，分开报告两种状态。 |
| [think-twice](../skills/think-twice/SKILL.md) | 保留为短流程 | 取消反对意见数量目标，要求使用同一标准比较替代解释。 | 证据没有变化时允许维持判断，不能自称完成独立盲审。 |
| [razor](../skills/razor/SKILL.md) | 重写 | 旧版允许按意图自动触发。删掉冲突规则，保留五种处置，补查动态调用、持久数据和移除成本。 | 仅因没有直接引用，不能建议删除仍由配置加载的适配器。 |
| [experiment](../skills/experiment/SKILL.md) | 保留为短流程 | 区分试验设计与实际执行，先定判据，再处理波动、无效基线和清理。 | 基线本身失败时，不得宣称候选已被证伪。 |
| [premortem](../skills/premortem/SKILL.md) | 保留为短流程 | 减少泛化风险清单，追到干预时机和恢复边界。 | 没有提前信号的迁移，须明确最后可安全撤回的节点。 |
| [intel-rank](../skills/intel-rank/SKILL.md) | 重写 | 原文 1,008 行，固定输出九段。保留分档特色，硬约束、待核、同口径与反例优先。 | 额度单位不同且缺少共同实测时，不推算“能做多少任务”。 |
| [best-price](../skills/best-price/SKILL.md) | 修订 | 旧说明从当前目录寻找脚本并可能直接启动服务。改为核实来源、授权和实际接口，明确去重与到手价。 | 同件跨关键词只计一次，定金不入样，缺页不等于无货。 |
| [product-review](../skills/product-review/SKILL.md) | 修订 | 取消固定人设和凑数量的风险分析，区分内部效率与商业化证据。 | 内部工具优先核对操作成本和使用质量，不强加付费验证。 |
| [tech-review](../skills/tech-review/SKILL.md) | 修订 | 从罗列检查维度改成跟踪关键路径、失败条件和可复现证据。 | 局部操作变快，缺少全链路数据时，不推断整体性能达标。 |
| [arch-roadmap](../skills/arch-roadmap/SKILL.md) | 保留独立入口 | 压缩反复强调的交付格式，保留默认两份文件和双向映射。 | 仅获准修改一份时，指出另一份应同步之处，不擅改。 |
| [architecture-plan-synthesis](../skills/architecture-plan-synthesis/SKILL.md) | 保留独立入口 | 以存量项目差距和依赖为主，默认单文档，复用已有审计证据。 | 任务依赖有环时指出具体边，解除前不输出虚假顺序。 |
| [project-plan-audit](../skills/project-plan-audit/SKILL.md) | 修订 | 解除对 Linear 的默认假设，区分交付、验证、发布与实际审计范围。 | 分页不全或父子票重叠时不报全项目完成率。 |
| [drive-project-handoff](../skills/drive-project-handoff/SKILL.md) | 按场景保留 | 去掉固定时长检查和无关追问，保留冲突、幂等与权限边界。 | 只读恢复也核对已绑定的任务和新阻塞，写入超时先读回。 |
| [swarm-it](../skills/swarm-it/SKILL.md) | 修复 | 保留名单确认、原单、功能报告和 UI 亲验。按任务写启动状态，拦截过时的成功行，允许已验证的终态通知。 | 第二个进程启动中断时首个 PID 可恢复，后续失败不能靠早先报告通过。 |
| [ui-ux-design-suite](../skills/ui-ux-design-suite/SKILL.md) | 重写 | 移除环境自动选技、重复审批和旧安装指令，修复二级路径，按需读取 23 份资料。 | 多选经筛选仍能核对，异步更新不能移动目标，已确定的样板无需重复确认。 |

16 个入口文件的 UTF-8 总大小从 138,660 字节降至 44,592 字节（减少 67.8%）。只统计 `skills/*/SKILL.md`，不包含参考文件、登记表和运行时上下文。不同语言和模型的 token 数不同，不能把字节差换算成实际费用或任务成功率。设计时参考 [Agent Skills 编写建议](https://agentskills.io/skill-creation/best-practices)和[行为评估方法](https://agentskills.io/skill-creation/evaluating-skills)。

## 外部引用

逐项取回原登记 SHA 的完整入口，核对 frontmatter 名称、Git blob 与登记的 SHA-256。原 89 项均匹配。比较对象是各上游在本次检查时的默认分支提交。表中链接指向各自的原版与核对版差异。统计是**更新前**的入口文件比较，附属文件变化不计入入口变动。

| 上游 | 已核对 | 相同 | 同路径变化 | 原路径缺失 | 处理依据 |
| --- | ---: | ---: | ---: | ---: | --- |
| [aliyun/alibabacloud-aiops-skills](https://github.com/aliyun/alibabacloud-aiops-skills/compare/923d31bf5cbd77e58a846570c2445687b70a2bf3...a3f93d14ae3972c1271efb0d6bf9b49af9b1027a) | 1 | 1 | 0 | 0 | 保留。CLI 和云账号权限决定能否执行。 |
| [emilkowalski/skills](https://github.com/emilkowalski/skills/compare/2d228630ba1446365f614a108cb8252f1feda202...3ee2f065beba5b627beba0217d79d17b9c2a8423) | 7 | 0 | 4 | 3 | 保留原有动效分工。新版 `improve-animations` 已加入修复职责，不能直接替代只读审查。 |
| [ghaida/intent](https://github.com/ghaida/intent/compare/3fc38dff381ce0e4dec8f52c97c3e37abd95e10e...1c892613256656df4afe90c220774562ebc7b8d8) | 15 | 0 | 15 | 0 | 保留固定版。新增路由与产物可能引入未登记步骤，先按流程做兼容测试。 |
| [Leonxlnx/taste-skill](https://github.com/Leonxlnx/taste-skill/compare/51c272e2196a34fba489fc27079cf2c839c46e71...033b4aa63209158a6a8dd90c8a20bc2e782efbca) | 3 | 0 | 1 | 2 | 保留旧入口。新结构拆入 subskills，不能把目录迁移当成同名替换。 |
| [anthropics/skills](https://github.com/anthropics/skills/compare/dbd4588f9e1033efb41dad4bef2f7947c8993d44...719bc4d770751e89b8937629f83a2f87bcdef070) | 1 | 1 | 0 | 0 | 保留 `frontend-design`。只有用户指定时才参与界面设计。 |
| [openai/plugins](https://github.com/openai/plugins/compare/0722921d5542fc593105c27bd52630babd8b8c2a...e9ae26d8afef9899c8e7cf6b3d50b1755d337cf3) | 8 | 8 | 0 | 0 | 保留 Drive 5 项和 Notion 3 项。另 2 项仍仅供参考，不计入本表。 |
| [pbakaus/impeccable](https://github.com/pbakaus/impeccable/compare/2f98774f86bc05563876643db37e6c37c322850f...5b8a57f563a217cdae9328ffe7adaae972be7b5c) | 1 | 0 | 1 | 0 | 保留。入口依赖包内脚本和执行环境，需要另测工具适配。 |
| [supabase-community/supabase-plugin](https://github.com/supabase-community/supabase-plugin/compare/2c6d02d4565babe784103ee4d446a93ae9b24151...016bf5b36670f7ad189ca90223513bd10406392d) | 2 | 2 | 0 | 0 | 保留平台操作与 PostgreSQL 专项，两者授权要求不同。 |
| [obra/superpowers](https://github.com/obra/superpowers/compare/bb92a77741419a4ab5f06e711a283343f1ada0c3...522986dabe61efd8bee711a6ffe30df679cf6195) | 15 | 5 | 10 | 0 | 更新工作树技能。其余按需选用，禁止由上游规则全局自动启用。 |
| [nextlevelbuilder/ui-ux-pro-max-skill](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill/compare/7246805992a42b7bba37d4cac83b01416f0c6c44...336a501bafa5d34c3d91f39b45d35636d410252b) | 1 | 0 | 1 | 0 | 保留。新版新增设计变量导出路径，升级需实测脚本和数据文件。 |
| [vercel-labs/agent-skills](https://github.com/vercel-labs/agent-skills/compare/063bee94c3f4df8453406c830b0a7df0f2860278...18e8440f8e9eebe072fe1617bf19af957e942a97) | 2 | 0 | 2 | 0 | 两项都更新。解决浮动规则依赖和指南文件命名问题。 |
| [vercel/vercel-plugin](https://github.com/vercel/vercel-plugin/compare/b97d74d07702e9fe4bd7ac5ef308bc9f65abc826...9c81e16e4b939cef98382e4aaedda17178383dee) | 33 | 1 | 32 | 0 | 更新知识快照。SDK、函数、沙箱等与目标项目版本绑定，不能统一替换。 |
| 合计 | 89 | 18 | 66 | 5 | 变动不等于失效。 |

**5 个旧路径**分别是 `animate`、`find-animation-opportunities`、`review-animations`、`high-end-visual-design` 和 `redesign-existing-projects`。它们在原登记提交上仍可读。不能把另一个上游名称自动当作等价替换。

### 4 个有明确收益的更新

| 入口 | 变化和边界 |
| --- | --- |
| [web-design-guidelines](https://github.com/vercel-labs/agent-skills/blob/18e8440f8e9eebe072fe1617bf19af957e942a97/skills/web-design-guidelines/SKILL.md) | 上游 1.1.0 将原来跟随 main 的规则纳入包内。核对了 `references/command.md`、声明的 SHA-256 与原始规则文件。 |
| [vercel-react-best-practices](https://github.com/vercel-labs/agent-skills/blob/18e8440f8e9eebe072fe1617bf19af957e942a97/skills/react-best-practices/SKILL.md) | 完整指南从 AGENTS.md 改为 REFERENCE.md。比对过规则树，避免把扩展阅读当成项目指令。与 `vercel:react-best-practices` 的组件评审保持区分。 |
| [superpowers:using-git-worktrees](https://github.com/obra/superpowers/blob/522986dabe61efd8bee711a6ffe30df679cf6195/skills/using-git-worktrees/SKILL.md) | 新增创建工作树后的起点提交校验。上游的自动安装、提交、隔离失败后原地改动仍须满足任务约束。 |
| [vercel:knowledge-update](https://github.com/vercel/vercel-plugin/blob/9c81e16e4b939cef98382e4aaedda17178383dee/skills/knowledge-update/SKILL.md) | 快照由 10 月 1 日更新到 12 月 24 日。仅用于明确调用，涉及具体产品与版本时仍须查实际文档，不自动注入、安装或开通服务。 |

上述更新逐项核对名称、入口散列、相关依赖和上游许可说明。仅引用，未引入第三方实现。其余 62 个同路径变动保留原固定版本。升级优先级取决于实际使用的框架版本、工具能力和流程兼容性。尤其留意 `vercel:ai-sdk`、`vercel:vercel-sandbox` 和 `vercel:vercel-functions` 的版本相关指引。

## 检查边界

- 结构和回归检查覆盖登记表、读取路径、README 生成区、UI 资料索引与清单、派单启动中断、重复派单防护和报告终态。可在仓库根目录按 [README](../README.md#发布与验收) 运行。
- 采价流程对照服务仓库的查询脚本与 API 实现，未访问真实交易账号。派单用本地模拟进程验证，不使用真实订阅。未写入 Drive、Linear、Notion 或云端业务系统。
- 核对外部引用不等于在目标客户端执行全部工作流。未逐项执行第三方脚本，也未进行跨模型对照试验。
