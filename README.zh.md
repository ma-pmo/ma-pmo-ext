<p align="center">
  <img src="docs/assets/logo.png" alt="MA-PMO 标志：七个微笑的智能体手拉手围着一个对勾" width="160">
</p>

<h1 align="center">MA-PMO — Multi-Agent Project Management Office</h1>

<p align="center"><i>七个小小的 AI 智能体帮您运转 PMO，重大决策一定先问人。</i></p>

<p align="center"><a href="https://huggingface.co/spaces/ma-pmo/demo"><b>▶ 在线演示</b></a> · 只读，无需安装</p>

<p align="center"><a href="README.md">English</a> | <a href="README.ko.md">한국어</a> | <b>简体中文</b> | <a href="README.ja.md">日本語</a></p>

[![CI](https://github.com/ma-pmo/ma-pmo-ext/actions/workflows/ci.yml/badge.svg)](https://github.com/ma-pmo/ma-pmo-ext/actions/workflows/ci.yml)
[![PyPI](https://img.shields.io/pypi/v/ma-pmo.svg)](https://pypi.org/project/ma-pmo/)
[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25689774.svg)](https://doi.org/10.5281/zenodo.25689774)
[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue.svg)](https://www.python.org/)
[![License: AGPL v3](https://img.shields.io/badge/License-AGPL_v3-blue.svg)](LICENSE)
[![Commercial license available](https://img.shields.io/badge/Commercial_license-available-green.svg)](COMMERCIAL_LICENSE.md)

> 以英文 [README.md](README.md) 为准，本文是其中主要内容的简体中文版。译文尚未经母语者审校，欢迎通过 [Issue](https://github.com/ma-pmo/ma-pmo-ext/issues) 指正。其余文档目前只有英文和韩文。

MA-PMO 是用于项目组合与项目管理的**基于 LLM 的监督者–执行者多智能体系统**。七个智能体（A1–A7）负责制定进度计划、分配资源、及早发现风险、评审阶段门、检索经验教训并撰写管理层报告。它们通过带版本、经过结构校验的消息相互沟通，所有高风险决策都由人批准。

![今天：两项等待决定的事项，以及其他人需要履行的承诺](docs/assets/today-zh.png)

## 主要特点

- **七个协作的智能体**：A1 协调者把目标分派给 A2 计划（CPM）、A3 资源、A4 风险、A5 报告、A6 治理和 A7 知识（强制注明引用的 RAG），再由 A8 审计对照检查它们的决策。
- **可离线运行**：没有 API 密钥时，所有智能体改用确定性逻辑，整个流程仍可从头到尾运行。接入 Anthropic 密钥或本地 **Ollama** 模型后即可使用 LLM。
- **由人决定**：高严重程度的风险、未通过的阶段门和低置信度的消息会进入审批队列。
- **每项决策都有记录**：依据、备选方案、结果、由谁决定、告知了谁，都会留存，并可导出为 W3C PROV-JSON。
- **治理护栏**：容差、职责分离、通知允许名单、输入检查和停止开关，由带版本的策略管理。
- **PMO 可以直接发送的报告**：状态、管理层、例外、阶段门和收尾报告，数字根据计划计算，LLM 撰写的文字会与数字核对。
- **为 PMO 工作设计的管理台**：今天、项目、智能体、记录、设置五个页面。演示数据中的 113 条审批请求会合并为 2 项决定。
- **集成**：Slack 和 Webhook 通知；以 Jira Cloud、GitHub 或 Linear 作为数据源；.ics 资源日历；MCP 服务器。

| 一项决定：发现、分歧与答复 |
|---|
| ![一项决定：进度、资源和风险智能体的发现，赞成与反对的智能体，以及决定区域](docs/assets/case-zh.png) |

## 快速开始

### 从 PyPI 安装（API、智能体、CLI）

```bash
pip install ma-pmo
ma-pmo init-db                 # 创建 SQLite 表结构并载入演示项目组合
MA_PMO_LANG=zh ma-pmo serve    # API：http://127.0.0.1:8000（文档在 /docs）
ma-pmo eval                    # H1–H5 评估摘要，无需 API 密钥
```

### 从源代码运行（包含管理台）

```bash
git clone https://github.com/ma-pmo/ma-pmo-ext.git && cd ma-pmo-ext
make dev          # 安装依赖并创建 .env
make db-init      # SQLite 表结构与演示数据
make api          # FastAPI：http://localhost:8000/docs
make web          # 管理台：http://localhost:3000
```

### Docker

```bash
docker run -d -p 8000:8000 -e MA_PMO_LANG=zh -v ma-pmo-data:/app/data ghcr.io/ma-pmo/ma-pmo-api:latest
docker run -d -p 3000:3000 -e MA_PMO_API_BASE=http://localhost:8000 ghcr.io/ma-pmo/ma-pmo-web:latest
```

在浏览器中打开 `http://localhost:3000`，在右上角的语言菜单中选择**简体中文**。

### 使用 LLM（可选）

| 方式 | 设置 |
|---|---|
| 离线 | 无需设置 |
| 本地 Ollama（免费） | `ollama pull llama3.1:8b`，然后 `make api-ollama` |
| Anthropic Claude | 在 `.env` 中设置 `ANTHROPIC_API_KEY`，然后 `make api` |

### 语言

| 位置 | 方法 |
|---|---|
| 管理台 | 右上角的语言菜单（会记住选择），或在 URL 中加 `?lang=zh` |
| API | 查询参数 `?lang=zh` 或请求头 `Accept-Language: zh` |
| CLI、报告和 LLM 输出的默认语言 | `MA_PMO_LANG=zh`（默认为 `en`） |

智能体写下的内容会以生成时的语言保存，之后切换语言不会翻译已有记录。课程实验（`ma-pmo learn`）和论文实验只有英文和韩文，选择中文时显示英文。

### 在他人可以访问之前

API 默认**关闭认证**，仅供本地使用。开放访问之前，请启用 API 密钥或 OIDC 登录：[docs/AUTH.md](docs/AUTH.md)（英文）。

## 更多文档（英文）

[管理台概览](docs/OVERVIEW.md) · [报告](docs/REPORTS.md) · [决策复核](docs/REVIEW.md) · [护栏](docs/GUARDRAILS.md) · [集成](docs/INTEGRATIONS.md) · [MCP](docs/MCP.md) · [多团队使用](docs/MULTI-TEAM.md) · [部署](deploy/README.md) · [完整 README](README.md)

## 许可证

MA-PMO 采用双重许可：[GNU AGPL-3.0-or-later](LICENSE)（附[附加条款](ADDITIONAL_TERMS.md)），或[商业许可证](COMMERCIAL_LICENSE.md)。许可证文件没有中文译本，以英文原文为准。商业许可与咨询：[mjinttt@gmail.com](mailto:mjinttt@gmail.com)。

“MA-PMO”及其标志是 myeongjin.ji 的商标，参见 [TRADEMARKS.md](TRADEMARKS.md)。Copyright © 2026 myeongjin.ji。
