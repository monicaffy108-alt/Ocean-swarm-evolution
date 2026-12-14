from __future__ import annotations

import json
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any


class DifficultyLevel(str, Enum):
    """难度等级"""
    BEGINNER = "beginner"
    INTERMEDIATE = "intermediate"
    HARD = "hard"
    EXPERT = "expert"
    ULTIMATE = "ultimate"


DIFFICULTY_LABELS: dict[DifficultyLevel, str] = {
    DifficultyLevel.BEGINNER: "简单",
    DifficultyLevel.INTERMEDIATE: "中等",
    DifficultyLevel.HARD: "困难",
    DifficultyLevel.EXPERT: "专家",
    DifficultyLevel.ULTIMATE: "终极",
}


class UnlockConditionType(str, Enum):
    """解锁条件类型"""
    DEFAULT = "default"
    PASS_LEVEL = "pass_level"
    SCORE_THRESHOLD = "score_threshold"


@dataclass
class UnlockCondition:
    """解锁条件"""
    type: UnlockConditionType
    required_level_id: str = ""
    required_score: int = 0

    def is_met(self, completed_levels: set[str], high_scores: dict[str, int]) -> bool:
        if self.type == UnlockConditionType.DEFAULT:
            return True
        if self.type == UnlockConditionType.PASS_LEVEL:
            return self.required_level_id in completed_levels
        if self.type == UnlockConditionType.SCORE_THRESHOLD:
            return high_scores.get(self.required_level_id, 0) >= self.required_score
        return False

    def description(self, high_scores: dict[str, int]) -> str:
        if self.type == UnlockConditionType.DEFAULT:
            return "默认解锁"
        if self.type == UnlockConditionType.PASS_LEVEL:
            return f"通过关卡 {self.required_level_id}"
        if self.type == UnlockConditionType.SCORE_THRESHOLD:
            current = high_scores.get(self.required_level_id, 0)
            return f"关卡 {self.required_level_id} 得分 >= {self.required_score} (当前: {current})"
        return "未知条件"


@dataclass
class RefillEvent:
    """垃圾补充事件"""
    at_elapsed_s: float
    per_type_count: int


@dataclass
class LevelConfig:
    """关卡配置"""
    level_id: str
    name: str
    difficulty: DifficultyLevel
    description: str
    island_count: int
    whirlpool_count: int
    initial_trash_per_type: int
    refill_events: list[RefillEvent]
    duration_s: float
    unlock_condition: UnlockCondition
    map_file: str = "blue_cycle.json"
    powerups_enabled: bool = True

    @property
    def difficulty_label(self) -> str:
        return DIFFICULTY_LABELS.get(self.difficulty, self.difficulty.value)


