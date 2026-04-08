"""
Qwen3.5-Omni 集成 API
支持：视频反推、图片反推、语音创作、Vibe Coding
"""
from fastapi import APIRouter, HTTPException, UploadFile, File, Form
from pydantic import BaseModel
from typing import Optional, List
import requests
import base64
import os
import json

router = APIRouter()

# Qwen API 配置
QWEN_API_KEY = os.getenv("QWEN_API_KEY", "")
QWEN_BASE_URL = "https://dashscope.aliyuncs.com/compatible-mode/v1"


class VideoReverseRequest(BaseModel):
    """视频反推请求"""
    video_url: Optional[str] = None
    prompt: str = "分析这个视频的每一个细节，包括：人物表情、情感变化、叙事节奏、运镜方式、光影变化"


class ImageReverseRequest(BaseModel):
    """图片反推请求"""
    image_url: Optional[str] = None
    prompt: str = "详细描述这张图的文生图提示词，包含：主体、风格、光影、色彩、材质等所有参数"


class VoiceCreateRequest(BaseModel):
    """语音创作请求"""
    audio_base64: Optional[str] = None
    audio_url: Optional[str] = None
    task_type: str = "script"  # script/storyboard/prompt
    context: str = ""


class VibeCodeRequest(BaseModel):
    """Vibe Coding 请求"""
    description: str
    language: str = "zh"


def encode_image_to_base64(image_url: str) -> str:
    """下载图片并转为 base64"""
    try:
        response = requests.get(image_url, timeout=30)
        if response.status_code == 200:
            return base64.b64encode(response.content).decode('utf-8')
    except Exception as e:
        print(f"图片下载失败: {e}")
    return ""


def call_qwen_multimodal(messages: list, model: str = "qwen-omni-7b") -> dict:
    """调用 Qwen 多模态 API"""
    if not QWEN_API_KEY:
        # 如果没有 API key，返回模拟数据用于开发
        return {
            "success": True,
            "content": "【开发模式】请配置 QWEN_API_KEY 环境变量以启用真实 API",
            "model": model
        }
    
    url = f"{QWEN_BASE_URL}/chat/{model}"
    headers = {
        "Authorization": f"Bearer {QWEN_API_KEY}",
        "Content-Type": "application/json"
    }
    
    try:
        response = requests.post(url, headers=headers, json={"messages": messages}, timeout=120)
        if response.status_code == 200:
            result = response.json()
            return {
                "success": True,
                "content": result.get("choices", [{}])[0].get("message", {}).get("content", ""),
                "model": model
            }
        else:
            return {"success": False, "error": f"API error: {response.status_code}"}
    except Exception as e:
        return {"success": False, "error": str(e)}


# ==================== 视频反推 ====================

@router.post("/reverse-video")
async def reverse_video_prompt(
    video: UploadFile = File(None),
    video_url: str = Form(None),
    prompt: str = Form("分析这个视频的每一个细节，包括：人物表情、情感变化、叙事节奏、运镜方式、光影变化"),
    task: str = Form("storyboard"),  # storyboard/prompt/story
):
    """
    视频反推提示词
    - 上传视频文件 或 提供视频URL
    - task: storyboard(分镜) / prompt(提示词) / story(故事)
    """
    # 这里需要处理视频文件上传到 OSS，返回 URL
    # 简化版本：假设 video_url 已提供
    if not video_url and not video:
        raise HTTPException(status_code=400, detail="需要提供视频文件或视频URL")
    
    # 构建消息
    if video_url:
        content = [
            {"type": "video_url", "video_url": {"url": video_url}},
            {"type": "text", "text": prompt}
        ]
    else:
        # 处理上传的视频文件
        video_content = await video.read()
        video_base64 = base64.b64encode(video_content).decode('utf-8')
        content = [
            {"type": "video_url", "video_url": {"url": f"data:video/mp4;base64,{video_base64}"}},
            {"type": "text", "text": prompt}
        ]
    
    messages = [{"role": "user", "content": content}]
    
    result = call_qwen_multimodal(messages, "qwen-omni-7b")
    
    # 根据 task 类型格式化输出
    if task == "storyboard":
        # 转换为分镜格式
        formatted = format_as_storyboard(result.get("content", ""))
    elif task == "prompt":
        # 转换为视频提示词
        formatted = format_as_video_prompt(result.get("content", ""))
    else:
        formatted = result.get("content", "")
    
    return {
        "success": result.get("success", False),
        "content": formatted,
        "original": result.get("content", ""),
        "task": task,
        "model": result.get("model", "")
    }


def format_as_storyboard(content: str) -> str:
    """格式化为分镜脚本"""
    return f"""# 视频分镜分析

{content}

---

## 建议的分镜结构

| 镜头 | 时长 | 内容 | 运镜 | 情感 |
|------|------|------|------|------|
| 1 | 3s | 开场 | 推 | 期待 |
| 2 | 5s | 主体 | 摇 | 紧张 |
| 3 | 4s | 细节 | 拉 | 释然 |
"""


