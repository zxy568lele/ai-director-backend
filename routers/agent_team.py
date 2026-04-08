"""
AI 导演团队 - 多 Agent 协作系统
参考: Vadim 的 16 Agent 团队架构
"""
from fastapi import APIRouter, HTTPException, BackgroundTasks
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from datetime import datetime
import json
import os

router = APIRouter()

# ==================== Agent 定义 ====================

DIRECTOR_AGENTS = {
    "jarvis": {
        "name": "Jarvis",
        "role": "指挥中枢",
        "description": "统筹协调所有 Agent，随时待命响应指令",
        "model": "deepseek-chat",
        "skills": ["coordination", "task_routing", "memory_management"],
        "schedule": "on_demand",
        "color": "#FF4500"
    },
    "atlas": {
        "name": "Atlas",
        "role": "研究专家",
        "description": "深度研究爆款内容、竞品分析、趋势挖掘",
        "model": "deepseek-chat",
        "skills": ["research", "web_search", "competitor_analysis"],
        "schedule": "every_hour",
        "color": "#4169E1"
    },
    "scribe": {
        "name": "Scribe",
        "role": "文案专家",
        "description": "根据研究成果生成剧本、文案、内容草稿",
        "model": "deepseek-chat",
        "skills": ["script_writing", "content_creation", "style_mimicry"],
        "schedule": "every_3_hours",
        "color": "#32CD32"
    },
    "trendy": {
        "name": "Trendy",
        "role": "趋势侦察",
        "description": "监控抖音、小红书、B站热点，发现爆款机会",
        "model": "deepseek-chat",
        "skills": ["trend_monitoring", "hotspot_detection", "platform_tracking"],
        "schedule": "every_2_hours",
        "color": "#FFD700"
    },
    "clawd": {
        "name": "Clawd",
        "role": "开发专家",
        "description": "编写代码、构建功能、开发产品",
        "model": "deepseek-chat",
        "skills": ["coding", "feature_development", "debugging"],
        "schedule": "daily_11pm",
        "color": "#9932CC"
    },
    "sentinel": {
        "name": "Sentinel",
        "role": "审查专家",
        "description": "代码审查、质量检查、Bug 监测",
        "model": "deepseek-chat",
        "skills": ["code_review", "quality_check", "bug_detection"],
        "schedule": "every_2_hours",
        "color": "#DC143C"
    },
    "clip": {
        "name": "Clip",
        "role": "剪辑专家",
        "description": "视频剪辑、字幕生成、片段提取",
        "model": "deepseek-chat",
        "skills": ["video_editing", "subtitle_generation", "clip_extraction"],
        "schedule": "on_demand",
        "color": "#00CED1"
    },
    "designer": {
        "name": "Designer",
        "role": "视觉设计师",
        "description": "生成封面、配图、分镜图",
        "model": "deepseek-chat",
        "skills": ["image_generation", "cover_design", "storyboard_visual"],
        "schedule": "on_demand",
        "color": "#FF69B4"
    },
    "publisher": {
        "name": "Publisher",
        "role": "发布专家",
        "description": "多平台发布、内容分发",
        "model": "deepseek-chat",
        "skills": ["multi_platform_publish", "content_distribution"],
        "schedule": "on_demand",
        "color": "#20B2AA"
    },
    # ===== 新增 Agent =====
    "motion": {
        "name": "Motion",
        "role": "动效设计师",
        "description": "生成动画效果、转场动画、片头片尾",
        "model": "deepseek-chat",
        "skills": ["motion_graphics", "transition_effects", "intro_outro"],
        "schedule": "on_demand",
        "color": "#9370DB"
    },
    "seo": {
        "name": "SEO",
        "role": "SEO专家",
        "description": "优化搜索排名、关键词研究、内容优化",
        "model": "deepseek-chat",
        "skills": ["seo_optimization", "keyword_research", "content_optimization"],
        "schedule": "daily_9am",
        "color": "#3CB371"
    },
    "analyst": {
        "name": "Analyst",
        "role": "数据分析师",
        "description": "分析数据表现、用户行为、内容效果",
        "model": "deepseek-chat",
        "skills": ["data_analysis", "user_behavior", "performance_metrics"],
        "schedule": "daily_8am",
        "color": "#4682B4"
    },
    "storyboard": {
        "name": "Storyboard",
        "role": "分镜师",
        "description": "设计分镜脚本、镜头语言、画面构图",
        "model": "deepseek-chat",
        "skills": ["storyboard_design", "shot_composition", "visual_narrative"],
        "schedule": "on_demand",
        "color": "#DAA520"
    },
    "character": {
        "name": "Character",
        "role": "角色设计师",
        "description": "设计角色形象、人物设定、一致性管理",
        "model": "deepseek-chat",
        "skills": ["character_design", "consistency_management", "style_guide"],
        "schedule": "on_demand",
        "color": "#CD853F"
    },
    "voice": {
        "name": "Voice",
        "role": "配音专家",
        "description": "配音指导、音色选择、台词优化",
        "model": "deepseek-chat",
        "skills": ["voice_direction", "voice_selection", "dialogue_optimization"],
        "schedule": "on_demand",
        "color": "#8B4513"
    },
    "sound": {
        "name": "Sound",
        "role": "音效师",
        "description": "音效设计、背景音乐、音频混音",
        "model": "deepseek-chat",
        "skills": ["sound_design", "background_music", "audio_mixing"],
        "schedule": "on_demand",
        "color": "#2F4F4F"
    }
}

