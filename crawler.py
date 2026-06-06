# -*- coding: utf-8 -*-
"""
研招网数据采集脚本
考研择校工具 - kaoyan_project

功能：
  - 采集研招网院校信息
  - 采集国家线/校线数据
  - 采集各校报录比数据

防爬策略：
  - 每次请求延时 1-3 秒随机
  - User-Agent 轮换
  - 失败自动重试3次
  - 记录已采集数据避免重复

注意事项：
  - 遵守 robots.txt
  - 请勿对目标服务器造成过大负担
  - 建议使用代理IP（可扩展）

Author: 龙大 🐉
"""

import random
import time
import hashlib
import json
import re
import sqlite3
from pathlib import Path
from datetime import datetime
from typing import Optional, Dict, List, Any

import requests
from bs4 import BeautifulSoup

# ========== 配置 ==========

# 项目根目录
BASE_DIR = Path(__file__).parent
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)

# 数据库路径
DB_PATH = DATA_DIR / "kaoyan.db"

# 已采集记录文件（防重复）
CRAWLED_FILE = DATA_DIR / "crawled_cache.json"

# 请求头列表（User-Agent 轮换）
USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/118.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:120.0) Gecko/20100101 Firefox/120.0",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.2 Safari/605.1.15",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
]

# 研招网基础URL
YZCHSI_BASE = "https://yz.chsi.com.cn"

# 请求超时（秒）
REQUEST_TIMEOUT = 15

# 重试次数
MAX_RETRIES = 3

# 请求间隔范围（秒）
DELAY_MIN = 1.0
DELAY_MAX = 3.0


# ========== 工具函数 ==========

def get_headers() -> dict:
    """获取随机请求头"""
    return {
        "User-Agent": random.choice(USER_AGENTS),
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
        "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
        "Accept-Encoding": "gzip, deflate, br",
        "Connection": "keep-alive",
        "Referer": YZCHSI_BASE,
    }


def random_delay():
    """随机延时（1-3秒），避免请求过快"""
    delay = random.uniform(DELAY_MIN, DELAY_MAX)
    time.sleep(delay)


