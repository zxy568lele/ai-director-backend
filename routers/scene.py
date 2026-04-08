"""
场景管理路由
"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional
from datetime import datetime
import uuid
import json
import os

router = APIRouter()

DATA_DIR = os.path.join(os.path.dirname(__file__), '..', 'data')
os.makedirs(DATA_DIR, exist_ok=True)


# ==================== 数据模型 ====================

class SceneCreate(BaseModel):
    """创建场景请求"""
    name: str
    location_type: Optional[str] = None  # 室内/室外
    time_of_day: Optional[str] = None    # 白天/夜晚
    weather: Optional[str] = None
    description: Optional[str] = None

class SceneModel(BaseModel):
    """场景"""
    id: str
    project_id: str
    name: str
    location_type: Optional[str] = None
    time_of_day: Optional[str] = None
    weather: Optional[str] = None
    description: Optional[str] = None
    visual_description: Optional[str] = None
    reference_image: Optional[str] = None
    created_at: str
    updated_at: str


# ==================== 辅助函数 ====================

def load_projects():
    filepath = os.path.join(DATA_DIR, 'projects.json')
    if os.path.exists(filepath):
        with open(filepath, 'r', encoding='utf-8') as f:
            return json.load(f)
    return {}

def save_projects(projects):
    with open(os.path.join(DATA_DIR, 'projects.json'), 'w', encoding='utf-8') as f:
        json.dump(projects, f, ensure_ascii=False, indent=2)


# ==================== API 接口 ====================

@router.get("/project/{project_id}")
async def list_scenes(project_id: str):
    """获取项目的所有场景"""
    projects = load_projects()
    
    if project_id not in projects:
        raise HTTPException(status_code=404, detail="项目不存在")
    
    scenes = projects[project_id].get('scenes', {})
    result = []
    for sid, scene in scenes.items():
        result.append({
            "id": sid,
            "project_id": project_id,
            **scene
        })
    
    return result


@router.post("/project/{project_id}")
async def create_scene(project_id: str, request: SceneCreate):
    """创建新场景"""
    projects = load_projects()
    
    if project_id not in projects:
        raise HTTPException(status_code=404, detail="项目不存在")
    
    if 'scenes' not in projects[project_id]:
        projects[project_id]['scenes'] = {}
    
    scene_id = f"scene_{uuid.uuid4().hex[:12]}"
    now = datetime.now().isoformat()
    
    projects[project_id]['scenes'][scene_id] = {
        'name': request.name,
        'location_type': request.location_type,
        'time_of_day': request.time_of_day,
        'weather': request.weather,
        'description': request.description,
        'visual_description': None,
        'reference_image': None,
        'created_at': now,
        'updated_at': now
    }
    
    projects[project_id]['updated_at'] = now
    save_projects(projects)
    
    return {
        "id": scene_id,
        "project_id": project_id,
        **projects[project_id]['scenes'][scene_id]
    }


@router.get("/{scene_id}")
async def get_scene(scene_id: str):
    """获取场景详情"""
    projects = load_projects()
    
    for pid, proj in projects.items():
        if scene_id in proj.get('scenes', {}):
            return {
                "id": scene_id,
                "project_id": pid,
                **proj['scenes'][scene_id]
            }
    
    raise HTTPException(status_code=404, detail="场景不存在")


@router.delete("/{scene_id}")
async def delete_scene(scene_id: str):
    """删除场景"""
    projects = load_projects()
    
    for pid, proj in projects.items():
        if scene_id in proj.get('scenes', {}):
            del proj['scenes'][scene_id]
            proj['updated_at'] = datetime.now().isoformat()
            save_projects(projects)
            return {"success": True}
    
    raise HTTPException(status_code=404, detail="场景不存在")


@router.post("/{scene_id}/generate-image")
async def generate_scene_image(scene_id: str):
    """生成场景参考图"""
    from services.image_gen import generate_image
    
    projects = load_projects()
    
    for pid, proj in projects.items():
        if scene_id in proj.get('scenes', {}):
            scene = proj['scenes'][scene_id]
            
            # 构建提示词
            prompt = scene.get('visual_description') or scene.get('description', '')
            if not prompt:
                raise HTTPException(status_code=400, detail="请先填写场景描述")
            
            # 调用图片生成
            result = await generate_image(
                prompt=prompt,
                style="写实",
                width=1024,
                height=576
            )
            
            proj['scenes'][scene_id]['reference_image'] = result['image_url']
            proj['updated_at'] = datetime.now().isoformat()
            save_projects(projects)
            
            return {
                "id": scene_id,
                "image_url": result['image_url']
            }
    
    raise HTTPException(status_code=404, detail="场景不存在")
