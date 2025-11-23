from __future__ import annotations
import os
import time
import json
import ctypes
import ctypes.wintypes as wt
from dataclasses import dataclass

import psutil  # 先 pip install psutil


WX_KEY_DLL = os.path.abspath(os.getenv("WX_KEY_DLL", "./dll/wx_key.dll"))
WX_KEYS_JSON = os.path.abspath("./wx_keys.json")


@dataclass
class WxKeys:
    db_key_hex: str


class WxKeyError(RuntimeError):
    pass


class WxKeyClient:
    def __init__(self, dll_path: str | None = None):
        self.dll_path = dll_path or WX_KEY_DLL
        if not os.path.exists(self.dll_path):
            raise FileNotFoundError(f"wx_key.dll 不存在: {self.dll_path}")
        self.lib = ctypes.WinDLL(self.dll_path)

        # bool InitializeHook(DWORD targetPid)
        self.InitializeHook = self.lib.InitializeHook
        self.InitializeHook.restype = wt.BOOL
        self.InitializeHook.argtypes = [wt.DWORD]

        # bool PollKeyData(char* keyBuf, int size)
        self.PollKeyData = self.lib.PollKeyData
        self.PollKeyData.restype = wt.BOOL
        self.PollKeyData.argtypes = [ctypes.c_char_p, wt.INT]

        # bool GetStatusMessage(char* msgBuf, int size, int* outLevel)
        self.GetStatusMessage = self.lib.GetStatusMessage
        self.GetStatusMessage.restype = wt.BOOL
        self.GetStatusMessage.argtypes = [ctypes.c_char_p, wt.INT, ctypes.POINTER(wt.INT)]

        # bool CleanupHook()
        self.CleanupHook = self.lib.CleanupHook
        self.CleanupHook.restype = wt.BOOL
        self.CleanupHook.argtypes = []

        # IntPtr GetLastErrorMsg()
        self.GetLastErrorMsg = self.lib.GetLastErrorMsg
        self.GetLastErrorMsg.restype = ctypes.c_char_p
        self.GetLastErrorMsg.argtypes = []

    @staticmethod
    def find_wechat_pid() -> int | None:
        for p in psutil.process_iter(["name", "pid"]):
            try:
                name = (p.info.get("name") or "").lower()
                if "wechat" in name or "weixin" in name:
                    return int(p.info["pid"])
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue
        return None

    def initialize(self, pid: int) -> None:
        ok = bool(self.InitializeHook(wt.DWORD(pid)))
        if not ok:
            msg = self.last_error()
            raise WxKeyError(f"InitializeHook 失败：{msg or '未知错误'}\n"
                             f"建议：以管理员身份运行 Python / 确认微信是 64 位客户端。")

    def cleanup(self) -> None:
        try:
            self.CleanupHook()
        except Exception:
            pass

    def last_error(self) -> str | None:
        ptr = self.GetLastErrorMsg()
        if not ptr:
            return None
        try:
            return ptr.decode("utf-8", errors="ignore")
        except Exception:
            return None

    def poll_key_once(self) -> str | None:
        buf = ctypes.create_string_buffer(128)  # >= 65
        ok = bool(self.PollKeyData(buf, len(buf)))
        if not ok:
            return None
        key = buf.value.decode("ascii", errors="ignore").strip()
        if len(key) < 64:
            key = key[:64]
        return key if key else None

    def drain_status_logs(self) -> None:
        buf = ctypes.create_string_buffer(512)
        level = wt.INT()
        while self.GetStatusMessage(buf, len(buf), ctypes.byref(level)):
            msg = buf.value.decode("utf-8", errors="ignore").strip()
            print(f"[wx_key][L{level.value}] {msg}")

    def poll_key_loop(self, timeout_sec: float = 30.0, interval_sec: float = 0.1) -> WxKeys:
        start = time.time()
        while True:
            self.drain_status_logs()
            key = self.poll_key_once()
            if key:
                print(f"[wx_key] 捕获到数据库密钥：{key}")
                return WxKeys(db_key_hex=key)
            if time.time() - start > timeout_sec:
                msg = self.last_error()
                raise WxKeyError(f"在 {timeout_sec} 秒内未拿到密钥，最后错误：{msg or '无'}")
            time.sleep(interval_sec)


def save_keys(keys: WxKeys, path: str = WX_KEYS_JSON):
    data = {"db_key_hex": keys.db_key_hex}
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print(f"[wx_key] 已保存到 {path}")


def main():
    print(f"[wx_key] DLL 路径: {WX_KEY_DLL}")
    client = WxKeyClient()

    pid = client.find_wechat_pid()
    if not pid:
        print("[wx_key] 未找到微信进程，请先登录 PC 微信（AI 号 B）再运行。")
        return

    print(f"[wx_key] 找到微信进程 PID = {pid}")
    try:
        client.initialize(pid)
        print("[wx_key] InitializeHook 成功，开始轮询密钥...")
        keys = client.poll_key_loop(timeout_sec=60.0)
        print(f"[wx_key] 最终拿到的密钥：{keys.db_key_hex}")
        save_keys(keys)
    except WxKeyError as e:
        print("[wx_key] 错误：", e)
    finally:
        client.cleanup()
        print("[wx_key] CleanupHook 已调用。")


if __name__ == "__main__":
    main()
