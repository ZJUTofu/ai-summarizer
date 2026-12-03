"""大模型调用封装。

这个文件是整个项目里最值得读懂的一个 —— 它把「跟模型说话」这件事收敛到
两个东西上：一个配置对象，一个流式生成器。以后换供应商、换模型、加缓存，
都只改这里，不用碰界面代码。

设计要点（面试也常问）：
1. 用 OpenAI 兼容协议 + base_url 切换供应商，而不是绑死某一家 SDK。
2. Key 只从环境变量读，永远不进代码、不进 Git。
3. 所有异常翻译成一种 LLMError，界面层只需要 except 一次。
4. 流式输出：用户等 1 秒看到第一个字，比等 15 秒看到一整段体验好得多。
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache
from typing import Iterator

from dotenv import load_dotenv
from openai import (
    APIConnectionError,
    APIStatusError,
    AuthenticationError,
    NotFoundError,
    OpenAI,
    RateLimitError,
)

# 读取项目根目录下的 .env（不存在就静默跳过，不会报错）
load_dotenv()

DEFAULT_BASE_URL = "https://api.deepseek.com"
DEFAULT_MODEL = "deepseek-flash"


class ConfigError(RuntimeError):
    """配置缺失，比如没填 API Key。"""


class LLMError(RuntimeError):
    """所有对用户可见的调用错误都用这个类型，界面层只捕获它。"""


@dataclass(frozen=True)
class LLMConfig:
    """一次调用需要的全部配置。frozen=True 表示创建后不可改，避免到处乱改状态。"""

    api_key: str
    base_url: str
    model: str

    @classmethod
    def from_env(cls) -> "LLMConfig":
        api_key = os.getenv("LLM_API_KEY", "").strip()
        if not api_key:
            raise ConfigError(
                "没有找到 LLM_API_KEY。请把 .env.example 复制成 .env，"
                "填入你的 API Key 后重新运行。"
            )
        return cls(
            api_key=api_key,
            base_url=os.getenv("LLM_BASE_URL", DEFAULT_BASE_URL).strip() or DEFAULT_BASE_URL,
            model=os.getenv("LLM_MODEL", DEFAULT_MODEL).strip() or DEFAULT_MODEL,
        )


@lru_cache(maxsize=8)
def _get_client(base_url: str, api_key: str) -> OpenAI:
    """同一个 (base_url, api_key) 只创建一个客户端，复用连接池。

    max_retries=2 让 SDK 自己处理偶发的网络抖动和 5xx，
    这样我们自己的代码里就不需要写重试逻辑了。
    """
    return OpenAI(api_key=api_key, base_url=base_url, timeout=60.0, max_retries=2)


def _explain(exc: Exception, base_url: str) -> str:
    """把人看不懂的 SDK 异常，翻译成能照着操作的中文提示。"""
    if isinstance(exc, AuthenticationError):
        return "API Key 无效或已过期，请检查 .env 里的 LLM_API_KEY。"
    if isinstance(exc, RateLimitError):
        return "请求太频繁或额度用尽。等几十秒再试，或登录控制台看余额。"
    if isinstance(exc, NotFoundError):
        return f"模型名不存在，检查 .env 里的 LLM_MODEL 是否和 {base_url} 支持的模型一致。"
    if isinstance(exc, APIConnectionError):
        return f"连不上 {base_url}。检查网络、代理设置，或确认 LLM_BASE_URL 没写错。"
    if isinstance(exc, APIStatusError):
        if exc.status_code == 402:
            return "账户余额不足，请先充值。"
        return f"接口返回 {exc.status_code}：{exc.message}"
    return f"调用失败：{exc}"


def stream_chat(
    messages: list[dict[str, str]],
    config: LLMConfig,
    temperature: float = 0.3,
) -> Iterator[str]:
    """流式调用模型，逐块 yield 文本。

    messages 形如 [{"role": "system", "content": "..."},
                    {"role": "user", "content": "..."}]
    """
    client = _get_client(config.base_url, config.api_key)

    # DeepSeek 默认开启「思考模式」：先吐一段思维链，再给正式答案。
    # 摘要这类任务用不上，而且首字要等十几秒，体验很差，所以显式关掉。
    # 其它供应商不认识这个参数，所以只在 DeepSeek 的地址上发。
    extra: dict = {}
    if "deepseek.com" in config.base_url:
        extra["extra_body"] = {"thinking": {"type": "disabled"}}

    try:
        stream = client.chat.completions.create(
            model=config.model,
            messages=messages,  # type: ignore[arg-type]
            temperature=temperature,
            stream=True,
            **extra,
        )
        for chunk in stream:
            if not chunk.choices:
                # 有些供应商会在末尾发一个只有 usage 统计的空块，跳过
                continue
            piece = chunk.choices[0].delta.content
            if piece:
                yield piece
    except (AuthenticationError, RateLimitError, NotFoundError,
            APIConnectionError, APIStatusError) as exc:
        raise LLMError(_explain(exc, config.base_url)) from exc
