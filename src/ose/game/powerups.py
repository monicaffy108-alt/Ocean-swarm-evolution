from __future__ import annotations

import math
import random
import time
from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class PowerupType(str, Enum):
    """道具类型枚举"""
    SPEED_BOOST = "speed_boost"
    SHIELD = "shield"
    MAGNET = "magnet"
    SLOW_AURA = "slow_aura"
    TIME_FREEZE = "time_freeze"


# 道具配置常量
POWERUP_CONFIGS: dict[PowerupType, dict[str, Any]] = {
    PowerupType.SPEED_BOOST: {
        "duration": 5.0,
        "speed_multiplier": 1.5,
        "color": "#ffd93d",
        "icon": "⚡",
        "name": "加速",
    },
    PowerupType.SHIELD: {
        "duration": 8.0,
        "color": "#6bcb77",
        "icon": "🛡",
        "name": "护盾",
    },
    PowerupType.MAGNET: {
        "duration": 6.0,
        "attract_radius_m": 0.3,
        "color": "#4d96ff",
        "icon": "🧲",
        "name": "磁铁",
    },
    PowerupType.SLOW_AURA: {
        "duration": 4.0,
        "effect_radius_m": 0.5,
        "slow_multiplier": 0.5,
        "color": "#9b59b6",
        "icon": "❄",
        "name": "减速光环",
    },
    PowerupType.TIME_FREEZE: {
        "duration": 3.0,
        "color": "#e74c3c",
        "icon": "⏱",
        "name": "时间冻结",
    },
}


@dataclass
class Powerup:
    """场上的道具"""
    uid: str
    type: PowerupType
    x: float
    y: float
    spawn_time: float
    duration: float

    @property
    def config(self) -> dict[str, Any]:
        return POWERUP_CONFIGS[self.type]


@dataclass
class ActivePowerup:
    """玩家持有的激活道具"""
    type: PowerupType
    activated_at: float
    expires_at: float
    target_car_id: str = ""

    @property
    def config(self) -> dict[str, Any]:
        return POWERUP_CONFIGS[self.type]

    def remaining_s(self, now: float) -> float:
        return max(0.0, self.expires_at - now)

    def is_active(self, now: float) -> bool:
        return now < self.expires_at


