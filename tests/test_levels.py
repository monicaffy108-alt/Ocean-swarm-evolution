"""关卡系统测试"""
import pytest

from ose.config import load_config, LevelsConfig
from ose.game.levels import (
    LevelManager,
    LevelConfig,
    DifficultyLevel,
    UnlockCondition,
    UnlockConditionType,
    DIFFICULTY_LABELS,
    _default_levels,
)


@pytest.fixture
def cfg():
    c = load_config()
    c.levels = LevelsConfig(
        enabled=True,
        current_level_id="beginner_bay",
    )
    return c


@pytest.fixture
def lm(cfg):
    return LevelManager(cfg)


class TestDifficultyLevel:
    def test_all_difficulties_exist(self):
        assert DifficultyLevel.BEGINNER == "beginner"
        assert DifficultyLevel.INTERMEDIATE == "intermediate"
        assert DifficultyLevel.HARD == "hard"
        assert DifficultyLevel.EXPERT == "expert"
        assert DifficultyLevel.ULTIMATE == "ultimate"

    def test_difficulty_labels(self):
        for diff in DifficultyLevel:
            assert diff in DIFFICULTY_LABELS
            assert isinstance(DIFFICULTY_LABELS[diff], str)


class TestUnlockCondition:
    def test_default_unlock(self):
        cond = UnlockCondition(type=UnlockConditionType.DEFAULT)
        assert cond.is_met(set(), {}) is True

    def test_pass_level_unlock(self):
        cond = UnlockCondition(
            type=UnlockConditionType.PASS_LEVEL,
            required_level_id="level_1",
        )
        assert cond.is_met(set(), {}) is False
        assert cond.is_met({"level_1"}, {}) is True
        assert cond.is_met({"level_1", "level_2"}, {}) is True

    def test_score_threshold_unlock(self):
        cond = UnlockCondition(
            type=UnlockConditionType.SCORE_THRESHOLD,
            required_level_id="level_1",
            required_score=20,
        )
        assert cond.is_met(set(), {}) is False
        assert cond.is_met(set(), {"level_1": 10}) is False
        assert cond.is_met(set(), {"level_1": 20}) is True
        assert cond.is_met(set(), {"level_1": 30}) is True

    def test_description_default(self):
        cond = UnlockCondition(type=UnlockConditionType.DEFAULT)
        assert "默认" in cond.description({})

    def test_description_pass_level(self):
        cond = UnlockCondition(
            type=UnlockConditionType.PASS_LEVEL,
            required_level_id="beginner_bay",
        )
        desc = cond.description({})
        assert "beginner_bay" in desc

    def test_description_score_threshold(self):
        cond = UnlockCondition(
            type=UnlockConditionType.SCORE_THRESHOLD,
            required_level_id="blue_cycle",
            required_score=20,
        )
        desc = cond.description({"blue_cycle": 15})
        assert "20" in desc
        assert "15" in desc


class TestDefaultLevels:
    def test_five_default_levels(self):
        levels = _default_levels()
        assert len(levels) == 5

    def test_level_ids(self):
        levels = _default_levels()
        ids = [l.level_id for l in levels]
        assert "beginner_bay" in ids
        assert "blue_cycle" in ids
        assert "maze_archipelago" in ids
        assert "double_whirlpool" in ids
        assert "deep_sea_boss" in ids

    def test_level_1_beginner_bay(self):
        levels = _default_levels()
        lvl = levels[0]
        assert lvl.level_id == "beginner_bay"
        assert lvl.name == "入门海湾"
        assert lvl.difficulty == DifficultyLevel.BEGINNER
        assert lvl.island_count == 2
        assert lvl.whirlpool_count == 1
        assert lvl.duration_s == 120.0
        assert lvl.unlock_condition.type == UnlockConditionType.DEFAULT
        assert lvl.powerups_enabled is False

    def test_level_2_blue_cycle(self):
        levels = _default_levels()
        lvl = levels[1]
        assert lvl.level_id == "blue_cycle"
        assert lvl.name == "蓝色循环"
        assert lvl.difficulty == DifficultyLevel.INTERMEDIATE
        assert lvl.island_count == 4
        assert lvl.duration_s == 100.0
        assert lvl.unlock_condition.type == UnlockConditionType.PASS_LEVEL
        assert lvl.unlock_condition.required_level_id == "beginner_bay"

    def test_level_3_maze_archipelago(self):
        levels = _default_levels()
        lvl = levels[2]
        assert lvl.level_id == "maze_archipelago"
        assert lvl.difficulty == DifficultyLevel.HARD
        assert lvl.island_count == 6
        assert len(lvl.refill_events) == 2

    def test_level_4_double_whirlpool(self):
        levels = _default_levels()
        lvl = levels[3]
        assert lvl.level_id == "double_whirlpool"
        assert lvl.difficulty == DifficultyLevel.EXPERT
        assert lvl.whirlpool_count == 2

    def test_level_5_deep_sea_boss(self):
        levels = _default_levels()
        lvl = levels[4]
        assert lvl.level_id == "deep_sea_boss"
        assert lvl.difficulty == DifficultyLevel.ULTIMATE
        assert lvl.duration_s == 150.0

    def test_all_levels_have_valid_difficulty(self):
        levels = _default_levels()
        for lvl in levels:
            assert isinstance(lvl.difficulty, DifficultyLevel)
            assert lvl.difficulty_label == DIFFICULTY_LABELS[lvl.difficulty]


