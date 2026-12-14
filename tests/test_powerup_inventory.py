"""道具库存系统单元测试"""

import time
import pytest
from types import SimpleNamespace

from ose.game.powerups import (
    PowerupType,
    Powerup,
    ActivePowerup,
    PowerupManager,
    POWERUP_CONFIGS,
)


def _make_config(
    enabled=True,
    inventory_mode=False,
    max_inventory_size=3,
    use_cooldown_s=2.0,
    max_powerups=3,
):
    """创建模拟配置对象"""
    powerups_cfg = SimpleNamespace(
        enabled=enabled,
        inventory_mode=inventory_mode,
        max_inventory_size=max_inventory_size,
        use_cooldown_s=use_cooldown_s,
        max_powerups=max_powerups,
        spawn_interval_min=8.0,
        spawn_interval_max=15.0,
        rare_chance=0.1,
        pickup_radius_m=0.08,
    )
    return SimpleNamespace(powerups=powerups_cfg)


class TestPowerupType:
    """PowerupType 枚举测试"""

    def test_enum_values(self):
        """枚举值正确"""
        assert PowerupType.SPEED_BOOST.value == "speed_boost"
        assert PowerupType.SHIELD.value == "shield"
        assert PowerupType.MAGNET.value == "magnet"
        assert PowerupType.SLOW_AURA.value == "slow_aura"
        assert PowerupType.TIME_FREEZE.value == "time_freeze"

    def test_configs_exist_for_all_types(self):
        """所有类型都有配置"""
        for pt in PowerupType:
            assert pt in POWERUP_CONFIGS
            cfg = POWERUP_CONFIGS[pt]
            assert "duration" in cfg
            assert "color" in cfg
            assert "icon" in cfg
            assert "name" in cfg


class TestPowerup:
    """Powerup 类测试"""

    def test_create_powerup(self):
        """创建场上道具"""
        p = Powerup(
            uid="pu1",
            type=PowerupType.SPEED_BOOST,
            x=0.5, y=0.5,
            spawn_time=100.0,
            duration=30.0,
        )
        assert p.uid == "pu1"
        assert p.type == PowerupType.SPEED_BOOST
        assert p.x == 0.5
        assert p.y == 0.5

    def test_config_property(self):
        """config 属性"""
        p = Powerup(
            uid="pu1",
            type=PowerupType.SHIELD,
            x=0.5, y=0.5,
            spawn_time=0.0,
            duration=10.0,
        )
        assert p.config == POWERUP_CONFIGS[PowerupType.SHIELD]


class TestActivePowerup:
    """ActivePowerup 类测试"""

    def test_create_active_powerup(self):
        """创建激活道具"""
        now = 100.0
        ap = ActivePowerup(
            type=PowerupType.SPEED_BOOST,
            activated_at=now,
            expires_at=now + 5.0,
            target_car_id="car1",
        )
        assert ap.type == PowerupType.SPEED_BOOST
        assert ap.target_car_id == "car1"

    def test_is_active(self):
        """激活状态检查"""
        now = 100.0
        ap = ActivePowerup(
            type=PowerupType.SPEED_BOOST,
            activated_at=now,
            expires_at=now + 5.0,
        )
        assert ap.is_active(now) is True
        assert ap.is_active(now + 4.9) is True
        assert ap.is_active(now + 5.0) is False
        assert ap.is_active(now + 10.0) is False

    def test_remaining_s(self):
        """剩余时间"""
        now = 100.0
        ap = ActivePowerup(
            type=PowerupType.SPEED_BOOST,
            activated_at=now,
            expires_at=now + 5.0,
        )
        assert ap.remaining_s(now) == pytest.approx(5.0)
        assert ap.remaining_s(now + 2.0) == pytest.approx(3.0)
        assert ap.remaining_s(now + 6.0) == 0.0


