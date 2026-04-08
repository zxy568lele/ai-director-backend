"""
角色管理路由
"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime
import uuid
import json
import os

router = APIRouter()

# 数据存储路径
DATA_DIR = os.path.join(os.path.dirname(__file__), '..', 'data')
os.makedirs(DATA_DIR, exist_ok=True)


# ==================== 数据模型 ====================

class CharacterCreate(BaseModel):
    """创建角色请求"""
    name: str
    role: Optional[str] = None  # 主角/配角
    description: Optional[str] = None
    age: Optional[str] = None
    gender: Optional[str] = None
    appearance: Optional[str] = None
    personality: Optional[str] = None

class WardrobeItem(BaseModel):
    """服装项"""
    name: str
    description: Optional[str] = None
    image_url: Optional[str] = None

class Character(BaseModel):
    """角色"""
    id: str
    project_id: str
    name: str
    role: Optional[str] = None
    description: Optional[str] = None
    age: Optional[str] = None
    gender: Optional[str] = None
    appearance: Optional[str] = None
    personality: Optional[str] = None
    visual_description: Optional[str] = None  # AI 生成的英文描述
    base_image: Optional[str] = None
    wardrobe: dict = {}
    created_at: str
    updated_at: str


# ==================== 辅助函数 ====================

def load_projects():
    """加载所有项目"""
    filepath = os.path.join(DATA_DIR, 'projects.json')
    if os.path.exists(filepath):
        with open(filepath, 'r', encoding='utf-8') as f:
            return json.load(f)
    return {}

def save_projects(projects):
    """保存项目"""
    with open(os.path.join(DATA_DIR, 'projects.json'), 'w', encoding='utf-8') as f:
        json.dump(projects, f, ensure_ascii=False, indent=2)


# ==================== API 接口 ====================

@router.get("/project/{project_id}")
async def list_characters(project_id: str):
    """获取项目的所有角色"""
    projects = load_projects()
    
    if project_id not in projects:
        raise HTTPException(status_code=404, detail="项目不存在")
    
    characters = projects[project_id].get('characters', {})
    result = []
    for cid, char in characters.items():
        result.append({
            "id": cid,
            "project_id": project_id,
            **char
        })
    
    return result


@router.post("/project/{project_id}")
async def create_character(project_id: str, request: CharacterCreate):
    """创建新角色"""
    projects = load_projects()
    
    if project_id not in projects:
        raise HTTPException(status_code=404, detail="项目不存在")
    
    if 'characters' not in projects[project_id]:
        projects[project_id]['characters'] = {}
    
    char_id = f"char_{uuid.uuid4().hex[:12]}"
    now = datetime.now().isoformat()
    
    projects[project_id]['characters'][char_id] = {
        'name': request.name,
        'role': request.role,
        'description': request.description,
        'age': request.age,
        'gender': request.gender,
        'appearance': request.appearance,
        'personality': request.personality,
        'visual_description': None,
        'base_image': None,
        'wardrobe': {},
        'created_at': now,
        'updated_at': now
    }
    
    projects[project_id]['updated_at'] = now
    save_projects(projects)
    
    return {
        "id": char_id,
        "project_id": project_id,
        **projects[project_id]['characters'][char_id]
    }


@router.get("/{char_id}")
async def get_character(char_id: str):
    """获取角色详情"""
    projects = load_projects()
    
    for pid, proj in projects.items():
        if char_id in proj.get('characters', {}):
            return {
                "id": char_id,
                "project_id": pid,
                **proj['characters'][char_id]
            }
    
    raise HTTPException(status_code=404, detail="角色不存在")


@router.put("/{char_id}")
async def update_character(char_id: str, request: CharacterCreate):
    """更新角色"""
    projects = load_projects()
    
    for pid, proj in projects.items():
        if char_id in proj.get('characters', {}):
            proj['characters'][char_id].update({
                'name': request.name,
                'role': request.role,
                'description': request.description,
                'age': request.age,
                'gender': request.gender,
                'appearance': request.appearance,
                'personality': request.personality,
                'updated_at': datetime.now().isoformat()
            })
            proj['updated_at'] = datetime.now().isoformat()
            save_projects(projects)
            return {
                "id": char_id,
                "project_id": pid,
                **proj['characters'][char_id]
            }
    
    raise HTTPException(status_code=404, detail="角色不存在")


@router.delete("/{char_id}")
async def delete_character(char_id: str):
    """删除角色"""
    projects = load_projects()
    
    for pid, proj in projects.items():
        if char_id in proj.get('characters', {}):
            del proj['characters'][char_id]
            proj['updated_at'] = datetime.now().isoformat()
            save_projects(projects)
            return {"success": True}
    
    raise HTTPException(status_code=404, detail="角色不存在")


@router.post("/{char_id}/generate-description")
async def generate_visual_description(char_id: str):
    """生成角色的英文视觉描述（用于生图）"""
    from services.llm import generate_character_description
    
    projects = load_projects()
    
    for pid, proj in projects.items():
        if char_id in proj.get('characters', {}):
            char = proj['characters'][char_id]
            
            # 调用 AI 生成英文描述
            description = await generate_character_description(
                name=char.get('name', ''),
                age=char.get('age', ''),
                gender=char.get('gender', ''),
                appearance=char.get('appearance', ''),
                personality=char.get('personality', '')
            )
            
            proj['characters'][char_id]['visual_description'] = description
            proj['updated_at'] = datetime.now().isoformat()
            save_projects(projects)
            
            return {
                "id": char_id,
                "visual_description": description
            }
    
    raise HTTPException(status_code=404, detail="角色不存在")


@router.post("/{char_id}/generate-image")
async def generate_character_image(char_id: str):
    """生成角色定妆图"""
    from services.image_gen import generate_image
    
    projects = load_projects()
    
    for pid, proj in projects.items():
        if char_id in proj.get('characters', {}):
            char = proj['characters'][char_id]
            visual_desc = char.get('visual_description')
            
            if not visual_desc:
                raise HTTPException(status_code=400, detail="请先生成视觉描述")
            
            # 调用图片生成
            result = await generate_image(
                prompt=visual_desc,
                style="写实" if char.get('role') == '主角' else "漫画",
                width=512,
                height=768
            )
            
            proj['characters'][char_id]['base_image'] = result['image_url']
            proj['updated_at'] = datetime.now().isoformat()
            save_projects(projects)
            
            return {
                "id": char_id,
                "image_url": result['image_url']
            }
    
    raise HTTPException(status_code=404, detail="角色不存在")


class AddWardrobeRequest(BaseModel):
    """添加服装请求"""
    name: str
    description: Optional[str] = None
    image_url: Optional[str] = None


@router.post("/{char_id}/wardrobe")
async def add_wardrobe(char_id: str, request: AddWardrobeRequest):
    """添加服装到衣橱"""
    projects = load_projects()
    
    for pid, proj in projects.items():
        if char_id in proj.get('characters', {}):
            wardrobe_id = f"wardrobe_{uuid.uuid4().hex[:8]}"
            
            if 'wardrobe' not in proj['characters'][char_id]:
                proj['characters'][char_id]['wardrobe'] = {}
            
            proj['characters'][char_id]['wardrobe'][wardrobe_id] = {
                'name': request.name,
                'description': request.description,
                'image_url': request.image_url
            }
            proj['updated_at'] = datetime.now().isoformat()
            save_projects(projects)
            
            return {
                "id": wardrobe_id,
                "name": request.name,
                "description": request.description,
                "image_url": request.image_url
            }
    
    raise HTTPException(status_code=404, detail="角色不存在")
