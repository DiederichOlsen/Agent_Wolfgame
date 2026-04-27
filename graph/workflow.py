# graph/workflow.py
"""
LangGraph 工作流（DAG）
流程：
START → night → night_resolve → day_speak → day_vote → vote_resolve → 循环 / END
"""
from langgraph.graph import StateGraph, END
from graph.nodes import (
    night_node,
    night_resolve_node,
    day_speak_node,
    day_vote_node,
    vote_resolve_node,
    should_continue_node
)


def create_game_graph():
    workflow = StateGraph(dict)

    # 节点注册
    workflow.add_node("night", night_node)
    workflow.add_node("night_resolve", night_resolve_node)
    workflow.add_node("day_speak", day_speak_node)
    workflow.add_node("day_vote", day_vote_node)
    workflow.add_node("vote_resolve", vote_resolve_node)

    # 入口
    workflow.set_entry_point("night")

    # 流程边
    workflow.add_edge("night", "night_resolve")
    workflow.add_edge("night_resolve", "day_speak")
    workflow.add_edge("day_speak", "day_vote")
    workflow.add_edge("day_vote", "vote_resolve")

    # 路由
    workflow.add_conditional_edges(
        "vote_resolve",
        should_continue_node,
        {
            "night": "night",
            "END": END
        }
    )

    return workflow.compile()