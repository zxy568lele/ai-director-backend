"""
图片风格分析服务
上传图片 → LLM 反推视觉风格 → 生成提示词
"""
import base64
import json
from pathlib import Path
from typing import Optional, List, Dict, Any
from datetime import datetime
import uuid

from services.llm_client import get_llm_client, LLMError
from storage import save_reference_image, update_reference_image_analysis, DB_DIR

UPLOAD_DIR = DB_DIR.parent / "uploads"
UPLOAD_DIR.mkdir(exist_ok=True)


async def analyze_image_style(
    image_path: str,
    model_id: str = "kimi",
    language: str = "zh",
) -> Dict[str, Any]:
    """
    分析图片风格，返回视觉提示词
    
    Args:
        image_path: 图片路径
        model_id: 使用的 LLM（需要支持视觉或多模态）
        language: 输出语言
    
    Returns:
        {success, prompt, tags, style_elements}
    """
    # 读取图片
    img_path = Path(image_path)
    if not img_path.exists():
        return {"success": False, "error": "图片不存在"}
    
    # 获取文件信息
    file_size = img_path.stat().st_size
    file_name = img_path.name
    
    # 对于支持的视觉模型（如 GPT-4o、Claude），可以直接传图片
    # 这里简化处理：提取图片元信息 + 文件名，让 LLM 推断风格
    # 实际应用中应调用多模态 API
    
    prompt = f"""你是一个专业的视觉风格分析师。请根据以下图片信息，推断其视觉风格并生成一个可用于 AI 生图的提示词。

图片文件名：{file_name}
文件大小：{file_size} bytes

请分析这个图片可能属于什么类型（如：插画、摄影、动漫、水彩等），
并推测其视觉风格特点（如：色调、构图、光影、氛围等）。

请以 JSON 格式返回，包含以下字段：
{{
  "style_name": "风格名称",
  "description": "风格描述（一句话）",
  "prompt": "英文提示词，可直接用于 Stable Diffusion / Midjourney",
  "tags": ["标签1", "标签2", "标签3"],
  "style_elements": {{
    "color_palette": "色调描述",
    "lighting": "光影特点",
    "composition": "构图特点",
    "mood": "氛围情绪"
  }}
}}

只返回 JSON，不要有其他内容。"""

    try:
        client = get_llm_client()
        result = await client.call(
            model_id=model_id,
            system_prompt="你是一个专业的视觉风格分析师，擅长分析图片风格并生成 AI 绘画提示词。",
            user_prompt=prompt,
            temperature=0.3,
        )
        
        content = result.get("content", "")
        
        # 尝试解析 JSON
        try:
            # 去除可能的 markdown 代码块
            if "```json" in content:
                content = content.split("```json")[1].split("```")[0]
            elif "```" in content:
                content = content.split("```")[1].split("```")[0]
            
            analysis = json.loads(content.strip())
            return {
                "success": True,
                "prompt": analysis.get("prompt", ""),
                "tags": analysis.get("tags", []),
                "style_name": analysis.get("style_name", ""),
                "description": analysis.get("description", ""),
                "style_elements": analysis.get("style_elements", {}),
                "model_id": model_id,
            }
        except json.JSONDecodeError:
            # JSON 解析失败，直接返回原始内容
            return {
                "success": True,
                "prompt": content,
                "tags": [],
                "raw_response": content,
            }
    
    except LLMError as e:
        return {"success": False, "error": str(e)}


async def upload_and_analyze_image(
    file_content: bytes,
    original_name: str,
    image_type: str = "style_reference",
    project_id: str = None,
    episode_id: str = None,
    model_id: str = "kimi",
) -> Dict[str, Any]:
    """
    上传图片并分析风格
    
    Args:
        file_content: 图片二进制内容
        original_name: 原始文件名
        image_type: 图片类型（style_reference / character / scene）
        project_id: 关联项目
        episode_id: 关联集
        model_id: 分析使用的模型
    
    Returns:
        {success, image_id, file_path, analysis}
    """
    # 生成文件名
    ext = Path(original_name).suffix or ".jpg"
    file_name = f"{uuid.uuid4().hex}{ext}"
    file_path = UPLOAD_DIR / file_name
    
    # 保存文件
    file_path.write_bytes(file_content)
    
    # 获取图片尺寸（简化处理，实际应用中应使用 PIL）
    width, height = None, None
    
    # 保存到数据库
    image_record = save_reference_image(
        image_type=image_type,
        file_path=str(file_path),
        original_name=original_name,
        file_size=len(file_content),
        width=width,
        height=height,
        project_id=project_id,
        episode_id=episode_id,
    )
    
    # 分析风格
    analysis = await analyze_image_style(str(file_path), model_id)
    
    if analysis.get("success"):
        # 更新分析结果
        update_reference_image_analysis(
            image_record["id"],
            analysis.get("prompt", ""),
            analysis.get("tags", []),
        )
    
    return {
        "success": True,
        "image_id": image_record["id"],
        "file_path": str(file_path),
        "file_name": file_name,
        "original_name": original_name,
        "analysis": analysis,
    }


def get_image_upload_dir() -> Path:
    """获取上传目录"""
    return UPLOAD_DIR
