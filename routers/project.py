"""
项目管理 API 路由
"""
from fastapi import APIRouter, HTTPException
from typing import List, Optional
from models import (
    Project, Season, Episode, Character, Scene, Prop, Shot, KeyFrame,
    CreateProjectRequest, UpdateProjectRequest, CreateSeasonRequest, CreateEpisodeRequest,
    UpdateEpisodeRequest, AddCharacterRequest, AddSceneRequest, AddPropRequest, AddShotRequest, AddKeyFrameRequest,
    ProjectSettings
)
from storage import (
    create_project, get_project, list_projects, update_project, delete_project,
    create_season, get_season, get_project_seasons, get_season_episodes,
    create_episode, get_episode,
    get_project_characters, get_episode_characters,
    get_project_scenes, get_episode_scenes,
    get_project_props, get_episode_props,
    get_episode_shots, get_episode_keyframes,
    init_db
)
from datetime import datetime

router = APIRouter()


# ==================== 项目管理 ====================

@router.post("/projects")
async def create_new_project(req: CreateProjectRequest):
    """创建新项目"""
    init_db()
    project = Project(
        name=req.name,
        description=req.description,
        project_type=req.project_type,
        status=req.status
    )
    created = create_project(project)
    return {"success": True, "project": created}


@router.get("/projects")
async def list_all_projects(limit: int = 50, offset: int = 0):
    """列出所有项目"""
    init_db()
    projects = list_projects(limit, offset)
    return {
        "total": len(projects),
        "limit": limit,
        "offset": offset,
        "projects": projects
    }


@router.get("/projects/{project_id}")
async def get_project_detail(project_id: str):
    """获取项目详情"""
    init_db()
    project = get_project(project_id)
    if not project:
        raise HTTPException(status_code=404, detail=f"项目不存在: {project_id}")
    return project


@router.put("/projects/{project_id}")
async def update_project_detail(project_id: str, req: UpdateProjectRequest):
    """更新项目"""
    init_db()
    project = get_project(project_id)
    if not project:
        raise HTTPException(status_code=404, detail=f"项目不存在: {project_id}")
    
    updates = req.model_dump(exclude_none=True)
    updated = update_project(project_id, updates)
    return {"success": True, "project": updated}


@router.delete("/projects/{project_id}")
async def delete_project_detail(project_id: str):
    """删除项目"""
    init_db()
    project = get_project(project_id)
    if not project:
        raise HTTPException(status_code=404, detail=f"项目不存在: {project_id}")
    
    delete_project(project_id)
    return {"success": True, "message": f"项目已删除: {project_id}"}


# ==================== 季管理 ====================

@router.post("/projects/{project_id}/seasons")
async def create_new_season(project_id: str, req: CreateSeasonRequest):
    """创建季"""
    init_db()
    project = get_project(project_id)
    if not project:
        raise HTTPException(status_code=404, detail=f"项目不存在: {project_id}")
    
    season = Season(
        project_id=project_id,
        name=req.name,
        season_number=req.season_number,
        description=req.description
    )
    created = create_season(season)
    return {"success": True, "season": created}


@router.get("/projects/{project_id}/seasons")
async def list_project_seasons(project_id: str):
    """列出项目的所有季"""
    init_db()
    project = get_project(project_id)
    if not project:
        raise HTTPException(status_code=404, detail=f"项目不存在: {project_id}")
    
    seasons = get_project_seasons(project_id)
    return {"total": len(seasons), "seasons": seasons}


@router.get("/seasons/{season_id}")
async def get_season_detail(season_id: str):
    """获取季详情"""
    init_db()
    season = get_season(season_id)
    if not season:
        raise HTTPException(status_code=404, detail=f"季不存在: {season_id}")
    return season


# ==================== 集管理 ====================