def _default_levels() -> list[LevelConfig]:
    """创建默认的5个关卡配置"""
    return [
        LevelConfig(
            level_id="beginner_bay",
            name="入门海湾",
            difficulty=DifficultyLevel.BEGINNER,
            description="平缓的起步场地，适合新手",
            island_count=2,
            whirlpool_count=1,
            initial_trash_per_type=2,  # 开局6件 (3种 * 2)
            refill_events=[],
            duration_s=120.0,
            unlock_condition=UnlockCondition(type=UnlockConditionType.DEFAULT),
            powerups_enabled=False,
        ),
        LevelConfig(
            level_id="blue_cycle",
            name="蓝色循环",
            difficulty=DifficultyLevel.INTERMEDIATE,
            description="经典比赛场地，平衡的挑战",
            island_count=4,
            whirlpool_count=1,
            initial_trash_per_type=2,  # 开局6件
            refill_events=[
                RefillEvent(at_elapsed_s=40.0, per_type_count=1),  # 40秒补3件
            ],
            duration_s=100.0,
            unlock_condition=UnlockCondition(
                type=UnlockConditionType.PASS_LEVEL,
                required_level_id="beginner_bay",
            ),
            powerups_enabled=True,
        ),
        LevelConfig(
            level_id="maze_archipelago",
            name="迷宫群岛",
            difficulty=DifficultyLevel.HARD,
            description="众多岛屿形成迷宫般的航道",
            island_count=6,
            whirlpool_count=1,
            initial_trash_per_type=3,  # 开局约8-9件
            refill_events=[
                RefillEvent(at_elapsed_s=30.0, per_type_count=1),  # 30秒补
                RefillEvent(at_elapsed_s=60.0, per_type_count=1),  # 60秒补
            ],
            duration_s=120.0,
            unlock_condition=UnlockCondition(
                type=UnlockConditionType.SCORE_THRESHOLD,
                required_level_id="blue_cycle",
                required_score=20,
            ),
            powerups_enabled=True,
        ),
        LevelConfig(
            level_id="double_whirlpool",
            name="双漩风暴",
            difficulty=DifficultyLevel.EXPERT,
            description="两个漩涡的危险海域",
            island_count=4,
            whirlpool_count=2,
            initial_trash_per_type=3,  # 开局约8-9件
            refill_events=[
                RefillEvent(at_elapsed_s=35.0, per_type_count=1),  # 35秒补
                RefillEvent(at_elapsed_s=70.0, per_type_count=1),  # 70秒补
            ],
            duration_s=100.0,
            unlock_condition=UnlockCondition(
                type=UnlockConditionType.SCORE_THRESHOLD,
                required_level_id="maze_archipelago",
                required_score=30,
            ),
            powerups_enabled=True,
        ),
        LevelConfig(
            level_id="deep_sea_boss",
            name="深海巨兽",
            difficulty=DifficultyLevel.ULTIMATE,
            description="大型垃圾需要策略性推送",
            island_count=5,
            whirlpool_count=1,
            initial_trash_per_type=2,  # 开局5件左右（含大型垃圾）
            refill_events=[
                RefillEvent(at_elapsed_s=45.0, per_type_count=1),  # 45秒补3件
            ],
            duration_s=150.0,
            unlock_condition=UnlockCondition(
                type=UnlockConditionType.SCORE_THRESHOLD,
                required_level_id="double_whirlpool",
                required_score=40,
            ),
            powerups_enabled=True,
        ),
    ]


