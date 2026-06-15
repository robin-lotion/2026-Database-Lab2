"""各功能页面（Tkinter）。"""

from __future__ import annotations

import csv
import os
import tkinter as tk
from tkinter import filedialog, ttk

from backend.services import (
    attachment_service,
    auth_service,
    course_service,
    grade_service,
    major_change_service,
    major_service,
    reward_punish_service,
    stats_service,
    student_service,
)
from ui.widgets.common import BasePage, confirm, info, warn
from ui.widgets.form_dialog import FormDialog, combo, date_entry, entry, text_area


class StudentPage(BasePage):
    def __init__(self, parent, current_user: dict) -> None:
        super().__init__(parent, "学生信息管理")
        self.current_user = current_user
        self.is_admin = current_user["role"] == "admin"

        if self.is_admin:
            row = ttk.Frame(self.extra_frame)
            row.pack(fill=tk.X)
            self.keyword = entry(row)
            self.major_filter = combo(row, [""] + [m["major_id"] for m in major_service.list_all()], editable=True)
            self.status_filter = combo(row, ["", "在读", "休学", "退学", "毕业"], editable=True)
            ttk.Label(row, text="关键字").pack(side=tk.LEFT)
            self.keyword.pack(side=tk.LEFT, padx=4)
            ttk.Label(row, text="专业").pack(side=tk.LEFT)
            self.major_filter.pack(side=tk.LEFT, padx=4)
            ttk.Label(row, text="状态").pack(side=tk.LEFT)
            self.status_filter.pack(side=tk.LEFT, padx=4)
            ttk.Button(row, text="查询", command=self.reload).pack(side=tk.LEFT, padx=4)
        else:
            self.keyword = None
            self.major_filter = None
            self.status_filter = None

        if self.is_admin:
            self.add_button("新增", self.add)
            self.add_button("编辑", self.edit)
            self.add_button("退学", self.remove)
            self.set_double_click(self.edit)
        else:
            self.add_button("编辑联系方式", self.edit_self)
        self.add_button("刷新", self.reload)
        self.reload()

    def _major_options(self) -> tuple[list[str], str | None]:
        majors = major_service.list_all()
        options = [f"{m['major_id']} - {m['major_name']}" for m in majors]
        return options, options[0] if options else None

    def _major_pick(self, data: dict | None) -> str | None:
        if not data:
            return None
        for m in major_service.list_all():
            if m["major_id"] == data.get("major_id"):
                return f"{m['major_id']} - {m['major_name']}"
        return None

    def _student_fields(self, data: dict | None = None) -> dict | None:
        major_options, major_default = self._major_options()
        if data:
            major_default = self._major_pick(data) or major_default

        fields = [
            ("student_id", "学号", lambda f: entry(f, str(data["student_id"]) if data else "", readonly=bool(data))),
            ("name", "姓名", lambda f: entry(f, str(data["name"]) if data else "")),
            ("gender", "性别", lambda f: combo(f, ["男", "女"], default=str(data["gender"]) if data else "男")),
            ("birth_date", "出生日期", lambda f: date_entry(f, str(data["birth_date"]) if data else None)),
            ("id_card", "身份证号", lambda f: entry(f, str(data["id_card"]) if data else "")),
            ("phone", "电话", lambda f: entry(f, str(data.get("phone") or "") if data else "")),
            ("email", "邮箱", lambda f: entry(f, str(data.get("email") or "") if data else "")),
            ("enroll_date", "入学日期", lambda f: date_entry(f, str(data["enroll_date"]) if data else None)),
            (
                "status",
                "状态",
                lambda f: combo(f, ["在读", "休学", "退学", "毕业"], default=str(data["status"]) if data else "在读"),
            ),
            ("major_pick", "专业", lambda f: combo(f, major_options, default=major_default)),
        ]
        return FormDialog.ask(self.winfo_toplevel(), "学生信息", fields)

    def reload(self) -> None:
        sid = self.current_user.get("student_id") if not self.is_admin else ""
        if self.is_admin:
            rows = student_service.search(
                self.keyword.get().strip(),
                self.major_filter.get().strip(),
                self.status_filter.get().strip(),
                "",
            )
        else:
            rows = student_service.search("", "", "", sid or "")
        self.load_table(
            rows,
            [
                ("student_id", "学号"), ("name", "姓名"), ("gender", "性别"),
                ("major_name", "专业"), ("phone", "电话"), ("email", "邮箱"),
                ("status", "状态"), ("gpa", "GPA"),
            ],
        )


    def _parse(self, values: dict) -> dict:
        return {
            **values,
            "major_id": values["major_pick"].split(" - ")[0].strip(),
        }

    def add(self) -> None:
        values = self._student_fields()
        if not values:
            return
        ok, msg = student_service.create(self._parse(values))
        info(self, "提示", msg) if ok else warn(self, "错误", msg)
        self.reload()

    def edit(self) -> None:
        row = self.selected_row()
        if not row:
            return warn(self, "提示", "请先在表格中单击选中一名学生，再点「编辑」\n（也可双击该行直接编辑）")
        values = self._student_fields(row)
        if not values:
            return
        ok, msg = student_service.update(row["student_id"], self._parse(values), admin=True)
        info(self, "提示", msg) if ok else warn(self, "错误", msg)
        self.reload()

    def edit_self(self) -> None:
        sid = self.current_user.get("student_id")
        row = student_service.get(sid)
        if not row:
            return warn(self, "错误", "未找到学生信息")
        values = FormDialog.ask(
            self.winfo_toplevel(),
            "修改联系方式",
            [
                ("phone", "电话", lambda f: entry(f, str(row.get("phone") or ""))),
                ("email", "邮箱", lambda f: entry(f, str(row.get("email") or ""))),
            ],
        )
        if not values:
            return
        ok, msg = student_service.update(sid, values, admin=False)
        info(self, "提示", msg) if ok else warn(self, "错误", msg)
        self.reload()

    def remove(self) -> None:
        row = self.selected_row()
        if not row or not confirm(self, "确认", f"确定将 {row['name']} 标记为退学吗？"):
            return
        ok, msg = student_service.delete(row["student_id"])
        info(self, "提示", msg) if ok else warn(self, "错误", msg)
        self.reload()


