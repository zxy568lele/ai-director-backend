"""
一致性资产管理服务
包括角色、场景、道具的生成和管理
"""
import json
from typing import Optional, Dict, Any, List
from config.store import get_global_config
from config.prompts import get_prompt_template


class ConsistencyAssetService:
    """一致性资产服务"""
    
    def __init__(self):
        self.config = get_global_config()
    
    async def generate_character_description(
        self,
        character_name: str,
        personality: str,
        role: str,
        story_context: str,
        model_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        生成角色视觉描述
        
        Args:
            character_name: 角色名称
            personality: 性格特征
            role: 角色定位
            story_context: 故事背景
            model_id: 使用的模型
        
        Returns:
            角色视觉描述
        """
        model_id = model_id or self.config.get('chat_model', 'deepseek-chat')
        
        prompt_template = get_prompt_template('character_description')
        if not prompt_template:
            raise ValueError("找不到角色描述提示词模板")
        
        template_vars = {
            'character_name': character_name,
            'personality': personality,
            'role': role,
            'story_context': story_context,
        }
        
        system_prompt = self._render_template(prompt_template.get('system', ''), template_vars)
        user_prompt = self._render_template(prompt_template.get('user', ''), template_vars)
        
        response = await self._call_llm(
            model_id=model_id,
            system_prompt=system_prompt,
            user_prompt=user_prompt
        )
        
        return {
            'success': True,
            'model_id': model_id,
            'visual_description': response.get('content', ''),
        }
    
    async def generate_character_consistency_prompt(
        self,
        character_name: str,
        visual_description: str,
        model_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        生成角色一致性提示词（用于图片生成）
        
        Args:
            character_name: 角色名称
            visual_description: 视觉描述
            model_id: 使用的模型
        
        Returns:
            一致性提示词
        """
        model_id = model_id or self.config.get('chat_model', 'deepseek-chat')
        
        prompt_template = get_prompt_template('character_consistency')
        if not prompt_template:
            raise ValueError("找不到角色一致性提示词模板")
        
        template_vars = {
            'character_name': character_name,
            'visual_description': visual_description,
        }
        
        system_prompt = self._render_template(prompt_template.get('system', ''), template_vars)
        user_prompt = self._render_template(prompt_template.get('user', ''), template_vars)
        
        response = await self._call_llm(
            model_id=model_id,
            system_prompt=system_prompt,
            user_prompt=user_prompt
        )
        
        return {
            'success': True,
            'model_id': model_id,
            'consistency_prompt': response.get('content', ''),
        }
    
    async def generate_scene_description(
        self,
        scene_name: str,
        scene_type: str,
        story_context: str,
        mood: str,
        model_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        生成场景视觉描述
        
        Args:
            scene_name: 场景名称
            scene_type: 场景类型（室内/室外等）
            story_context: 故事背景
            mood: 场景氛围
            model_id: 使用的模型
        
        Returns:
            场景视觉描述
        """
        model_id = model_id or self.config.get('chat_model', 'deepseek-chat')
        
        prompt_template = get_prompt_template('scene_description')
        if not prompt_template:
            raise ValueError("找不到场景描述提示词模板")
        
        template_vars = {
            'scene_name': scene_name,
            'scene_type': scene_type,
            'story_context': story_context,
            'mood': mood,
        }
        
        system_prompt = self._render_template(prompt_template.get('system', ''), template_vars)
        user_prompt = self._render_template(prompt_template.get('user', ''), template_vars)
        
        response = await self._call_llm(
            model_id=model_id,
            system_prompt=system_prompt,
            user_prompt=user_prompt
        )
        
        return {
            'success': True,
            'model_id': model_id,
            'visual_description': response.get('content', ''),
        }
    
    async def refine_text(
        self,
        text: str,
        refinement_type: str = "general",
        tone: str = "professional",
        model_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        炼字工坊 - 文本精炼
        
        Args:
            text: 原始文本
            refinement_type: 精炼类型 (general/poetic/dramatic/humorous)
            tone: 语调 (professional/casual/formal/creative)
            model_id: 使用的模型
        
        Returns:
            精炼后的文本
        """
        model_id = model_id or self.config.get('chat_model', 'deepseek-chat')
        
        refinement_prompts = {
            'general': '改进这段文本的表达，使其更清晰、更有力。',
            'poetic': '用诗意的语言重写这段文本，增加文学性。',
            'dramatic': '用戏剧化的语言重写这段文本，增加张力和情感。',
            'humorous': '用幽默的语言重写这段文本，增加趣味性。',
        }
        
        tone_prompts = {
            'professional': '保持专业、正式的语调。',
            'casual': '使用轻松、随意的语调。',
            'formal': '使用庄重、正式的语调。',
            'creative': '使用创意、富有想象力的语调。',
        }
        
        refinement_instruction = refinement_prompts.get(refinement_type, refinement_prompts['general'])
        tone_instruction = tone_prompts.get(tone, tone_prompts['professional'])
        
        system_prompt = f"""你是一位文字精炼大师。你的任务是改进和优化用户提供的文本。

{refinement_instruction}
{tone_instruction}

要求：
1. 保留原意，但表达更优美、更有力
2. 避免冗余和重复
3. 增强表现力和感染力
4. 符合指定的语调和风格"""
        
        user_prompt = f"请精炼这段文本：\n\n{text}"
        
        response = await self._call_llm(
            model_id=model_id,
            system_prompt=system_prompt,
            user_prompt=user_prompt
        )
        
        return {
            'success': True,
            'model_id': model_id,
            'original_text': text,
            'refined_text': response.get('content', ''),
            'refinement_type': refinement_type,
            'tone': tone,
        }
    
    async def batch_refine_text(
        self,
        texts: List[str],
        refinement_type: str = "general",
        tone: str = "professional",
        model_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        批量精炼文本
        
        Args:
            texts: 文本列表
            refinement_type: 精炼类型
            tone: 语调
            model_id: 使用的模型
        
        Returns:
            精炼结果列表
        """
        results = []
        for text in texts:
            result = await self.refine_text(text, refinement_type, tone, model_id)
            results.append(result)
        
        return {
            'success': True,
            'total': len(texts),
            'results': results,
        }
    
    def _render_template(self, template: str, variables: Dict[str, Any]) -> str:
        """渲染模板变量"""
        result = template
        for key, value in variables.items():
            placeholder = f"{{{{{key}}}}}"
            result = result.replace(placeholder, str(value))
        return result
    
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
