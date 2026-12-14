from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field


def clamp_axis(value: float) -> float:
    return max(-1.0, min(1.0, round(float(value), 2)))


class CarTelemetry(BaseModel):
    type: Literal["telemetry"] = "telemetry"
    version: str = ""
    board: str = ""
    car_id: str = ""
    mac: str = ""
    ssid: str = ""
    rssi: int = 0
    ip: str = ""
    free_sram: int = 0
    battery_pct: int = -1
    charging: bool = False
    chassis_online: bool = False
    light_mode: int = 2
    motor_cfg: int = 2
    uptime_s: int = 0


class ArmRegister(BaseModel):
    type: Literal["arm_register"] = "arm_register"
    arms: list[str]
    version: str = "1.0.0"
    capabilities: list[str] = Field(default_factory=list)


class ArmGamePhase(BaseModel):
    type: Literal["arm_game_phase"] = "arm_game_phase"
    arm_id: Literal["a03"] = "a03"
    phase: Literal["ready", "playing", "hold"]


class ArmStateMsg(BaseModel):
    type: Literal["arm_state"] = "arm_state"
    arm_id: str
    state: Literal["idle", "busy", "error", "estopped"] = "idle"
    current_task_id: str | None = None
    error: str | None = None


class ArmAckMsg(BaseModel):
    type: Literal["arm_ack"] = "arm_ack"
    task_id: str
    arm_id: str
    accepted: bool
    message: str = ""


class ArmResultMsg(BaseModel):
    type: Literal["arm_result"] = "arm_result"
    task_id: str
    arm_id: str
    status: Literal["succeeded", "failed", "canceled"]
    message: str = ""
    duration_s: float = 0.0


class ArmCommandMsg(BaseModel):
    type: Literal["arm_command"] = "arm_command"
    task_id: str
    arm_id: str
    action: str
    params: dict[str, Any] = Field(default_factory=dict)
    timeout_s: float = 15.0


class CarPoseSnapshot(BaseModel):
    x: float = 0.0
    y: float = 0.0
    yaw_deg: float = 0.0
    visible: bool = False


# --- 道具系统相关协议模型 ---

class PowerupInfo(BaseModel):
    """场上道具信息"""
    uid: str
    type: str
    x: float
    y: float
    icon: str = ""
    name: str = ""
    color: str = ""


class ActivePowerupInfo(BaseModel):
    """激活道具信息"""
    type: str
    name: str = ""
    icon: str = ""
    color: str = ""
    remaining_s: float = 0.0
    target: str = ""


# --- 关卡系统相关协议模型 ---

class LevelInfo(BaseModel):
    """关卡信息"""
    index: int = 0
    level_id: str = ""
    name: str = ""
    difficulty: str = ""
    difficulty_label: str = ""
    description: str = ""
    island_count: int = 0
    whirlpool_count: int = 0
    duration_s: float = 0.0
    unlocked: bool = False
    completed: bool = False
    high_score: int = 0
    unlock_condition: str = ""
    is_current: bool = False
    powerups_enabled: bool = True


class CurrentLevelInfo(BaseModel):
    """当前关卡信息"""
    level_id: str = ""
    name: str = ""
    difficulty: str = ""
    difficulty_label: str = ""
    description: str = ""
    duration_s: float = 0.0
    powerups_enabled: bool = True
