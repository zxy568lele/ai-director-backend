"""
一致性资产 API 路由
包括角色、场景、道具、炼字工坊
"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional, List
from services.consistency_asset import ConsistencyAssetService

router = APIRouter()
asset_service = ConsistencyAssetService()


# ==================== 请求模型 ====================

class GenerateCharacterDescriptionRequest(BaseModel):
    """生成角色描述请求"""
    character_name: str
    personality: str
    role: str
    story_context: str
    model_id: Optional[str] = None


class GenerateCharacterConsistencyRequest(BaseModel):
    """生成角色一致性提示词请求"""
    character_name: str
    visual_description: str
    model_id: Optional[str] = None


class GenerateSceneDescriptionRequest(BaseModel):
    """生成场景描述请求"""
    scene_name: str
    scene_type: str
    story_context: str
    mood: str
    model_id: Optional[str] = None


class RefineTextRequest(BaseModel):
    """文本精炼请求"""
    text: str
    refinement_type: str = "general"  # general/poetic/dramatic/humorous
    tone: str = "professional"  # professional/casual/formal/creative
    model_id: Optional[str] = None


class BatchRefineTextRequest(BaseModel):
    """批量文本精炼请求"""
    texts: List[str]
    refinement_type: str = "general"
    tone: str = "professional"
    model_id: Optional[str] = None


# ==================== 角色管理 ====================

@router.post("/generate-character-description")
async def generate_character_description(req: GenerateCharacterDescriptionRequest):
    """
    生成角色视觉描述
    
    Args:
        character_name: 角色名称
        personality: 性格特征
        role: 角色定位
        story_context: 故事背景
        model_id: 使用的模型
    
    Returns:
        角色视觉描述
    """
    try:
        result = await asset_service.generate_character_description(
            character_name=req.character_name,
            personality=req.personality,
            role=req.role,
            story_context=req.story_context,
            model_id=req.model_id
        )
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/generate-character-consistency")
async def generate_character_consistency(req: GenerateCharacterConsistencyRequest):
    """
    生成角色一致性提示词
    
    Args:
        character_name: 角色名称
        visual_description: 视觉描述
        model_id: 使用的模型
    
    Returns:
        一致性提示词
    """
    try:
        result = await asset_service.generate_character_consistency_prompt(
            character_name=req.character_name,
            visual_description=req.visual_description,
            model_id=req.model_id
        )
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ==================== 场景管理 ====================

@router.post("/generate-scene-description")
async def generate_scene_description(req: GenerateSceneDescriptionRequest):
    """
    生成场景视觉描述
    
    Args:
        scene_name: 场景名称
        scene_type: 场景类型
        story_context: 故事背景
        mood: 场景氛围
        model_id: 使用的模型
    
    Returns:
        场景视觉描述
    """
    try:
        result = await asset_service.generate_scene_description(
            scene_name=req.scene_name,
            scene_type=req.scene_type,
            story_context=req.story_context,
            mood=req.mood,
            model_id=req.model_id
        )
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ==================== 炼字工坊 ====================

@router.post("/refine-text")
async def refine_text(req: RefineTextRequest):
    """
    文本精炼 - 炼字工坊
    
    Args:
        text: 原始文本
        refinement_type: 精炼类型 (general/poetic/dramatic/humorous)
        tone: 语调 (professional/casual/formal/creative)
        model_id: 使用的模型
    
    Returns:
        精炼后的文本
    """
    try:
        result = await asset_service.refine_text(
            text=req.text,
            refinement_type=req.refinement_type,
            tone=req.tone,
            model_id=req.model_id
        )
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/batch-refine-text")
async def batch_refine_text(req: BatchRefineTextRequest):
    """
    批量文本精炼
    
    Args:
        texts: 文本列表
        refinement_type: 精炼类型
        tone: 语调
        model_id: 使用的模型
    
    Returns:
        精炼结果列表
    """
    try:
        result = await asset_service.batch_refine_text(
            texts=req.texts,
            refinement_type=req.refinement_type,
            tone=req.tone,
            model_id=req.model_id
        )
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ==================== 工具端点 ====================

@router.get("/refinement-types")
async def get_refinement_types():
    """获取可用的精炼类型"""
    return {
        'types': [
            {'id': 'general', 'name': '通用精炼', 'description': '改进表达，使其更清晰、更有力'},
            {'id': 'poetic', 'name': '诗意精炼', 'description': '用诗意的语言重写，增加文学性'},
            {'id': 'dramatic', 'name': '戏剧精炼', 'description': '用戏剧化的语言重写，增加张力'},
            {'id': 'humorous', 'name': '幽默精炼', 'description': '用幽默的语言重写，增加趣味性'},
        ]
    }


@router.get("/tone-options")
async def get_tone_options():
    """获取可用的语调选项"""
    return {
        'tones': [
            {'id': 'professional', 'name': '专业', 'description': '正式、专业的语调'},
            {'id': 'casual', 'name': '轻松', 'description': '轻松、随意的语调'},
            {'id': 'formal', 'name': '庄重', 'description': '庄重、正式的语调'},
            {'id': 'creative', 'name': '创意', 'description': '创意、富有想象力的语调'},
        ]
    }
