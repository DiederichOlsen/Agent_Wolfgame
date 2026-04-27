from typing import List, Dict, Optional
from core.constants import GamePhase
from core.actions import Action
import random


class GameState:
    def __init__(self, player_names: List[str]):
        # 玩家基础信息
        self.player_names: List[str] = player_names
        self.alive_players: List[str] = player_names.copy()
        # self.dead_players: List[str] = []
        # 出局玩家分类
        self.night_dead_players: List[str] = []       # 夜间出局（刀/毒）
        self.day_exiled_players: List[str] = []      # 白天放逐
        self.last_night_dead: List[str] = []          # 上一夜死亡（白天公示）

        # 角色分配
        self.role_map: Dict[str, str] = {}

        # 游戏流程
        self.current_round: int = 1
        self.current_phase: GamePhase = GamePhase.NIGHT

        # --------------------------
        # 夜间核心状态
        # --------------------------
        self.night_kill_target: Optional[str] = None
        self.witch_healed: bool = False
        self.witch_poison_target: Optional[str] = None

        # ==========================
        # 女巫行动历史记录
        # ==========================
        self.saved_by_witch: Optional[str] = None  # 被救的人
        self.poisoned_by_witch: Optional[str] = None  # 被毒的人

        # 白天记录
        # self.speeches: List[Dict] = []
        self.speeches: List[str] = []
        self.speech_order: List[str] = []  # 本轮发言顺序
        # 投票：分为 上轮投票 + 本轮投票
        self.last_votes: List[Dict] = []       # 上轮投票（公开信息）
        self.current_votes: List[Dict] = []    # 本轮投票（临时，结算后覆盖到 last_votes）

        # 技能状态
        self.witch_heal_count: int = 1
        self.witch_poison_count: int = 1
        self.hunter_can_shoot: bool = True

        # 预言家查验
        self.seer_check_history: List[Dict] = []

    def apply_action(self, action: Action) -> None:
        if not action or not action.action_type:
            return

        if action.action_type == "kill":
            self._handle_kill(action)
        elif action.action_type == "heal":
            self._handle_heal(action)
        elif action.action_type == "poison":
            self._handle_poison(action)
        elif action.action_type == "check":
            self._handle_check(action)
        elif action.action_type == "speak":
            self._handle_speak(action)
        elif action.action_type == "vote":
            self._handle_vote(action)

    # 动作处理
    def _handle_kill(self, action: Action) -> None:
        if action.target in self.alive_players:
            self.night_kill_target = action.target

    def _handle_heal(self, action: Action) -> None:
        if self.witch_heal_count > 0:
            self.witch_healed = True
            self.saved_by_witch = self.night_kill_target  # ✅ 记录被救者
            self.witch_heal_count -= 1

    def _handle_poison(self, action: Action) -> None:
        if self.witch_poison_count > 0 and action.target in self.alive_players:
            self.witch_poison_target = action.target
            self.poisoned_by_witch = action.target  # ✅ 记录被毒者
            self.witch_poison_count -= 1

    def _handle_check(self, action: Action) -> None:
        target = action.target
        role = self.role_map.get(target)
        result = "狼人" if role == "狼人" else "好人"
        self.seer_check_history.append({
            "round": self.current_round,
            "target": target,
            "result": result
        })

    def _handle_speak(self, action: Action) -> None:
        self.speeches.append(
            f"{self.current_round}{self.current_phase}阶段 {action.agent_name}说：”{action.content}“"
        )

    def _handle_vote(self, action: Action) -> None:
        self.current_votes.append({
            "voter": action.agent_name,
            "target": action.target,
            "round": self.current_round
        })

    # 公共信息（给 observe 使用）
    def get_public_info(self) -> str:
        info = [
            f"当前轮次：{self.current_round}",
            f"当前存活玩家：{self.alive_players}",
            f"夜间死亡玩家：{self.night_dead_players}",
            f"白天放逐玩家：{self.day_exiled_players}",
            f"上个夜晚出局：{self.last_night_dead}",
            f"本轮发言顺序：{self.speech_order}",
            f"历史发言：\n{self.speeches} ",
            f"上轮票形：\n{self.last_votes}"
        ]
        return "\n".join(info)

    # 基础方法
    def is_alive(self, name: str) -> bool:
        return name in self.alive_players

    def get_alive(self) -> List[str]:
        return self.alive_players.copy()

    def assign_roles(self, role_map: Dict[str, str]) -> None:
        self.role_map = role_map

    def set_phase(self, phase: GamePhase) -> None:
        self.current_phase = phase

    def next_round(self) -> None:
        self.current_round += 1
        self._reset_night_state()

    def _reset_night_state(self):
        """每晚重置状态**包括女巫记录**"""
        self.night_kill_target = None
        self.witch_healed = False
        self.witch_poison_target = None
        self.saved_by_witch = None  # ✅ 清空
        self.poisoned_by_witch = None  # ✅ 清空
        # self.speeches.clear()
        self.current_votes.clear()

    # 夜间结算
    def resolve_night_deaths(self) -> List[str]:
        dead = []

        # 被毒必死
        if self.poisoned_by_witch and self.poisoned_by_witch in self.alive_players:
            dead.append(self.poisoned_by_witch)

        # 被杀且没被救
        if self.night_kill_target and not self.witch_healed:
            dead.append(self.night_kill_target)

        # 保存到【上一夜死亡】
        self.last_night_dead = dead.copy()

        # 更新列表
        for p in dead:
            if p in self.alive_players:
                self.alive_players.remove(p)
                self.night_dead_players.append(p)

        return dead

    # 产生发言顺序
    def generate_speech_order(self) -> List[str]:
        """
        生成顺时针发言顺序：
        1. 随机选一个存活玩家作为起点
        2. 按存活列表序号递增顺时针发言
        """
        alive = self.get_alive()
        if not alive:
            return []

        idx = random.randint(0, len(alive) - 1)
        # 顺时针：从 idx 开始，到末尾，再回到开头
        order = alive[idx:] + alive[:idx]
        self.speech_order = order
        return order

    # 清空发言顺序
    def clear_speech_order(self):
        self.speech_order = []

    # 投票结算：把 current_votes 覆盖给 last_votes
    def resolve_vote(self) -> Optional[str]:
        if not self.current_votes:
            return None

        # 计数
        count = {}
        for v in self.current_votes:
            t = v["target"]
            count[t] = count.get(t, 0) + 1
        if not count:
            return None

        exiled = max(count, key=count.get)
        if exiled in self.alive_players:
            self.alive_players.remove(exiled)
            self.day_exiled_players.append(exiled)  # 归入白天放逐

        # ✅ 投票结束 → 覆盖上轮投票
        self.last_votes = self.current_votes.copy()
        print(f"本轮投票结果：\n{self.current_votes}")
        # 清空本轮
        self.current_votes.clear()

        return exiled

    # 胜负判定
    def is_game_over(self) -> bool:
        return self.get_winner() is not None

    def get_winner(self) -> Optional[str]:
        alive_roles = [self.role_map.get(p) for p in self.alive_players]
        has_wolf = "狼人" in alive_roles
        has_good = any(r in ["预言家", "女巫", "村民", "猎人"] for r in alive_roles)
        if not has_wolf:
            return "好人"
        if not has_good:
            return "狼人"
        return None
