-- 学籍管理系统 - MySQL 初始化脚本
-- 在 MySQL Workbench 或命令行中执行本文件

DROP DATABASE IF EXISTS student_registry;
CREATE DATABASE student_registry DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE student_registry;

-- ========== 表结构 ==========

CREATE TABLE major (
    major_id    CHAR(6) PRIMARY KEY,
    major_name  VARCHAR(100) NOT NULL,
    department  VARCHAR(100) NOT NULL,
    college     VARCHAR(100)
) ENGINE=InnoDB;

CREATE TABLE student (
    student_id  CHAR(12) PRIMARY KEY,
    name        VARCHAR(50) NOT NULL,
    gender      ENUM('男', '女') NOT NULL,
    birth_date  DATE NOT NULL,
    id_card     CHAR(18) NOT NULL UNIQUE,
    phone       VARCHAR(20),
    email       VARCHAR(100),
    enroll_date DATE NOT NULL,
    status      ENUM('在读', '休学', '退学', '毕业') NOT NULL DEFAULT '在读',
    major_id    CHAR(6) NOT NULL,
    INDEX idx_student_name (name),
    INDEX idx_student_major (major_id),
    CONSTRAINT fk_student_major FOREIGN KEY (major_id) REFERENCES major(major_id)
) ENGINE=InnoDB;

CREATE TABLE sys_user (
    user_id     INT AUTO_INCREMENT PRIMARY KEY,
    username    VARCHAR(50) NOT NULL UNIQUE,
    password    VARCHAR(255) NOT NULL,
    role        ENUM('admin', 'student') NOT NULL,
    student_id  CHAR(12),
    status      TINYINT NOT NULL DEFAULT 1,
    created_at  DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_user_student FOREIGN KEY (student_id) REFERENCES student(student_id)
) ENGINE=InnoDB;

CREATE TABLE major_change (
    change_id     INT AUTO_INCREMENT PRIMARY KEY,
    student_id    CHAR(12) NOT NULL,
    old_major_id  CHAR(6) NOT NULL,
    new_major_id  CHAR(6) NOT NULL,
    change_date   DATE NOT NULL,
    reason        VARCHAR(500),
    operator_id   INT,
    INDEX idx_change_student (student_id),
    CONSTRAINT fk_change_student FOREIGN KEY (student_id) REFERENCES student(student_id),
    CONSTRAINT fk_change_old_major FOREIGN KEY (old_major_id) REFERENCES major(major_id),
    CONSTRAINT fk_change_new_major FOREIGN KEY (new_major_id) REFERENCES major(major_id),
    CONSTRAINT fk_change_operator FOREIGN KEY (operator_id) REFERENCES sys_user(user_id)
) ENGINE=InnoDB;

CREATE TABLE reward_punish (
    record_id   INT AUTO_INCREMENT PRIMARY KEY,
    student_id  CHAR(12) NOT NULL,
    rp_type     ENUM('reward', 'punishment') NOT NULL,
    level       VARCHAR(50) NOT NULL,
    title       VARCHAR(200) NOT NULL,
    reason      TEXT,
    record_date DATE NOT NULL,
    doc_no      VARCHAR(50),
    INDEX idx_rp_student (student_id),
    CONSTRAINT fk_rp_student FOREIGN KEY (student_id) REFERENCES student(student_id)
) ENGINE=InnoDB;

CREATE TABLE course (
    course_id    CHAR(8) PRIMARY KEY,
    course_name  VARCHAR(100) NOT NULL,
    credit       DECIMAL(3,1) NOT NULL,
    hours        INT NOT NULL,
    department   VARCHAR(100),
    CONSTRAINT chk_course_credit CHECK (credit > 0)
) ENGINE=InnoDB;

CREATE TABLE grade (
    grade_id    INT AUTO_INCREMENT PRIMARY KEY,
    student_id  CHAR(12) NOT NULL,
    course_id   CHAR(8) NOT NULL,
    semester    VARCHAR(20) NOT NULL,
    score       DECIMAL(5,2),
    UNIQUE KEY uk_grade (student_id, course_id, semester),
    INDEX idx_grade_student (student_id),
    INDEX idx_grade_course (course_id),
    CONSTRAINT fk_grade_student FOREIGN KEY (student_id) REFERENCES student(student_id),
    CONSTRAINT fk_grade_course FOREIGN KEY (course_id) REFERENCES course(course_id),
    CONSTRAINT chk_grade_score CHECK (score IS NULL OR (score >= 0 AND score <= 100))
) ENGINE=InnoDB;

