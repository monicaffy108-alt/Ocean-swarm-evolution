"""道具系统测试"""
import pytest
from unittest.mock import MagicMock

from ose.config import load_config, PowerupsConfig
from ose.game.powerups import (
    PowerupManager,
    PowerupType,
    Powerup,
    ActivePowerup,
    POWERUP_CONFIGS,
)


@pytest.fixture
def cfg():
    c = load_config()
    c.powerups = PowerupsConfig(
        enabled=True,
        max_powerups=3,
        spawn_interval_min=8.0,
        spawn_interval_max=15.0,
        rare_chance=0.1,
        pickup_radius_m=0.08,
    )
    return c


@pytest.fixture
def pm(cfg):
    return PowerupManager(cfg)


class TestPowerupType:
    def test_powerup_types_exist(self):
        assert PowerupType.SPEED_BOOST == "speed_boost"
        assert PowerupType.SHIELD == "shield"
        assert PowerupType.MAGNET == "magnet"
        assert PowerupType.SLOW_AURA == "slow_aura"
        assert PowerupType.TIME_FREEZE == "time_freeze"

    def test_powerup_configs_exist(self):
        for ptype in PowerupType:
            assert ptype in POWERUP_CONFIGS
            config = POWERUP_CONFIGS[ptype]
            assert "duration" in config
            assert "color" in config
            assert "icon" in config
            assert "name" in config


class TestPowerup:
    def test_powerup_creation(self):
        p = Powerup(
            uid="P1",
            type=PowerupType.SPEED_BOOST,
            x=0.5,
            y=0.4,
            spawn_time=100.0,
            duration=5.0,
        )
        assert p.uid == "P1"
        assert p.type == PowerupType.SPEED_BOOST
        assert p.x == 0.5
        assert p.y == 0.4
        assert p.config["duration"] == 5.0


class TestActivePowerup:
    def test_active_powerup_creation(self):
        ap = ActivePowerup(
            type=PowerupType.SHIELD,
            activated_at=100.0,
            expires_at=108.0,
        )
        assert ap.type == PowerupType.SHIELD
        assert ap.activated_at == 100.0
        assert ap.expires_at == 108.0

    def test_remaining_s(self):
        ap = ActivePowerup(
            type=PowerupType.SHIELD,
            activated_at=100.0,
            expires_at=108.0,
        )
        assert ap.remaining_s(100.0) == 8.0
        assert ap.remaining_s(104.0) == 4.0
        assert ap.remaining_s(108.0) == 0.0
        assert ap.remaining_s(110.0) == 0.0

    def test_is_active(self):
        ap = ActivePowerup(
            type=PowerupType.SHIELD,
            activated_at=100.0,
            expires_at=108.0,
        )
        assert ap.is_active(100.0) is True
        assert ap.is_active(104.0) is True
        assert ap.is_active(108.0) is False
        assert ap.is_active(110.0) is False