class TestPowerupManagerInventoryMode:
    """库存模式下的 PowerupManager 测试"""

    def test_inventory_mode_disabled_by_default(self):
        """默认库存模式关闭"""
        config = _make_config(inventory_mode=False)
        mgr = PowerupManager(config)
        assert mgr.inventory_mode is False

    def test_inventory_mode_enabled(self):
        """库存模式开启"""
        config = _make_config(inventory_mode=True)
        mgr = PowerupManager(config)
        assert mgr.inventory_mode is True

    def test_set_inventory_mode(self):
        """切换库存模式"""
        config = _make_config(inventory_mode=False)
        mgr = PowerupManager(config)
        assert mgr.inventory_mode is False
        mgr.set_inventory_mode(True)
        assert mgr.inventory_mode is True
        mgr.set_inventory_mode(False)
        assert mgr.inventory_mode is False

    def test_empty_inventory(self):
        """空库存"""
        config = _make_config(inventory_mode=True)
        mgr = PowerupManager(config)
        inv = mgr.get_inventory("car1")
        assert len(inv) == 0

    def test_add_to_inventory(self):
        """添加道具到库存"""
        config = _make_config(inventory_mode=True, max_inventory_size=3)
        mgr = PowerupManager(config)
        result = mgr.add_to_inventory("car1", PowerupType.SPEED_BOOST)
        assert result is True
        inv = mgr.get_inventory("car1")
        assert len(inv) == 1
        assert inv[0] == PowerupType.SPEED_BOOST

    def test_add_multiple_to_inventory(self):
        """添加多个道具"""
        config = _make_config(inventory_mode=True, max_inventory_size=3)
        mgr = PowerupManager(config)
        mgr.add_to_inventory("car1", PowerupType.SPEED_BOOST)
        mgr.add_to_inventory("car1", PowerupType.SHIELD)
        mgr.add_to_inventory("car1", PowerupType.MAGNET)
        inv = mgr.get_inventory("car1")
        assert len(inv) == 3

    def test_add_to_full_inventory(self):
        """库存满时添加失败"""
        config = _make_config(inventory_mode=True, max_inventory_size=2)
        mgr = PowerupManager(config)
        mgr.add_to_inventory("car1", PowerupType.SPEED_BOOST)
        mgr.add_to_inventory("car1", PowerupType.SHIELD)
        result = mgr.add_to_inventory("car1", PowerupType.MAGNET)
        assert result is False
        inv = mgr.get_inventory("car1")
        assert len(inv) == 2

    def test_use_powerup_from_slot(self):
        """使用指定槽位的道具"""
        config = _make_config(inventory_mode=True, use_cooldown_s=0.0)
        mgr = PowerupManager(config)
        now = 100.0
        mgr.add_to_inventory("car1", PowerupType.SPEED_BOOST)
        mgr.add_to_inventory("car1", PowerupType.SHIELD)

        result = mgr.use_powerup_from_slot("car1", 0, now=now)
        assert result is True
        inv = mgr.get_inventory("car1")
        assert len(inv) == 1
        assert inv[0] == PowerupType.SHIELD

    def test_use_empty_slot(self):
        """使用空槽位失败"""
        config = _make_config(inventory_mode=True)
        mgr = PowerupManager(config)
        result = mgr.use_powerup_from_slot("car1", 0, now=100.0)
        assert result is False

    def test_use_invalid_slot(self):
        """使用无效索引"""
        config = _make_config(inventory_mode=True, use_cooldown_s=0.0)
        mgr = PowerupManager(config)
        mgr.add_to_inventory("car1", PowerupType.SPEED_BOOST)
        assert mgr.use_powerup_from_slot("car1", 5, now=100.0) is False
        assert mgr.use_powerup_from_slot("car1", -1, now=100.0) is False

    def test_use_cooldown(self):
        """使用冷却"""
        config = _make_config(inventory_mode=True, use_cooldown_s=2.0)
        mgr = PowerupManager(config)
        now = 100.0
        mgr.add_to_inventory("car1", PowerupType.SPEED_BOOST)
        mgr.add_to_inventory("car1", PowerupType.SHIELD)

        # 第一次使用成功
        assert mgr.use_powerup_from_slot("car1", 0, now=now) is True
        # 冷却中使用失败
        assert mgr.use_powerup_from_slot("car1", 0, now=now + 0.5) is False
        # 冷却结束后使用成功
        assert mgr.use_powerup_from_slot("car1", 0, now=now + 2.0) is True

    def test_get_use_cooldown_remaining(self):
        """获取剩余冷却时间"""
        config = _make_config(inventory_mode=True, use_cooldown_s=3.0)
        mgr = PowerupManager(config)
        now = 100.0
        mgr.add_to_inventory("car1", PowerupType.SPEED_BOOST)
        mgr.add_to_inventory("car1", PowerupType.SHIELD)

        # 未使用时冷却为 0
        assert mgr.get_use_cooldown_remaining("car1", now) == 0.0

        # 使用后冷却满
        mgr.use_powerup_from_slot("car1", 0, now=now)
        assert mgr.get_use_cooldown_remaining("car1", now) == pytest.approx(3.0)

        # 时间流逝
        assert mgr.get_use_cooldown_remaining("car1", now + 1.0) == pytest.approx(2.0)
        assert mgr.get_use_cooldown_remaining("car1", now + 3.0) == 0.0

    def test_can_use_powerup(self):
        """能否使用道具检查"""
        config = _make_config(inventory_mode=True, use_cooldown_s=2.0)
        mgr = PowerupManager(config)
        now = 100.0

        # 没有道具
        assert mgr.can_use_powerup("car1", now) is False

        mgr.add_to_inventory("car1", PowerupType.SPEED_BOOST)
        assert mgr.can_use_powerup("car1", now) is True

        mgr.use_powerup_from_slot("car1", 0, now=now)
        assert mgr.can_use_powerup("car1", now + 0.5) is False
        assert mgr.can_use_powerup("car1", now + 2.0) is False  # 库存空了

    def test_use_next_powerup(self):
        """使用下一个道具"""
        config = _make_config(inventory_mode=True, use_cooldown_s=0.0)
        mgr = PowerupManager(config)
        mgr.add_to_inventory("car1", PowerupType.SPEED_BOOST)
        mgr.add_to_inventory("car1", PowerupType.SHIELD)

        assert mgr.use_next_powerup("car1", now=100.0) is True
        inv = mgr.get_inventory("car1")
        assert len(inv) == 1
        assert inv[0] == PowerupType.SHIELD

    def test_disable_inventory_clears(self):
        """关闭库存模式时清空库存"""
        config = _make_config(inventory_mode=True)
        mgr = PowerupManager(config)
        mgr.add_to_inventory("car1", PowerupType.SPEED_BOOST)
        assert len(mgr.get_inventory("car1")) == 1
        mgr.set_inventory_mode(False)
        assert len(mgr.get_inventory("car1")) == 0

    def test_multiple_cars_inventory(self):
        """多辆车各自独立的库存"""
        config = _make_config(inventory_mode=True, max_inventory_size=3)
        mgr = PowerupManager(config)
        mgr.add_to_inventory("car1", PowerupType.SPEED_BOOST)
        mgr.add_to_inventory("car2", PowerupType.SHIELD)
        mgr.add_to_inventory("car2", PowerupType.MAGNET)

        inv1 = mgr.get_inventory("car1")
        inv2 = mgr.get_inventory("car2")
        assert len(inv1) == 1
        assert len(inv2) == 2
        assert inv1[0] == PowerupType.SPEED_BOOST
        assert inv2[0] == PowerupType.SHIELD