# 定时任务配置
SCHEDULE_CONFIG = {
    "every_hour": {"cron": "0 * * * *", "description": "每小时执行"},
    "every_2_hours": {"cron": "0 */2 * * *", "description": "每2小时执行"},
    "every_3_hours": {"cron": "0 */3 * * *", "description": "每3小时执行"},
    "daily_8am": {"cron": "0 8 * * *", "description": "每天8点执行"},
    "daily_9am": {"cron": "0 9 * * *", "description": "每天9点执行"},
    "daily_11pm": {"cron": "0 23 * * *", "description": "每天23点执行"},
    "on_demand": {"cron": None, "description": "按需调用"}
}


# ==================== 请求模型 ====================

class CreateTeamRequest(BaseModel):
    """创建团队请求"""
    team_name: str
    description: str = ""
    agents: List[str] = ["jarvis", "atlas", "scribe", "trendy"]


class AgentTaskRequest(BaseModel):
    """Agent 任务请求"""
    agent_id: str
    task: str
    context: str = ""
    priority: str = "normal"  # low, normal, high


class TeamMemoryRequest(BaseModel):
    """团队记忆请求"""
    agent_id: str
    memory_type: str  # profile, rules, tasks, api_keys
    content: str


class ScheduleTaskRequest(BaseModel):
    """定时任务请求"""
    agent_id: str
    schedule: str  # every_hour, every_2_hours, daily_11pm
    task_prompt: str
    enabled: bool = True


# ==================== API 路由 ====================

@router.get("/agents")
async def list_agents():
    """列出所有可用的 Agent"""
    return {
        "agents": [
            {
                "id": agent_id,
                **agent_info,
                "schedule_info": SCHEDULE_CONFIG.get(agent_info["schedule"], {})
            }
            for agent_id, agent_info in DIRECTOR_AGENTS.items()
        ]
    }


@router.get("/agents/{agent_id}")
async def get_agent(agent_id: str):
    """获取单个 Agent 详情"""
    if agent_id not in DIRECTOR_AGENTS:
        raise HTTPException(status_code=404, detail=f"Agent {agent_id} 不存在")
    
    agent = DIRECTOR_AGENTS[agent_id]
    return {
        "id": agent_id,
        **agent,
        "schedule_info": SCHEDULE_CONFIG.get(agent["schedule"], {})
    }


@router.post("/team/create")
async def create_team(req: CreateTeamRequest):
    """创建导演团队"""
    # 验证 agent 是否存在
    invalid_agents = [a for a in req.agents if a not in DIRECTOR_AGENTS]
    if invalid_agents:
        raise HTTPException(status_code=400, detail=f"无效的 Agent: {invalid_agents}")
    
    team_config = {
        "team_name": req.team_name,
        "description": req.description,
        "created_at": datetime.now().isoformat(),
        "agents": [
            {
                "id": agent_id,
                **DIRECTOR_AGENTS[agent_id]
            }
            for agent_id in req.agents
        ]
    }
    
    # 保存团队配置
    team_file = f"/Users/zhangxueyan/.qclaw/workspace/ai-director/data/teams/{req.team_name}.json"
    os.makedirs(os.path.dirname(team_file), exist_ok=True)
    with open(team_file, "w", encoding="utf-8") as f:
        json.dump(team_config, f, ensure_ascii=False, indent=2)
    
    return {
        "success": True,
        "team": team_config,
        "message": f"团队 '{req.team_name}' 创建成功，包含 {len(req.agents)} 个 Agent"
    }


