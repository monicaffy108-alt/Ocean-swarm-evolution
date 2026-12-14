# 🌊 Ocean Swarm Evolution (海洋蜂群·进化版)

> 基于海洋垃圾分类竞技的增强版游戏系统，新增道具系统、关卡模式、手势控制等创新功能

基于原项目 [ocean-clean-swarm](https://github.com/LiWeny16/ocean-clean-swarm)（地瓜DDC黑客松三等奖作品）进行二次开发，在保留原有核心玩法的基础上，全面增强游戏性与交互体验。

---

## ✨ 核心特性

| 类别 | 特性 | 说明 |
|------|------|------|
| 🎮 | **5种游戏模式** | 经典/计时挑战/无尽/生存/2v2组队 |
| 🏆 | **5个关卡系统** | 入门海湾→蓝色循环→迷宫群岛→双漩风暴→深海巨兽 |
| ⚡ | **5种道具** | 加速/护盾/磁铁/减速光环/时间冻结 |
| 👋 | **手势控制** | MediaPipe 手势识别操控小车 |
| 🎤 | **语音控制** | Web Speech API 中文语音指令 |
| 🎯 | **SORT目标跟踪** | 卡尔曼滤波 + 匈牙利算法 |
| 🌊 | **动态障碍物** | 漂浮垃圾岛、移动漩涡、洋流带 |
| 📊 | **检测噪声模拟** | 真实的视觉检测效果模拟 |
| ✨ | **大屏粒子特效** | 得分动画、时间警告、平滑插值 |
| 📱 | **网页玩家端** | 虚拟摇杆 + 道具栏 + 快捷聊天 |

---

## 🏗️ 系统架构

### 整体架构

```
┌─────────────────────────────────────────────────────────────┐
│                      客户端层 (Client)                       │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐    │
│  │ 网页玩家 │  │ 大屏裁判 │  │ Android  │  │  管理后台 │    │
│  │  /play   │  │ /dashboard│ │   App    │  │ /monitor │    │
│  └────┬─────┘  └────┬─────┘  └────┬─────┘  └────┬─────┘    │
└───────┼──────────────┼──────────────┼──────────────┼────────┘
        │   WebSocket  │   WebSocket  │   WebSocket  │
┌───────┴──────────────┴──────────────┴──────────────┴────────┐
│                      Hub 层 (WebSocket)                       │
│  ┌──────────────────────────────────────────────────────┐   │
│  │                  HubWsServer (:8765)                  │   │
│  │  车队管理 / 机械臂桥接 / 机器狗桥接 / 状态广播        │   │
│  └───────────────────────┬──────────────────────────────┘   │
└──────────────────────────┼──────────────────────────────────┘
                           │
┌──────────────────────────┴──────────────────────────────────┐
│                      游戏引擎层 (Game)                       │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐       │
│  │  引擎核心 │ │ 道具系统 │ │ 关卡系统 │ │ 动态障碍 │       │
│  │  engine  │ │ powerups │ │  levels  │ │  dynamic │       │
│  └────┬─────┘ └──────────┘ └──────────┘ └──────────┘       │
└───────┼─────────────────────────────────────────────────────┘
        │
┌───────┴─────────────────────────────────────────────────────┐
│                      视觉层 (Vision)                         │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐       │
│  │  相机采集 │ │ 标记跟踪 │ │ SORT跟踪 │ │ 场地检测 │       │
│  │  camera  │ │ marker   │ │ tracker  │ │ detector │       │
│  └──────────┘ └──────────┘ └──────────┘ └──────────┘       │
└─────────────────────────────────────────────────────────────┘
```

### 核心模块说明

| 模块 | 路径 | 职责 |
|------|------|------|
| **game** | `src/ose/game/` | 游戏核心逻辑，包含引擎、道具、关卡、动态障碍物、AI机器人 |
| **hub** | `src/ose/hub/` | WebSocket 服务器，车队管理、机械臂/机器狗桥接、客户端通信 |
| **vision** | `src/ose/vision/` | 视觉处理，相机采集、ArUco标记跟踪、SORT多目标跟踪、场地检测 |
| **web** | `src/ose/web/` | HTTP 服务器，大屏裁判端、网页玩家端、监控管理后台 |

### 技术栈

- **后端**: Python 3.10+ / asyncio / WebSocket / Pydantic / PyYAML
- **视觉**: OpenCV / ArUco / SORT (卡尔曼滤波 + 匈牙利算法)
- **前端**: 原生 HTML5 / CSS3 / JavaScript (无框架依赖)
- **手势识别**: MediaPipe Hands (浏览器端 CDN 加载)
- **语音识别**: Web Speech API (浏览器端)
- **包管理**: uv
- **测试**: pytest + pytest-asyncio

---

## 🚀 快速开始

### 1. 环境要求

- Python 3.10 ~ 3.12
- uv (推荐) 或 pip
- 可选：摄像头（用于视觉跟踪和手势控制）
- 可选：麦克风（用于语音控制）

### 2. 安装依赖

```bash
# 克隆项目
cd ocean-swarm-evolution

# 使用 uv 安装（推荐）
uv sync

# 或使用 pip
pip install -e .
```

### 3. 运行 Mock 版本（无需硬件）

Mock 模式下，所有车辆和视觉都是模拟的，可以直接体验完整游戏功能。

```bash
# 使用 uv 运行
uv run ose-server --config config/arena.mock.local.yaml --camera mock

# 或使用 Python 直接运行
python -m ose.main --config config/arena.mock.local.yaml --camera mock
```

### 4. 访问页面

启动服务后，通过以下地址访问：

| 页面 | 地址 | 说明 |
|------|------|------|
| 大屏裁判端 | `http://localhost:8080/dashboard` | 游戏主界面，显示场地、得分、计时 |
| 网页玩家端 | `http://localhost:8080/play` | 手机/电脑遥控界面，虚拟摇杆+道具 |
| 监控管理后台 | `http://localhost:8080/monitor` | 系统状态、配置管理、调试工具 |

### 5. 管理员 PIN 设置

管理后台需要管理员权限，通过环境变量设置 PIN：

```bash
export OCEAN_ADMIN_PIN="your-secret-pin"
```

---

## 🎮 游戏模式说明

### 经典模式 (Classic)
标准的海洋垃圾分类竞技模式。在规定时间内，玩家操控小车收集漂浮垃圾并送入对应分类区获得分数。支持多人和 AI 同场竞技。

### 计时挑战 (Timed Challenge)
更短的时间限制，更紧凑的节奏。考验玩家的快速反应和策略规划能力，初始垃圾更多，补充更频繁。

### 无尽模式 (Endless)
没有时间限制，垃圾持续刷新。挑战你的最高分记录，适合练习操作技巧和刷分。

### 生存模式 (Survival)
随着时间推移，难度逐渐增加——更多的障碍物、更快的漩涡、更复杂的地形。坚持越久分数越高。

### 2v2 组队 (Team 2v2)
四人分成两队进行对抗。队友之间可以配合策略，共享道具效果，共同对抗另一支队伍。

---

## 🏆 关卡系统说明

| 关卡 | 难度 | 解锁条件 | 特点 |
|------|------|----------|------|
| **入门海湾** | 简单 | 默认解锁 | 2个岛屿，1个漩涡，6件初始垃圾，120秒，无道具。适合新手熟悉操作 |
| **蓝色循环** | 中等 | 通过入门海湾 | 4个岛屿，1个漩涡，6件初始垃圾，100秒，开启道具系统。经典比赛场地 |
| **迷宫群岛** | 困难 | 蓝色循环得分 ≥ 20 | 6个岛屿形成迷宫航道，1个漩涡，9件初始垃圾，120秒。考验走位 |
| **双漩风暴** | 专家 | 迷宫群岛得分 ≥ 30 | 4个岛屿，**2个漩涡**的危险海域，9件初始垃圾，100秒。高风险高回报 |
| **深海巨兽** | 终极 | 双漩风暴得分 ≥ 40 | 5个岛屿，1个漩涡，含大型垃圾，150秒。需要策略性推送 |

---

## ⚡ 道具系统说明

| 道具 | 图标 | 持续时间 | 效果 | 稀有度 |
|------|------|----------|------|--------|
| **加速** | ⚡ | 5秒 | 移动速度提升 50% | 普通 |
| **护盾** | 🛡 | 8秒 | 免疫一次障碍物碰撞惩罚 | 普通 |
| **磁铁** | 🧲 | 6秒 | 吸引附近的垃圾自动靠近 | 普通 |
| **减速光环** | ❄ | 4秒 | 对范围内的对手施加减速 50% | 普通 |
| **时间冻结** | ⏱ | 3秒 | 冻结所有其他对手的行动 | 稀有 (10%) |

### 道具模式

- **即时激活模式**: 拾取道具后立即生效
- **背包模式**: 拾取的道具存入背包（最多3个），玩家手动选择使用，有2秒使用冷却

---

## 👆 交互方式

### 1. 网页摇杆控制
在手机或电脑浏览器打开玩家端，使用虚拟摇杆操控小车。支持左右油门差分控制，操作流畅。

### 2. 手势控制
需要摄像头支持。使用 MediaPipe Hands 在浏览器端实时识别手势：

| 手势 | 动作 |
|------|------|
| 👊 握拳 | 前进 |
| ✋ 张开手掌 | 停止/后退 |
| 👈 手掌左倾 | 左转 |
| 👉 手掌右倾 | 右转 |
| ✌️ 剪刀手 | 使用道具1 |
| 🤟 三指 | 使用道具2 |
| 👍 点赞 | 加速 |

### 3. 语音控制
需要麦克风支持。使用 Web Speech API 识别中文语音指令：

- "前进" / "冲"
- "后退" / "停"
- "左转" / "向左"
- "右转" / "向右"
- "使用道具" / "放技能"

### 4. Android App
兼容原 ocean-clean-swarm 项目的 Android 客户端，通过 WebSocket 连接控制。

---

## ⚙️ 配置说明

### 主要配置文件

| 文件 | 说明 |
|------|------|
| `config/arena.yaml` | 主配置文件（实机运行） |
| `config/arena.mock.local.yaml` | Mock 模式配置（无硬件运行） |
| `config/maps/blue_cycle.json` | 地图定义（蓝色循环场地） |
| `config/surveys/*.json` | 场地勘测数据（实机标定用） |

### 常用配置项

```yaml
# 网络配置
network:
  ws_port: 8765          # WebSocket 端口
  web_port: 8080         # HTTP 网页端口
  wifi_ssid: "OpenNet-2.4G"  # WiFi 名称

# 相机配置
camera:
  backend: "mock"        # auto / orbbec / opencv / mock
  width: 1280
  height: 720
  fps: 30
  detection_noise: false # 检测噪声模拟

# 游戏配置
game:
  default_mode: "open"   # open / 2p2ai / 3p1ai / 4p0ai
  duration_s: 100.0      # 比赛时长（秒）
  game_mode: "classic"   # classic / timed_challenge / endless / survival / team_2v2

# 道具系统
powerups:
  enabled: true
  max_powerups: 3        # 场上最大道具数
  inventory_mode: false  # 是否开启背包模式
  max_inventory_size: 3  # 背包容量

# 关卡系统
levels:
  enabled: true
  current_level_id: "beginner_bay"
```

### 功能开关

- **开启/关闭道具系统**: `powerups.enabled: true/false`
- **开启/关闭关卡系统**: `levels.enabled: true/false`
- **切换道具模式**: `powerups.inventory_mode: true/false`
- **开启检测噪声**: `camera.detection_noise: true`

---

## 🛠️ 开发相关

### 运行测试

```bash
# 运行所有测试
uv run pytest

# 运行指定测试文件
uv run pytest tests/test_powerups.py

# 显示详细输出
uv run pytest -v

# 运行异步测试（pytest-asyncio 已配置）
uv run pytest tests/test_e2e_hub.py
```

### 项目结构

```
ocean-swarm-evolution/
├── src/
│   └── ose/
│       ├── main.py              # 程序入口
│       ├── config.py            # 配置加载与定义
│       ├── protocol.py          # 通信协议定义
│       ├── edge_agent.py        # 边缘设备代理
│       ├── openwrt_config.py    # OpenWrt 配置同步
│       ├── game/                # 游戏核心模块
│       │   ├── engine.py        # 游戏引擎
│       │   ├── powerups.py      # 道具系统
│       │   ├── levels.py        # 关卡系统
│       │   ├── dynamic_obstacles.py  # 动态障碍物
│       │   └── ai_bot.py        # AI 机器人
│       ├── hub/                 # 通信枢纽
│       │   ├── ws_server.py     # WebSocket 服务器
│       │   ├── fleet_manager.py # 车队管理
│       │   ├── arm_bridge.py    # 机械臂桥接
│       │   └── dog_bridge.py    # 机器狗桥接
│       ├── vision/              # 视觉处理
│       │   ├── camera.py        # 相机采集
│       │   ├── marker_tracker.py # ArUco 标记跟踪
│       │   ├── tracker.py       # SORT 多目标跟踪
│       │   └── field_detector.py # 场地检测
│       └── web/                 # Web 服务
│           ├── dashboard.py     # 大屏/裁判端
│           ├── monitor.py       # 监控管理后台
│           ├── lan_guard.py     # 局域网安全防护
│           ├── qr.py            # 二维码生成
│           └── static/          # 前端静态资源
│               ├── dashboard.html
│               ├── play.html
│               ├── monitor.html
│               └── gesture_controller.js
├── tests/                       # 测试用例
├── config/                      # 配置文件
│   ├── arena.yaml
│   ├── arena.mock.local.yaml
│   ├── maps/
│   └── surveys/
├── pyproject.toml               # 项目配置
└── uv.lock                      # 依赖锁定
```

### 扩展指南

#### 添加新道具

1. 在 `src/ose/game/powerups.py` 的 `PowerupType` 枚举中添加新类型
2. 在 `POWERUP_CONFIGS` 中添加配置（持续时间、颜色、图标等）
3. 在 `PowerupManager` 中实现道具效果逻辑
4. 在 `to_dict()` 方法中添加序列化

```python
class PowerupType(str, Enum):
    NEW_POWERUP = "new_powerup"

POWERUP_CONFIGS[PowerupType.NEW_POWERUP] = {
    "duration": 5.0,
    "color": "#ff0000",
    "icon": "🌟",
    "name": "新道具",
}
```

#### 添加新关卡

在 `src/ose/game/levels.py` 的 `_default_levels()` 函数中添加新的 `LevelConfig`：

```python
LevelConfig(
    level_id="new_level",
    name="新关卡名称",
    difficulty=DifficultyLevel.HARD,
    description="关卡描述",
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

#### 添加新游戏模式

1. 在 `src/ose/config.py` 的 `GameMode` 枚举中添加新模式
2. 在 `GAME_MODE_LABELS` 中添加中文标签
3. 在 `src/ose/game/engine.py` 中实现模式的特殊规则

---

## 🙏 致谢

- **原项目作者**: [LiWeny16](https://github.com/LiWeny16) - 感谢 [ocean-clean-swarm](https://github.com/LiWeny16/ocean-clean-swarm) 项目奠定的坚实基础
- **地瓜DDC黑客松** - 提供了创意迸发的舞台，原项目荣获三等奖
- 所有为海洋环保事业贡献力量的开发者和玩家们

---

## 📄 许可证

基于原项目许可证进行二次开发。

---

*Ocean Swarm Evolution v0.2.0*