class LevelManager:
    """关卡管理器"""

    def __init__(self, config: Any) -> None:
        self._config = config
        levels_config = getattr(config, "levels", None)

        # 加载关卡配置
        self.levels: list[LevelConfig] = _default_levels()

        # 解锁状态
        self.unlocked_levels: set[str] = set()
        self._completed_levels: set[str] = set()
        self.high_scores: dict[str, int] = {}

        # 当前关卡
        self._current_level_index = 0
        self._current_level_id = "beginner_bay"

        # 初始化默认解锁的关卡
        self._init_unlocked_levels()

        # 尝试从配置中加载已保存的进度
        self._load_progress()

    def _init_unlocked_levels(self) -> None:
        """初始化默认解锁的关卡"""
        for level in self.levels:
            if level.unlock_condition.is_met(self._completed_levels, self.high_scores):
                self.unlocked_levels.add(level.level_id)

    def _load_progress(self) -> None:
        """尝试从配置中加载进度"""
        # 可以从配置文件或环境变量加载，这里先初始化
        pass

    def save_progress(self) -> None:
        """保存进度（预留接口）"""
        pass

    def get_current_level(self) -> LevelConfig:
        """获取当前关卡配置"""
        for level in self.levels:
            if level.level_id == self._current_level_id:
                return level
        return self.levels[0]

    @property
    def current_level_id(self) -> str:
        return self._current_level_id

    @property
    def current_level_index(self) -> int:
        for i, level in enumerate(self.levels):
            if level.level_id == self._current_level_id:
                return i
        return 0

    def select_level(self, level_id: str) -> bool:
        """
        选择关卡
        返回是否成功选择（需要关卡已解锁）
        """
        if level_id not in self.unlocked_levels:
            return False

        for level in self.levels:
            if level.level_id == level_id:
                self._current_level_id = level_id
                return True
        return False

    def select_level_by_index(self, index: int) -> bool:
        """按索引选择关卡"""
        if 0 <= index < len(self.levels):
            return self.select_level(self.levels[index].level_id)
        return False

    def complete_level(self, score: int) -> bool:
        """
        完成当前关卡，更新进度
        返回是否解锁了新关卡
        """
        level = self.get_current_level()

        # 标记为已完成
        self._completed_levels.add(level.level_id)

        # 更新最高分
        if score > self.high_scores.get(level.level_id, 0):
            self.high_scores[level.level_id] = score

        # 检查是否解锁了新关卡
        newly_unlocked = False
        for lvl in self.levels:
            if lvl.level_id not in self.unlocked_levels:
                if lvl.unlock_condition.is_met(self._completed_levels, self.high_scores):
                    self.unlocked_levels.add(lvl.level_id)
                    newly_unlocked = True

        return newly_unlocked

    def is_level_unlocked(self, level_id: str) -> bool:
        """检查关卡是否已解锁"""
        return level_id in self.unlocked_levels

    def get_level_by_id(self, level_id: str) -> LevelConfig | None:
        """根据ID获取关卡配置"""
        for level in self.levels:
            if level.level_id == level_id:
                return level
        return None

    def get_levels_info(self) -> list[dict[str, Any]]:
        """
        获取所有关卡信息（给前端用）
        包含解锁状态、最高分等
        """
        result = []
        for i, level in enumerate(self.levels):
            result.append({
                "index": i,
                "level_id": level.level_id,
                "name": level.name,
                "difficulty": level.difficulty.value,
                "difficulty_label": level.difficulty_label,
                "description": level.description,
                "island_count": level.island_count,
                "whirlpool_count": level.whirlpool_count,
                "duration_s": level.duration_s,
                "unlocked": level.level_id in self.unlocked_levels,
                "completed": level.level_id in self._completed_levels,
                "high_score": self.high_scores.get(level.level_id, 0),
                "unlock_condition": level.unlock_condition.description(self.high_scores),
                "is_current": level.level_id == self._current_level_id,
                "powerups_enabled": level.powerups_enabled,
            })
        return result

    def apply_level_to_game_config(self, game_config: Any, arena_config: Any) -> None:
        """
        将当前关卡设置应用到游戏配置
        注意：这会修改传入的配置对象
        """
        level = self.get_current_level()

        # 设置比赛时长
        game_config.duration_s = level.duration_s

        # 设置初始垃圾数量
        game_config.initial_per_type = level.initial_trash_per_type

        # 设置补充事件（通过修改配置的时间点）
        if level.refill_events:
            first_refill = level.refill_events[0]
            game_config.spawn_40s_at_elapsed = first_refill.at_elapsed_s
            game_config.refill_per_type = first_refill.per_type_count

            if len(level.refill_events) > 1:
                second_refill = level.refill_events[1]
                game_config.spawn_70s_at_elapsed = second_refill.at_elapsed_s
                game_config.extra_refill_enabled = True
                game_config.min_trash_for_70s_refill = 0
            else:
                game_config.extra_refill_enabled = False
        else:
            game_config.extra_refill_enabled = False

    def reset_progress(self) -> None:
        """重置所有进度"""
        self._completed_levels.clear()
        self.high_scores.clear()
        self.unlocked_levels.clear()
        self._current_level_id = "beginner_bay"
        self._init_unlocked_levels()

    @property
    def completed_levels(self) -> set[str]:
        return set(self._completed_levels)

    def to_dict(self) -> dict[str, Any]:
        """序列化为字典"""
        level = self.get_current_level()
        return {
            "current_level": {
                "level_id": level.level_id,
                "name": level.name,
                "difficulty": level.difficulty.value,
                "difficulty_label": level.difficulty_label,
                "description": level.description,
                "duration_s": level.duration_s,
                "powerups_enabled": level.powerups_enabled,
            },
            "levels": self.get_levels_info(),
        }