class TestPowerupManager:
    def test_initial_state(self, pm):
        assert pm.enabled is True
        assert len(pm.get_all_powerups()) == 0
        assert len(pm.get_all_active_powerups()) == 0

    def test_set_enabled(self, pm):
        pm.set_enabled(False)
        assert pm.enabled is False
        pm.set_enabled(True)
        assert pm.enabled is True

    def test_disable_clears_powerups(self, pm):
        # 手动添加一个道具
        pm._powerups["P1"] = Powerup(
            uid="P1", type=PowerupType.SPEED_BOOST, x=0.5, y=0.5,
            spawn_time=0, duration=5.0,
        )
        pm._active_powerups["A1"] = [
            ActivePowerup(type=PowerupType.SHIELD, activated_at=0, expires_at=10)
        ]
        pm.set_enabled(False)
        assert len(pm.get_all_powerups()) == 0
        assert len(pm.get_all_active_powerups()) == 0

    def test_apply_powerup_speed_boost(self, pm):
        pm.apply_powerup("A1", PowerupType.SPEED_BOOST, now=100.0)
        active = pm.get_active_powerups("A1")
        assert len(active) == 1
        assert active[0].type == PowerupType.SPEED_BOOST
        assert active[0].activated_at == 100.0
        assert active[0].expires_at == 105.0  # 5秒持续时间

    def test_apply_powerup_shield(self, pm):
        pm.apply_powerup("A1", PowerupType.SHIELD, now=100.0)
        active = pm.get_active_powerups("A1")
        assert len(active) == 1
        assert active[0].type == PowerupType.SHIELD
        assert active[0].expires_at == 108.0  # 8秒持续时间

    def test_apply_multiple_powerups(self, pm):
        pm.apply_powerup("A1", PowerupType.SPEED_BOOST, now=100.0)
        pm.apply_powerup("A1", PowerupType.SHIELD, now=100.0)
        active = pm.get_active_powerups("A1")
        assert len(active) == 2

    def test_has_shield(self, pm):
        assert pm.has_shield("A1", 100.0) is False
        pm.apply_powerup("A1", PowerupType.SHIELD, now=100.0)
        assert pm.has_shield("A1", 100.0) is True
        assert pm.has_shield("A1", 107.0) is True
        assert pm.has_shield("A1", 109.0) is False  # 8秒后过期

    def test_get_speed_multiplier_base(self, pm):
        assert pm.get_speed_multiplier("A1", 100.0) == 1.0

    def test_get_speed_multiplier_boost(self, pm):
        pm.apply_powerup("A1", PowerupType.SPEED_BOOST, now=100.0)
        assert pm.get_speed_multiplier("A1", 100.0) == 1.5
        assert pm.get_speed_multiplier("A1", 106.0) == 1.0  # 过期后

    def test_is_frozen_no(self, pm):
        assert pm.is_frozen("A1", 100.0) is False

    def test_is_frozen_with_time_freeze(self, pm):
        # 时间冻结由其他车施放，给A1加冻结效果
        from ose.game.powerups import ActivePowerup
        pm._active_powerups["A1"] = [
            ActivePowerup(
                type=PowerupType.TIME_FREEZE,
                activated_at=100.0,
                expires_at=103.0,
                target_car_id="frozen",
            )
        ]
        assert pm.is_frozen("A1", 100.0) is True
        assert pm.is_frozen("A1", 102.0) is True
        assert pm.is_frozen("A1", 104.0) is False

    def test_reset(self, pm):
        pm.apply_powerup("A1", PowerupType.SPEED_BOOST, now=100.0)
        pm._powerups["P1"] = Powerup(
            uid="P1", type=PowerupType.SHIELD, x=0.5, y=0.5,
            spawn_time=0, duration=8.0,
        )
        pm.reset()
        assert len(pm.get_all_powerups()) == 0
        assert len(pm.get_all_active_powerups()) == 0

    def test_to_dict(self, pm):
        pm.apply_powerup("A1", PowerupType.SPEED_BOOST, now=100.0)
        pm._powerups["P1"] = Powerup(
            uid="P1", type=PowerupType.SHIELD, x=0.5, y=0.5,
            spawn_time=0, duration=8.0,
        )
        result = pm.to_dict(now=100.0)
        assert "enabled" in result
        assert "powerups" in result
        assert "active_powerups" in result
        assert len(result["powerups"]) == 1
        assert "A1" in result["active_powerups"]
        assert len(result["active_powerups"]["A1"]) == 1


class MockCarSlot:
    """模拟的车槽，用于拾取检测测试"""
    def __init__(self, car_id, x, y, visible=True):
        self.car_id = car_id
        self.pose = MagicMock()
        self.pose.x = x
        self.pose.y = y
        self.pose.visible = visible