@router.post("/task/assign")
async def assign_task(req: AgentTaskRequest, background_tasks: BackgroundTasks):
    """给 Agent 分配任务"""
    if req.agent_id not in DIRECTOR_AGENTS:
        raise HTTPException(status_code=404, detail=f"Agent {req.agent_id} 不存在")
    
    agent = DIRECTOR_AGENTS[req.agent_id]
    
    # 实际调用 Agent 执行任务
    from services.agent_executor import executor
    
    result = await executor.execute_task(
        agent_id=req.agent_id,
        task=req.task,
        context=req.context
    )
    
    return {
        "success": result.get("success", False),
        "agent_name": agent["name"],
        "task": req.task,
        "result": result.get("result", ""),
        "error": result.get("error"),
        "model": result.get("model"),
        "latency_ms": result.get("latency_ms", 0),
        "executed_at": result.get("executed_at")
    }


@router.post("/memory/update")
async def update_memory(req: TeamMemoryRequest):
    """更新 Agent 记忆"""
    if req.agent_id not in DIRECTOR_AGENTS:
        raise HTTPException(status_code=404, detail=f"Agent {req.agent_id} 不存在")
    
    agent = DIRECTOR_AGENTS[req.agent_id]
    
    # 保存记忆文件
    memory_dir = f"/Users/zhangxueyan/.qclaw/workspace/ai-director/data/memory/{req.agent_id}"
    os.makedirs(memory_dir, exist_ok=True)
    
    memory_file = f"{memory_dir}/{req.memory_type}.md"
    with open(memory_file, "w", encoding="utf-8") as f:
        f.write(f"# {agent['name']} - {req.memory_type}\n\n")
        f.write(f"更新时间: {datetime.now().isoformat()}\n\n")
        f.write(req.content)
    
    return {
        "success": True,
        "agent_id": req.agent_id,
        "memory_type": req.memory_type,
        "file": memory_file,
        "message": f"{agent['name']} 的 {req.memory_type} 已更新"
    }


@router.get("/memory/{agent_id}")
async def get_memory(agent_id: str):
    """获取 Agent 的所有记忆"""
    if agent_id not in DIRECTOR_AGENTS:
        raise HTTPException(status_code=404, detail=f"Agent {agent_id} 不存在")
    
    memory_dir = f"/Users/zhangxueyan/.qclaw/workspace/ai-director/data/memory/{agent_id}"
    
    memories = {}
    if os.path.exists(memory_dir):
        for file in os.listdir(memory_dir):
            if file.endswith(".md"):
                memory_type = file.replace(".md", "")
                with open(os.path.join(memory_dir, file), "r", encoding="utf-8") as f:
                    memories[memory_type] = f.read()
    
    return {
        "agent_id": agent_id,
        "agent_name": DIRECTOR_AGENTS[agent_id]["name"],
        "memories": memories
    }


@router.post("/schedule/create")
async def create_schedule(req: ScheduleTaskRequest):
    """创建定时任务"""
    if req.agent_id not in DIRECTOR_AGENTS:
        raise HTTPException(status_code=404, detail=f"Agent {req.agent_id} 不存在")
    
    if req.schedule not in SCHEDULE_CONFIG:
        raise HTTPException(status_code=400, detail=f"无效的调度类型: {req.schedule}")
    
    schedule_info = SCHEDULE_CONFIG[req.schedule]
    
    # 创建 cron 任务配置
    cron_config = {
        "agent_id": req.agent_id,
        "agent_name": DIRECTOR_AGENTS[req.agent_id]["name"],
        "schedule": req.schedule,
        "cron_expr": schedule_info["cron"],
        "task_prompt": req.task_prompt,
        "enabled": req.enabled,
        "created_at": datetime.now().isoformat()
    }
    
    # 保存定时任务配置
    schedule_file = f"/Users/zhangxueyan/.qclaw/workspace/ai-director/data/schedules/{req.agent_id}_{req.schedule}.json"
    os.makedirs(os.path.dirname(schedule_file), exist_ok=True)
    with open(schedule_file, "w", encoding="utf-8") as f:
        json.dump(cron_config, f, ensure_ascii=False, indent=2)
    
    return {
        "success": True,
        "schedule": cron_config,
        "message": f"{DIRECTOR_AGENTS[req.agent_id]['name']} 的定时任务已创建: {schedule_info['description']}"
    }


@router.get("/dashboard")
async def get_dashboard():
    """获取团队仪表盘数据"""
    # 统计各状态的 Agent 数量
    total = len(DIRECTOR_AGENTS)
    
    # 按部门分类
    departments = {}
    for agent_id, agent in DIRECTOR_AGENTS.items():
        dept = agent["role"].split("专家")[0] if "专家" in agent["role"] else agent["role"]
        if dept not in departments:
            departments[dept] = []
        departments[dept].append({
            "id": agent_id,
            "name": agent["name"],
            "role": agent["role"]
        })
    
    return {
        "total_agents": total,
        "departments": departments,
        "monthly_cost_estimate": "$50-100",  # 估算成本
        "agents": list(DIRECTOR_AGENTS.keys())
    }


