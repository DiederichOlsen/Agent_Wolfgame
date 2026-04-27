# core/actions.py 【最终版】
from dataclasses import dataclass
from typing import Optional
from core.constants import GamePhase


@dataclass
class Action:
    """
    统一动作基类
    """
    agent_name: str  # 谁做的动作
    phase: GamePhase  # 哪个阶段
    action_type: str  # 动作类型,kill/check/heal/poison/speak/vote/pass
    reasoning: str  # 思考/调试

    target: Optional[str] = None  # 目标：杀人/查验/毒/救/守
    content: Optional[str] = None  # 发言内容
    result: Optional[str] = None  # 查验/技能结果
