"""
配置持久化管理
将配置存储到 JSON 文件，支持运行时热更新
"""
import json
import os
from pathlib import Path
from typing import Any, Dict, Optional

# 配置目录
CONFIG_DIR = Path(__file__).parent
DATA_DIR = CONFIG_DIR / "data"

# 确保数据目录存在
DATA_DIR.mkdir(exist_ok=True)

# 持久化文件路径
GLOBAL_CONFIG_FILE = DATA_DIR / "global_config.json"
SITE_CONFIG_FILE = DATA_DIR / "site_config.json"


def _load_json(filepath: Path) -> Dict[str, Any]:
    """加载 JSON 配置文件"""
    if not filepath.exists():
        return {}
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, IOError):
        return {}


def _save_json(filepath: Path, data: Dict[str, Any]) -> bool:
    """保存 JSON 配置文件"""
    try:
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        return True
    except IOError:
        return False


# ==================== 全局配置（推荐模型等） ====================

DEFAULT_GLOBAL_CONFIG = {
    "chat_model": "deepseek-chat",
    "image_model": "jimeng",
    "video_model": "kling",
    "voice_model": "aliyun-tts",
    "language": "zh-CN",
    "default_style": "漫画",
    "default_scene_count": 8,
    "default_episode_duration": 3,
}


def get_global_config() -> Dict[str, Any]:
    """获取全局配置"""
    stored = _load_json(GLOBAL_CONFIG_FILE)
    return {**DEFAULT_GLOBAL_CONFIG, **stored}


def save_global_config(config: Dict[str, Any]) -> Dict[str, Any]:
    """保存全局配置"""
    # 只保存用户自定义的部分
    user_config = {k: v for k, v in config.items() if k in DEFAULT_GLOBAL_CONFIG}
    _save_json(GLOBAL_CONFIG_FILE, user_config)
    return {**DEFAULT_GLOBAL_CONFIG, **user_config}


# ==================== 网站模板变量配置 ====================

DEFAULT_SITE_CONFIG = {
    "name": "AI Director",
    "title": "AI Director - AI 短剧/漫剧制作平台",
    "description": "从故事到成片，AI 全流程短剧制作平台",
    "url": "http://localhost:3000",
    "keywords": "AI短剧,AI漫剧,剧本生成,AI视频,智能剪辑",
    "author": "AI Director Team",
    "language": "zh-CN",
    "theme": {
        "default": "dark",
        "allow_toggle": True,
    },
    "branding": {
        "logo": "/logo.png",
        "favicon": "/favicon.ico",
        "og_image": "/og-image.png",
        "primary_color": "#F59E0B",
    },
    "navigation": {
        "header": [
            {"name": "项目中心", "path": "/"},
            {"name": "设置", "path": "/settings"},
        ],
        "sidebar": [
            {"name": "概览", "icon": "Home", "path": "/project/{project_id}"},
            {"name": "剧本", "icon": "FileText", "path": "/project/{project_id}/script"},
            {"name": "角色", "icon": "Users", "path": "/project/{project_id}/characters"},
            {"name": "场景", "icon": "MapPin", "path": "/project/{project_id}/scenes"},
            {"name": "道具", "icon": "Package", "path": "/project/{project_id}/props"},
            {"name": "镜头", "icon": "Clapperboard", "path": "/project/{project_id}/timeline"},
            {"name": "导出", "icon": "Download", "path": "/project/{project_id}/delivery"},
        ],
    },
    "footer": {
        "company": "AI Director Team",
        "email": "contact@example.com",
        "copyright": "© 2024 AI Director",
    },
    "features": {
        "script_generation": True,
        "character_design": True,
        "scene_design": True,
        "shot_production": True,
        "video_generation": True,
        "voice_generation": True,
        "nine_grid": True,
        "timeline_editor": True,
    },
    "limits": {
        "max_projects": 100,
        "max_episodes_per_project": 50,
        "max_scenes_per_episode": 100,
        "max_characters_per_project": 50,
    },
}


def get_site_config() -> Dict[str, Any]:
    """获取网站模板配置"""
    stored = _load_json(SITE_CONFIG_FILE)
    return _merge_dicts(DEFAULT_SITE_CONFIG, stored)


def save_site_config(config: Dict[str, Any]) -> Dict[str, Any]:
    """保存网站模板配置"""
    _save_json(SITE_CONFIG_FILE, config)
    return config


def _merge_dicts(base: Dict, override: Dict) -> Dict:
    """深度合并字典"""
    result = base.copy()
    for key, value in override.items():
        if key in result and isinstance(result[key], dict) and isinstance(value, dict):
            result[key] = _merge_dicts(result[key], value)
        else:
            result[key] = value
    return result


# ==================== 模板变量提取 ====================

TEMPLATE_VARIABLES = {
    # 项目级变量
    "project_name": {"type": "string", "description": "项目名称"},
    "project_id": {"type": "string", "description": "项目ID"},
    "project_type": {"type": "string", "description": "项目类型（漫剧/短剧/分镜）"},
    # 季/集变量
    "season_name": {"type": "string", "description": "季名称"},
    "season_number": {"type": "integer", "description": "季号"},
    "episode_name": {"type": "string", "description": "集名称"},
    "episode_number": {"type": "integer", "description": "集号"},
    # 角色变量
    "character_name": {"type": "string", "description": "角色名称"},
    "character_gender": {"type": "string", "description": "角色性别"},
    "character_age": {"type": "string", "description": "角色年龄"},
    "character_personality": {"type": "string", "description": "角色性格"},
    # 场景变量
    "scene_name": {"type": "string", "description": "场景名称"},
    "scene_type": {"type": "string", "description": "场景类型"},
    # 镜头变量
    "shot_number": {"type": "integer", "description": "镜头编号"},
    "shot_type": {"type": "string", "description": "镜头类型（start/end/keyframe）"},
    "frame_number": {"type": "integer", "description": "帧序号（九宫格1-9）"},
    # 剧本变量
    "chapter_title": {"type": "string", "description": "章节标题"},
    "chapter_number": {"type": "integer", "description": "章节编号"},
    "dialogue": {"type": "string", "description": "对白内容"},
    "action": {"type": "string", "description": "动作描述"},
    "visual_prompt": {"type": "string", "description": "视觉提示词"},
    # 音视频变量
    "audio_voice": {"type": "string", "description": "配音音色"},
    "music_style": {"type": "string", "description": "音乐风格"},
    "camera_movement": {"type": "string", "description": "运镜描述"},
    # 系统变量
    "created_at": {"type": "datetime", "description": "创建时间"},
    "updated_at": {"type": "datetime", "description": "更新时间"},
    "style_preference": {"type": "string", "description": "风格偏好"},
    "genre": {"type": "string", "description": "作品类型/题材"},
    "era": {"type": "string", "description": "时代背景"},
}


def get_template_variables() -> Dict[str, Any]:
    """获取所有模板变量定义"""
    return TEMPLATE_VARIABLES


def apply_template(template: str, variables: Dict[str, Any]) -> str:
    """
    应用模板变量替换
    模板格式: {{variable_name}}
    """
    result = template
    for key, value in variables.items():
        result = result.replace(f"{{{{{key}}}}}", str(value))
    return result
