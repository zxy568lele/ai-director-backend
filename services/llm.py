"""
LLM 服务 - 调用 DeepSeek API 生成剧本
"""
import os
import json
from openai import AsyncOpenAI
from dotenv import load_dotenv

load_dotenv()

# 配置 DeepSeek API
client = AsyncOpenAI(
    api_key=os.getenv("DEEPSEEK_API_KEY", ""),
    base_url="https://api.deepseek.com"
)


async def generate_storyboard(
    story: str,
    style: str = "漫画",
    num_scenes: int = 8
) -> dict:
    """
    根据故事梗概生成分镜脚本
    
    Args:
        story: 故事梗概
        style: 视觉风格
        num_scenes: 分镜数量
    
    Returns:
        包含标题和分镜列表的字典
    """
    # 风格映射到英文提示词前缀
    style_prefix = {
        "漫画": "manga style, anime, 2D illustration, ",
        "写实": "photorealistic, cinematic lighting, ",
        "水墨": "Chinese ink painting style, traditional art, "
    }
    
    prefix = style_prefix.get(style, style_prefix["漫画"])
    
    prompt = f"""你是一个专业的漫画分镜师。请根据以下故事生成分镜脚本。

故事梗概：
{story}

要求：
1. 生成 {num_scenes} 个分镜
2. 每个分镜包含：
   - scene: 分镜序号
   - description: 场景描述（中文）
   - characters: 出场角色列表
   - dialogue: 对白或旁白
   - camera: 镜头角度（特写/中景/远景）
   - image_prompt: 英文生图提示词（以 "{prefix}" 开头）

请直接返回 JSON 格式，不要有其他内容：
{{
  "title": "故事标题",
  "scenes": [
    {{
      "scene": 1,
      "description": "场景描述",
      "characters": ["角色1", "角色2"],
      "dialogue": "对白",
      "camera": "中景",
      "image_prompt": "{prefix}英文提示词..."
    }}
  ]
}}
"""
    
    response = await client.chat.completions.create(
        model="deepseek-chat",
        messages=[{"role": "user", "content": prompt}],
        temperature=0.8,
        response_format={"type": "json_object"}
    )
    
    result = response.choices[0].message.content
    
    try:
        return json.loads(result)
    except json.JSONDecodeError:
        raise ValueError("AI 返回格式错误，请重试")


async def rewrite_scene(scene_data: dict, instruction: str) -> dict:
    """
    根据指令重写单个分镜
    
    Args:
        scene_data: 原分镜数据
        instruction: 重写指令
    
    Returns:
        重写后的分镜数据
    """
    prompt = f"""请根据以下指令重写分镜：

原分镜：
{json.dumps(scene_data, ensure_ascii=False, indent=2)}

指令：{instruction}

请直接返回修改后的 JSON 格式分镜数据。
"""
    
    response = await client.chat.completions.create(
        model="deepseek-chat",
        messages=[{"role": "user", "content": prompt}],
        temperature=0.7,
        response_format={"type": "json_object"}
    )
    
    return json.loads(response.choices[0].message.content)


async def generate_character_description(
    name: str,
    age: str = "",
    gender: str = "",
    appearance: str = "",
    personality: str = ""
) -> str:
    """
    生成角色的英文视觉描述（用于 AI 生图）
    
    Args:
        name: 角色名
        age: 年龄
        gender: 性别
        appearance: 外貌描述
        personality: 性格
    
    Returns:
        英文视觉描述
    """
    prompt = f"""你是一个专业的角色设计师。请根据以下信息生成一个详细的英文视觉描述，用于 AI 生成角色图片。

角色信息：
- 名字：{name}
- 年龄：{age}
- 性别：{gender}
- 外貌：{appearance}
- 性格：{personality}

要求：
1. 用英文描述
2. 包含面部特征、发型、身材、服装风格
3. 适合 AI 生图的提示词格式
4. 长度约 100-150 个英文单词

请直接返回英文描述，不要有其他内容。
"""
    
    response = await client.chat.completions.create(
        model="deepseek-chat",
        messages=[{"role": "user", "content": prompt}],
        temperature=0.8,
        max_tokens=500
    )
    
    return response.choices[0].message.content.strip()
