"""业务服务层。"""

from __future__ import annotations

import json
import os
from typing import Any

from backend.db import copy_attachment, db, detect_file_type, hash_password


class AuthService:
    def login(self, username: str, password: str) -> dict | None:
        row = db.fetchone(
            """
            SELECT user_id, username, role, student_id, status
            FROM sys_user
            WHERE username = %s AND password = %s
            """,
            (username, hash_password(password)),
        )
        if not row or row["status"] != 1:
            return None
        return row

    def change_password(self, user_id: int, old_pwd: str, new_pwd: str) -> tuple[bool, str]:
        row = db.fetchone("SELECT password FROM sys_user WHERE user_id = %s", (user_id,))
        if not row:
            return False, "用户不存在"
        if row["password"] != hash_password(old_pwd):
            return False, "原密码错误"
        db.execute(
            "UPDATE sys_user SET password = %s WHERE user_id = %s",
            (hash_password(new_pwd), user_id),
        )
        return True, "密码修改成功"

    def list_users(self) -> list[dict]:
        return db.fetchall(
            """
            SELECT u.user_id, u.username, u.role, u.student_id, u.status, u.created_at, s.name AS student_name
            FROM sys_user u
            LEFT JOIN student s ON u.student_id = s.student_id
            ORDER BY u.user_id
            """
        )

    def create_user(self, username: str, password: str, role: str, student_id: str | None) -> tuple[bool, str]:
        try:
            db.execute(
                """
                INSERT INTO sys_user (username, password, role, student_id, status)
                VALUES (%s, %s, %s, %s, 1)
                """,
                (username, hash_password(password), role, student_id or None),
            )
            return True, "账号创建成功"
        except Exception as exc:
            return False, str(exc)

    def set_user_status(self, user_id: int, status: int) -> None:
        db.execute("UPDATE sys_user SET status = %s WHERE user_id = %s", (status, user_id))


class StudentService:
    def search(
        self,
        keyword: str = "",
        major_id: str = "",
        status: str = "",
        student_id: str = "",
    ) -> list[dict]:
        sql = """
            SELECT s.*, m.major_name, m.department, fn_calc_gpa(s.student_id) AS gpa
            FROM student s
            JOIN major m ON s.major_id = m.major_id
            WHERE 1=1
        """
        params: list[Any] = []
        if student_id:
            sql += " AND s.student_id = %s"
            params.append(student_id)
        if keyword:
            sql += " AND (s.student_id LIKE %s OR s.name LIKE %s)"
            params.extend([f"%{keyword}%", f"%{keyword}%"])
        if major_id:
            sql += " AND s.major_id = %s"
            params.append(major_id)
        if status:
            sql += " AND s.status = %s"
            params.append(status)
        sql += " ORDER BY s.student_id"
        return db.fetchall(sql, params)

    def get(self, student_id: str) -> dict | None:
        return db.fetchone(
            """
            SELECT s.*, m.major_name, m.department, fn_calc_gpa(s.student_id) AS gpa
            FROM student s
            JOIN major m ON s.major_id = m.major_id
            WHERE s.student_id = %s
            """,
            (student_id,),
        )

    def create(self, data: dict) -> tuple[bool, str]:
        try:
            db.execute(
                """
                INSERT INTO student
                (student_id, name, gender, birth_date, id_card, phone, email, enroll_date, status, major_id)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                """,
                (
                    data["student_id"], data["name"], data["gender"], data["birth_date"],
                    data["id_card"], data.get("phone"), data.get("email"),
                    data["enroll_date"], data.get("status", "在读"), data["major_id"],
                ),
            )
            return True, "学生添加成功"
        except Exception as exc:
            return False, str(exc)

    def update(self, student_id: str, data: dict, admin: bool = True) -> tuple[bool, str]:
        try:
            if admin:
                db.execute(
                    """
                    UPDATE student SET name=%s, gender=%s, birth_date=%s, id_card=%s,
                    phone=%s, email=%s, enroll_date=%s, status=%s, major_id=%s
                    WHERE student_id=%s
                    """,
                    (
                        data["name"], data["gender"], data["birth_date"], data["id_card"],
                        data.get("phone"), data.get("email"), data["enroll_date"],
                        data["status"], data["major_id"], student_id,
                    ),
                )
            else:
                db.execute(
                    "UPDATE student SET phone=%s, email=%s WHERE student_id=%s",
                    (data.get("phone"), data.get("email"), student_id),
                )
            return True, "学生信息更新成功"
        except Exception as exc:
            return False, str(exc)

    def delete(self, student_id: str) -> tuple[bool, str]:
        try:
            db.execute("UPDATE student SET status='退学' WHERE student_id=%s", (student_id,))
            return True, "已标记为退学"
        except Exception as exc:
            return False, str(exc)