class TestPowerupManagerEffects:
    """道具效果测试"""

    def test_has_shield(self):
        """护盾效果"""
        config = _make_config(enabled=True)
        mgr = PowerupManager(config)
        now = 100.0
        mgr.apply_powerup("car1", PowerupType.SHIELD, now=now)
        assert mgr.has_shield("car1", now) is True
        assert mgr.has_shield("car1", now + 7.9) is True
        assert mgr.has_shield("car1", now + 8.1) is False  # 护盾持续8秒

    def test_speed_multiplier_boost(self):
        """加速道具的速度倍率"""
        config = _make_config(enabled=True)
        mgr = PowerupManager(config)
        now = 100.0
        assert mgr.get_speed_multiplier("car1", now) == 1.0
        mgr.apply_powerup("car1", PowerupType.SPEED_BOOST, now=now)
        assert mgr.get_speed_multiplier("car1", now) == pytest.approx(1.5)

    def test_active_powerups_list(self):
        """激活道具列表"""
        config = _make_config(enabled=True)
        mgr = PowerupManager(config)
        now = 100.0
        mgr.apply_powerup("car1", PowerupType.SPEED_BOOST, now=now)
        mgr.apply_powerup("car1", PowerupType.SHIELD, now=now)
        active = mgr.get_active_powerups("car1")
        assert len(active) == 2

    def test_is_frozen(self):
        """时间冻结效果"""
        config = _make_config(enabled=True)
        mgr = PowerupManager(config)
        now = 100.0
        assert mgr.is_frozen("car1", now) is False
        mgr.apply_powerup("car1", PowerupType.TIME_FREEZE, now=now)
        # TIME_FREEZE 应用到自己身上时 target 是 caster
        # 被冻结的车 target 是 "frozen"
        # 所以这里 is_frozen 应该是 False（自己不会被自己冻结）
        assert mgr.is_frozen("car1", now) is False
