"""
AI 导演团队 - Agent 协作编排引擎
支持多 Agent 协作、工作流编排、任务依赖管理
"""
import asyncio
import json
from datetime import datetime
from typing import Dict, Any, List, Optional, Callable
from enum import Enum
from dataclasses import dataclass, field
from services.agent_executor import executor
from routers.agent_team import DIRECTOR_AGENTS


class TaskStatus(Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"


@dataclass
class WorkflowTask:
    """工作流任务"""
    id: str
    agent_id: str
    task: str
    context: str = ""
    depends_on: List[str] = field(default_factory=list)
    status: TaskStatus = TaskStatus.PENDING
    result: str = ""
    error: str = ""
    started_at: str = ""
    completed_at: str = ""
    
    def can_execute(self, completed_tasks: set) -> bool:
        """检查是否可以执行（依赖是否满足）"""
        return all(dep in completed_tasks for dep in self.depends_on)


@dataclass
class Workflow:
    """工作流"""
    id: str
    name: str
    description: str
    tasks: Dict[str, WorkflowTask] = field(default_factory=dict)
    status: TaskStatus = TaskStatus.PENDING
    created_at: str = ""
    started_at: str = ""
    completed_at: str = ""
    results: Dict[str, Any] = field(default_factory=dict)


class WorkflowEngine:
    """工作流编排引擎"""
    
    def __init__(self):
        self.workflows: Dict[str, Workflow] = {}
        self.workflow_dir = "/Users/zhangxueyan/.qclaw/workspace/ai-director/data/workflows"
        import os
        os.makedirs(self.workflow_dir, exist_ok=True)
    
    async def execute_workflow(self, workflow_id: str) -> Dict[str, Any]:
        """
        执行工作流
        
        Args:
            workflow_id: 工作流 ID
        
        Returns:
            执行结果
        """
        if workflow_id not in self.workflows:
            return {"success": False, "error": f"工作流 {workflow_id} 不存在"}
        
        workflow = self.workflows[workflow_id]
        workflow.status = TaskStatus.RUNNING
        workflow.started_at = datetime.now().isoformat()
        
        completed_tasks: set = set()
        failed_tasks: set = set()
        
        # 按依赖关系执行任务
        while len(completed_tasks) + len(failed_tasks) < len(workflow.tasks):
            # 找到可以执行的任务
            executable = [
                task_id for task_id, task in workflow.tasks.items()
                if task.status == TaskStatus.PENDING and task.can_execute(completed_tasks)
            ]
            
            if not executable:
                # 没有可执行的任务，检查是否有死锁
                pending = [t for t in workflow.tasks.values() if t.status == TaskStatus.PENDING]
                if pending:
                    for task in pending:
                        task.status = TaskStatus.FAILED
                        task.error = "依赖无法满足"
                        failed_tasks.add(task.id)
                break
            
            # 并行执行可执行的任务
            results = await asyncio.gather(
                *[self._execute_task(workflow, task_id) for task_id in executable],
                return_exceptions=True
            )
            
            for task_id, result in zip(executable, results):
                if isinstance(result, Exception):
                    workflow.tasks[task_id].status = TaskStatus.FAILED
                    workflow.tasks[task_id].error = str(result)
                    failed_tasks.add(task_id)
                elif result.get("success"):
                    completed_tasks.add(task_id)
                else:
                    failed_tasks.add(task_id)
        
        # 更新工作流状态
        if failed_tasks:
            workflow.status = TaskStatus.FAILED
        else:
            workflow.status = TaskStatus.COMPLETED
        workflow.completed_at = datetime.now().isoformat()
        
        # 保存工作流结果
        self._save_workflow(workflow)
        
        return {
            "success": workflow.status == TaskStatus.COMPLETED,
            "workflow_id": workflow_id,
            "status": workflow.status.value,
            "completed_tasks": list(completed_tasks),
            "failed_tasks": list(failed_tasks),
            "results": {
                task_id: {
                    "agent": task.agent_id,
                    "result": task.result[:500] if task.result else task.error
                }
                for task_id, task in workflow.tasks.items()
            }
        }
    
    async def _execute_task(self, workflow: Workflow, task_id: str) -> Dict:
        """执行单个任务"""
        task = workflow.tasks[task_id]
        task.status = TaskStatus.RUNNING
        task.started_at = datetime.now().isoformat()
        
        # 构建上下文（包含依赖任务的结果）
        context = task.context
        if task.depends_on:
            dep_results = []
            for dep_id in task.depends_on:
                dep_task = workflow.tasks[dep_id]
                if dep_task.result:
                    dep_results.append(f"【{dep_task.agent_id}的结果】\n{dep_task.result[:1000]}")
            if dep_results:
                context = f"{context}\n\n{chr(10).join(dep_results)}" if context else chr(10).join(dep_results)
        
        # 执行任务
        result = await executor.execute_task(
            agent_id=task.agent_id,
            task=task.task,
            context=context
        )
        
        if result.get("success"):
            task.status = TaskStatus.COMPLETED
            task.result = result.get("result", "")
        else:
            task.status = TaskStatus.FAILED
            task.error = result.get("error", "执行失败")
        
        task.completed_at = datetime.now().isoformat()
        workflow.results[task_id] = result
        
        return result
    
    def create_workflow(
        self,
        name: str,
        description: str,
        tasks: List[Dict]
    ) -> Workflow:
        """
        创建工作流
        
        Args:
            name: 工作流名称
            description: 描述
            tasks: 任务列表 [{id, agent_id, task, context, depends_on}]
        
        Returns:
            工作流对象
        """
        workflow_id = f"wf_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        workflow = Workflow(
            id=workflow_id,
            name=name,
            description=description,
            created_at=datetime.now().isoformat()
        )
        
        for task_def in tasks:
            task = WorkflowTask(
                id=task_def["id"],
                agent_id=task_def["agent_id"],
                task=task_def["task"],
                context=task_def.get("context", ""),
                depends_on=task_def.get("depends_on", [])
            )
            workflow.tasks[task.id] = task
        
        self.workflows[workflow_id] = workflow
        self._save_workflow(workflow)
        
        return workflow
    
    def _save_workflow(self, workflow: Workflow):
        """保存工作流"""
        import os
        file_path = os.path.join(self.workflow_dir, f"{workflow.id}.json")
        
        data = {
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
                    "context": task.context,
                    "depends_on": task.depends_on,
                    "status": task.status.value,
                    "result": task.result[:2000] if task.result else "",
                    "error": task.error,
                    "started_at": task.started_at,
                    "completed_at": task.completed_at
                }
                for task_id, task in workflow.tasks.items()
            },
            "results": workflow.results
        }
        
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    
    def get_workflow(self, workflow_id: str) -> Optional[Workflow]:
        """获取工作流"""
        return self.workflows.get(workflow_id)


