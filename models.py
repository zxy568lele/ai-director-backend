"""
数据模型定义
项目 → 季 → 集 的完整层级结构
"""
from datetime import datetime
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field
from enum import Enum


class ProjectType(str, Enum):
    """项目类型"""
    SHORT_DRAMA = "short_drama"      # AI短剧
    MOTION_COMIC = "motion_comic"    # AI漫剧
    STORYBOARD = "storyboard"        # AI分镜


class ProjectStatus(str, Enum):
    """项目状态"""
    DRAFT = "draft"           # 草稿
    IN_PROGRESS = "in_progress"  # 进行中
    COMPLETED = "completed"   # 已完成
    ARCHIVED = "archived"     # 已归档


# ==================== 基础模型 ====================

class CharacterBase(BaseModel):
    """角色基础信息"""
    name: str
    gender: Optional[str] = None
    age: Optional[str] = None
    personality: Optional[str] = None
    visual_description: Optional[str] = None
    reference_image_url: Optional[str] = None
    consistency_prompt: Optional[str] = None


class Character(CharacterBase):
    """角色（带ID）"""
    id: str = Field(default_factory=lambda: f"char_{datetime.now().timestamp()}")
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)


class SceneBase(BaseModel):
    """场景基础信息"""
    name: str
    scene_type: Optional[str] = None  # 室内/室外/幻想等
    environment_description: Optional[str] = None
    visual_prompt: Optional[str] = None
    reference_image_url: Optional[str] = None


class Scene(SceneBase):
    """场景（带ID）"""
    id: str = Field(default_factory=lambda: f"scene_{datetime.now().timestamp()}")
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)


class PropBase(BaseModel):
    """道具基础信息"""
    name: str
    description: Optional[str] = None
    visual_prompt: Optional[str] = None
    reference_image_url: Optional[str] = None


class Prop(PropBase):
    """道具（带ID）"""
    id: str = Field(default_factory=lambda: f"prop_{datetime.now().timestamp()}")
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)


class ShotBase(BaseModel):
    """镜头基础信息"""
    shot_number: int
    description: Optional[str] = None
    dialogue: Optional[str] = None
    action: Optional[str] = None
    visual_prompt: Optional[str] = None
    camera_movement: Optional[str] = None
    duration_seconds: Optional[float] = None


class Shot(ShotBase):
    """镜头（带ID）"""
    id: str = Field(default_factory=lambda: f"shot_{datetime.now().timestamp()}")
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)


class KeyFrame(BaseModel):
    """关键帧"""
    id: str = Field(default_factory=lambda: f"kf_{datetime.now().timestamp()}")
    shot_id: str
    frame_type: str  # start / end / keyframe
    frame_number: Optional[int] = None  # 九宫格中的位置 1-9
    visual_prompt: str
    generated_image_url: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.now)


# ==================== 集级别 ====================

class EpisodeBase(BaseModel):
    """集基础信息"""
    name: str
    episode_number: int
    description: Optional[str] = None
    duration_minutes: Optional[float] = None
    status: ProjectStatus = ProjectStatus.DRAFT


class Episode(EpisodeBase):
    """集（完整信息）"""
    id: str = Field(default_factory=lambda: f"ep_{datetime.now().timestamp()}")
    season_id: str
    project_id: str
    
    # 资源
    characters: List[Character] = []
    scenes: List[Scene] = []
    props: List[Prop] = []
    shots: List[Shot] = []
    keyframes: List[KeyFrame] = []
    
    # 脚本
    script_content: Optional[str] = None
    script_status: str = "draft"  # draft / generated / approved
    
    # 时间线
    timeline_data: Optional[Dict[str, Any]] = None
    
    # 元数据
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)
    created_by: Optional[str] = None


# ==================== 季级别 ====================

class SeasonBase(BaseModel):
    """季基础信息"""
    name: str
    season_number: int
    description: Optional[str] = None


class Season(SeasonBase):
    """季（完整信息）"""
    id: str = Field(default_factory=lambda: f"season_{datetime.now().timestamp()}")
    project_id: str
    episodes: List[Episode] = []
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)


# ==================== 项目级别 ====================

class ProjectSettings(BaseModel):
    """项目设置"""
    language: str = "zh-CN"
    target_duration_minutes: Optional[float] = None
    visual_style: Optional[str] = None  # 漫画 / 真人 / 3D 等
    chat_model: Optional[str] = None
    image_model: Optional[str] = None
    video_model: Optional[str] = None
    voice_model: Optional[str] = None


class ProjectBase(BaseModel):
    """项目基础信息"""
    name: str
    description: Optional[str] = None
    project_type: ProjectType = ProjectType.SHORT_DRAMA
    status: ProjectStatus = ProjectStatus.DRAFT


class Project(ProjectBase):
    """项目（完整信息）"""
    id: str = Field(default_factory=lambda: f"proj_{datetime.now().timestamp()}")
    
    # 层级
    seasons: List[Season] = []
    
    # 全局资源
    global_characters: List[Character] = []
    global_scenes: List[Scene] = []
    global_props: List[Prop] = []
    
    # 世界观
    worldview: Optional[Dict[str, Any]] = None
    
    # 设置
    settings: ProjectSettings = Field(default_factory=ProjectSettings)
    
    # 元数据
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)
    created_by: Optional[str] = None
    last_modified_by: Optional[str] = None


# ==================== API 请求/响应模型 ====================

class CreateProjectRequest(ProjectBase):
    """创建项目请求"""
    pass


class UpdateProjectRequest(BaseModel):
    """更新项目请求"""
    name: Optional[str] = None
    description: Optional[str] = None
    status: Optional[ProjectStatus] = None
    settings: Optional[ProjectSettings] = None


class CreateSeasonRequest(SeasonBase):
    """创建季请求"""
    pass


class CreateEpisodeRequest(EpisodeBase):
    """创建集请求"""
    pass


class UpdateEpisodeRequest(BaseModel):
    """更新集请求"""
    name: Optional[str] = None
    description: Optional[str] = None
    duration_minutes: Optional[float] = None
    status: Optional[ProjectStatus] = None
    script_content: Optional[str] = None
    script_status: Optional[str] = None


class AddCharacterRequest(CharacterBase):
    """添加角色请求"""
    pass


class AddSceneRequest(SceneBase):
    """添加场景请求"""
    pass


class AddPropRequest(PropBase):
    """添加道具请求"""
    pass


class AddShotRequest(ShotBase):
    """添加镜头请求"""
    pass


class AddKeyFrameRequest(BaseModel):
    """添加关键帧请求"""
    shot_id: str
    frame_type: str
    frame_number: Optional[int] = None
    visual_prompt: str
    generated_image_url: Optional[str] = None
