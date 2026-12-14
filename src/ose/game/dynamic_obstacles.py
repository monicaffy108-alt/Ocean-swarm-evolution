"""Dynamic obstacle system for Ocean Swarm Evolution.

Provides moving obstacles that add variety and challenge to the game:
- Floating trash islands: slow-drifting obstacles that slow cars down
- Moving whirlpools: dangerous zones that follow fixed paths
- Ocean current zones: areas that push cars in a specific direction
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class DynamicObstacleType(str, Enum):
    """Type of dynamic obstacle."""
    TRASH_ISLAND = "trash_island"      # 漂浮垃圾岛 - 减速
    WHIRLPOOL = "whirlpool"            # 移动漩涡 - 危险区
    OCEAN_CURRENT = "ocean_current"    # 洋流带 - 推动小车


# Obstacle type metadata
OBSTACLE_META: dict[DynamicObstacleType, dict[str, Any]] = {
    DynamicObstacleType.TRASH_ISLAND: {
        "name": "漂浮垃圾岛",
        "icon": "🗑️",
        "color": "#8b7355",
        "default_radius": 0.08,
        "slow_multiplier": 0.5,
    },
    DynamicObstacleType.WHIRLPOOL: {
        "name": "移动漩涡",
        "icon": "🌀",
        "color": "#6366f1",
        "default_radius": 0.10,
        "damage": 1,  # penalty count
    },
    DynamicObstacleType.OCEAN_CURRENT: {
        "name": "洋流带",
        "icon": "🌊",
        "color": "#06b6d4",
        "default_radius": 0.15,
        "push_force": 0.3,
    },
}


@dataclass
class DynamicObstacle:
    """A single dynamic obstacle in the arena.

    Parameters
    ----------
    uid : str
        Unique identifier.
    obstacle_type : DynamicObstacleType
        Type of obstacle.
    x, y : float
        Current position in meters.
    radius : float
        Collision radius in meters.
    velocity_x, velocity_y : float
        Velocity vector in m/s (for free-drifting obstacles).
    path_points : list of (x, y) tuples
        Waypoints for patrol-type obstacles. If empty, uses velocity.
    current_path_index : int
        Index of the current target waypoint.
    patrol_speed : float
        Speed along the patrol path in m/s.
    """

    uid: str
    obstacle_type: DynamicObstacleType
    x: float
    y: float
    radius: float = 0.08
    velocity_x: float = 0.0
    velocity_y: float = 0.0
    path_points: list[tuple[float, float]] = field(default_factory=list)
    current_path_index: int = 0
    patrol_speed: float = 0.1

    @property
    def meta(self) -> dict[str, Any]:
        """Get metadata for this obstacle type."""
        return OBSTACLE_META[self.obstacle_type]

    @property
    def name(self) -> str:
        return self.meta.get("name", self.obstacle_type.value)

    @property
    def icon(self) -> str:
        return self.meta.get("icon", "?")

    @property
    def color(self) -> str:
        return self.meta.get("color", "#888888")

    def distance_to(self, x: float, y: float) -> float:
        """Distance from obstacle center to a point."""
        return math.hypot(self.x - x, self.y - y)

    def overlaps(self, x: float, y: float, obj_radius: float) -> bool:
        """Check if a circular object overlaps with this obstacle."""
        return self.distance_to(x, y) <= (self.radius + obj_radius)


class DynamicObstacleManager:
    """Manages all dynamic obstacles in the game.

    Handles:
    - Obstacle creation and removal
    - Position updates each frame
    - Collision detection with cars
    - Effect application (slow, push, damage)
    """

    def __init__(self, config: Any | None = None) -> None:
        self._config = config
        self._obstacles: dict[str, DynamicObstacle] = {}
        self._next_uid = 1
        self._rng = random.Random()
        self._enabled = False
        self._arena_width = 1.8
        self._arena_height = 0.9
        if config is not None:
            arena = getattr(config, "arena", None)
            if arena is not None:
                self._arena_width = float(getattr(arena, "width_m", 1.8))
                self._arena_height = float(getattr(arena, "height_m", 0.9))

    @property
    def enabled(self) -> bool:
        return self._enabled

    def set_enabled(self, enabled: bool) -> None:
        """Enable or disable the dynamic obstacle system."""
        self._enabled = bool(enabled)
        if not enabled:
            self._obstacles.clear()

    @property
    def obstacle_count(self) -> int:
        return len(self._obstacles)

    def get_obstacles(self) -> list[DynamicObstacle]:
        """Get all active obstacles."""
        return list(self._obstacles.values())

    def get_obstacles_by_type(self, obstacle_type: DynamicObstacleType) -> list[DynamicObstacle]:
        """Get all obstacles of a specific type."""
        return [o for o in self._obstacles.values() if o.obstacle_type == obstacle_type]

    def add_obstacle(
        self,
        obstacle_type: DynamicObstacleType,
        x: float,
        y: float,
        radius: float | None = None,
        velocity_x: float = 0.0,
        velocity_y: float = 0.0,
        path_points: list[tuple[float, float]] | None = None,
        patrol_speed: float = 0.1,
    ) -> DynamicObstacle:
        """Add a new dynamic obstacle."""
        uid = f"DO{self._next_uid}"
        self._next_uid += 1

        meta = OBSTACLE_META[obstacle_type]
        if radius is None:
            radius = meta.get("default_radius", 0.08)

        obs = DynamicObstacle(
            uid=uid,
            obstacle_type=obstacle_type,
            x=x,
            y=y,
            radius=radius,
            velocity_x=velocity_x,
            velocity_y=velocity_y,
            path_points=list(path_points or []),
            current_path_index=0,
            patrol_speed=patrol_speed,
        )
        self._obstacles[uid] = obs
        return obs

    def remove_obstacle(self, uid: str) -> bool:
        """Remove an obstacle by uid. Returns True if removed."""
        if uid in self._obstacles:
            del self._obstacles[uid]
            return True
        return False

    def clear(self) -> None:
        """Remove all obstacles."""
        self._obstacles.clear()

    def update(self, dt: float) -> None:
        """Update all obstacle positions.

        Parameters
        ----------
        dt : float
            Time delta in seconds.
        """
        if not self._enabled or dt <= 0:
            return

        margin = 0.02  # bounce margin

        for obs in self._obstacles.values():
            if obs.path_points and len(obs.path_points) >= 2:
                # Patrol along waypoints
                self._update_patrol(obs, dt)
            else:
                # Free drift with velocity
                obs.x += obs.velocity_x * dt
                obs.y += obs.velocity_y * dt

                # Bounce off arena walls
                if obs.x - obs.radius < margin and obs.velocity_x < 0:
                    obs.velocity_x = abs(obs.velocity_x)
                    obs.x = obs.radius + margin
                elif obs.x + obs.radius > self._arena_width - margin and obs.velocity_x > 0:
                    obs.velocity_x = -abs(obs.velocity_x)
                    obs.x = self._arena_width - obs.radius - margin

                if obs.y - obs.radius < margin and obs.velocity_y < 0:
                    obs.velocity_y = abs(obs.velocity_y)
                    obs.y = obs.radius + margin
                elif obs.y + obs.radius > self._arena_height - margin and obs.velocity_y > 0:
                    obs.velocity_y = -abs(obs.velocity_y)
                    obs.y = self._arena_height - obs.radius - margin

    def _update_patrol(self, obs: DynamicObstacle, dt: float) -> None:
        """Move an obstacle along its patrol path."""
        points = obs.path_points
        if not points:
            return

        target_idx = obs.current_path_index % len(points)
        target_x, target_y = points[target_idx]

        dx = target_x - obs.x
        dy = target_y - obs.y
        dist = math.hypot(dx, dy)

        if dist < 0.01:
            # Reached waypoint, advance to next
            obs.current_path_index = (obs.current_path_index + 1) % len(points)
            return

        # Move toward target at patrol_speed
        move_dist = obs.patrol_speed * dt
        if move_dist >= dist:
            obs.x = target_x
            obs.y = target_y
            obs.current_path_index = (obs.current_path_index + 1) % len(points)
        else:
            obs.x += (dx / dist) * move_dist
            obs.y += (dy / dist) * move_dist

    def check_collision(
        self,
        car_x: float,
        car_y: float,
        car_radius: float,
    ) -> list[DynamicObstacle]:
        """Check which obstacles collide with a car.

        Returns a list of overlapping obstacles.
        """
        results: list[DynamicObstacle] = []
        for obs in self._obstacles.values():
            if obs.overlaps(car_x, car_y, car_radius):
                results.append(obs)
        return results

    def apply_effects(self, cars: dict[str, Any], dt: float) -> dict[str, list[str]]:
        """Apply obstacle effects to all cars.

        Parameters
        ----------
        cars : dict
            Dictionary of car_id -> car slot objects.
        dt : float
            Time delta in seconds.

        Returns
        -------
        dict
            Mapping of car_id -> list of obstacle uids that affected it this frame.
        """
        if not self._enabled:
            return {}

        affected: dict[str, list[str]] = {}

        for cid, slot in cars.items():
            pose = getattr(slot, "pose", None)
            if pose is None or not getattr(pose, "visible", False):
                continue

            car_radius = getattr(
                self._config.penalty, "car_size_m", 0.08
            ) if self._config is not None else 0.08
            car_radius = car_radius / 2  # radius, not diameter

            collisions = self.check_collision(pose.x, pose.y, car_radius)
            if not collisions:
                continue

            affected[cid] = [obs.uid for obs in collisions]

            for obs in collisions:
                if obs.obstacle_type == DynamicObstacleType.TRASH_ISLAND:
                    # Slow effect is applied via speed_cap elsewhere;
                    # we just mark that the car is in a slow zone.
                    pass
                elif obs.obstacle_type == DynamicObstacleType.WHIRLPOOL:
                    # Whirlpool acts as a danger zone (handled by penalty system)
                    pass
                elif obs.obstacle_type == DynamicObstacleType.OCEAN_CURRENT:
                    # Ocean current adds push velocity
                    pass

        return affected

    def get_slow_multiplier(self, car_x: float, car_y: float, car_radius: float) -> float:
        """Get the speed multiplier for a car considering trash islands.

        Returns the minimum multiplier (most severe slowdown) from all
        overlapping trash islands. Returns 1.0 if no overlap.
        """
        multiplier = 1.0
        for obs in self._obstacles.values():
            if obs.obstacle_type != DynamicObstacleType.TRASH_ISLAND:
                continue
            if obs.overlaps(car_x, car_y, car_radius):
                slow = obs.meta.get("slow_multiplier", 0.5)
                multiplier = min(multiplier, slow)
        return multiplier

    def get_current_push(self, car_x: float, car_y: float, car_radius: float) -> tuple[float, float]:
        """Get the push force from ocean currents at a car's position.

        Returns (push_x, push_y) in m/s worth of velocity contribution.
        """
        push_x, push_y = 0.0, 0.0
        for obs in self._obstacles.values():
            if obs.obstacle_type != DynamicObstacleType.OCEAN_CURRENT:
                continue
            dist = obs.distance_to(car_x, car_y)
            if dist <= obs.radius + car_radius:
                force = obs.meta.get("push_force", 0.3)
                # Push in the direction of the current's velocity
                speed = math.hypot(obs.velocity_x, obs.velocity_y)
                if speed > 0:
                    push_x += (obs.velocity_x / speed) * force
                    push_y += (obs.velocity_y / speed) * force
        return push_x, push_y

    def spawn_default_set(self, difficulty: str = "easy") -> None:
        """Spawn a default set of obstacles based on difficulty level.

        Parameters
        ----------
        difficulty : str
            "easy", "medium", or "hard"
        """
        self.clear()

        if difficulty == "easy":
            # 1 trash island, 0 whirlpools, 1 current
            self.add_obstacle(
                DynamicObstacleType.TRASH_ISLAND,
                x=self._arena_width * 0.4,
                y=self._arena_height * 0.5,
                velocity_x=0.03,
                velocity_y=0.02,
            )
            self.add_obstacle(
                DynamicObstacleType.OCEAN_CURRENT,
                x=self._arena_width * 0.7,
                y=self._arena_height * 0.3,
                radius=0.15,
                velocity_x=0.0,
                velocity_y=0.1,
            )
        elif difficulty == "medium":
            # 2 trash islands, 1 whirlpool, 1 current
            self.add_obstacle(
                DynamicObstacleType.TRASH_ISLAND,
                x=self._arena_width * 0.3,
                y=self._arena_height * 0.4,
                velocity_x=0.04,
                velocity_y=0.03,
            )
            self.add_obstacle(
                DynamicObstacleType.TRASH_ISLAND,
                x=self._arena_width * 0.6,
                y=self._arena_height * 0.6,
                velocity_x=-0.03,
                velocity_y=0.025,
            )
            self.add_obstacle(
                DynamicObstacleType.WHIRLPOOL,
                x=self._arena_width * 0.5,
                y=self._arena_height * 0.5,
                radius=0.08,
                path_points=[
                    (self._arena_width * 0.3, self._arena_height * 0.3),
                    (self._arena_width * 0.7, self._arena_height * 0.3),
                    (self._arena_width * 0.7, self._arena_height * 0.7),
                    (self._arena_width * 0.3, self._arena_height * 0.7),
                ],
                patrol_speed=0.08,
            )
        elif difficulty == "hard":
            # 3 trash islands, 2 whirlpools, 2 currents
            for i in range(3):
                self.add_obstacle(
                    DynamicObstacleType.TRASH_ISLAND,
                    x=self._arena_width * (0.25 + i * 0.25),
                    y=self._arena_height * (0.3 + (i % 2) * 0.4),
                    velocity_x=0.05 * (1 if i % 2 == 0 else -1),
                    velocity_y=0.03 * (1 if i % 3 == 0 else -1),
                )
            self.add_obstacle(
                DynamicObstacleType.WHIRLPOOL,
                x=self._arena_width * 0.35,
                y=self._arena_height * 0.5,
                radius=0.09,
                path_points=[
                    (self._arena_width * 0.2, self._arena_height * 0.25),
                    (self._arena_width * 0.5, self._arena_height * 0.25),
                    (self._arena_width * 0.5, self._arena_height * 0.75),
                    (self._arena_width * 0.2, self._arena_height * 0.75),
                ],
                patrol_speed=0.1,
            )
            self.add_obstacle(
                DynamicObstacleType.WHIRLPOOL,
                x=self._arena_width * 0.7,
                y=self._arena_height * 0.5,
                radius=0.09,
                path_points=[
                    (self._arena_width * 0.8, self._arena_height * 0.75),
                    (self._arena_width * 0.55, self._arena_height * 0.75),
                    (self._arena_width * 0.55, self._arena_height * 0.25),
                    (self._arena_width * 0.8, self._arena_height * 0.25),
                ],
                patrol_speed=0.1,
            )
            self.add_obstacle(
                DynamicObstacleType.OCEAN_CURRENT,
                x=self._arena_width * 0.5,
                y=self._arena_height * 0.15,
                radius=0.18,
                velocity_x=0.12,
                velocity_y=0.0,
            )
            self.add_obstacle(
                DynamicObstacleType.OCEAN_CURRENT,
                x=self._arena_width * 0.5,
                y=self._arena_height * 0.85,
                radius=0.18,
                velocity_x=-0.12,
                velocity_y=0.0,
            )

    def to_dict(self) -> list[dict[str, Any]]:
        """Serialize all obstacles to a list of dicts for state broadcast."""
        return [
            {
                "uid": obs.uid,
                "type": obs.obstacle_type.value,
                "name": obs.name,
                "icon": obs.icon,
                "color": obs.color,
                "x": round(obs.x, 4),
                "y": round(obs.y, 4),
                "radius": round(obs.radius, 4),
                "velocity_x": round(obs.velocity_x, 4),
                "velocity_y": round(obs.velocity_y, 4),
                "path_points": [
                    [round(p[0], 4), round(p[1], 4)]
                    for p in obs.path_points
                ],
                "current_path_index": obs.current_path_index,
            }
            for obs in self._obstacles.values()
        ]