CREATE TABLE attachment (
    attachment_id INT AUTO_INCREMENT PRIMARY KEY,
    entity_type   ENUM('student', 'reward_punish', 'course') NOT NULL,
    entity_id     VARCHAR(50) NOT NULL,
    file_name     VARCHAR(255) NOT NULL,
    file_path     VARCHAR(500) NOT NULL,
    file_type     ENUM('image', 'video', 'document') NOT NULL,
    file_size     INT,
    upload_time   DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    uploader_id   INT,
    INDEX idx_attachment_entity (entity_type, entity_id),
    CONSTRAINT fk_attachment_uploader FOREIGN KEY (uploader_id) REFERENCES sys_user(user_id)
) ENGINE=InnoDB;

-- ========== 函数：计算学生平均绩点 GPA（满分 4.3） ==========
-- 对照规则（国内高校常见 4.3 制）：
--   90~100 分：绩点 4.0~4.3 线性插值（100=4.3，90=4.0）
--   85~89：3.7 | 82~84：3.3 | 78~81：3.0 | 75~77：2.7
--   72~74：2.3 | 68~71：2.0 | 64~67：1.5 | 60~63：1.0 | <60：0
-- 加权平均：SUM(课程绩点 × 学分) / SUM(学分)

DROP FUNCTION IF EXISTS fn_calc_gpa;
DELIMITER $$
CREATE FUNCTION fn_calc_gpa(p_student_id CHAR(12))
RETURNS DECIMAL(4,2)
READS SQL DATA
DETERMINISTIC
BEGIN
    DECLARE v_gpa DECIMAL(4,2);

    SELECT ROUND(
        SUM(
            CASE
                WHEN g.score >= 90 THEN (4.0 + (g.score - 90) * 0.03) * c.credit
                WHEN g.score >= 85 THEN 3.7 * c.credit
                WHEN g.score >= 82 THEN 3.3 * c.credit
                WHEN g.score >= 78 THEN 3.0 * c.credit
                WHEN g.score >= 75 THEN 2.7 * c.credit
                WHEN g.score >= 72 THEN 2.3 * c.credit
                WHEN g.score >= 68 THEN 2.0 * c.credit
                WHEN g.score >= 64 THEN 1.5 * c.credit
                WHEN g.score >= 60 THEN 1.0 * c.credit
                ELSE 0
            END
        ) / NULLIF(SUM(c.credit), 0),
        2
    ) INTO v_gpa
    FROM grade g
    JOIN course c ON g.course_id = c.course_id
    WHERE g.student_id = p_student_id AND g.score IS NOT NULL;

    RETURN IFNULL(v_gpa, 0.00);
END$$
DELIMITER ;

-- ========== 触发器：专业变更后更新学生当前专业 ==========

DROP TRIGGER IF EXISTS trg_after_major_change_insert;
DELIMITER $$
CREATE TRIGGER trg_after_major_change_insert
AFTER INSERT ON major_change
FOR EACH ROW
BEGIN
    UPDATE student
    SET major_id = NEW.new_major_id
    WHERE student_id = NEW.student_id;
END$$
DELIMITER ;

-- ========== 触发器：成绩插入/更新前校验 ==========

DROP TRIGGER IF EXISTS trg_grade_before_insert;
DELIMITER $$
CREATE TRIGGER trg_grade_before_insert
BEFORE INSERT ON grade
FOR EACH ROW
BEGIN
    IF NEW.score IS NOT NULL AND (NEW.score < 0 OR NEW.score > 100) THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = '成绩必须在 0~100 之间';
    END IF;
END$$
DELIMITER ;

DROP TRIGGER IF EXISTS trg_grade_before_update;
DELIMITER $$
CREATE TRIGGER trg_grade_before_update
BEFORE UPDATE ON grade
FOR EACH ROW
BEGIN
    IF NEW.score IS NOT NULL AND (NEW.score < 0 OR NEW.score > 100) THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = '成绩必须在 0~100 之间';
    END IF;
END$$
DELIMITER ;

-- ========== 存储过程：专业变更（事务） ==========

DROP PROCEDURE IF EXISTS sp_transfer_major;
DELIMITER $$
CREATE PROCEDURE sp_transfer_major(
    IN p_student_id   CHAR(12),
    IN p_new_major_id CHAR(6),
    IN p_change_date  DATE,
    IN p_reason       VARCHAR(500),
    IN p_operator_id  INT,
    OUT p_result        VARCHAR(200)
)
BEGIN
    DECLARE v_old_major CHAR(6);

    DECLARE EXIT HANDLER FOR SQLEXCEPTION
    BEGIN
        ROLLBACK;
        SET p_result = '专业变更失败，已回滚';
    END;

    START TRANSACTION;

    SELECT major_id INTO v_old_major
    FROM student
    WHERE student_id = p_student_id
    FOR UPDATE;

    IF v_old_major IS NULL THEN
        SET p_result = '学号不存在';
        ROLLBACK;
    ELSEIF v_old_major = p_new_major_id THEN
        SET p_result = '新专业与原专业相同';
        ROLLBACK;
    ELSE
        INSERT INTO major_change (student_id, old_major_id, new_major_id, change_date, reason, operator_id)
        VALUES (p_student_id, v_old_major, p_new_major_id, p_change_date, p_reason, p_operator_id);
        COMMIT;
        SET p_result = '专业变更成功';
    END IF;
