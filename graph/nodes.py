from typing import List
from core.constants import GamePhase
from core.state import GameState
from agent.base import BaseAgent


def night_node(state: dict) -> dict:
    print("\n==================================================")
    print("🌙 进入：夜间行动阶段")
    print("==================================================")

    game_state: GameState = state["game_state"]
    agents: List[BaseAgent] = state["agents"]
    alive_names = game_state.get_alive()

    def get_agent_by_name(name):
        return next((ag for ag in agents if ag.player_name == name), None)

    # 狼人行动
    alive_wolves = [
        ag for ag in agents
        if ag.player_name in alive_names and ag.role == "狼人"
    ]
    if alive_wolves:
        wolf = alive_wolves[0]
        action = wolf.decide(game_state, alive_names, GamePhase.NIGHT)
        if action:
            print(f"[🌑 狼人 {wolf.player_name}] 行动：{action.action_type} → 目标：{action.target}")
            print(f"  理由：{action.reasoning}")
            game_state.apply_action(action)

    # --------------------------------------------------------------------
    # 预言家行动
    # --------------------------------------------------------------------
    alive_seers = [
        ag for ag in agents
        if ag.player_name in alive_names and ag.role == "预言家"
    ]
    for seer in alive_seers:
        action = seer.decide(game_state, alive_names, GamePhase.NIGHT)
        if action:
            print(f"[🔮 预言家 {seer.player_name}] 查验 → {action.target}")
            print(f"  理由：{action.reasoning}")
            game_state.apply_action(action)  # ✅ 自动记录结果，不需要手动set

    # --------------------------------------------------------------------
    # 女巫行动
    # --------------------------------------------------------------------
    alive_witches = [
        ag for ag in agents
        if ag.player_name in alive_names and ag.role == "女巫"
    ]
    for witch in alive_witches:
        action = witch.decide(game_state, alive_names, GamePhase.NIGHT)
        if action:
            print(f"[🧪 女巫 {witch.player_name}] 行动：{action.action_type} → {action.target}")
            print(f"  理由：{action.reasoning}")
            game_state.apply_action(action)

    return state


def night_resolve_node(state: dict) -> dict:
    print("\n==================================================")
    print("💀 夜间结算")
    print("==================================================")
    game_state: GameState = state["game_state"]
    dead = game_state.resolve_night_deaths()
    if dead:
        print(f"[结算] 死亡玩家：{dead}")
    return state


def day_speak_node(state: dict) -> dict:
    print("\n==================================================")
    print("🗣️ 白天发言阶段")
    print("==================================================")
    game_state: GameState = state["game_state"]
    agents: List[BaseAgent] = state["agents"]
    alive = game_state.get_alive()

    # 生成本轮固定发言顺序
    order = game_state.generate_speech_order()
    print(f"📢 本轮发言顺序（顺时针）：{order}")

    # 按顺序发言
    for name in order:
        agent = next((a for a in agents if a.player_name == name), None)
        if not agent:
            continue

        action = agent.speak(game_state, alive)
        if action:
            print(f"\n[{agent.player_name}]({agent.role}) 发言：{action.content}")
            print(f"  内心：{action.reasoning}")
            game_state.apply_action(action)

    # 发言阶段结束 → 清空顺序
    game_state.clear_speech_order()

    return state


def day_vote_node(state: dict) -> dict:
    print("\n==================================================")
    print("🗳️ 投票阶段")
    print("==================================================")
    game_state: GameState = state["game_state"]
    agents: List[BaseAgent] = state["agents"]
    alive = game_state.get_alive()

    for agent in agents:
        if agent.player_name not in alive:
            continue
        action = agent.decide(game_state, alive, GamePhase.DAY_VOTE)
        if action:
            print(f"[{agent.player_name}] 投票 → {action.target}")
            print(f"  理由：{action.reasoning}")
            game_state.apply_action(action)

    return state


def vote_resolve_node(state: dict) -> dict:
    print("\n==================================================")
    print("⚖️ 投票结算")
    print("==================================================")
    game_state: GameState = state["game_state"]
    exiled = game_state.resolve_vote()
    if exiled:
        print(f"[投票结算] 被放逐玩家：{exiled}")
    else:
        print("[投票结算] 本轮无效，无人被放逐")

    game_state.next_round()
    print(f"🔁 轮次结束，进入第 {game_state.current_round} 轮")

    return state


def should_continue_node(state: dict) -> str:
    game_state: GameState = state["game_state"]
    if game_state.is_game_over():
        print("\n🏁 游戏结束")
        return "END"
    return "night"
