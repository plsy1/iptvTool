# IPTVtool

一个基于 **SQLite + FastAPI WebUI** 的山东联通 IPTV 频道抓取、回看探测与 M3U 播放列表生成工具。

## 核心特性

- **单文件 SQLite 存储**（`data/iptv.db`）：统一保存频道数据、配置、台名/分组规则、排序、M3U Profile、变更历史与任务日志。
- **现代化 WebUI 控制面板**：
  - **任务控制台**：一键执行 `fetch` / `format` / `playback` / `diff` / `check` / 批量生成 M3U，支持实时进度条、SSE 日志流与任务中止。
  - **M3U Profile 管理**：自由配置多套单播/组播 Profile（支持 `全部地市`、播放器方言 `aptv` / `ku9` / `rtp2httpd` / `all`、自定义代理前缀、按频道号勾选排除），并直接提供 `/m3u/<filename>.m3u` HTTP 订阅链接。
  - **台名规则 & 分组规则**：可视化编辑 + 纯文本 DSL 双模式，内置全库实时试算预览与重名检测。
  - **频道排序 & 变更记录**：支持拖拽/文本批量编辑排序，以及按 `ChannelID` 精确追踪上线/下线/改名历史。
  - **内置定时自动更新**：可在 WebUI 系统配置中开启后台定时抓取与 M3U 刷新。

## Docker 快速部署

设备需能访问 IPTV 专网，默认使用 `host` 网络模式：

```bash
cp .env.example .env
# 如需修改监听端口（例如改为 80），编辑 .env 中的 IPTV_WEB_PORT=80
docker compose pull
docker compose up -d
```

启动后访问 `http://<设备IP>:8000`（或自定义端口），在 **系统配置 → IPTV 账号与鉴权** 中填入机顶盒参数即可开始使用。

持久化目录：
- `./data:/app/data`（保存 `iptv.db`，包含账号配置与全部数据）
- `./playlist:/app/playlist`（保存生成的 `.m3u` 文件）

## 本地运行

```bash
python3 -m venv venv
./venv/bin/pip install -r requirements.txt
./venv/bin/python main.py web --host 0.0.0.0 --port 8000
```

也支持直接使用命令行子命令：

```bash
python main.py fetch
python main.py format
python main.py playback
python main.py diff
python main.py check
python main.py generate --all-profiles
```
