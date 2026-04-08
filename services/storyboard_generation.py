"""
分镜生成服务
支持多种模型、风格、质量控制
"""
import json
from typing import Optional, Dict, Any, List
from config.store import get_global_config
from config.prompts import get_prompt_template


class StoryboardGenerationService:
    """分镜生成服务"""
    
    # 支持的视觉风格
    VISUAL_STYLES = {
        'comic': {'name': '漫画风格', 'description': '二次元漫画风格'},
        'realistic': {'name': '真人风格', 'description': '逼真的真人风格'},
        '3d': {'name': '3D风格', 'description': '3D渲染风格'},
        'watercolor': {'name': '水彩风格', 'description': '水彩绘画风格'},
        'oil_painting': {'name': '油画风格', 'description': '油画绘画风格'},
        'sketch': {'name': '素描风格', 'description': '铅笔素描风格'},
        'anime': {'name': '动画风格', 'description': '日本动画风格'},
        'cyberpunk': {'name': '赛博朋克', 'description': '赛博朋克风格'},
        'steampunk': {'name': '蒸汽朋克', 'description': '蒸汽朋克风格'},
        'fantasy': {'name': '奇幻风格', 'description': '奇幻魔法风格'},
    }
    
    # 支持的分镜生成模型
    IMAGE_MODELS = {
        'jimeng': {'name': '即梦', 'provider': '字节跳动', 'quality': 'high'},
        'tongyi': {'name': '通义万象', 'provider': '阿里云', 'quality': 'high'},
        'dall-e': {'name': 'DALL-E 3', 'provider': 'OpenAI', 'quality': 'high'},
        'stable-diffusion': {'name': 'Stable Diffusion', 'provider': 'Stability AI', 'quality': 'medium'},
    }
    
    def __init__(self):
        self.config = get_global_config()
    
    async def generate_storyboard_frames(
        self,
        script_content: str,
        visual_style: str = 'comic',
        image_model: Optional[str] = None,
        quality_check: bool = True,
        custom_style_prompt: Optional[str] = None,
        frames_per_scene: int = 3,
    ) -> Dict[str, Any]:
        """
        生成分镜帧
        
        Args:
            script_content: 剧本内容
            visual_style: 视觉风格
            image_model: 图片生成模型
            quality_check: 是否启用质量检查
            custom_style_prompt: 自定义风格提示词
            frames_per_scene: 每个场景的帧数
        
        Returns:
            生成的分镜帧列表
        """
        image_model = image_model or self.config.get('image_model', 'jimeng')
        
        # 解析剧本为场景
        scenes = await self._parse_script_to_scenes(script_content)
        
        # 为每个场景生成提示词
        prompts = []
        for scene in scenes:
            prompt = await self._generate_scene_prompt(
                scene=scene,
                visual_style=visual_style,
                custom_style_prompt=custom_style_prompt,
            )
            prompts.append(prompt)
        
        # 生成图片
        frames = []
        for i, prompt in enumerate(prompts):
            frame = await self._generate_image(
                prompt=prompt,
                model_id=image_model,
                scene_index=i,
            )
            
            # 质量检查
            if quality_check:
                quality_score = await self._check_frame_quality(frame)
                frame['quality_score'] = quality_score
                
                if quality_score < 0.7:
                    # 自动修复
                    frame = await self._auto_repair_frame(frame, prompt, image_model)
            
            frames.append(frame)
        
        return {
            'success': True,
            'model_id': image_model,
            'visual_style': visual_style,
            'total_frames': len(frames),
            'frames': frames,
            'quality_check_enabled': quality_check,
        }
    
    async def analyze_image_style(self, image_url: str) -> Dict[str, Any]:
        """
        上传图片反推风格
        
        Args:
            image_url: 图片URL或base64
        
        Returns:
            分析的风格信息
        """
        model_id = self.config.get('chat_model', 'deepseek-chat')
        
        system_prompt = """你是一位专业的视觉风格分析师。
        
分析用户上传的图片，识别其视觉风格、配色方案、构图特点等。

返回JSON格式：
{
  "style": "风格名称",
  "description": "风格描述",
  "color_palette": ["颜色1", "颜色2", ...],
  "composition": "构图特点",
  "mood": "氛围",
  "recommended_prompt": "推荐的提示词"
}"""
        
        user_prompt = f"请分析这张图片的视觉风格：{image_url}"
        
        response = await self._call_llm(
            model_id=model_id,
            system_prompt=system_prompt,
            user_prompt=user_prompt
        )
        
        try:
            result = json.loads(response.get('content', '{}'))
        except:
            result = {'style': 'unknown', 'description': response.get('content', '')}
        
        return {
            'success': True,
            'analysis': result,
        }
    
    async def _parse_script_to_scenes(self, script_content: str) -> List[Dict[str, Any]]:
        """解析剧本为场景"""
        # 简单的场景分割逻辑
        scenes = []
        lines = script_content.split('\n')
        current_scene = {'description': '', 'dialogue': []}
        
        for line in lines:
            if line.startswith('【') or line.startswith('['):
                if current_scene['description']:
                    scenes.append(current_scene)
                current_scene = {'description': line, 'dialogue': []}
            else:
                current_scene['dialogue'].append(line)
        
        if current_scene['description']:
            scenes.append(current_scene)
        
        return scenes
    
    async def _generate_scene_prompt(
        self,
        scene: Dict[str, Any],
        visual_style: str,
        custom_style_prompt: Optional[str] = None,
    ) -> str:
        """为场景生成图片提示词"""
        model_id = self.config.get('chat_model', 'deepseek-chat')
        
        prompt_template = get_prompt_template('image_generation')
        if not prompt_template:
            raise ValueError("找不到图片生成提示词模板")
        
        style_info = self.VISUAL_STYLES.get(visual_style, {})
        style_description = style_info.get('description', '')
        
        template_vars = {
            'scene_description': scene.get('description', ''),
            'dialogue': '\n'.join(scene.get('dialogue', [])),
            'visual_style': style_description,
            'custom_style': custom_style_prompt or '',
        }
        
        system_prompt = self._render_template(prompt_template.get('system', ''), template_vars)
        user_prompt = self._render_template(prompt_template.get('user', ''), template_vars)
        
        response = await self._call_llm(
            model_id=model_id,
            system_prompt=system_prompt,
            user_prompt=user_prompt
        )
        
        return response.get('content', '')
    
    async def _generate_image(
        self,
        prompt: str,
        model_id: str,
        scene_index: int,
    ) -> Dict[str, Any]:
        """调用图片生成API"""
        # 这里应该调用实际的图片生成API
        # 目前返回模拟数据
        return {
            'id': f'frame_{scene_index}',
            'prompt': prompt,
            'model_id': model_id,
            'image_url': f'https://placeholder.com/800x600?text=Frame+{scene_index}',
            'generated_at': '2026-04-01T20:41:00Z',
        }
    
    async def _check_frame_quality(self, frame: Dict[str, Any]) -> float:
        """检查分镜质量（0-1）"""
        # 这里应该实现实际的质量检查逻辑
        # 目前返回模拟分数
        return 0.85
    
    async def _auto_repair_frame(
        self,
        frame: Dict[str, Any],
        prompt: str,
        model_id: str,
    ) -> Dict[str, Any]:
        """自动修复低质量分镜"""
        # 改进提示词并重新生成
        improved_prompt = f"{prompt}\n\n[质量改进] 提高清晰度、细节和艺术质量"
        
        repaired_frame = await self._generate_image(
            prompt=improved_prompt,
            model_id=model_id,
            scene_index=frame.get('id', 'unknown'),
        )
        repaired_frame['repaired'] = True
        repaired_frame['original_quality_score'] = frame.get('quality_score', 0)
        
        return repaired_frame
    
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
