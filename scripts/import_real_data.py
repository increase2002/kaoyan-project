# -*- coding: utf-8 -*-
"""
导入真实数据脚本
考研择校工具 - kaoyan_project

功能：
  - 从 CSV/Excel 文件读取真实数据
  - 导入到数据库
  - 生成数据模板供用户填写

支持格式：
  - CSV (UTF-8/GBK 编码)
  - Excel (.xlsx, .xls)

使用方法：
  1. 先运行 --template 生成模板
  2. 用户填写真实数据
  3. 运行 --import 导入数据

Author: 龙大 🐉
"""

import sys
import csv
import argparse
import sqlite3
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Optional

# 添加项目根目录到路径
BASE_DIR = Path(__file__).parent.parent
sys.path.insert(0, str(BASE_DIR))

import database as db
from database import DB_PATH

# 数据模板目录
TEMPLATE_DIR = BASE_DIR / "data" / "templates"
TEMPLATE_DIR.mkdir(parents=True, exist_ok=True)


# ========== 数据模板定义 ==========

# 学校数据模板
SCHOOL_TEMPLATE = [
    {
        "name": "name",
        "code": "code",
        "province": "province",
        "level": "level",
        "is_cs_famous": "is_cs_famous",
        "is_34ms": "is_34ms",
    }
]

# 分数线数据模板
SCORE_TEMPLATE = [
    {
        "school_code": "学校代码",
        "year": "年份",
        "major": "专业名称",
        "national_line": "国家线",
        "school_line": "校线",
        "highest_score": "最高分",
        "lowest_score": "最低分",
        "avg_score": "平均分",
    }
]

# 报录比数据模板
ADMISSION_RATIO_TEMPLATE = [
    {
        "school_code": "学校代码",
        "year": "年份",
        "major": "专业名称",
        "applied": "报考人数",
        "admitted": "录取人数",
    }
]


# ========== 模板生成 ==========

