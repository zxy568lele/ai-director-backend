"""
AI 导演团队 - Agent 执行引擎
支持实际的 LLM 调用和定时任务执行
"""
import asyncio
import json
import os
from datetime import datetime
from typing import Dict, Any, Optional, List
from services.llm_client import get_llm_client, LLMError
from routers.agent_team import DIRECTOR_AGENTS, SCHEDULE_CONFIG


class AgentExecutor:
    """Agent 执行引擎"""
    
    def __init__(self):
        self.llm = get_llm_client()
        self.memory_dir = "/Users/zhangxueyan/.qclaw/workspace/ai-director/data/memory"
        self.task_log_dir = "/Users/zhangxueyan/.qclaw/workspace/ai-director/data/task_logs"
        os.makedirs(self.memory_dir, exist_ok=True)
        os.makedirs(self.task_log_dir, exist_ok=True)
    
    async def execute_task(
        self,
        agent_id: str,
        task: str,
        context: str = "",
        extra_context: Optional[Dict] = None
    ) -> Dict[str, Any]:
        """
        执行 Agent 任务
        
        Args:
            agent_id: Agent ID
            task: 任务描述
            context: 额外上下文
            extra_context: 额外参数
        
        Returns:
            执行结果
        """
        if agent_id not in DIRECTOR_AGENTS:
            return {"success": False, "error": f"Agent {agent_id} 不存在"}
        
        agent = DIRECTOR_AGENTS[agent_id]
        model_id = agent["model"]
        
        # 加载 Agent 记忆
        memory = self._load_memory(agent_id)
        
        # 构建系统提示
        system_prompt = self._build_system_prompt(agent, memory)
        
        # 构建用户提示
        user_prompt = self._build_user_prompt(agent, task, context, extra_context)
        
        start_time = datetime.now()
        
        try:
            # 调用 LLM
            result = await self.llm.call(
                model_id=model_id,
                system_prompt=system_prompt,
                user_prompt=user_prompt,
                temperature=0.7,
                max_tokens=4000
            )
            
            # 记录任务日志
            self._log_task(agent_id, task, result.get("content", ""), "success")
            
            # 更新记忆（如果有新知识）
            self._update_memory(agent_id, task, result.get("content", ""))
            
            return {
                "success": True,
                "agent_id": agent_id,
                "agent_name": agent["name"],
                "task": task,
                "result": result.get("content", ""),
                "model": model_id,
                "latency_ms": result.get("latency_ms", 0),
                "usage": result.get("usage", {}),
                "executed_at": start_time.isoformat()
            }
            
        except LLMError as e:
            error_msg = f"LLM 调用失败: {str(e)}"
            self._log_task(agent_id, task, error_msg, "error")
            return {
                "success": False,
                "agent_id": agent_id,
                "agent_name": agent["name"],
                "task": task,
                "error": error_msg,
                "executed_at": start_time.isoformat()
            }
        except Exception as e:
            error_msg = f"执行失败: {str(e)}"
            self._log_task(agent_id, task, error_msg, "error")
            return {
                "success": False,
                "agent_id": agent_id,
                "error": error_msg
            }
    
    def _build_system_prompt(self, agent: Dict, memory: Dict) -> str:
        """构建系统提示"""
        role = agent["role"]
        description = agent["description"]
        skills = ", ".join(agent["skills"])
        
        prompt = f"""你是 AI 导演团队的 {agent['name']}，担任{role}。

## 你的职责
{description}

## 你的技能
{skills}

## 工作原则
1. 更直白一点 - 用简洁清晰的语言表达
2. 实用优先 - 输出可直接使用的成果
3. 保持角色 - 始终以{role}的身份思考和回应
4. 记住上下文 - 利用已有知识做出更好的决策

## 响应格式
直接输出结果，不需要过多解释。如果需要分点说明，用简洁的 bullet points。
"""
        
        # 添加记忆上下文
        if memory.get("profile"):
            prompt += f"\n## 关于用户\n{memory['profile']}\n"
        
        if memory.get("rules"):
            prompt += f"\n## 工作规则\n{memory['rules']}\n"
        
        return prompt
    
    def _build_user_prompt(
        self,
        agent: Dict,
        task: str,
        context: str,
        extra_context: Optional[Dict]
    ) -> str:
        """构建用户提示"""
        prompt = task
        
        if context:
            prompt += f"\n\n背景信息:\n{context}"
        
        if extra_context:
            prompt += f"\n\n额外参数:\n{json.dumps(extra_context, ensure_ascii=False, indent=2)}"
        
        # 添加"更直白一点"的魔法词
        prompt += "\n\n请更直白一点，直接给出可用的结果。"
        
        return prompt
    
    def _load_memory(self, agent_id: str) -> Dict:
        """加载 Agent 记忆"""
        memory = {}
        memory_path = os.path.join(self.memory_dir, agent_id)
        
        if os.path.exists(memory_path):
            for file in os.listdir(memory_path):
                if file.endswith(".md"):
                    key = file.replace(".md", "")
                    with open(os.path.join(memory_path, file), "r", encoding="utf-8") as f:
                        memory[key] = f.read()
        
        return memory
    
    def _update_memory(self, agent_id: str, task: str, result: str):
        """更新 Agent 记忆（保存最近任务）"""
        memory_path = os.path.join(self.memory_dir, agent_id)
        os.makedirs(memory_path, exist_ok=True)
        
        # 追加到任务历史
        history_file = os.path.join(memory_path, "task_history.md")
        with open(history_file, "a", encoding="utf-8") as f:
            f.write(f"\n## {datetime.now().isoformat()}\n")
            f.write(f"**任务**: {task}\n\n")
            f.write(f"**结果**: {result[:500]}...\n" if len(result) > 500 else f"**结果**: {result}\n")
    
    def _log_task(self, agent_id: str, task: str, result: str, status: str):
        """记录任务日志"""
        log_file = os.path.join(self.task_log_dir, f"{datetime.now().strftime('%Y-%m-%d')}.jsonl")
        
        log_entry = {
            "timestamp": datetime.now().isoformat(),
            "agent_id": agent_id,
            "agent_name": DIRECTOR_AGENTS[agent_id]["name"],
            "task": task,
            "result": result[:1000] if len(result) > 1000 else result,
            "status": status
        }
        
        with open(log_file, "a", encoding="utf-8") as f:
            f.write(json.dumps(log_entry, ensure_ascii=False) + "\n")