class MajorService:
    def list_all(self) -> list[dict]:
        return db.fetchall("SELECT * FROM major ORDER BY major_id")

    def create(self, data: dict) -> tuple[bool, str]:
        try:
            db.execute(
                "INSERT INTO major (major_id, major_name, department, college) VALUES (%s,%s,%s,%s)",
                (data["major_id"], data["major_name"], data["department"], data.get("college")),
            )
            return True, "专业添加成功"
        except Exception as exc:
            return False, str(exc)

    def update(self, major_id: str, data: dict) -> tuple[bool, str]:
        try:
            db.execute(
                "UPDATE major SET major_name=%s, department=%s, college=%s WHERE major_id=%s",
                (data["major_name"], data["department"], data.get("college"), major_id),
            )
            return True, "专业更新成功"
        except Exception as exc:
            return False, str(exc)

    def delete(self, major_id: str) -> tuple[bool, str]:
        cnt = db.fetchone("SELECT COUNT(*) AS c FROM student WHERE major_id=%s", (major_id,))
        if cnt and cnt["c"] > 0:
            return False, "该专业下仍有学生，无法删除"
        try:
            db.execute("DELETE FROM major WHERE major_id=%s", (major_id,))
            return True, "专业删除成功"
        except Exception as exc:
            return False, str(exc)


class MajorChangeService:
    def transfer(self, student_id: str, new_major_id: str, change_date: str, reason: str, operator_id: int) -> tuple[bool, str]:
        with db.connection() as conn:
            with conn.cursor() as cur:
                cur.callproc(
                    "sp_transfer_major",
                    [student_id, new_major_id, change_date, reason, operator_id, ""],
                )
                cur.execute("SELECT @_sp_transfer_major_5 AS result")
                row = cur.fetchone()
                result = row["result"] if row else "未知结果"
                success = "成功" in result
                return success, result

    def search(self, student_id: str = "") -> list[dict]:
        sql = """
            SELECT mc.*, s.name AS student_name,
                   om.major_name AS old_major_name, nm.major_name AS new_major_name,
                   u.username AS operator_name
            FROM major_change mc
            JOIN student s ON mc.student_id = s.student_id
            JOIN major om ON mc.old_major_id = om.major_id
            JOIN major nm ON mc.new_major_id = nm.major_id
            LEFT JOIN sys_user u ON mc.operator_id = u.user_id
            WHERE 1=1
        """
        params: list[Any] = []
        if student_id:
            sql += " AND mc.student_id = %s"
            params.append(student_id)
        sql += " ORDER BY mc.change_date DESC, mc.change_id DESC"
        return db.fetchall(sql, params)