class MajorPage(BasePage):
    def __init__(self, parent) -> None:
        super().__init__(parent, "专业管理")
        self.add_button("新增", self.add)
        self.add_button("编辑", self.edit)
        self.add_button("删除", self.remove)
        self.add_button("刷新", self.reload)
        self.reload()

    def reload(self) -> None:
        self.load_table(
            major_service.list_all(),
            [("major_id", "编号"), ("major_name", "名称"), ("department", "院系"), ("college", "学院")],
        )

    def _ask(self, data: dict | None = None) -> dict | None:
        fields = [
            ("major_id", "专业编号", lambda f: entry(f, data["major_id"] if data else "")),
            ("major_name", "专业名称", lambda f: entry(f, data["major_name"] if data else "")),
            ("department", "院系", lambda f: entry(f, data["department"] if data else "")),
            ("college", "学院", lambda f: entry(f, data.get("college", "") if data else "")),
        ]
        return FormDialog.ask(self.winfo_toplevel(), "专业信息", fields)

    def add(self) -> None:
        values = self._ask()
        if not values:
            return
        ok, msg = major_service.create(values)
        info(self, "提示", msg) if ok else warn(self, "错误", msg)
        self.reload()

    def edit(self) -> None:
        row = self.selected_row()
        if not row:
            return warn(self, "提示", "请先选择记录")
        values = self._ask(row)
        if not values:
            return
        ok, msg = major_service.update(row["major_id"], values)
        info(self, "提示", msg) if ok else warn(self, "错误", msg)
        self.reload()

    def remove(self) -> None:
        row = self.selected_row()
        if not row or not confirm(self, "确认", "确定删除该专业吗？"):
            return
        ok, msg = major_service.delete(row["major_id"])
        info(self, "提示", msg) if ok else warn(self, "错误", msg)
        self.reload()


