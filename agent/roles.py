from agent.base import BaseAgent
from core.state import GameState


# ------------------------------------------------------------------------------
# 狼人
# ------------------------------------------------------------------------------
class WolfAgent(BaseAgent):
    def _get_private_observable_info(self, game_state: GameState) -> str:
        teammates = [
            name for name in game_state.player_names
            if game_state.role_map.get(name) == "狼人" and name != self.player_name
        ]
        return f"你的狼队友：{teammates}"

    def _get_role_prompt(self):
        return (
            f"你是【狼人】，目标是杀死所有好人。白天隐藏身份，夜晚击杀好人。你的性格：{self.personality},思考和发言务必遵照人设"
        )


# ------------------------------------------------------------------------------
# 预言家
# ------------------------------------------------------------------------------
class SeerAgent(BaseAgent):
    def _get_private_observable_info(self, game_state: GameState) -> str:
        history = game_state.seer_check_history
        return f"你的查验记录：{history}"

    def _get_role_prompt(self):
        return (
            f"你是【预言家】，每晚可查验一人阵营。你的性格：{self.personality},思考和发言务必遵照人设"
        )


# ------------------------------------------------------------------------------
# 女巫
# ------------------------------------------------------------------------------
class WitchAgent(BaseAgent):
    def _get_private_observable_info(self, game_state: GameState) -> str:
        heal = game_state.witch_heal_count
        poison = game_state.witch_poison_count
        killed = game_state.night_kill_target
        killed_str = killed if killed else "无人"
        saved = game_state.saved_by_witch  # ✅
        poisoned = game_state.poisoned_by_witch  # ✅
        return f"解药：{'有' if heal else f'无，已用于解救{saved}'}，毒药：{'有' if poison else f'无，已用于淘汰{poisoned}'}，今晚被刀：{killed_str}"

    def _get_role_prompt(self):
        return (
            f"你是【女巫】，可救可毒。你能看到狼人今晚刀了谁。性格：{self.personality},思考和发言务必遵照人设"
        )


# ------------------------------------------------------------------------------
# 村民
# ------------------------------------------------------------------------------
class VillagerAgent(BaseAgent):
    def _get_private_observable_info(self, game_state: GameState) -> str:
        return "你是普通村民，无夜间技能。"

    def _get_role_prompt(self):
        return (
            f"你是【村民】，无技能，靠发言和投票找出狼人。性格：{self.personality},思考和发言务必遵照人设"
        )


# ------------------------------------------------------------------------------
# 猎人
# ------------------------------------------------------------------------------
class HunterAgent(BaseAgent):
    def _get_private_observable_info(self, game_state) -> str:
        return f"你拥有【开枪】技能，死亡时可带走一人。"

    def _get_role_prompt(self):
        return (
            f"你是【猎人】，但是你和村民一样什么技能都没有。性格：{self.personality}"
        )
