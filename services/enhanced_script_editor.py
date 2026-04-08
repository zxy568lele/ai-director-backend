"""
增强的剧本编辑服务
支持 AI 续写、改写、选段改写、版本管理
"""
import json
from typing import Optional, Dict, Any, List
from config.store import get_global_config
from config.prompts import get_prompt_template
from datetime import datetime


class EnhancedScriptEditorService:
    """增强的剧本编辑服务"""
    
    def __init__(self):
        self.config = get_global_config()
        self.version_history = {}  # 版本历史
    
    async def continue_writing(
        self,
        script_content: str,
        context_lines: int = 5,
        model_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        AI 续写 - 根据上文自动续写
        
        Args:
            script_content: 当前剧本内容
            context_lines: 用于上下文的行数
            model_id: 使用的模型
        
        Returns:
            续写的内容
        """
        model_id = model_id or self.config.get('chat_model', 'deepseek-chat')
        
        # 获取上文作为上下文
        lines = script_content.split('\n')
        context = '\n'.join(lines[-context_lines:]) if len(lines) > context_lines else script_content
        
        system_prompt = """你是一位专业的编剧。你的任务是根据已有的剧本内容，自然地继续写下去。

要求：
1. 保持原有的风格和节奏
2. 符合故事逻辑
3. 增加戏剧张力
4. 字数适中（200-500字）"""
        
        user_prompt = f"""请根据以下剧本内容继续写下去：

{context}

请继续写下去："""
        
        response = await self._call_llm(
            model_id=model_id,
            system_prompt=system_prompt,
            user_prompt=user_prompt
        )
        
        continuation = response.get('content', '')
        
        return {
            'success': True,
            'model_id': model_id,
            'continuation': continuation,
            'original_length': len(script_content),
            'new_length': len(script_content) + len(continuation),
        }
    
    async def rewrite_script(
        self,
        script_content: str,
        rewrite_style: str = "enhance",
        model_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        AI 改写 - 全文改写
        
        Args:
            script_content: 原始剧本
            rewrite_style: 改写风格 (enhance/simplify/dramatic/humorous)
            model_id: 使用的模型
        
        Returns:
            改写后的剧本
        """
        model_id = model_id or self.config.get('chat_model', 'deepseek-chat')
        
        rewrite_instructions = {
            'enhance': '改进这个剧本，使其更精彩、更有吸引力。增加细节、对话和戏剧张力。',
            'simplify': '简化这个剧本，使其更简洁、更易理解。删除冗余内容。',
            'dramatic': '增加戏剧性，使这个剧本更紧张、更有冲突。',
            'humorous': '增加幽默元素，使这个剧本更有趣、更轻松。',
        }
        
        instruction = rewrite_instructions.get(rewrite_style, rewrite_instructions['enhance'])
        
        system_prompt = f"""你是一位专业的编剧和编辑。你的任务是改写用户提供的剧本。

{instruction}

要求：
1. 保留原有的核心故事和角色
2. 改进表达和结构
3. 增强可读性和吸引力
4. 保持一致的风格"""
        
        user_prompt = f"""请按照以下要求改写这个剧本：

{script_content}"""
        
        response = await self._call_llm(
            model_id=model_id,
            system_prompt=system_prompt,
            user_prompt=user_prompt
        )
        
        rewritten = response.get('content', '')
        
        return {
            'success': True,
            'model_id': model_id,
            'rewrite_style': rewrite_style,
            'original_content': script_content,
            'rewritten_content': rewritten,
        }
    
    async def rewrite_selection(
        self,
        full_script: str,
        selection_start: int,
        selection_end: int,
        rewrite_instruction: str,
        model_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        选段改写 - 改写指定段落
        
        Args:
            full_script: 完整剧本
            selection_start: 选段开始位置
            selection_end: 选段结束位置
            rewrite_instruction: 改写指令
            model_id: 使用的模型
        
        Returns:
            改写后的段落和完整剧本
        """
        model_id = model_id or self.config.get('chat_model', 'deepseek-chat')
        
        # 提取选段
        selected_text = full_script[selection_start:selection_end]
        
        # 获取上下文
        context_start = max(0, selection_start - 200)
        context_end = min(len(full_script), selection_end + 200)
        context = full_script[context_start:context_end]
        
        system_prompt = """你是一位专业的编剧。你的任务是根据用户的指令改写指定的段落。

要求：
1. 保持与上下文的连贯性
2. 遵循用户的改写指令
3. 保持原有的风格
4. 确保改写后的内容自然流畅"""
        
        user_prompt = f"""请根据以下指令改写这段文本：

指令：{rewrite_instruction}

上下文：
{context}

要改写的段落：
{selected_text}

请改写这段文本，使其符合指令要求。"""
        
        response = await self._call_llm(
            model_id=model_id,
            system_prompt=system_prompt,
            user_prompt=user_prompt
        )
        
        rewritten_selection = response.get('content', '')
        
        # 构建改写后的完整剧本
        new_script = full_script[:selection_start] + rewritten_selection + full_script[selection_end:]
        
        return {
            'success': True,
            'model_id': model_id,
            'original_selection': selected_text,
            'rewritten_selection': rewritten_selection,
            'new_script': new_script,
            'selection_range': {
                'start': selection_start,
                'end': selection_end,
            }
        }
    
    async def save_version(
        self,
        episode_id: str,
        script_content: str,
        version_name: str,
        description: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        保存版本
        
        Args:
            episode_id: 集ID
            script_content: 脚本内容
            version_name: 版本名称
            description: 版本描述
        
        Returns:
            保存的版本信息
        """
        if episode_id not in self.version_history:
            self.version_history[episode_id] = []
        
        version = {
            'id': f"v_{len(self.version_history[episode_id]) + 1}",
            'name': version_name,
            'description': description,
            'content': script_content,
            'created_at': datetime.now().isoformat(),
            'content_length': len(script_content),
        }
        
        self.version_history[episode_id].append(version)
        
        return {
            'success': True,
            'version': version,
        }
    
    async def get_versions(self, episode_id: str) -> Dict[str, Any]:
        """获取版本历史"""
        versions = self.version_history.get(episode_id, [])
        
        return {
            'success': True,
            'episode_id': episode_id,
            'total_versions': len(versions),
            'versions': versions,
        }
    
    async def restore_version(
        self,
        episode_id: str,
        version_id: str,
    ) -> Dict[str, Any]:
        """恢复到指定版本"""
        versions = self.version_history.get(episode_id, [])
        
        for version in versions:
            if version['id'] == version_id:
                return {
                    'success': True,
                    'version': version,
                    'content': version['content'],
                }
        
        return {
            'success': False,
            'error': f"版本不存在: {version_id}",
        }
    
    async def compare_versions(
        self,
        episode_id: str,
        version_id_1: str,
        version_id_2: str,
    ) -> Dict[str, Any]:
        """比较两个版本"""
        versions = self.version_history.get(episode_id, [])
        
        v1 = next((v for v in versions if v['id'] == version_id_1), None)
        v2 = next((v for v in versions if v['id'] == version_id_2), None)
        
        if not v1 or not v2:
            return {
                'success': False,
                'error': '版本不存在',
            }
        
        # 简单的差异统计
        lines_1 = v1['content'].split('\n')
        lines_2 = v2['content'].split('\n')
        
        return {
            'success': True,
            'version_1': v1['id'],
            'version_2': v2['id'],
            'lines_added': len(lines_2) - len(lines_1),
            'lines_removed': len(lines_1) - len(lines_2),
            'content_1': v1['content'],
            'content_2': v2['content'],
        }
    
    async def _call_llm(
        self,
        model_id: str,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.7,
        max_tokens: int = 4000,
    ) -> Dict[str, Any]:
        """统一 LLM 调用 — 委托给 LLMClient，支持所有模型（含 Kimi）"""
        from services.llm_client import get_llm_client, LLMError
        try:
            return await get_llm_client().call(
                model_id=model_id,
                system_prompt=system_prompt,
                user_prompt=user_prompt,
                temperature=temperature,
                max_tokens=max_tokens,
            )
        except LLMError as e:
            raise ValueError(str(e))
