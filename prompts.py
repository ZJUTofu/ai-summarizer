"""提示词与消息构造。

把提示词从界面代码里抽出来单独放，好处是：
- 改提示词不用动 UI，改错了也好回滚
- 可以单独对提示词做测试（见 test_smoke.py）
- 以后要做多语言、A/B 测试，都在这一层加

这是一个「提示词即配置」的最小示范。
"""

from __future__ import annotations

TASKS: dict[str, dict[str, str]] = {
    "摘要": {
        "description": "用几句话概括核心内容",
        "instruction": (
            "请阅读下面的文本，写一段摘要。要求：\n"
            "- 只保留作者真正想表达的核心观点，不要罗列细节\n"
            "- 不要出现“本文”“这篇文章”之类的套话，直接讲内容\n"
            "- 不要添加原文没有的信息"
        ),
    },
    "要点提炼": {
        "description": "拆成条目，方便扫读",
        "instruction": (
            "请把下面的文本整理成要点清单。要求：\n"
            "- 每条一行，以「- 」开头\n"
            "- 每条不超过 40 字，写完整陈述句，不要只堆关键词\n"
            "- 按原文的逻辑顺序排列"
        ),
    },
    "通俗解释": {
        "description": "换成没有背景的人也能看懂的话",
        "instruction": (
            "请把下面的文本用通俗的语言重新讲一遍。要求：\n"
            "- 假设读者完全没有相关背景\n"
            "- 遇到专业术语，先用一句大白话解释，再继续使用\n"
            "- 可以打比方，但不能歪曲原意"
        ),
    },
}

LENGTH_HINTS: dict[str, str] = {
    "简短": "篇幅要短：整体不超过 150 字。",
    "适中": "篇幅适中：整体 300 字左右。",
    "详细": "篇幅可以长一些：整体 600 字左右。",
}

SYSTEM_PROMPT = (
    "你是一位严谨的中文编辑，擅长把杂乱的信息整理得清楚、准确、可读。"
    "你只输出最终结果，不解释自己在做什么，也不复述指令。"
)

# 超过这个长度就截断。真实项目里应该改成「分块 + 逐块摘要 + 再汇总」
MAX_INPUT_CHARS = 60_000


def build_messages(
    task: str,
    text: str,
    length: str = "适中",
    max_chars: int = MAX_INPUT_CHARS,
) -> list[dict[str, str]]:
    """产出发给模型的消息列表。纯函数：同样输入永远同样输出，方便测试。"""
    if task not in TASKS:
        raise ValueError(f"未知任务：{task}，可选：{list(TASKS)}")
    if not text or not text.strip():
        raise ValueError("待处理的文本为空。")

    body = text.strip()
    truncated = len(body) > max_chars
    if truncated:
        body = body[:max_chars]

    parts = [TASKS[task]["instruction"], LENGTH_HINTS.get(length, "")]
    if truncated:
        parts.append(
            f"注意：原文超过 {max_chars} 字，已被截断，请基于给出的部分作答。"
        )
    parts.append(f"---\n{body}")

    return [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": "\n\n".join(p for p in parts if p)},
    ]