class MajorChangePage(BasePage):
    def __init__(self, parent, current_user: dict) -> None:
        super().__init__(parent, "专业变更")
        self.current_user = current_user
        if current_user["role"] == "admin":
            self.add_button("登记变更", self.transfer)
        self.add_button("刷新", self.reload)
        if current_user["role"] == "admin":
            row = ttk.Frame(self.extra_frame)
            row.pack(fill=tk.X)
            self.student_filter = entry(row)
            ttk.Label(row, text="学号").pack(side=tk.LEFT)
            self.student_filter.pack(side=tk.LEFT, padx=4)
            ttk.Button(row, text="查询", command=self.reload).pack(side=tk.LEFT, padx=4)
        else:
            self.student_filter = None
        self.reload()

    def reload(self) -> None:
        if self.current_user["role"] == "student":
            sid = self.current_user.get("student_id", "")
        else:
            sid = self.student_filter.get().strip() if self.student_filter else ""
        rows = major_change_service.search(sid)
        self.load_table(
            rows,
            [
                ("change_id", "编号"), ("student_id", "学号"), ("student_name", "姓名"),
                ("old_major_name", "原专业"), ("new_major_name", "新专业"),
                ("change_date", "变更日期"), ("reason", "原因"), ("operator_name", "操作人"),
            ],
        )

    def transfer(self) -> None:
        majors = major_service.list_all()
        values = FormDialog.ask(
            self.winfo_toplevel(),
            "专业变更登记",
            [
                ("student_id", "学号", lambda f: entry(f)),
                ("new_major_pick", "新专业", lambda f: combo(f, [f"{m['major_id']} - {m['major_name']}" for m in majors])),
                ("change_date", "变更日期", lambda f: date_entry(f)),
                ("reason", "原因", lambda f: text_area(f)),
            ],
        )
        if not values:
            return
        new_major_id = values["new_major_pick"].split(" - ")[0]
        ok, msg = major_change_service.transfer(
            values["student_id"], new_major_id, values["change_date"], values["reason"], self.current_user["user_id"]
        )
        info(self, "提示", msg) if ok else warn(self, "错误", msg)
        self.reload()


class RewardPage(BasePage):
    def __init__(self, parent, current_user: dict) -> None:
        super().__init__(parent, "奖惩管理")
        self.current_user = current_user
        self.is_admin = current_user["role"] == "admin"
        if self.is_admin:
            self.add_button("新增", self.add)
            self.add_button("编辑", self.edit)
            self.add_button("删除", self.remove)
        self.add_button("刷新", self.reload)
        self.reload()

    def reload(self) -> None:
        sid = self.current_user.get("student_id") if not self.is_admin else ""
        rows = reward_punish_service.search(sid)
        display = []
        for row in rows:
            item = dict(row)
            item["rp_type_display"] = "奖励" if row["rp_type"] == "reward" else "处分"
            display.append(item)
        self._raw_rows = rows
        self.load_table(
            display,
            [
                ("record_id", "编号"), ("student_id", "学号"), ("student_name", "姓名"),
                ("rp_type_display", "类型"), ("level", "级别"), ("title", "标题"),
                ("record_date", "日期"), ("doc_no", "文号"),
            ],
        )

    def selected_row(self) -> dict | None:
        sel = self.tree.selection()
        if not sel:
            return None
        idx = self.tree.index(sel[0])
        if hasattr(self, "_raw_rows") and 0 <= idx < len(self._raw_rows):
            return self._raw_rows[idx]
        return super().selected_row()

    def _ask(self, data: dict | None = None) -> dict | None:
        return FormDialog.ask(
            self.winfo_toplevel(),
            "奖惩记录",
            [
                ("student_id", "学号", lambda f: entry(f, data["student_id"] if data else "")),
                ("rp_type", "类型", lambda f: combo(f, ["reward", "punishment"], default=data["rp_type"] if data else "reward")),
                ("level", "级别", lambda f: entry(f, data["level"] if data else "")),
                ("title", "标题", lambda f: entry(f, data["title"] if data else "")),
                ("reason", "事由", lambda f: text_area(f, default=str(data.get("reason") or "") if data else "")),
                ("record_date", "日期", lambda f: date_entry(f, str(data["record_date"]) if data else None)),
                ("doc_no", "文号", lambda f: entry(f, data.get("doc_no", "") if data else "")),
            ],
        )

    def add(self) -> None:
        values = self._ask()
        if not values:
            return
        ok, msg = reward_punish_service.create(values)
        info(self, "提示", msg) if ok else warn(self, "错误", msg)
        self.reload()

    def edit(self) -> None:
        row = self.selected_row()
        if not row:
            return
        values = self._ask(row)
        if not values:
            return
        ok, msg = reward_punish_service.update(row["record_id"], values)
        info(self, "提示", msg) if ok else warn(self, "错误", msg)
        self.reload()

    def remove(self) -> None:
        row = self.selected_row()
        if not row or not confirm(self, "确认", "确定删除该奖惩记录吗？"):
            return
        ok, msg = reward_punish_service.delete(row["record_id"])
        info(self, "提示", msg) if ok else warn(self, "错误", msg)
        self.reload()


