"""
项目数据存储层
使用 SQLite 持久化项目数据
"""
import json
import sqlite3
from pathlib import Path
from typing import List, Optional, Dict, Any
from datetime import datetime
from models import Project, Season, Episode, Character, Scene, Prop, Shot, KeyFrame

# 数据库路径
DB_DIR = Path(__file__).parent / "data"
DB_DIR.mkdir(exist_ok=True)
DB_FILE = DB_DIR / "projects.db"


def init_db():
    """初始化数据库"""
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()

    # 项目表
    c.execute('''CREATE TABLE IF NOT EXISTS projects (
        id TEXT PRIMARY KEY,
        name TEXT NOT NULL,
        description TEXT,
        project_type TEXT,
        status TEXT,
        settings TEXT,
        worldview TEXT,
        created_at TEXT,
        updated_at TEXT,
        created_by TEXT,
        last_modified_by TEXT
    )''')

    # 剧本版本历史表
    c.execute('''CREATE TABLE IF NOT EXISTS script_versions (
        id TEXT PRIMARY KEY,
        episode_id TEXT NOT NULL,
        version_number INTEGER NOT NULL,
        content TEXT NOT NULL,
        change_summary TEXT,
        created_at TEXT,
        created_by TEXT,
        metadata TEXT,
        FOREIGN KEY (episode_id) REFERENCES episodes(id)
    )''')

    # 用户上传的参考图片表
    c.execute('''CREATE TABLE IF NOT EXISTS reference_images (
        id TEXT PRIMARY KEY,
        project_id TEXT,
        episode_id TEXT,
        image_type TEXT,
        file_path TEXT,
        original_name TEXT,
        file_size INTEGER,
        width INTEGER,
        height INTEGER,
        analyzed_prompt TEXT,
        analyzed_tags TEXT,
        created_at TEXT,
        FOREIGN KEY (project_id) REFERENCES projects(id),
        FOREIGN KEY (episode_id) REFERENCES episodes(id)
    )''')

    # 用户偏好设置表（新手引导状态等）
    c.execute('''CREATE TABLE IF NOT EXISTS user_preferences (
        id TEXT PRIMARY KEY,
        user_id TEXT,
        preference_key TEXT NOT NULL,
        preference_value TEXT,
        updated_at TEXT
    )''')
    
    # 季表
    c.execute('''CREATE TABLE IF NOT EXISTS seasons (
        id TEXT PRIMARY KEY,
        project_id TEXT NOT NULL,
        name TEXT NOT NULL,
        season_number INTEGER,
        description TEXT,
        created_at TEXT,
        updated_at TEXT,
        FOREIGN KEY (project_id) REFERENCES projects(id)
    )''')
    
    # 集表
    c.execute('''CREATE TABLE IF NOT EXISTS episodes (
        id TEXT PRIMARY KEY,
        project_id TEXT NOT NULL,
        season_id TEXT NOT NULL,
        name TEXT NOT NULL,
        episode_number INTEGER,
        description TEXT,
        duration_minutes REAL,
        status TEXT,
        script_content TEXT,
        script_status TEXT,
        timeline_data TEXT,
        created_at TEXT,
        updated_at TEXT,
        created_by TEXT,
        FOREIGN KEY (project_id) REFERENCES projects(id),
        FOREIGN KEY (season_id) REFERENCES seasons(id)
    )''')
    
    # 角色表
    c.execute('''CREATE TABLE IF NOT EXISTS characters (
        id TEXT PRIMARY KEY,
        project_id TEXT,
        episode_id TEXT,
        name TEXT NOT NULL,
        gender TEXT,
        age TEXT,
        personality TEXT,
        visual_description TEXT,
        reference_image_url TEXT,
        consistency_prompt TEXT,
        created_at TEXT,
        updated_at TEXT,
        FOREIGN KEY (project_id) REFERENCES projects(id),
        FOREIGN KEY (episode_id) REFERENCES episodes(id)
    )''')
    
    # 场景表
    c.execute('''CREATE TABLE IF NOT EXISTS scenes (
        id TEXT PRIMARY KEY,
        project_id TEXT,
        episode_id TEXT,
        name TEXT NOT NULL,
        scene_type TEXT,
        environment_description TEXT,
        visual_prompt TEXT,
        reference_image_url TEXT,
        created_at TEXT,
        updated_at TEXT,
        FOREIGN KEY (project_id) REFERENCES projects(id),
        FOREIGN KEY (episode_id) REFERENCES episodes(id)
    )''')
    
    # 道具表
    c.execute('''CREATE TABLE IF NOT EXISTS props (
        id TEXT PRIMARY KEY,
        project_id TEXT,
        episode_id TEXT,
        name TEXT NOT NULL,
        description TEXT,
        visual_prompt TEXT,
        reference_image_url TEXT,
        created_at TEXT,
        updated_at TEXT,
        FOREIGN KEY (project_id) REFERENCES projects(id),
        FOREIGN KEY (episode_id) REFERENCES episodes(id)
    )''')
    
    # 镜头表
    c.execute('''CREATE TABLE IF NOT EXISTS shots (
        id TEXT PRIMARY KEY,
        episode_id TEXT NOT NULL,
        shot_number INTEGER,
        description TEXT,
        dialogue TEXT,
        action TEXT,
        visual_prompt TEXT,
        camera_movement TEXT,
        duration_seconds REAL,
        created_at TEXT,
        updated_at TEXT,
        FOREIGN KEY (episode_id) REFERENCES episodes(id)
    )''')
    
    # 关键帧表
    c.execute('''CREATE TABLE IF NOT EXISTS keyframes (
        id TEXT PRIMARY KEY,
        shot_id TEXT NOT NULL,
        frame_type TEXT,
        frame_number INTEGER,
        visual_prompt TEXT,
        generated_image_url TEXT,
        created_at TEXT,
        FOREIGN KEY (shot_id) REFERENCES shots(id)
    )''')
    
    conn.commit()
    conn.close()


