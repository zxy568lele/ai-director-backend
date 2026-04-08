"""
AI Director 后端服务
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv
import os

# 加载环境变量
load_dotenv()

# 创建 FastAPI 应用
app = FastAPI(
    title="AI Director API",
    description="AI 短剧/漫剧制作平台后端",
    version="1.0.0"
)

# CORS 配置
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 开发环境允许所有来源
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
async def root():
    """根路径"""
    return {
        "message": "AI Director API",
        "version": "1.0.0",
        "docs": "/docs"
    }


@app.get("/health")
async def health():
    """健康检查"""
    return {"status": "ok"}


# 导入路由
from routers import script, image, config, project as project_router, character, scene, prop, asset, storyboard, enhanced_script, data, qwen, agent_team

app.include_router(script.router, prefix="/api/script", tags=["剧本生成"])
app.include_router(enhanced_script.router, prefix="/api/script", tags=["增强剧本编辑"])
app.include_router(image.router, prefix="/api/image", tags=["图片生成"])
app.include_router(config.router, prefix="/api/config", tags=["模型配置"])
app.include_router(asset.router, prefix="/api/asset", tags=["一致性资产"])
app.include_router(storyboard.router, prefix="/api/storyboard", tags=["分镜生成"])
app.include_router(project_router.router, prefix="/api", tags=["项目管理"])
app.include_router(character.router, prefix="/api/character", tags=["角色管理"])
app.include_router(scene.router, prefix="/api/scene", tags=["场景管理"])
app.include_router(prop.router, prefix="/api/prop", tags=["道具管理"])
app.include_router(data.router, prefix="/api/data", tags=["数据导入导出"])
app.include_router(qwen.router, prefix="/api/qwen", tags=["Qwen多模态"])
app.include_router(agent_team.router, prefix="/api/team", tags=["AI导演团队"])


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