def generate_school_template():
    """生成学校数据模板"""
    template_file = TEMPLATE_DIR / "school_template.csv"
    
    # 示例数据
    sample_data = [
        ["name", "code", "province", "level", "is_cs_famous", "is_34ms"],
        ["北京大学", "10001", "北京", "985", "1", "1"],
        ["清华大学", "10003", "北京", "985", "1", "1"],
        ["复旦大学", "10246", "上海", "985", "1", "1"],
        ["示例学校", "99999", "江苏", "211", "0", "0"],
    ]
    
    with open(template_file, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerows(sample_data)
    
    print(f"[OK] 学校数据模板已生成: {template_file}")
    print(f"[OK] 请编辑模板后使用 --import-school 导入")


def generate_score_template():
    """生成分数线数据模板"""
    template_file = TEMPLATE_DIR / "score_line_template.csv"
    
    # 从数据库获取学校代码作为参考
    schools = db.get_schools()
    school_codes = [s["code"] for s in schools[:10]]
    
    sample_data = [
        ["school_code", "year", "major", "national_line", "school_line", "highest_score", "lowest_score", "avg_score"],
        [school_codes[0] if school_codes else "10001", "2024", "计算机科学与技术", "273", "320", "410", "325", "365"],
        [school_codes[0] if school_codes else "10001", "2023", "计算机科学与技术", "263", "310", "395", "315", "355"],
        [school_codes[1] if len(school_codes) > 1 else "10003", "2024", "软件工程", "273", "305", "380", "310", "345"],
        ["99999", "2024", "计算机科学与技术", "273", "", "", "", ""],
    ]
    
    with open(template_file, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerows(sample_data)
    
    print(f"[OK] 分数线数据模板已生成: {template_file}")
    print(f"[OK] 请编辑模板后使用 --import-score 导入")


def generate_admission_ratio_template():
    """生成报录比数据模板"""
    template_file = TEMPLATE_DIR / "admission_ratio_template.csv"
    
    # 从数据库获取学校代码作为参考
    schools = db.get_schools()
    school_codes = [s["code"] for s in schools[:10]]
    
    sample_data = [
        ["school_code", "year", "major", "applied", "admitted"],
        [school_codes[0] if school_codes else "10001", "2024", "计算机科学与技术", "1200", "80"],
        [school_codes[0] if school_codes else "10001", "2023", "计算机科学与技术", "1100", "75"],
        [school_codes[1] if len(school_codes) > 1 else "10003", "2024", "软件工程", "800", "60"],
        ["99999", "2024", "计算机科学与技术", "500", "40"],
    ]
    
    with open(template_file, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerows(sample_data)
    
    print(f"[OK] 报录比数据模板已生成: {template_file}")
    print(f"[OK] 请编辑模板后使用 --import-ratio 导入")


def generate_all_templates():
    """生成所有数据模板"""
    print("\n" + "=" * 50)
    print("生成数据导入模板")
    print("=" * 50)
    
    generate_school_template()
    generate_score_template()
    generate_admission_ratio_template()
    
    print("\n" + "=" * 50)
    print("模板生成完成！")
    print("=" * 50)
    print("\n步骤：")
    print("1. 编辑各模板文件，填入真实数据")
    print("2. 运行导入命令:")
    print("   python scripts/import_real_data.py --import-school")
    print("   python scripts/import_real_data.py --import-score")
    print("   python scripts/import_real_data.py --import-ratio")


# ========== 导入函数 ==========

def read_csv_file(file_path: Path, encoding: str = "utf-8-sig") -> List[List[str]]:
    """
    读取CSV文件（自动处理编码）
    
    Args:
        file_path: 文件路径
        encoding: 编码（默认utf-8-sig，兼容带BOM的UTF-8和GBK）
    
    Returns:
        List[List[str]]: CSV数据
    """
    # 尝试多种编码
    encodings = ["utf-8-sig", "utf-8", "gbk", "gb2312"]
    
    for enc in encodings:
        try:
            with open(file_path, "r", encoding=enc, newline="") as f:
                reader = csv.reader(f)
                data = list(reader)
                print(f"[OK] 使用编码 {enc} 读取成功")
                return data
        except UnicodeDecodeError:
            continue
        except Exception as e:
            print(f"[ERROR] 读取文件失败: {e}")
            return []
    
    print(f"[ERROR] 无法识别文件编码，请保存为 UTF-8 格式")
    return []


def read_excel_file(file_path: Path) -> List[List[str]]:
    """
    读取Excel文件
    
    Args:
        file_path: 文件路径
    
    Returns:
        List[List[str]]: Excel数据
    """
    try:
        import openpyxl
        
        wb = openpyxl.load_workbook(file_path, data_only=True)
        ws = wb.active
        
        data = []
        for row in ws.iter_rows(values_only=True):
            # 过滤None值
            row_data = [str(cell) if cell is not None else "" for cell in row]
            data.append(row_data)
        
        print(f"[OK] Excel文件读取成功，共 {len(data)} 行")
        return data
        
    except ImportError:
        print("[ERROR] 需要安装 openpyxl: pip install openpyxl")
        return []
    except Exception as e:
        print(f"[ERROR] 读取Excel失败: {e}")
        return []


def import_schools_from_csv(csv_file: Path) -> int:
    """
    从CSV导入学校数据
    
    Args:
        csv_file: CSV文件路径
    
    Returns:
        int: 成功导入数量
    """
    print(f"\n[Import] 开始导入学校数据: {csv_file}")
    
    # 读取数据
    if csv_file.suffix.lower() in [".xlsx", ".xls"]:
        rows = read_excel_file(csv_file)
    else:
        rows = read_csv_file(csv_file)
    
    if not rows or len(rows) < 2:
        print("[ERROR] 文件为空或格式不正确")
        return 0
    
    # 第一行是表头
    headers = rows[0]
    data_rows = rows[1:]
    
    # 检查必要字段
    required = ["name", "code", "province", "level"]
    for req in required:
        if req not in headers:
            print(f"[ERROR] 缺少必要字段: {req}")
            return 0
    
    # 获取列索引
    idx = {h: headers.index(h) for h in headers if h in headers}
    
    success = 0
    skip = 0
    error = 0
    
    for i, row in enumerate(data_rows, 2):
        try:
            name = row[idx["name"]].strip() if idx.get("name") < len(row) else ""
            code = row[idx["code"]].strip() if idx.get("code") < len(row) else ""
            province = row[idx["province"]].strip() if idx.get("province") < len(row) else ""
            level = row[idx["level"]].strip() if idx.get("level") < len(row) else "普通"
            
            if not name or not code:
                print(f"[WARN] 第{i}行: 学校名称或代码为空，跳过")
                skip += 1
                continue
            
            # 验证level
            if level not in ("985", "211", "普通"):
                level = "普通"
            
            # 可选字段
            is_cs = int(row[idx["is_cs_famous"]].strip()) if idx.get("is_cs_famous") is not None and idx.get("is_cs_famous") < len(row) else 0
            is_34ms = int(row[idx["is_34ms"]].strip()) if idx.get("is_34ms") is not None and idx.get("is_34ms") < len(row) else 0
            
            school_id = db.add_school(name, code, province, level, is_cs, is_34ms)
            
            if school_id:
                success += 1
                print(f"  [OK] {name} ({code}) - ID: {school_id}")
            else:
                skip += 1
                
        except Exception as e:
            print(f"[ERROR] 第{i}行处理失败: {e}")
            error += 1
    
    print(f"\n[Stat] 学校导入完成: 成功 {success}, 跳过 {skip}, 错误 {error}")
    return success


def import_score_lines_from_csv(csv_file: Path) -> int:
    """
    从CSV导入分数线数据
    
    Args:
        csv_file: CSV文件路径
    
    Returns:
        int: 成功导入数量
    """
    print(f"\n[Import] 开始导入分数线数据: {csv_file}")
    
    # 读取数据
    if csv_file.suffix.lower() in [".xlsx", ".xls"]:
        rows = read_excel_file(csv_file)
    else:
        rows = read_csv_file(csv_file)
    
    if not rows or len(rows) < 2:
        print("[ERROR] 文件为空或格式不正确")
        return 0
    
    headers = rows[0]
    data_rows = rows[1:]
    
    # 检查必要字段
    required = ["school_code", "year", "national_line"]
    for req in required:
        if req not in headers:
            print(f"[ERROR] 缺少必要字段: {req}")
            return 0
    
    idx = {h: headers.index(h) for h in headers if h in headers}
    
    success = 0
    skip = 0
    error = 0
    
    for i, row in enumerate(data_rows, 2):
        try:
            school_code = row[idx["school_code"]].strip() if idx.get("school_code") < len(row) else ""
            year = int(row[idx["year"]].strip()) if idx.get("year") < len(row) else 0
            national_line = int(row[idx["national_line"]].strip()) if idx.get("national_line") < len(row) and row[idx["national_line"]].strip() else None
            
            if not school_code or not year:
                print(f"[WARN] 第{i}行: 学校代码或年份为空，跳过")
                skip += 1
                continue
            
            # 获取学校ID
            conn = sqlite3.connect(str(DB_PATH), check_same_thread=False)
            cursor = conn.cursor()
            cursor.execute("SELECT id FROM school WHERE code = ?", (school_code,))
            result = cursor.fetchone()
            conn.close()
            
            if not result:
                print(f"[WARN] 第{i}行: 学校代码 {school_code} 不存在，跳过")
                skip += 1
                continue
            
            school_id = result[0]
            
            # 可选字段
            major = row[idx["major"]].strip() if idx.get("major") is not None and idx.get("major") < len(row) else "计算机科学与技术"
            school_line = int(row[idx["school_line"]].strip()) if idx.get("school_line") < len(row) and row[idx["school_line"]].strip() else None
            highest = int(row[idx["highest_score"]].strip()) if idx.get("highest_score") < len(row) and row[idx["highest_score"]].strip() else None
            lowest = int(row[idx["lowest_score"]].strip()) if idx.get("lowest_score") < len(row) and row[idx["lowest_score"]].strip() else None
            avg = int(row[idx["avg_score"]].strip()) if idx.get("avg_score") < len(row) and row[idx["avg_score"]].strip() else None
            
            record_id = db.add_or_update_score_line(
                school_id, year, major,
                national_line=national_line,
                school_line=school_line,
                highest_score=highest,
                lowest_score=lowest,
                avg_score=avg
            )
            
            if record_id:
                success += 1
                print(f"  [OK] {school_code} {year} {major} - ID: {record_id}")
            else:
                skip += 1
                
        except Exception as e:
            print(f"[ERROR] 第{i}行处理失败: {e}")
            error += 1
    
    print(f"\n[Stat] 分数线导入完成: 成功 {success}, 跳过 {skip}, 错误 {error}")
    return success


def import_admission_ratios_from_csv(csv_file: Path) -> int:
    """
    从CSV导入报录比数据
    
    Args:
        csv_file: CSV文件路径
    
    Returns:
        int: 成功导入数量
    """
    print(f"\n[Import] 开始导入报录比数据: {csv_file}")
    
    # 读取数据
    if csv_file.suffix.lower() in [".xlsx", ".xls"]:
        rows = read_excel_file(csv_file)
    else:
        rows = read_csv_file(csv_file)
    
    if not rows or len(rows) < 2:
        print("[ERROR] 文件为空或格式不正确")
        return 0
    
    headers = rows[0]
    data_rows = rows[1:]
    
    # 检查必要字段
    required = ["school_code", "year", "applied", "admitted"]
    for req in required:
        if req not in headers:
            print(f"[ERROR] 缺少必要字段: {req}")
            return 0
    
    idx = {h: headers.index(h) for h in headers if h in headers}
    
    success = 0
    skip = 0
    error = 0
    
    for i, row in enumerate(data_rows, 2):
        try:
            school_code = row[idx["school_code"]].strip() if idx.get("school_code") < len(row) else ""
            year = int(row[idx["year"]].strip()) if idx.get("year") < len(row) else 0
            applied = int(row[idx["applied"]].strip()) if idx.get("applied") < len(row) and row[idx["applied"]].strip() else 0
            admitted = int(row[idx["admitted"]].strip()) if idx.get("admitted") < len(row) and row[idx["admitted"]].strip() else 0
            
            if not school_code or not year:
                print(f"[WARN] 第{i}行: 学校代码或年份为空，跳过")
                skip += 1
                continue
            
            if applied <= 0 or admitted <= 0:
                print(f"[WARN] 第{i}行: 报考人数或录取人数无效，跳过")
                skip += 1
                continue
            
            # 获取学校ID
            conn = sqlite3.connect(str(DB_PATH), check_same_thread=False)
            cursor = conn.cursor()
            cursor.execute("SELECT id FROM school WHERE code = ?", (school_code,))
            result = cursor.fetchone()
            conn.close()
            
            if not result:
                print(f"[WARN] 第{i}行: 学校代码 {school_code} 不存在，跳过")
                skip += 1
                continue
            
            school_id = result[0]
            major = row[idx["major"]].strip() if idx.get("major") is not None and idx.get("major") < len(row) else "计算机科学与技术"
            
            record_id = db.add_admission_ratio(school_id, year, major, applied, admitted)
            
            if record_id:
                success += 1
                ratio = round(admitted / applied, 2) if applied else 0
                print(f"  [OK] {school_code} {year} {major} - {applied}:{admitted}={ratio} - ID: {record_id}")
            else:
                skip += 1
                
        except Exception as e:
            print(f"[ERROR] 第{i}行处理失败: {e}")
            error += 1
    
    print(f"\n[Stat] 报录比导入完成: 成功 {success}, 跳过 {skip}, 错误 {error}")
    return success


# ========== 命令行入口 ==========

def main():
    parser = argparse.ArgumentParser(
        description="考研数据导入工具",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  # 生成所有模板
  python scripts/import_real_data.py --template
  
  # 导入学校数据
  python scripts/import_real_data.py --import-school data/templates/school_template.csv
  
  # 导入分数线数据
  python scripts/import_real_data.py --import-score data/templates/score_line_template.csv
  
  # 导入报录比数据
  python scripts/import_real_data.py --import-ratio data/templates/admission_ratio_template.csv
  
  # 使用Excel文件导入
  python scripts/import_real_data.py --import-school data/学校数据.xlsx
        """
    )
    
    parser.add_argument("--template", action="store_true",
                       help="生成数据导入模板")
    parser.add_argument("--import-school", type=str, metavar="FILE",
                       help="导入学校数据 (CSV/Excel)")
    parser.add_argument("--import-score", type=str, metavar="FILE",
                       help="导入分数线数据 (CSV/Excel)")
    parser.add_argument("--import-ratio", type=str, metavar="FILE",
                       help="导入报录比数据 (CSV/Excel)")
    
    args = parser.parse_args()
    
    # 初始化数据库
    db.init_db()
    
    # 生成模板
    if args.template:
        generate_all_templates()
        return
    
    # 导入数据
    if args.import_school:
        file_path = Path(args.import_school)
        if not file_path.exists():
            # 尝试相对于项目根目录
            file_path = BASE_DIR / args.import_school
        if file_path.exists():
            import_schools_from_csv(file_path)
        else:
            print(f"[ERROR] 文件不存在: {args.import_school}")
        return
    
    if args.import_score:
        file_path = Path(args.import_score)
        if not file_path.exists():
            file_path = BASE_DIR / args.import_score
        if file_path.exists():
            import_score_lines_from_csv(file_path)
        else:
            print(f"[ERROR] 文件不存在: {args.import_score}")
        return
    
    if args.import_ratio:
        file_path = Path(args.import_ratio)
        if not file_path.exists():
            file_path = BASE_DIR / args.import_ratio
        if file_path.exists():
            import_admission_ratios_from_csv(file_path)
        else:
            print(f"[ERROR] 文件不存在: {args.import_ratio}")
        return
    
    # 无参数时显示帮助
    parser.print_help()
    
    print("\n" + "=" * 50)
    print("快速开始:")
    print("1. python scripts/import_real_data.py --template  # 生成模板")
    print("2. 编辑模板文件，填入真实数据")
    print("3. python scripts/import_real_data.py --import-school data/templates/school_template.csv")
    print("=" * 50)


if __name__ == "__main__":
    main()
