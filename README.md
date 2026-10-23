# 训练行情 · K 线看板

把 TensorBoard 的标量曲线聚合成股票式 K 线，用看盘的交互查看训练过程。
只读本地 `events.out.tfevents`，不修改训练日志，也不依赖训练环境。

与 Zeroth-Origo 各仓库无关，放在工作区之外独立运行。

## 启动

```bash
cd ~/train-kline
python3 server.py
```

默认参数：工作区 `/home/zero/Zeroth-Origo`，地址 `127.0.0.1:8791`，启动后自动打开浏览器。

指定训练目录或端口：

```bash
python3 server.py --run /home/zero/Zeroth-Origo/origo-rl-mjlab/logs/rsl_rl/origo_amp_recovery/2026-10-23_12-49-30 --port 8791
```

| 参数 | 说明 |
|---|---|
| `--workspace` | 训练日志根目录，默认 `/home/zero/Zeroth-Origo` |
| `--run` | 默认选中的训练目录（绝对路径或相对工作区） |
| `--host` / `--port` | 监听地址与端口 |
| `--no-open` | 不自动打开浏览器 |

只使用 Python 标准库，无需安装依赖。

## K 线口径

| 项目 | 规则 |
|---|---|
| 一根 K 线 | 一个轮次区间，默认按「自动」选择区间宽度，使全图约 160 根 |
| 开 / 收 | 区间内第一个 / 最后一个采样值 |
| 高 / 低 | 区间内最大值 / 最小值 |
| 涨跌 | 收盘价相对上一根 K 线收盘价 |
| 均线 | MA5 / MA10 / MA20，按收盘价计算 |
| 成交量 | 采样速率（点/分），按区间墙钟时间换算，平方根缩放 |
| 分时 | 原始标量折线（最多 1600 点），无成交量面板 |

颜色默认红涨绿跌，可切换为绿涨红跌；切换只影响显示。

## 交互

- 左侧选择训练任务，顶部同步切换。
- 右侧「指标行情」按前缀分组，支持搜索；点击任意指标切换主图。
- 图上滚轮缩放、按住拖动平移、双击复位。
- 悬停显示区间开/高/低/收、涨跌、振幅、采样速率与均线。
- 右上角设置自动刷新间隔（5 / 10 / 30 秒或关闭）；训练进行中会显示 LIVE。

## 文件

```
train-kline/
├── server.py        # HTTP 服务与 API
├── tfevent.py       # tfevents 增量解析（最小 protobuf 实现）
├── runs.py          # 训练目录发现与参数快照
├── kline.py         # 标量序列 → K 线 / 分时
└── static/
    ├── index.html
    ├── style.css
    ├── app.js       # 状态、请求与行情面板
    └── chart.js     # Canvas 绘图与交互
```
