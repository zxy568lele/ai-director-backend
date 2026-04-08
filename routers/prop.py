"""
道具管理路由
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

class PropCreate(BaseModel):
    """创建道具请求"""
    name: str
    category: Optional[str] = None  # 类别
    description: Optional[str] = None
    size: Optional[str] = None
    color: Optional[str] = None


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
async def list_props(project_id: str):
    """获取项目的所有道具"""
    projects = load_projects()
    
    if project_id not in projects:
        raise HTTPException(status_code=404, detail="项目不存在")
    
    props = projects[project_id].get('props', {})
    result = []
    for pid, prop in props.items():
        result.append({
            "id": pid,
            "project_id": project_id,
            **prop
        })
    
    return result


@router.post("/project/{project_id}")
async def create_prop(project_id: str, request: PropCreate):
    """创建新道具"""
    projects = load_projects()
    
    if project_id not in projects:
        raise HTTPException(status_code=404, detail="项目不存在")
    
    if 'props' not in projects[project_id]:
        projects[project_id]['props'] = {}
    
    prop_id = f"prop_{uuid.uuid4().hex[:12]}"
    now = datetime.now().isoformat()
    
    projects[project_id]['props'][prop_id] = {
        'name': request.name,
        'category': request.category,
        'description': request.description,
        'size': request.size,
        'color': request.color,
        'reference_image': None,
        'created_at': now,
        'updated_at': now
    }
    
    projects[project_id]['updated_at'] = now
    save_projects(projects)
    
    return {
        "id": prop_id,
        "project_id": project_id,
        **projects[project_id]['props'][prop_id]
    }


@router.delete("/{prop_id}")
async def delete_prop(prop_id: str):
    """删除道具"""
    projects = load_projects()
    
    for pid, proj in projects.items():
        if prop_id in proj.get('props', {}):
            del proj['props'][prop_id]
            proj['updated_at'] = datetime.now().isoformat()
            save_projects(projects)
            return {"success": True}
    
    raise HTTPException(status_code=404, detail="道具不存在")
