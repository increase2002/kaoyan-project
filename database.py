"""
数据库初始化和操作
考研择校工具 - kaoyan_project
"""
import sqlite3
import os
from pathlib import Path

DB_PATH = Path(__file__).parent / "data" / "kaoyan.db"
DB_PATH.parent.mkdir(parents=True, exist_ok=True)


def get_conn():
    """获取数据库连接"""
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """初始化数据库表结构"""
    conn = get_conn()
    cursor = conn.cursor()

    # 学校表
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS school (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            code TEXT UNIQUE NOT NULL,
            province TEXT NOT NULL,
            level TEXT NOT NULL CHECK(level IN ('985', '211', '普通')),
            is_cs_famous INTEGER DEFAULT 0,
            is_34ms INTEGER DEFAULT 0,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # 分数线表
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS score_line (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            school_id INTEGER NOT NULL,
            major_name TEXT DEFAULT '计算机科学与技术',
            year INTEGER NOT NULL,
            national_line INTEGER NOT NULL,
            school_line INTEGER,
            highest_score INTEGER,
            lowest_score INTEGER,
            avg_score INTEGER,
            FOREIGN KEY (school_id) REFERENCES school(id)
        )
    """)

    # 报录比表
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS admission_ratio (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            school_id INTEGER NOT NULL,
            major_name TEXT DEFAULT '计算机科学与技术',
            year INTEGER NOT NULL,
            applied INTEGER,
            admitted INTEGER,
            ratio REAL,
            FOREIGN KEY (school_id) REFERENCES school(id)
        )
    """)

    # 就业数据表
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS employment (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            school_id INTEGER NOT NULL,
            major_name TEXT DEFAULT '计算机科学与技术',
            avg_salary INTEGER,
            top_employer TEXT,
            employment_rate REAL,
            FOREIGN KEY (school_id) REFERENCES school(id)
        )
    """)

    # 用户收藏表（后续）
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS favorite (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            school_id INTEGER NOT NULL,
            note TEXT,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (school_id) REFERENCES school(id)
        )
    """)

    conn.commit()
    conn.close()
    print(f"[OK] Database initialized: {DB_PATH}")


def add_school(name: str, code: str, province: str, level: str, 
               is_cs_famous: int = 0, is_34ms: int = 0) -> int:
    """添加学校"""
    conn = get_conn()
    cursor = conn.cursor()
    try:
        cursor.execute("""
            INSERT INTO school (name, code, province, level, is_cs_famous, is_34ms)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (name, code, province, level, is_cs_famous, is_34ms))
        conn.commit()
        school_id = cursor.lastrowid
    except sqlite3.IntegrityError:
        # 学校已存在，获取id
        cursor.execute("SELECT id FROM school WHERE code = ?", (code,))
        row = cursor.fetchone()
        school_id = row['id'] if row else None
    conn.close()
    return school_id


def add_score_line(school_id: int, year: int, national_line: int,
                   school_line: int = None, highest_score: int = None,
                   lowest_score: int = None, avg_score: int = None,
                   major_name: str = "计算机科学与技术"):
    """添加分数线数据"""
    conn = get_conn()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO score_line (school_id, year, major_name, national_line,
                                school_line, highest_score, lowest_score, avg_score)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (school_id, year, major_name, national_line, school_line,
          highest_score, lowest_score, avg_score))
    conn.commit()
    conn.close()


def get_schools(level: str = None, province: str = None, 
                is_cs_famous: int = None) -> list:
    """获取学校列表（带筛选）"""
    conn = get_conn()
    cursor = conn.cursor()
    
    sql = "SELECT * FROM school WHERE 1=1"
    params = []
    
    if level:
        sql += " AND level = ?"
        params.append(level)
    if province:
        sql += " AND province = ?"
        params.append(province)
    if is_cs_famous is not None:
        sql += " AND is_cs_famous = ?"
        params.append(is_cs_famous)
    
    cursor.execute(sql, params)
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]


def get_school_detail(school_id: int) -> dict:
    """获取学校详细信息"""
    conn = get_conn()
    cursor = conn.cursor()
    
    # 学校基本信息
    cursor.execute("SELECT * FROM school WHERE id = ?", (school_id,))
    row = cursor.fetchone()
    school = dict(row) if row else None
    
    if not school:
        conn.close()
        return None
    
    # 分数线
    cursor.execute("""
        SELECT * FROM score_line 
        WHERE school_id = ? 
        ORDER BY year DESC 
        LIMIT 5
    """, (school_id,))
    school['score_lines'] = [dict(row) for row in cursor.fetchall()]
    
    # 报录比
    cursor.execute("""
        SELECT * FROM admission_ratio 
        WHERE school_id = ? 
        ORDER BY year DESC
    """, (school_id,))
    school['admission_ratios'] = [dict(row) for row in cursor.fetchall()]
    
    # 就业数据
    cursor.execute("""
        SELECT * FROM employment 
        WHERE school_id = ?
    """, (school_id,))
    school['employment'] = [dict(row) for row in cursor.fetchall()]
    
    conn.close()
    return school


def get_all_provinces() -> list:
    """获取所有省份"""
    conn = get_conn()
    cursor = conn.cursor()
    cursor.execute("SELECT DISTINCT province FROM school ORDER BY province")
    provinces = [row['province'] for row in cursor.fetchall()]
    conn.close()
    return provinces


def add_admission_ratio(school_id: int, year: int, major_name: str,
                       applied: int, admitted: int) -> int:
    """添加报录比数据"""
    ratio = round(admitted / applied, 2) if applied > 0 else None
    conn = get_conn()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO admission_ratio (school_id, year, major_name, applied, admitted, ratio)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (school_id, year, major_name, applied, admitted, ratio))
    conn.commit()
    aid = cursor.lastrowid
    conn.close()
    return aid


def add_employment(school_id: int, major_name: str,
                   avg_salary: int = None, top_employer: str = None,
                   employment_rate: float = None) -> int:
    """添加就业数据"""
    conn = get_conn()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO employment (school_id, major_name, avg_salary, top_employer, employment_rate)
        VALUES (?, ?, ?, ?, ?)
    """, (school_id, major_name, avg_salary, top_employer, employment_rate))
    conn.commit()
    eid = cursor.lastrowid
    conn.close()
    return eid


