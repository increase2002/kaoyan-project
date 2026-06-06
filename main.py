"""
考研择校工具 - FastAPI 后端
kaoyan_project - 龙大出品 🐉
"""
from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from pathlib import Path
from typing import Optional, List
from pydantic import BaseModel

import database as db

# ========== 初始化 ==========
app = FastAPI(title="考研择校宝", version="1.0.0")

# 静态文件
BASE_DIR = Path(__file__).parent
TEMPLATES_DIR = BASE_DIR / "templates"

# 确保templates目录存在
TEMPLATES_DIR.mkdir(parents=True, exist_ok=True)


# ========== 数据模型 ==========
class UserPreference(BaseModel):
    """用户偏好输入"""
    total_score: int                      # 总分
    target_provinces: List[str] = []      # 目标省份（可多选）
    school_levels: List[str] = []          # 学校层次 ['985', '211', '普通']
    study_type: str = "不限"              # 全日制/非全日制/不限
    max_tuition: int = 100000             # 最高学费预算
    accept_34ms: bool = True              # 是否接受34所自划线


class SchoolRecommend(BaseModel):
    """推荐结果"""
    id: int
    name: str
    code: str
    province: str
    level: str
    is_cs_famous: bool
    difficulty: str  # 容易/中等/困难
    match_score: float
    latest_score_line: Optional[dict] = None


# ========== API 路由 ==========

@app.get("/", response_class=HTMLResponse)
async def index():
    """返回前端页面"""
    index_file = TEMPLATES_DIR / "index.html"
    if index_file.exists():
        return index_file.read_text(encoding="utf-8")
    return """
    <html><head><meta charset="utf-8"><title>考研择校宝</title></head>
    <body><h1>考研择校宝 🐉</h1><p>前端页面开发中...</p></body></html>
    """


@app.get("/api/schools")
async def get_schools(
    level: Optional[str] = None,
    province: Optional[str] = None,
    is_cs_famous: Optional[bool] = None
):
    """获取学校列表（支持筛选）"""
    schools = db.get_schools(level=level, province=province, 
                              is_cs_famous=is_cs_famous)
    return {"code": 0, "data": schools}


@app.get("/api/school/{school_id}")
async def get_school(school_id: int):
    """获取学校详细信息"""
    school = db.get_school_detail(school_id)
    if not school:
        raise HTTPException(status_code=404, detail="学校不存在")
    return {"code": 0, "data": school}


@app.post("/api/recommend")
async def recommend(pref: UserPreference):
    """根据用户偏好推荐学校"""
    schools = db.get_schools()
    
    if not schools:
        return {
            "code": 0, 
            "data": {
                "chongci": [],
                "wentan": [],
                "baodi": []
            },
            "message": "数据库暂无学校，请先导入数据"
        }
    
    results = {"chongci": [], "wentan": [], "baodi": []}
    
    for school in schools:
        # 计算匹配度
        match_score = calc_match_score(school, pref)
        difficulty = calc_difficulty(school, pref.total_score)
        
        # 获取最新分数线
        school_detail = db.get_school_detail(school['id'])
        latest_line = school_detail['score_lines'][0] if school_detail.get('score_lines') else None
        
        rec = {
            "id": school['id'],
            "name": school['name'],
            "code": school['code'],
            "province": school['province'],
            "level": school['level'],
            "is_cs_famous": bool(school['is_cs_famous']),
            "difficulty": difficulty,
            "match_score": round(match_score, 2),
            "latest_score_line": latest_line
        }
        
        # 分类
        if difficulty == "困难":
            results["chongci"].append(rec)
        elif difficulty == "中等":
            results["wentan"].append(rec)
        else:
            results["baodi"].append(rec)
    
    # 按匹配度排序
    for key in results:
        results[key].sort(key=lambda x: x["match_score"], reverse=True)
    
    return {"code": 0, "data": results}


@app.get("/api/provinces")
async def get_provinces():
    """获取所有省份"""
    provinces = db.get_all_provinces()
    return {"code": 0, "data": provinces}


@app.post("/api/compare")
async def compare_schools(school_ids: List[int]):
    """对比多所学校的各项数据"""
    if len(school_ids) < 2:
        raise HTTPException(status_code=400, detail="至少选择2所学校")
    if len(school_ids) > 10:
        raise HTTPException(status_code=400, detail="最多对比10所学校")
    
    results = []
    for sid in school_ids:
        school = db.get_school_detail(sid)
        if school:
            results.append(school)
    
    return {"code": 0, "data": results}


@app.get("/api/crawl/{school_id}")
async def crawl_school(school_id: int):
    """触发采集单个学校数据（后续接爬虫）"""
    school = db.get_school_detail(school_id)
    if not school:
        raise HTTPException(status_code=404, detail="学校不存在")
    return {"code": 0, "message": "采集功能开发中", "data": school}


# ========== 推荐算法辅助函数 ==========

def calc_match_score(school: dict, pref: UserPreference) -> float:
    """计算学校与用户偏好的匹配度 (0-100)"""
    score = 50.0  # 基础分
    
    # 省份匹配
    if not pref.target_provinces or school['province'] in pref.target_provinces:
        score += 20
    
    # 层次匹配
    if not pref.school_levels or school['level'] in pref.school_levels:
        score += 15
    
    # CS强校加分
    if school.get('is_cs_famous'):
        score += 10
    
    # 34所自划线处理
    if school.get('is_34ms') and not pref.accept_34ms:
        score -= 20
    
    return max(0, min(100, score))


def calc_difficulty(school: dict, user_score: int) -> str:
    """
    根据用户分数和学校分数线估算难度
    - 困难 (冲刺): 用户分数 < 校线5分以内或低于校线
    - 中等 (稳妥): 用户分数在校线以上5~30分
    - 容易 (保底): 用户分数高于校线30分以上
    """
    school_detail = db.get_school_detail(school['id'])
    if not school_detail or not school_detail.get('score_lines'):
        return "中等"
    
    latest = school_detail['score_lines'][0]
    school_line = latest.get('school_line') or latest.get('national_line', 300)
    diff = user_score - school_line
    
    if diff < 5:
        return "困难"
    elif diff >= 30:
        return "容易"
    else:
        return "中等"


@app.on_event("startup")
async def startup():
    """启动时初始化数据库"""
    db.init_db()
    print("[Ready] 考研择校宝启动成功！")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="127.0.0.1", port=8001, reload=False)
