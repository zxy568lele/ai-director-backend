"""
配置路由 - 统一管理所有配置
GET/POST 全局配置、网站模板变量、提示词模板
"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional, Dict, Any, List
import os

from config.store import (
    get_global_config,
    save_global_config,
    get_site_config,
    save_site_config,
    get_template_variables,
    apply_template,
    DEFAULT_GLOBAL_CONFIG,
    DEFAULT_SITE_CONFIG,
)

router = APIRouter()


# ==================== 数据模型 ====================

class ModelInfo(BaseModel):
    id: str
    name: str
    provider: str
    model_type: str
    api_base: Optional[str] = None
    api_key_env: str = ""
    is_free: bool = False
    price_info: Optional[str] = None
    description: str = ""
    recommended: bool = False


class ModelCategory(BaseModel):
    category: str
    label: str
    icon: str
    models: List[ModelInfo]


class SetModelRequest(BaseModel):
    model_id: str
    api_key: str


class UpdateGlobalConfigRequest(BaseModel):
    chat_model: Optional[str] = None
    image_model: Optional[str] = None
    video_model: Optional[str] = None
    voice_model: Optional[str] = None
    language: Optional[str] = None
    default_style: Optional[str] = None
    default_scene_count: Optional[int] = None
    default_episode_duration: Optional[int] = None


class UpdateSiteConfigRequest(BaseModel):
    name: Optional[str] = None
    title: Optional[str] = None
    description: Optional[str] = None
    keywords: Optional[str] = None
    theme: Optional[Dict[str, Any]] = None
    branding: Optional[Dict[str, Any]] = None
    navigation: Optional[Dict[str, Any]] = None
    footer: Optional[Dict[str, Any]] = None
    features: Optional[Dict[str, bool]] = None


class TemplateRenderRequest(BaseModel):
    template_key: str
    variables: Dict[str, str]


# ==================== 可用模型列表 ====================

AVAILABLE_MODELS = {
    "chat": {
        "category": "chat",
        "label": "对话模型",
        "icon": "💬",
        "models": [
            {
                "id": "deepseek-chat",
                "name": "DeepSeek Chat",
                "provider": "DeepSeek",
                "model_type": "chat",
                "api_base": "https://api.deepseek.com",
                "api_key_env": "DEEPSEEK_API_KEY",
                "is_free": False,
                "price_info": "¥0.001/千token",
                "description": "性价比高，中文能力强，适合剧本生成",
                "recommended": True,
            },
            {
                "id": "gpt-4o",
                "name": "GPT-4o",
                "provider": "OpenAI",
                "model_type": "chat",
                "api_base": "https://api.openai.com/v1",
                "api_key_env": "OPENAI_API_KEY",
                "is_free": False,
                "price_info": "$5/百万token",
                "description": "能力强，价格高，适合复杂推理",
                "recommended": False,
            },
            {
                "id": "gpt-4o-mini",
                "name": "GPT-4o Mini",
                "provider": "OpenAI",
                "model_type": "chat",
                "api_base": "https://api.openai.com/v1",
                "api_key_env": "OPENAI_API_KEY",
                "is_free": False,
                "price_info": "$0.15/百万token",
                "description": "便宜快速，适合简单任务",
                "recommended": False,
            },
            {
                "id": "claude-3-5-sonnet",
                "name": "Claude 3.5 Sonnet",
                "provider": "Anthropic",
                "model_type": "chat",
                "api_base": "https://api.anthropic.com",
                "api_key_env": "ANTHROPIC_API_KEY",
                "is_free": False,
                "price_info": "$3/百万token",
                "description": "写作能力强，适合创意内容",
                "recommended": False,
            },
            {
                "id": "doubao-pro",
                "name": "豆包 Pro",
                "provider": "字节跳动",
                "model_type": "chat",
                "api_base": "https://ark.cn-beijing.volces.com/api/v3",
                "api_key_env": "DOUBAO_API_KEY",
                "is_free": False,
                "price_info": "¥0.0008/千token",
                "description": "便宜，中文好",
                "recommended": False,
            },
            {
                "id": "qwen-max",
                "name": "通义千问 Max",
                "provider": "阿里云",
                "model_type": "chat",
                "api_base": "https://dashscope.aliyuncs.com/compatible-mode/v1",
                "api_key_env": "DASHSCOPE_API_KEY",
                "is_free": False,
                "price_info": "¥0.02/千token",
                "description": "阿里云大模型，支持超长上下文",
                "recommended": False,
                "tags": ["云端", "长上下文"],
            },
            {
                "id": "kimi",
                "name": "Kimi（月之暗面）",
                "provider": "Moonshot AI",
                "model_type": "chat",
                "api_base": "https://api.moonshot.cn/v1",
                "api_key_env": "MOONSHOT_API_KEY",
                "is_free": False,
                "price_info": "¥0.012/千token",
                "description": "超长上下文理解，中文写作能力强，适合长剧本分析与创作",
                "recommended": True,
                "tags": ["云端", "长上下文", "中文优化"],
            },
            {
                "id": "kimi-128k",
                "name": "Kimi 128K",
                "provider": "Moonshot AI",
                "model_type": "chat",
                "api_base": "https://api.moonshot.cn/v1",
                "api_key_env": "MOONSHOT_API_KEY",
                "is_free": False,
                "price_info": "¥0.06/千token",
                "description": "128K 超长上下文，可处理完整剧本、多集内容分析",
                "recommended": False,
                "tags": ["云端", "128K", "中文优化"],
            },
        ],
    },
    "image": {
        "category": "image",
        "label": "图片模型",
        "icon": "🖼️",
        "models": [
            {
                "id": "jimeng",
                "name": "即梦",
                "provider": "字节跳动",
                "model_type": "image",
                "api_base": "https://api.jimeng.jianying.com",
                "api_key_env": "JIMENG_API_KEY",
                "is_free": False,
                "price_info": "¥0.04-0.1/张",
                "description": "中文理解好，风格多样，推荐使用",
                "recommended": True,
                "tags": ["云端", "中文优化"],
            },
            {
                "id": "comfyui",
                "name": "ComfyUI",
                "provider": "本地部署",
                "model_type": "image",
                "api_base": "http://127.0.0.1:8188",
                "api_key_env": "",
                "is_free": True,
                "price_info": "免费（本地部署）",
                "description": "开源工作流引擎，支持自定义节点和工作流，本地部署保障隐私安全",
                "recommended": True,
                "tags": ["本地", "开源", "工作流", "隐私安全"],
            },
            {
                "id": "wanx",
                "name": "通义万象",
                "provider": "阿里云",
                "model_type": "image",
                "api_base": "https://dashscope.aliyuncs.com/api/v1",
                "api_key_env": "DASHSCOPE_API_KEY",
                "is_free": False,
                "price_info": "¥0.05-0.1/张",
                "description": "阿里云生图模型，支持多种风格",
                "recommended": False,
                "tags": ["云端"],
            },
            {
                "id": "dall-e-3",
                "name": "DALL-E 3",
                "provider": "OpenAI",
                "model_type": "image",
                "api_base": "https://api.openai.com/v1",
                "api_key_env": "OPENAI_API_KEY",
                "is_free": False,
                "price_info": "$0.04-0.08/张",
                "description": "OpenAI 生图模型，理解能力强",
                "recommended": False,
                "tags": ["云端"],
            },
            {
                "id": "midjourney",
                "name": "Midjourney",
                "provider": "Midjourney",
                "model_type": "image",
                "api_base": "https://api.midjourney.com",
                "api_key_env": "MIDJOURNEY_API_KEY",
                "is_free": False,
                "price_info": "$10/月起",
                "description": "艺术性最强的图片生成模型，适合创意设计",
                "recommended": False,
                "tags": ["云端", "艺术"],
            },
            {
                "id": "sd-local",
                "name": "Stable Diffusion",
                "provider": "本地部署",
                "model_type": "image",
                "api_base": "http://127.0.0.1:7860",
                "api_key_env": "",
                "is_free": True,
                "price_info": "免费（需显卡）",
                "description": "开源图片生成模型，支持 ControlNet，本地部署",
                "recommended": False,
                "tags": ["本地", "开源"],
            },
            {
                "id": "custom-image",
                "name": "自定义图片模型",
                "provider": "自定义",
                "model_type": "image",
                "api_base": "",
                "api_key_env": "CUSTOM_IMAGE_API_KEY",
                "is_free": True,
                "price_info": "自定义",
                "description": "添加你自己的图片生成模型，支持任意兼容 OpenAI 格式的 API",
                "recommended": False,
                "tags": ["自定义"],
                "is_custom": True,
            },
        ],
    },
    "video": {
        "category": "video",
        "label": "视频模型",
        "icon": "🎬",
        "models": [
            {
                "id": "kling",
                "name": "可灵",
                "provider": "快手",
                "model_type": "video",
                "api_base": "https://api.klingai.com",
                "api_key_env": "KLING_API_KEY",
                "is_free": False,
                "price_info": "¥1-5/段",
                "description": "国内主流视频生成，效果稳定，推荐使用",
                "recommended": True,
                "tags": ["云端", "中文优化"],
            },
            {
                "id": "libtv",
                "name": "Libtv",
                "provider": "开源社区",
                "model_type": "video",
                "api_base": "http://127.0.0.1:8080",
                "api_key_env": "",
                "is_free": True,
                "price_info": "免费（本地部署）",
                "description": "开源视频生成工具，支持多种视频格式和编辑功能，本地部署",
                "recommended": True,
                "tags": ["本地", "开源", "多格式"],
            },
            {
                "id": "n8n",
                "name": "N8N 工作流",
                "provider": "开源社区",
                "model_type": "video",
                "api_base": "http://127.0.0.1:5678",
                "api_key_env": "N8N_API_KEY",
                "is_free": True,
                "price_info": "免费（自托管）",
                "description": "开源工作流自动化，可串联多个 AI 服务构建视频生成流水线",
                "recommended": False,
                "tags": ["工作流", "自动化", "开源", "可扩展"],
            },
            {
                "id": "runway",
                "name": "Runway Gen-3",
                "provider": "Runway",
                "model_type": "video",
                "api_base": "https://api.runwayml.com",
                "api_key_env": "RUNWAY_API_KEY",
                "is_free": False,
                "price_info": "$0.05/秒",
                "description": "国际顶级视频生成，效果出色",
                "recommended": False,
                "tags": ["云端"],
            },
            {
                "id": "pika",
                "name": "Pika",
                "provider": "Pika Labs",
                "model_type": "video",
                "api_base": "https://api.pika.art",
                "api_key_env": "PIKA_API_KEY",
                "is_free": False,
                "price_info": "$10/月起",
                "description": "效果不错的视频生成，支持多种风格",
                "recommended": False,
                "tags": ["云端"],
            },
            {
                "id": "sora",
                "name": "Sora",
                "provider": "OpenAI",
                "model_type": "video",
                "api_base": "https://api.openai.com/v1",
                "api_key_env": "OPENAI_API_KEY",
                "is_free": False,
                "price_info": "待定",
                "description": "OpenAI 视频模型，质量最高（待大规模开放）",
                "recommended": False,
                "tags": ["云端"],
            },
            {
                "id": "custom-video",
                "name": "自定义视频模型",
                "provider": "自定义",
                "model_type": "video",
                "api_base": "",
                "api_key_env": "CUSTOM_VIDEO_API_KEY",
                "is_free": True,
                "price_info": "自定义",
                "description": "添加你自己的视频生成模型，支持任意兼容格式的 API",
                "recommended": False,
                "tags": ["自定义"],
                "is_custom": True,
            },
        ],
    },
    "voice": {
        "category": "voice",
        "label": "配音模型",
        "icon": "🔊",
        "models": [
            {
                "id": "aliyun-tts",
                "name": "阿里云 TTS",
                "provider": "阿里云",
                "model_type": "voice",
                "api_base": "https://nls-gateway.cn-shanghai.aliyuncs.com",
                "api_key_env": "ALIYUN_TTS_KEY",
                "is_free": False,
                "price_info": "¥0.001/千字符",
                "description": "阿里云语音合成，推荐使用",
                "recommended": True,
            },
            {
                "id": "tencent-tts",
                "name": "腾讯云 TTS",
                "provider": "腾讯云",
                "model_type": "voice",
                "api_base": "https://tts.cloud.tencent.com",
                "api_key_env": "TENCENT_TTS_KEY",
                "is_free": False,
                "price_info": "¥0.002/千字符",
                "description": "腾讯云语音合成",
                "recommended": False,
            },
            {
                "id": "volcengine-tts",
                "name": "火山引擎 TTS",
                "provider": "字节跳动",
                "model_type": "voice",
                "api_base": "https://openspeech.bytedance.com",
                "api_key_env": "VOLCENGINE_TTS_KEY",
                "is_free": False,
                "price_info": "¥0.001/千字符",
                "description": "火山引擎语音合成",
                "recommended": False,
            },
            {
                "id": "elevenlabs",
                "name": "ElevenLabs",
                "provider": "ElevenLabs",
                "model_type": "voice",
                "api_base": "https://api.elevenlabs.io",
                "api_key_env": "ELEVENLABS_API_KEY",
                "is_free": False,
                "price_info": "$5/月起",
                "description": "国际顶级语音合成，效果好",
                "recommended": False,
            },
        ],
    },
}


# ==================== API 接口 ====================

@router.get("/models")
async def get_all_models():
    """获取所有可用模型（按分类组织）"""
    return {
        "categories": AVAILABLE_MODELS,
        "recommended": get_global_config(),
    }


@router.get("/models/{model_type}")
async def get_models_by_type(model_type: str):
    """获取指定类型的模型"""
    if model_type not in AVAILABLE_MODELS:
        raise HTTPException(status_code=400, detail=f"不支持的模型类型: {model_type}")
    return AVAILABLE_MODELS[model_type]


@router.get("/global")
async def get_global_config_api():
    """获取全局配置"""
    return get_global_config()


@router.post("/global")
async def update_global_config_api(request: UpdateGlobalConfigRequest):
    """更新全局配置"""
    current = get_global_config()
    update_data = request.model_dump(exclude_none=True)
    new_config = {**current, **update_data}
    saved = save_global_config(new_config)
    return {"success": True, "config": saved}


@router.get("/site")
async def get_site_config_api():
    """获取网站模板变量配置"""
    return get_site_config()


@router.post("/site")
async def update_site_config_api(request: UpdateSiteConfigRequest):
    """更新网站模板变量配置"""
    current = get_site_config()
    update_data = request.model_dump(exclude_none=True)
    new_config = {**current, **update_data}
    saved = save_site_config(new_config)
    return {"success": True, "config": saved}


@router.get("/site/defaults")
async def get_default_site_config():
    """获取网站模板默认配置"""
    return DEFAULT_SITE_CONFIG


@router.get("/template-variables")
async def get_template_variables_api():
    """获取所有模板变量定义"""
    return {
        "variables": get_template_variables(),
        "usage_example": "在提示词中使用 {{variable_name}} 格式引用变量",
    }


@router.post("/template-render")
async def render_template(request: TemplateRenderRequest):
    """渲染模板（替换变量）"""
    from config.prompts import get_prompt_templates
    templates = get_prompt_templates()
    
    if request.template_key not in templates:
        raise HTTPException(status_code=404, detail=f"模板不存在: {request.template_key}")
    
    template = templates[request.template_key]
    rendered = apply_template(template.get("user", ""), request.variables)
    
    return {
        "template_key": request.template_key,
        "rendered": rendered,
        "variables_used": list(request.variables.keys()),
    }


@router.get("/prompts")
async def get_prompts():
    """获取所有提示词模板"""
    from config.prompts import get_prompt_templates
    return get_prompt_templates()


@router.get("/prompts/{prompt_key}")
async def get_prompt(prompt_key: str):
    """获取单个提示词模板"""
    from config.prompts import get_prompt_templates
    templates = get_prompt_templates()
    
    if prompt_key not in templates:
        raise HTTPException(status_code=404, detail=f"模板不存在: {prompt_key}")
    
    return templates[prompt_key]


@router.put("/prompts/{prompt_key}")
async def update_prompt(prompt_key: str, template: Dict[str, Any]):
    """更新提示词模板"""
    from config.prompts import save_prompt_template
    try:
        save_prompt_template(prompt_key, template)
        return {"success": True}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/prompts/render")
async def render_prompt(prompt_key: str, variables: Dict[str, str]):
    """渲染指定提示词模板"""
    from config.prompts import get_prompt_templates, get_prompt_template
    templates = get_prompt_templates()
    
    if prompt_key not in templates:
        raise HTTPException(status_code=404, detail=f"模板不存在: {prompt_key}")
    
    template = get_prompt_template(prompt_key)
    rendered_user = apply_template(template.get("user", ""), variables)
    rendered_system = apply_template(template.get("system", ""), variables)
    
    return {
        "key": prompt_key,
        "system": rendered_system,
        "user": rendered_user,
        "name": template.get("name", prompt_key),
    }


@router.get("/check-keys")
async def check_api_keys():
    """检查各模型 API Key 配置状态"""
    all_keys = {}
    for cat_key, category in AVAILABLE_MODELS.items():
        all_keys[cat_key] = []
        for model in category["models"]:
            env_name = model.get("api_key_env", "")
            is_configured = bool(env_name and os.getenv(env_name))
            # 如果没有 api_key_env 字段，说明是本地免费模型
            no_key_needed = (not env_name)
            all_keys[cat_key].append({
                "id": model["id"],
                "name": model["name"],
                "configured": is_configured,
                "no_key_needed": no_key_needed,
            })
    return all_keys


@router.post("/set-key")
async def set_api_key(request: SetModelRequest):
    """设置模型 API Key（仅当前进程生效）"""
    for cat_key, category in AVAILABLE_MODELS.items():
        for model in category["models"]:
            if model["id"] == request.model_id:
                env_name = model.get("api_key_env", "")
                if not env_name:
                    raise HTTPException(status_code=400, detail="此模型无需 API Key")
                os.environ[env_name] = request.api_key
                return {"success": True, "message": f"已为 {model['name']} 设置 API Key（当前进程）"}
    
    raise HTTPException(status_code=404, detail=f"未找到模型: {request.model_id}")


@router.get("/defaults")
async def get_all_defaults():
    """获取所有默认配置"""
    return {
        "global": DEFAULT_GLOBAL_CONFIG,
        "site": DEFAULT_SITE_CONFIG,
    }


# ==================== 自定义模型管理 ====================

from config.store import DATA_DIR
import json

CUSTOM_MODELS_FILE = DATA_DIR / "custom_models.json"


def _load_custom_models() -> dict:
    if not CUSTOM_MODELS_FILE.exists():
        return {"image": [], "video": []}
    try:
        return json.loads(CUSTOM_MODELS_FILE.read_text(encoding="utf-8"))
    except Exception:
        return {"image": [], "video": []}


def _save_custom_models(data: dict):
    CUSTOM_MODELS_FILE.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


class CustomModelRequest(BaseModel):
    id: str
    name: str
    provider: str
    model_type: str          # image | video
    api_base: str = ""
    api_key_env: str = ""
    is_free: bool = False
    price_info: str = "自定义"
    description: str = ""
    tags: List[str] = []


@router.get("/custom-models")
async def list_custom_models():
    """列出所有自定义模型"""
    return _load_custom_models()


@router.post("/custom-models")
async def add_custom_model(req: CustomModelRequest):
    """新增自定义模型"""
    if req.model_type not in ("image", "video"):
        raise HTTPException(status_code=400, detail="model_type 只能是 image 或 video")
    data = _load_custom_models()
    # 防重复 id
    existing_ids = [m["id"] for m in data[req.model_type]]
    if req.id in existing_ids:
        raise HTTPException(status_code=409, detail=f"模型 ID 已存在: {req.id}")
    entry = req.model_dump()
    entry["is_custom"] = True
    entry["recommended"] = False
    data[req.model_type].append(entry)
    _save_custom_models(data)
    return {"success": True, "model": entry}


@router.put("/custom-models/{model_type}/{model_id}")
async def update_custom_model(model_type: str, model_id: str, req: CustomModelRequest):
    """更新自定义模型"""
    if model_type not in ("image", "video"):
        raise HTTPException(status_code=400, detail="model_type 只能是 image 或 video")
    data = _load_custom_models()
    models = data[model_type]
    idx = next((i for i, m in enumerate(models) if m["id"] == model_id), None)
    if idx is None:
        raise HTTPException(status_code=404, detail=f"自定义模型不存在: {model_id}")
    entry = req.model_dump()
    entry["is_custom"] = True
    models[idx] = entry
    _save_custom_models(data)
    return {"success": True, "model": entry}


@router.delete("/custom-models/{model_type}/{model_id}")
async def delete_custom_model(model_type: str, model_id: str):
    """删除自定义模型"""
    if model_type not in ("image", "video"):
        raise HTTPException(status_code=400, detail="model_type 只能是 image 或 video")
    data = _load_custom_models()
    before = len(data[model_type])
    data[model_type] = [m for m in data[model_type] if m["id"] != model_id]
    if len(data[model_type]) == before:
        raise HTTPException(status_code=404, detail=f"自定义模型不存在: {model_id}")
    _save_custom_models(data)
    return {"success": True}


@router.get("/models-merged")
async def get_models_merged():
    """获取内置 + 自定义模型合并列表"""
    custom = _load_custom_models()
    merged = {}
    for cat_key, cat_val in AVAILABLE_MODELS.items():
        merged[cat_key] = {**cat_val}
        if cat_key in custom:
            merged[cat_key]["models"] = cat_val["models"] + custom[cat_key]
    return {"categories": merged, "recommended": get_global_config()}


# ==================== 异步 LLM 调用 ====================

from fastapi.responses import StreamingResponse
from services.llm_client import get_llm_client, LLMError


class LLMCallRequest(BaseModel):
    model_id: str
    system_prompt: str
    user_prompt: str
    temperature: float = 0.7
    max_tokens: int = 4000
    stream: bool = False


@router.post("/llm/call")
async def llm_call(req: LLMCallRequest):
    """
    统一 LLM 调用接口（非流式）
    支持：DeepSeek / OpenAI / Anthropic / Kimi / 豆包 / 通义千问
    """
    client = get_llm_client()
    try:
        result = await client.call(
            model_id=req.model_id,
            system_prompt=req.system_prompt,
            user_prompt=req.user_prompt,
            temperature=req.temperature,
            max_tokens=req.max_tokens,
        )
        return result
    except LLMError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"LLM 调用失败: {str(e)}")


@router.post("/llm/stream")
async def llm_stream(req: LLMCallRequest):
    """
    统一 LLM 流式调用接口（SSE）
    前端用 EventSource 或 fetch + ReadableStream 接收
    """
    client = get_llm_client()

    async def event_generator():
        try:
            async for chunk in client.stream(
                model_id=req.model_id,
                system_prompt=req.system_prompt,
                user_prompt=req.user_prompt,
                temperature=req.temperature,
                max_tokens=req.max_tokens,
            ):
                # SSE 格式
                yield f"data: {json.dumps({'chunk': chunk}, ensure_ascii=False)}\n\n"
            yield "data: [DONE]\n\n"
        except LLMError as e:
            yield f"data: {json.dumps({'error': str(e)}, ensure_ascii=False)}\n\n"
        except Exception as e:
            yield f"data: {json.dumps({'error': f'内部错误: {str(e)}'}, ensure_ascii=False)}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )


@router.get("/llm/models")
async def list_llm_models():
    """列出所有支持异步调用的 LLM 模型"""
    from services.llm_client import MODEL_ROUTES
    models = []
    for model_id, (provider, api_base, model_name, key_env) in MODEL_ROUTES.items():
        api_key = os.getenv(key_env, "")
        models.append({
            "id": model_id,
            "provider": provider,
            "model_name": model_name,
            "api_base": api_base,
            "key_env": key_env,
            "configured": bool(api_key),
        })
    return {"models": models, "total": len(models)}