def format_as_video_prompt(content: str) -> str:
    """格式化为视频提示词"""
    return f"""# 可用的文生视频提示词

{content}

---

## 使用建议

将此提示词用于：
- 即梦AI
- Seedance
- 可灵
"""


# ==================== 图片反推 ====================

@router.post("/reverse-image")
async def reverse_image_prompt(
    image: UploadFile = File(None),
    image_url: str = Form(None),
    prompt: str = Form("详细描述这张图的文生图提示词，包含：主体、风格、光影、色彩、材质等所有参数"),
    style: str = Form("midjourney"),  # midjourney/stable-diffusion/dall-e
):
    """
    图片反推提示词
    - 上传图片 或 提供图片URL
    - style: midjourney / stable-diffusion / dall-e
    """
    if not image_url and not image:
        raise HTTPException(status_code=400, detail="需要提供图片文件或图片URL")
    
    # 获取图片 base64
    if image_url:
        image_base64 = encode_image_to_base64(image_url)
    else:
        image_content = await image.read()
        image_base64 = base64.b64encode(image_content).decode('utf-8')
    
    if not image_base64:
        raise HTTPException(status_code=400, detail="图片处理失败")
    
    content = [
        {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{image_base64}"}},
        {"type": "text", "text": prompt}
    ]
    
    messages = [{"role": "user", "content": content}]
    result = call_qwen_multimodal(messages, "qwen-omni-7b")
    
    # 格式化输出
    formatted = format_prompt_by_style(result.get("content", ""), style)
    
    return {
        "success": result.get("success", False),
        "content": formatted,
        "original": result.get("content", ""),
        "style": style,
        "model": result.get("model", "")
    }


def format_prompt_by_style(content: str, style: str) -> str:
    """按风格格式化提示词"""
    if style == "midjourney":
        return f"""# Midjourney 提示词

```
{content}
```

## 使用方法

将以上提示词复制到 Midjourney 使用即可。"""
    elif style == "stable-diffusion":
        return f"""# Stable Diffusion 提示词

**正面提示词**:
{content}

**建议参数**:
- Steps: 25
- Sampler: DPM++ 2M
- CFG scale: 7"""
    else:
        return content


# ==================== 语音创作 ====================

@router.post("/voice-create")
async def voice_create(
    audio: UploadFile = File(None),
    audio_url: str = Form(None),
    task_type: str = Form("script"),  # script/storyboard/prompt
    context: str = Form(""),
):
    """
    语音创作 - 语音输入转换为内容
    """
    # 处理音频（简化版本）
    if not audio_url and not audio:
        raise HTTPException(status_code=400, detail="需要提供音频")
    
    # 这里会调用 Qwen 的语音理解能力
    # 返回对应类型的内容
    
    task_prompts = {
        "script": "根据这段语音生成一个短剧剧本",
        "storyboard": "根据这段语音生成分镜脚本",
        "prompt": "根据这段语音生成视频提示词"
    }
    
    prompt = task_prompts.get(task_type, "分析这段语音内容")
    if context:
        prompt += f"\n\n背景上下文：{context}"
    
    messages = [{"role": "user", "content": [{"type": "text", "text": prompt}]}]
    
    # 实际使用时需要添加音频
    result = call_qwen_multimodal(messages, "qwen-omni-7b")
    
    return {
        "success": result.get("success", False),
        "content": result.get("content", ""),
        "task_type": task_type,
        "model": result.get("model", "")
    }


# ==================== Vibe Coding ====================

@router.post("/vibe-code")
async def vibe_code(req: VibeCodeRequest):
    """
    Vibe Coding - 描述需求自动生成代码/工具
    """
    system_prompt = """你是一个全栈开发者。根据用户的需求，直接生成完整的、可运行的代码。

要求：
1. 直接给出完整代码，不需要解释太多
2. 代码要简洁、实用、美观
3. 优先使用单个 HTML 文件（HTML+CSS+JS）
4. 响应要直接包含代码块"""

    user_prompt = f"""{req.description}

请直接生成完整的代码。"""

    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt}
    ]
    
    result = call_qwen_multimodal(messages, "qwen-omni-7b")
    
    # 提取代码
    code = extract_code(result.get("content", ""))
    
    return {
        "success": result.get("success", False),
        "content": code or result.get("content", ""),
        "raw_response": result.get("content", ""),
        "description": req.description,
        "model": result.get("model", "")
    }


def extract_code(text: str) -> str:
    """从响应中提取代码"""
    if "```" in text:
        # 提取代码块
        lines = text.split("```")
        for i, part in enumerate(lines):
            if i % 2 == 1:  # 代码块部分
                # 移除语言标识
                code = part.split("\n", 1)[1] if "\n" in part else part
                return code.strip()
    return text
