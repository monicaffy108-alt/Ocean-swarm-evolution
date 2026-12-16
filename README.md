# 🌊 Ocean Swarm Evolution

> An enhanced ocean trash-sorting competitive game system with power-ups, level progression, gesture control, and more.

A fork of [ocean-clean-swarm](https://github.com/LiWeny16/ocean-clean-swarm) — the 3rd-prize winner of the DDC Hackathon. We've retained the core gameplay and added extensive improvements to both playability and interaction.

---

## ✨ Key Features

| Category | Feature | Description |
|----------|---------|-------------|
| 🎮 | **5 Game Modes** | Classic / Timed Challenge / Endless / Survival / 2v2 Team |
| 🏆 | **5 Level System** | Beginner Bay → Blue Cycle → Maze Islands → Double Vortex → Deep Sea Giant |
| ⚡ | **5 Power-ups** | Speed Boost / Shield / Magnet / Slow Aura / Time Freeze |
| 👋 | **Gesture Control** | MediaPipe hand tracking for car control |
| 🎤 | **Voice Control** | Web Speech API voice commands |
| 🎯 | **SORT Tracking** | Kalman filter + Hungarian algorithm |
| 🌊 | **Dynamic Obstacles** | Floating trash islands, moving vortexes, ocean currents |
| 📊 | **Detection Noise Sim** | Realistic vision detection simulation |
| ✨ | **Dashboard Effects** | Score animations, time warnings, smooth interpolation |
| 📱 | **Web Player Client** | Virtual joystick + power-up inventory + quick chat |

---

## 🏗️ Architecture

### System Overview

```
┌─────────────────────────────────────────────────────────────┐
│                        Client Layer                          │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐    │
│  │Web Player│  │ Dashboard │  │ Android  │  │  Monitor │    │
│  │  /play   │  │ /dashboard│ │   App    │  │ /monitor │    │
│  └────┬─────┘  └────┬─────┘  └────┬─────┘  └────┬─────┘    │
└───────┼──────────────┼──────────────┼──────────────┼────────┘
        │   WebSocket  │   WebSocket  │   WebSocket  │
┌───────┴──────────────┴──────────────┴──────────────┴────────┐
│                        Hub Layer                              │
│  ┌──────────────────────────────────────────────────────┐   │
│  │                  HubWsServer (:8765)                  │   │
│  │  Fleet Manager / Arm Bridge / Dog Bridge / Broadcast  │   │
│  └───────────────────────┬──────────────────────────────┘   │
└──────────────────────────┼──────────────────────────────────┘
                           │
┌──────────────────────────┴──────────────────────────────────┐
│                      Game Engine Layer                       │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐       │
│  │  Engine  │ │ Powerups │ │  Levels  │ │  Dynamic │       │
│  │  core    │ │ system   │ │ system   │ │ obstacles│       │
│  └────┬─────┘ └──────────┘ └──────────┘ └──────────┘       │
└───────┼─────────────────────────────────────────────────────┘
        │
┌───────┴─────────────────────────────────────────────────────┐
│                       Vision Layer                           │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐       │
│  │  Camera  │ │  Marker  │ │  SORT    │ │  Field   │       │
│  │  capture │ │ tracker  │ │ tracker  │ │ detector │       │
│  └──────────┘ └──────────┘ └──────────┘ └──────────┘       │
└─────────────────────────────────────────────────────────────┘
```

### Core Modules

| Module | Path | Responsibility |
|--------|------|----------------|
| **game** | `src/ose/game/` | Core game logic: engine, power-ups, levels, dynamic obstacles, AI bots |
| **hub** | `src/ose/hub/` | WebSocket server, fleet management, arm/dog bridges, client communication |
| **vision** | `src/ose/vision/` | Vision processing: camera capture, ArUco tracking, SORT multi-object tracking, field detection |
| **web** | `src/ose/web/` | HTTP server: dashboard, web player, monitor/admin panel |

### Tech Stack

- **Backend**: Python 3.10+ / asyncio / WebSocket / Pydantic / PyYAML
- **Vision**: OpenCV / ArUco / SORT (Kalman filter + Hungarian algorithm)
- **Frontend**: Native HTML5 / CSS3 / JavaScript (no framework dependencies)
- **Gesture Recognition**: MediaPipe Hands (browser-side CDN)
- **Speech Recognition**: Web Speech API (browser-side)
- **Package Management**: uv
- **Testing**: pytest + pytest-asyncio

---

## 🚀 Quick Start

### 1. Requirements

- Python 3.10 ~ 3.12
- uv (recommended) or pip
- Optional: camera (for vision tracking and gesture control)
- Optional: microphone (for voice control)

### 2. Installation

```bash
# Clone the repository
git clone https://github.com/your-username/ocean-swarm-evolution.git
cd ocean-swarm-evolution

# Install with uv (recommended)
uv sync

# Or with pip
pip install -e .
```

### 3. Run Mock Mode (no hardware needed)

In Mock mode, all vehicles and vision are simulated, so you can experience the full game without any physical hardware.

```bash
# Run with uv
uv run ose-server --config config/arena.mock.local.yaml --camera mock

# Or run directly with Python
python -m ose.main --config config/arena.mock.local.yaml --camera mock
```

### 4. Access the Web UI

After starting the server, open these URLs in your browser:

| Page | URL | Description |
|------|-----|-------------|
| Dashboard | `http://localhost:8080/dashboard` | Main game view — field, scores, timer |
| Web Player | `http://localhost:8080/play` | Mobile/desktop controller — virtual joystick + power-ups |
| Admin Monitor | `http://localhost:8080/monitor` | System status, config management, debug tools |

### 5. Admin PIN Setup

The admin panel requires authentication. Set the PIN via environment variable:

```bash
export OCEAN_ADMIN_PIN="your-secret-pin"
```

---

## 🎮 Game Modes

### Classic Mode
Standard ocean trash-sorting competition. Players control cars to collect floating trash and push it into the correct sorting zone for points. Supports both human players and AI bots.

### Timed Challenge
Shorter time limit, faster pace. Tests quick reflexes and strategic planning. More initial trash and more frequent refills.

### Endless Mode
No time limit — trash keeps respawning. Challenge your high score record. Great for practicing skills and grinding points.

### Survival Mode
Difficulty increases over time — more obstacles, faster vortexes, more complex terrain. The longer you survive, the higher your score.

### Team 2v2
Four players split into two teams. Teammates can coordinate strategies, share power-up effects, and compete against the other team together.

---

## 🏆 Level System

| Level | Difficulty | Unlock Condition | Features |
|-------|------------|------------------|----------|
| **Beginner Bay** | Easy | Default | 2 islands, 1 vortex, 6 initial trash, 120s, no power-ups. Great for new players. |
| **Blue Cycle** | Medium | Clear Beginner Bay | 4 islands, 1 vortex, 6 initial trash, 100s, power-ups enabled. Classic arena. |
| **Maze Islands** | Hard | Score ≥ 20 on Blue Cycle | 6 islands forming maze channels, 1 vortex, 9 initial trash, 120s. Navigation challenge. |
| **Double Vortex** | Expert | Score ≥ 30 on Maze Islands | 4 islands, **2 vortexes** in dangerous waters, 9 initial trash, 100s. High risk, high reward. |
| **Deep Sea Giant** | Ultimate | Score ≥ 40 on Double Vortex | 5 islands, 1 vortex, includes large trash items, 150s. Requires strategic pushing. |

---

## ⚡ Power-up System

| Power-up | Icon | Duration | Effect | Rarity |
|----------|------|----------|--------|--------|
| **Speed Boost** | ⚡ | 5s | Movement speed +50% | Common |
| **Shield** | 🛡 | 8s | Immune to one obstacle collision penalty | Common |
| **Magnet** | 🧲 | 6s | Attracts nearby trash automatically | Common |
| **Slow Aura** | ❄ | 4s | Slows opponents in range by 50% | Common |
| **Time Freeze** | ⏱ | 3s | Freezes all other opponents | Rare (10%) |

### Power-up Modes

- **Instant Activation**: Power-ups activate immediately when picked up
- **Inventory Mode**: Collected power-ups are stored in inventory (max 3), player manually activates them with a 2-second cooldown

---

## 👆 Control Methods

### 1. Web Joystick
Open the player page on your phone or computer browser. Use the virtual joystick to control the car. Supports differential throttle for smooth maneuvering.

### 2. Gesture Control
Requires a camera. Uses MediaPipe Hands for real-time gesture recognition in the browser:

| Gesture | Action |
|---------|--------|
| 👊 Fist | Forward |
| ✋ Open Palm | Stop / Reverse |
| 👈 Palm Tilt Left | Turn Left |
| 👉 Palm Tilt Right | Turn Right |
| ✌️ Peace Sign | Use Power-up 1 |
| 🤟 Three Fingers | Use Power-up 2 |
| 👍 Thumbs Up | Boost |

### 3. Voice Control
Requires a microphone. Uses Web Speech API for voice command recognition:

- "forward" / "go"
- "back" / "stop"
- "left" / "turn left"
- "right" / "turn right"
- "use powerup" / "activate"

### 4. Android App
Compatible with the Android client from the original ocean-clean-swarm project, connected via WebSocket.

---

## ⚙️ Configuration

### Main Config Files

| File | Description |
|------|-------------|
| `config/arena.yaml` | Main config (for real hardware) |
| `config/arena.mock.local.yaml` | Mock mode config (hardware-free) |
| `config/maps/blue_cycle.json` | Map definition (Blue Cycle arena) |
| `config/surveys/*.json` | Field survey data (for real-world calibration) |

### Common Config Options

```yaml
# Network settings
network:
  ws_port: 8765          # WebSocket port
  web_port: 8080         # HTTP web port
  wifi_ssid: "OpenNet-2.4G"  # WiFi SSID

# Camera settings
camera:
  backend: "mock"        # auto / orbbec / opencv / mock
  width: 1280
  height: 720
  fps: 30
  detection_noise: false # Detection noise simulation

# Game settings
game:
  default_mode: "open"   # open / 2p2ai / 3p1ai / 4p0ai
  duration_s: 100.0      # Match duration (seconds)
  game_mode: "classic"   # classic / timed_challenge / endless / survival / team_2v2

# Power-up system
powerups:
  enabled: true
  max_powerups: 3        # Max power-ups on field
  inventory_mode: false  # Inventory mode toggle
  max_inventory_size: 3  # Inventory capacity

# Level system
levels:
  enabled: true
  current_level_id: "beginner_bay"
```

### Feature Toggles

- **Power-ups on/off**: `powerups.enabled: true/false`
- **Level system on/off**: `levels.enabled: true/false`
- **Power-up mode**: `powerups.inventory_mode: true/false`
- **Detection noise**: `camera.detection_noise: true`

---

## 🛠️ Development

### Running Tests

```bash
# Run all tests
uv run pytest

# Run a specific test file
uv run pytest tests/test_powerups.py

# Verbose output
uv run pytest -v

# Run async tests (pytest-asyncio is configured)
uv run pytest tests/test_e2e_hub.py
```

### Project Structure

```
ocean-swarm-evolution/
├── src/
│   └── ose/
│       ├── main.py              # Entry point
│       ├── config.py            # Config loading & definitions
│       ├── protocol.py          # Communication protocol
│       ├── edge_agent.py        # Edge device agent
│       ├── openwrt_config.py    # OpenWrt config sync
│       ├── game/                # Game core modules
│       │   ├── engine.py        # Game engine
│       │   ├── powerups.py      # Power-up system
│       │   ├── levels.py        # Level system
│       │   ├── dynamic_obstacles.py  # Dynamic obstacles
│       │   └── ai_bot.py        # AI bot
│       ├── hub/                 # Communication hub
│       │   ├── ws_server.py     # WebSocket server
│       │   ├── fleet_manager.py # Fleet manager
│       │   ├── arm_bridge.py    # Arm bridge
│       │   └── dog_bridge.py    # Dog bridge
│       ├── vision/              # Vision processing
│       │   ├── camera.py        # Camera capture
│       │   ├── marker_tracker.py # ArUco marker tracker
│       │   ├── tracker.py       # SORT multi-object tracker
│       │   └── field_detector.py # Field detector
│       └── web/                 # Web server
│           ├── dashboard.py     # Dashboard / referee view
│           ├── monitor.py       # Monitor / admin panel
│           ├── lan_guard.py     # LAN security guard
│           ├── qr.py            # QR code generation
│           └── static/          # Frontend static assets
│               ├── dashboard.html
│               ├── play.html
│               ├── monitor.html
│               └── gesture_controller.js
├── tests/                       # Test cases
├── config/                      # Config files
│   ├── arena.yaml
│   ├── arena.mock.local.yaml
│   ├── maps/
│   └── surveys/
├── pyproject.toml               # Project config
└── uv.lock                      # Dependency lockfile
```

### Extension Guide

#### Adding a New Power-up

1. Add the new type to `PowerupType` enum in `src/ose/game/powerups.py`
2. Add configuration in `POWERUP_CONFIGS` (duration, color, icon, etc.)
3. Implement the power-up effect logic in `PowerupManager`
4. Add serialization in the `to_dict()` method

```python
class PowerupType(str, Enum):
    NEW_POWERUP = "new_powerup"

POWERUP_CONFIGS[PowerupType.NEW_POWERUP] = {
    "duration": 5.0,
    "color": "#ff0000",
    "icon": "🌟",
    "name": "New Power-up",
}
```

#### Adding a New Level

Add a new `LevelConfig` in the `_default_levels()` function in `src/ose/game/levels.py`:

```python
LevelConfig(
    level_id="new_level",
    name="New Level Name",
    difficulty=DifficultyLevel.HARD,
    description="Level description",
    island_count=5,
    whirlpool_count=2,
    initial_trash_per_type=3,
    refill_events=[
        RefillEvent(at_elapsed_s=30.0, per_type_count=1),
    ],
    duration_s=120.0,
    unlock_condition=UnlockCondition(
        type=UnlockConditionType.SCORE_THRESHOLD,
        required_level_id="previous_level",
        required_score=50,
    ),
    powerups_enabled=True,
),
```

#### Adding a New Game Mode

1. Add the new mode to the `GameMode` enum in `src/ose/config.py`
2. Add the label in `GAME_MODE_LABELS`
3. Implement mode-specific rules in `src/ose/game/engine.py`

---

## 🙏 Acknowledgments

- **Original Author**: [LiWeny16](https://github.com/LiWeny16) — Thanks to the [ocean-clean-swarm](https://github.com/LiWeny16/ocean-clean-swarm) project for laying such a solid foundation
- **DDC Hackathon** — For providing the creative stage where the original project won 3rd prize
- All developers and players contributing to ocean environmental protection

---

## 📄 License

Forked and extended under the license of the original project.

---

*Ocean Swarm Evolution v0.2.0*
