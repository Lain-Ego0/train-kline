# 彩蛋上线｜训练行情：像看股票一样看训练曲线

![训练行情发布封面](./release-cover.png)

LocoWiki 首页新增了一个小彩蛋「训练行情」。它读取 TensorBoard 的 `tfevents`，把每个轮次区间聚成一根 K 线：开 / 高 / 低 / 收、MA5/10/20、成交量、十字光标，reward、跟踪误差、判别器都能像看盘一样看。

- **只读日志**：不写入训练目录，不占 GPU，训练进行中可以实时刷新。
- **与 TensorBoard 并存**：`--tensorboard` 可以一条命令并列拉起，右上角一键切换。
- **网页即用**：不用安装前端，浏览器连接本机 `8791` 就能进入 K 线模式。

## 30 秒上手

1. 下载单文件：[train-kline.pyz](https://locowiki.com/tools/train-kline/train-kline.pyz)
2. 启动本地服务：

   ```bash
   python3 train-kline.pyz --logdir ./logs/rsl_rl --tensorboard
   ```

3. 打开 <https://locowiki.com/tools/train-kline/>，输入 `127.0.0.1:8791`，点击连接。

## 注意

- 网页连接的是 train-kline 的 `8791`，不是 TensorBoard 的 `6006`；TensorBoard 没有为外部站点提供 CORS 接口。
- 首次连接时浏览器会询问本地网络权限，选择「允许」即可。
- 入口在首页操作区：开始阅读 / 文档 / 资源下载 / **训练行情** / GitHub 仓库。

---

## 一句话版（群公告）

> 【彩蛋上线】训练行情：把强化学习训练曲线看成 K 线。
> 读 TensorBoard 的 tfevents，开/高/低/收、均线、成交量都有，训练中可实时刷新，不干涉训练。
> 用法：下载 train-kline.pyz → `python3 train-kline.pyz --logdir ./logs/rsl_rl --tensorboard` → 打开 locowiki.com/tools/train-kline/ 连接 127.0.0.1:8791。