# ==================== 新增：执行和测试 API ====================

@router.post("/task/execute")
async def execute_task(req: AgentTaskRequest):
    """直接执行任务并返回结果"""
    if req.agent_id not in DIRECTOR_AGENTS:
        raise HTTPException(status_code=404, detail=f"Agent {req.agent_id} 不存在")
    
    from services.agent_executor import executor
    
    result = await executor.execute_task(
        agent_id=req.agent_id,
        task=req.task,
        context=req.context
    )
    
    return result


@router.post("/task/test")
async def test_agent(agent_id: str):
    """测试 Agent 是否正常工作"""
    if agent_id not in DIRECTOR_AGENTS:
        raise HTTPException(status_code=404, detail=f"Agent {agent_id} 不存在")
    
    from services.agent_executor import executor
    
    agent = DIRECTOR_AGENTS[agent_id]
    test_task = f"请简单介绍一下你自己，说明你是{agent['name']}，担任{agent['role']}"
    
    result = await executor.execute_task(
        agent_id=agent_id,
        task=test_task
    )
    
    return {
        "success": result.get("success", False),
        "agent_id": agent_id,
        "agent_name": agent["name"],
        "test_result": result.get("result", ""),
        "error": result.get("error"),
        "model": result.get("model"),
        "latency_ms": result.get("latency_ms", 0)
    }