# ==================== 项目操作 ====================

def create_project(project: Project) -> Project:
    """创建项目"""
    init_db()
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    
    c.execute('''INSERT INTO projects 
        (id, name, description, project_type, status, settings, worldview, created_at, updated_at, created_by)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)''',
        (project.id, project.name, project.description, project.project_type, project.status,
         json.dumps(project.settings.dict()), json.dumps(project.worldview or {}),
         project.created_at.isoformat(), project.updated_at.isoformat(), project.created_by))
    
    conn.commit()
    conn.close()
    return project


def get_project(project_id: str) -> Optional[Project]:
    """获取项目"""
    init_db()
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    
    c.execute('SELECT * FROM projects WHERE id = ?', (project_id,))
    row = c.fetchone()
    conn.close()
    
    if not row:
        return None
    
    # 构建项目对象
    project_dict = {
        'id': row[0], 'name': row[1], 'description': row[2],
        'project_type': row[3], 'status': row[4],
        'settings': json.loads(row[5]), 'worldview': json.loads(row[6]),
        'created_at': datetime.fromisoformat(row[7]),
        'updated_at': datetime.fromisoformat(row[8]),
        'created_by': row[9], 'last_modified_by': row[10]
    }
    
    # 加载季和集
    project_dict['seasons'] = get_project_seasons(project_id)
    project_dict['global_characters'] = get_project_characters(project_id)
    project_dict['global_scenes'] = get_project_scenes(project_id)
    project_dict['global_props'] = get_project_props(project_id)
    
    return Project(**project_dict)


def list_projects(limit: int = 50, offset: int = 0) -> List[Project]:
    """列出项目"""
    init_db()
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    
    c.execute('SELECT id FROM projects ORDER BY updated_at DESC LIMIT ? OFFSET ?', (limit, offset))
    rows = c.fetchall()
    conn.close()
    
    projects = []
    for row in rows:
        project = get_project(row[0])
        if project:
            projects.append(project)
    
    return projects


def update_project(project_id: str, updates: Dict[str, Any]) -> Optional[Project]:
    """更新项目"""
    init_db()
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    
    # 构建更新语句
    set_clauses = []
    values = []
    for key, value in updates.items():
        if key in ['settings', 'worldview']:
            set_clauses.append(f"{key} = ?")
            values.append(json.dumps(value) if isinstance(value, dict) else value)
        elif key != 'id':
            set_clauses.append(f"{key} = ?")
            values.append(value)
    
    set_clauses.append("updated_at = ?")
    values.append(datetime.now().isoformat())
    values.append(project_id)
    
    sql = f"UPDATE projects SET {', '.join(set_clauses)} WHERE id = ?"
    c.execute(sql, values)
    conn.commit()
    conn.close()
    
    return get_project(project_id)


