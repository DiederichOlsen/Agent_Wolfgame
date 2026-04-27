from typing import Optional, Dict, Any
from core.constants import GamePhase
from core.actions import Action
from memory.belief_memory import PlayerBeliefMemory

SYSTEM_BASE = """
你是一名专业的狼人杀玩家，严格遵守游戏规则和人设，只做当前阶段允许的操作。
你正在游玩只有狼人，预言家，女巫，村民且不包含上警环节的板子。
你的发言必须符合你的性格设定，逻辑合理，不暴露不必要的信息。
所有决策必须基于【公共信息】+【你的私有信息】+【你的信念系统】。

你的决策应当体现双向的思考与策略性，各个职业阵营的常见策略和术语有：
    *预言家查验得到的好人称为金水，如果预言家可信，那么金水通常可信
    *女巫夜晚救起的人称为银水，通常是好人，也可能是狼人自刀
    *女巫在有把握的情况下应优先毒杀疑似狼人的玩家或威胁神职的玩家
    *轮次1内最先发言的狼人一定要选择假扮预言家来发查验，和真预言家争夺身份，骗取其他好人的信任，并且降低预言家的权威并抗推预言家
    *狼人可以在女巫有药的情况下自刀，骗取女巫的解药和信任，但需控制风险
    *狼人可以优先袭击疑似神职的玩家，如预言家或女巫
    *普通村民没有夜间技能，只能观察夜间发生的事件
    *村民应努力分析白天对话的可疑之处，寻找矛盾
    *思考可以站在好人和狼人两个阵营的角度去博弈分析
    *夜间出现双倒说明狼人袭击了一个目标，女巫毒杀了另一个目标
    *你们玩的板子没有守卫没有猎人也没有警徽
### 严格输出格式（必须是合法JSON，禁止多余文字）"""


# ========================
# 固定 LLM 输出格式
# ========================
THINK_FORMAT = """
【思考格式】
输出严格JSON:
{
    "think_content": "内心推理过程,30-60字",
    "belief_updates": { "玩家名": 可信度变化(-0.5~0.5) }
}
"""

DECIDE_FORMAT = """
【行动格式】
输出严格JSON:
{
    "action": "动作类型字符串",
    "target": "目标玩家名或null",
    "reason": "行动理由,30-60字"
}
"""

SPEAK_FORMAT = """
【发言格式】
输出严格JSON:
{
    "content": "公开发言内容,30-60字",
    "reason": "内心真实想法,30-60字"
}
"""

# 合法动作
LEGAL_ACTIONS = {
    GamePhase.NIGHT: {
        "狼人": ["kill"],
        "预言家": ["check"],
        "女巫": ["heal", "poison", "none"],
        "村民": ["none"],
        "猎人": ["none"],
    },
    GamePhase.DAY_SPEAK: ["speak"],
    GamePhase.DAY_VOTE: ["vote"],
}


