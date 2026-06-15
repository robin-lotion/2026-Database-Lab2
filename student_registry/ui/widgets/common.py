"""通用 UI 组件（Tkinter）。"""

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk
from typing import Callable


def info(parent, title: str, text: str) -> None:
    messagebox.showinfo(title, text, parent=parent)


def warn(parent, title: str, text: str) -> None:
    messagebox.showwarning(title, text, parent=parent)


def confirm(parent, title: str, text: str) -> bool:
    return messagebox.askyesno(title, text, parent=parent)


def fill_tree(tree: ttk.Treeview, rows: list[dict], columns: list[tuple[str, str]]) -> None:
    tree.delete(*tree.get_children())
    keys = [c[0] for c in columns]
    tree["columns"] = keys
    tree["show"] = "headings"
    for key, header in columns:
        tree.heading(key, text=header)
        tree.column(key, width=110, stretch=True, anchor="center")
    for row in rows:
        values = []
        for k in keys:
            val = row.get(k, "")
            if val is None:
                val = ""
            else:
                val = str(val)
            values.append(val)
        tree.insert("", tk.END, values=values)


class BasePage(ttk.Frame):
    def __init__(self, parent, title: str) -> None:
        super().__init__(parent)
        self._rows: list[dict] = []
        self.columnconfigure(0, weight=1)
        self.rowconfigure(2, weight=1)

        header = ttk.Frame(self)
        header.grid(row=0, column=0, sticky="ew", padx=8, pady=8)
        ttk.Label(header, text=title, font=("", 14, "bold")).pack(side=tk.LEFT)
        self.btn_frame = ttk.Frame(header)
        self.btn_frame.pack(side=tk.RIGHT)
        self.extra_frame = ttk.Frame(self)
        self.extra_frame.grid(row=1, column=0, sticky="ew", padx=8)

        table_frame = ttk.Frame(self)
        table_frame.grid(row=2, column=0, sticky="nsew", padx=8, pady=8)
        table_frame.columnconfigure(0, weight=1)
        table_frame.rowconfigure(0, weight=1)

        self.tree = ttk.Treeview(table_frame)
        self.tree.grid(row=0, column=0, sticky="nsew")
        scroll = ttk.Scrollbar(table_frame, orient=tk.VERTICAL, command=self.tree.yview)
        scroll.grid(row=0, column=1, sticky="ns")
        self.tree.configure(yscrollcommand=scroll.set)
        self.tree.bind("<Double-1>", self._on_double_click)
        self._on_double_click_handler = None

    def set_double_click(self, callback: Callable) -> None:
        self._on_double_click_handler = callback

    def _on_double_click(self, _event=None) -> None:
        if self._on_double_click_handler:
            self._on_double_click_handler()

    def add_button(self, text: str, callback: Callable) -> ttk.Button:
        btn = ttk.Button(self.btn_frame, text=text, command=callback)
        btn.pack(side=tk.LEFT, padx=4)
        return btn

    def load_table(self, rows: list[dict], columns: list[tuple[str, str]]) -> None:
        self._rows = rows
        fill_tree(self.tree, rows, columns)

    def selected_row(self) -> dict | None:
        sel = self.tree.selection()
        if not sel:
            return None
        idx = self.tree.index(sel[0])
        if 0 <= idx < len(self._rows):
            return self._rows[idx]
        return None
