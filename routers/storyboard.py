"""
分镜生成 API 路由
"""
from fastapi import APIRouter, HTTPException, UploadFile, File
from pydantic import BaseModel
from typing import Optional, List
from services.storyboard_generation import StoryboardGenerationService

router = APIRouter()
storyboard_service = StoryboardGenerationService()


# ==================== 请求模型 ====================

class GenerateStoryboardRequest(BaseModel):
    """生成分镜请求"""
    script_content: str
    visual_style: str = "comic"
    image_model: Optional[str] = None
    quality_check: bool = True
    custom_style_prompt: Optional[str] = None
    frames_per_scene: int = 3


class AnalyzeImageStyleRequest(BaseModel):
    """分析图片风格请求"""
    image_url: str


# ==================== 分镜生成 ====================

@router.post("/generate-storyboard")
async def generate_storyboard(req: GenerateStoryboardRequest):
    """
    生成分镜
    
    Args:
        script_content: 剧本内容
        visual_style: 视觉风格
        image_model: 图片生成模型
        quality_check: 是否启用质量检查
        custom_style_prompt: 自定义风格提示词
        frames_per_scene: 每个场景的帧数
    
    Returns:
        生成的分镜帧列表
    """
    try:
        result = await storyboard_service.generate_storyboard_frames(
            script_content=req.script_content,
            visual_style=req.visual_style,
            image_model=req.image_model,
            quality_check=req.quality_check,
            custom_style_prompt=req.custom_style_prompt,
            frames_per_scene=req.frames_per_scene,
        )
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/visual-styles")
async def get_visual_styles():
    """获取支持的视觉风格"""
    return {
        'styles': [
            {'id': k, **v} for k, v in storyboard_service.VISUAL_STYLES.items()
        ]
    }


@router.get("/image-models")
async def get_image_models():
    """获取支持的图片生成模型"""
    return {
        'models': [
            {'id': k, **v} for k, v in storyboard_service.IMAGE_MODELS.items()
        ]
    }


# ==================== 风格分析 ====================

@router.post("/analyze-image-style")
async def analyze_image_style(req: AnalyzeImageStyleRequest):
    """
    分析图片风格
    
    Args:
        image_url: 图片URL或base64
    
    Returns:
        分析的风格信息
    """
    try:
        result = await storyboard_service.analyze_image_style(req.image_url)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/upload-style-reference")
async def upload_style_reference(file: UploadFile = File(...)):
    """
    上传风格参考图片
    
    Args:
        file: 图片文件
    
    Returns:
        上传结果和风格分析
    """
    try:
        # 保存文件
        import os
        import uuid
        
        upload_dir = "/tmp/style_references"
        os.makedirs(upload_dir, exist_ok=True)
        
        file_id = str(uuid.uuid4())
        file_path = os.path.join(upload_dir, f"{file_id}_{file.filename}")
        
        with open(file_path, "wb") as f:
            content = await file.read()
            f.write(content)
        
        # 分析风格
        result = await storyboard_service.analyze_image_style(file_path)
        
        return {
            'success': True,
            'file_id': file_id,
            'filename': file.filename,
            'file_path': file_path,
            'analysis': result.get('analysis', {}),
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ==================== 质量控制 ====================

@router.get("/quality-check-info")
async def get_quality_check_info():
    """获取质量检查信息"""
    return {
        'quality_metrics': [
            {'id': 'clarity', 'name': '清晰度', 'description': '图片清晰度评分'},
            {'id': 'composition', 'name': '构图', 'description': '构图合理性评分'},
            {'id': 'color_harmony', 'name': '色彩和谐', 'description': '色彩搭配评分'},
            {'id': 'style_consistency', 'name': '风格一致', 'description': '风格一致性评分'},
            {'id': 'content_relevance', 'name': '内容相关', 'description': '与提示词相关性评分'},
        ],
        'auto_repair_enabled': True,
        'repair_strategies': [
            {'id': 'enhance_clarity', 'name': '增强清晰度'},
            {'id': 'improve_composition', 'name': '改进构图'},
            {'id': 'adjust_colors', 'name': '调整色彩'},
            {'id': 'refine_details', 'name': '精细化细节'},
        ]
    }
