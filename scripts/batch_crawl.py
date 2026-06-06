# -*- coding: utf-8 -*-
"""
批量采集脚本
考研择校工具 - kaoyan_project

功能：
  - 从数据库读取所有学校
  - 逐个调用爬虫采集数据
  - 支持断点续采（记录已采集学校ID）
  - 采集结果存入数据库

断点续采机制：
  - 记录已采集的学校ID到 checkpoint.json
  - 中断后可从断点继续
  - 支持强制重新采集（--force）

Author: 龙大 🐉
"""

import sys
import json
import argparse
import sqlite3
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Optional

# 添加项目根目录到路径
BASE_DIR = Path(__file__).parent.parent
sys.path.insert(0, str(BASE_DIR))

import crawler
from crawler import (
    crawl_school_info,
    crawl_national_line,
    crawl_admission_ratio,
    crawl_school_score_line,
    get_fallback_national_line,
    random_delay,
    save_crawled_cache,
    _crawled_set,
    DB_PATH,
    DATA_DIR,
)

# 检查点文件（断点续采）
CHECKPOINT_FILE = DATA_DIR / "batch_crawl_checkpoint.json"

# 日志文件
LOG_FILE = DATA_DIR / "batch_crawl.log"


def log(msg: str):
    """写入日志"""
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    log_line = f"[{timestamp}] {msg}"
    print(log_line)
    
    try:
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(log_line + "\n")
    except Exception as e:
        print(f"[WARN] 写入日志失败: {e}")


