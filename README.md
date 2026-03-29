# 教学资料管理系统

Full-stack web application for managing tutoring materials and generating educational content using AI.

## 功能特性

- 📚 上传和管理现有教学资料 (PDF, DOCX, 图片, 文本)
- ✨ AI 驱动的讲义、试卷、公式表生成
- 🔍 按课程体系、科目、类型和关键词搜索
- ✏️ AI 优化和修改资料
- 📐 LaTeX 数学公式渲染
- 🎨 深色主题单页应用

## 支持的课程

- 北美小学 (K-Grade 8): 数学
- 北美高中 (Grade 9-12): 数学, 物理, 化学
- IB: 数学 AA/AI, 物理, 化学
- AP: 微积分 AB/BC, 物理 1/2/C, 统计, 化学

## 快速启动

```bash
export ANTHROPIC_API_KEY=your_key_here
./start.sh
```

访问 http://localhost:8000

## Railway 部署

1. 创建新项目, 连接 GitHub repo
2. 添加 Volume, Mount Path: `/data`
3. 环境变量:
   - `ANTHROPIC_API_KEY`: 你的 API key
   - `DATA_DIR`: `/data`

## 技术栈

- **后端**: FastAPI + SQLite
- **前端**: HTML5 + CSS3 + JavaScript
- **AI**: Anthropic Claude API
- **部署**: Docker + Railway