def delete_project(project_id: str) -> bool:
    """删除项目"""
    init_db()
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    
    # 级联删除
    c.execute('DELETE FROM keyframes WHERE shot_id IN (SELECT id FROM shots WHERE episode_id IN (SELECT id FROM episodes WHERE project_id = ?))', (project_id,))
    c.execute('DELETE FROM shots WHERE episode_id IN (SELECT id FROM episodes WHERE project_id = ?)', (project_id,))
    c.execute('DELETE FROM characters WHERE project_id = ?', (project_id,))
    c.execute('DELETE FROM scenes WHERE project_id = ?', (project_id,))
    c.execute('DELETE FROM props WHERE project_id = ?', (project_id,))
    c.execute('DELETE FROM episodes WHERE project_id = ?', (project_id,))
    c.execute('DELETE FROM seasons WHERE project_id = ?', (project_id,))
    c.execute('DELETE FROM projects WHERE id = ?', (project_id,))
    
    conn.commit()
    conn.close()
    return True


# ==================== 季操作 ====================

def get_project_seasons(project_id: str) -> List[Season]:
    """获取项目的所有季"""
    init_db()
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    
    c.execute('SELECT id FROM seasons WHERE project_id = ? ORDER BY season_number', (project_id,))
    rows = c.fetchall()
    conn.close()
    
    seasons = []
    for row in rows:
        season = get_season(row[0])
        if season:
            seasons.append(season)
    
    return seasons


def get_season(season_id: str) -> Optional[Season]:
    """获取季"""
    init_db()
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    
    c.execute('SELECT * FROM seasons WHERE id = ?', (season_id,))
    row = c.fetchone()
    conn.close()
    
    if not row:
        return None
    
    season_dict = {
        'id': row[0], 'project_id': row[1], 'name': row[2],
        'season_number': row[3], 'description': row[4],
        'created_at': datetime.fromisoformat(row[5]),
        'updated_at': datetime.fromisoformat(row[6])
    }
    
    # 加载集
    season_dict['episodes'] = get_season_episodes(season_id)
    
    return Season(**season_dict)


def get_season_episodes(season_id: str) -> List[Episode]:
    """获取季的所有集"""
    init_db()
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    
    c.execute('SELECT id FROM episodes WHERE season_id = ? ORDER BY episode_number', (season_id,))
    rows = c.fetchall()
    conn.close()
    
    episodes = []
    for row in rows:
        episode = get_episode(row[0])
        if episode:
            episodes.append(episode)
    
    return episodes


def create_season(season: Season) -> Season:
    """创建季"""
    init_db()
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    
    c.execute('''INSERT INTO seasons 
        (id, project_id, name, season_number, description, created_at, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)''',
        (season.id, season.project_id, season.name, season.season_number,
         season.description, season.created_at.isoformat(), season.updated_at.isoformat()))
    
    conn.commit()
    conn.close()
    return season


# ==================== 集操作 ====================

def get_episode(episode_id: str) -> Optional[Episode]:
    """获取集"""
    init_db()
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    
    c.execute('SELECT * FROM episodes WHERE id = ?', (episode_id,))
    row = c.fetchone()
    conn.close()
    
    if not row:
        return None
    
    episode_dict = {
        'id': row[0], 'project_id': row[1], 'season_id': row[2],
        'name': row[3], 'episode_number': row[4], 'description': row[5],
        'duration_minutes': row[6], 'status': row[7],
        'script_content': row[8], 'script_status': row[9],
        'timeline_data': json.loads(row[10]) if row[10] else None,
        'created_at': datetime.fromisoformat(row[11]),
        'updated_at': datetime.fromisoformat(row[12]),
        'created_by': row[13]
    }
    
    # 加载资源
    episode_dict['characters'] = get_episode_characters(episode_id)
    episode_dict['scenes'] = get_episode_scenes(episode_id)
    episode_dict['props'] = get_episode_props(episode_id)
    episode_dict['shots'] = get_episode_shots(episode_id)
    episode_dict['keyframes'] = get_episode_keyframes(episode_id)
    
    return Episode(**episode_dict)


