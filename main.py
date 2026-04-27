"""
狼人杀 AI 引擎入口
基于 LangGraph + 模块化状态机 + 多智能体
"""
from core.state import GameState
from llm.client import LLMClient
from agent.roles import WolfAgent, SeerAgent, WitchAgent, VillagerAgent, HunterAgent
from graph.workflow import create_game_graph


def create_agents(players, llm):
    """创建智能体（纯字符串版本，无枚举）"""
    roles_map = {
        "玩家1": "村民",
        "玩家2": "村民",
        "玩家3": "预言家",
        "玩家4": "村民",
        "玩家5": "村民",
        "玩家6": "狼人",
        "玩家7": "女巫",
        "玩家8": "村民",
        "玩家9": "狼人"
    }

    personalities = {
        "玩家1": "可爱萌妹型，语气轻快活泼，喜欢撒娇式表达，偶尔卖萌调节气氛，但逻辑分析也不弱",
        "玩家2": "疏离御姐型，话少冷静，喜欢观察全局，发言简短有力，保持神秘感，行动稳重",
        "玩家3": "闷骚大叔型，表面随意，暗中精明，喜欢用幽默或讽刺掩饰真实想法，策略性强",
        "玩家4": "元气正太型，活泼积极，容易被情绪带动，喜欢主动发言和带节奏，敢于直接质疑",
        "玩家5": "热血体育生型，冲劲十足，行事果断，喜欢用直白语言激励或指认他人，激情四溢",
        "玩家6": "文艺知青型，话语优雅，喜欢用比喻和修辞表达意见，思考细腻，发言风格有腔调",
        "玩家7": "毒舌御姐型，语气尖锐直接，善于拆解他人逻辑，发言犀利，容易压制场面",
        "玩家8": "碎嘴大妈型，沉稳理性，喜欢整理信息和数据，发言条理清晰，重逻辑轻情绪",
        "玩家9": "木讷社恐型，话少有些犹豫，偶尔冒出意外发言引人发笑，但细心观察力强"
    }

    agents = []
    for name in players:
        role = roles_map[name]
        p = personalities[name]

        # 全部使用字符串匹配，无枚举
        if role == "狼人":
            a = WolfAgent(name, role, p, players, llm)
        elif role == "预言家":
            a = SeerAgent(name, role, p, players, llm)
        elif role == "女巫":
            a = WitchAgent(name, role, p, players, llm)
        elif role == "猎人":
            a = HunterAgent(name, role, p, players, llm)
        else:
            a = VillagerAgent(name, role, p, players, llm)

        agents.append(a)
    return agents, roles_map


def main():
    # 初始化
    players = ["玩家1", "玩家2", "玩家3", "玩家4", "玩家5", "玩家6", "玩家7", "玩家8", "玩家9"]
    llm = LLMClient()
    game_state = GameState(players)

    agents, role_map = create_agents(players, llm)

    # 分配角色
    game_state.assign_roles(role_map)

    # 构建图
    app = create_game_graph()

    # 初始状态：只保留 game_state + agents，彻底删除 public_memory
    initial_state = {
        "game_state": game_state,
        "agents": agents
    }

    # 运行游戏
    print("🎮 游戏开始！")
    for s in app.stream(initial_state):
        if "__end__" not in s:
            print(f"→ 执行节点：{list(s.keys())[0]}")

    # 结束
    winner = game_state.get_winner()
    print(f"\n🏆 游戏结束！获胜方：{winner}")


if __name__ == "__main__":
    main()
