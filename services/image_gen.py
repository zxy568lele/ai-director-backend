"""
图片生成服务 - 调用 AI 生图 API
"""
import os
import random
import httpx
from dotenv import load_dotenv

load_dotenv()

# API 配置
JIMENG_API_KEY = os.getenv("JIMENG_API_KEY", "")
TONGYI_API_KEY = os.getenv("TONGYI_API_KEY", "")

# 是否使用 Mock 模式（没有 API Key 时）
USE_MOCK = not JIMENG_API_KEY and not TONGYI_API_KEY


async def generate_image(
    prompt: str,
    style: str = "漫画",
    width: int = 768,
    height: int = 512,
    reference_url: str | None = None
) -> dict:
    """
    生成单张图片
    
    Args:
        prompt: 英文提示词
        style: 风格
        width: 宽度
        height: 高度
        reference_url: 参考图 URL（用于保持角色一致性）
    
    Returns:
        包含 image_url 和 seed 的字典
    """
    if USE_MOCK:
        # Mock 模式：返回占位图
        return await _mock_generate(prompt, width, height)
    
    # 实际调用 API
    if JIMENG_API_KEY:
        return await _call_jimeng(prompt, width, height, reference_url)
    elif TONGYI_API_KEY:
        return await _call_tongyi(prompt, width, height)
    else:
        return await _mock_generate(prompt, width, height)


async def _call_jimeng(
    prompt: str,
    width: int,
    height: int,
    reference_url: str | None = None
) -> dict:
    """调用即梦 API"""
    async with httpx.AsyncClient() as client:
        response = await client.post(
            "https://api.jimeng.jianying.com/v1/images/generations",
            headers={
                "Authorization": f"Bearer {JIMENG_API_KEY}",
                "Content-Type": "application/json"
            },
            json={
                "prompt": prompt,
                "width": width,
                "height": height,
                "num_images": 1,
                "reference_image": reference_url  # 用于角色一致性
            },
            timeout=120
        )
        
        if response.status_code != 200:
            raise Exception(f"即梦 API 错误: {response.text}")
        
        data = response.json()
        return {
            "image_url": data["data"][0]["url"],
            "seed": data["data"][0].get("seed", 0)
        }


async def _call_tongyi(prompt: str, width: int, height: int) -> dict:
    """调用通义万象 API"""
    # TODO: 实现通义万象 API 调用
    async with httpx.AsyncClient() as client:
        response = await client.post(
            "https://dashscope.aliyuncs.com/api/v1/services/aigc/text2image/image-synthesis",
            headers={
                "Authorization": f"Bearer {TONGYI_API_KEY}",
                "Content-Type": "application/json"
            },
            json={
                "model": "wanx-v1",
                "input": {"prompt": prompt},
                "parameters": {
                    "size": f"{width}*{height}",
                    "n": 1
                }
            },
            timeout=120
        )
        
        if response.status_code != 200:
            raise Exception(f"通义万象 API 错误: {response.text}")
        
        data = response.json()
        return {
            "image_url": data["output"]["results"][0]["url"],
            "seed": 0
        }


async def _mock_generate(prompt: str, width: int, height: int) -> dict:
    """
    Mock 生成（没有 API Key 时使用）
    返回占位图 URL
    """
    seed = random.randint(1, 100000)
    
    # 使用 picsum.photos 作为占位图
    mock_url = f"https://picsum.photos/seed/{seed}/{width}/{height}"
    
    return {
        "image_url": mock_url,
        "seed": seed,
        "mock": True  # 标记为 Mock
    }