def create_episode(episode: Episode) -> Episode:
    """创建集"""
    init_db()
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    
    c.execute('''INSERT INTO episodes 
        (id, project_id, season_id, name, episode_number, description, duration_minutes, status, 
         script_content, script_status, timeline_data, created_at, updated_at, created_by)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)''',
        (episode.id, episode.project_id, episode.season_id, episode.name, episode.episode_number,
         episode.description, episode.duration_minutes, episode.status,
         episode.script_content, episode.script_status,
         json.dumps(episode.timeline_data) if episode.timeline_data else None,
         episode.created_at.isoformat(), episode.updated_at.isoformat(), episode.created_by))
    
    conn.commit()
    conn.close()
    return episode


# ==================== 资源操作 ====================

def get_project_characters(project_id: str) -> List[Character]:
    """获取项目全局角色"""
    init_db()
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    
    c.execute('SELECT * FROM characters WHERE project_id = ? AND episode_id IS NULL', (project_id,))
    rows = c.fetchall()
    conn.close()
    
    characters = []
    for row in rows:
        char_dict = {
            'id': row[0], 'name': row[3], 'gender': row[4], 'age': row[5],
            'personality': row[6], 'visual_description': row[7],
            'reference_image_url': row[8], 'consistency_prompt': row[9],
            'created_at': datetime.fromisoformat(row[10]),
            'updated_at': datetime.fromisoformat(row[11])
        }
        characters.append(Character(**char_dict))
    
    return characters


def get_episode_characters(episode_id: str) -> List[Character]:
    """获取集的角色"""
    init_db()
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    
    c.execute('SELECT * FROM characters WHERE episode_id = ?', (episode_id,))
    rows = c.fetchall()
    conn.close()
    
    characters = []
    for row in rows:
        char_dict = {
            'id': row[0], 'name': row[3], 'gender': row[4], 'age': row[5],
            'personality': row[6], 'visual_description': row[7],
            'reference_image_url': row[8], 'consistency_prompt': row[9],
            'created_at': datetime.fromisoformat(row[10]),
            'updated_at': datetime.fromisoformat(row[11])
        }
        characters.append(Character(**char_dict))
    
    return characters


def get_project_scenes(project_id: str) -> List[Scene]:
    """获取项目全局场景"""
    init_db()
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    
    c.execute('SELECT * FROM scenes WHERE project_id = ? AND episode_id IS NULL', (project_id,))
    rows = c.fetchall()
    conn.close()
    
    scenes = []
    for row in rows:
        scene_dict = {
            'id': row[0], 'name': row[3], 'scene_type': row[4],
            'environment_description': row[5], 'visual_prompt': row[6],
            'reference_image_url': row[7],
            'created_at': datetime.fromisoformat(row[8]),
            'updated_at': datetime.fromisoformat(row[9])
        }
        scenes.append(Scene(**scene_dict))
    
    return scenes


def get_episode_scenes(episode_id: str) -> List[Scene]:
    """获取集的场景"""
    init_db()
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    
    c.execute('SELECT * FROM scenes WHERE episode_id = ?', (episode_id,))
    rows = c.fetchall()
    conn.close()
    
    scenes = []
    for row in rows:
        scene_dict = {
            'id': row[0], 'name': row[3], 'scene_type': row[4],
            'environment_description': row[5], 'visual_prompt': row[6],
            'reference_image_url': row[7],
            'created_at': datetime.fromisoformat(row[8]),
            'updated_at': datetime.fromisoformat(row[9])
        }
        scenes.append(Scene(**scene_dict))
    
    return scenes


def get_project_props(project_id: str) -> List[Prop]:
    """获取项目全局道具"""
    init_db()
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    
    c.execute('SELECT * FROM props WHERE project_id = ? AND episode_id IS NULL', (project_id,))
    rows = c.fetchall()
    conn.close()
    
    props = []
    for row in rows:
        prop_dict = {
            'id': row[0], 'name': row[3], 'description': row[4],
            'visual_prompt': row[5], 'reference_image_url': row[6],
            'created_at': datetime.fromisoformat(row[7]),
            'updated_at': datetime.fromisoformat(row[8])
        }
        props.append(Prop(**prop_dict))
    
    return props


