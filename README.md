# AI 摘要助手

第一周的训练项目。功能刻意做得简单，重点是**完整跑通一条链路**：

> 本地运行 → 调用大模型 → 流式输出 → 部署成公网能打开的链接

跑通这条链路，你就有了第一个可以写进简历、发给别人看的东西。

---

## 一、30 秒跑起来

```powershell
# 1. 进入项目目录
cd ai-summarizer

# 2. 配置 API Key
copy .env.example .env
notepad .env          # 把 LLM_API_KEY= 后面填上你的 Key

# 3. 安装依赖（只需一次）
.\setup.ps1

# 4. 启动
.\run.ps1
```

浏览器会自动打开 `http://localhost:8501`。

> 如果 PowerShell 不让运行脚本，先执行一次：
> `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`

**没装 Python？** 去 [python.org](https://www.python.org/downloads/) 下载 3.12，安装时**务必勾选 "Add python.exe to PATH"**。

---

## 二、文件结构

| 文件 | 作用 | 你该关注什么 |
|---|---|---|
| `app.py` | 界面层，Streamlit | 保持"薄"：只负责收集输入、画结果 |
| `llm.py` | 大模型调用封装 | 换供应商只改这里；异常翻译成人话 |
| `prompts.py` | 提示词模板 | 提示词是配置，不是代码 |
| `test_smoke.py` | 不联网的冒烟测试 | 纯函数才好测 |
| `setup.ps1` / `run.ps1` | 一键安装 / 启动 | 让别人能复现你的环境 |
| `.env.example` | 配置模板 | 真正的 `.env` 永远不进 Git |

**核心设计原则：配置、逻辑、界面三者分开。** 这是你现在最该建立的工程直觉，比多写 500 行代码有用。

---

## 三、换成别家的模型

代码用的是 OpenAI 兼容协议，改 `.env` 里两行就能换供应商：

| 供应商 | `LLM_BASE_URL` | `LLM_MODEL` | 备注 |
|---|---|---|---|
| DeepSeek | `https://api.deepseek.com` | `deepseek-flash` | 便宜、中文好。另一个可选项是 `deepseek-v4-pro` |
| 智谱 | `https://open.bigmodel.cn/api/paas/v4` | `glm-4-flash` | 有免费模型，适合练手 |
| 硅基流动 | `https://api.siliconflow.cn/v1` | 见其控制台 | 国内中转，模型多 |
| 阿里通义 | `https://dashscope.aliyuncs.com/compatible-mode/v1` | `qwen-plus` | 阿里云账号 |
| OpenAI | `https://api.openai.com/v1` | `gpt-4o-mini` | 需要海外网络 |

> **模型名会变。** 2026 年初还是 `deepseek-chat`，现在官方文档里已经是 `deepseek-flash` 了。遇到"模型名不存在"，第一件事是去供应商的官方文档确认当前的名字，而不是怀疑代码。
>
> 另外，DeepSeek 默认开着「思考模式」，会先输出一段思维链再给答案，首字要等十几秒。`llm.py` 里已经显式把它关掉了（摘要用不上），这也是个真实工程细节：**同一个请求体，不同供应商认的字段不一样。**

---

## 四、报错了怎么办

| 提示 | 原因 | 怎么修 |
|---|---|---|
| 没有找到 `LLM_API_KEY` | 没建 `.env`，或建在了别的目录 | 确认 `.env` 和 `app.py` 在同一层 |
| `API Key 无效或已过期` | Key 复制时多了空格/换行 | 重新复制，前后不要留空格 |
| `连不上 ...` | 网络或代理问题 | 换供应商，或检查系统代理 |
| `模型名不存在` | `LLM_MODEL` 写错 | 对照上面的表 |
| 账户余额不足（402） | 额度用完 | 充值，或换免费模型 |

**调试习惯：** 报错先看**最后一行**，那才是真正的原因；前面几十行是调用栈。

---

## 五、部署到公网（第一周的终点）

1. 把项目推到 GitHub（**确认 `.env` 没被提交**）
2. 打开 [share.streamlit.io](https://share.streamlit.io)，用 GitHub 登录
3. New app → 选仓库 → 主文件填 `app.py` → Deploy
4. 点 **Advanced settings → Secrets**，填入：
   ```toml
   LLM_API_KEY = "sk-你的key"
   LLM_BASE_URL = "https://api.deepseek.com"
   LLM_MODEL = "deepseek-flash"
   ```
5. 等两三分钟，你会得到一个 `https://xxx.streamlit.app` 的链接

> 云端不能放 `.env`（它被 gitignore 了），所以走平台自己的 Secrets 机制。
> `llm.py` 里读的是环境变量，Streamlit 的 Secrets 会自动注入成环境变量，所以代码一行都不用改。

---

## 六、接下来的 5 个改造任务

按难度递增，每个都是一次真实的学习。**别一次全做，做一个提交一次。**

1. **加一个任务**：在 `prompts.py` 的 `TASKS` 里加"翻译成英文"，跑通。→ 熟悉数据驱动
2. **记住历史**：把最近 10 次输入输出存到 `st.session_state`，加个侧边栏列表。→ 理解状态管理
3. **长文分块**：超过 6 万字，先分块摘要，再把各块摘要汇总成最终结果。→ 第一次接触 Map-Reduce 思路
4. **加评测**：准备 20 条"输入 + 期望要点"，自动跑一遍，统计准确率。→ **这是把你和 90% 候选人区分开的东西**
5. **换架构**：用 FastAPI 写成后端 API，前端另做一个简单页面。→ 从"脚本"跨到"服务"

做完第 4 个，你就可以开始投简历了。

---

## 七、这份代码最值得学的四件事

1. **密钥与代码分离**：`.env` + `.gitignore`，第一天就要养成，不然早晚出事
2. **异常要翻译**：用户不需要看 `RateLimitError`，需要看"请求太频繁，等一会再试"
3. **流式输出**：等 1 秒看到第一个字，比等 15 秒看到一整段，体验差一个数量级
4. **薄 UI 层**：界面代码里不该有业务逻辑，否则换个前端就得重写

---

## 八、自测

```powershell
.\.venv\Scripts\python.exe test_smoke.py
```

不联网也能跑，用来确认你的提示词构造逻辑没被改坏。
