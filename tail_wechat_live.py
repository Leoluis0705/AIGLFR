import subprocess
import hashlib
import json
import time
import os

# ======= 配置区 =======

# 加密数据库路径（原始的 message_0.db）
DB_ENC_PATH = r"D:\User\leoluis0705\Documents\xwechat_files\wxid_kik7370yk02212_25c1\db_storage\message\message_0.db"

# 你的原始密钥（wx_key.exe 打印出来的那串）
RAW_KEY_HEX = "1ccbf2e04fea4d7c994c0d06e0d1ae68e8f1a1258b7a430f9d3f764c71d96783"

# sqlcipher.exe 路径
SQLCIPHER_EXE = r"C:\ai_gf\sqlcipher\sqlcipher.exe"

# 消息表名
MSG_TABLE = "Msg_53f92c7a42de6a11e0f93a77ec473c42"

# PBKDF2 参数（我们之前测试成功用的）
PBKDF2_ITER = 256000
PBKDF2_KEY_LEN = 32
SALT_LEN = 16

# 轮询间隔（秒）
POLL_INTERVAL = 0.5


# ======= 工具函数 =======

def derive_real_key_hex(db_path: str, raw_key_hex: str) -> str:
    """从数据库前16字节 + 原始key 生成真正的 sqlcipher key（hex）"""
    with open(db_path, "rb") as f:
        salt = f.read(SALT_LEN)
    raw_key = bytes.fromhex(raw_key_hex)
    mac_key = hashlib.pbkdf2_hmac(
        "sha512",
        raw_key,
        salt,
        PBKDF2_ITER,
        PBKDF2_KEY_LEN
    )
    real_key_bytes = mac_key + salt  # 32 + 16 = 48 bytes
    return real_key_bytes.hex()


class SqlcipherTail:
    def __init__(self):
        if not os.path.exists(SQLCIPHER_EXE):
            raise RuntimeError(f"找不到 sqlcipher.exe：{SQLCIPHER_EXE}")
        if not os.path.exists(DB_ENC_PATH):
            raise RuntimeError(f"找不到加密数据库：{DB_ENC_PATH}")

        self.real_key_hex = derive_real_key_hex(DB_ENC_PATH, RAW_KEY_HEX)
        print("[INIT] real_key_hex 长度:", len(self.real_key_hex))

        # 初始化 last_id
        self.last_id = self._get_max_local_id()
        print(f"[INIT] 当前最大 local_id = {self.last_id}")

    def _run_sql(self, sql: str):
        """
        调用 sqlcipher.exe 执行一条查询。
        使用 .mode list + .separator |，方便解析。
        """
        args = [
            SQLCIPHER_EXE,
            DB_ENC_PATH,
            ".mode list",
            ".separator |",
            f"PRAGMA key = \"x'{self.real_key_hex}'\";",
            "PRAGMA cipher_compatibility = 4;",
            "PRAGMA cipher_page_size = 4096;",
            "PRAGMA journal_mode = WAL;",
            sql
        ]
        result = subprocess.run(
            args,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="ignore"
        )
        if result.returncode != 0:
            print("[SQLCIPHER ERROR]", result.stderr.strip())
            return []

        lines = [ln for ln in result.stdout.splitlines() if ln.strip()]
        return lines

    def _get_max_local_id(self) -> int:
        lines = self._run_sql(f"SELECT MAX(local_id) FROM {MSG_TABLE};")
        if not lines:
            return 0
        try:
            return int(lines[0].split("|")[0])
        except Exception:
            return 0

    def poll_new_messages(self):
        sql = (
            f"SELECT local_id, create_time, source, message_content "
            f"FROM {MSG_TABLE} "
            f"WHERE local_id > {self.last_id} "
            f"ORDER BY local_id ASC;"
        )
        lines = self._run_sql(sql)

        messages = []
        for line in lines:
            # local_id|create_time|source|message_content
            parts = line.split("|", 3)
            if len(parts) < 4:
                continue
            local_id_str, ts_str, source_str, content = parts
            try:
                local_id = int(local_id_str)
                ts = int(ts_str)
            except Exception:
                continue

            self.last_id = local_id

            try:
                source = json.loads(source_str) if source_str else {}
            except Exception:
                source = {}

            wxid = (
                source.get("from_user")
                or source.get("talker")
                or source.get("conv_talker")
            )
            msg_type = source.get("type") or source.get("msg_type")

            messages.append(
                {
                    "local_id": local_id,
                    "timestamp": ts,
                    "wxid": wxid,
                    "msg_type": msg_type,
                    "text": content,
                    "source_raw": source,
                }
            )

        return messages


if __name__ == "__main__":
    tail = SqlcipherTail()
    print("[TAIL] 正在从加密数据库实时监听新消息...\n")

    while True:
        msgs = tail.poll_new_messages()
        for m in msgs:
            print("====== 新消息 ======")
            print("local_id:", m["local_id"])
            print("时间戳:", m["timestamp"])
            print("wxid:", m["wxid"])
            print("类型:", m["msg_type"])
            print("文本:", m["text"])
            print("source_raw:", m["source_raw"])
            print("====================\n")

        time.sleep(POLL_INTERVAL)