def get_episode_props(episode_id: str) -> List[Prop]:
    """获取集的道具"""
    init_db()
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    
    c.execute('SELECT * FROM props WHERE episode_id = ?', (episode_id,))
    rows = c.fetchall()
    conn.close()
    
    props = []
    for row in rows:
        prop_dict = {
            'id': row[0], 'name': row[3], 'description': row[4],
            'visual_prompt': row[5], 'reference_image_url': row[6],
            'created_at': datetime.fromisoformat(row[7]),
            'updated_at': datetime.fromisoformat(row[8])
        }
        props.append(Prop(**prop_dict))
    
    return props


def get_episode_shots(episode_id: str) -> List[Shot]:
    """获取集的镜头"""
    init_db()
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    
    c.execute('SELECT * FROM shots WHERE episode_id = ? ORDER BY shot_number', (episode_id,))
    rows = c.fetchall()
    conn.close()
    
    shots = []
    for row in rows:
        shot_dict = {
            'id': row[0], 'shot_number': row[2], 'description': row[3],
            'dialogue': row[4], 'action': row[5], 'visual_prompt': row[6],
            'camera_movement': row[7], 'duration_seconds': row[8],
            'created_at': datetime.fromisoformat(row[9]),
            'updated_at': datetime.fromisoformat(row[10])
        }
        shots.append(Shot(**shot_dict))
    
    return shots


def get_episode_keyframes(episode_id: str) -> List[KeyFrame]:
    """获取集的所有关键帧"""
    init_db()
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    
    c.execute('''SELECT kf.* FROM keyframes kf 
        JOIN shots s ON kf.shot_id = s.id 
        WHERE s.episode_id = ?''', (episode_id,))
    rows = c.fetchall()
    conn.close()
    
    keyframes = []
    for row in rows:
        kf_dict = {
            'id': row[0], 'shot_id': row[1], 'frame_type': row[2],
            'frame_number': row[3], 'visual_prompt': row[4],
            'generated_image_url': row[5],
            'created_at': datetime.fromisoformat(row[6])
        }
        keyframes.append(KeyFrame(**kf_dict))
    
    return keyframes


# ==================== 剧本版本历史持久化 ====================

import uuid

def save_script_version(
    episode_id: str,
    content: str,
    change_summary: str = "",
    created_by: str = "user",
    metadata: dict = None
) -> dict:
    """保存剧本版本"""
    init_db()
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    
    version_id = str(uuid.uuid4())
    now = datetime.now().isoformat()
    
    # 获取当前版本号
    c.execute('SELECT MAX(version_number) FROM script_versions WHERE episode_id = ?', (episode_id,))
    result = c.fetchone()
    version_number = (result[0] or 0) + 1
    
    c.execute('''INSERT INTO script_versions 
        (id, episode_id, version_number, content, change_summary, created_at, created_by, metadata)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)''',
        (version_id, episode_id, version_number, content, change_summary, now, created_by, json.dumps(metadata or {}))
    )
    
    conn.commit()
    conn.close()
    
    return {
        "id": version_id,
        "episode_id": episode_id,
        "version_number": version_number,
        "content": content,
        "change_summary": change_summary,
        "created_at": now,
        "created_by": created_by,
        "metadata": metadata or {}
    }


def get_script_versions(episode_id: str, limit: int = 50) -> List[dict]:
    """获取剧本版本历史"""
    init_db()
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    
    c.execute('''SELECT id, episode_id, version_number, content, change_summary, created_at, created_by, metadata
        FROM script_versions WHERE episode_id = ? ORDER BY version_number DESC LIMIT ?''',
        (episode_id, limit)
    )
    rows = c.fetchall()
    conn.close()
    
    return [{
        "id": row[0], "episode_id": row[1], "version_number": row[2],
        "content": row[3], "change_summary": row[4],
        "created_at": row[5], "created_by": row[6],
        "metadata": json.loads(row[7] or "{}")
    } for row in rows]


def get_script_version(version_id: str) -> Optional[dict]:
    """获取单个版本"""
    init_db()
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    
    c.execute('''SELECT id, episode_id, version_number, content, change_summary, created_at, created_by, metadata
        FROM script_versions WHERE id = ?''', (version_id,))
    row = c.fetchone()
    conn.close()
    
    if not row:
        return None
    
    return {
        "id": row[0], "episode_id": row[1], "version_number": row[2],
        "content": row[3], "change_summary": row[4],
        "created_at": row[5], "created_by": row[6],
        "metadata": json.loads(row[7] or "{}")
    }


