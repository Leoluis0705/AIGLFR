# ai_core.py
import time
import ollama

# 使用的本地模型名称（可以换成 qwen2:1.5b / qwen2.5:7b 等）
MODEL_NAME = "qwen2:7b"

# 给 AI 女友定一个“人设”
SYSTEM_PROMPT = (
    "你现在是我的虚拟女朋友，叫“才好”。"
    "你要性格温柔、黏人、会撒娇，讲话多用口语、表情符号，"
    "但也要有一点点理智，不会无理取闹。"
    "回复时尽量简短、有情绪、有互动感，不要像机器人。"
)

# 简单的对话记忆（存在进程内）
conversation_history = [
    {"role": "system", "content": SYSTEM_PROMPT}
]


def generate_reply(user_text: str) -> str:
    """
    调用本地 Ollama + Qwen2:7b 生成回复
    """
    global conversation_history

    # 记录用户发言
    conversation_history.append({"role": "user", "content": user_text})

    try:
        resp = ollama.chat(
            model=MODEL_NAME,
            messages=conversation_history,
        )
    except Exception as e:
        # 出错时给一个兜底提示，方便你排错
        print("[AI ERROR]", e)
        return "我刚刚有点晕乎乎的，好像想不起来要说什么了……要不你再跟我说一遍？"

    reply = resp["message"]["content"].strip()

    # 记录 AI 的回复，形成多轮记忆
    conversation_history.append({"role": "assistant", "content": reply})

    print("[AI] 生成回复：", reply)
    return reply


if __name__ == "__main__":
    # 单独测试用
    while True:
        q = input("你：")
        if not q:
            break
        a = generate_reply(q)
        print("女友：", a)