class TestLevelManager:
    def test_initial_state(self, lm):
        assert lm.current_level_id == "beginner_bay"
        assert lm.current_level_index == 0
        assert len(lm.levels) == 5

    def test_first_level_unlocked(self, lm):
        assert lm.is_level_unlocked("beginner_bay") is True

    def test_later_levels_locked(self, lm):
        assert lm.is_level_unlocked("blue_cycle") is False
        assert lm.is_level_unlocked("maze_archipelago") is False
        assert lm.is_level_unlocked("double_whirlpool") is False
        assert lm.is_level_unlocked("deep_sea_boss") is False

    def test_get_current_level(self, lm):
        lvl = lm.get_current_level()
        assert lvl.level_id == "beginner_bay"
        assert lvl.name == "入门海湾"

    def test_select_unlocked_level(self, lm):
        result = lm.select_level("beginner_bay")
        assert result is True
        assert lm.current_level_id == "beginner_bay"

    def test_select_locked_level_fails(self, lm):
        result = lm.select_level("blue_cycle")
        assert result is False
        assert lm.current_level_id == "beginner_bay"

    def test_select_nonexistent_level_fails(self, lm):
        result = lm.select_level("nonexistent")
        assert result is False

    def test_select_level_by_index(self, lm):
        assert lm.select_level_by_index(0) is True
        assert lm.current_level_index == 0

    def test_select_level_by_invalid_index(self, lm):
        assert lm.select_level_by_index(-1) is False
        assert lm.select_level_by_index(100) is False

    def test_get_level_by_id(self, lm):
        lvl = lm.get_level_by_id("beginner_bay")
        assert lvl is not None
        assert lvl.level_id == "beginner_bay"

        lvl = lm.get_level_by_id("nonexistent")
        assert lvl is None


class TestLevelProgression:
    def test_complete_level_1_unlocks_level_2(self, lm):
        # 初始状态：只有第一关解锁
        assert lm.is_level_unlocked("blue_cycle") is False
        # 完成第一关
        newly_unlocked = lm.complete_level(10)
        assert newly_unlocked is True
        assert lm.is_level_unlocked("blue_cycle") is True

    def test_complete_level_2_with_low_score_no_new_unlock(self, lm):
        # 先解锁第二关
        lm.complete_level(10)  # 完成第一关
        lm.select_level("blue_cycle")
        # 第二关得分不够（<20），不解锁第三关
        newly_unlocked = lm.complete_level(10)
        assert newly_unlocked is False
        assert lm.is_level_unlocked("maze_archipelago") is False

    def test_complete_level_2_with_high_score_unlocks_level_3(self, lm):
        # 先解锁第二关
        lm.complete_level(10)
        lm.select_level("blue_cycle")
        # 第二关得分 >= 20，解锁第三关
        newly_unlocked = lm.complete_level(25)
        assert newly_unlocked is True
        assert lm.is_level_unlocked("maze_archipelago") is True

    def test_high_score_updated(self, lm):
        lm.complete_level(10)
        assert lm.high_scores.get("beginner_bay", 0) == 10
        # 再次完成，更高分
        lm.complete_level(20)
        assert lm.high_scores.get("beginner_bay", 0) == 20

    def test_high_score_not_lowered(self, lm):
        lm.complete_level(20)
        assert lm.high_scores.get("beginner_bay", 0) == 20
        # 低分不更新
        lm.complete_level(10)
        assert lm.high_scores.get("beginner_bay", 0) == 20

    def test_full_progression(self, lm):
        # Level 1
        assert lm.select_level("beginner_bay") is True
        lm.complete_level(15)
        assert lm.is_level_unlocked("blue_cycle") is True

        # Level 2
        assert lm.select_level("blue_cycle") is True
        lm.complete_level(25)  # >= 20 解锁 Level 3
        assert lm.is_level_unlocked("maze_archipelago") is True

        # Level 3
        assert lm.select_level("maze_archipelago") is True
        lm.complete_level(35)  # >= 30 解锁 Level 4
        assert lm.is_level_unlocked("double_whirlpool") is True

        # Level 4
        assert lm.select_level("double_whirlpool") is True
        lm.complete_level(45)  # >= 40 解锁 Level 5
        assert lm.is_level_unlocked("deep_sea_boss") is True

        # Level 5
        assert lm.select_level("deep_sea_boss") is True


