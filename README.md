# opencode-skills

Personal collection of 164 opencode agent skills.

## Quick Start

```bash
# Clone
git clone https://github.com/Hcachild/opencode-skills.git
cd opencode-skills

# Install (symlink to ~/.config/opencode/skills/)
./install.sh

# Or on Windows
.\install.ps1
```

Restart OpenCode — skills load automatically.

## Installation

### macOS / Linux

```bash
./install.sh                # symlink all skills globally
./install.sh --copy          # copy all skills globally
./install.sh --project       # install to .opencode/skills/ (project-local)
./install.sh --list          # list available skills
./install.sh tdd             # install a single skill
```

### Windows (PowerShell)

```powershell
.\install.ps1                # symlink all skills globally
.\install.ps1 -Copy          # copy all skills globally
.\install.ps1 -Project       # install to .opencode\skills\ (project-local)
.\install.ps1 -List          # list available skills
.\install.ps1 -Skill tdd     # install a single skill
```

### Makefile

```bash
make install         # symlink skills to ~/.config/opencode/skills/
make install-copy    # copy skills
make install-project # install to .opencode/skills/
make uninstall       # remove installed skills
make list            # list available skills
make validate        # validate SKILL.md frontmatter
make status          # show installation status
make deps            # install Python dependencies
```

### Python Dependencies

Some skills require Python packages:

```bash
pip install -r requirements.txt
```

### Node.js Dependencies

The `feishu-doc` skill requires Node.js packages. The installer will attempt `npm install` automatically. If that fails:

```bash
cd skills/feishu-doc-1.2.7
npm install --production
```

The `pretty-mermaid` skill also requires Node.js packages (not installed automatically):

```bash
cd skills/pretty-mermaid
npm install
```

## Skills Requiring Configuration

After installation, fill in credentials for these skills:

| Skill | File | What to fill |
|-------|------|-------------|
| `autoglm-*` (6 skills) | `*.py` | `APP_ID` + `APP_KEY` |
| `feishu-doc-1.2.7` | `config.json` | `app_id` + `app_secret` |
| `aminer-open-academic` | `scripts/aminer_client.py` | API key |

## Repository Structure

```
opencode-skills/
├── skills/              # 163 skill directories
├── install.sh           # macOS/Linux installer
├── install.ps1          # Windows installer
├── Makefile             # Build/install/validate commands
├── requirements.txt     # Python dependencies
├── opencode.json        # OpenCode project config
├── AGENTS.md            # Project rules
├── LICENSE              # MIT
├── CONTRIBUTING.md      # Contribution guide
├── CHANGELOG.md         # Version history
├── version.json         # Version metadata
└── README.md            # This file
```

## Skill Index (164 skills)

