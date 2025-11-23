import sqlite3
import json
import time

DB_PATH = r"C:\ai_gf\message_0_plain.db"
TABLE = "Msg_53f92c7a42de6a11e0f93a77ec473c42"

class WechatTail:
    def __init__(self):
        self.conn = sqlite3.connect(DB_PATH, check_same_thread=False)
        self.cursor = self.conn.cursor()

        # 获取当前最大 local_id，作为起始
        self.cursor.execute(f"SELECT MAX(local_id) FROM {TABLE}")
        row = self.cursor.fetchone()
        self.last_id = row[0] if row[0] else 0
        print(f"[INIT] last_id = {self.last_id}")

    def fetch_new_messages(self):
        self.cursor.execute(
            f"SELECT local_id, create_time, source, message_content "
            f"FROM {TABLE} WHERE local_id > ? ORDER BY local_id ASC",
            (self.last_id,)
        )
        rows = self.cursor.fetchall()

        messages = []
        for rowid, ts, source_str, content in rows:
            self.last_id = rowid  # 更新指针

            # 解析 source 字段（内部是 JSON）
            try:
                source = json.loads(source_str) if source_str else {}
            except:
                source = {}

            wxid = source.get("from_user") or source.get("talker") or None
            msg_type = source.get("type") or source.get("msg_type") or None

            messages.append({
                "id": rowid,
                "timestamp": ts,
                "wxid": wxid,
                "msg_type": msg_type,
                "text": content
            })

        return messages


if __name__ == "__main__":
    tail = WechatTail()
    print("[TAIL] 开始监听新消息...\n")

    while True:
        msgs = tail.fetch_new_messages()
        for m in msgs:
            print("---- 新消息 ----")
            print("消息ID:", m["id"])
            print("时间戳:", m["timestamp"])
            print("wxid:", m["wxid"])
            print("类型:", m["msg_type"])
            print("文本内容:", m["text"])
            print("----------------")

        time.sleep(0.2)
