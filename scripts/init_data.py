"""
初始化数据脚本 - 导入核心院校数据
考研择校工具 - kaoyan_project
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

import database as db

# 核心985院校数据（第一期）
SCHOOLS_985 = [
    ("北京大学", "10001", "北京", "985"),
    ("清华大学", "10003", "北京", "985"),
    ("复旦大学", "10246", "上海", "985"),
    ("上海交通大学", "10248", "上海", "985"),
    ("浙江大学", "10335", "浙江", "985"),
    ("南京大学", "10284", "江苏", "985"),
    ("中国科学技术大学", "10358", "安徽", "985"),
    ("哈尔滨工业大学", "10213", "黑龙江", "985"),
    ("西安交通大学", "10698", "陕西", "985"),
    ("北京航空航天大学", "10006", "北京", "985"),
    ("北京理工大学", "10007", "北京", "985"),
    ("同济大学", "10247", "上海", "985"),
    ("天津大学", "10056", "天津", "985"),
    ("东南大学", "10286", "江苏", "985"),
    ("华中科技大学", "10487", "湖北", "985"),
    ("武汉大学", "10486", "湖北", "985"),
    ("中山大学", "10558", "广东", "985"),
    ("华南理工大学", "10561", "广东", "985"),
    ("四川大学", "10610", "四川", "985"),
    ("电子科技大学", "10614", "四川", "985"),
    ("山东大学", "10422", "山东", "985"),
    ("吉林大学", "10183", "吉林", "985"),
    ("厦门大学", "10384", "福建", "985"),
    ("南开大学", "10055", "天津", "985"),
    ("中南大学", "10533", "湖南", "985"),
    ("湖南大学", "10532", "湖南", "985"),
    ("大连理工大学", "10141", "辽宁", "985"),
    ("东北大学", "10145", "辽宁", "985"),
    ("重庆大学", "10611", "重庆", "985"),
    ("西北工业大学", "10699", "陕西", "985"),
    ("兰州大学", "10730", "甘肃", "985"),
    ("中国农业大学", "10019", "北京", "985"),
    ("国防科技大学", "91002", "湖南", "985"),
    ("中国人民大学", "10002", "北京", "985"),
    ("北京师范大学", "10027", "北京", "985"),
    ("华东师范大学", "10269", "上海", "985"),
    ("华中师范大学", "10511", "湖北", "985"),
    ("西北农林科技大学", "10712", "陕西", "985"),
]

# 核心211院校（部分代表性院校）
SCHOOLS_211 = [
    ("北京交通大学", "10004", "北京", "211"),
    ("北京工业大学", "10005", "北京", "211"),
    ("北京科技大学", "10008", "北京", "211"),
    ("北京化工大学", "10010", "北京", "211"),
    ("北京邮电大学", "10013", "北京", "211"),
    ("华北电力大学", "10079", "北京", "211"),
    ("南京航空航天大学", "10287", "江苏", "211"),
    ("南京理工大学", "10288", "江苏", "211"),
    ("苏州大学", "10285", "江苏", "211"),
    ("杭州电子科技大学", "10336", "浙江", "211"),
    ("合肥工业大学", "10359", "安徽", "211"),
    ("福州大学", "10386", "福建", "211"),
    ("南昌大学", "10403", "江西", "211"),
    ("郑州大学", "10459", "河南", "211"),
    ("武汉理工大学", "10497", "湖北", "211"),
    ("湖南师范大学", "10542", "湖南", "211"),
    ("暨南大学", "10559", "广东", "211"),
    ("深圳大学", "10590", "广东", "211"),
    ("西南交通大学", "10613", "四川", "211"),
    ("西安电子科技大学", "10701", "陕西", "211"),
    ("长安大学", "10710", "陕西", "211"),
    ("西北大学", "10697", "陕西", "211"),
    ("西安邮电大学", "11664", "陕西", "211"),
    ("上海大学", "10280", "上海", "211"),
    ("东华大学", "10251", "上海", "211"),
    ("华东理工大学", "10251", "上海", "211"),
    ("南京师范大学", "10319", "江苏", "211"),
    ("哈尔滨工程大学", "10217", "黑龙江", "211"),
]

# CS强校（985+特色CS强校）
CS_FAMOUS = {
    "北京大学", "清华大学", "浙江大学", "上海交通大学", "复旦大学",
    "中国科学技术大学", "哈尔滨工业大学", "北京航空航天大学",
    "南京大学", "华中科技大学", "武汉大学", "电子科技大学",
    "北京邮电大学", "西安电子科技大学", "北京交通大学",
    "杭州电子科技大学", "哈尔滨工程大学"
}

# 34所自划线院校
SCHOOLS_34MS = {
    "北京大学", "清华大学", "复旦大学", "上海交通大学", "浙江大学",
    "南京大学", "中国科学技术大学", "哈尔滨工业大学", "西安交通大学",
    "北京航空航天大学", "北京理工大学", "同济大学", "天津大学",
    "东南大学", "华中科技大学", "武汉大学", "中山大学", "华南理工大学",
    "四川大学", "电子科技大学", "山东大学", "吉林大学", "厦门大学",
    "南开大学", "中南大学", "湖南大学", "大连理工大学", "东北大学",
    "重庆大学", "西北工业大学", "兰州大学", "中国人民大学",
    "北京师范大学", "华东师范大学"
}


def init_schools():
    """初始化学校数据"""
    print("[School] 开始导入学校数据...")
    
    all_schools = SCHOOLS_985 + SCHOOLS_211
    
    for name, code, province, level in all_schools:
        is_cs = 1 if name in CS_FAMOUS else 0
        is_34ms = 1 if name in SCHOOLS_34MS else 0
        
        school_id = db.add_school(name, code, province, level, is_cs, is_34ms)
        print(f"  [OK] {name} ({level}) - ID: {school_id}")
    
    print(f"\n[Stat] 共导入 {len(all_schools)} 所院校")


def init_sample_scores():
    """初始化示例分数线数据"""
    print("\n[Score] 开始导入示例分数线...")
    
    # 获取所有学校
    schools = db.get_schools()
    
    # 模拟2025年国家线（计算机科学与技术）
    NATIONAL_LINE_2025 = 305
    
    for school in schools:
        school_id = school['id']
        level = school['level']
        
        # 根据学校层次设定不同的校线
        if level == "985":
            school_line = NATIONAL_LINE_2025 + 30 + (school_id % 40)
        elif level == "211":
            school_line = NATIONAL_LINE_2025 + 10 + (school_id % 25)
        else:
            school_line = NATIONAL_LINE_2025 + (school_id % 15)
        
        # 添加近3年数据
        for year, base_line, nat_line in [
            (2025, school_line, NATIONAL_LINE_2025),
            (2024, school_line - 5, NATIONAL_LINE_2025 - 10),
            (2023, school_line - 10, NATIONAL_LINE_2025 - 11)
        ]:
            # 最高分 = 校线 + 50~80
            highest = base_line + 50 + (school_id % 30)
            # 最低分 = 校线
            lowest = base_line
            # 平均分 = 校线 + 30
            avg = base_line + 30
            
            db.add_score_line(
                school_id=school_id,
                year=year,
                national_line=nat_line,
                school_line=base_line,
                highest_score=highest,
                lowest_score=lowest,
                avg_score=avg
            )
        
        print(f"  [OK] {school['name']} - 分数线已添加")
    
    print(f"\n[Stat] 分数线数据导入完成")


def init_admission_ratios():
    """初始化报录比数据"""
    print("\n[Ratio] 开始导入报录比数据...")
    
    schools = db.get_schools()
    majors = [
        "计算机科学与技术", "软件工程", "网络空间安全",
        "人工智能", "数据科学与大数据技术"
    ]
    
    for school in schools:
        school_id = school['id']
        level = school['level']
        
        # 根据层次设定不同报录比
        if level == "985":
            applied_base = 2000 + (school_id % 20) * 100
            admitted_base = 80 + (school_id % 10) * 5
        elif level == "211":
            applied_base = 1500 + (school_id % 15) * 80
            admitted_base = 60 + (school_id % 8) * 4
        else:
            applied_base = 800 + (school_id % 10) * 50
            admitted_base = 50 + (school_id % 5) * 5
        
        for year in [2025, 2024, 2023]:
            for major in majors[:3]:  # 每校每个专业
                applied = applied_base + (year - 2025) * 50 + (school_id % 30)
                admitted = admitted_base + (year - 2025) * 3
                ratio = round(admitted / applied, 2) if applied > 0 else 0
                
                try:
                    db.add_admission_ratio(
                        school_id=school_id,
                        year=year,
                        major_name=major,
                        applied=applied,
                        admitted=admitted
                    )
                except Exception:
                    pass  # 可能已有数据，跳过
        
        print(f"  [OK] {school['name']} - 报录比已添加")
    
    print(f"[Stat] 报录比数据导入完成")


def init_employment_data():
    """初始化就业数据"""
    print("\n[Employ] 开始导入就业数据...")
    
    schools = db.get_schools()
    majors = [
        "计算机科学与技术", "软件工程", "人工智能",
        "网络空间安全", "数据科学与大数据技术"
    ]
    
    top_employers_985 = [
        "阿里巴巴", "腾讯", "字节跳动", "华为", "百度",
        "美团", "京东", "网易", "微软亚洲研究院", "蚂蚁集团"
    ]
    top_employers_211 = [
        "华为", "阿里巴巴", "腾讯", "字节跳动", "小米",
        "OPPO", "vivo", "联想", "海尔", "海尔集团"
    ]
    top_employers_common = [
        "华为OD", "字节跳动", "美团", "京东", "拼多多",
        "顺丰科技", "携程", "Keep", "商汤科技", "寒武纪"
    ]
    
    for school in schools:
        school_id = school['id']
        level = school['level']
        
        if level == "985":
            avg_salary_base = 25000 + (school_id % 15) * 1000
            employers = top_employers_985
        elif level == "211":
            avg_salary_base = 18000 + (school_id % 12) * 800
            employers = top_employers_211
        else:
            avg_salary_base = 12000 + (school_id % 10) * 600
            employers = top_employers_common
        
        for major in majors:
            avg_salary = avg_salary_base + (school_id % 5) * 500
            top_employer = employers[school_id % len(employers)]
            employment_rate = round(0.88 + (school_id % 10) * 0.01, 2)
            
            try:
                db.add_employment(
                    school_id=school_id,
                    major_name=major,
                    avg_salary=avg_salary,
                    top_employer=top_employer,
                    employment_rate=employment_rate
                )
            except Exception:
                pass
        
        print(f"  [OK] {school['name']} - 就业数据已添加")
    
    print(f"[Stat] 就业数据导入完成")


def main():
    print("=" * 50)
    print("[Kaoyan] 考研择校宝 - 数据初始化")
    print("=" * 50)
    
    # 初始化数据库表
    print("\n[DB] 初始化数据库表...")
    db.init_db()
    
    # 导入学校数据
    init_schools()
    
    # 导入分数线数据
    init_sample_scores()
    
    # 导入报录比数据
    init_admission_ratios()
    
    # 导入就业数据
    init_employment_data()
    
    print("\n" + "=" * 50)
    print("[Done] 数据初始化完成！")
    print("=" * 50)
    print("\n下一步:")
    print("1. 运行 main.py 启动服务")
    print("2. 访问 http://127.0.0.1:8001")
    print("3. 输入分数开始测试")


if __name__ == "__main__":
    main()
