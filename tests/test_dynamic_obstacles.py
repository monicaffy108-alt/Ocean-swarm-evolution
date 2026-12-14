"""动态障碍物系统单元测试"""

import math
import pytest

from ose.game.dynamic_obstacles import (
    DynamicObstacle,
    DynamicObstacleManager,
    DynamicObstacleType,
    OBSTACLE_META,
)


class TestDynamicObstacleType:
    """障碍物类型枚举测试"""

    def test_enum_values(self):
        """枚举值正确"""
        assert DynamicObstacleType.TRASH_ISLAND.value == "trash_island"
        assert DynamicObstacleType.WHIRLPOOL.value == "whirlpool"
        assert DynamicObstacleType.OCEAN_CURRENT.value == "ocean_current"

    def test_meta_exists_for_all_types(self):
        """所有类型都有元数据"""
        for obs_type in DynamicObstacleType:
            assert obs_type in OBSTACLE_META
            meta = OBSTACLE_META[obs_type]
            assert "name" in meta
            assert "icon" in meta
            assert "color" in meta


class TestDynamicObstacle:
    """DynamicObstacle 类测试"""

    def test_create_trash_island(self):
        """创建漂浮垃圾岛障碍物"""
        obs = DynamicObstacle(
            uid="obs_1",
            obstacle_type=DynamicObstacleType.TRASH_ISLAND,
            x=0.5,
            y=0.3,
            radius=0.05,
            velocity_x=0.01,
            velocity_y=0.0,
        )
        assert obs.uid == "obs_1"
        assert obs.obstacle_type == DynamicObstacleType.TRASH_ISLAND
        assert obs.x == 0.5
        assert obs.y == 0.3
        assert obs.radius == 0.05
        assert obs.velocity_x == 0.01
        assert obs.velocity_y == 0.0

    def test_default_radius(self):
        """默认半径"""
        obs = DynamicObstacle(
            uid="test",
            obstacle_type=DynamicObstacleType.TRASH_ISLAND,
            x=0.5, y=0.5,
        )
        assert obs.radius == 0.08

    def test_meta_properties(self):
        """元数据属性"""
        obs = DynamicObstacle(
            uid="test",
            obstacle_type=DynamicObstacleType.TRASH_ISLAND,
            x=0.5, y=0.5,
        )
        assert obs.name == OBSTACLE_META[DynamicObstacleType.TRASH_ISLAND]["name"]
        assert obs.icon == OBSTACLE_META[DynamicObstacleType.TRASH_ISLAND]["icon"]
        assert obs.color == OBSTACLE_META[DynamicObstacleType.TRASH_ISLAND]["color"]

    def test_distance_to(self):
        """距离计算"""
        obs = DynamicObstacle(
            uid="test",
            obstacle_type=DynamicObstacleType.TRASH_ISLAND,
            x=0.0, y=0.0, radius=0.05,
        )
        assert abs(obs.distance_to(3.0, 4.0) - 5.0) < 0.001

    def test_overlaps_true(self):
        """重叠检测 - 重叠"""
        obs = DynamicObstacle(
            uid="test",
            obstacle_type=DynamicObstacleType.TRASH_ISLAND,
            x=0.5, y=0.5, radius=0.1,
        )
        assert obs.overlaps(0.5, 0.5, 0.02) is True

    def test_overlaps_false(self):
        """重叠检测 - 不重叠"""
        obs = DynamicObstacle(
            uid="test",
            obstacle_type=DynamicObstacleType.TRASH_ISLAND,
            x=0.5, y=0.5, radius=0.1,
        )
        assert obs.overlaps(0.9, 0.9, 0.02) is False

    def test_overlaps_edge(self):
        """重叠检测 - 边缘接触"""
        obs = DynamicObstacle(
            uid="test",
            obstacle_type=DynamicObstacleType.TRASH_ISLAND,
            x=0.5, y=0.5, radius=0.1,
        )
        # 刚好接触
        assert obs.overlaps(0.5 + 0.12, 0.5, 0.02) is True

    def test_path_points_default_empty(self):
        """默认路径点为空"""
        obs = DynamicObstacle(
            uid="test",
            obstacle_type=DynamicObstacleType.TRASH_ISLAND,
            x=0.5, y=0.5,
        )
        assert obs.path_points == []
        assert obs.current_path_index == 0

    def test_whirlpool_with_path(self):
        """带路径的漩涡"""
        path = [(0.3, 0.7), (0.7, 0.7), (0.7, 0.3)]
        obs = DynamicObstacle(
            uid="wp",
            obstacle_type=DynamicObstacleType.WHIRLPOOL,
            x=0.3, y=0.7,
            path_points=path,
            patrol_speed=0.1,
        )
        assert len(obs.path_points) == 3
        assert obs.patrol_speed == 0.1


