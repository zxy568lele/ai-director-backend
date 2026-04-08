"""
图片生成路由
"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from services.image_gen import generate_image

router = APIRouter()


class ImageRequest(BaseModel):
    """图片生成请求"""
    prompt: str  # 英文提示词
    style: str = "漫画"  # 风格
    width: int = 768
    height: int = 512
    reference_image: str | None = None  # 参考图 URL（保持角色一致性）


class ImageResponse(BaseModel):
    """图片生成响应"""
    image_url: str
    seed: int


@router.post("/generate", response_model=ImageResponse)
async def create_image(request: ImageRequest):
    """
    生成单张图片
    
    - **prompt**: 英文提示词
    - **style**: 风格
    - **reference_image**: 参考图 URL（可选，用于保持角色一致性）
    """
    try:
        result = await generate_image(
            prompt=request.prompt,
            style=request.style,
            width=request.width,
            height=request.height,
            reference_url=request.reference_image
        )
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/batch")
async def batch_generate(prompts: list[str], style: str = "漫画"):
    """批量生成图片"""
    # TODO: 实现批量生成
    return {"message": "功能开发中"}
