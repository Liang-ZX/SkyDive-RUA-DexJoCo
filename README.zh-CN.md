# SkyDive-RUA-DexJoCo

[English](README.md) · **简体中文** · [SkyDive 提示词](Skydive.md) · [任务图集](#任务图集)

这是我们为 **SkyDive** 做的首个灵巧手操作实验场。智能体可以像人一样看浏览器画面、按键移动手腕、协调四根手指，在 DexJoCo 的 11 个任务中尝试抓取和双手配合。SkyDive 需要单独运行，手动体验只需要浏览器。

![四视图操作界面中，右手的拇指和食指夹住了黄色插销](preview.png)

*任务 9，随机种子 0。演示用一串普通按键把插销提了起来，下一步才是对准底座并插入。*

## 怎样判断抓稳了？

手指旁边亮起黄点，可能只是碰到了桌面。试着把手腕抬高几毫米，同时观察俯视图和指尖近景，看物体是否跟着手一起移动。**智能体思考时，物理世界仍在运行。** 如果抓得太松，下一帧里物体就可能已经滑落。

每只 Allegro 灵巧手有 16 个关节。操作者可以先调整手腕的六自由度位姿，选择一种协同手型，再逐步收紧，最后微调某根手指。应用把这些按键转换成 DexJoCo 的单手 23 维或双手 46 维动作。

## 快速开始

仿真端需要 Linux、Bash、Git、[uv](https://docs.astral.sh/uv/)、Python 3.12 和可用的 EGL 驱动。浏览器可以运行在另一台电脑上。体验任务无需下载示范数据集。

在仓库根目录运行以下命令。

```bash
./setup.sh
./run.sh
```

打开 [http://127.0.0.1:8765](http://127.0.0.1:8765)。安装脚本会把[指定版本的 DexJoCo 1](https://github.com/brave-eai/dexjoco/tree/1f877edf4ff00e5ae6ab2afc1083e0e8db01ad6a) 独立检出到 `DexJoCo/`，把仿真与测试依赖装入 `.venv312/`。如果已有的上游仓库版本不匹配或含本地修改，脚本会停止并保留原文件。

### 第一次上手

1. 选择 **9 · Dual · Assembly**，使用默认种子 0。按 **Shift+R** 并确认，开始新一轮。
2. 按 **H** 切到指尖近景，再按 **Shift+D** 播放抬升演示。再次按 **Shift+D** 会停止发送演示动作，物理仿真继续。
3. 按 **4** 切到精细模式，轻按 **E** 抬高 10 毫米。观察右手指尖和俯视图。按 **P** 可以撤销上一个物理动作。
4. 切换任务前点击 **Save trace** 保存记录。想让智能体自己尝试，可以复制[抬升练习](Skydive.md#practice)或[完整装配提示词](Skydive.md#task-9)。

<details>
<summary><strong>远程 Linux 服务器与本地浏览器</strong></summary>

在服务器上运行一次 `./setup.sh`。用 `./run.sh` 前台启动，或用 `./start.sh` 在 tmux 中保持服务运行。后者依赖 tmux 和 curl。停止后台服务可执行 `tmux kill-session -t '=dex-rua'`。

在本地电脑执行下面的命令，将 `user@host` 换成实际 SSH 地址。使用自定义 SSH 端口时，在 `ssh` 后加上 `-p 端口号`。

```bash
ssh -o ExitOnForwardFailure=yes -N -L 127.0.0.1:8765:127.0.0.1:8765 user@host
```

保持终端打开。若本地 8765 已被占用，将转发参数改成 `127.0.0.1:8766:127.0.0.1:8765`，再访问 [localhost:8766](http://127.0.0.1:8766)。服务只监听回环地址，所有标签页共享一个仿真实例，请一次只让一个操作者控制。

在配置了 SSH 密钥的 Mac 或 Linux 上，可以用启动器自动启动远程服务、转发端口并打开浏览器。自定义端口可写入 SSH 别名。远程目录默认为 `~/SkyDive-RUA-DexJoCo`，也可以把不含空格的绝对路径作为第二个参数传入。

```bash
bash DexRUA.command my-ssh-alias
```

</details>

## 本地录屏

点击 **Save trace** 旁的 **Record**，或按 **Shift+V** 开始录制。红色停止按钮会显示录制时长。再次点击按钮或按 **Shift+V**，浏览器会将无声视频保存到本机下载目录。若自动下载被拦截，点击 **Download again** 重新下载。

视频包含相机视图、右侧控制栏、手部状态和按键记录，不包含其他窗口、浏览器工具栏或桌面。浏览器在本地编码，优先使用 MP4，不支持时尝试 WebM。录制期间请保持标签页可见，刷新或关闭前先停止录制。长时间录制会占用浏览器内存。需要 JSON 动作记录时，请另点 **Save trace**。

## 键盘操作

点击页面并切换到英文输入法。每次短按发送一次指令，长按不会重复。界面按钮上也标出了对应按键。

| 按键 | 功能 |
| --- | --- |
| `[` / `]` | 上一个 / 下一个任务。切换会清空轨迹和撤销历史。 |
| `1` / `2` / `3` | 左手 / 右手 / 双手同令。单手任务只使用右手。 |
| `4` / `5` / `6` | 精细 / 中等 / 粗调。平移 10 / 30 / 100 毫米，旋转 5 / 15 / 30°，闭合量每步变化 5 / 20 / 50 个百分点，单指调节 0.1 / 0.3 / 0.5 弧度。 |
| `W S A D` / `Q E` | 世界坐标下对应俯视图的上、下、左、右，以及降低、抬升。 |
| `J L` / `K I` / `U O` | 分别控制横滚、俯仰、偏航，每组按键依次为负转、正转。 |
| `M` | 在世界坐标和手腕局部坐标之间切换，同时影响平移和旋转。 |
| `7` / `8` / `9` / `0` | 捏取 / 三指抓取 / 包握 / 钩握。切换时从 35% 闭合量开始，并清除单指微调。 |
| `X` / `Z` / `Y` | 收紧 / 放松 / 完全张开。 |
| `C V B N` | 选择食指、中指、无名指或拇指。 |
| `F G` / `R T` | 伸展、弯曲所选手指，或减小、增大指根关节角度。 |
| `H` / `Tab` / `Esc` | 切换指尖近景 / 轮流放大视图 / 恢复四视图。 |
| `Space` / `P` | 停止演示并保持当前目标 / 撤销物理动作，最多可撤销 100 次。 |
| `Shift+R` / `Shift+D` | 用相同种子重置 / 启停种子 0 的装配抬升演示。 |

**怎么看反馈？** Δ 表示目标和实测手腕位姿之间的位置误差与角度误差。连续按键会累加目标。如果误差正在缩小，可以等机械臂跟上再大幅调整。手型旁的百分比是指令值，手指下方的进度条反映实际弯曲程度的估计值。

## 任务图集

在顶部菜单选择任务，或直接运行 `./run.sh --task click_mouse --seed 1`。点击任务名可查看完整界面截图。

| ID | 任务 | 目标 |
| --- | --- | --- |
| 0 | [water_plant](previews/water_plant.png) | 拿起喷壶给植物浇水。 |
| 1 | [fold_glasses](previews/fold_glasses.png) | 折叠眼镜并放入眼镜盒。 |
| 2 | [click_mouse](previews/click_mouse.png) | 将鼠标移到紫色鼠标垫上并按下左键。 |
| 3 | [pinch_tongs](previews/pinch_tongs.png) | 拿起夹钳并连续开合三次。 |
| 4 | [pick_bucket](previews/pick_bucket.png) | 把食品盒放进桶里，再提起桶。 |
| 5 | [hammer_nail](previews/hammer_nail.png) | 用锤子将钉子敲入木板。 |
| 6 | [bimanual_microwave_cook](previews/bimanual_microwave_cook.png) | 将食物放入微波炉，关门并启动。 |
| 7 | [bimanual_unlock_ipad](previews/bimanual_unlock_ipad.png) | 扶住平板，输入 123 解锁。 |
| 8 | [bimanual_hanoi](previews/bimanual_hanoi.png) | 完成汉诺塔最后两步。 |
| 9 | [bimanual_assembly](previews/bimanual_assembly.png) | 一手持底座，另一手将插销插入孔中。 |
| 10 | [bimanual_photograph](previews/bimanual_photograph.png) | 将相机对准标志，按下快门。 |

## 实时运行与评测

- **更新频率**　控制循环目标为 50 Hz，界面上的 FPS 表示浏览器实际画面刷新率。渲染和网络延迟会影响智能体看到动作结果的速度。默认使用原始网格，`./run.sh --fast` 仅简化显示副本的网格。
- **任务计时**　全部 11 个任务均不限步数和时间，时钟显示已用仿真时间。任务要求的接触和保持时长仍然有效。触发任务规则导致 **Failed** 时，按 **Shift+R** 重试。只有 **Success** 表示完成。
- **轨迹**　Save trace 导出 JSON，包含任务、种子、按键序列、按键生效的仿真步、控制周期和结果。撤销会回退当前轨迹。空格也是有效按键。
- **适用范围**　这是独立开发的浏览器界面。控制器使用上游 Gymnasium 环境的无图像模式，应用另行提供多视角和撤销功能。拍照任务中，相机机身的小屏幕在此模式下不刷新。抬升演示只完成部分任务，目前没有 SkyDive 端到端成功率或正式基准成绩。

## 验证与致谢

运行 `./verify.sh` 可检查上游版本、任务注册表、控制器及覆盖 11 个任务的上游测试。切换测试会重置场景，请使用独立测试服务。

```bash
# 终端 1
./run.sh --port 8766
# 终端 2
.venv312/bin/python test_switch.py --port 8766
```

本项目基于 [DexJoCo](https://github.com/brave-eai/dexjoco) 和 [MuJoCo](https://github.com/google-deepmind/mujoco)。仿真环境、机器人模型和任务定义来自独立检出的 DexJoCo 仓库。上游版权和许可见 [DexJoCo 许可证](LICENSE.DexJoCo)。
