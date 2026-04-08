"""
剧本生成服务
调用 LLM 生成剧本、分镜脚本等
"""
import json
from typing import Optional, Dict, Any
from config.store import get_global_config, get_template_variables
from config.prompts import get_prompt_template
from services.llm_client import get_llm_client, LLMError


class ScriptGenerationService:
    """剧本生成服务"""
    
    def __init__(self):
        self.config = get_global_config()
        self.template_vars = get_template_variables()
        self._llm = get_llm_client()
    
    async def generate_script(
        self,
        story_outline: str,
        episode_count: int = 1,
        duration_minutes: float = 3,
        style_preference: str = "漫画",
        model_id: Optional[str] = None
    ) -> Dict[str, Any]:
        model_id = model_id or self.config.get('chat_model', 'deepseek-chat')
        
        prompt_template = get_prompt_template('script_generation_comic')
        if not prompt_template:
            raise ValueError("找不到剧本生成提示词模板")
        
        template_vars = {
            'story_outline': story_outline,
            'episode_count': episode_count,
            'duration': duration_minutes,
            'style_preference': style_preference,
        }
        
        system_prompt = self._render_template(prompt_template.get('system', ''), template_vars)
        user_prompt = self._render_template(prompt_template.get('user', ''), template_vars)
        
        response = await self._call_llm(model_id, system_prompt, user_prompt)
        
        return {
            'success': True,
            'model_id': model_id,
            'script_content': response.get('content', ''),
            'provider': response.get('provider', ''),
            'usage': response.get('usage', {}),
            'latency_ms': response.get('latency_ms', 0),
            'metadata': {
                'story_outline': story_outline,
                'episode_count': episode_count,
                'duration_minutes': duration_minutes,
                'style_preference': style_preference,
            }
        }
    
    async def generate_storyboard(
        self,
        script_content: str,
        model_id: Optional[str] = None
    ) -> Dict[str, Any]:
        model_id = model_id or self.config.get('chat_model', 'deepseek-chat')
        
        prompt_template = get_prompt_template('script_generation_storyboard')
        if not prompt_template:
            raise ValueError("找不到分镜脚本生成提示词模板")
        
        system_prompt = self._render_template(prompt_template.get('system', ''), {'script_content': script_content})
        user_prompt = self._render_template(prompt_template.get('user', ''), {'script_content': script_content})
        
        response = await self._call_llm(model_id, system_prompt, user_prompt)
        
        return {
            'success': True,
            'model_id': model_id,
            'storyboard_content': response.get('content', ''),
            'provider': response.get('provider', ''),
            'usage': response.get('usage', {}),
        }
    
    async def expand_script(
        self,
        script_content: str,
        expansion_points: Optional[list] = None,
        model_id: Optional[str] = None
    ) -> Dict[str, Any]:
        model_id = model_id or self.config.get('chat_model', 'deepseek-chat')
        
        prompt_template = get_prompt_template('script_expand')
        if not prompt_template:
            raise ValueError("找不到剧本扩展提示词模板")
        
        template_vars = {
            'script_content': script_content,
            'expansion_points': json.dumps(expansion_points or []),
        }
        
        system_prompt = self._render_template(prompt_template.get('system', ''), template_vars)
        user_prompt = self._render_template(prompt_template.get('user', ''), template_vars)
        
        response = await self._call_llm(model_id, system_prompt, user_prompt)
        
        return {
            'success': True,
            'model_id': model_id,
            'expanded_content': response.get('content', ''),
            'provider': response.get('provider', ''),
            'usage': response.get('usage', {}),
        }
    
    def _render_template(self, template: str, variables: Dict[str, Any]) -> str:
        result = template
        for key, value in variables.items():
            result = result.replace(f"{{{{{key}}}}}", str(value))
        return result
    
    async def _call_llm(self, model_id: str, system_prompt: str, user_prompt: str) -> Dict[str, Any]:
        """统一 LLM 调用（委托给 LLMClient）"""
        try:
            return await self._llm.call(
                model_id=model_id,
                system_prompt=system_prompt,
                user_prompt=user_prompt,
                temperature=0.7,
                max_tokens=4000,
            )
        except LLMError as e:
            raise ValueError(str(e))