@router.post("/projects/{project_id}/seasons/{season_id}/episodes")
async def create_new_episode(project_id: str, season_id: str, req: CreateEpisodeRequest):
    """创建集"""
    init_db()
    project = get_project(project_id)
    if not project:
        raise HTTPException(status_code=404, detail=f"项目不存在: {project_id}")
    
    season = get_season(season_id)
    if not season or season.project_id != project_id:
        raise HTTPException(status_code=404, detail=f"季不存在: {season_id}")
    
    episode = Episode(
        project_id=project_id,
        season_id=season_id,
        name=req.name,
        episode_number=req.episode_number,
        description=req.description,
        duration_minutes=req.duration_minutes,
        status=req.status
    )
    created = create_episode(episode)
    return {"success": True, "episode": created}


@router.get("/seasons/{season_id}/episodes")
async def list_season_episodes(season_id: str):
    """列出季的所有集"""
    init_db()
    season = get_season(season_id)
    if not season:
        raise HTTPException(status_code=404, detail=f"季不存在: {season_id}")
    
    episodes = get_season_episodes(season_id)
    return {"total": len(episodes), "episodes": episodes}


@router.get("/episodes/{episode_id}")
async def get_episode_detail(episode_id: str):
    """获取集详情"""
    init_db()
    episode = get_episode(episode_id)
    if not episode:
        raise HTTPException(status_code=404, detail=f"集不存在: {episode_id}")
    return episode


@router.put("/episodes/{episode_id}")
async def update_episode_detail(episode_id: str, req: UpdateEpisodeRequest):
    """更新集"""
    init_db()
    episode = get_episode(episode_id)
    if not episode:
        raise HTTPException(status_code=404, detail=f"集不存在: {episode_id}")
    
    # TODO: 实现更新逻辑
    return {"success": True, "episode": episode}


# ==================== 角色管理 ====================

@router.post("/projects/{project_id}/characters")
async def add_project_character(project_id: str, req: AddCharacterRequest):
    """添加项目全局角色"""
    init_db()
    project = get_project(project_id)
    if not project:
        raise HTTPException(status_code=404, detail=f"项目不存在: {project_id}")
    
    # TODO: 实现添加逻辑
    return {"success": True, "message": "角色已添加"}


@router.get("/projects/{project_id}/characters")
async def list_project_characters(project_id: str):
    """列出项目全局角色"""
    init_db()
    project = get_project(project_id)
    if not project:
        raise HTTPException(status_code=404, detail=f"项目不存在: {project_id}")
    
    characters = get_project_characters(project_id)
    return {"total": len(characters), "characters": characters}


@router.post("/episodes/{episode_id}/characters")
async def add_episode_character(episode_id: str, req: AddCharacterRequest):
    """添加集的角色"""
    init_db()
    episode = get_episode(episode_id)
    if not episode:
        raise HTTPException(status_code=404, detail=f"集不存在: {episode_id}")
    
    # TODO: 实现添加逻辑
    return {"success": True, "message": "角色已添加"}


@router.get("/episodes/{episode_id}/characters")
async def list_episode_characters(episode_id: str):
    """列出集的角色"""
    init_db()
    episode = get_episode(episode_id)
    if not episode:
        raise HTTPException(status_code=404, detail=f"集不存在: {episode_id}")
    
    characters = get_episode_characters(episode_id)
    return {"total": len(characters), "characters": characters}


# ==================== 场景管理 ====================

@router.post("/projects/{project_id}/scenes")
async def add_project_scene(project_id: str, req: AddSceneRequest):
    """添加项目全局场景"""
    init_db()
    project = get_project(project_id)
    if not project:
        raise HTTPException(status_code=404, detail=f"项目不存在: {project_id}")
    
    # TODO: 实现添加逻辑
    return {"success": True, "message": "场景已添加"}


@router.get("/projects/{project_id}/scenes")
async def list_project_scenes(project_id: str):
    """列出项目全局场景"""
    init_db()
    project = get_project(project_id)
    if not project:
        raise HTTPException(status_code=404, detail=f"项目不存在: {project_id}")
    
    scenes = get_project_scenes(project_id)
    return {"total": len(scenes), "scenes": scenes}