END$$
DELIMITER ;

-- ========== 存储过程：批量导入成绩（事务） ==========

DROP PROCEDURE IF EXISTS sp_batch_import_grades;
DELIMITER $$
CREATE PROCEDURE sp_batch_import_grades(
    IN p_json TEXT,
    OUT p_result VARCHAR(200)
)
BEGIN
    DECLARE v_count INT DEFAULT 0;
    DECLARE v_idx INT DEFAULT 0;
    DECLARE v_len INT;
    DECLARE v_item JSON;
    DECLARE v_student CHAR(12);
    DECLARE v_course CHAR(8);
    DECLARE v_semester VARCHAR(20);
    DECLARE v_score DECIMAL(5,2);

    DECLARE EXIT HANDLER FOR SQLEXCEPTION
    BEGIN
        ROLLBACK;
        SET p_result = '批量导入失败，已全部回滚';
    END;

    START TRANSACTION;

    SET v_len = JSON_LENGTH(p_json);
    WHILE v_idx < v_len DO
        SET v_item = JSON_EXTRACT(p_json, CONCAT('$[', v_idx, ']'));
        SET v_student = JSON_UNQUOTE(JSON_EXTRACT(v_item, '$.student_id'));
        SET v_course = JSON_UNQUOTE(JSON_EXTRACT(v_item, '$.course_id'));
        SET v_semester = JSON_UNQUOTE(JSON_EXTRACT(v_item, '$.semester'));
        SET v_score = JSON_EXTRACT(v_item, '$.score');

        INSERT INTO grade (student_id, course_id, semester, score)
        VALUES (v_student, v_course, v_semester, v_score)
        ON DUPLICATE KEY UPDATE score = v_score;

        SET v_idx = v_idx + 1;
        SET v_count = v_count + 1;
    END WHILE;

    COMMIT;
    SET p_result = CONCAT('成功导入 ', v_count, ' 条成绩');
END$$
DELIMITER ;

-- ========== 种子数据 ==========

INSERT INTO major (major_id, major_name, department, college) VALUES
('CS0001', '计算机科学与技术', '计算机学院', '信息学部'),
('SE0001', '软件工程', '计算机学院', '信息学部'),
('EE0001', '电子信息工程', '电子工程系', '信息学部');

INSERT INTO student (student_id, name, gender, birth_date, id_card, phone, email, enroll_date, status, major_id) VALUES
('2021001001', '张三', '男', '2003-05-12', '110101200305120011', '13800000001', 'zhangsan@stu.edu.cn', '2021-09-01', '在读', 'CS0001'),
('2021001002', '李四', '女', '2003-08-20', '110101200308200022', '13800000002', 'lisi@stu.edu.cn', '2021-09-01', '在读', 'SE0001'),
('2022001001', '王五', '男', '2004-02-03', '110101200402030033', '13800000003', 'wangwu@stu.edu.cn', '2022-09-01', '在读', 'EE0001');

-- 密码: admin123 / 123456 (SHA256)
INSERT INTO sys_user (username, password, role, student_id, status) VALUES
('admin', '240be518fabd2724ddb6f04eeb1da5967448d7e831c08c8fa822809f74c720a9', 'admin', NULL, 1),
('student01', '8d969eef6ecad3c29a3a629280e686cf0c3f5d5a86aff3ca12020c923adc6c92', 'student', '2021001001', 1),
('student02', '8d969eef6ecad3c29a3a629280e686cf0c3f5d5a86aff3ca12020c923adc6c92', 'student', '2021001002', 1);

INSERT INTO course (course_id, course_name, credit, hours, department) VALUES
('CS10001', '数据库系统', 3.0, 48, '计算机学院'),
('CS10002', '操作系统', 3.5, 56, '计算机学院'),
('MA10001', '高等数学', 4.0, 64, '数学学院');

INSERT INTO grade (student_id, course_id, semester, score) VALUES
('2021001001', 'CS10001', '2025-2026-1', 92.00),
('2021001001', 'CS10002', '2025-2026-1', 85.50),
('2021001001', 'MA10001', '2025-2026-1', 78.00),
('2021001002', 'CS10001', '2025-2026-1', 88.00);

INSERT INTO reward_punish (student_id, rp_type, level, title, reason, record_date, doc_no) VALUES
('2021001001', 'reward', '校级', '三好学生', '2025年度表现优秀', '2025-12-01', 'XJ2025001'),
('2021001002', 'punishment', '院级', '警告处分', '考试违纪', '2025-11-15', 'CF2025002');

SELECT '数据库初始化完成' AS message;
SELECT fn_calc_gpa('2021001001') AS sample_gpa;