def load_checkpoint() -> dict:
    """加载断点"""
    if CHECKPOINT_FILE.exists():
        try:
            with open(CHECKPOINT_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            log(f"[WARN] 加载断点失败: {e}")
    return {"crawled_school_ids": [], "last_school_id": None, "completed": False}


def save_checkpoint(data: dict):
    """保存断点"""
    try:
        with open(CHECKPOINT_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except Exception as e:
        log(f"[WARN] 保存断点失败: {e}")


def get_all_schools() -> List[Dict]:
    """从数据库获取所有学校"""
    conn = sqlite3.connect(str(DB_PATH), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT id, name, code, province, level, is_cs_famous, is_34ms
        FROM school
        ORDER BY id
    """)
    
    schools = [dict(row) for row in cursor.fetchall()]
    conn.close()
    
    return schools


def get_uncrawled_schools(force: bool = False) -> List[Dict]:
    """
    获取待采集学校列表
    
    Args:
        force: 是否强制重新采集（忽略断点）
    
    Returns:
        List[Dict]: 待采集学校列表
    """
    all_schools = get_all_schools()
    
    if force:
        log("[INFO] 强制模式：将重新采集所有学校")
        return all_schools
    
    checkpoint = load_checkpoint()
    crawled_ids = set(checkpoint.get("crawled_school_ids", []))
    
    # 过滤掉已采集的学校
    uncrawled = [s for s in all_schools if s["id"] not in crawled_ids]
    
    if crawled_ids:
        log(f"[INFO] 断点续采：已采集 {len(crawled_ids)} 所，跳过")
    
    return uncrawled


def update_school_from_crawl(school_id: int, data: dict):
    """
    更新学校数据（从爬虫）
    
    将爬虫采集的数据写入数据库
    
    Args:
        school_id: 学校ID
        data: 爬虫数据字典
    """
    conn = sqlite3.connect(str(DB_PATH), check_same_thread=False)
    cursor = conn.cursor()
    
    try:
        # 更新学校基本信息（如果有变化）
        update_fields = []
        update_values = []
        
        if data.get("province"):
            update_fields.append("province = ?")
            update_values.append(data["province"])
        
        if data.get("level"):
            update_fields.append("level = ?")
            update_values.append(data["level"])
        
        if update_fields:
            update_sql = f"UPDATE school SET {', '.join(update_fields)} WHERE id = ?"
            update_values.append(school_id)
            cursor.execute(update_sql, update_values)
            conn.commit()
        
        log(f"[DB] 学校ID {school_id} 数据已更新")
        
    except Exception as e:
        log(f"[ERROR] 更新学校数据失败: {e}")
    finally:
        conn.close()


def add_admission_ratio(school_id: int, year: int, major: str,
                        applied: int, admitted: int) -> Optional[int]:
    """
    添加报录比数据
    
    Args:
        school_id: 学校ID
        year: 年份
        major: 专业名称
        applied: 报考人数
        admitted: 录取人数
    
    Returns:
        int: 新记录ID或None
    """
    conn = sqlite3.connect(str(DB_PATH), check_same_thread=False)
    cursor = conn.cursor()
    
    ratio = round(admitted / applied, 2) if applied and admitted else None
    
    try:
        cursor.execute("""
            INSERT INTO admission_ratio 
            (school_id, year, major_name, applied, admitted, ratio)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (school_id, year, major, applied, admitted, ratio))
        
        conn.commit()
        record_id = cursor.lastrowid
        log(f"[DB] 报录比记录已添加: {school_id} {year} {major} - {applied}:{admitted}={ratio}")
        return record_id
        
    except Exception as e:
        log(f"[ERROR] 添加报录比失败: {e}")
        return None
    finally:
        conn.close()


def add_score_line_from_crawl(school_id: int, year: int, data: dict,
                               major: str = "计算机科学与技术"):
    """
    添加分数线数据（从爬虫）
    
    Args:
        school_id: 学校ID
        year: 年份
        data: 爬虫数据字典
        major: 专业名称
    """
    conn = sqlite3.connect(str(DB_PATH), check_same_thread=False)
    cursor = conn.cursor()
    
    try:
        cursor.execute("""
            INSERT INTO score_line 
            (school_id, year, major_name, national_line, school_line,
             highest_score, lowest_score, avg_score)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            school_id, year, major,
            data.get("national_line"),
            data.get("school_line"),
            data.get("total_max"),
            data.get("total_min"),
            data.get("total_avg"),
        ))
        
        conn.commit()
        log(f"[DB] 分数线记录已添加: {school_id} {year}")
        
    except Exception as e:
        log(f"[ERROR] 添加分数线失败: {e}")
    finally:
        conn.close()


def batch_crawl_all(force: bool = False, 
                   crawl_type: str = "all",
                   year: int = 2024,
                   major: str = "计算机科学与技术"):
    """
    批量采集主函数
    
    Args:
        force: 是否强制重新采集
        crawl_type: 采集类型 all/info/ratio/score/national
        year: 年份
        major: 专业名称
    """
    log("=" * 60)
    log(f"批量采集开始 | 类型: {crawl_type} | 强制: {force} | 年份: {year}")
    log("=" * 60)
    
    # 清空日志（每次新采集）
    if not force:
        if LOG_FILE.exists():
            try:
                with open(LOG_FILE, "w", encoding="utf-8") as f:
                    f.write("")
            except Exception:
                pass
    
    # 获取待采集学校
    schools = get_uncrawled_schools(force=force)
    
    if not schools:
        log("[INFO] 没有待采集的学校，可能已全部采集完成")
        return
    
    total = len(schools)
    log(f"[INFO] 待采集学校数量: {total}")
    
    # 加载断点
    checkpoint = load_checkpoint()
    crawled_ids = set(checkpoint.get("crawled_school_ids", []))
    
    # 统计
    success_count = 0
    fail_count = 0
    
    start_time = datetime.now()
    
    for i, school in enumerate(schools, 1):
        school_id = school["id"]
        school_name = school["name"]
        
        log(f"\n[{i}/{total}] 采集: {school_name} (ID: {school_id})")
        
        try:
            # 根据采集类型执行不同操作
            if crawl_type in ("all", "info"):
                # 采集学校信息
                info = crawl_school_info(school_name)
                if info:
                    update_school_from_crawl(school_id, info)
            
            if crawl_type in ("all", "score"):
                # 采集分数线
                score = crawl_school_score_line(school_name, year)
                if score:
                    add_score_line_from_crawl(school_id, year, score, major)
            
            if crawl_type in ("all", "ratio"):
                # 采集报录比
                ratio = crawl_admission_ratio(school_name, major, year)
                if ratio and ratio.get("applied") and ratio.get("admitted"):
                    add_admission_ratio(school_id, year, major, 
                                       ratio["applied"], ratio["admitted"])
            
            # 标记成功
            crawled_ids.add(school_id)
            checkpoint["crawled_school_ids"] = list(crawled_ids)
            checkpoint["last_school_id"] = school_id
            save_checkpoint(checkpoint)
            
            success_count += 1
            
        except Exception as e:
            log(f"[ERROR] 采集失败: {school_name} - {e}")
            fail_count += 1
        
        # 每采集10所显示进度
        if i % 10 == 0:
            elapsed = (datetime.now() - start_time).total_seconds()
            log(f"\n--- 进度汇报 ---")
            log(f"已完成: {i}/{total} ({i*100//total}%)")
            log(f"成功: {success_count} | 失败: {fail_count}")
            log(f"已用时: {elapsed:.1f}秒")
            log(f"--- 进度汇报 ---\n")
    
    # 完成标记
    checkpoint["completed"] = True
    checkpoint["completed_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    save_checkpoint(checkpoint)
    
    # 保存采集记录
    save_crawled_cache(_crawled_set)
    
    elapsed = (datetime.now() - start_time).total_seconds()
    
    log("\n" + "=" * 60)
    log(f"批量采集完成!")
    log(f"总计: {total} 所学校")
    log(f"成功: {success_count} | 失败: {fail_count}")
    log(f"总用时: {elapsed:.1f}秒")
    log("=" * 60)


def crawl_national_lines_batch(years: List[int] = None):
    """
    批量采集多年国家线
    
    Args:
        years: 年份列表，默认 [2024, 2023, 2022, 2021, 2020]
    """
    if years is None:
        years = [2024, 2023, 2022, 2021, 2020]
    
    log("=" * 60)
    log(f"批量采集国家线: {years}")
    log("=" * 60)
    
    for year in years:
        log(f"\n>>> 采集 {year} 年国家线")
        
        try:
            national = crawl_national_line(year)
            
            if national:
                log(f"[OK] {year}年国家线采集完成")
                # 可以将国家线数据保存到单独文件或数据库
                national_file = DATA_DIR / f"national_line_{year}.json"
                with open(national_file, "w", encoding="utf-8") as f:
                    json.dump(national, f, ensure_ascii=False, indent=2)
                log(f"[OK] 已保存到: {national_file}")
            else:
                # 使用备用数据
                fallback = get_fallback_national_line(year)
                log(f"[WARN] 使用备用数据: {year}年")
                
        except Exception as e:
            log(f"[ERROR] 采集失败: {year} - {e}")
        
        random_delay()
    
    log("\n" + "=" * 60)
    log("国家线采集完成")
    log("=" * 60)


def show_status():
    """显示采集状态"""
    checkpoint = load_checkpoint()
    schools = get_all_schools()
    total = len(schools)
    
    crawled_ids = checkpoint.get("crawled_school_ids", [])
    crawled_count = len(crawled_ids)
    completed = checkpoint.get("completed", False)
    
    print("\n" + "=" * 50)
    print("批量采集状态")
    print("=" * 50)
    print(f"学校总数: {total}")
    print(f"已采集: {crawled_count} ({crawled_count*100//total if total else 0}%)")
    print(f"待采集: {total - crawled_count}")
    print(f"已完成: {'是' if completed else '否'}")
    print(f"最后采集: {checkpoint.get('last_school_id')}")
    
    if checkpoint.get("completed_at"):
        print(f"完成时间: {checkpoint['completed_at']}")
    
    print("=" * 50)
    
    # 显示未采集的学校
    if total > crawled_count and not completed:
        uncrawled = [s for s in schools if s["id"] not in set(crawled_ids)]
        print("\n未采集的学校:")
        for s in uncrawled[:10]:
            print(f"  - {s['name']} (ID: {s['id']})")
        if len(uncrawled) > 10:
            print(f"  ... 还有 {len(uncrawled) - 10} 所")


# ========== 命令行入口 ==========

def main():
    parser = argparse.ArgumentParser(
        description="考研数据批量采集工具",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  python batch_crawl.py                    # 断点续采
  python batch_crawl.py --force           # 强制重新采集所有学校
  python batch_crawl.py --type info       # 仅采集学校信息
  python batch_crawl.py --type ratio      # 仅采集报录比
  python batch_crawl.py --type national   # 采集国家线
  python batch_crawl.py --status          # 查看采集状态
  python batch_crawl.py --year 2023        # 指定年份(默认2024)
  python batch_crawl.py --major "软件工程"  # 指定专业(默认计算机科学与技术)
        """
    )
    
    parser.add_argument("--force", "-f", action="store_true",
                       help="强制重新采集（忽略断点）")
    parser.add_argument("--type", "-t", 
                       choices=["all", "info", "score", "ratio", "national"],
                       default="all",
                       help="采集类型 (默认: all)")
    parser.add_argument("--year", "-y", type=int, default=2024,
                       help="采集年份 (默认: 2024)")
    parser.add_argument("--major", "-m", type=str, 
                       default="计算机科学与技术",
                       help="专业名称 (默认: 计算机科学与技术)")
    parser.add_argument("--status", "-s", action="store_true",
                       help="查看采集状态")
    
    args = parser.parse_args()
    
    # 确保数据目录存在
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    
    if args.status:
        show_status()
        return
    
    if args.type == "national":
        # 采集国家线
        crawl_national_lines_batch(years=[args.year])
    else:
        # 采集学校数据
        batch_crawl_all(
            force=args.force,
            crawl_type=args.type,
            year=args.year,
            major=args.major
        )


if __name__ == "__main__":
    main()
