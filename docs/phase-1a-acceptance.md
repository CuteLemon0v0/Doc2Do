# Doc2Do Phase 1A 验收报告

Markdown 主流程已在 Windows 上通过浏览器验收。前端、后端和 SQLite 均实际运行，模型由本机 HTTP 模拟服务提供。刷新浏览器和重启后端后，工作流与勾选状态仍可恢复。真实模型生成质量、PostgreSQL 实际迁移和 Docker 容器运行仍待验收。

## 功能完成情况

| 功能模块 | 修改前 | 本轮修改 | 最终状态 | 验证 |
| --- | --- | --- | --- | --- |
| Markdown 导入 | 已有 UTF-8 解析、标题路径和行范围 | 使用回归样本检查标题层级、有序列表、无序列表、嵌套列表、Checklist、代码、表格和混合语言 | 已实现。嵌套列表保留在父项块中，可按块定位原文 | 自动化和浏览器 PASS |
| 顺序与依赖 | 已有模型抽取、依赖排序与部分异常校验 | 补齐工作流图循环校验、空抽取处理及异常回归 | 结构层已验证。实际语义识别待真实模型验证 | 模拟与确定性测试 PASS |
| 条件分支 | 可生成条件节点，出口结果和互斥合流无法表达 | 复用边的条件字段，校验出口及互斥路径合流 | 可显示分支，支持任一路径汇合。选择路径由用户完成 | 映射和浏览器 PASS |
| 原文证据 | 生成时校验选定块与摘录 | 读取时复核文档指纹和摘录，编辑后保留旧摘录并要求复审 | 可核对引用位置。语义是否支持步骤由人工判断 | 自动化和浏览器 PASS |
| 人工审阅与清单 | 已有编辑、确认和勾选 | 显示条件和前置依赖，验证既有版本的进度独立性 | 已实现手动清单。分支选择和前置约束由人执行 | 自动化和浏览器 PASS |
| Provider | 已接入 OpenAI 兼容 JSON 输出 | 分类处理超时、认证、限流、HTTP 和异常输出。连接建立可有限重试 | 模拟响应验证通过。真实接入待配置 | 模拟 PASS，真实模型 BLOCKED |
| 持久化与部署 | 已有 SQLite / PostgreSQL 模型和 Compose | 实际执行 SQLite 迁移和重启恢复，静态检查 Compose 及 PostgreSQL SQL | SQLite 已验证，PostgreSQL 与容器待运行 | SQLite PASS，容器及 PostgreSQL BLOCKED |

P0 的顺序、依赖、条件、证据和缺失信息均有数据结构与校验路径。重复步骤的语义合并、并行调度和异常路径执行尚无专项能力。条件边可表达来源明确的失败路径。缺失信息保留为待确认，生成质量需用真实模型评估。

## 问题修复

| 问题 | 根本原因 | 修复 | 验证 |
| --- | --- | --- | --- |
| 互斥分支在清单中看似都要执行 | 抽取只返回前置 ID，清单只显示任务标题 | 抽取条件出口，校验互斥合流，在图和清单显示适用路径 | PASS |
| 空抽取报结构化错误 | 旧结构把零步骤直接视为非法输出 | 返回无可执行内容提示，避免生成空草稿 | PASS |
| 编辑后沿用旧引用状态 | 保存文本时未重新标记人工复审 | 保留原始出处并要求复审。源文档改变或缺失时降级引用状态 | PASS |
| 用户难以从模型失败中恢复 | 响应错误过于笼统，连接失败无重试 | 区分错误类别，只自动重试连接建立。已发送请求由用户重新预览授权 | PASS，使用模拟错误响应 |
| 前端进程启动时遇到 `spawn EPERM` | 沙箱阻止本机 esbuild 启动子进程 | 在获批环境运行同一套测试与构建 | PASS |

## AI 评估

已建立五份无敏感信息的测试样本。覆盖基础安装、多步骤部署、条件分支、多前置依赖、信息缺失。独立预期文件记录每个关键动作、应出现的顺序和依赖、预期原文行、应标记的不确定信息及禁止补充项。脚本核对可验证的图和摘录信息，语义指标由人工对照预期。 [评测样本与方法](../backend/tests/fixtures/markdown_eval/README.md) · [独立预期](../backend/tests/fixtures/markdown_eval/expected.json)