def delete_script_versions(episode_id: str, keep_last: int = 20) -> int:
    """删除旧版本，保留最近 N 个"""
    init_db()
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    
    c.execute('''DELETE FROM script_versions WHERE episode_id = ? AND id NOT IN 
        (SELECT id FROM script_versions WHERE episode_id = ? ORDER BY version_number DESC LIMIT ?)''',
        (episode_id, episode_id, keep_last)
    )
    
    deleted = c.rowcount
    conn.commit()
    conn.close()
    
    return deleted


# ==================== 参考图片管理 ====================

def save_reference_image(
    image_type: str,
    file_path: str,
    original_name: str,
    file_size: int,
    width: int = None,
    height: int = None,
    project_id: str = None,
    episode_id: str = None,
) -> dict:
    """保存参考图片记录"""
    init_db()
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    
    image_id = str(uuid.uuid4())
    now = datetime.now().isoformat()
    
    c.execute('''INSERT INTO reference_images
        (id, project_id, episode_id, image_type, file_path, original_name, file_size, width, height, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)''',
        (image_id, project_id, episode_id, image_type, file_path, original_name, file_size, width, height, now)
    )
    
    conn.commit()
    conn.close()
    
    return {
        "id": image_id, "project_id": project_id, "episode_id": episode_id,
        "image_type": image_type, "file_path": file_path, "original_name": original_name,
        "file_size": file_size, "width": width, "height": height, "created_at": now
    }


def update_reference_image_analysis(image_id: str, analyzed_prompt: str, analyzed_tags: List[str]) -> bool:
    """更新图片分析结果（反推风格）"""
    init_db()
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    
    c.execute('''UPDATE reference_images 
        SET analyzed_prompt = ?, analyzed_tags = ? WHERE id = ?''',
        (analyzed_prompt, json.dumps(analyzed_tags, ensure_ascii=False), image_id)
    )
    
    updated = c.rowcount > 0
    conn.commit()
    conn.close()
    
    return updated


def get_reference_images(project_id: str = None, episode_id: str = None, image_type: str = None) -> List[dict]:
    """获取参考图片列表"""
    init_db()
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    
    query = 'SELECT * FROM reference_images WHERE 1=1'
    params = []
    
    if project_id:
        query += ' AND project_id = ?'; params.append(project_id)
    if episode_id:
        query += ' AND episode_id = ?'; params.append(episode_id)
    if image_type:
        query += ' AND image_type = ?'; params.append(image_type)
    
    query += ' ORDER BY created_at DESC'
    
    c.execute(query, params)
    rows = c.fetchall()
    conn.close()
    
    return [{
        "id": row[0], "project_id": row[1], "episode_id": row[2],
        "image_type": row[3], "file_path": row[4], "original_name": row[5],
        "file_size": row[6], "width": row[7], "height": row[8],
        "analyzed_prompt": row[9], "analyzed_tags": json.loads(row[10] or "[]"),
        "created_at": row[11]
    } for row in rows]


def delete_reference_image(image_id: str) -> bool:
    """删除参考图片"""
    init_db()
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    
    c.execute('DELETE FROM reference_images WHERE id = ?', (image_id,))
    deleted = c.rowcount > 0
    conn.commit()
    conn.close()
    
    return deleted


# ==================== 用户偏好设置 ====================

def get_user_preference(user_id: str, key: str) -> Optional[str]:
    """获取用户偏好"""
    init_db()
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    
    c.execute('SELECT preference_value FROM user_preferences WHERE user_id = ? AND preference_key = ?',
        (user_id, key))
    row = c.fetchone()
    conn.close()
    
    return row[0] if row else None


def set_user_preference(user_id: str, key: str, value: str):
    """设置用户偏好"""
    init_db()
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    
    now = datetime.now().isoformat()
    
    c.execute('''INSERT OR REPLACE INTO user_preferences (id, user_id, preference_key, preference_value, updated_at)
        VALUES (
            COALESCE((SELECT id FROM user_preferences WHERE user_id = ? AND preference_key = ?), ?),
            ?, ?, ?, ?
        )''',
        (user_id, key, str(uuid.uuid4()), user_id, key, value, now)
    )
    
    conn.commit()
    conn.close()