class PowerupManager:
    """道具管理器 - 负责道具生成、拾取、效果应用和过期清理"""

    def __init__(self, config: Any) -> None:
        self._config = config
        pu_config = getattr(config, "powerups", None)
        self._enabled = getattr(pu_config, "enabled", False) if pu_config else False
        self._max_powerups = getattr(pu_config, "max_powerups", 3) if pu_config else 3
        self._spawn_interval_min = getattr(pu_config, "spawn_interval_min", 8.0) if pu_config else 8.0
        self._spawn_interval_max = getattr(pu_config, "spawn_interval_max", 15.0) if pu_config else 15.0
        self._rare_chance = getattr(pu_config, "rare_chance", 0.1) if pu_config else 0.1
        self._pickup_radius_m = getattr(pu_config, "pickup_radius_m", 0.08) if pu_config else 0.08
        # Inventory mode settings
        self._inventory_mode = getattr(pu_config, "inventory_mode", False) if pu_config else False
        self._max_inventory_size = getattr(pu_config, "max_inventory_size", 3) if pu_config else 3
        self._use_cooldown_s = getattr(pu_config, "use_cooldown_s", 2.0) if pu_config else 2.0

        self._powerups: dict[str, Powerup] = {}
        self._active_powerups: dict[str, list[ActivePowerup]] = {}
        self._inventory: dict[str, list[PowerupType]] = {}
        self._last_use_ts: dict[str, float] = {}
        self._next_uid = 1
        self._last_spawn_ts = 0.0
        self._next_spawn_delay = self._random_spawn_delay()
        self._rng = random.Random()

    def _random_spawn_delay(self) -> float:
        return random.uniform(self._spawn_interval_min, self._spawn_interval_max)

    @property
    def enabled(self) -> bool:
        return self._enabled

    def set_enabled(self, enabled: bool) -> None:
        self._enabled = enabled
        if not enabled:
            self._powerups.clear()
            self._active_powerups.clear()
            self._inventory.clear()
            self._last_use_ts.clear()

    @property
    def inventory_mode(self) -> bool:
        """Whether inventory mode is active (pick up to store, not auto-activate)."""
        return self._inventory_mode

    def set_inventory_mode(self, enabled: bool) -> None:
        """Enable or disable inventory mode."""
        self._inventory_mode = bool(enabled)
        if not enabled:
            self._inventory.clear()
            self._last_use_ts.clear()

    def get_inventory(self, car_id: str) -> list[PowerupType]:
        """Get the powerup inventory for a car."""
        return list(self._inventory.get(car_id, []))

    def get_use_cooldown_remaining(self, car_id: str, now: float) -> float:
        """Get remaining cooldown time for using powerups."""
        last_use = self._last_use_ts.get(car_id, 0.0)
        return max(0.0, self._use_cooldown_s - (now - last_use))

    def can_use_powerup(self, car_id: str, now: float) -> bool:
        """Check if a car can use a powerup (has items and not on cooldown)."""
        inv = self._inventory.get(car_id, [])
        if not inv:
            return False
        return self.get_use_cooldown_remaining(car_id, now) <= 0

    def add_to_inventory(self, car_id: str, powerup_type: PowerupType) -> bool:
        """Add a powerup to a car's inventory. Returns True if added."""
        inv = self._inventory.setdefault(car_id, [])
        if len(inv) >= self._max_inventory_size:
            return False
        inv.append(powerup_type)
        return True

    def use_powerup_from_slot(self, car_id: str, slot_index: int, now: float | None = None) -> bool:
        """Use a powerup from a specific inventory slot. Returns True if successful."""
        if now is None:
            now = time.monotonic()

        inv = self._inventory.get(car_id, [])
        if slot_index < 0 or slot_index >= len(inv):
            return False

        # Check cooldown
        if self.get_use_cooldown_remaining(car_id, now) > 0:
            return False

        powerup_type = inv.pop(slot_index)
        self.apply_powerup(car_id, powerup_type, now)
        self._last_use_ts[car_id] = now
        return True

    def use_next_powerup(self, car_id: str, now: float | None = None) -> bool:
        """Use the first available powerup from inventory. Returns True if successful."""
        return self.use_powerup_from_slot(car_id, 0, now)

    def seed_rng(self, seed: int) -> None:
        """设置随机种子，用于测试"""
        self._rng.seed(seed)

    def get_all_powerups(self) -> list[Powerup]:
        """获取所有场上道具"""
        return list(self._powerups.values())

    def get_active_powerups(self, car_id: str) -> list[ActivePowerup]:
        """获取指定车辆的激活道具列表"""
        return self._active_powerups.get(car_id, [])

    def get_all_active_powerups(self) -> dict[str, list[ActivePowerup]]:
        """获取所有车辆的激活道具"""
        return dict(self._active_powerups)

    def has_shield(self, car_id: str, now: float) -> bool:
        """检查车辆是否有护盾效果"""
        for ap in self._active_powerups.get(car_id, []):
            if ap.type == PowerupType.SHIELD and ap.is_active(now):
                return True
        return False

    def get_speed_multiplier(self, car_id: str, now: float) -> float:
        """获取车辆的速度倍率（考虑加速和减速效果）"""
        multiplier = 1.0
        for ap in self._active_powerups.get(car_id, []):
            if not ap.is_active(now):
                continue
            if ap.type == PowerupType.SPEED_BOOST:
                multiplier *= ap.config["speed_multiplier"]
            elif ap.type == PowerupType.SLOW_AURA and ap.target_car_id == "debuffed":
                # 被减速光环影响
                multiplier *= ap.config["slow_multiplier"]
            elif ap.type == PowerupType.TIME_FREEZE and ap.target_car_id == "frozen":
                # 被时间冻结（这里只影响倍率，冻结状态由is_frozen单独判断）
                pass
        return multiplier

    def is_frozen(self, car_id: str, now: float) -> bool:
        """检查车辆是否被冻结"""
        for ap in self._active_powerups.get(car_id, []):
            if ap.type == PowerupType.TIME_FREEZE and ap.is_active(now) and ap.target_car_id == "frozen":
                return True
        return False

    def apply_powerup(self, car_id: str, powerup_type: PowerupType, now: float | None = None) -> None:
        """手动应用道具（测试用或拾取时调用）"""
        if now is None:
            now = time.monotonic()
        config = POWERUP_CONFIGS[powerup_type]
        duration = config["duration"]

        if car_id not in self._active_powerups:
            self._active_powerups[car_id] = []

        # 如果是 TIME_FREEZE，给所有其他车加冻结效果
        if powerup_type == PowerupType.TIME_FREEZE:
            # 给使用者自身加一个标记（但不冻结自己）
            self._active_powerups[car_id].append(ActivePowerup(
                type=powerup_type,
                activated_at=now,
                expires_at=now + duration,
                target_car_id="caster",
            ))
        else:
            self._active_powerups[car_id].append(ActivePowerup(
                type=powerup_type,
                activated_at=now,
                expires_at=now + duration,
                target_car_id=car_id if powerup_type == PowerupType.SLOW_AURA else "",
            ))

    def _spawn_powerup(self, engine: Any) -> None:
        """在安全位置生成一个道具"""
        if len(self._powerups) >= self._max_powerups:
            return

        arena = self._config.arena
        x, y = self._find_safe_spawn_point(engine)
        if x is None or y is None:
            return

        # 决定道具类型
        if self._rng.random() < self._rare_chance:
            ptype = PowerupType.TIME_FREEZE
        else:
            common_types = [
                PowerupType.SPEED_BOOST,
                PowerupType.SHIELD,
                PowerupType.MAGNET,
                PowerupType.SLOW_AURA,
            ]
            ptype = self._rng.choice(common_types)

        uid = f"P{self._next_uid}"
        self._next_uid += 1
        config = POWERUP_CONFIGS[ptype]

        self._powerups[uid] = Powerup(
            uid=uid,
            type=ptype,
            x=x,
            y=y,
            spawn_time=time.monotonic(),
            duration=config["duration"],
        )

    def _find_safe_spawn_point(self, engine: Any) -> tuple[float | None, float | None]:
        """找一个安全的道具生成位置（不在障碍物、分类区、漩涡里）"""
        arena = self._config.arena
        detector = getattr(engine, "_detector", None)

        # 收集禁止区域
        solids = [i.rect for i in arena.islands] + [arena.arm_zone_rect]
        zones = list(arena.zones.values())

        # 尝试多次找一个安全点
        margin = 0.05
        left = margin
        right = arena.width_m - margin
        bottom = max(arena.buoy_y_min, margin)
        top = min(arena.buoy_y_max, arena.height_m - margin)

        for _ in range(50):
            x = self._rng.uniform(left, right)
            y = self._rng.uniform(bottom, top)

            # 检查是否在障碍物里
            in_solid = any(
                x0 <= x <= x1 and y0 <= y <= y1
                for x0, y0, x1, y1 in solids
            )
            if in_solid:
                continue

            # 检查是否在分类区里
            in_zone = False
            for zone in zones:
                xs = [p[0] for p in zone.polygon]
                ys = [p[1] for p in zone.polygon]
                if min(xs) <= x <= max(xs) and min(ys) <= y <= max(ys):
                    in_zone = True
                    break
            if in_zone:
                continue

            # 检查是否在港口里
            hx0, hy0, hx1, hy1 = arena.harbor_rect
            if hx0 <= x <= hx1 and hy0 <= y <= hy1:
                continue

            # 检查是否在漩涡里
            if detector is not None:
                if detector.danger_overlap_ratio(x, y, yaw_deg=0) > 0:
                    continue
            else:
                # 简化检测：椭圆方程
                wp = arena.whirlpool
                dx = (x - wp.cx) / wp.rx
                dy = (y - wp.cy) / wp.ry
                if dx * dx + dy * dy <= 1.0:
                    continue

            # 检查是否离其他道具太近
            too_close = False
            for p in self._powerups.values():
                if math.hypot(x - p.x, y - p.y) < 0.15:
                    too_close = True
                    break
            if too_close:
                continue

            return x, y

        return None, None

    def _check_pickups(self, cars: dict[str, Any], now: float) -> None:
        """检查小车是否碰到道具"""
        to_remove: list[str] = []
        for uid, powerup in self._powerups.items():
            for cid, slot in cars.items():
                pose = getattr(slot, "pose", None)
                if pose is None or not getattr(pose, "visible", False):
                    continue
                dist = math.hypot(powerup.x - pose.x, powerup.y - pose.y)
                if dist <= self._pickup_radius_m:
                    # Pick up the powerup
                    if self._inventory_mode:
                        # Add to inventory instead of activating immediately
                        if self.add_to_inventory(cid, powerup.type):
                            to_remove.append(uid)
                        # If inventory is full, just leave the powerup
                    else:
                        # Original behavior: activate immediately
                        self.apply_powerup(cid, powerup.type, now)
                        to_remove.append(uid)
                    break

        for uid in to_remove:
            self._powerups.pop(uid, None)

    def _apply_slow_aura_effects(self, cars: dict[str, Any], now: float) -> None:
        """应用减速光环效果 - 影响附近的对手"""
        # 先收集所有施放者，避免迭代时修改字典
        casters = []
        for cid, active_list in self._active_powerups.items():
            for ap in active_list:
                if ap.type == PowerupType.SLOW_AURA and ap.is_active(now) and ap.target_car_id != "debuffed":
                    casters.append((cid, ap))

        for cid, ap in casters:
            # 找到施放者的位置
            caster_slot = cars.get(cid)
            if caster_slot is None:
                continue
            caster_pose = getattr(caster_slot, "pose", None)
            if caster_pose is None or not getattr(caster_pose, "visible", False):
                continue

            radius = ap.config["effect_radius_m"]
            # 对范围内的其他车施加减速效果
            for other_id, other_slot in cars.items():
                if other_id == cid:
                    continue
                other_pose = getattr(other_slot, "pose", None)
                if other_pose is None or not getattr(other_pose, "visible", False):
                    continue
                dist = math.hypot(caster_pose.x - other_pose.x, caster_pose.y - other_pose.y)
                if dist <= radius:
                    # 给目标车加减速效果
                    self._ensure_slow_effect(other_id, ap, now)

    def _ensure_slow_effect(self, car_id: str, source_ap: ActivePowerup, now: float) -> None:
        """确保目标车有减速效果"""
        if car_id not in self._active_powerups:
            self._active_powerups[car_id] = []

        # 检查是否已经有来自同一来源的减速效果
        for ap in self._active_powerups[car_id]:
            if ap.type == PowerupType.SLOW_AURA and ap.target_car_id == "debuffed":
                # 延长过期时间
                ap.expires_at = max(ap.expires_at, source_ap.expires_at)
                return

        self._active_powerups[car_id].append(ActivePowerup(
            type=PowerupType.SLOW_AURA,
            activated_at=now,
            expires_at=source_ap.expires_at,
            target_car_id="debuffed",
        ))

    def _apply_time_freeze_effects(self, cars: dict[str, Any], now: float) -> None:
        """应用时间冻结效果 - 冻结所有对手"""
        # 先收集所有施放者，避免迭代时修改字典
        casters = []
        for cid, active_list in self._active_powerups.items():
            for ap in active_list:
                if ap.type == PowerupType.TIME_FREEZE and ap.is_active(now) and ap.target_car_id == "caster":
                    casters.append((cid, ap))

        for cid, ap in casters:
            # 对所有其他车施加冻结效果
            for other_id in cars:
                if other_id == cid:
                    continue
                self._ensure_freeze_effect(other_id, ap, now)

    def _ensure_freeze_effect(self, car_id: str, source_ap: ActivePowerup, now: float) -> None:
        """确保目标车有冻结效果"""
        if car_id not in self._active_powerups:
            self._active_powerups[car_id] = []

        for ap in self._active_powerups[car_id]:
            if ap.type == PowerupType.TIME_FREEZE and ap.target_car_id == "frozen":
                ap.expires_at = max(ap.expires_at, source_ap.expires_at)
                return

        self._active_powerups[car_id].append(ActivePowerup(
            type=PowerupType.TIME_FREEZE,
            activated_at=now,
            expires_at=source_ap.expires_at,
            target_car_id="frozen",
        ))

    def _apply_magnet_effects(self, cars: dict[str, Any], trashes: dict[str, Any], now: float) -> None:
        """应用磁铁效果 - 吸引附近的垃圾"""
        # 磁铁效果主要在引擎层面处理垃圾移动
        # 这里只标记哪些车有磁铁效果
        pass

    def _cleanup_expired(self, now: float) -> None:
        """清理过期的激活道具"""
        for cid in list(self._active_powerups.keys()):
            active_list = self._active_powerups[cid]
            active_list[:] = [ap for ap in active_list if ap.is_active(now)]
            if not active_list:
                del self._active_powerups[cid]

    def update(
        self,
        dt: float,
        cars: dict[str, Any],
        trashes: dict[str, Any],
        engine: Any,
    ) -> None:
        """
        每帧更新，处理：
        - 道具生成
        - 道具拾取检测
        - 道具效果应用
        - 道具过期清理
        """
        if not self._enabled:
            return

        now = time.monotonic()

        # 道具生成
        if len(self._powerups) < self._max_powerups:
            if now - self._last_spawn_ts >= self._next_spawn_delay:
                self._spawn_powerup(engine)
                self._last_spawn_ts = now
                self._next_spawn_delay = self._random_spawn_delay()

        # 道具拾取检测
        self._check_pickups(cars, now)

        # 应用减速光环效果
        self._apply_slow_aura_effects(cars, now)

        # 应用时间冻结效果
        self._apply_time_freeze_effects(cars, now)

        # 应用磁铁效果（标记）
        self._apply_magnet_effects(cars, trashes, now)

        # 清理过期道具
        self._cleanup_expired(now)

    def reset(self) -> None:
        """重置所有道具状态"""
        self._powerups.clear()
        self._active_powerups.clear()
        self._inventory.clear()
        self._last_use_ts.clear()
        self._next_uid = 1
        self._last_spawn_ts = 0.0
        self._next_spawn_delay = self._random_spawn_delay()

    def to_dict(self, now: float | None = None) -> dict[str, Any]:
        """序列化为字典，用于状态广播"""
        if now is None:
            now = time.monotonic()
        return {
            "enabled": self._enabled,
            "inventory_mode": self._inventory_mode,
            "max_inventory_size": self._max_inventory_size,
            "use_cooldown_s": self._use_cooldown_s,
            "powerups": [
                {
                    "uid": p.uid,
                    "type": p.type.value,
                    "x": round(p.x, 4),
                    "y": round(p.y, 4),
                    "icon": p.config["icon"],
                    "name": p.config["name"],
                    "color": p.config["color"],
                }
                for p in self._powerups.values()
            ],
            "active_powerups": {
                cid: [
                    {
                        "type": ap.type.value,
                        "name": ap.config["name"],
                        "icon": ap.config["icon"],
                        "color": ap.config["color"],
                        "remaining_s": round(ap.remaining_s(now), 1),
                        "target": ap.target_car_id,
                    }
                    for ap in active_list
                ]
                for cid, active_list in self._active_powerups.items()
            },
            "inventory": {
                cid: [
                    {
                        "type": ptype.value,
                        "name": POWERUP_CONFIGS[ptype]["name"],
                        "icon": POWERUP_CONFIGS[ptype]["icon"],
                        "color": POWERUP_CONFIGS[ptype]["color"],
                    }
                    for ptype in inv
                ]
                for cid, inv in self._inventory.items()
            },
            "use_cooldowns": {
                cid: round(self.get_use_cooldown_remaining(cid, now), 1)
                for cid in self._inventory
            },
        }
