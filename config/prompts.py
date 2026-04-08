"""
提示词模板加载与持久化
从 prompts.yaml 加载，支持运行时更新
"""
import yaml
from pathlib import Path
from typing import Dict, Any

CONFIG_DIR = Path(__file__).parent.parent / "config"
PROMPTS_FILE = CONFIG_DIR / "prompts.yaml"
DATA_DIR = CONFIG_DIR / "data"
DATA_DIR.mkdir(exist_ok=True)


def _load_yaml(filepath: Path) -> Dict[str, Any]:
    """加载 YAML 文件"""
    if not filepath.exists():
        return {}
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            return yaml.safe_load(f) or {}
    except (yaml.YAMLError, IOError):
        return {}


def _save_yaml(filepath: Path, data: Dict[str, Any]) -> bool:
    """保存 YAML 文件"""
    try:
        with open(filepath, "w", encoding="utf-8") as f:
            yaml.dump(data, f, allow_unicode=True, default_flow_style=False, sort_keys=False)
        return True
    except IOError:
        return False


# ==================== 提示词模板 ====================

def get_prompt_templates() -> Dict[str, Any]:
    """获取所有提示词模板"""
    raw = _load_yaml(PROMPTS_FILE)
    # 处理双重嵌套：prompts.yaml 根键是 "prompts"
    if isinstance(raw, dict) and "prompts" in raw and isinstance(raw["prompts"], dict):
        return raw["prompts"]
    return raw


def get_prompt_template(key: str) -> Dict[str, Any]:
    """获取单个提示词模板"""
    templates = get_prompt_templates()
    return templates.get(key, {})


def save_prompt_template(key: str, template: Dict[str, Any]) -> bool:
    """保存提示词模板（更新 prompts.yaml）"""
    templates = get_prompt_templates()
    templates[key] = template
    return _save_yaml(PROMPTS_FILE, templates)


def get_prompts_by_category() -> Dict[str, Any]:
    """按类别组织提示词模板"""
    templates = get_prompt_templates()
    categories = {
        "script": {},
        "character": {},
        "scene": {},
        "image": {},
        "video": {},
        "voice": {},
        "worldview": {},
        "director": {},
    }
    
    for key, value in templates.items():
        if not isinstance(value, dict):
            continue
        category = value.get("category", "other")
        if category in categories:
            categories[category][key] = value
        else:
            categories["other"] = categories.get("other", {})
            categories["other"][key] = value
    
    return categories


# 按分类返回提示词
def get_prompt_categories() -> list:
    """获取提示词分类列表"""
    return [
        {
            "key": "script",
            "label": "📝 剧本生成",
            "description": "剧本创作、扩展续写、拆解分镜",
            "color": "#F59E0B",
        },
        {
            "key": "character",
            "label": "👤 角色设计",
            "description": "角色描述、定妆照、一致性提示词",
            "color": "#8B5CF6",
        },
        {
            "key": "scene",
            "label": "🏞️ 场景设计",
            "description": "场景描述、环境氛围",
            "color": "#10B981",
        },
        {
            "key": "image",
            "label": "🖼️ 图像生成",
            "description": "图像提示词、九宫格帧提示词",
            "color": "#EC4899",
        },
        {
            "key": "video",
            "label": "🎬 视频生成",
            "description": "视频提示词、运镜描述",
            "color": "#3B82F6",
        },
        {
            "key": "voice",
            "label": "🔊 配音生成",
            "description": "配音脚本、语气控制",
            "color": "#F97316",
        },
        {
            "key": "worldview",
            "label": "🌍 世界观",
            "description": "世界观构建、设定生成",
            "color": "#06B6D4",
        },
        {
            "key": "director",
            "label": "🎥 导演指令",
            "description": "镜头指令、运镜控制",
            "color": "#EF4444",
        },
    ]
