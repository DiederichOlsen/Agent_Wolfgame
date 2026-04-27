# core/constants.py
from enum import Enum


#  游戏阶段
class GamePhase(Enum):
    NIGHT = "night"
    DAY_SPEAK = "day_speak"
    DAY_VOTE = "day_vote"
    RESOLVE = "resolve"
    GAME_OVER = "game_over"
