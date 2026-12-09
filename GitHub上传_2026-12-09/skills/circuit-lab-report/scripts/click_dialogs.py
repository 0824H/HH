#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""点掉阻塞式对话框（窗口类 #32770），让 Multisim 在无人值守时继续启动。

用法：
    python click_dialogs.py [秒数]              # 默认轮询 150 秒
    python click_dialogs.py 300 --title Multisim
    python click_dialogs.py 120 --dry-run

踩过的坑：
1. 自绘按钮对 SendMessage(BM_CLICK) 没反应，必须用 mouse_event 点按钮中心。
2. 必须 SetProcessDPIAware()，否则高分屏坐标缩放，点偏。
3. 同一个窗口只点一次，避免对话框切页后反复点同一个按钮。
4. UAC 提权框不能自动点，必须由用户确认。
5. 每轮只处理当前可见的对话框，不要缓存窗口句柄。
"""

import argparse
import ctypes
import ctypes.wintypes as wt
import sys
import time

u = ctypes.windll.user32
try:
    u.SetProcessDPIAware()
except Exception:
    pass

BUTTON_TEXTS = (
    "确定", "OK", "是", "Yes", "继续", "Continue",
    "关闭", "Close", "取消", "Cancel", "试用", "跳过", "Skip",
)

SKIP_TITLES = (
    "用户帐户控制", "用户账户控制", "User Account Control",
    "Windows 安全", "Windows Security",
)


def enum_windows():
    out = []
    proc = ctypes.WINFUNCTYPE(ctypes.c_bool, wt.HWND, wt.LPARAM)

    def cb(hwnd, lparam):
        out.append(hwnd)
        return True

    u.EnumWindows(proc(cb), 0)
    return out


def child_windows(hwnd):
    out = []
    proc = ctypes.WINFUNCTYPE(ctypes.c_bool, wt.HWND, wt.LPARAM)

    def cb(h, lparam):
        out.append(h)
        return True

    u.EnumChildWindows(hwnd, proc(cb), 0)
    return out


def class_name(hwnd):
    buf = ctypes.create_unicode_buffer(256)
    u.GetClassNameW(hwnd, buf, 256)
    return buf.value


def window_text(hwnd):
    n = u.GetWindowTextLengthW(hwnd)
    buf = ctypes.create_unicode_buffer(n + 2)
    u.GetWindowTextW(hwnd, buf, n + 2)
    return buf.value


def click_center(hwnd, dry_run=False):
    rect = wt.RECT()
    u.GetWindowRect(hwnd, ctypes.byref(rect))
    x = (rect.left + rect.right) // 2
    y = (rect.top + rect.bottom) // 2
    if dry_run:
        print("  [dry-run] would click at %d,%d" % (x, y), flush=True)
        return
    u.SetForegroundWindow(hwnd)
    time.sleep(0.15)
    u.SetCursorPos(x, y)
    time.sleep(0.1)
    u.mouse_event(2, 0, 0, 0, 0)
    u.mouse_event(4, 0, 0, 0, 0)


def pick_button(dialog_hwnd):
    buttons = [
        h for h in child_windows(dialog_hwnd)
        if class_name(h) == "Button" and u.IsWindowVisible(h)
    ]
    for h in buttons:
        if window_text(h).strip() in BUTTON_TEXTS:
            return h
    return buttons[0] if buttons else None


def main():
    ap = argparse.ArgumentParser(description="自动点掉阻塞式对话框")
    ap.add_argument("seconds", nargs="?", type=float, default=150.0)
    ap.add_argument("--title", default=None, help="只处理标题含该子串的对话框")
    ap.add_argument("--dry-run", action="store_true", help="只打印不点击")
    ap.add_argument("--interval", type=float, default=1.0)
    args = ap.parse_args()

    deadline = time.time() + args.seconds
    handled = set()

    while time.time() < deadline:
        for hwnd in enum_windows():
            if hwnd in handled or not u.IsWindowVisible(hwnd):
                continue
            if class_name(hwnd) != "#32770":
                continue
            title = window_text(hwnd)
            if any(s in title for s in SKIP_TITLES):
                continue
            if args.title and args.title.lower() not in title.lower():
                continue
            btn = pick_button(hwnd)
            if btn is None:
                continue
            print("dialog: %r -> %r" % (title, window_text(btn)), flush=True)
            click_center(btn, dry_run=args.dry_run)
            handled.add(hwnd)
        time.sleep(args.interval)

    print("done, handled %d dialog(s)" % len(handled), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