class CoursePage(BasePage):
    def __init__(self, parent) -> None:
        super().__init__(parent, "课程管理")
        self.add_button("新增", self.add)
        self.add_button("编辑", self.edit)
        self.add_button("删除", self.remove)
        self.add_button("刷新", self.reload)
        self.reload()

    def reload(self) -> None:
        self.load_table(
            course_service.search(),
            [("course_id", "课程号"), ("course_name", "课程名"), ("credit", "学分"), ("hours", "学时"), ("department", "院系")],
        )

    def _ask(self, data: dict | None = None) -> dict | None:
        return FormDialog.ask(
            self.winfo_toplevel(),
            "课程信息",
            [
                ("course_id", "课程号", lambda f: entry(f, data["course_id"] if data else "")),
                ("course_name", "课程名", lambda f: entry(f, data["course_name"] if data else "")),
                ("credit", "学分", lambda f: entry(f, str(data["credit"]) if data else "3.0")),
                ("hours", "学时", lambda f: entry(f, str(data["hours"]) if data else "48")),
                ("department", "院系", lambda f: entry(f, data.get("department", "") if data else "")),
            ],
        )

    def add(self) -> None:
        values = self._ask()
        if not values:
            return
        values["credit"] = float(values["credit"])
        values["hours"] = int(values["hours"])
        ok, msg = course_service.create(values)
        info(self, "提示", msg) if ok else warn(self, "错误", msg)
        self.reload()

    def edit(self) -> None:
        row = self.selected_row()
        if not row:
            return
        values = self._ask(row)
        if not values:
            return
        values["credit"] = float(values["credit"])
        values["hours"] = int(values["hours"])
        ok, msg = course_service.update(row["course_id"], values)
        info(self, "提示", msg) if ok else warn(self, "错误", msg)
        self.reload()

    def remove(self) -> None:
        row = self.selected_row()
        if not row or not confirm(self, "确认", "确定删除该课程吗？"):
            return
        ok, msg = course_service.delete(row["course_id"])
        info(self, "提示", msg) if ok else warn(self, "错误", msg)
        self.reload()