class TestPowerupPickup:
    def test_pickup_detection(self, pm):
        # 在场上放一个道具
        pm._powerups["P1"] = Powerup(
            uid="P1", type=PowerupType.SPEED_BOOST, x=0.5, y=0.5,
            spawn_time=100.0, duration=5.0,
        )
        # 小车在道具附近（0.05m，小于拾取半径0.08m）
        cars = {
            "A1": MockCarSlot("A1", 0.5, 0.5),
        }
        pm._check_pickups(cars, now=105.0)
        # 道具应该被拾取
        assert "P1" not in pm._powerups
        # 小车应该获得加速效果
        active = pm.get_active_powerups("A1")
        assert len(active) == 1
        assert active[0].type == PowerupType.SPEED_BOOST

    def test_no_pickup_when_far(self, pm):
        pm._powerups["P1"] = Powerup(
            uid="P1", type=PowerupType.SPEED_BOOST, x=0.5, y=0.5,
            spawn_time=100.0, duration=5.0,
        )
        # 小车离得远（0.2m，大于拾取半径0.08m）
        cars = {
            "A1": MockCarSlot("A1", 0.7, 0.5),
        }
        pm._check_pickups(cars, now=105.0)
        # 道具应该还在
        assert "P1" in pm._powerups
        # 小车没有获得效果
        assert len(pm.get_active_powerups("A1")) == 0

    def test_no_pickup_when_invisible(self, pm):
        pm._powerups["P1"] = Powerup(
            uid="P1", type=PowerupType.SPEED_BOOST, x=0.5, y=0.5,
            spawn_time=100.0, duration=5.0,
        )
        cars = {
            "A1": MockCarSlot("A1", 0.5, 0.5, visible=False),
        }
        pm._check_pickups(cars, now=105.0)
        assert "P1" in pm._powerups
        assert len(pm.get_active_powerups("A1")) == 0


class TestPowerupExpiration:
    def test_cleanup_expired(self, pm):
        from ose.game.powerups import ActivePowerup
        # 添加一个已过期的道具和一个未过期的
        pm._active_powerups["A1"] = [
            ActivePowerup(type=PowerupType.SPEED_BOOST, activated_at=0, expires_at=5.0),
            ActivePowerup(type=PowerupType.SHIELD, activated_at=0, expires_at=15.0),
        ]
        pm._cleanup_expired(now=10.0)
        active = pm.get_active_powerups("A1")
        # 只剩护盾（15秒过期，10秒时还在）
        assert len(active) == 1
        assert active[0].type == PowerupType.SHIELD

    def test_cleanup_removes_empty_car_entries(self, pm):
        from ose.game.powerups import ActivePowerup
        pm._active_powerups["A1"] = [
            ActivePowerup(type=PowerupType.SPEED_BOOST, activated_at=0, expires_at=5.0),
        ]
        pm._cleanup_expired(now=10.0)
        # A1的道具列表应该被完全移除
        assert "A1" not in pm._active_powerups


class TestSlowAura:
    def test_slow_aura_affects_nearby_cars(self, pm):
        # A1 施放减速光环
        pm.apply_powerup("A1", PowerupType.SLOW_AURA, now=100.0)
        # 设置车辆位置
        cars = {
            "A1": MockCarSlot("A1", 0.5, 0.5),
            "A2": MockCarSlot("A2", 0.52, 0.5),  # 距离0.02m，在0.5m范围内
            "A3": MockCarSlot("A3", 1.1, 0.5),   # 距离0.6m，不在范围内
        }
        pm._apply_slow_aura_effects(cars, now=100.0)

        # A2应该被减速
        a2_active = pm.get_active_powerups("A2")
        slow_effects = [ap for ap in a2_active if ap.type == PowerupType.SLOW_AURA and ap.target_car_id == "debuffed"]
        assert len(slow_effects) > 0

        # A3不应该被减速
        a3_active = pm.get_active_powerups("A3")
        slow_effects = [ap for ap in a3_active if ap.type == PowerupType.SLOW_AURA and ap.target_car_id == "debuffed"]
        assert len(slow_effects) == 0

        # 速度倍率验证
        assert pm.get_speed_multiplier("A2", 101.0) == 0.5


class TestTimeFreeze:
    def test_time_freeze_freezes_opponents(self, pm):
        # A1 施放时间冻结
        pm.apply_powerup("A1", PowerupType.TIME_FREEZE, now=100.0)
        cars = {
            "A1": MockCarSlot("A1", 0.5, 0.5),
            "A2": MockCarSlot("A2", 0.6, 0.5),
            "A3": MockCarSlot("A3", 0.7, 0.5),
        }
        pm._apply_time_freeze_effects(cars, now=100.0)

        # A1 不应该被冻结（施放者）
        assert pm.is_frozen("A1", 101.0) is False
        # A2 和 A3 应该被冻结
        assert pm.is_frozen("A2", 101.0) is True
        assert pm.is_frozen("A3", 101.0) is True