@router.get("/tasks/logs")
async def get_task_logs(date: str = None):
    """获取任务日志"""
    if not date:
        date = datetime.now().strftime('%Y-%m-%d')
    
    log_file = f"/Users/zhangxueyan/.qclaw/workspace/ai-director/data/task_logs/{date}.jsonl"
    
    logs = []
    if os.path.exists(log_file):
        with open(log_file, "r", encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    logs.append(json.loads(line))
    
    return {
        "date": date,
        "total": len(logs),
        "logs": logs[-50:]  # 最近 50 条
    }


@router.get("/tasks/templates")
async def get_task_templates():
    """获取预定义任务模板"""
    from services.agent_executor import TASK_TEMPLATES
    return {
        "templates": [
            {
                "id": tid,
                **template,
                "schedule_info": SCHEDULE_CONFIG.get(template["schedule"], {})
            }
            for tid, template in TASK_TEMPLATES.items()
        ]
    }


@router.post("/tasks/run-template")
async def run_template_task(template_id: str):
    """运行预定义任务模板"""
    from services.agent_executor import executor, TASK_TEMPLATES
    
    if template_id not in TASK_TEMPLATES:
        raise HTTPException(status_code=404, detail=f"模板 {template_id} 不存在")
    
    template = TASK_TEMPLATES[template_id]
    
    result = await executor.execute_task(
        agent_id=template["agent_id"],
        task=template["task"]
    )
    
    return {
        "template_id": template_id,
        "result": result
    }


# ==================== 工作流 API ====================

class CreateWorkflowRequest(BaseModel):
    """创建工作流请求"""
    name: str
    description: str = ""
    tasks: List[Dict[str, Any]]


@router.get("/workflows/templates")
async def get_workflow_templates():
    """获取工作流模板"""
    from services.workflow_engine import WORKFLOW_TEMPLATES
    return {
        "templates": [
            {
                "id": tid,
                **template
            }
            for tid, template in WORKFLOW_TEMPLATES.items()
        ]
    }


@router.post("/workflows/create")
async def create_workflow(req: CreateWorkflowRequest):
    """创建自定义工作流"""
    from services.workflow_engine import workflow_engine
    
    # 验证 agent 是否存在
    for task in req.tasks:
        if task.get("agent_id") not in DIRECTOR_AGENTS:
            raise HTTPException(status_code=400, detail=f"无效的 Agent: {task.get('agent_id')}")
    
    workflow = workflow_engine.create_workflow(
        name=req.name,
        description=req.description,
        tasks=req.tasks
    )
    
    return {
        "success": True,
        "workflow_id": workflow.id,
        "name": workflow.name,
        "tasks_count": len(workflow.tasks),
        "message": f"工作流 '{req.name}' 创建成功"
    }


@router.post("/workflows/create-from-template")
async def create_workflow_from_template(template_id: str):
    """从模板创建工作流"""
    from services.workflow_engine import workflow_engine, WORKFLOW_TEMPLATES
    
    if template_id not in WORKFLOW_TEMPLATES:
        raise HTTPException(status_code=404, detail=f"模板 {template_id} 不存在")
    
    template = WORKFLOW_TEMPLATES[template_id]
    workflow = workflow_engine.create_workflow(
        name=template["name"],
        description=template["description"],
        tasks=template["tasks"]
    )
    
    return {
        "success": True,
        "workflow_id": workflow.id,
        "name": workflow.name,
        "tasks_count": len(workflow.tasks),
        "message": f"工作流 '{template['name']}' 创建成功"
    }


@router.post("/workflows/{workflow_id}/execute")
async def execute_workflow(workflow_id: str):
    """执行工作流"""
    from services.workflow_engine import workflow_engine
    
    result = await workflow_engine.execute_workflow(workflow_id)
    return result


@router.get("/workflows/{workflow_id}")
async def get_workflow(workflow_id: str):
    """获取工作流详情"""
    from services.workflow_engine import workflow_engine
    
    workflow = workflow_engine.get_workflow(workflow_id)
    if not workflow:
        raise HTTPException(status_code=404, detail=f"工作流 {workflow_id} 不存在")
    
    return {
        "id": workflow.id,
        "name": workflow.name,
        "description": workflow.description,
        "status": workflow.status.value,
        "created_at": workflow.created_at,
        "started_at": workflow.started_at,
        "completed_at": workflow.completed_at,
        "tasks": {
            task_id: {
                "id": task.id,
                "agent_id": task.agent_id,
                "task": task.task,
                "depends_on": task.depends_on,
                "status": task.status.value,
                "result": task.result[:500] if task.result else "",
                "error": task.error
            }
            for task_id, task in workflow.tasks.items()
        }
    }


@router.post("/workflows/quick-run")
async def quick_run_workflow(template_id: str):
    """快速运行工作流模板（创建并执行）"""
    from services.workflow_engine import workflow_engine, WORKFLOW_TEMPLATES
    
    if template_id not in WORKFLOW_TEMPLATES:
        raise HTTPException(status_code=404, detail=f"模板 {template_id} 不存在")
    
    template = WORKFLOW_TEMPLATES[template_id]
    
    # 创建工作流
    workflow = workflow_engine.create_workflow(
        name=template["name"],
        description=template["description"],
        tasks=template["tasks"]
    )
    
    # 执行工作流
    result = await workflow_engine.execute_workflow(workflow.id)
    
    return result


# ==================== 新增：Agent 协作 API ====================

@router.post("/collaborate/spawn")
async def spawn_subagent(
    req: dict
):
    """
    派生子 Agent 执行任务（sessions_spawn 风格）
    """
    from services.collaboration import collaboration
    
    result = await collaboration.spawn_subagent(
        agent_id=req.get('agent_id', ''),
        task=req.get('task', ''),
        context=req.get('context', ''),
        timeout_seconds=req.get('timeout_seconds', 300)
    )
    
    return result


@router.post("/collaborate/pipeline")
async def run_pipeline(
    req: dict
):
    """
    运行协作流水线
    """
    from services.collaboration import collaboration
    
    result = await collaboration.run_pipeline(
        pipeline_name=req.get('pipeline', ''),
        agents=req.get('agents', []),
        context=req.get('context', '')
    )
    
    return result


@router.get("/collaborate/shared/{agent_id}")
async def read_shared(agent_id: str, latest: bool = True):
    """
    读取共享文件
    """
    from services.collaboration import collaboration
    
    result = await collaboration.read_shared_file(
        agent_id=agent_id,
        latest=latest
    )
    
    return result


@router.post("/collaborate/shared/{agent_id}")
async def write_shared(
    agent_id: str,
    file_type: str,
    content: str,
    filename: str = None
):
    """
    写入共享文件
    """
    from services.collaboration import collaboration
    
    result = await collaboration.write_shared_file(
        agent_id=agent_id,
        file_type=file_type,
        content=content,
        filename=filename
    )
    
    return result


@router.get("/collaborate/status")
async def get_collaboration_status():
    """
    获取协作状态
    """
    from services.collaboration import collaboration
    
    active_tasks = [
        {
            "id": tid,
            "agent_id": t.agent_id,
            "status": t.status.value,
            "created_at": t.created_at
        }
        for tid, t in collaboration.tasks.items()
        if t.status in ["pending", "running"]
    ]
    
    return {
        "active_tasks": active_tasks,
        "total_tasks": len(collaboration.tasks),
        "shared_dir": collaboration.shared_dir
    }
