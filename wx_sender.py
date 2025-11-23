# wx_sender.py  —— 方案A：通过微信内置搜索锁定指定会话再发消息（强化抢焦点版）
import time
from pywinauto import findwindows
from pywinauto.keyboard import send_keys
import win32gui
import win32con
import win32clipboard

# ❗这里改成你想自动聊天的会话名称（左侧搜索里能搜到的名字：备注名 / 昵称 / 群名）
TARGET_CHAT_NAME = "才好的结果"


def _force_activate_window(hwnd: int) -> bool:
    """
    强化版：多次尝试把微信窗口拉到前台，
    只有当前台窗口确实变成微信时才返回 True。
    """
    try:
        for i in range(6):  # 尝试约 0.6 秒
            win32gui.ShowWindow(hwnd, win32con.SW_RESTORE)
            win32gui.SetForegroundWindow(hwnd)
            time.sleep(0.1)

            fg = win32gui.GetForegroundWindow()
            if fg == hwnd:
                print(f"[DEBUG] 微信窗口成功获取焦点（第 {i + 1} 次尝试）")
                return True

        print("[WARN] 多次尝试后仍未成功激活微信窗口，可能被系统阻止焦点切换")
        return False

    except Exception as e:
        print("[WARN] 激活窗口失败:", e)
        return False


def _get_wechat_hwnd() -> int:
    """全局扫描找到微信主窗口句柄"""
    elems = findwindows.find_elements()
    candidates = []

    for e in elems:
        name = e.name or ""
        cls = e.class_name or ""

        if ("微信" in name) or ("Weixin" in name) or ("WeChat" in name) \
           or ("Weixin" in cls) or ("WeChat" in cls):
            print("[DEBUG] 发现候选窗口: TITLE={!r}, CLASS={!r}, PID={}".format(
                name, cls, e.process_id
            ))
            candidates.append(e)

    if not candidates:
        raise RuntimeError("全局扫描未找到任何疑似微信的窗口！")

    target = candidates[0]
    print("[DEBUG] 使用窗口: TITLE={!r}, CLASS={!r}, PID={}".format(
        target.name, target.class_name, target.process_id
    ))
    return target.handle


def _set_clipboard_unicode(text: str):
    """用 Unicode 方式写入剪贴板，支持 emoji / 中文"""
    win32clipboard.OpenClipboard()
    try:
        win32clipboard.EmptyClipboard()
        win32clipboard.SetClipboardData(win32con.CF_UNICODETEXT, text)
    finally:
        win32clipboard.CloseClipboard()


def _is_foreground_window(hwnd: int) -> bool:
    """判断当前前台窗口是不是微信主窗口"""
    try:
        return win32gui.GetForegroundWindow() == hwnd
    except Exception:
        return False


def _open_target_chat(hwnd: int) -> bool:
    """
    使用微信自带搜索打开指定会话：
    1. 强制激活微信
    2. Ctrl+F 聚焦搜索框
    3. 填入 TARGET_CHAT_NAME
    4. 回车打开会话
    """
    try:
        # 先强制抢焦点，抢不到就不发，避免误触其他程序
        if not _force_activate_window(hwnd):
            print("[SEND WARN] 无法激活微信窗口，取消发送。")
            return False

        time.sleep(0.1)

        print(f"[DEBUG] 准备通过搜索打开会话：{TARGET_CHAT_NAME!r}")
        # Ctrl+F 打开搜索框
        send_keys("^f", pause=0.01)
        time.sleep(0.2)

        # 把目标会话名写入剪贴板，在搜索框里粘贴
        _set_clipboard_unicode(TARGET_CHAT_NAME)
        time.sleep(0.05)

        # 清空原搜索内容，再粘贴
        send_keys("^a", pause=0.01)
        time.sleep(0.03)
        send_keys("{DEL}", pause=0.01)
        time.sleep(0.03)
        send_keys("^v", pause=0.01)
        time.sleep(0.2)

        # 回车打开会话
        send_keys("{ENTER}", pause=0.01)
        time.sleep(0.4)  # 等微信切换会话

        # 理论上此时仍应是微信在前台，如果不是，说明中途被其他程序打断
        if not _is_foreground_window(hwnd):
            print("[SEND WARN] 搜索切换会话后前台窗口改变，可能被打断，取消发送。")
            return False

        print(f"[DEBUG] 理论上已切换到会话：{TARGET_CHAT_NAME!r}")
        return True

    except Exception as e:
        print("[SEND ERROR] 通过搜索打开会话时出错：", repr(e))
        return False


def send_wechat_message(text: str):
    """
    总流程：
    1. 找到微信主窗口并激活（强化版抢焦点）
    2. Ctrl+F 搜索 TARGET_CHAT_NAME，回车打开对应会话
    3. 把要发送的文本写入剪贴板
    4. 清空输入框 → 粘贴 → 回车发送
    """
    try:
        hwnd = _get_wechat_hwnd()
        print(f"[SEND] 目标微信主窗口 hwnd = {hwnd}")

        # 1 & 2：打开并切换到指定会话
        if not _open_target_chat(hwnd):
            # 没切到目标会话就不发，避免发错人
            return

        # 3：把真正要发的内容写入剪贴板
        _set_clipboard_unicode(text)
        time.sleep(0.05)

        # 4：清空输入框，粘贴并发送
        print("[DEBUG] 准备键盘操作：Ctrl+A 删除 + Ctrl+V 粘贴 + Enter 发送")
        send_keys("^a", pause=0.01)
        time.sleep(0.03)
        send_keys("{DEL}", pause=0.01)
        time.sleep(0.03)
        send_keys("^v", pause=0.01)
        time.sleep(0.05)
        send_keys("{ENTER}", pause=0.01)

        print(f"[SEND] 已完成发送操作，会话：{TARGET_CHAT_NAME!r}，内容：{text}")

    except Exception as e:
        print("[SEND ERROR]", repr(e))
