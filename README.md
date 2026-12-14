# Csv-liner-chart
CsvPlotter 是一款高效、易用的 CSV 数据折线图绘制工具。它能快速将 CSV 文件中的数据转化为直观的折线图，支持个性化配置，满足数据分析、科研等场景的可视化需求。

## 在线使用（静态版，推荐）

**https://xilb.github.io/Csv-liner-chart/**

- 纯前端：CSV 仅在浏览器内解析，不上传任何服务器
- 编码自动识别（utf-8 / gbk / gb18030 / big5 / utf-16 / latin-1），可手动覆盖
- X 轴可选（None 用索引；自动识别数值 / 时间 / 类别轴），Y 轴多选数值列（默认前 3 列）
- 悬停十字准星 tooltip、滚轮与拖拽缩放、底部缩放滑条、图例开关、导出 PNG
- 超过 50,000 行均匀降采样 + ECharts LTTB 像素级降采样；实测 43,212 行：解析+首绘约 0.45s，缩放约 20ms，悬停同帧响应
- 数据预览（每次 100 行，可加载更多）；列选择按文件名记忆

## 部署

GitHub Pages：main 分支 `/docs` 目录，push 后自动发布，无需服务器、无休眠与限流。
图表引擎多源加载：npmmirror → staticfile → 本地 vendored 兜底（实测国内 CDN 0.1~4s，
直连 github.io 仅 ~14KB/s；离线或海外时本地副本兜底）。

## Streamlit 版（旧）

`app.py` + `requirements.txt`，可部署到 Streamlit Community Cloud；本地运行 `streamlit run app.py`。
注意：Community Cloud 的 push webhook 当前返回 403，更新代码后需在应用管理页手动 Reboot。

## 测试

```bash
pytest tests/test_static_smoke.py   # 需 playwright + chromium；未安装时自动 skip
```
