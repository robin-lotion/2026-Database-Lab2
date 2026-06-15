"""学籍管理系统入口。"""

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk

from backend.db import db, ensure_attachment_dir
from ui.font_config import setup_ui
from ui.login_window import LoginWindow
from ui.main_window import MainWindow


class AppController:
    def __init__(self) -> None:
        self.root = tk.Tk()
        self.root.title("学籍管理系统")
        self.root.geometry("1100x720")
        setup_ui(self.root)
        ensure_attachment_dir()
        self.container = ttk.Frame(self.root)
        self.container.pack(fill=tk.BOTH, expand=True)
        self.main: MainWindow | None = None

    def start(self) -> int:
        if not self._check_db():
            return 1
        self.show_login()
        self.root.mainloop()
        return 0

    def _check_db(self) -> bool:
        try:
            db.fetchone("SELECT 1 AS ok")
            return True
        except Exception as exc:
            messagebox.showerror(
                "数据库连接失败",
                "无法连接 MySQL，请先检查 config.py 中的账号密码，并在 MySQL 中执行 sql/init.sql。\n\n"
                f"错误信息: {exc}",
            )
            return False

    def clear_container(self) -> None:
        for child in self.container.winfo_children():
            child.destroy()

    def show_login(self) -> None:
        self.clear_container()
        LoginWindow(self.root, self.on_login)

    def on_login(self, user: dict) -> None:
        self.clear_container()
        self.main = MainWindow(self.root, user, self.show_login)


def main() -> None:
    controller = AppController()
    raise SystemExit(controller.start())


if __name__ == "__main__":
    main()