@router.post("/episodes/{episode_id}/scenes")
async def add_episode_scene(episode_id: str, req: AddSceneRequest):
    """添加集的场景"""
    init_db()
    episode = get_episode(episode_id)
    if not episode:
        raise HTTPException(status_code=404, detail=f"集不存在: {episode_id}")
    
    # TODO: 实现添加逻辑
    return {"success": True, "message": "场景已添加"}


@router.get("/episodes/{episode_id}/scenes")
async def list_episode_scenes(episode_id: str):
    """列出集的场景"""
    init_db()
    episode = get_episode(episode_id)
    if not episode:
        raise HTTPException(status_code=404, detail=f"集不存在: {episode_id}")
    
    scenes = get_episode_scenes(episode_id)
    return {"total": len(scenes), "scenes": scenes}


# ==================== 道具管理 ====================

@router.post("/projects/{project_id}/props")
async def add_project_prop(project_id: str, req: AddPropRequest):
    """添加项目全局道具"""
    init_db()
    project = get_project(project_id)
    if not project:
        raise HTTPException(status_code=404, detail=f"项目不存在: {project_id}")
    
    # TODO: 实现添加逻辑
    return {"success": True, "message": "道具已添加"}


@router.get("/projects/{project_id}/props")
async def list_project_props(project_id: str):
    """列出项目全局道具"""
    init_db()
    project = get_project(project_id)
    if not project:
        raise HTTPException(status_code=404, detail=f"项目不存在: {project_id}")
    
    props = get_project_props(project_id)
    return {"total": len(props), "props": props}


@router.post("/episodes/{episode_id}/props")
async def add_episode_prop(episode_id: str, req: AddPropRequest):
    """添加集的道具"""
    init_db()
    episode = get_episode(episode_id)
    if not episode:
        raise HTTPException(status_code=404, detail=f"集不存在: {episode_id}")
    
    # TODO: 实现添加逻辑
    return {"success": True, "message": "道具已添加"}


@router.get("/episodes/{episode_id}/props")
async def list_episode_props(episode_id: str):
    """列出集的道具"""
    init_db()
    episode = get_episode(episode_id)
    if not episode:
        raise HTTPException(status_code=404, detail=f"集不存在: {episode_id}")
    
    props = get_episode_props(episode_id)
    return {"total": len(props), "props": props}


# ==================== 镜头管理 ====================

@router.post("/episodes/{episode_id}/shots")
async def add_episode_shot(episode_id: str, req: AddShotRequest):
    """添加集的镜头"""
    init_db()
    episode = get_episode(episode_id)
    if not episode:
        raise HTTPException(status_code=404, detail=f"集不存在: {episode_id}")
    
    # TODO: 实现添加逻辑
    return {"success": True, "message": "镜头已添加"}


@router.get("/episodes/{episode_id}/shots")
async def list_episode_shots(episode_id: str):
    """列出集的镜头"""
    init_db()
    episode = get_episode(episode_id)
    if not episode:
        raise HTTPException(status_code=404, detail=f"集不存在: {episode_id}")
    
    shots = get_episode_shots(episode_id)
    return {"total": len(shots), "shots": shots}


# ==================== 关键帧管理 ====================

@router.post("/shots/{shot_id}/keyframes")
async def add_shot_keyframe(shot_id: str, req: AddKeyFrameRequest):
    """添加镜头的关键帧"""
    init_db()
    # TODO: 实现添加逻辑
    return {"success": True, "message": "关键帧已添加"}


@router.get("/episodes/{episode_id}/keyframes")
async def list_episode_keyframes(episode_id: str):
    """列出集的所有关键帧"""
    init_db()
    episode = get_episode(episode_id)
    if not episode:
        raise HTTPException(status_code=404, detail=f"集不存在: {episode_id}")
    
    keyframes = get_episode_keyframes(episode_id)
    return {"total": len(keyframes), "keyframes": keyframes}
