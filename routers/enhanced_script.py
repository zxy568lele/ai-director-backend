"""
增强的剧本编辑 API 路由
"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional, List
from services.enhanced_script_editor import EnhancedScriptEditorService
from storage import save_script_version, get_script_versions, get_script_version, delete_script_versions

router = APIRouter()
editor_service = EnhancedScriptEditorService()


# ==================== 请求模型 ====================

class ContinueWritingRequest(BaseModel):
    """AI 续写请求"""
    script_content: str
    context_lines: int = 5
    model_id: Optional[str] = None


class RewriteScriptRequest(BaseModel):
    """AI 改写请求"""
    script_content: str
    rewrite_style: str = "enhance"  # enhance/simplify/dramatic/humorous
    model_id: Optional[str] = None


class RewriteSelectionRequest(BaseModel):
    """选段改写请求"""
    full_script: str
    selection_start: int
    selection_end: int
    rewrite_instruction: str
    model_id: Optional[str] = None


class SaveVersionRequest(BaseModel):
    """保存版本请求"""
    episode_id: str
    content: str
    change_summary: str = ""
    created_by: str = "user"
    script_content: str
    version_name: str
    description: Optional[str] = None


class RestoreVersionRequest(BaseModel):
    """恢复版本请求"""
    episode_id: str
    version_id: str


class CompareVersionsRequest(BaseModel):
    """比较版本请求"""
    episode_id: str
    version_id_1: str
    version_id_2: str


# ==================== AI 续写 ====================

@router.post("/continue-writing")
async def continue_writing(req: ContinueWritingRequest):
    """
    AI 续写 - 根据上文自动续写
    
    Args:
        script_content: 当前剧本内容
        context_lines: 用于上下文的行数
        model_id: 使用的模型
    
    Returns:
        续写的内容
    """
    try:
        result = await editor_service.continue_writing(
            script_content=req.script_content,
            context_lines=req.context_lines,
            model_id=req.model_id,
        )
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ==================== AI 改写 ====================

@router.post("/rewrite-script")
async def rewrite_script(req: RewriteScriptRequest):
    """
    AI 改写 - 全文改写
    
    Args:
        script_content: 原始剧本
        rewrite_style: 改写风格
        model_id: 使用的模型
    
    Returns:
        改写后的剧本
    """
    try:
        result = await editor_service.rewrite_script(
            script_content=req.script_content,
            rewrite_style=req.rewrite_style,
            model_id=req.model_id,
        )
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/rewrite-styles")
async def get_rewrite_styles():
    """获取可用的改写风格"""
    return {
        'styles': [
            {'id': 'enhance', 'name': '增强', 'description': '改进这个剧本，使其更精彩、更有吸引力'},
            {'id': 'simplify', 'name': '简化', 'description': '简化这个剧本，使其更简洁、更易理解'},
            {'id': 'dramatic', 'name': '戏剧化', 'description': '增加戏剧性，使这个剧本更紧张、更有冲突'},
            {'id': 'humorous', 'name': '幽默化', 'description': '增加幽默元素，使这个剧本更有趣、更轻松'},
        ]
    }


# ==================== 选段改写 ====================

@router.post("/rewrite-selection")
async def rewrite_selection(req: RewriteSelectionRequest):
    """
    选段改写 - 改写指定段落
    
    Args:
        full_script: 完整剧本
        selection_start: 选段开始位置
        selection_end: 选段结束位置
        rewrite_instruction: 改写指令
        model_id: 使用的模型
    
    Returns:
        改写后的段落和完整剧本
    """
    try:
        result = await editor_service.rewrite_selection(
            full_script=req.full_script,
            selection_start=req.selection_start,
            selection_end=req.selection_end,
            rewrite_instruction=req.rewrite_instruction,
            model_id=req.model_id,
        )
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ==================== 版本管理 ====================

@router.post("/save-version")
async def save_version(req: SaveVersionRequest):
    """
    保存版本
    
    Args:
        episode_id: 集ID
        script_content: 脚本内容
        version_name: 版本名称
        description: 版本描述
    
    Returns:
        保存的版本信息
    """
    try:
        result = await editor_service.save_version(
            episode_id=req.episode_id,
            script_content=req.script_content,
            version_name=req.version_name,
            description=req.description,
        )
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/versions/{episode_id}")
async def get_versions(episode_id: str, limit: int = 50):
    """获取版本历史（持久化版）"""
    versions = get_script_versions(episode_id, limit)
    return {"success": True, "versions": versions, "total": len(versions)}


@router.get("/version/{version_id}")
async def get_version(version_id: str):
    """获取单个版本"""
    version = get_script_version(version_id)
    if not version:
        raise HTTPException(status_code=404, detail="版本不存在")
    return {"success": True, "version": version}


@router.post("/save-version")
async def save_version(req: SaveVersionRequest):
    """保存新版本"""
    version = save_script_version(
        episode_id=req.episode_id,
        content=req.content,
        change_summary=req.change_summary,
        created_by=req.created_by,
    )
    return {"success": True, "version": version}


@router.delete("/versions/{episode_id}")
async def clear_old_versions(episode_id: str, keep_last: int = 20):
    """清理旧版本"""
    deleted = delete_script_versions(episode_id, keep_last)
    return {"success": True, "deleted_count": deleted}


@router.post("/restore-version")
async def restore_version(req: RestoreVersionRequest):
    """恢复到指定版本"""
    version = get_script_version(req.version_id)
    if not version:
        raise HTTPException(status_code=404, detail="版本不存在")
    return {"success": True, "content": version["content"], "version": version}


@router.post("/compare-versions")
async def compare_versions(req: CompareVersionsRequest):
    """比较两个版本"""
    try:
        result = await editor_service.compare_versions(
            episode_id=req.episode_id,
            version_id_1=req.version_id_1,
            version_id_2=req.version_id_2,
        )
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