| 样本 | 重点预期 | 真实模型结果 |
| --- | --- | --- |
| `simple_install.md` | 获取安装包、安装、检查版本。格式示例命令仅为背景 | BLOCKED |
| `project_deployment.md` | 复制配置、设置端口、启动、验证 HTTP 200 | BLOCKED |
| `conditional_workflow.md` | 区分 Docker 已安装和未安装两条路径，任一适用路径完成后进入共同检查 | BLOCKED |
| `dependency_workflow.md` | 批次核对、模板准备都完成后才生成报告 | BLOCKED |
| `incomplete_document.md` | 保留可执行动作，标出未知超时值和状态检查方式 | BLOCKED |

真实生成请求为 **0/5**。当前环境缺少可用的 `LLM_BASE_URL` 与 `LLM_MODEL` 配置，需要认证的服务还需要 `LLM_API_KEY`。结构化输出成功率、关键步骤召回率、引用准确率、步骤顺序正确率、无依据步骤占比和分支识别率均无真实模型得分。本地模拟条件样本验证了分支显示、人工复审和持久化行为。

## 工程验证

| 检查项目 | 结果 | 说明 |
| --- | --- | --- |
| Ruff | PASS | 后端应用、迁移、脚本和测试目录 |
| Backend Tests | PASS | 27 个测试，含解析、条件映射、引用、失败恢复、版本与迁移 |
| ESLint | PASS | 前端检查通过 |
| TypeScript | PASS | `tsc -b` |
| Vitest | PASS | 4 个测试 |
| Production Build | PASS | Vite 生产构建 |
| Local browser / API | PASS | 在 Edge 打开实际前端，经 Vite 代理调用 FastAPI |
| SQLite | PASS | 在临时文件库实际执行 `alembic upgrade head` 和 `alembic check`，验证重启后的数据 |
| Real LLM | BLOCKED | 缺模型配置 |
| PostgreSQL | BLOCKED | 静态迁移 SQL 已生成，现场未连接 PostgreSQL |
| Docker Compose 静态配置 | PASS | `docker compose --env-file .env.example config --no-env-resolution --quiet` |
| Docker Compose 容器运行 | BLOCKED | 本机 Docker 引擎不可用 |
| End-to-End（本地模拟模型） | PASS | 上传、连接测试、预览授权、生成、原文定位、编辑、复审、清单、刷新和服务重启 |
| End-to-End（真实模型 + PostgreSQL） | BLOCKED | 依赖真实模型配置和运行中的 PostgreSQL |

## Windows 本地启动

在 PowerShell 中从项目根目录进入后端。已有虚拟环境可直接使用。如果需要新建，先在后端运行 `python -m venv .venv` 和 `.\.venv\Scripts\python.exe -m pip install -e ".[dev]"`。

```powershell
cd backend
$env:DATABASE_URL = 'sqlite+aiosqlite:///./.venv/doc2do.db'
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

另开 PowerShell，从项目根目录启动前端。首次运行时在前端目录执行 `pnpm install --frozen-lockfile`。

```powershell
cd frontend
pnpm dev --host 127.0.0.1
```

配置真实模型时，在项目根目录的本地 `.env` 中设置 `LLM_BASE_URL`、`LLM_MODEL`，以及服务商要求的 `LLM_API_KEY`，然后重启后端。在界面上传条件分支示例，测试连接并检查发送预览，或从后端目录运行 `.\.venv\Scripts\python.exe -m scripts.evaluate_markdown` 批量验证五份样本。 [Doc2Do](http://127.0.0.1:5173) · [API 文档](http://127.0.0.1:8000/docs) · [条件分支示例](../backend/tests/fixtures/markdown_eval/conditional_workflow.md)

Docker 引擎可用时，从项目根目录准备 `.env` 后运行 `docker compose up --build`。Compose 会启动 PostgreSQL 并执行 Alembic。SQLite 启动只需要上面的本地迁移命令。 [项目启动说明](../README.md)

## Phase 1B 建议

可以开始梳理产品体验方案。建议把五份真实样本的评测及 PostgreSQL 上的迁移、保存、服务重启恢复作为 Phase 1A 关闭条件。通过后，再据实际模型表现确定 Phase 1B 的体验优化优先级。