class TestLevelsInfo:
    def test_get_levels_info_structure(self, lm):
        info = lm.get_levels_info()
        assert isinstance(info, list)
        assert len(info) == 5

        for lvl_info in info:
            assert "index" in lvl_info
            assert "level_id" in lvl_info
            assert "name" in lvl_info
            assert "difficulty" in lvl_info
            assert "difficulty_label" in lvl_info
            assert "description" in lvl_info
            assert "unlocked" in lvl_info
            assert "completed" in lvl_info
            assert "high_score" in lvl_info
            assert "is_current" in lvl_info
            assert "powerups_enabled" in lvl_info

    def test_levels_info_first_level_unlocked(self, lm):
        info = lm.get_levels_info()
        assert info[0]["unlocked"] is True
        assert info[0]["is_current"] is True
        assert info[1]["unlocked"] is False

    def test_levels_info_after_completion(self, lm):
        lm.complete_level(15)
        info = lm.get_levels_info()
        assert info[0]["completed"] is True
        assert info[0]["high_score"] == 15
        assert info[1]["unlocked"] is True


class TestApplyLevelToGameConfig:
    def test_apply_beginner_bay(self, lm, cfg):
        lm.select_level("beginner_bay")
        level = lm.get_current_level()
        lm.apply_level_to_game_config(cfg.game, cfg.arena)
        assert cfg.game.duration_s == level.duration_s
        assert cfg.game.initial_per_type == level.initial_trash_per_type

    def test_apply_blue_cycle(self, lm, cfg):
        # 先解锁
        lm.complete_level(10)
        lm.select_level("blue_cycle")
        level = lm.get_current_level()
        lm.apply_level_to_game_config(cfg.game, cfg.arena)
        assert cfg.game.duration_s == level.duration_s
        assert cfg.game.initial_per_type == level.initial_trash_per_type
        # 有一次补充
        assert cfg.game.spawn_40s_at_elapsed == level.refill_events[0].at_elapsed_s


class TestLevelManagerReset:
    def test_reset_progress(self, lm):
        # 完成一些关卡
        lm.complete_level(15)
        lm.complete_level(25)  # 这还是第一关
        assert lm.is_level_unlocked("blue_cycle") is True
        assert len(lm.high_scores) > 0

        # 重置
        lm.reset_progress()

        # 回到初始状态
        assert lm.current_level_id == "beginner_bay"
        assert lm.is_level_unlocked("beginner_bay") is True
        assert lm.is_level_unlocked("blue_cycle") is False
        assert len(lm.high_scores) == 0
        assert len(lm.completed_levels) == 0


class TestLevelManagerToDict:
    def test_to_dict_structure(self, lm):
        result = lm.to_dict()
        assert "current_level" in result
        assert "levels" in result

        current = result["current_level"]
        assert "level_id" in current
        assert "name" in current
        assert "difficulty" in current
        assert "difficulty_label" in current
        assert "duration_s" in current

        levels = result["levels"]
        assert isinstance(levels, list)
        assert len(levels) == 5
