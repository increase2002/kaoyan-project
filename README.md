# 考研择校宝

输入分数 → AI 推荐最适合的学校。冲刺 / 稳妥 / 保底，一目了然。

---

## 快速启动

```bash
# 1. 安装依赖
pip install fastapi uvicorn jinja2 aiosqlite pydantic

# 2. 初始化数据（首次）
python scripts/init_data.py

# 3. 启动服务
python main.py
```

然后打开 **http://127.0.0.1:8001** 使用。

---

## 项目结构

```
kaoyan_project/
├── main.py              # FastAPI 后端入口
├── database.py          # 数据库初始化和操作
├── crawler.py           # 数据采集脚本（开发中）
├── recommend.py         # 推荐算法
├── requirements.txt     # Python 依赖
├── templates/
│   └── index.html       # 前端页面
├── data/
│   └── kaoyan.db        # SQLite 数据库
├── scripts/
│   ├── init_data.py     # 初始化68所院校数据
│   ├── batch_crawl.py   # 批量采集脚本（开发中）
│   └── import_real_data.py  # 真实数据导入
└── README.md
```

---

## 功能

### 核心功能

- **智能推荐** - 输入分数和偏好，AI 推荐冲刺/稳妥/保底学校
- **学校详情** - 历年分数线、报录比、就业数据
- **学校对比** - 最多10所学校横向对比
- **数据筛选** - 按省份、层次、学制、学费筛选

### API 接口

| 接口 | 方法 | 说明 |
|------|------|------|
| `/` | GET | 前端页面 |
| `/api/schools` | GET | 学校列表（支持筛选） |
| `/api/school/{id}` | GET | 学校详细信息 |
| `/api/recommend` | POST | 根据偏好推荐学校 |
| `/api/provinces` | GET | 获取所有省份 |
| `/api/compare` | POST | 对比多所学校 |

### 筛选参数（/api/schools）

```
?level=985          # 学校层次
?province=北京      # 省份
?is_cs_famous=1    # CS强校
```

### 推荐参数（/api/recommend）

```json
{
  "total_score": 350,
  "target_provinces": ["北京", "上海"],
  "school_levels": ["985", "211"],
  "study_type": "不限",
  "max_tuition": 100000,
  "accept_34ms": true
}
```

---

## 数据说明

当前为 **MVP 版本**，数据为模拟数据：

- 68所核心院校（985/211）
- 历年分数线为估算值
- 报录比/就业数据暂无

真实数据采集脚本（crawler.py）开发中。

---

## 开发说明

### 启动开发模式（热重载）

```bash
uvicorn main:app --reload --host 127.0.0.1 --port 8001
```

### 数据库操作

```python
import database as db

db.init_db()                    # 初始化表
schools = db.get_schools()      # 获取所有学校
school = db.get_school_detail(id)  # 学校详情
```

### 添加新学校

```python
db.add_school("学校名", "代码", "省份", "层次")
```

---

## 后续计划

- [ ] 研招网真实数据采集
- [ ] 报录比数据导入
- [ ] 就业数据补充
- [ ] 用户登录/收藏功能
- [ ] 跨专业难度分析

---

🐉 龙大出品 | 2026