class BaseAgent:
    def __init__(
            self,
            player_name: str,
            role: str,
            personality: str,
            all_players: list[str],
            llm_client
    ):
        # 基础信息
        self.player_name = player_name
        self.role = role
        self.personality = personality
        self.alive = True
        self.all_players = all_players

        # 信念系统（好感度/信任度）
        self.belief_memory = PlayerBeliefMemory(player_name, all_players)

        # LLM
        self.llm = llm_client

    # 观察：返回 信息字符串（从 game_state 读取全部）
    def observe(
            self,
            game_state,
            alive_players: list[str]
    ) -> str:
        public = game_state.get_public_info()
        private = self._get_private_observable_info(game_state)
        belief = self.belief_memory.get_belief_prompt()

        # print(f"{self.player_name}{self.role}的观察信息:")
        # print(
        #     f"    【公共信息】\n{public}\n\n"
        #     f"    【私有信息】\n{private}\n\n"
        #     f"    【信念信息】见更新\n"
        # )

        return (
            f"【公共信息】\n{public}\n\n"
            f"【私有信息】\n{private}\n\n"
            f"【信念信息】\n{belief}"
        )

    def _get_private_observable_info(self, game_state) -> str:
        """子类实现：角色能看到的私密信息（狼队友/药水/查验等）"""
        return ""

    # 思考：纯推理 → 只返回 think_content + belief_updates
    def think(
            self,
            observation: str,
            phase: GamePhase
    ) -> Dict[str, Any]:
        try:
            system = (
                f"{SYSTEM_BASE}"
                f"你是【{self.role}】{self.player_name}，性格：{self.personality}\n"
                f"当前阶段：{phase.value}\n"
                f"{THINK_FORMAT}"
            )
            user = f"可观测信息：\n{observation}"
            messages = [
                {"role": "system", "content": system},
                {"role": "user", "content": user}
            ]
            return self.llm.invoke_struct(messages)

        except Exception as e:
            print(f"[{self.player_name} 思考异常] {e}")
            return {"think_content": "思考异常", "belief_updates": {}}

    def update_belief_from_think(self, think_result: Dict[str, Any]) -> None:
        """
        统一信念更新入口 → 后期随便扩展：日志、持久化、上限、衰减、可视化...
        """
        updates = think_result.get("belief_updates", {})
        if updates:
            self.belief_memory.batch_update_beliefs(updates)

    # 统一决策：白天/黑夜 全部走这里
    def decide(
            self,
            game_state,
            alive_players: list[str],
            phase: GamePhase
    ) -> Optional[Action]:
        if not self.alive:
            return None

        try:
            # 1. 观察
            obs = self.observe(game_state, alive_players)
            # 2. 思考
            think_res = self.think(obs, phase)
            # 2.5 更新信念
            self.update_belief_from_think(think_res)
            # 3. 选择行动
            # print("新的观察结果：")
            obs = self.observe(game_state, alive_players)  # 使用新的信念观察结果
            action_raw = self._choose_action(obs, think_res, phase)
            # 4. 校验合法性
            if not self._is_action_valid(action_raw, phase):
                return None
            # 5. 构造 Action 返回
            return Action(
                agent_name=self.player_name,
                phase=phase,
                action_type=action_raw["action"],
                reasoning=action_raw["reason"],
                target=action_raw.get("target"),
                content=None
            )

        except Exception as e:
            print(f"[{self.player_name} 决策异常] {e}")
            return None

    def _choose_action(
            self,
            observation: str,
            think_res: Dict[str, Any],
            phase: GamePhase
    ) -> Dict[str, Any]:
        legal = LEGAL_ACTIONS[phase][self.role] if phase == GamePhase.NIGHT else LEGAL_ACTIONS[phase]
        system = (
            f"{SYSTEM_BASE}"
            f"你是{self.role}{self.player_name}\n"
            f"合法动作：{legal}\n"
            f"{DECIDE_FORMAT}\n"
            f"target只能从当前存活玩家之中选择\n"
        )
        user = f"信息：\n{observation}\n\n思考：{think_res['think_content']}"
        return self.llm.invoke_struct([
            {"role": "system", "content": system},
            {"role": "user", "content": user}
        ])

    def _is_action_valid(self, action_raw: Dict, phase: GamePhase) -> bool:
        act = action_raw.get("action")
        legal = LEGAL_ACTIONS[phase][self.role] if phase == GamePhase.NIGHT else LEGAL_ACTIONS[phase]
        return act in legal

    # 发言：先思考 → 再发言
    def speak(
            self,
            game_state,
            alive_players: list[str]
    ) -> Optional[Action]:
        if not self.alive:
            return None

        try:
            obs = self.observe(game_state, alive_players)
            think_res = self.think(obs, GamePhase.DAY_SPEAK)

            # 信念更新，用新的obs
            self.update_belief_from_think(think_res)
            obs = self.observe(game_state, alive_players)

            system = f"你是【{self.role}】{self.player_name}，性格：{self.personality}发言务必遵照人设\n{SPEAK_FORMAT}"
            user = f"信息：\n{obs}\n\n你此前的思考过程：{think_res['think_content']}"

            res = self.llm.invoke_struct([
                {"role": "system", "content": system},
                {"role": "user", "content": user}
            ])

            return Action(
                agent_name=self.player_name,
                phase=GamePhase.DAY_SPEAK,
                action_type="speak",
                reasoning=res.get("reason", ""),
                content=res.get("content", ""),
                target=None
            )
        except Exception as e:
            print(f"[{self.player_name} 发言异常] {e}")
            return None