class RewardPunishService:
    def search(self, student_id: str = "", rp_type: str = "") -> list[dict]:
        sql = """
            SELECT rp.*, s.name AS student_name
            FROM reward_punish rp
            JOIN student s ON rp.student_id = s.student_id
            WHERE 1=1
        """
        params: list[Any] = []
        if student_id:
            sql += " AND rp.student_id = %s"
            params.append(student_id)
        if rp_type:
            sql += " AND rp.rp_type = %s"
            params.append(rp_type)
        sql += " ORDER BY rp.record_date DESC"
        return db.fetchall(sql, params)

    def create(self, data: dict) -> tuple[bool, str]:
        try:
            db.execute(
                """
                INSERT INTO reward_punish
                (student_id, rp_type, level, title, reason, record_date, doc_no)
                VALUES (%s,%s,%s,%s,%s,%s,%s)
                """,
                (
                    data["student_id"], data["rp_type"], data["level"], data["title"],
                    data.get("reason"), data["record_date"], data.get("doc_no"),
                ),
            )
            return True, "奖惩记录添加成功"
        except Exception as exc:
            return False, str(exc)

    def update(self, record_id: int, data: dict) -> tuple[bool, str]:
        try:
            db.execute(
                """
                UPDATE reward_punish
                SET student_id=%s, rp_type=%s, level=%s, title=%s, reason=%s, record_date=%s, doc_no=%s
                WHERE record_id=%s
                """,
                (
                    data["student_id"], data["rp_type"], data["level"], data["title"],
                    data.get("reason"), data["record_date"], data.get("doc_no"), record_id,
                ),
            )
            return True, "奖惩记录更新成功"
        except Exception as exc:
            return False, str(exc)

    def delete(self, record_id: int) -> tuple[bool, str]:
        try:
            db.execute("DELETE FROM reward_punish WHERE record_id=%s", (record_id,))
            return True, "奖惩记录已删除"
        except Exception as exc:
            return False, str(exc)


class CourseService:
    def search(self, keyword: str = "") -> list[dict]:
        sql = "SELECT * FROM course WHERE 1=1"
        params: list[Any] = []
        if keyword:
            sql += " AND (course_id LIKE %s OR course_name LIKE %s)"
            params.extend([f"%{keyword}%", f"%{keyword}%"])
        sql += " ORDER BY course_id"
        return db.fetchall(sql, params)

    def create(self, data: dict) -> tuple[bool, str]:
        try:
            db.execute(
                "INSERT INTO course (course_id, course_name, credit, hours, department) VALUES (%s,%s,%s,%s,%s)",
                (data["course_id"], data["course_name"], data["credit"], data["hours"], data.get("department")),
            )
            return True, "课程添加成功"
        except Exception as exc:
            return False, str(exc)

    def update(self, course_id: str, data: dict) -> tuple[bool, str]:
        try:
            db.execute(
                "UPDATE course SET course_name=%s, credit=%s, hours=%s, department=%s WHERE course_id=%s",
                (data["course_name"], data["credit"], data["hours"], data.get("department"), course_id),
            )
            return True, "课程更新成功"
        except Exception as exc:
            return False, str(exc)

    def delete(self, course_id: str) -> tuple[bool, str]:
        cnt = db.fetchone("SELECT COUNT(*) AS c FROM grade WHERE course_id=%s", (course_id,))
        if cnt and cnt["c"] > 0:
            return False, "该课程已有成绩记录，无法删除"
        try:
            db.execute("DELETE FROM course WHERE course_id=%s", (course_id,))
            return True, "课程删除成功"
        except Exception as exc:
            return False, str(exc)


class GradeService:
    def search(self, student_id: str = "", course_id: str = "", semester: str = "") -> list[dict]:
        sql = """
            SELECT g.*, s.name AS student_name, c.course_name, c.credit
            FROM grade g
            JOIN student s ON g.student_id = s.student_id
            JOIN course c ON g.course_id = c.course_id
            WHERE 1=1
        """
        params: list[Any] = []
        if student_id:
            sql += " AND g.student_id = %s"
            params.append(student_id)
        if course_id:
            sql += " AND g.course_id = %s"
            params.append(course_id)
        if semester:
            sql += " AND g.semester = %s"
            params.append(semester)
        sql += " ORDER BY g.semester DESC, g.student_id"
        return db.fetchall(sql, params)

    def save(self, data: dict) -> tuple[bool, str]:
        try:
            db.execute(
                """
                INSERT INTO grade (student_id, course_id, semester, score)
                VALUES (%s,%s,%s,%s)
                ON DUPLICATE KEY UPDATE score = VALUES(score)
                """,
                (data["student_id"], data["course_id"], data["semester"], data["score"]),
            )
            return True, "成绩保存成功"
        except Exception as exc:
            return False, str(exc)

    def delete(self, grade_id: int) -> tuple[bool, str]:
        try:
            db.execute("DELETE FROM grade WHERE grade_id=%s", (grade_id,))
            return True, "成绩删除成功"
        except Exception as exc:
            return False, str(exc)

    def batch_import(self, rows: list[dict]) -> tuple[bool, str]:
        payload = json.dumps(rows, ensure_ascii=False)
        with db.connection() as conn:
            with conn.cursor() as cur:
                cur.callproc("sp_batch_import_grades", [payload, ""])
                cur.execute("SELECT @_sp_batch_import_grades_1 AS result")
                row = cur.fetchone()
                result = row["result"] if row else "未知结果"
                return "成功" in result, result

    def course_stats(self, course_id: str, semester: str) -> dict | None:
        return db.fetchone(
            """
            SELECT COUNT(*) AS total_count,
                   ROUND(AVG(score), 2) AS avg_score,
                   SUM(CASE WHEN score >= 60 THEN 1 ELSE 0 END) AS pass_count
            FROM grade
            WHERE course_id = %s AND semester = %s AND score IS NOT NULL
            """,
            (course_id, semester),
        )

    def get_gpa(self, student_id: str) -> float:
        row = db.fetchone("SELECT fn_calc_gpa(%s) AS gpa", (student_id,))
        return float(row["gpa"]) if row else 0.0


