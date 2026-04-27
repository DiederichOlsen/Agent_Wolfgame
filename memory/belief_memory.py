"""
玩家信念系统（纯好感度/信任度模块）
职责：
1. 仅管理对其他玩家的信念/信任度（-1~1 区间）
2. 仅提供信念更新、信念格式化输出（供 Prompt 使用）
3. 无角色私有信息
"""
from typing import List, Dict
from core.config import BELIEF_MIN, BELIEF_MAX


class PlayerBeliefMemory:
    """
    单一职责：仅维护玩家之间的信任度/信念
    不存储任何角色私有信息（狼队友、药水、查验等全部移除）
    """

    def __init__(self, player_name: str, all_players: List[str]):
        self.player_name = player_name
        self.all_players = all_players

        # 仅存：对其他人的信任度
        self.beliefs: Dict[str, float] = {p: 0.0 for p in all_players}

    # ------------------------------------------------------
    # 单个信念更新
    # ------------------------------------------------------
    def update_belief(self, player_name: str, delta: float):
        if player_name not in self.beliefs:
            return

        new_val = self.beliefs[player_name] + delta
        new_val = max(BELIEF_MIN, min(new_val, BELIEF_MAX))
        self.beliefs[player_name] = new_val

    # ------------------------------------------------------
    # 批量更新
    # ------------------------------------------------------
    def batch_update_beliefs(self, updates: Dict[str, float]):
        for player, delta in updates.items():
            self.update_belief(player, delta)
        print(updates)
        print("*好感度已更新*")

    # ------------------------------------------------------
    # 输出信念文本，给 observe() 使用
    # ------------------------------------------------------
    def get_belief_prompt(self) -> str:
        """
        带说明文字的信念系统 → 让 LLM 完全理解信任度含义
        """
        # 先给 LLM 一段清晰的系统描述
        prompt = (
            "【信念系统说明】\n"
            "信任度范围：-1.0（极度怀疑）~ 1.0（完全信任）\n"
            "这是你根据发言、行为、逻辑对其他玩家的真实内心判断，仅自己可见。\n\n"
        )

        # 生成每个玩家的信任度
        lines = []
        for player, score in self.beliefs.items():
            if score >= 0.7:
                desc = "非常有利 / 完全信任"
            elif score >= 0.3:
                desc = "比较有利 / 偏向信任"
            elif score > -0.3:
                desc = "中立/未知"
            elif score > -0.7:
                desc = "比较不利 / 偏向怀疑"
            else:
                desc = "非常不利 / 极度怀疑"

            lines.append(f"[{player}] 信任度: {score:.1f} | {desc}")

        prompt += "\n".join(lines) if lines else "无信念信息"
        return prompt
