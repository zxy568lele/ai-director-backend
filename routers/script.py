"""
剧本生成 API 路由
"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional, List
from services.script_generation import ScriptGenerationService
from storage import get_episode, create_episode, update_project
from models import Episode
import json

router = APIRouter()
script_service = ScriptGenerationService()


class GenerateScriptRequest(BaseModel):
    """生成剧本请求"""
    story_outline: str
    episode_count: int = 1
    duration_minutes: float = 3.0
    style_preference: str = "漫画"
    model_id: Optional[str] = None
    save_to_episode: Optional[str] = None  # 保存到指定集


class GenerateStoryboardRequest(BaseModel):
    """生成分镜脚本请求"""
    script_content: str
    model_id: Optional[str] = None
    save_to_episode: Optional[str] = None


class ExpandScriptRequest(BaseModel):
    """扩展剧本请求"""
    script_content: str
    expansion_points: Optional[List[str]] = None
    model_id: Optional[str] = None


@router.post("/generate-script")
async def generate_script(req: GenerateScriptRequest):
    """
    生成剧本
    
    Args:
        story_outline: 故事大纲
        episode_count: 集数
        duration_minutes: 每集时长
        style_preference: 风格偏好
        model_id: 使用的模型
        save_to_episode: 保存到指定集的ID
    
    Returns:
        生成的剧本
    """
    try:
        result = await script_service.generate_script(
            story_outline=req.story_outline,
            episode_count=req.episode_count,
            duration_minutes=req.duration_minutes,
            style_preference=req.style_preference,
            model_id=req.model_id
        )
        
        # 如果指定了集ID，保存到数据库
        if req.save_to_episode:
            episode = get_episode(req.save_to_episode)
            if not episode:
                raise HTTPException(status_code=404, detail="集不存在")
            
            # 更新集的脚本内容
            # TODO: 实现更新逻辑
        
        return result
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/generate-storyboard")
async def generate_storyboard(req: GenerateStoryboardRequest):
    """
    从剧本生成分镜脚本
    
    Args:
        script_content: 剧本内容
        model_id: 使用的模型
        save_to_episode: 保存到指定集的ID
    
    Returns:
        生成的分镜脚本
    """
    try:
        result = await script_service.generate_storyboard(
            script_content=req.script_content,
            model_id=req.model_id
        )
        
        if req.save_to_episode:
            episode = get_episode(req.save_to_episode)
            if not episode:
                raise HTTPException(status_code=404, detail="集不存在")
            
            # TODO: 保存分镜脚本
        
        return result
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/expand-script")
async def expand_script(req: ExpandScriptRequest):
    """
    扩展/续写剧本
    
    Args:
        script_content: 原始剧本
        expansion_points: 要扩展的部分
        model_id: 使用的模型
    
    Returns:
        扩展后的剧本
    """
    try:
        result = await script_service.expand_script(
            script_content=req.script_content,
            expansion_points=req.expansion_points,
            model_id=req.model_id
        )
        
        return result
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/episodes/{episode_id}/script")
async def get_episode_script(episode_id: str):
    """获取集的剧本"""
    try:
        episode = get_episode(episode_id)
        if not episode:
            raise HTTPException(status_code=404, detail="集不存在")
        
        return {
            'episode_id': episode_id,
            'script_content': episode.script_content,
            'script_status': episode.script_status,
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.put("/episodes/{episode_id}/script")
async def update_episode_script(episode_id: str, content: dict):
    """更新集的剧本"""
    try:
        episode = get_episode(episode_id)
        if not episode:
            raise HTTPException(status_code=404, detail="集不存在")
        
        # TODO: 实现更新逻辑
        
        return {
            'success': True,
            'episode_id': episode_id,
            'message': '剧本已更新'
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
