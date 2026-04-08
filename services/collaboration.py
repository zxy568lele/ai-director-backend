"""
AI Director - Agent 协作层
实现 sessions_spawn 风格的任务派生 + 共享文件协调
"""
import asyncio
import json
import os
import time
from datetime import datetime
from typing import Dict, Any, List, Optional
from enum import Enum
from dataclasses import dataclass, field
from services.llm_client import get_llm_client, LLMError
from routers.agent_team import DIRECTOR_AGENTS


class TaskStatus(Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


@dataclass
class SubAgentTask:
    """子 Agent 任务"""
    id: str
    agent_id: str
    task: str
    context: str = ""
    status: TaskStatus = TaskStatus.PENDING
    result: str = ""
    error: str = ""
    created_at: str = ""
    started_at: str = ""
    completed_at: str = ""
    latency_ms: int = 0


class CollaborationEngine:
    """
    Agent 协作引擎
    核心：sessions_spawn 风格任务派生 + 共享文件异步协调
    """
    
    def __init__(self):
        self.llm = get_llm_client()
        self.shared_dir = "/Users/zhangxueyan/.qclaw/workspace/ai-director/data/shared"
        self.tasks: Dict[str, SubAgentTask] = {}
        os.makedirs(self.shared_dir, exist_ok=True)
    
    # ==================== 方案2: sessions_spawn 风格任务派生 ====================
    
    async def spawn_subagent(
        self,
        agent_id: str,
        task: str,
        context: str = "",
        timeout_seconds: int = 300
    ) -> Dict[str, Any]:
        """
        派生子 Agent 执行任务（sessions_spawn 风格）
        
        Args:
            agent_id: 要派生的 Agent ID
            task: 任务描述
            context: 上下文
            timeout_seconds: 超时保护
        
        Returns:
            执行结果
        """
        task_id = f"sub_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{agent_id}"
        sub_task = SubAgentTask(
            id=task_id,
            agent_id=agent_id,
            task=task,
            context=context,
            created_at=datetime.now().isoformat()
        )
        self.tasks[task_id] = sub_task
        
        try:
            result = await asyncio.wait_for(
                self._execute_subagent(sub_task),
                timeout=timeout_seconds
            )
            return result
        except asyncio.TimeoutError:
            sub_task.status = TaskStatus.FAILED
            sub_task.error = f"超时 ({timeout_seconds}s)"
            return {
                "success": False,
                "task_id": task_id,
                "error": f"任务超时 ({timeout_seconds}s)"
            }
        except Exception as e:
            sub_task.status = TaskStatus.FAILED
            sub_task.error = str(e)
            return {
                "success": False,
                "task_id": task_id,
                "error": str(e)
            }
    
    async def _execute_subagent(self, task: SubAgentTask) -> Dict[str, Any]:
        """执行子 Agent 任务"""
        task.status = TaskStatus.RUNNING
        task.started_at = datetime.now().isoformat()
        
        if task.agent_id not in DIRECTOR_AGENTS:
            return {
                "success": False,
                "task_id": task.id,
                "error": f"Agent {task.agent_id} 不存在"
            }
        
        agent = DIRECTOR_AGENTS[task.agent_id]
        system_prompt = self._build_system_prompt(agent)
        user_prompt = self._build_user_prompt(task)
        
        start = time.time()
        
        try:
            result = await self.llm.call(
                model_id=agent["model"],
                system_prompt=system_prompt,
                user_prompt=user_prompt,
                temperature=0.7,
                max_tokens=4000
            )
            
            task.result = result.get("content", "")
            task.status = TaskStatus.COMPLETED
            task.completed_at = datetime.now().isoformat()
            task.latency_ms = int((time.time() - start) * 1000)
            
            return {
                "success": True,
                "task_id": task.id,
                "agent_id": task.agent_id,
                "agent_name": agent["name"],
                "result": task.result,
                "latency_ms": task.latency_ms
            }
        except Exception as e:
            task.status = TaskStatus.FAILED
            task.error = str(e)
            return {
                "success": False,
                "task_id": task.id,
                "error": str(e)
            }
    
    def _build_system_prompt(self, agent: Dict) -> str:
        """构建系统提示（子 Agent 版本，少注入文件，省 Token）"""
        return f"""你是 AI 导演团队的 {agent['name']}，担任{agent['role']}。

## 你的职责
{agent['description']}

## 你的技能
{', '.join(agent['skills'])}

## 工作原则
1. 更直白一点 - 用简洁清晰的语言表达
2. 实用优先 - 输出可直接使用的成果
3. 保持角色 - 始终以{agent['role']}的身份思考和回应
"""
    
    def _build_user_prompt(self, task: SubAgentTask) -> str:
        prompt = task.task
        if task.context:
            prompt += f"\n\n上下文信息:\n{task.context}"
        prompt += "\n\n请更直白一点，直接给出可用的结果。"
        return prompt
    
    # ==================== 方案4: 共享文件异步协作 ====================
    
    async def write_shared_file(
        self,
        agent_id: str,
        file_type: str,
        content: str,
        filename: str = None
    ) -> Dict[str, Any]:
        """
        写入共享文件（带锁机制）
        """
        agent_dir = os.path.join(self.shared_dir, agent_id)
        os.makedirs(agent_dir, exist_ok=True)
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        if filename is None:
            filename = f"{file_type}-{timestamp}.md"
        
        file_path = os.path.join(agent_dir, filename)
        lock_path = f"{file_path}.lock"
        
        # 写锁文件
        with open(lock_path, "w") as f:
            f.write(datetime.now().isoformat())
        
        try:
            with open(file_path, "w", encoding="utf-8") as f:
                f.write(content)
            
            # 删除锁文件
            if os.path.exists(lock_path):
                os.remove(lock_path)
            
            return {
                "success": True,
                "file": file_path,
                "filename": filename
            }
        except Exception as e:
            if os.path.exists(lock_path):
                os.remove(lock_path)
            return {"success": False, "error": str(e)}
    
    async def read_shared_file(
        self,
        agent_id: str,
        file_type: str = None,
        latest: bool = True
    ) -> Dict[str, Any]:
        """
        读取共享文件
        """
        agent_dir = os.path.join(self.shared_dir, agent_id)
        
        if not os.path.exists(agent_dir):
            return {"success": False, "error": "目录不存在"}
        
        files = []
        for f in os.listdir(agent_dir):
            if not f.endswith(".lock"):
                fpath = os.path.join(agent_dir, f)
                mtime = os.path.getmtime(fpath)
                age_hours = (time.time() - mtime) / 3600
                files.append({
                    "name": f,
                    "path": fpath,
                    "mtime": mtime,
                    "age_hours": age_hours,
                    "stale": age_hours > 6
                })
        
        if not files:
            return {"success": False, "error": "没有文件"}
        
        if latest:
            latest_file = max(files, key=lambda x: x["mtime"])
            with open(latest_file["path"], "r", encoding="utf-8") as f:
                content = f.read()
            return {
                "success": True,
                "content": content,
                "file": latest_file["name"],
                "age_hours": latest_file["age_hours"],
                "stale": latest_file["stale"]
            }
        
        return {"success": True, "files": files}
    
    # ==================== 工作流：方案2+4 组合 ====================
    
    async def run_pipeline(
        self,
        pipeline_name: str,
        agents: List[str],
        context: str = ""
    ) -> Dict[str, Any]:
        """
        运行协作流水线（sessions_spawn + 共享文件）
        """
        results = {}
        
        for i, agent_id in enumerate(agents):
            # 从共享文件读取前置结果
            prev_context = context
            if i > 0:
                prev_agent = agents[i - 1]
                read_result = await self.read_shared_file(prev_agent, latest=True)
                if read_result.get("success"):
                    prev_context = f"【{prev_agent} 的输出】\n{read_result['content']}\n\n{context}"
            
            # 派生子 Agent 执行
            result = await self.spawn_subagent(
                agent_id=agent_id,
                task=self._get_pipeline_task(pipeline_name, agent_id, i),
                context=prev_context,
                timeout_seconds=300
            )
            
            results[agent_id] = result
            
            # 写入共享文件供下游使用
            if result.get("success"):
                await self.write_shared_file(
                    agent_id=agent_id,
                    file_type="output",
                    content=result.get("result", "")
                )
            
            # 如果失败就停止
            if not result.get("success"):
                break
        
        return {
            "success": all(r.get("success", False) for r in results.values()),
            "pipeline": pipeline_name,
            "results": results,
            "total_agents": len(agents),
            "completed": sum(1 for r in results.values() if r.get("success"))
        }
    
    def _get_pipeline_task(self, pipeline: str, agent_id: str, step: int) -> str:
        """获取流水线任务"""
        tasks = {
            "content_creation": {
                "atlas": "研究当前热门短剧/漫剧内容，分析爆款因素，输出3个创作方向",
                "trendy": "检查这些创作方向是否符合当前热点，给出建议",
                "scribe": "根据研究和热点分析，选择最佳方向，写一个3分钟短剧剧本大纲"
            },
            "daily_briefing": {
                "trendy": "收集昨天的热点话题",
                "analyst": "分析昨天的数据表现",
                "seo": "检查SEO状态并提供优化建议",
                "scribe": "汇总所有信息，生成每日简报"
            }
        }
        
        pipeline_tasks = tasks.get(pipeline, {})
        return pipeline_tasks.get(agent_id, f"执行 {agent_id} 的任务")


# 全局实例
collaboration = CollaborationEngine()
