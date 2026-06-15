"""全局字体与样式（解决中文不显示、界面空白条问题）。"""

from __future__ import annotations

import tkinter as tk
from tkinter import font as tkfont
from tkinter import ttk

# Windows 常用中文字体，按优先级尝试
FONT_CANDIDATES = ("Microsoft YaHei UI", "微软雅黑", "SimHei", "Arial Unicode MS", "TkDefaultFont")


def pick_font(root: tk.Tk | None = None) -> tuple[str, int]:
    owned = root is None
    if owned:
        root = tk.Tk()
        root.withdraw()
    for name in FONT_CANDIDATES:
        try:
            tkfont.Font(root=root, family=name, size=10)
            if owned:
                root.destroy()
            return name, 10
        except tk.TclError:
            continue
    if owned:
        root.destroy()
    return "TkDefaultFont", 10


def setup_ui(root: tk.Tk) -> tuple[str, int]:
    family, size = pick_font(root)
    bold = (family, size, "bold")
    normal = (family, size)

    root.option_add("*Font", normal)
    root.option_add("*Toplevel*Font", normal)

    style = ttk.Style(root)
    try:
        style.theme_use("vista")
    except tk.TclError:
        pass

    style.configure(".", font=normal)
    style.configure("TLabel", font=normal)
    style.configure("TButton", font=normal)
    style.configure("TEntry", font=normal)
    style.configure("TCombobox", font=normal)
    style.configure("Treeview", font=normal, rowheight=26)
    style.configure("Treeview.Heading", font=bold)
    style.configure("TNotebook.Tab", font=normal, padding=(12, 6))

    return family, size
