"""登录窗口（Tkinter）。"""

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk
from typing import Callable

from backend.services import auth_service


class LoginWindow(tk.Toplevel):
    def __init__(self, master: tk.Tk, on_success: Callable[[dict], None]) -> None:
        super().__init__(master)
        self.on_success = on_success
        self.title("学籍管理系统 - 登录")
        self.geometry("420x260")
        self.resizable(False, False)
        self.grab_set()

        ttk.Label(self, text="学籍管理系统", font=("", 16, "bold")).pack(pady=16)

        form = ttk.Frame(self)
        form.pack(padx=24, fill=tk.X)
        ttk.Label(form, text="用户名").grid(row=0, column=0, sticky=tk.W, pady=6)
        self.username = ttk.Entry(form, width=28)
        self.username.grid(row=0, column=1, pady=6)
        self.username.insert(0, "admin")
        ttk.Label(form, text="密码").grid(row=1, column=0, sticky=tk.W, pady=6)
        self.password = ttk.Entry(form, width=28, show="*")
        self.password.grid(row=1, column=1, pady=6)

        btns = ttk.Frame(self)
        btns.pack(pady=12)
        ttk.Button(btns, text="登录", command=self.do_login).pack(side=tk.LEFT, padx=8)
        ttk.Button(btns, text="退出", command=self.master.destroy).pack(side=tk.LEFT, padx=8)

        ttk.Label(
            self,
            text="默认: admin/admin123  学生: student01/123456",
            foreground="gray",
        ).pack(pady=8)

        self.password.bind("<Return>", lambda _e: self.do_login())
        self.username.focus_set()

    def do_login(self) -> None:
        user = auth_service.login(self.username.get().strip(), self.password.get())
        if not user:
            messagebox.showwarning("登录失败", "用户名或密码错误，或账号已禁用", parent=self)
            return
        self.grab_release()
        self.destroy()
        self.on_success(user)
