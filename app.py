"""AI 摘要助手 —— 界面层。

只负责三件事：收集用户输入、调用 llm.py、把结果画出来。
所有业务逻辑都在 llm.py 和 prompts.py 里，所以这个文件应该很"薄"。

运行：streamlit run app.py
"""

from __future__ import annotations

import time

import streamlit as st

from llm import ConfigError, LLMConfig, LLMError, stream_chat
from prompts import TASKS, build_messages

st.set_page_config(page_title="AI 摘要助手", page_icon="📄", layout="wide")

SETUP_HELP = """
**三步配置 API Key：**

1. 把项目里的 `.env.example` 复制一份，改名为 `.env`
2. 用记事本打开 `.env`，把 `LLM_API_KEY=` 后面换成你自己的 Key
3. 保存后回到浏览器，点右上角 **Rerun**（或按 `R`）

> `.env` 已经在 `.gitignore` 里，不会被提交到 GitHub。
"""


def read_uploaded(uploaded) -> str:
    """上传文件可能是各种编码，依次尝试，全失败再报错。"""
    raw = uploaded.read()
    for encoding in ("utf-8", "utf-8-sig", "gbk"):
        try:
            return raw.decode(encoding)
        except UnicodeDecodeError:
            continue
    raise ValueError(f"认不出 {uploaded.name} 的编码，请另存为 UTF-8 的 .txt 再试。")


# ---------------------------------------------------------------- 侧边栏：配置
with st.sidebar:
    st.header("设置")

    config: LLMConfig | None = None
    try:
        config = LLMConfig.from_env()
        st.success(f"已连接：`{config.model}`")
        st.caption(f"接口地址：{config.base_url}")
    except ConfigError as exc:
        st.error(str(exc))
        st.markdown(SETUP_HELP)

    st.divider()
    task = st.radio(
        "任务类型",
        list(TASKS),
        captions=[TASKS[k]["description"] for k in TASKS],
    )
    length = st.radio("详细程度", ["简短", "适中", "详细"], index=1)
    temperature = st.slider(
        "温度（越低越稳定，越高越发散）", 0.0, 1.0, 0.3, 0.1
    )

# ---------------------------------------------------------------- 主区域
st.title("📄 AI 摘要助手")
st.caption("粘贴或上传一段文字，选一种处理方式，几秒内拿到结果。")

col_in, col_out = st.columns(2, gap="large")

with col_in:
    st.subheader("输入")

    uploaded = st.file_uploader("上传文件（.txt / .md，可选）", type=["txt", "md"])
    if uploaded is not None:
        if st.button(f"读取「{uploaded.name}」"):
            try:
                # 在创建 text_area 之前写入它的 key，Streamlit 会把内容填进去
                st.session_state["text_input"] = read_uploaded(uploaded)
            except ValueError as exc:
                st.error(str(exc))

    text = st.text_area(
        "或者直接粘贴文本",
        height=300,
        key="text_input",
        placeholder="把要处理的文字粘到这里……",
    )

    char_count = len(text)
    st.caption(f"{char_count} 字" + ("（超过 6 万字会被截断）" if char_count > 60_000 else ""))

    generate = st.button(
        "开始生成",
        type="primary",
        disabled=config is None or not text.strip(),
    )

with col_out:
    st.subheader("结果")

    if generate and config is not None:
        # 每次重新生成前清掉旧结果，避免新旧混在一起
        st.session_state.pop("result", None)
        messages = build_messages(task, text, length)
        started = time.perf_counter()
        buffer: list[str] = []
        placeholder = st.empty()
        try:
            for piece in stream_chat(messages, config, temperature=temperature):
                buffer.append(piece)
                placeholder.markdown("".join(buffer) + "▌")
            answer = "".join(buffer)
            placeholder.markdown(answer)
            st.session_state["result"] = answer
            st.session_state["elapsed"] = time.perf_counter() - started
        except LLMError as exc:
            placeholder.empty()
            if buffer:
                # 已经生成了一部分，保留下来别浪费
                st.session_state["result"] = "".join(buffer)
                st.warning(f"生成中断：{exc}")
                st.markdown("".join(buffer))
            else:
                st.error(str(exc))
        except Exception as exc:  # 兜底，避免整页崩掉
            placeholder.empty()
            st.error(f"出现了未预期的错误：{exc}")

    elif st.session_state.get("result"):
        # 页面重跑（比如拖了滑块）时，把上次结果画回来
        st.markdown(st.session_state["result"])

    else:
        st.info("结果会显示在这里。")
        st.caption("提示：第一次用建议先粘一小段文字试通，再处理长文。")

    if st.session_state.get("result"):
        elapsed = st.session_state.get("elapsed")
        st.download_button(
            "下载为 .md",
            data=st.session_state["result"],
            file_name=f"{task}.md",
            mime="text/markdown",
        )
        if elapsed:
            st.caption(f"本次用时 {elapsed:.1f} 秒")