| # | Skill | Description |
|---|-------|-------------|
| 1 | [1password](skills/1password-1.0.1) | Set up and use 1Password CLI (op). Use when installing the CLI, enabling desktop app integration, si... |
| 2 | [a-stock-analysis](skills/a-stock-analysis-1.0.0) | A股实时行情与分时量能分析。获取沪深股票实时价格、涨跌、成交量，分析分时量能分布（早盘/尾盘放量）、主力动向（抢筹/出货信号）、涨停封单。支持持仓管理和盈亏分析。Use when: (1) 查询A股实... |
| 3 | [self-reflection](skills/agent-self-reflection-1.0.0) | Periodic self-reflection on recent sessions. Analyzes what went well, what went wrong, and writes co... |
| 4 | [agent-swarm](skills/agent-swarm) | Run long-running iterative research/experiment campaigns as a nested-subagent swarm (Agent 集群/蜂群): s... |
| 5 | [aigc-down-skill](skills/aigc-down-skill) | 降低中文学术写作（本/专科毕业论文）AIGC检测率的专项 skill。 基于真实论文改写实验（AIGC率从 >50% 降至 11%）归纳的规律，并参考 Wikipedia「Signs of AI wr... |
| 6 | [aigc-reduce-community](skills/aigc-reduce-community) | 基于网友/毕业季学生实战经验总结的中文论文降AIGC检测率补充 skill。 与 aigc-down-skill（AI写作模式分类驱动）互补，本 skill 侧重实战经验： 知网/维普/万方 AIGC... |
| 7 | [aminer-data-search](skills/aminer-open-academic-1.0.5) | 使用 AMiner 开放平台 API 进行学术数据查询与分析。当用户需要查询学者信息、论文详情、机构数据、期刊内容或专利信息时使用此 skill。 触发场景：提到 AMiner、学术数据查询、查论文/... |
| 8 | [architecture-designer](skills/architecture-designer-0.1.0) | Use when designing new system architecture, reviewing existing designs, or making architectural deci... |
| 9 | [ask-matt](skills/ask-matt) | Ask which skill or flow fits your situation. A router over the skills in this repo. |
| 10 | [audit-security](skills/audit-security) | Runs a deliberately small, hand-curated security sweep across a repo. Finds secrets committed to git... |
| 11 | [autoglm-browser-agent](skills/autoglm-browser-agent) | 智能浏览器自动化代理,可执行任何需要浏览器的任务。 包括但不限于:打开网页、搜索信息(百度/谷歌/必应)、浏览社交媒体(微博/小红书/知乎/抖音/B站)、 点赞/评论/转发/收藏、发帖/发消息、登录网... |
| 12 | [autoglm-deepresearch](skills/autoglm-deepresearch) | 对用户提出的课题进行深度研究和调研，输出结构化的深度报告。当用户需要深入了解某个话题、做行业调研、专题研究、竞品分析等场景时使用此 skill。 与普通搜索不同，deepresearch 会先做少量定... |
| 13 | [autoglm-generate-image](skills/autoglm-generate-image) | 使用 AutoGLM 文生图接口，根据用户输入的文字描述生成图片。当用户需要生成图片、文字转图片、AI绘图等场景时使用此 skill。 Token 通过本地服务 http://127.0.0.1:53... |
| 14 | [autoglm-open-link](skills/autoglm-open-link) | 使用 AutoGLM Open Link 接口打开指定网页并提取页面正文内容。当用户需要读取某个网页详情、提取文章全文、抓取页面正文做摘要或分析时使用此 skill。 Token 通过本地服务 htt... |
| 15 | [autoglm-search-image](skills/autoglm-search-image) | 使用 AutoGLM 搜图接口，根据用户输入的关键词搜索相关图片。当用户需要搜索图片、查找图片素材等场景时使用此 skill。 Token 通过本地服务 http://127.0.0.1:53699/... |
| 16 | [autoglm-websearch](skills/autoglm-websearch) | 使用 AutoGLM Web Search 接口进行网络信息搜索。当用户需要联网搜索、查询最新资讯、检索网页内容或获取实时信息时使用此 skill。 Token 通过本地服务 http://127.0... |
| 17 | [automation-workflows](skills/automation-workflows-0.1.0) | Design and implement automation workflows to save time and scale operations as a solopreneur. Use wh... |
| 18 | [backtest-expert](skills/backtest-expert-0.1.0) | Expert guidance for systematic backtesting of trading strategies. Use when developing, testing, stre... |
| 19 | [baiyun-context](skills/baiyun-context) | Use when 需要导出或排查运小星(BaiYun_Agent)用户的对话记录：找上下文、生成"找到上下文N_完整对话记录.xlsx"、按时间段全量导出对话（含模块/answer_state/联网搜... |
| 20 | [baiyun-release-workflow](skills/baiyun-release-workflow) | Execute and audit BaiYun_Agent release, remote commit, push, and PR workflows, including by_dev remo... |
| 21 | [batch-grill-me](skills/batch-grill-me) | A relentless interview that asks every frontier question at once, round by round. |
| 22 | [blog-writer](skills/blog-writer-0.1.0) | This skill should be used when writing blog posts, articles, or long-form content in the writer's di... |
| 23 | [brainstorming](skills/brainstorming-0.1.0) | You MUST use this before any creative work - creating features, building components, adding function... |
| 24 | [bugfix-workflow](skills/bugfix-workflow) | Bug修复通用工作流。当生产环境发现Bug需要紧急修复时使用，覆盖所有类型：功能异常、输出错误、性能问题、安全漏洞、用户体验问题等。触发关键词：Bug修复、hotfix、生产事故、fix、根因分析、影... |
| 25 | [by56-wiki-embedding-reindex](skills/by56-wiki-embedding-reindex) | 更新 by56_wiki（BaiYun 运小星知识库）PostgreSQL/pgvector 向量库与检索索引。用于 Embedding 模型调整（换模型/换维度/服务端模型变更）后的全量向量重算、B... |
| 26 | [by56-wiki-faq-update](skills/by56-wiki-faq-update) | 更新 by56_wiki 知识库（BaiYun 运小星知识库）中的 FAQ/文档行级数据，如仓库地址、电话、收费标准等业务信息变更。通过 SSH 在 by_dev（测试）或 by_code_base（... |
| 27 | [caveman](skills/caveman) | Terse caveman voice: answer first, fluff gone, every technical fact kept. Use for /caveman, "caveman... |
| 28 | [claude-handoff](skills/claude-handoff) | Hand the current conversation off to a fresh background agent that picks up the work immediately. |
| 29 | [clawdefender](skills/clawdefender-1) | Security scanner and input sanitizer for AI agents. Detects prompt injection, command injection, SSR... |
| 30 | [Code](skills/code-1.0.4) | Coding workflow with planning, implementation, verification, and testing for clean software developm... |
| 31 | [code-review](skills/code-review) | Review the changes since a fixed point (commit, branch, tag, or merge-base) along two axes — Standar... |
| 32 | [code-review-score](skills/code-review-score) | Two-axis code review (Standards + Spec) with numeric scoring and a merge recommendation. Use when th... |
| 33 | [codebase-conventions](skills/codebase-conventions) | Generally-applicable conventions for how code is written and arranged — tooling/package manager, imp... |
| 34 | [codebase-design](skills/codebase-design) | Shared vocabulary for designing deep modules. Use when the user wants to design or improve a module'... |
| 35 | [codex-fix](skills/codex-fix) | Post-edit loop that invokes `/codex:rescue` for a second-model review of the current branch, collect... |
| 36 | [codex-ppt](skills/codex-ppt) | Generate visually unified image-based PPT/PPTX decks from articles, reports, papers, notes, or outli... |
| 37 | [content-strategy](skills/content-strategy-0.1.0) | Build and execute a content marketing strategy for a solopreneur business. Use when planning what co... |
| 38 | [copywriting](skills/copywriting-0.1.0) | Write persuasive copy for landing pages, emails, ads, sales pages, and marketing materials. Use when... |
| 39 | [cursor-chat-viewer](skills/cursor-chat-viewer) | 查看本机 Cursor 的历史对话记录（Agent/Composer 会话）。从 Cursor 的本地 SQLite 数据库（state.vscdb）直接读取，支持按 Agent ID 查看完整对话、... |
| 40 | [debug-pro](skills/debug-pro-1.0.0) | Systematic debugging methodology and language-specific debugging commands. Use when debugging, diagn... |
| 41 | [deep-web-research](skills/deep-web-research) |  |
| 42 | [design-an-interface](skills/design-an-interface) | Generate multiple radically different interface designs for a module using parallel sub-agents. Use ... |
| 43 | [diagnosing-bugs](skills/diagnosing-bugs) | Diagnosis loop for hard bugs and performance regressions. Use when the user says "diagnose"/"debug t... |
| 44 | [doc-coauthoring](skills/doc-coauthoring) | Guide users through a structured workflow for co-authoring documentation. Use when user wants to wri... |
| 45 | [documentation-and-adrs](skills/documentation-and-adrs) | 记录技术决策及其背景、约束、备选方案和取舍，并维护架构决策记录、公共 API 文档、README、变更日志与面向开发代理的项目规则。适用于作出重要架构决策、比较竞争方案、新增或修改公共接口、发布影响用... |
| 46 | [domain-modeling](skills/domain-modeling) | Build and sharpen a project's domain model. Use when the user wants to pin down domain terminology o... |
| 47 | [edit-article](skills/edit-article) | Edit and improve articles by restructuring sections, improving clarity, and tightening prose. Use wh... |
| 48 | [executing-plans](skills/executing-plans-0.1.0) | Use when you have a written implementation plan to execute in a separate session with review checkpo... |
| 49 | [fanqie-image-restore](skills/fanqie-image-restore) | Restore 混淆图/加密图 from 番茄图片混淆/小番茄 (fanqie/tomato) apps, including 空间曲线混淆(Gilbert curve)、块混淆、逐像素/行像素混淆.... |
| 50 | [feishu-chat-history](skills/feishu-chat-history) | Fetch and summarize Feishu group chat history. Use when the user asks to read, review, or summarize ... |
| 51 | [feishu-common](skills/feishu-common) | Shared Feishu (Lark) auth library for feishu-* skills. Provides tenant_access_token caching and auth... |
| 52 | [feishu-cron-reminder](skills/feishu-cron-reminder) | Create cron jobs that reliably deliver reminders to Feishu (飞书) chats. Use when the user asks to set... |
| 53 | [feishu-doc](skills/feishu-doc-1.2.7) | Fetch content from Feishu (Lark) Wiki, Docs, Sheets, and Bitable. Automatically resolves Wiki URLs t... |
| 54 | [feishu-drive](skills/feishu-drive-1.0.0) | 飞书云空间文件管理 Skill。上传/下载/移动/搜索文件、创建文件夹、获取元数据等。当需要管理飞书云空间中的文件和文件夹时使用此 Skill。 |
| 55 | [feishu-perm](skills/feishu-perm) | Feishu permission management for documents and files. Activate when user mentions sharing, permissio... |
| 56 | [feishu-screenshot](skills/feishu-screenshot) | Capture macOS screenshots and send to Feishu. Use when the user asks to take a screenshot and share ... |
| 57 | [feishu-send-file](skills/feishu-send-file) | Send files to a Feishu group or user via REST API. Use when the user explicitly asks to send a file,... |
| 58 | [feishu-wiki-export](skills/feishu-wiki-export) | 递归导出飞书（Lark）知识库/Wiki 为本地 Markdown 完整备份，含图片、附件、表格、Mermaid 图表与层级目录。与 feishu-doc（单篇读写）互补，面向整棵树批量导出。Use ... |
| 59 | [feishu-wiki-module-docs](skills/feishu-wiki-module-docs) | Build and maintain Feishu (Lark) wiki module documents. Use when the user asks to create a module do... |
| 60 | [FFmpeg Video Editor](skills/ffmpeg-video-editor-1.0.0) | Generate FFmpeg commands from natural language video editing requests - cut, trim, convert, compress... |
| 61 | [fight-repo-rot](skills/fight-repo-rot) | Finds what's rotting in a repo and returns a prioritized diagnosis — dead code first, then god files... |
| 62 | [find-skills](skills/find-skills) | Helps users discover and install agent skills when they ask questions like "how do I do X", "find a ... |
| 63 | [foxcode-image-gen](skills/foxcode-image-gen) | Generate high-quality images via the FoxCode gpt-image-2 API. Use when the user asks to generate, cr... |
| 64 | [frontend-design](skills/frontend-design-3-0.1.0) | Create distinctive, production-grade frontend interfaces with high design quality. Use this skill wh... |
| 65 | [git-essentials](skills/git-essentials-1.0.0) | Essential Git commands and workflows for version control, branching, and collaboration. |
| 66 | [git-guardrails-claude-code](skills/git-guardrails-claude-code) | Set up Claude Code hooks to block dangerous git commands (push, reset --hard, clean, branch -D, etc.... |
| 67 | [gitea-pr-merge](skills/gitea-pr-merge) | Merge, close, or otherwise act on Gitea pull requests on by_code_base (120.79.129.209:10093) as a sp... |
| 68 | [github-cn-access](skills/github-cn-access) | Use when GitHub 推送/拉取/克隆在国内网络失败或反复超时（Could not connect、Recv failure、Connection reset、TLS 卡死、要重试很多遍才通... |
| 69 | [grill-me](skills/grill-me) | A relentless interview to sharpen a plan or design. |
| 70 | [grill-with-docs](skills/grill-with-docs) | A relentless interview to sharpen a plan or design, which also creates docs (ADR's and glossary) as ... |
| 71 | [grilling](skills/grilling) | Grill the user relentlessly about a plan, decision, or idea. Use when the user wants to stress-test ... |
| 72 | [handoff](skills/handoff) | Compact the current conversation into a handoff document for another agent to pick up. |
| 73 | [humanizer](skills/humanizer) | Rewrite AI-sounding text so it reads like the writer without changing what it says. Use when editing... |
| 74 | [implement](skills/implement) | Implement a piece of work based on a spec or set of tickets. |
| 75 | [improve-codebase-architecture](skills/improve-codebase-architecture) | Scan a codebase for deepening opportunities, present them as a visual HTML report, then grill throug... |
| 76 | [interview-designer](skills/interview-designer-1.0.0) | Analyze resumes and design interview strategies using evidence-based methodology. Transforms intervi... |
| 77 | [interview-prep-generator](skills/interview-prep-generator) | Use when the user is preparing for a job interview, practicing behavioral questions, or wants STAR s... |
| 78 | [loop-me](skills/loop-me) | Grill me about specs for the workflows I want to build, within this workspace. |
| 79 | [manage-assets](skills/manage-assets) | Finds oversized files, binary bloat, and accidental artifact commits in a repo — large files current... |
| 80 | [manage-secrets-env](skills/manage-secrets-env) | Opinionated defaults and full lifecycle playbook for secrets and environment variables. Decides wher... |
| 81 | [Market Research](skills/market-research-1.0.0) | Size markets, analyze competitors, and validate opportunities with practical frameworks and free dat... |
| 82 | [megacave](skills/megacave) | Caveman in Classical Chinese: 文言文 register, far fewer characters, technical terms verbatim. Invoke o... |
| 83 | [Memory](skills/memory-1.0.2) | Infinite organized memory that complements your agent's built-in memory with unlimited categorized s... |
| 84 | [microsoft-foundry](skills/microsoft-foundry) | Build, deploy, evaluate, optimize, fine-tune, and manage Microsoft Foundry agents, models, and resou... |
| 85 | [migrate-to-shoehorn](skills/migrate-to-shoehorn) | Migrate test files from `as` type assertions to @total-typescript/shoehorn. Use when user mentions s... |
| 86 | [obsidian-ontology-sync](skills/obsidian-ontology-sync-1.0.1) | Bidirectional sync between Obsidian PKM (human-friendly notes) and structured ontology (machine-quer... |
| 87 | [obsidian-vault](skills/obsidian-vault) | Search, create, and manage notes in the Obsidian vault with wikilinks and index notes. Use when user... |
| 88 | [opencode-chat-viewer](skills/opencode-chat-viewer) | 查看本机 OpenCode 自己的历史对话记录。数据源是 OpenCode 本地 SQLite 数据库（~/.local/share/opencode/opencode.db，session/mess... |
| 89 | [opencode-controller](skills/opencode-controller-1.0.0) | Control and operate Opencode via slash commands. Use this skill to manage sessions, select models, s... |
| 90 | [opencode-retry-patch](skills/opencode-retry-patch) | Patch OpenCode CLI (Bun standalone binary) and OpenCode Desktop (Electron app.asar) so transient net... |
| 91 | [parallel-data-processing](skills/parallel-data-processing) | 精细化批量数据处理通用工作流。当需要对大量结构化数据逐条进行精细处理（分类、审核、翻译、改写、信息提取、打标、清洗、校验等）时使用，例如"把这些FAQ逐条分类"、"给这1万条记录逐条打标签"、"逐条翻... |
| 92 | [perf-goal-fill](skills/perf-goal-fill) | Fill ??????????/???and??????in a human, goal-not-result style. Use when filling ?????, ??/??, ????, ... |
| 93 | [ponytail](skills/ponytail) | Forces the laziest solution that actually works, simplest, shortest, most minimal. Channels a senior... |
| 94 | [ponytail-audit](skills/ponytail-audit) | Whole-repo audit for over-engineering. Like ponytail-review, but scans the entire codebase instead o... |
| 95 | [ponytail-debt](skills/ponytail-debt) | Harvest every `ponytail:` comment in the codebase into a debt ledger, so the deliberate shortcuts an... |
| 96 | [ponytail-gain](skills/ponytail-gain) | Show ponytail's measured impact as a compact scoreboard: less code, less cost, more speed, from the ... |
| 97 | [ponytail-help](skills/ponytail-help) | Quick-reference card for all ponytail modes, skills, and commands. One-shot display, not a persisten... |
| 98 | [ponytail-review](skills/ponytail-review) | Code review focused exclusively on over-engineering. Finds what to delete: reinvented standard libra... |
| 99 | [ppt-design-skill](skills/ppt-design-skill) | Design, generate, review, and revise editable PowerPoint presentations through a rigorous brief-to-P... |
| 100 | [pretty-mermaid](skills/pretty-mermaid) | Generate and render Mermaid diagrams for architecture docs, READMEs, PRs, terminals, chats, and CI a... |
| 101 | [project-conventions](skills/project-conventions) | Opinionated defaults for the lower-stakes structural conventions every project has to pick — branch ... |
| 102 | [prototype](skills/prototype) | Build a throwaway prototype to answer a design question. Use when the user wants to sanity-check whe... |
| 103 | [qa](skills/qa) | Interactive QA session where user reports bugs or issues conversationally, and the agent files GitHu... |
| 104 | [refactor-verify](skills/refactor-verify) | Proves a behavior-preserving code change (refactor, rename, split, merge, extract, inline, or delete... |
| 105 | [request-refactor-plan](skills/request-refactor-plan) | Create a detailed refactor plan with tiny commits via user interview, then file it as a GitHub issue... |
| 106 | [research](skills/research) | Investigate a question against high-trust primary sources and capture the findings as a Markdown fil... |
| 107 | [research-paper-writer](skills/research-paper-writer-0.1.0) | Creates formal academic research papers following IEEE/ACM formatting standards with proper structur... |
| 108 | [resolving-merge-conflicts](skills/resolving-merge-conflicts) | Use when you need to resolve an in-progress git merge/rebase conflict. |
| 109 | [resume-builder](skills/resume-builder) | Use when the user wants to create, improve, optimize, review, rewrite, format, or translate a resume... |
| 110 | [resume-tailor](skills/resume-tailor) | Use when the user wants their existing resume tailored or customized for a specific job posting (JD)... |
| 111 | [salary-negotiation-prep](skills/salary-negotiation-prep) | Use when the user has a job offer and wants to negotiate salary, research market compensation, write... |
| 112 | [scaffold-exercises](skills/scaffold-exercises) | Create exercise directory structures with sections, problems, solutions, and explainers that pass li... |
| 113 | [security-auditor](skills/security-auditor-1.0.0) | Use when reviewing code for security vulnerabilities, implementing authentication flows, auditing OW... |
| 114 | [Self-Improving Agent (With Self-Reflection)](skills/self-improving-1.1.3) | Self-reflection + Self-criticism + learning from corrections. Agent evaluates its own work, catches ... |
| 115 | [sentry-create-alert](skills/sentry-create-alert) | Create Sentry alerts using the workflow engine API. Use when asked to create alerts, set up notifica... |
| 116 | [sentry-debug-issue](skills/sentry-debug-issue) | Debug and fix a Sentry issue — find it (by link, ID, or search), pull full context (stack trace, bre... |
| 117 | [sentry-fix-stack-traces](skills/sentry-fix-stack-traces) | Make Sentry stack traces readable — upload source maps for JavaScript/TypeScript, or debug files for... |
| 118 | [sentry-get-started](skills/sentry-get-started) | Guided entry point for using Sentry through your agent. Orients you to your current setup and, for a... |
| 119 | [sentry-instrument](skills/sentry-instrument) | Instrument an application with Sentry — detect the platform, install and initialize the SDK if neede... |
| 120 | [sentry-otel-exporter-setup](skills/sentry-otel-exporter-setup) | Configure the OpenTelemetry Collector with Sentry Exporter for multi-project routing and automatic p... |
| 121 | [sentry-setup-releases](skills/sentry-setup-releases) | Set up Sentry releases and deploy tracking — tag events with a version and environment, create the r... |
| 122 | [sentry-snapshots-cocoa](skills/sentry-snapshots-cocoa) | Full Sentry Snapshots setup for Apple/Cocoa projects. Use when asked to "setup SnapshotPreviews", "s... |
| 123 | [SEO (Site Audit + Content Writer + Competitor Analysis)](skills/seo-1.0.3) | SEO specialist agent with site audits, content writing, keyword research, technical fixes, link buil... |
| 124 | [seo-content-writer](skills/seo-content-writer-2.0.0) | Use when the user asks to "write SEO content", "create a blog post", "write an article", "content wr... |
| 125 | [session-logs](skills/session-logs-1.0.0) | Search and analyze your own session logs (older/parent conversations) using jq. |
| 126 | [setup-ci](skills/setup-ci) | Teaches CI/CD from first principles to a non-developer, then scaffolds a working test + deploy pipel... |
| 127 | [setup-matt-pocock-skills](skills/setup-matt-pocock-skills) | Configure this repo for the engineering skills — set up its issue tracker, triage label vocabulary, ... |
| 128 | [setup-pre-commit](skills/setup-pre-commit) | Set up Husky pre-commit hooks with lint-staged (Prettier), type checking, and tests in the current r... |
| 129 | [setup-ts-deep-modules](skills/setup-ts-deep-modules) | Wire dependency-cruiser into a TypeScript repo so each package is a deep module — implementation hid... |
| 130 | [ship-cycle](skills/ship-cycle) | Issue-driven development orchestrator. Turns improvement intent into a well-specified, bilingual iss... |
| 131 | [skill-creator](skills/skill-creator-0.1.0) | Guide for creating effective skills. This skill should be used when users want to create a new skill... |
| 132 | [skill-doctor](skills/skill-doctor) | 在用 skill 的复利迭代器——任务收尾时把本次真实使用经验复盘成补丁，安全落盘并记入账本，让同一个 skill 在新场景下越用越准（观察→提炼→判定→落盘→记账）。触发词：skill 复盘、迭代 ... |
| 133 | [skill-vetter](skills/skill-vetter-1.0.0) | Security-first skill vetting for AI agents. Use before installing any skill from ClawdHub, GitHub, o... |
| 134 | [social-content](skills/social-content-generator-0.1.0) | When the user wants help creating, scheduling, or optimizing social media content for LinkedIn, Twit... |
| 135 | [Social Media Scheduler](skills/social-media-scheduler-1.0.0) | Plan, draft, and organize social media content across platforms. Create content calendars, write pla... |
| 136 | [supabase-postgres-best-practices](skills/supabase-postgres-best-practices) | Postgres performance optimization and best practices from Supabase. Use this skill when writing, rev... |
| 137 | [tapd-create-guard](skills/tapd-create-guard) | 通过 TAPD 创建、批量创建或复制工作项（Epic史诗 / Feature特性 / Story需求 / Task任务 / 缺陷Bug）前的必填字段强制校验。凡是准备调用 TAPD 创建接口（含 cr... |
| 138 | [tapd-work-recording](skills/tapd-work-recording) | 把工作内容（日报/纪要/对话记录）转成 TAPD 任务卡，并通过 MCP 创建、复核与补工时；含任务 owner 批量改派（账号切换）。 内置本项目 TAPD（百运与中技公共项目需求池等）的容器落位指... |
| 139 | [tdd](skills/tdd) | Test-driven development. Use when the user wants to build features or fix bugs test-first, mentions ... |
| 140 | [teach](skills/teach) | Teach the user a new skill or concept, within this workspace. |
| 141 | [test-runner](skills/test-runner-1.0.0) | Write and run tests across languages and frameworks. Use when writing, running, or fixing tests. |
| 142 | [tmux](skills/tmux-1.0.0) | Remote-control tmux sessions for interactive CLIs by sending keystrokes and scraping pane output. |
| 143 | [to-questionnaire](skills/to-questionnaire) | Turn a decision you can't fully answer into a questionnaire for someone else to fill in. |
| 144 | [to-spec](skills/to-spec) | Turn the current conversation into a spec and publish it to the project issue tracker — no interview... |
| 145 | [to-tickets](skills/to-tickets) | Break a plan, spec, or the current conversation into a set of tracer-bullet tickets, each declaring ... |
| 146 | [triage](skills/triage) | Move issues and external PRs through a state machine of triage roles — categorise, verify, grill if ... |
| 147 | [ubiquitous-language](skills/ubiquitous-language) | Extract a DDD-style ubiquitous language glossary from the current conversation, flagging ambiguities... |
| 148 | [ucpan-download](skills/ucpan-download) | Download files/folders from UC网盘 (ucpan, drive.uc.cn, fast.uc.cn) share links without the official c... |
| 149 | [ui-ux-pro-max](skills/ui-ux-pro-max-0.1.0) | UI/UX design intelligence and implementation guidance for building polished interfaces. Use when the... |
| 150 | [ultracave](skills/ultracave) | Caveman at maximum compression: fragments, one word when one word is enough, each fact once. Invoke ... |
| 151 | [unify-design](skills/unify-design) | Establishes a web project's design system as the single source of truth — colors, spacing, typograph... |
| 152 | [vibesubin](skills/vibesubin) | The vibesubin command and vibe. Runs every code-hygiene specialist in the plugin across a repository... |
| 153 | [video-frames](skills/video-frames-1.0.0) | Extract frames or short clips from videos using ffmpeg. |
| 154 | [wayfinder](skills/wayfinder) | Plan a huge chunk of work — more than one agent session can hold — as a shared map of decision ticke... |
| 155 | [wecom-chat-extractor](skills/wecom-chat-extractor) | Extract and query local chat data on Windows for BOTH WeCom (企业微信/WeChat Work) and personal WeChat 4... |
| 156 | [windows-screenshot](skills/windows-screenshot) | Windows 本机截图统一入口：全屏 / 指定窗口（含被遮挡、最小化、UWP）/ 屏幕区域 / 浏览器页面（整页长图、元素级裁剪、移动端模拟、强制深色、2x 高清、页面内标注定位）/ 后处理（裁剪、... |
| 157 | [wizard](skills/wizard) | Generate an interactive bash wizard that walks a human through a manual procedure — third-party setu... |
| 158 | [write-for-ai](skills/write-for-ai) | Writes documentation, commit messages, and PR descriptions optimized for the NEXT AI session to unde... |
| 159 | [writing-beats](skills/writing-beats) | Writing, exploit — assemble raw material into a journey of beats, grounding each term before a beat ... |
| 160 | [writing-fragments](skills/writing-fragments) | Writing, explore — mine raw fragments, no structure yet. |
| 161 | [writing-great-skills](skills/writing-great-skills) | Reference for writing and editing skills well — the vocabulary and principles that make a skill pred... |
| 162 | [writing-plans](skills/writing-plans-0.1.0) | Use when you have a spec or requirements for a multi-step task, before touching code |
| 163 | [writing-shape](skills/writing-shape) | Writing, exploit — shape raw material into an article, paragraph by paragraph. |
| 164 | [xunlei-pan-download](skills/xunlei-pan-download) | Download 迅雷网盘 (pan.xunlei.com/s/...) share links with terminal QR login, server-side transfer, recursive multi-threaded download, resume, archive fallback and cleanup; no Xunlei desktop client. |