class ScheduleRunner:
    """定时任务执行器"""
    
    def __init__(self):
        self.executor = AgentExecutor()
        self.schedule_dir = "/Users/zhangxueyan/.qclaw/workspace/ai-director/data/schedules"
        self.running = False
    
    async def run_scheduled_task(self, agent_id: str, task_prompt: str) -> Dict:
        """执行定时任务"""
        print(f"[{datetime.now().isoformat()}] 执行定时任务: {agent_id} - {task_prompt[:50]}...")
        
        result = await self.executor.execute_task(
            agent_id=agent_id,
            task=task_prompt
        )
        
        return result
    
    def get_tasks_for_schedule(self, schedule: str) -> List[Dict]:
        """获取指定调度的所有任务"""
        tasks = []
        
        if not os.path.exists(self.schedule_dir):
            return tasks
        
        for file in os.listdir(self.schedule_dir):
            if file.endswith(".json"):
                with open(os.path.join(self.schedule_dir, file), "r", encoding="utf-8") as f:
                    task_config = json.load(f)
                    if task_config.get("schedule") == schedule and task_config.get("enabled", True):
                        tasks.append(task_config)
        
        return tasks


# 全局实例
executor = AgentExecutor()
scheduler = ScheduleRunner()


# ==================== 预定义任务模板 ====================

TASK_TEMPLATES = {
    "atlas_research": {
        "agent_id": "atlas",
        "task": "研究当前热门的短剧/漫剧内容，分析其爆款因素，输出3-5个可借鉴的创作方向",
        "schedule": "every_hour"
    },
    "trendy_hotspot": {
        "agent_id": "trendy",
        "task": "扫描抖音、小红书、B站的热门话题，找出与短剧/漫剧相关的热点，生成热点报告",
        "schedule": "every_2_hours"
    },
    "scribe_content": {
        "agent_id": "scribe",
        "task": "根据 Atlas 的研究报告和 Trendy 的热点报告，生成3个内容创作方向和对应的标题草案",
        "schedule": "every_3_hours"
    },
    "sentinel_health": {
        "agent_id": "sentinel",
        "task": "检查项目代码库，查找潜在问题和改进空间，生成健康报告",
        "schedule": "every_2_hours"
    },
    "analyst_daily": {
        "agent_id": "analyst",
        "task": "分析昨天的数据表现，包括内容互动、用户反馈，生成每日数据报告",
        "schedule": "daily_8am"
    },
    "seo_optimize": {
        "agent_id": "seo",
        "task": "检查内容的 SEO 表现，提供优化建议",
        "schedule": "daily_9am"
    },
    "clawd_develop": {
        "agent_id": "clawd",
        "task": "审查整个项目代码库，找出最有价值的改进点并实现它，提交 Pull Request",
        "schedule": "daily_11pm"
    }
}
