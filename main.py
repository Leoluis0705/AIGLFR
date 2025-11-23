# main.py
import time
import random
from collections import deque

from tail_wechat_live import SqlcipherTail
from ai_core import generate_reply
from wx_sender import send_wechat_message

# 记录每个 wxid 最近收到的消息，用来“去重”
recent_msgs = {}  # wxid -> deque[(text, ts)]

# 同一个人、同样内容，在这个时间窗口内只回一次（秒）
DEDUP_WINDOW = 60


def is_duplicate(wxid: str, text: str, now: float) -> bool:
    """
    判断某个 wxid 的这条 text 是否在最近 DEDUP_WINDOW 秒内已经出现过。
    出现过就认为是重复，不再回复。
    """
    dq = recent_msgs.setdefault(wxid, deque())

    # 清掉时间窗口外的记录
    while dq and now - dq[0][1] > DEDUP_WINDOW:
        dq.popleft()

    for t, ts in dq:
        if t == text:
            return True

    # 记录这条消息
    dq.append((text, now))
    if len(dq) > 50:
        dq.popleft()

    return False


if __name__ == "__main__":
    tail = SqlcipherTail()
    print("[MAIN] AI 女友已启动...")
    print("[MAIN] 等待新消息...\n")

    # 第一次轮询时丢弃历史消息（不回复）
    first_run = True

    while True:
        try:
            msgs = tail.poll_new_messages()
        except Exception as e:
            print("[MAIN] 读取消息出错:", repr(e))
            time.sleep(1)
            continue

        now = time.time()

        # ⭐ 第一次启动：只“吃掉”历史消息，不回复
        if first_run:
            if msgs:
                print(f"[MAIN] 首次启动，忽略历史消息 {len(msgs)} 条，不进行回复。")
            first_run = False
            time.sleep(0.5)
            continue

        for m in msgs:
            wxid = m.get("wxid")
            text = m.get("text")

            if not text:
                continue

            text = str(text).strip()
            if not text:
                continue

            print("\n====== 检测到新消息 ======")
            print("来自 wxid:", wxid)
            print("内容:", text)

            now = time.time()

            # 1️⃣ 去重：同一个人同样内容，短时间内不再回复
            if is_duplicate(wxid, text, now):
                print("[MAIN] 该消息在最近已回复过，跳过。")
                continue

            # 2️⃣ 随机等待 15–30 秒再回复（逐条来）
            delay = random.uniform(15, 20)
            print(f"[MAIN] 为避免显得太机械，将在 {delay:.1f} 秒后回复。")
            time.sleep(delay)

            # 3️⃣ 生成回复
            try:
                reply = generate_reply(text)
            except Exception as e:
                print("[MAIN] 生成回复失败:", repr(e))
                continue

            if not reply:
                print("[MAIN] AI 返回空回复，跳过发送。")
                continue

            reply = str(reply).strip()

            # 4️⃣ 限制长度，避免太啰嗦
            MAX_LEN = 150
            if len(reply) > MAX_LEN:
                reply = reply[:MAX_LEN] + "……"

            print("[MAIN] 准备发送回复：", reply)

            # 5️⃣ 发送到微信窗口
            try:
                send_wechat_message(reply)
            except Exception as e:
                print("[MAIN] 发送微信消息出错:", repr(e))

        # 轮询间隔
        time.sleep(0.8)