def update_school_cs_famous(school_id: int, is_cs_famous: int):
    """更新学校CS强校标记"""
    conn = get_conn()
    cursor = conn.cursor()
    cursor.execute("UPDATE school SET is_cs_famous = ? WHERE id = ?", (is_cs_famous, school_id))
    conn.commit()
    conn.close()


def get_school_count() -> int:
    """获取学校总数"""
    conn = get_conn()
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) as cnt FROM school")
    count = cursor.fetchone()['cnt']
    conn.close()
    return count


def update_school_from_crawl(school_id: int, data: dict):
    """
    更新学校数据（从爬虫采集的数据）
    
    将爬虫采集到的学校信息更新到数据库
    
    Args:
        school_id: 学校ID
        data: 爬虫数据字典，可能包含以下字段：
            - province: 省份
            - level: 层次 (985/211/普通)
            - yzchsi_url: 研招网链接
            - detail_url: 详情页链接
            - cs_rank: CS排名
            - is_34ms: 是否34所自划线
    
    Returns:
        bool: 是否更新成功
    """
    conn = get_conn()
    cursor = conn.cursor()
    
    try:
        update_fields = []
        update_values = []
        
        if data.get("province"):
            update_fields.append("province = ?")
            update_values.append(data["province"])
        
        if data.get("level"):
            if data["level"] in ("985", "211", "普通"):
                update_fields.append("level = ?")
                update_values.append(data["level"])
        
        if data.get("is_cs_famous") is not None:
            update_fields.append("is_cs_famous = ?")
            update_values.append(1 if data["is_cs_famous"] else 0)
        
        if data.get("is_34ms") is not None:
            update_fields.append("is_34ms = ?")
            update_values.append(1 if data["is_34ms"] else 0)
        
        if not update_fields:
            return False
        
        update_sql = f"UPDATE school SET {', '.join(update_fields)} WHERE id = ?"
        update_values.append(school_id)
        
        cursor.execute(update_sql, update_values)
        conn.commit()
        
        return cursor.rowcount > 0
        
    except Exception as e:
        print(f"[DB ERROR] 更新学校数据失败: {e}")
        return False
    finally:
        conn.close()


