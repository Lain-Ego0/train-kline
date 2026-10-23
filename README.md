# train-kline

把 TensorBoard 的训练标量画成股票式 K 线：一根 K 线对应一个轮次区间，开/高/低/收、均线、成交量、十字光标都按看盘的方式组织。

只读 `events.out.tfevents`，不写入日志目录，可以训练进行中直接打开。

- 在线版（LocoWiki）：<https://locowiki.com/tools/train-kline/>
- 单文件下载：`train-kline.pyz`（约 33 KB，无需安装依赖）

## 快速开始

### 方式一：单文件（推荐）

```bash
python3 train-kline.pyz --logdir ./logs/rsl_rl
```

浏览器打开 <http://127.0.0.1:8791/>。

### 方式二：pipx / uv

```bash
pipx install .
# 或
uv tool install .
train-kline --logdir ./logs/rsl_rl
```

### 方式三：源码直接运行

```bash
python3 train-kline.py --logdir ./logs/rsl_rl
```

## 与 TensorBoard 的关系

train-kline 不替代 TensorBoard，也不修改训练代码。两者读的是同一份 tfevents：

```bash
tensorboard --logdir ./logs/rsl_rl --port 6006
train-kline --logdir ./logs/rsl_rl --port 8791
```

如果希望一条命令同时启动：

```bash
train-kline --logdir ./logs/rsl_rl --tensorboard
```

`--tensorboard` 会在 6006 端口并列拉起 TensorBoard，并在看板右上角加一个入口。TensorBoard 已经是启动状态时会直接复用，不会重复启动。

需要连接已有的 TensorBoard：

```bash
train-kline --logdir ./logs/rsl_rl --tensorboard-url http://127.0.0.1:6006/
```

> 网页版（locowiki.com）只能连接 train-kline 的 8791，不能直接读 TensorBoard 的 6006：TensorBoard 没有为外部站点提供 CORS 接口。

## 和训练一起启动

train-kline 是独立进程，只读文件、只追加读取新写入的记录，不会占用训练端口或 GPU：

```bash
# 终端 A
python3 scripts/train.py Origo-Flat

# 终端 B
python3 train-kline.pyz --logdir ./logs/rsl_rl --tensorboard
```

如果看板比训练先启动，加 `--wait` 等待日志出现：

```bash
python3 train-kline.pyz --logdir ./logs/rsl_rl --wait 3600 --tensorboard
```

长期运行建议用 systemd 或 tmux，示例见 [`examples/systemd/train-kline.service`](examples/systemd/train-kline.service)。

## 接入新的训练工程

train-kline 只依赖 TensorBoard 的标量事件文件，与框架无关。只要训练把 `add_scalar` 写进 tfevents，就能直接看：

| 框架 | 日志目录示例 | 命令 |
|---|---|---|
| rsl_rl / mjlab / Isaac Lab | `logs/rsl_rl/<实验>/<时间戳>/` | `train-kline --logdir logs/rsl_rl` |
| Stable-Baselines3 | `tb_logs/PPO_1/` | `train-kline --logdir tb_logs` |
| PyTorch SummaryWriter | `runs/exp1/` | `train-kline --logdir runs` |
| 自研脚本 | 任意含 `events.out.*` 的目录 | `train-kline --logdir <目录>` |

可选：在运行目录放一个 `run.json`，补全进度与 ETA 所需的信息：

```json
{"name": "Origo AMP walk", "num_envs": 4096, "max_iterations": 20000}
```

rsl_rl 的 `params/agent.yaml`、`params/env.yaml` 会被自动读取，无需额外配置。

更完整的接入方式、进程管理与排错见 [`docs/integration.md`](docs/integration.md)。

## 看板约定

| 项目 | 规则 |
|---|---|
| 一根 K 线 | 一个轮次区间，默认自动选择区间宽度（约 160 根） |
| 开 / 收 | 区间内第一个 / 最后一个采样值 |
| 高 / 低 | 区间内最大值 / 最小值 |
| 涨跌 | 收盘价相对上一根 K 线收盘价 |
| 均线 | MA5 / MA10 / MA20，按收盘价计算 |
| 成交量 | 采样速率（点/分），按区间墙钟时间换算 |
| 分时 | 原始标量折线，最多 1600 点 |

颜色默认红涨绿跌，可切换为绿涨红跌。滚轮缩放、拖动平移、双击复位，悬停显示开/高/低/收、涨跌、振幅、速率和均线。

## 命令行

| 参数 | 说明 |
|---|---|
| `-L, --logdir DIR` | TensorBoard 日志根目录，可重复传入 |
| `--host` / `--port` | 监听地址与端口，默认 `127.0.0.1:8791` |
| `--open` / `--no-open` | 是否自动打开浏览器 |
| `--tensorboard` | 并列启动 TensorBoard |
| `--tensorboard-port` | TensorBoard 端口，默认 6006 |
| `--tensorboard-url` | 复用已有 TensorBoard 地址 |
| `--wait SECONDS` | 尚无日志时最多等待多久 |
| `--allow-origin ORIGIN` | 允许跨域读取的站点来源，可重复传入 |

默认允许 LocoWiki 站点与本地回环地址跨域读取，方便网页版连接。服务只监听 `127.0.0.1`，没有写接口。

## 网页版

LocoWiki 上的页面只负责展示，数据仍由本机服务提供：

1. 本机运行 `train-kline --logdir ... --port 8791`；
2. 打开 <https://locowiki.com/tools/train-kline/>；
3. 输入 `127.0.0.1:8791` 连接。

远程机器训练时用 SSH 隧道把 8791 转发到本地。浏览器建议 Chrome / Edge；HTTPS 页面访问 `http://127.0.0.1` 依赖本地回环豁免，Safari 等浏览器可能更严格。

## 目录结构

```
train-kline/
├── train-kline.py          # 源码运行入口
├── src/train_kline/        # 包源码与前端静态资源
├── scripts/build_zipapp.py # 构建 dist/train-kline.pyz
├── tests/                  # 单元测试
├── docs/integration.md     # 接入、进程管理与排错
└── examples/systemd/       # systemd 示例
```

## 开发

```bash
PYTHONPATH=src python3 -m unittest discover -s tests
python3 scripts/build_zipapp.py
```

## License

MIT