class AttachmentService:
    def search(self, entity_type: str = "", entity_id: str = "") -> list[dict]:
        sql = """
            SELECT a.*, u.username AS uploader_name
            FROM attachment a
            LEFT JOIN sys_user u ON a.uploader_id = u.user_id
            WHERE 1=1
        """
        params: list[Any] = []
        if entity_type:
            sql += " AND a.entity_type = %s"
            params.append(entity_type)
        if entity_id:
            sql += " AND a.entity_id = %s"
            params.append(entity_id)
        sql += " ORDER BY a.upload_time DESC"
        return db.fetchall(sql, params)

    def upload(self, src_path: str, entity_type: str, entity_id: str, uploader_id: int) -> tuple[bool, str]:
        try:
            file_name, file_path, file_size = copy_attachment(src_path, entity_type, entity_id)
            file_type = detect_file_type(file_name)
            db.execute(
                """
                INSERT INTO attachment
                (entity_type, entity_id, file_name, file_path, file_type, file_size, uploader_id)
                VALUES (%s,%s,%s,%s,%s,%s,%s)
                """,
                (entity_type, entity_id, file_name, file_path, file_type, file_size, uploader_id),
            )
            return True, "附件上传成功"
        except Exception as exc:
            return False, str(exc)

    def delete(self, attachment_id: int) -> tuple[bool, str]:
        row = db.fetchone("SELECT file_path FROM attachment WHERE attachment_id=%s", (attachment_id,))
        if not row:
            return False, "附件不存在"
        try:
            db.execute("DELETE FROM attachment WHERE attachment_id=%s", (attachment_id,))
            if row["file_path"] and os.path.exists(row["file_path"]):
                os.remove(row["file_path"])
            return True, "附件删除成功"
        except Exception as exc:
            return False, str(exc)


class StatsService:
    def major_student_count(self) -> list[dict]:
        return db.fetchall(
            """
            SELECT m.major_id, m.major_name, m.department, COUNT(s.student_id) AS student_count
            FROM major m
            LEFT JOIN student s ON m.major_id = s.major_id AND s.status = '在读'
            GROUP BY m.major_id, m.major_name, m.department
            ORDER BY student_count DESC
            """
        )

    def reward_punish_summary(self) -> list[dict]:
        return db.fetchall(
            """
            SELECT rp_type,
                   COUNT(*) AS total_count,
                   SUM(CASE WHEN YEAR(record_date)=YEAR(CURDATE()) THEN 1 ELSE 0 END) AS this_year_count
            FROM reward_punish
            GROUP BY rp_type
            """
        )


auth_service = AuthService()
student_service = StudentService()
major_service = MajorService()
major_change_service = MajorChangeService()
reward_punish_service = RewardPunishService()
course_service = CourseService()
grade_service = GradeService()
attachment_service = AttachmentService()
stats_service = StatsService()
