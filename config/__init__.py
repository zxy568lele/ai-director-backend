"""Config package"""
from .store import (
    get_global_config,
    save_global_config,
    get_site_config,
    save_site_config,
    get_template_variables,
    apply_template,
)
from .prompts import (
    get_prompt_templates,
    get_prompt_template,
    get_prompts_by_category,
    get_prompt_categories,
)

__all__ = [
    "get_global_config",
    "save_global_config",
    "get_site_config",
    "save_site_config",
    "get_template_variables",
    "apply_template",
    "get_prompt_templates",
    "get_prompt_template",
    "get_prompts_by_category",
    "get_prompt_categories",
]
