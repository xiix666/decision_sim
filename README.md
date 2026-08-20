# Sentry Decision Simulator 使用教程

## 首次使用（环境安装）

```bash
bash setup_env.sh
```

> 该脚本自动安装 Python 依赖（PyQt6、matplotlib 等）并编译 `rm_interfaces` + `sentry_simulator`。仅需运行一次。

## 日常编译

```bash
bash build_and_run.sh
```

> 清空旧构建 → 重新编译三个包。修改代码后运行此命令即可。

## 启动仿真器

```bash
bash run_simulator.sh
```

## 联调步骤

1. **先启动待测试的 ROS 2 决策节点**
2. **再启动仿真器**，点击「开始发布」
3. 仿真器发布裁判、相机和导航相关输入，并在地图与输出面板展示决策节点的输出

---

## 界面概览

| 区域 | 功能 |
|------|------|
| **左侧 — 配置面板** | 三个 Tab：裁判数据、相机数据、其他话题 |
| **右上 — 地图** | map_uc 场地地图，实时显示目标点/自身/敌方 |
| **中段 — Rosbag** | 录制回放控制（加载/播放/暂停/停止 + 进度条） |
| **右下 — 输出** | 结构化面板（最新输出值）+ 实时日志 |

---

## 基本使用流程

1. **配置参数** — 在三个 Tab 中设置各字段数值（默认已填入合理值）
2. **点击「开始发布」** — 仿真器以 10Hz 持续发布所有话题，`game_progress=4` 触发决策程序行为树
3. **观察输出** — `/goal_pose` 目标点在地图上以 **红点** 标记；结构化面板和日志显示所有决策输出
4. **运行中修改** — 改动任意字段后按 **Enter**，修改即时生效；改 `stage_remain_time` 会重置倒计时
5. **点击「停止发布」** — 停止所有话题

---

## 地图操作

| 操作 | 效果 |
|------|------|
| **左键单击** | 设置哨兵 TF 位置（`map→base_link`，蓝色 ●） |
| **右键单击空白处** | 弹出对话框 → 选相机和兵种 → 标记敌方位置（绿色 ▲） |
| **右键单击绿色标记** | 删除该敌方标记，同步清空对应 CameraMsg 槽位 |
| **滚轮** | 缩放地图（以鼠标位置为中心） |
| **中键拖动** | 平移地图 |
| **⛶ 弹出地图** | 将地图弹出为独立窗口，再次点击收回 |

地图标记图例：
- 🔴 **红色圆点** — 决策输出的导航目标点 `/goal_pose`
- 🔵 **蓝色实心圆** — 哨兵自身位置（来自 TF `map→base_link`）
- 🟢 **绿色三角** — 手动右键标记的敌方位置
- 🟠 **橙色菱形** — 相机检测到的敌方（CameraMsg），带兵种标签

---

## 热键

| 按键 | 功能 |
|------|------|
| **Enter** | 即时应用当前所有配置修改到发布中；改了 `stage_remain_time` 会从新值重新计时 |

---

## Rosbag 回放

仿真器内置 rosbag2 回放器，可加载 bag 文件按原始时间戳回放。

**操作：**
1. 点击「📂 加载 Bag」→ 选择 rosbag2 目录
2. 点击「▶ 播放」开始回放（播放时自动停止仿真器常规发布，避免冲突）
3. 「⏸ 暂停」/「⏹ 停止」控制回放

**回放时仿真器的行为：**
- bag 里的**输入话题**（`/receiveLLC_pack`、`/gimbal_camera_topic`、`/sentry/lock_enemy`、`/cmd_vel_base`、`/tf` 等）重新发布给决策程序，同时实时填入左侧输入框
- `/tf` 里的 `map→base_link` 变换会更新地图蓝色自身标记
- 相机检测到的敌方会以橙色菱形显示在地图上
- 决策程序的输出（`/goal_pose` 等）由决策程序实时产生，显示为红色目标点

**用途：** 对比 bag 里原始场景和决策程序实时输出的目标点，判断决策是否正确。

**生成测试 bag：**

```bash
# 单目标测试 bag（20s）
/usr/bin/python3.10 sentry_simulator/scripts/gen_test_bag.py
# → /tmp/test_sentry_bag

# 多目标测试 bag（30s，5 个敌方 + 移动自身位姿）
/usr/bin/python3.10 sentry_simulator/scripts/gen_multi_bag.py
# → /tmp/test_multi_bag
```

---

## 话题说明

**仿真器发布（输入给决策程序）：**
`/receiveLLC_pack`、`/gimbal_camera_topic`、`/sentry/lock_enemy`、`/cmd_vel_base`、
`/goal_pose_op`、`/radar/sentry/proposed_goal`、`/decision_change`、`/aim_enable_nav`、TF `map→base_link`

**仿真器订阅显示（决策程序输出）：**
`/goal_pose`、`/nav_pack`、`/status_pack`、`/sentry/radar/nav_feedback`、`/enemy_invincible`、`/rm_task`

---

## 保存/加载配置

点击「保存」→ 导出 JSON；点击「加载」→ 恢复。退出时自动保存到 `~/.sentry_simulator/last_config.json`。

---

## 联调提示

默认配置将 `game_progress` 设为 **4**。`stage_remain_time` 从发布开始按真实时间逐秒递减；在 GUI 里修改后按 Enter 会从新值重新计时。

---

## 项目文件速览

| 文件 | 用途 |
|------|------|
| `setup_env.sh` | 首次环境安装（安装 Python 依赖 + 编译） |
| `build_and_run.sh` | 重新编译接口与仿真器包 |
| `run_simulator.sh` | 启动仿真器 GUI |
| `sentry_simulator/scripts/gen_test_bag.py` | 生成单目标测试 bag |
| `sentry_simulator/scripts/gen_multi_bag.py` | 生成多目标测试 bag |
| `map_uc.png` / `map_uc.yaml` | 地图文件（自动搜索，放在项目根目录即可） |
