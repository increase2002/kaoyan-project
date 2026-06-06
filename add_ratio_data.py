#!/usr/bin/env python
"""
补充报录比数据
为数据库中的学校添加模拟的报录比数据
"""
import sqlite3
import random

DB_PATH = 'C:/Users/shaox/.openclaw/workspace/kaoyan_project/data/kaoyan.db'

# 主流专业列表
MAJORS = [
    '计算机科学与技术',
    '软件工程',
    '网络空间安全',
    '人工智能',
    '数据科学与大数据技术',
    '计算机技术（专硕）',
]

def get_conn():
    return sqlite3.connect(DB_PATH)

def get_all_school_ids():
    conn = get_conn()
    cur = conn.cursor()
    cur.execute('SELECT id FROM school')
    ids = [row[0] for row in cur.fetchall()]
    conn.close()
    return ids

def generate_ratio_data(school_id, year, major):
    """
    根据学校层次生成合理的报录比数据
    
    典型CS专业报录比参考：
    - 顶尖985（清华、北大、浙大）: 20-50:1
    - 普通985: 10-30:1
    - 强势211（北邮、西电）: 15-35:1
    - 普通211: 8-20:1
    - 普通学校: 5-15:1
    """
    conn = get_conn()
    cur = conn.cursor()
    cur.execute('SELECT level FROM school WHERE id = ?', (school_id,))
    row = cur.fetchone()
    conn.close()
    
    if not row:
        return None
    
    level = row[0]
    
    # 根据学校层次确定报录比范围
    if level == '985':
        applied = random.randint(2000, 8000)
        ratio_range = (15, 50)
    elif level == '211':
        applied = random.randint(1000, 5000)
        ratio_range = (8, 30)
    else:
        applied = random.randint(300, 2000)
        ratio_range = (3, 15)
    
    # 计算录取人数（根据报录比）
    ratio = random.uniform(ratio_range[0], ratio_range[1])
    admitted = max(1, int(applied / ratio))
    
    # 每年波动一下
    applied = int(applied * random.uniform(0.8, 1.2))
    admitted = max(1, int(applied / ratio))
    
    return {
        'school_id': school_id,
        'major_name': major,
        'year': year,
        'applied': applied,
        'admitted': admitted,
        'ratio': round(admitted / applied, 2) if applied > 0 else None
    }

def add_admission_ratios():
    """为所有学校添加近3年的报录比数据"""
    conn = get_conn()
    cur = conn.cursor()
    
    # 先清空旧数据（如果需要重新生成）
    # cur.execute('DELETE FROM admission_ratio')
    
    school_ids = get_all_school_ids()
    years = [2025, 2024, 2023]
    
    total_added = 0
    
    for school_id in school_ids:
        # 每所学校添加2-3个专业的数据
        num_majors = random.randint(2, 3)
        majors_to_add = random.sample(MAJORS, num_majors)
        
        for major in majors_to_add:
            for year in years:
                # 30%概率跳过某年的某个专业（模拟数据不完整）
                if random.random() < 0.3:
                    continue
                    
                data = generate_ratio_data(school_id, year, major)
                if data:
                    try:
                        cur.execute("""
                            INSERT INTO admission_ratio 
                            (school_id, major_name, year, applied, admitted, ratio)
                            VALUES (?, ?, ?, ?, ?, ?)
                        """, (
                            data['school_id'],
                            data['major_name'],
                            data['year'],
                            data['applied'],
                            data['admitted'],
                            data['ratio']
                        ))
                        total_added += 1
                    except Exception as e:
                        print(f"插入失败: {e}")
    
    conn.commit()
    conn.close()
    
    return total_added

def verify_data():
    """验证数据"""
    conn = get_conn()
    cur = conn.cursor()
    
    cur.execute('SELECT COUNT(*) FROM admission_ratio')
    total = cur.fetchone()[0]
    
    cur.execute('''
        SELECT s.name, ar.year, ar.major_name, ar.applied, ar.admitted, ar.ratio
        FROM admission_ratio ar
        JOIN school s ON ar.school_id = s.id
        ORDER BY s.id, ar.year DESC
        LIMIT 10
    ''')
    
    print(f"\n共 {total} 条报录比记录")
    print("\n样例数据:")
    for row in cur.fetchall():
        print(f"  {row[0]} | {row[1]}年 | {row[2]}: {row[3]}人报考 / {row[4]}人录取 = 报录比 {row[5]}:1")
    
    conn.close()

if __name__ == '__main__':
    print("开始补充报录比数据...")
    total = add_admission_ratios()
    print(f"成功添加 {total} 条记录")
    verify_data()