class TestDynamicObstacleManager:
    """DynamicObstacleManager 类测试"""

    def test_empty_manager(self):
        """空管理器"""
        mgr = DynamicObstacleManager()
        assert mgr.obstacle_count == 0
        assert len(mgr.get_obstacles()) == 0
        assert mgr.enabled is False

    def test_set_enabled(self):
        """启用/禁用"""
        mgr = DynamicObstacleManager()
        assert mgr.enabled is False
        mgr.set_enabled(True)
        assert mgr.enabled is True
        mgr.set_enabled(False)
        assert mgr.enabled is False

    def test_add_obstacle(self):
        """添加障碍物"""
        mgr = DynamicObstacleManager()
        mgr.set_enabled(True)
        obs = mgr.add_obstacle(
            obstacle_type=DynamicObstacleType.TRASH_ISLAND,
            x=0.5, y=0.5,
        )
        assert mgr.obstacle_count == 1
        assert obs.uid.startswith("DO")
        assert obs.obstacle_type == DynamicObstacleType.TRASH_ISLAND

    def test_add_multiple_obstacles(self):
        """添加多个障碍物"""
        mgr = DynamicObstacleManager()
        mgr.set_enabled(True)
        for i in range(5):
            mgr.add_obstacle(
                obstacle_type=DynamicObstacleType.TRASH_ISLAND,
                x=0.1 * i, y=0.5,
            )
        assert mgr.obstacle_count == 5

    def test_remove_obstacle(self):
        """移除障碍物"""
        mgr = DynamicObstacleManager()
        mgr.set_enabled(True)
        obs = mgr.add_obstacle(
            obstacle_type=DynamicObstacleType.TRASH_ISLAND,
            x=0.5, y=0.5,
        )
        assert mgr.obstacle_count == 1
        result = mgr.remove_obstacle(obs.uid)
        assert result is True
        assert mgr.obstacle_count == 0

    def test_remove_nonexistent(self):
        """移除不存在的障碍物"""
        mgr = DynamicObstacleManager()
        result = mgr.remove_obstacle("nonexistent")
        assert result is False

    def test_clear(self):
        """清空所有障碍物"""
        mgr = DynamicObstacleManager()
        mgr.set_enabled(True)
        for i in range(3):
            mgr.add_obstacle(
                obstacle_type=DynamicObstacleType.TRASH_ISLAND,
                x=0.1 * i, y=0.5,
            )
        assert mgr.obstacle_count == 3
        mgr.clear()
        assert mgr.obstacle_count == 0

    def test_update_disabled_does_nothing(self):
        """禁用时 update 不做任何事"""
        mgr = DynamicObstacleManager()
        # 禁用状态，添加一个障碍物（直接操作内部）
        obs = mgr.add_obstacle(
            obstacle_type=DynamicObstacleType.TRASH_ISLAND,
            x=0.5, y=0.5,
            velocity_x=0.1, velocity_y=0.0,
        )
        initial_x = obs.x
        mgr.set_enabled(False)
        mgr.update(1.0)
        # 禁用时不更新
        assert obs.x == initial_x

    def test_update_moves_drifting_obstacle(self):
        """启用时更新会移动漂移型障碍物"""
        mgr = DynamicObstacleManager()
        mgr.set_enabled(True)
        obs = mgr.add_obstacle(
            obstacle_type=DynamicObstacleType.TRASH_ISLAND,
            x=0.5, y=0.5, radius=0.03,
            velocity_x=0.02, velocity_y=0.01,
        )
        initial_x = obs.x
        initial_y = obs.y

        mgr.update(1.0)

        assert obs.x == pytest.approx(initial_x + 0.02, abs=0.001)
        assert obs.y == pytest.approx(initial_y + 0.01, abs=0.001)

    def test_update_with_dt(self):
        """不同 dt 值"""
        mgr = DynamicObstacleManager()
        mgr.set_enabled(True)
        obs = mgr.add_obstacle(
            obstacle_type=DynamicObstacleType.TRASH_ISLAND,
            x=0.1, y=0.5, radius=0.01,
            velocity_x=0.1, velocity_y=0.0,
        )

        mgr.update(0.5)
        assert obs.x == pytest.approx(0.15, abs=0.001)

        mgr.update(0.5)
        assert obs.x == pytest.approx(0.2, abs=0.001)

    def test_patrolling_obstacle(self):
        """巡逻型障碍物沿路径移动"""
        mgr = DynamicObstacleManager()
        mgr.set_enabled(True)
        path = [(0.1, 0.5), (0.9, 0.5)]
        # 起点不在路径点上，确保第一次 update 就开始移动
        obs = mgr.add_obstacle(
            obstacle_type=DynamicObstacleType.WHIRLPOOL,
            x=0.15, y=0.5, radius=0.02,
            path_points=path,
            patrol_speed=0.2,
        )
        # 初始位置在第一个路径点附近，朝向第一个点移动
        initial_x = obs.x
        mgr.update(0.5)
        # 障碍物应该向第一个路径点 (0.1, 0.5) 移动
        assert obs.x < initial_x
        # 移动了 0.5 秒 * 0.2 m/s = 0.1 米
        # 从 0.15 向 0.1 移动，大约到达 0.05 处，但先到达 0.1 后继续向 0.9 移动
        # 实际路径：先到 0.1（距离 0.05，需 0.25s），然后向 0.9 移动 0.25s * 0.2 = 0.05m → 0.15
        # 所以大约回到 0.15 附近
        assert 0.1 <= obs.x <= 0.2

        # 继续移动 2 秒
        mgr.update(2.0)
        # 应该已经经过第一个点并向第二个点移动了
        assert obs.x > 0.3
        assert obs.y == pytest.approx(0.5, abs=0.01)

    def test_patrol_loops(self):
        """巡逻路径循环"""
        mgr = DynamicObstacleManager()
        mgr.set_enabled(True)
        path = [(0.1, 0.5), (0.3, 0.5)]
        # 起点不在路径点上
        obs = mgr.add_obstacle(
            obstacle_type=DynamicObstacleType.WHIRLPOOL,
            x=0.15, y=0.5, radius=0.01,
            path_points=path,
            patrol_speed=0.1,
        )

        # 第一次移动：向第一个点 (0.1, 0.5) 靠近
        initial_x = obs.x
        mgr.update(0.3)
        assert obs.x < initial_x  # 向左移动

        # 走完全程（从0.1到0.3 = 0.2m，需2秒），加上之前的时间
        mgr.update(3.0)
        # 应该已经经过终点并循环回起点方向
        # 总移动距离足够覆盖多个来回
        assert obs.x >= 0.1  # 还在路径范围内

        # 再更新一段时间，验证循环运动（位置在路径两端之间）
        mgr.update(2.0)
        assert 0.1 <= obs.x <= 0.3

    def test_check_collision(self):
        """碰撞检测"""
        mgr = DynamicObstacleManager()
        mgr.set_enabled(True)
        mgr.add_obstacle(
            obstacle_type=DynamicObstacleType.TRASH_ISLAND,
            x=0.5, y=0.5, radius=0.1,
        )

        # 在范围内
        collisions = mgr.check_collision(0.5, 0.5, 0.02)
        assert len(collisions) == 1

        # 在范围外
        collisions = mgr.check_collision(0.9, 0.9, 0.02)
        assert len(collisions) == 0

    def test_get_obstacles_by_type(self):
        """按类型获取障碍物"""
        mgr = DynamicObstacleManager()
        mgr.set_enabled(True)
        mgr.add_obstacle(
            obstacle_type=DynamicObstacleType.TRASH_ISLAND,
            x=0.3, y=0.3,
        )
        mgr.add_obstacle(
            obstacle_type=DynamicObstacleType.TRASH_ISLAND,
            x=0.7, y=0.7,
        )
        mgr.add_obstacle(
            obstacle_type=DynamicObstacleType.WHIRLPOOL,
            x=0.5, y=0.5,
        )

        trash_islands = mgr.get_obstacles_by_type(DynamicObstacleType.TRASH_ISLAND)
        assert len(trash_islands) == 2

        whirlpools = mgr.get_obstacles_by_type(DynamicObstacleType.WHIRLPOOL)
        assert len(whirlpools) == 1

    def test_get_slow_multiplier_no_collision(self):
        """无碰撞时减速倍率为 1.0"""
        mgr = DynamicObstacleManager()
        mgr.set_enabled(True)
        mgr.add_obstacle(
            obstacle_type=DynamicObstacleType.TRASH_ISLAND,
            x=0.5, y=0.5, radius=0.1,
        )
        mult = mgr.get_slow_multiplier(0.9, 0.9, 0.02)
        assert mult == 1.0

    def test_get_slow_multiplier_with_collision(self):
        """碰撞时减速倍率小于 1.0"""
        mgr = DynamicObstacleManager()
        mgr.set_enabled(True)
        mgr.add_obstacle(
            obstacle_type=DynamicObstacleType.TRASH_ISLAND,
            x=0.5, y=0.5, radius=0.1,
        )
        mult = mgr.get_slow_multiplier(0.5, 0.5, 0.02)
        assert mult < 1.0

    def test_disable_clears_obstacles(self):
        """禁用时清空障碍物"""
        mgr = DynamicObstacleManager()
        mgr.set_enabled(True)
        mgr.add_obstacle(
            obstacle_type=DynamicObstacleType.TRASH_ISLAND,
            x=0.5, y=0.5,
        )
        assert mgr.obstacle_count == 1
        mgr.set_enabled(False)
        assert mgr.obstacle_count == 0