def add_admission_ratio(school_id: int, year: int, major: str,
                        applied: int, admitted: int) -> int:
    """
    添加报录比数据
    
    Args:
        school_id: 学校ID
        year: 年份
        major: 专业名称
        applied: 报考人数
        admitted: 录取人数
    
    Returns:
        int: 新记录ID，失败返回0
    """
    conn = get_conn()
    cursor = conn.cursor()
    
    ratio = round(admitted / applied, 2) if applied and admitted else None
    
    try:
        cursor.execute("""
            INSERT INTO admission_ratio 
            (school_id, year, major_name, applied, admitted, ratio)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (school_id, year, major, applied, admitted, ratio))
        
        conn.commit()
        return cursor.lastrowid
        
    except Exception as e:
        print(f"[DB ERROR] 添加报录比失败: {e}")
        return 0
    finally:
        conn.close()


def get_admission_ratio(school_id: int, year: int = None, 
                        major: str = None) -> list:
    """
    获取报录比数据
    
    Args:
        school_id: 学校ID
        year: 年份（可选）
        major: 专业名称（可选）
    
    Returns:
        list: 报录比数据列表
    """
    conn = get_conn()
    cursor = conn.cursor()
    
    sql = "SELECT * FROM admission_ratio WHERE school_id = ?"
    params = [school_id]
    
    if year:
        sql += " AND year = ?"
        params.append(year)
    
    if major:
        sql += " AND major_name = ?"
        params.append(major)
    
    sql += " ORDER BY year DESC"
    
    cursor.execute(sql, params)
    rows = cursor.fetchall()
    conn.close()
    
    return [dict(row) for row in rows]


def add_or_update_score_line(school_id: int, year: int, major: str,
                              national_line: int = None,
                              school_line: int = None,
                              highest_score: int = None,
                              lowest_score: int = None,
                              avg_score: int = None) -> int:
    """
    添加或更新分数线数据（如果已存在则更新，不重复插入）
    
    Args:
        school_id: 学校ID
        year: 年份
        major: 专业名称
        national_line: 国家线
        school_line: 校线
        highest_score: 最高分
        lowest_score: 最低分
        avg_score: 平均分
    
    Returns:
        int: 记录ID
    """
    conn = get_conn()
    cursor = conn.cursor()
    
    try:
        cursor.execute("""
            SELECT id FROM score_line 
            WHERE school_id = ? AND year = ? AND major_name = ?
        """, (school_id, year, major))
        
        existing = cursor.fetchone()
        
        if existing:
            cursor.execute("""
                UPDATE score_line SET
                    national_line = COALESCE(?, national_line),
                    school_line = COALESCE(?, school_line),
                    highest_score = COALESCE(?, highest_score),
                    lowest_score = COALESCE(?, lowest_score),
                    avg_score = COALESCE(?, avg_score)
                WHERE id = ?
            """, (national_line, school_line, highest_score, 
                  lowest_score, avg_score, existing["id"]))
            conn.commit()
            return existing["id"]
        else:
            cursor.execute("""
                INSERT INTO score_line 
                (school_id, year, major_name, national_line, school_line,
                 highest_score, lowest_score, avg_score)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (school_id, year, major, national_line, school_line,
                  highest_score, lowest_score, avg_score))
            conn.commit()
            return cursor.lastrowid
            
    except Exception as e:
        print(f"[DB ERROR] 添加/更新分数线失败: {e}")
        return 0
    finally:
        conn.close()


def get_school_ids() -> list:
    """获取所有学校ID列表（用于批量处理）"""
    conn = get_conn()
    cursor = conn.cursor()
    cursor.execute("SELECT id FROM school ORDER BY id")
    ids = [row["id"] for row in cursor.fetchall()]
    conn.close()
    return ids


def is_school_crawled(school_id: int) -> bool:
    """
    检查学校数据是否已采集过（有分数线或报录比数据）
    
    Args:
        school_id: 学校ID
    
    Returns:
        bool: 是否已采集
    """
    conn = get_conn()
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT COUNT(*) as cnt FROM (
            SELECT id FROM score_line WHERE school_id = ?
            UNION ALL
            SELECT id FROM admission_ratio WHERE school_id = ?
        )
    """, (school_id, school_id))
    
    row = cursor.fetchone()
    conn.close()
    
    return row["cnt"] > 0 if row else False


if __name__ == "__main__":
    # 初始化数据库
    init_db()