# ==================== 预定义工作流模板 ====================

WORKFLOW_TEMPLATES = {
    "content_creation": {
        "name": "内容创作流水线",
        "description": "从选题到发布的完整内容创作流程",
        "tasks": [
            {
                "id": "research",
                "agent_id": "atlas",
                "task": "研究当前热门的短剧/漫剧内容，分析爆款因素，输出3个创作方向",
                "depends_on": []
            },
            {
                "id": "trend_check",
                "agent_id": "trendy",
                "task": "检查这些创作方向是否符合当前热点，给出建议",
                "depends_on": ["research"]
            },
            {
                "id": "script",
                "agent_id": "scribe",
                "task": "根据研究和热点分析，选择最佳方向，写一个3分钟短剧剧本大纲",
                "depends_on": ["research", "trend_check"]
            },
            {
                "id": "storyboard",
                "agent_id": "storyboard",
                "task": "根据剧本大纲，设计分镜脚本",
                "depends_on": ["script"]
            },
            {
                "id": "visual",
                "agent_id": "designer",
                "task": "生成分镜图的视觉描述和封面设计建议",
                "depends_on": ["storyboard"]
            }
        ]
    },
    
    "video_production": {
        "name": "视频制作流水线",
        "description": "从剧本到成片的视频制作流程",
        "tasks": [
            {
                "id": "script",
                "agent_id": "scribe",
                "task": "生成完整的视频剧本",
                "depends_on": []
            },
            {
                "id": "storyboard",
                "agent_id": "storyboard",
                "task": "设计分镜脚本",
                "depends_on": ["script"]
            },
            {
                "id": "character",
                "agent_id": "character",
                "task": "设计角色形象和一致性规范",
                "depends_on": ["script"]
            },
            {
                "id": "visual",
                "agent_id": "designer",
                "task": "生成关键帧视觉设计",
                "depends_on": ["storyboard", "character"]
            },
            {
                "id": "voice_guide",
                "agent_id": "voice",
                "task": "提供配音指导建议",
                "depends_on": ["script"]
            },
            {
                "id": "sound_design",
                "agent_id": "sound",
                "task": "设计音效和背景音乐方案",
                "depends_on": ["storyboard"]
            }
        ]
    },
    
    "daily_briefing": {
        "name": "每日简报",
        "description": "每天早上自动收集信息并生成报告",
        "tasks": [
            {
                "id": "trend",
                "agent_id": "trendy",
                "task": "收集昨天的热点话题",
                "depends_on": []
            },
            {
                "id": "analysis",
                "agent_id": "analyst",
                "task": "分析昨天的数据表现",
                "depends_on": []
            },
            {
                "id": "seo",
                "agent_id": "seo",
                "task": "检查SEO状态并提供优化建议",
                "depends_on": []
            },
            {
                "id": "summary",
                "agent_id": "scribe",
                "task": "汇总所有信息，生成每日简报",
                "depends_on": ["trend", "analysis", "seo"]
            }
        ]
    },
    
    "code_review_flow": {
        "name": "代码审查流程",
        "description": "自动审查代码库并提供改进建议",
        "tasks": [
            {
                "id": "health_check",
                "agent_id": "sentinel",
                "task": "检查项目代码库健康状况",
                "depends_on": []
            },
            {
                "id": "security",
                "agent_id": "sentinel",
                "task": "检查安全风险",
                "depends_on": []
            },
            {
                "id": "improvements",
                "agent_id": "clawd",
                "task": "根据审查结果，提出改进方案",
                "depends_on": ["health_check", "security"]
            }
        ]
    },
    
    # ===== 更复杂的工作流 =====
    
    "full_drama_production": {
        "name": "完整短剧制作",
        "description": "从选题到成片的完整短剧制作流程，包含8个协作任务",
        "tasks": [
            {
                "id": "research",
                "agent_id": "scribe",
                "task": "研究当前热门短剧类型，分析3个爆款案例，输出选题建议",
                "depends_on": []
            },
            {
                "id": "script_outline",
                "agent_id": "scribe",
                "task": "根据研究，写一个3分钟短剧的详细大纲，包含人物设定、核心冲突、反转设计",
                "depends_on": ["research"]
            },
            {
                "id": "full_script",
                "agent_id": "scribe",
                "task": "根据大纲，写完整剧本（包含对话、动作描述、场景说明）",
                "depends_on": ["script_outline"]
            },
            {
                "id": "storyboard",
                "agent_id": "scribe",
                "task": "根据剧本，设计详细分镜脚本（每个镜头的景别、运镜、时长、内容）",
                "depends_on": ["full_script"]
            },
            {
                "id": "character_design",
                "agent_id": "scribe",
                "task": "设计角色形象描述（外貌、服装、性格特点、视觉风格）",
                "depends_on": ["script_outline"]
            },
            {
                "id": "visual_guide",
                "agent_id": "scribe",
                "task": "根据分镜和角色设计，生成视觉制作指南（色彩风格、光影设计、参考图建议）",
                "depends_on": ["storyboard", "character_design"]
            },
            {
                "id": "voice_guide",
                "agent_id": "scribe",
                "task": "为每个角色设计配音建议（音色、语速、情感表达）",
                "depends_on": ["full_script", "character_design"]
            },
            {
                "id": "production_summary",
                "agent_id": "scribe",
                "task": "汇总所有资料，生成完整制作手册（可直接交付给制作团队）",
                "depends_on": ["visual_guide", "voice_guide"]
            }
        ]
    },
    
    "content_marketing_campaign": {
        "name": "内容营销活动",
        "description": "策划并执行一个完整的内容营销活动",
        "tasks": [
            {
                "id": "market_research",
                "agent_id": "scribe",
                "task": "分析目标受众、竞品内容、市场机会，输出调研报告",
                "depends_on": []
            },
            {
                "id": "content_strategy",
                "agent_id": "scribe",
                "task": "制定内容策略（主题、形式、发布节奏、平台选择）",
                "depends_on": ["market_research"]
            },
            {
                "id": "content_plan",
                "agent_id": "scribe",
                "task": "制定7天内容计划（每天的主题、标题、核心观点）",
                "depends_on": ["content_strategy"]
            },
            {
                "id": "day1_content",
                "agent_id": "scribe",
                "task": "生成第1天的完整内容（标题、正文、配图建议）",
                "depends_on": ["content_plan"]
            },
            {
                "id": "day2_content",
                "agent_id": "scribe",
                "task": "生成第2天的完整内容",
                "depends_on": ["content_plan", "day1_content"]
            },
            {
                "id": "day3_content",
                "agent_id": "scribe",
                "task": "生成第3天的完整内容",
                "depends_on": ["content_plan", "day2_content"]
            },
            {
                "id": "seo_optimize",
                "agent_id": "scribe",
                "task": "优化所有内容的关键词、标题、描述",
                "depends_on": ["day1_content", "day2_content", "day3_content"]
            },
            {
                "id": "publish_schedule",
                "agent_id": "scribe",
                "task": "制定发布时间表和推广策略",
                "depends_on": ["seo_optimize"]
            }
        ]
    },
    
    "ai_product_launch": {
        "name": "AI产品发布",
        "description": "规划并准备一个AI产品的完整发布流程",
        "tasks": [
            {
                "id": "competitive_analysis",
                "agent_id": "scribe",
                "task": "分析竞品AI产品的功能、定价、用户评价",
                "depends_on": []
            },
            {
                "id": "positioning",
                "agent_id": "scribe",
                "task": "确定产品定位、核心卖点、目标用户",
                "depends_on": ["competitive_analysis"]
            },
            {
                "id": "messaging",
                "agent_id": "scribe",
                "task": "撰写产品核心信息（一句话介绍、价值主张、差异化）",
                "depends_on": ["positioning"]
            },
            {
                "id": "landing_page_copy",
                "agent_id": "scribe",
                "task": "撰写产品落地页文案（标题、功能介绍、用户见证、CTA）",
                "depends_on": ["messaging"]
            },
            {
                "id": "press_release",
                "agent_id": "scribe",
                "task": "撰写产品发布新闻稿",
                "depends_on": ["messaging"]
            },
            {
                "id": "social_content",
                "agent_id": "scribe",
                "task": "生成社交媒体发布内容（3条微博、3条小红书、3条公众号）",
                "depends_on": ["messaging"]
            },
            {
                "id": "faq",
                "agent_id": "scribe",
                "task": "生成产品FAQ（10个常见问题及回答）",
                "depends_on": ["landing_page_copy"]
            },
            {
                "id": "launch_checklist",
                "agent_id": "scribe",
                "task": "汇总所有资料，生成发布清单和时间表",
                "depends_on": ["press_release", "social_content", "faq"]
            }
        ]
    },
    
    "story_world_building": {
        "name": "故事世界观构建",
        "description": "构建一个完整的故事世界，适合系列短剧/小说创作",
        "tasks": [
            {
                "id": "world_concept",
                "agent_id": "scribe",
                "task": "设计故事世界的核心概念（背景设定、核心规则、主要势力）",
                "depends_on": []
            },
            {
                "id": "geography",
                "agent_id": "scribe",
                "task": "设计世界的地理环境（地图、地点、特色场景）",
                "depends_on": ["world_concept"]
            },
            {
                "id": "history",
                "agent_id": "scribe",
                "task": "设计世界的历史背景（重要事件、时代划分、传说故事）",
                "depends_on": ["world_concept"]
            },
            {
                "id": "factions",
                "agent_id": "scribe",
                "task": "设计主要势力/组织（理念、目标、代表人物、冲突关系）",
                "depends_on": ["world_concept"]
            },
            {
                "id": "main_characters",
                "agent_id": "scribe",
                "task": "设计主要角色（背景、性格、动机、成长弧线）",
                "depends_on": ["factions"]
            },
            {
                "id": "supporting_characters",
                "agent_id": "scribe",
                "task": "设计配角体系（类型、功能、关系网）",
                "depends_on": ["main_characters"]
            },
            {
                "id": "magic_system",
                "agent_id": "scribe",
                "task": "设计能力/魔法体系（规则、限制、代价、进阶）",
                "depends_on": ["world_concept"]
            },
            {
                "id": "story_bible",
                "agent_id": "scribe",
                "task": "汇总所有资料，生成完整的故事设定集（可作为创作参考）",
                "depends_on": ["geography", "history", "main_characters", "magic_system"]
            }
        ]
    }
}


# 全局实例
workflow_engine = WorkflowEngine()