class GradePage(BasePage):
    def __init__(self, parent, current_user: dict) -> None:
        super().__init__(parent, "成绩管理")
        self.current_user = current_user
        self.is_admin = current_user["role"] == "admin"
        if self.is_admin:
            self.add_button("录入", self.save_one)
            self.add_button("删除", self.remove)
            self.add_button("批量导入", self.batch_import)
            self.add_button("课程统计", self.stats)
        self.add_button("刷新", self.reload)
        self.reload()

    def reload(self) -> None:
        sid = self.current_user.get("student_id") if not self.is_admin else ""
        rows = grade_service.search(sid)
        self.load_table(
            rows,
            [
                ("grade_id", "编号"), ("student_id", "学号"), ("student_name", "姓名"),
                ("course_id", "课程号"), ("course_name", "课程名"), ("semester", "学期"), ("score", "成绩"),
            ],
        )

    def save_one(self) -> None:
        values = FormDialog.ask(
            self.winfo_toplevel(),
            "录入成绩",
            [
                ("student_id", "学号", lambda f: entry(f)),
                ("course_id", "课程号", lambda f: entry(f)),
                ("semester", "学期", lambda f: entry(f, "2025-2026-1")),
                ("score", "成绩", lambda f: entry(f)),
            ],
        )
        if not values:
            return
        values["score"] = float(values["score"])
        ok, msg = grade_service.save(values)
        info(self, "提示", msg) if ok else warn(self, "错误", msg)
        self.reload()

    def remove(self) -> None:
        row = self.selected_row()
        if not row or not confirm(self, "确认", "确定删除该成绩吗？"):
            return
        ok, msg = grade_service.delete(row["grade_id"])
        info(self, "提示", msg) if ok else warn(self, "错误", msg)
        self.reload()

    def batch_import(self) -> None:
        path = filedialog.askopenfilename(filetypes=[("CSV", "*.csv")])
        if not path:
            return
        rows = []
        with open(path, newline="", encoding="utf-8-sig") as f:
            for item in csv.DictReader(f):
                rows.append(
                    {
                        "student_id": item["student_id"].strip(),
                        "course_id": item["course_id"].strip(),
                        "semester": item["semester"].strip(),
                        "score": float(item["score"]),
                    }
                )
        ok, msg = grade_service.batch_import(rows)
        info(self, "提示", msg) if ok else warn(self, "错误", msg)
        self.reload()

    def stats(self) -> None:
        values = FormDialog.ask(
            self.winfo_toplevel(),
            "课程成绩统计",
            [
                ("course_id", "课程号", lambda f: entry(f, "CS10001")),
                ("semester", "学期", lambda f: entry(f, "2025-2026-1")),
            ],
        )
        if not values:
            return
        stat = grade_service.course_stats(values["course_id"], values["semester"])
        if not stat or stat["total_count"] == 0:
            return warn(self, "统计", "暂无数据")
        pass_rate = round(stat["pass_count"] * 100 / stat["total_count"], 2)
        info(self, "统计结果", f"人数: {stat['total_count']}\n平均分: {stat['avg_score']}\n及格率: {pass_rate}%")


class AttachmentPage(BasePage):
    def __init__(self, parent, current_user: dict) -> None:
        super().__init__(parent, "附件管理")
        self.current_user = current_user
        self.add_button("上传", self.upload)
        self.add_button("打开", self.open_file)
        self.add_button("删除", self.remove)
        self.add_button("刷新", self.reload)
        if current_user["role"] == "admin":
            row = ttk.Frame(self.extra_frame)
            row.pack(fill=tk.X)
            self.type_filter = combo(row, ["", "student", "reward_punish", "course"], editable=True)
            self.entity_filter = entry(row)
            ttk.Label(row, text="类型").pack(side=tk.LEFT)
            self.type_filter.pack(side=tk.LEFT, padx=4)
            ttk.Label(row, text="关联ID").pack(side=tk.LEFT)
            self.entity_filter.pack(side=tk.LEFT, padx=4)
            ttk.Button(row, text="查询", command=self.reload).pack(side=tk.LEFT, padx=4)
        else:
            self.type_filter = None
            self.entity_filter = None
        self.reload()

    def reload(self) -> None:
        if self.current_user["role"] == "student":
            entity_id = self.current_user.get("student_id", "")
            entity_type = "student"
        else:
            entity_type = self.type_filter.get().strip() if self.type_filter else ""
            entity_id = self.entity_filter.get().strip() if self.entity_filter else ""
        rows = attachment_service.search(entity_type, entity_id)
        self.load_table(
            rows,
            [
                ("attachment_id", "编号"), ("entity_type", "类型"), ("entity_id", "关联ID"),
                ("file_name", "文件名"), ("file_type", "文件类型"), ("file_size", "大小"),
                ("upload_time", "上传时间"), ("uploader_name", "上传者"),
            ],
        )

    def upload(self) -> None:
        path = filedialog.askopenfilename()
        if not path:
            return
        values = FormDialog.ask(
            self.winfo_toplevel(),
            "上传附件",
            [
                ("entity_type", "类型", lambda f: combo(f, ["student", "reward_punish", "course"])),
                ("entity_id", "关联ID", lambda f: entry(f, self.current_user.get("student_id", ""))),
            ],
        )
        if not values:
            return
        ok, msg = attachment_service.upload(path, values["entity_type"], values["entity_id"], self.current_user["user_id"])
        info(self, "提示", msg) if ok else warn(self, "错误", msg)
        self.reload()

    def open_file(self) -> None:
        row = self.selected_row()
        if not row:
            return warn(self, "提示", "请先选择附件")
        path = row["file_path"]
        if not os.path.exists(path):
            return warn(self, "错误", "文件不存在")
        os.startfile(path)

    def remove(self) -> None:
        row = self.selected_row()
        if not row or not confirm(self, "确认", "确定删除该附件吗？"):
            return
        ok, msg = attachment_service.delete(row["attachment_id"])
        info(self, "提示", msg) if ok else warn(self, "错误", msg)
        self.reload()


