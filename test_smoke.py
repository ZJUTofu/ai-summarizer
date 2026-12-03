r"""不联网的冒烟测试。

运行：.\.venv\Scripts\python.exe test_smoke.py

为什么要有这个文件：
提示词和消息构造是纯函数，改起来最容易，也最容易改坏。
有一个几秒钟就能跑完的测试，你才敢大胆改。
"""

import sys

# Windows 控制台默认是 GBK，打印 ✓ 会直接抛 UnicodeEncodeError。
# 这一行让标准输出永远用 UTF-8，顺便解决中文乱码。
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from prompts import MAX_INPUT_CHARS, TASKS, build_messages


def test_all_tasks_render():
    for task in TASKS:
        messages = build_messages(task, "这是一段用于测试的文本。", "适中")
        assert len(messages) == 2, f"{task}: 消息数应为 2"
        assert messages[0]["role"] == "system"
        assert messages[1]["role"] == "user"
        assert "这是一段用于测试的文本。" in messages[1]["content"]
    print("  ✓ 所有任务都能正确构造消息")


def test_unknown_task_rejected():
    try:
        build_messages("不存在的任务", "x")
    except ValueError:
        pass
    else:
        raise AssertionError("未知任务应该抛 ValueError")
    print("  ✓ 未知任务被拒绝")


def test_empty_text_rejected():
    for bad in ["", "   ", "\n\n"]:
        try:
            build_messages("摘要", bad)
        except ValueError:
            continue
        raise AssertionError(f"空文本 {bad!r} 应该抛 ValueError")
    print("  ✓ 空文本被拒绝")


def test_length_hint_applied():
    short = build_messages("摘要", "内容", "简短")[1]["content"]
    long = build_messages("摘要", "内容", "详细")[1]["content"]
    assert "150 字" in short
    assert "600 字" in long
    print("  ✓ 详细程度提示生效")


def test_truncation():
    messages = build_messages("摘要", "字" * (MAX_INPUT_CHARS + 100))
    assert "截断" in messages[1]["content"]
    print("  ✓ 超长文本会截断并告知模型")


if __name__ == "__main__":
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    print(f"运行 {len(tests)} 个测试……")
    failures = 0
    for fn in tests:
        try:
            fn()
        except Exception as exc:
            failures += 1
            print(f"  ✗ {fn.__name__}: {exc}")
    if failures:
        print(f"\n失败 {failures} 个")
        raise SystemExit(1)
    print("\n全部通过 ✅")
