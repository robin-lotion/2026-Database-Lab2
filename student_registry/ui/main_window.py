"""主窗口（Tkinter）。"""

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk
from typing import Callable

from backend.services import auth_service
from ui.widgets.form_dialog import FormDialog, entry
from ui.widgets.pages import (
    AttachmentPage,
    CoursePage,
    GradePage,
    MajorChangePage,
    MajorPage,
    RewardPage,
    StatsPage,
    StudentPage,
    UserPage,
)


class MainWindow(ttk.Frame):
    def __init__(self, master: tk.Tk, current_user: dict, on_logout: Callable[[], None]) -> None:
        super().__init__(master)
        self.current_user = current_user
        self.on_logout = on_logout
        self.is_admin = current_user["role"] == "admin"
        self.pack(fill=tk.BOTH, expand=True)

        role_text = "管理员" if self.is_admin else "学生"
        master.title(f"学籍管理系统 - {current_user['username']} ({role_text})")

        top = ttk.Frame(self)
        top.pack(fill=tk.X, padx=8, pady=6)
        sid = current_user.get("student_id") or "-"
        ttk.Label(top, text=f"当前用户: {current_user['username']} | 学号: {sid}").pack(side=tk.LEFT)
        ttk.Button(top, text="修改密码", command=self.change_password).pack(side=tk.RIGHT, padx=4)
        ttk.Button(top, text="退出登录", command=self.logout).pack(side=tk.RIGHT)

        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=8, pady=8)

        if self.is_admin:
            page_defs = [
                ("学生管理", lambda parent: StudentPage(parent, current_user)),
                ("专业管理", lambda parent: MajorPage(parent)),
                ("专业变更", lambda parent: MajorChangePage(parent, current_user)),
                ("奖惩管理", lambda parent: RewardPage(parent, current_user)),
                ("课程管理", lambda parent: CoursePage(parent)),
                ("成绩管理", lambda parent: GradePage(parent, current_user)),
                ("附件管理", lambda parent: AttachmentPage(parent, current_user)),
                ("统计报表", lambda parent: StatsPage(parent)),
                ("账号管理", lambda parent: UserPage(parent)),
            ]
        else:
            page_defs = [
                ("学生信息", lambda parent: StudentPage(parent, current_user)),
                ("专业变更", lambda parent: MajorChangePage(parent, current_user)),
                ("奖惩记录", lambda parent: RewardPage(parent, current_user)),
                ("成绩查询", lambda parent: GradePage(parent, current_user)),
                ("附件管理", lambda parent: AttachmentPage(parent, current_user)),
            ]

        for title, factory in page_defs:
            page = factory(self.notebook)
            page.pack(fill=tk.BOTH, expand=True)
            self.notebook.add(page, text=title)

    def change_password(self) -> None:
        values = FormDialog.ask(
            self.winfo_toplevel(),
            "修改密码",
            [
                ("old_pwd", "原密码", lambda f: entry(f)),
                ("new_pwd", "新密码", lambda f: entry(f)),
                ("confirm_pwd", "确认新密码", lambda f: entry(f)),
            ],
        )
        if not values:
            return
        if values["new_pwd"] != values["confirm_pwd"]:
            messagebox.showwarning("错误", "两次输入的新密码不一致", parent=self)
            return
        ok, msg = auth_service.change_password(
            self.current_user["user_id"], values["old_pwd"], values["new_pwd"]
        )
        if ok:
            messagebox.showinfo("成功", msg, parent=self)
        else:
            messagebox.showwarning("失败", msg, parent=self)

    def logout(self) -> None:
        self.destroy()
        self.on_logout()