def get_all_user_preferences(user_id: str) -> Dict[str, str]:
    """获取用户所有偏好"""
    init_db()
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    
    c.execute('SELECT preference_key, preference_value FROM user_preferences WHERE user_id = ?', (user_id,))
    rows = c.fetchall()
    conn.close()
    
    return {row[0]: row[1] for row in rows}


# ==================== 数据导入导出 ====================

def export_project_data(project_id: str) -> dict:
    """导出项目完整数据"""
    init_db()
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    
    # 获取项目
    c.execute('SELECT * FROM projects WHERE id = ?', (project_id,))
    project_row = c.fetchone()
    if not project_row:
        conn.close()
        return None
    
    # 获取季
    c.execute('SELECT * FROM seasons WHERE project_id = ?', (project_id,))
    seasons = c.fetchall()
    
    # 获取集
    c.execute('SELECT * FROM episodes WHERE project_id = ?', (project_id,))
    episodes = c.fetchall()
    
    # 获取角色/场景/道具
    c.execute('SELECT * FROM characters WHERE project_id = ?', (project_id,))
    characters = c.fetchall()
    
    c.execute('SELECT * FROM scenes WHERE project_id = ?', (project_id,))
    scenes = c.fetchall()
    
    c.execute('SELECT * FROM props WHERE project_id = ?', (project_id,))
    props = c.fetchall()
    
    conn.close()
    
    return {
        "export_version": "1.0",
        "exported_at": datetime.now().isoformat(),
        "project": project_row,
        "seasons": seasons,
        "episodes": episodes,
        "characters": characters,
        "scenes": scenes,
        "props": props,
    }


def import_project_data(data: dict, merge: bool = False) -> str:
    """导入项目数据，返回新项目ID"""
    init_db()
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    
    project_id = str(uuid.uuid4())
    now = datetime.now().isoformat()
    
    # 导入项目
    p = data["project"]
    c.execute('''INSERT INTO projects 
        (id, name, description, project_type, status, settings, worldview, created_at, updated_at, created_by, last_modified_by)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)''',
        (project_id, p[1], p[2], p[3], p[4], p[5], p[6], now, now, p[9], p[10])
    )
    
    # 导入季/集/角色等（重新生成ID）
    id_map = {"seasons": {}, "episodes": {}}
    
    for s in data.get("seasons", []):
        new_id = str(uuid.uuid4())
        id_map["seasons"][s[0]] = new_id
        c.execute('''INSERT INTO seasons (id, project_id, name, season_number, description, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)''',
            (new_id, project_id, s[2], s[3], s[4], now, now)
        )
    
    for e in data.get("episodes", []):
        new_id = str(uuid.uuid4())
        old_season_id = e[2]
        new_season_id = id_map["seasons"].get(old_season_id)
        id_map["episodes"][e[0]] = new_id
        c.execute('''INSERT INTO episodes 
            (id, project_id, season_id, name, episode_number, description, duration_minutes, status, script_content, script_status, timeline_data, created_at, updated_at, created_by)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)''',
            (new_id, project_id, new_season_id, e[3], e[4], e[5], e[6], e[7], e[8], e[9], e[10], now, now, e[13])
        )
    
    for ch in data.get("characters", []):
        new_id = str(uuid.uuid4())
        old_ep_id = ch[2]
        new_ep_id = id_map["episodes"].get(old_ep_id) if old_ep_id else None
        c.execute('''INSERT INTO characters 
            (id, project_id, episode_id, name, gender, age, personality, visual_description, reference_image_url, consistency_prompt, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)''',
            (new_id, project_id, new_ep_id, ch[3], ch[4], ch[5], ch[6], ch[7], ch[8], ch[9], now, now)
        )
    
    for sc in data.get("scenes", []):
        new_id = str(uuid.uuid4())
        c.execute('''INSERT INTO scenes 
            (id, project_id, episode_id, name, scene_type, environment_description, visual_prompt, reference_image_url, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)''',
            (new_id, project_id, None, sc[3], sc[4], sc[5], sc[6], sc[7], now, now)
        )
    
    for pr in data.get("props", []):
        new_id = str(uuid.uuid4())
        c.execute('''INSERT INTO props 
            (id, project_id, episode_id, name, description, visual_prompt, reference_image_url, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)''',
            (new_id, project_id, None, pr[3], pr[4], pr[5], pr[6], now, now)
        )
    
    conn.commit()
    conn.close()
    
    return project_id
