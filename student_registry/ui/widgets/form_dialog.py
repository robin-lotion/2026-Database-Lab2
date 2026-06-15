"""表单对话框（Tkinter）。"""

from __future__ import annotations

import tkinter as tk
from collections.abc import Callable
from datetime import date
from tkinter import ttk

WidgetFactory = Callable[[tk.Widget], tk.Widget]


class FormDialog(tk.Toplevel):
    def __init__(self, parent, title: str, fields: list[tuple[str, str, WidgetFactory]]) -> None:
        super().__init__(parent)
        self.title(title)
        self.resizable(True, True)
        self.minsize(420, 320)
        self.result: dict | None = None
        self.widgets: dict[str, tk.Widget] = {}
        self.transient(parent)
        self.grab_set()

        outer = ttk.Frame(self, padding=12)
        outer.pack(fill=tk.BOTH, expand=True)

        canvas = tk.Canvas(outer, highlightthickness=0)
        scroll = ttk.Scrollbar(outer, orient=tk.VERTICAL, command=canvas.yview)
        form = ttk.Frame(canvas)
        form.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=form, anchor="nw")
        canvas.configure(yscrollcommand=scroll.set)
        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scroll.pack(side=tk.RIGHT, fill=tk.Y)

        for i, (key, label, factory) in enumerate(fields):
            ttk.Label(form, text=label).grid(row=i, column=0, sticky=tk.W, pady=4, padx=(0, 8))
            widget = factory(form)
            widget.grid(row=i, column=1, sticky=tk.EW, pady=4)
            self.widgets[key] = widget
        form.columnconfigure(1, weight=1)

        btns = ttk.Frame(self, padding=(12, 0, 12, 12))
        btns.pack(fill=tk.X)
        ttk.Button(btns, text="确定", command=self._ok).pack(side=tk.RIGHT, padx=4)
        ttk.Button(btns, text="取消", command=self._cancel).pack(side=tk.RIGHT)

        self.update_idletasks()
        w = max(form.winfo_reqwidth() + 48, 460)
        h = min(form.winfo_reqheight() + 80, 620)
        self.geometry(f"{w}x{h}")

    def _ok(self) -> None:
        self.result = self.values()
        self.grab_release()
        self.destroy()

    def _cancel(self) -> None:
        self.result = None
        self.grab_release()
        self.destroy()

    def values(self) -> dict:
        out = {}
        for key, widget in self.widgets.items():
            if isinstance(widget, ttk.Entry):
                out[key] = widget.get().strip()
            elif isinstance(widget, ttk.Combobox):
                out[key] = widget.get().strip()
            elif isinstance(widget, tk.Text):
                out[key] = widget.get("1.0", tk.END).strip()
            elif hasattr(widget, "get_value"):
                out[key] = widget.get_value()
        return out

    @staticmethod
    def ask(parent, title: str, fields: list[tuple[str, str, WidgetFactory]]) -> dict | None:
        dlg = FormDialog(parent, title, fields)
        parent.wait_window(dlg)
        return dlg.result


def entry(master, default: str = "", readonly: bool = False) -> ttk.Entry:
    e = ttk.Entry(master, width=32)
    if default:
        e.insert(0, default)
    if readonly:
        e.configure(state="readonly")
    return e


def combo(
    master,
    values: list[str],
    default: str | None = None,
    editable: bool = False,
) -> ttk.Combobox:
    c = ttk.Combobox(master, width=30, values=values)
    c.configure(state="normal" if editable else "readonly")
    pick = default if default is not None else (values[0] if values else "")
    if pick != "":
        c.set(str(pick))
    elif values:
        c.set(values[0])
    return c


def text_area(master, height: int = 4, default: str = "") -> tk.Text:
    t = tk.Text(master, width=32, height=height)
    if default:
        t.insert("1.0", default)
    return t


def date_entry(master, value: str | None = None) -> ttk.Entry:
    e = ttk.Entry(master, width=32)
    e.insert(0, value or date.today().isoformat())
    return e