class StatsPage(BasePage):
    def __init__(self, parent) -> None:
        super().__init__(parent, "统计报表")
        self.summary = ttk.Label(self.extra_frame, text="")
        self.summary.pack(anchor=tk.W)
        self.add_button("刷新", self.reload)
        self.reload()

    def reload(self) -> None:
        major_rows = stats_service.major_student_count()
        rp_rows = stats_service.reward_punish_summary()
        self.load_table(
            major_rows,
            [("major_id", "专业编号"), ("major_name", "专业"), ("department", "院系"), ("student_count", "在读人数")],
        )
        text = "奖惩汇总："
        for row in rp_rows:
            label = "奖励" if row["rp_type"] == "reward" else "处分"
            text += f" {label} 总计 {row['total_count']}（今年 {row['this_year_count']}）"
        self.summary.configure(text=text)


class UserPage(BasePage):
    def __init__(self, parent) -> None:
        super().__init__(parent, "账号管理")
        self.add_button("新增", self.add)
        self.add_button("启用/禁用", self.toggle)
        self.add_button("刷新", self.reload)
        self.reload()

    def reload(self) -> None:
        rows = auth_service.list_users()
        display = []
        for row in rows:
            item = dict(row)
            item["role_display"] = "管理员" if row["role"] == "admin" else "学生"
            item["status_display"] = "启用" if row["status"] == 1 else "禁用"
            display.append(item)
        self._raw_rows = rows
        self.load_table(
            display,
            [
                ("user_id", "编号"), ("username", "用户名"), ("role_display", "角色"),
                ("student_id", "学号"), ("student_name", "姓名"), ("status_display", "状态"), ("created_at", "创建时间"),
            ],
        )

    def selected_row(self) -> dict | None:
        sel = self.tree.selection()
        if not sel:
            return None
        idx = self.tree.index(sel[0])
        if hasattr(self, "_raw_rows") and 0 <= idx < len(self._raw_rows):
            return self._raw_rows[idx]
        return super().selected_row()

    def add(self) -> None:
        values = FormDialog.ask(
            self.winfo_toplevel(),
            "创建账号",
            [
                ("username", "用户名", lambda f: entry(f)),
                ("password", "密码", lambda f: entry(f)),
                ("role", "角色", lambda f: combo(f, ["admin", "student"])),
                ("student_id", "学号(学生必填)", lambda f: entry(f)),
            ],
        )
        if not values:
            return
        ok, msg = auth_service.create_user(
            values["username"], values["password"], values["role"], values["student_id"] or None
        )
        info(self, "提示", msg) if ok else warn(self, "错误", msg)
        self.reload()

    def toggle(self) -> None:
        row = self.selected_row()
        if not row:
            return
        new_status = 0 if row["status"] == 1 else 1
        auth_service.set_user_status(row["user_id"], new_status)
        self.reload()