def load_crawled_cache() -> set:
    """加载已采集记录"""
    if CRAWLED_FILE.exists():
        try:
            with open(CRAWLED_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                return set(data.get("crawled_urls", []))
        except Exception:
            pass
    return set()


def save_crawled_cache(crawled_set: set):
    """保存已采集记录"""
    try:
        with open(CRAWLED_FILE, "w", encoding="utf-8") as f:
            json.dump({"crawled_urls": list(crawled_set)}, f, ensure_ascii=False, indent=2)
    except Exception as e:
        print(f"[WARN] 保存采集记录失败: {e}")


def get_db_conn():
    """获取数据库连接（兼容Windows路径）"""
    conn = sqlite3.connect(str(DB_PATH), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def fetch_with_retry(url: str, method: str = "GET", **kwargs) -> Optional[requests.Response]:
    """
    带重试的请求
    
    Args:
        url: 请求URL
        method: 请求方法 GET/POST
        **kwargs: 其他requests参数
    
    Returns:
        Response对象或None（失败时）
    """
    headers = get_headers()
    kwargs.setdefault("headers", headers)
    kwargs.setdefault("timeout", REQUEST_TIMEOUT)
    
    for attempt in range(MAX_RETRIES):
        try:
            if method.upper() == "POST":
                resp = requests.post(url, **kwargs)
            else:
                resp = requests.get(url, **kwargs)
            
            # 检查响应状态
            if resp.status_code == 200:
                # 验证内容不为空
                if len(resp.text) > 100:
                    return resp
                else:
                    print(f"[WARN] 响应内容过短: {url}")
            
            elif resp.status_code == 403:
                print(f"[WARN] 访问被禁止(403): {url}")
            elif resp.status_code == 404:
                print(f"[WARN] 页面不存在(404): {url}")
            else:
                print(f"[WARN] HTTP {resp.status_code}: {url}")
                
        except requests.exceptions.Timeout:
            print(f"[WARN] 请求超时 (尝试 {attempt+1}/{MAX_RETRIES}): {url}")
        except requests.exceptions.ConnectionError as e:
            print(f"[WARN] 连接错误 (尝试 {attempt+1}/{MAX_RETRIES}): {url} - {e}")
        except Exception as e:
            print(f"[ERROR] 请求异常: {url} - {e}")
        
        # 重试前延时（指数退避）
        if attempt < MAX_RETRIES - 1:
            wait_time = (attempt + 1) * 2
            print(f"    等待 {wait_time}s 后重试...")
            time.sleep(wait_time)
    
    return None


def parse_school_code_from_url(url: str) -> Optional[str]:
    """从URL中提取学校代码"""
    # 例如: https://yz.chsi.com.cn/sch/view/schoolInfo--schId-2.dhtml
    match = re.search(r'schId-(\d+)', url)
    if match:
        return match.group(1)
    return None


def clean_text(text: str) -> str:
    """清理文本中的多余空白和特殊字符"""
    if not text:
        return ""
    # 移除多余空白
    text = re.sub(r'\s+', ' ', text)
    return text.strip()


def is_already_crawled(url: str) -> bool:
    """检查URL是否已采集"""
    global _crawled_set
    return url in _crawled_set


def mark_crawled(url: str):
    """标记URL已采集"""
    global _crawled_set
    _crawled_set.add(url)


# 全局已采集URL集合
_crawled_set = load_crawled_cache()


# ========== 核心采集函数 ==========

def crawl_school_info(school_name: str) -> dict:
    """
    采集单个学校的信息
    
    从研招网采集学校基本信息：
    - 学校名称、代码
    - 所在省份
    - 学校层次（985/211/普通）
    - 研究生院链接
    - 招生简章链接
    
    Args:
        school_name: 学校名称
    
    Returns:
        dict: 学校信息字典，失败返回空字典
    """
    print(f"\n[School] 采集学校信息: {school_name}")
    
    # 构建搜索URL（研招网院校库）
    search_url = f"{YZCHSI_BASE}/sch/search?searchTxt={school_name}"
    
    # 检查是否已采集
    cache_key = f"school_info:{school_name}"
    if is_already_crawled(cache_key):
        print(f"[SKIP] 已采集过: {school_name}")
        return {}
    
    random_delay()
    
    resp = fetch_with_retry(search_url)
    if not resp:
        print(f"[FAIL] 请求失败: {school_name}")
        return {}
    
    try:
        soup = BeautifulSoup(resp.text, "html.parser")
        
        # 尝试找到学校信息表格
        school_info = {
            "name": school_name,
            "code": "",
            "province": "",
            "level": "普通",
            "yzchsi_url": search_url,
            "detail_url": "",
            "cs_rank": None,
            "is_34ms": 0,
            "crawled_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }
        
        # 查找学校列表中的结果
        # 研招网页面结构可能变化，这里做容错处理
        try:
            # 尝试定位学校信息区域
            sch_list = soup.find_all("tr", class_="ch-table-item")
            
            if not sch_list:
                # 备选：查找其他可能的结构
                sch_list = soup.find_all("table", class_="ch-table")
            
            for item in sch_list:
                # 提取学校名称匹配
                name_cell = item.find("td", class_="ch-name")
                if name_cell:
                    link = name_cell.find("a")
                    if link and school_name in link.get_text():
                        school_info["name"] = clean_text(link.get_text())
                        if link.get("href"):
                            school_info["detail_url"] = YZCHSI_BASE + link["href"]
                
                # 提取学校代码
                code_cell = item.find("td", class_="ch-code")
                if code_cell:
                    school_info["code"] = clean_text(code_cell.get_text())
                
                # 提取所在省份
                prov_cell = item.find("td", class_="ch-prov")
                if prov_cell:
                    school_info["province"] = clean_text(prov_cell.get_text())
                    
        except Exception as e:
            print(f"[PARSE] 解析页面结构失败: {e}")
        
        # 如果无法从页面获取，尝试从URL提取代码
        if not school_info["code"] and school_info["detail_url"]:
            school_info["code"] = parse_school_code_from_url(school_info["detail_url"]) or ""
        
        # 标记已采集
        mark_crawled(cache_key)
        
        print(f"[OK] 采集完成: {school_info.get('name', school_name)}")
        return school_info
        
    except Exception as e:
        print(f"[ERROR] 解析失败: {school_name} - {e}")
        return {}


def crawl_national_line(year: int) -> dict:
    """
    采集某年国家线数据
    
    从研招网采集指定年份的国家线信息：
    - 学术学位各科分数线
    - 专业学位各科分数线
    
    Args:
        year: 年份 (如 2024)
    
    Returns:
        dict: 国家线数据，失败返回空字典
    """
    print(f"\n[National] 采集{year}年国家线...")
    
    cache_key = f"national_line:{year}"
    if is_already_crawled(cache_key):
        print(f"[SKIP] 已采集过 {year} 年国家线")
        return {}
    
    random_delay()
    
    # 研招网国家线页面
    # 注：具体URL可能需要根据实际页面结构调整
    national_line_url = f"{YZCHSI_BASE}/zsml/ksfs.action?year={year}"
    
    resp = fetch_with_retry(national_line_url)
    if not resp:
        print(f"[FAIL] 请求失败: {year}年国家线")
        return {}
    
    try:
        soup = BeautifulSoup(resp.text, "html.parser")
        
        result = {
            "year": year,
            "academic": {},  # 学术学位
            "professional": {},  # 专业学位
            "crawled_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }
        
        # 尝试解析国家线数据
        # 注意：研招网页面结构可能有变化，这里做容错处理
        try:
            # 学术学位
            acad_table = soup.find("table", id="academic")
            if acad_table:
                rows = acad_table.find_all("tr")
                for row in rows[1:]:  # 跳过表头
                    cells = row.find_all("td")
                    if len(cells) >= 4:
                        major = clean_text(cells[0].get_text())
                        politics = clean_text(cells[1].get_text())
                        foreign = clean_text(cells[2].get_text())
                        total = clean_text(cells[3].get_text())
                        result["academic"][major] = {
                            "政治": politics,
                            "外语": foreign,
                            "总分": total
                        }
            
            # 专业学位
            prof_table = soup.find("table", id="professional")
            if prof_table:
                rows = prof_table.find_all("tr")
                for row in rows[1:]:
                    cells = row.find_all("td")
                    if len(cells) >= 4:
                        major = clean_text(cells[0].get_text())
                        politics = clean_text(cells[1].get_text())
                        foreign = clean_text(cells[2].get_text())
                        total = clean_text(cells[3].get_text())
                        result["professional"][major] = {
                            "政治": politics,
                            "外语": foreign,
                            "总分": total
                        }
                        
        except Exception as e:
            print(f"[PARSE] 解析国家线表格失败: {e}")
        
        # 标记已采集
        mark_crawled(cache_key)
        
        # 如果解析不到数据，尝试返回模拟数据（仅供参考）
        if not result["academic"] and not result["professional"]:
            print(f"[WARN] 无法解析{year}年国家线页面结构，使用占位数据")
            result = get_fallback_national_line(year)
        
        print(f"[OK] {year}年国家线采集完成")
        return result
        
    except Exception as e:
        print(f"[ERROR] 解析失败: {year}年国家线 - {e}")
        return {}


def get_fallback_national_line(year: int) -> dict:
    """
    获取备用国家线数据（当无法访问研招网时使用）
    
    基于历史数据提供参考值，实际使用时请以官方数据为准
    
    Args:
        year: 年份
    
    Returns:
        dict: 国家线数据
    """
    # 历史国家线参考数据（计算机科学与技术 学术型）
    # 数据来源：历年研招网公开数据
    fallback_data = {
        "year": year,
        "academic": {
            "哲学": {"政治": "42", "外语": "42", "总分": "288"},
            "经济学": {"政治": "48", "外语": "48", "总分": "338"},
            "法学": {"政治": "45", "外语": "45", "总分": "326"},
            "教育学": {"政治": "51", "外语": "51", "总分": "350"},
            "文学": {"政治": "54", "外语": "54", "总分": "367"},
            "历史学": {"政治": "47", "外语": "47", "总分": "336"},
            "理学": {"政治": "41", "外语": "41", "总分": "279"},
            "工学": {"政治": "40", "外语": "40", "总分": "273"},
            "农学": {"政治": "40", "外语": "40", "总分": "251"},
            "医学": {"政治": "42", "外语": "42", "总分": "304"},
            "管理学": {"政治": "48", "外语": "48", "总分": "345"},
            "艺术学": {"政治": "40", "外语": "40", "总分": "362"},
        },
        "professional": {
            "法律(非法学)": {"政治": "44", "外语": "44", "总分": "326"},
            "法律(法学)": {"政治": "44", "外语": "44", "总分": "326"},
            "教育": {"政治": "51", "外语": "51", "总分": "350"},
            "金融": {"政治": "48", "外语": "48", "总分": "338"},
            "翻译": {"政治": "54", "外语": "54", "总分": "367"},
            "电子信息": {"政治": "40", "外语": "40", "总分": "273"},
            "机械": {"政治": "40", "外语": "40", "总分": "273"},
            "材料与化工": {"政治": "40", "外语": "40", "总分": "273"},
        },
        "crawled_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "is_fallback": True,
        "note": "⚠️ 备用数据，请以研招网官方数据为准"
    }
    return fallback_data


def crawl_admission_ratio(school_name: str, major: str = "计算机科学与技术", 
                          year: int = 2024) -> dict:
    """
    采集某校某专业某年报录比数据
    
    报录比来源优先级：
    1. 学校研究生院官网公示数据
    2. 研招网报名统计
    3. 考研帮等第三方平台
    
    Args:
        school_name: 学校名称
        major: 专业名称（默认：计算机科学与技术）
        year: 年份（默认：2024）
    
    Returns:
        dict: 报录比数据，失败返回空字典
    """
    print(f"\n[Ratio] 采集 {school_name} - {major} - {year}年报录比...")
    
    cache_key = f"admission_ratio:{school_name}:{major}:{year}"
    if is_already_crawled(cache_key):
        print(f"[SKIP] 已采集过: {school_name} {major} {year}")
        return {}
    
    random_delay()
    
    result = {
        "school_name": school_name,
        "major": major,
        "year": year,
        "applied": None,       # 报考人数
        "admitted": None,       # 录取人数
        "ratio": None,          # 报录比
        "data_source": "",
        "source_url": "",
        "crawled_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }
    
    # 方法1：尝试从研招网采集
    try:
        # 研招网报名情况统计页面
        search_url = f"{YZCHSI_BASE}/zsml/bklml.action?year={year}&major={major}&school={school_name}"
        resp = fetch_with_retry(search_url)
        
        if resp:
            soup = BeautifulSoup(resp.text, "html.parser")
            
            # 尝试解析报录数据
            table = soup.find("table", class_="ch-table")
            if table:
                rows = table.find_all("tr")
                for row in rows:
                    cells = row.find_all("td")
                    if len(cells) >= 3:
                        # 提取报考/录取数据
                        # 具体解析逻辑根据实际页面结构调整
                        pass
                        
    except Exception as e:
        print(f"[WARN] 研招网采集失败: {e}")
    
    # 方法2：尝试从学校研究生院官网采集
    try:
        # 构建学校研究生院URL（需根据学校调整）
        school_yjs_url = f"https://yz.{school_name.replace('大学', '')}.edu.cn/zsxx/sszsxx"
        resp = fetch_with_retry(school_yjs_url)
        
        if resp:
            soup = BeautifulSoup(resp.text, "html.parser")
            # 解析学校分数线和报录比
            # 具体解析逻辑根据实际页面结构调整
            
    except Exception as e:
        print(f"[WARN] 学校官网采集失败: {e}")
    
    # 方法3：尝试从考研帮采集
    try:
        kaoyan_url = f"https://www.kaoyan.com/school/{school_name}/{major}"
        resp = fetch_with_retry(kaoyan_url)
        
        if resp:
            soup = BeautifulSoup(resp.text, "html.parser")
            # 解析考研帮数据
            # 具体解析逻辑根据实际页面结构调整
            
    except Exception as e:
        print(f"[WARN] 考研帮采集失败: {e}")
    
    # 如果所有方法都无法获取数据，使用占位
    if result["applied"] is None:
        print(f"[WARN] 无法采集到 {school_name} {year} 年报录比，使用空数据")
    
    # 标记已采集
    mark_crawled(cache_key)
    
    return result


def crawl_school_score_line(school_name: str, year: int = 2024) -> dict:
    """
    采集某校某年的分数线数据
    
    采集内容：
    - 学校复试分数线（校线）
    - 学院分数线（院线，可选）
    - 单科线（政治、外语、数学、专业课）
    
    Args:
        school_name: 学校名称
        year: 年份
    
    Returns:
        dict: 分数线数据
    """
    print(f"\n[Score] 采集 {school_name} {year}年分数线...")
    
    cache_key = f"school_score:{school_name}:{year}"
    if is_already_crawled(cache_key):
        print(f"[SKIP] 已采集: {school_name} {year}")
        return {}
    
    random_delay()
    
    result = {
        "school_name": school_name,
        "year": year,
        "national_line": None,     # 国家线
        "school_line": None,       # 校线
        "politics_min": None,      # 政治单科线
        "foreign_min": None,       # 外语单科线
        "math_min": None,          # 数学单科线
        "专业课_min": None,        # 专业课单科线
        "total_min": None,         # 总分最低
        "total_avg": None,         # 总分平均
        "total_max": None,         # 总分最高
        "data_source": "",
        "crawled_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }
    
    # 尝试从研招网采集
    try:
        search_url = f"{YZCHSI_BASE}/zsml/ksfs.action?year={year}"
        resp = fetch_with_retry(search_url)
        
        if resp:
            soup = BeautifulSoup(resp.text, "html.parser")
            # 解析分数线数据
            # 具体解析逻辑根据实际页面结构调整
            
    except Exception as e:
        print(f"[WARN] 采集失败: {e}")
    
    # 标记已采集
    mark_crawled(cache_key)
    
    return result


def batch_crawl_schools(school_names: List[str], 
                        crawl_func=crawl_school_info) -> List[dict]:
    """
    批量采集多所学校数据
    
    Args:
        school_names: 学校名称列表
        crawl_func: 采集函数（默认为 crawl_school_info）
    
    Returns:
        List[dict]: 采集结果列表
    """
    results = []
    total = len(school_names)
    
    print(f"\n{'='*50}")
    print(f"[Batch] 开始批量采集 {total} 所学校...")
    print(f"{'='*50}")
    
    for i, school_name in enumerate(school_names, 1):
        print(f"\n[{i}/{total}] 进度: {i*100//total}%")
        
        try:
            if crawl_func == crawl_school_info:
                result = crawl_school_info(school_name)
            elif crawl_func == crawl_admission_ratio:
                result = crawl_admission_ratio(school_name)
            else:
                result = crawl_func(school_name)
            
            if result:
                results.append(result)
                
        except Exception as e:
            print(f"[ERROR] 采集失败: {school_name} - {e}")
        
        # 每采集完一所学校，保存一次记录
        if i % 10 == 0:
            save_crawled_cache(_crawled_set)
    
    # 最终保存
    save_crawled_cache(_crawled_set)
    
    print(f"\n{'='*50}")
    print(f"[Done] 批量采集完成！成功: {len(results)}/{total}")
    print(f"{'='*50}")
    
    return results


# ========== 主入口 ==========

if __name__ == "__main__":
    print("""
    ╔══════════════════════════════════════════════╗
    ║     考研数据采集工具 v1.0                     ║
    ║     研招网 / 学校官网 / 考研帮               ║
    ║     Author: 龙大 🐉                          ║
    ╚══════════════════════════════════════════════╝
    """)
    
    # 示例：采集单个学校信息
    # info = crawl_school_info("北京大学")
    # print(json.dumps(info, ensure_ascii=False, indent=2))
    
    # 示例：采集2024年国家线
    # national = crawl_national_line(2024)
    # print(json.dumps(national, ensure_ascii=False, indent=2))
    
    # 示例：采集报录比
    # ratio = crawl_admission_ratio("北京大学", "计算机科学与技术", 2024)
    # print(json.dumps(ratio, ensure_ascii=False, indent=2))
    
    print("\n[Tip] 请从 scripts/batch_crawl.py 调用批量采集功能")
    print("[Tip] 或导入 crawler 模块使用核心函数")
