# app.py
import io
import math

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(page_title="CSV 折线图查看器", layout="wide")
st.title("📈 CSV 折线图查看器")

# 自动识别的尝试顺序：utf-8-sig 兼容带 BOM 的 UTF-8；gb18030 是 GBK/GB2312 的超集；
# latin-1 兜底（永不失败）。utf-16 不参与盲试（它能把任意偶数长度字节"成功"解码成乱码），
# 仅在检测到 BOM 或 NUL 字节时才尝试。
ENCODING_CHAIN = ["utf-8-sig", "gb18030", "big5", "latin-1"]
ENCODING_OPTIONS = ["自动", "utf-8", "gbk", "gb18030", "big5", "utf-16", "latin-1"]

# 超过该行数时均匀降采样绘图，避免大文件拖垮浏览器
MAX_PLOT_POINTS = 50_000


def decode_bytes(raw: bytes, encoding: str):
    """解码 CSV 字节。encoding 为「自动」时依次尝试常见编码。返回 (文本, 实际编码)。"""
    if encoding != "自动":
        return raw.decode(encoding), encoding
    chain = ENCODING_CHAIN
    # UTF-16 BOM，或文本 CSV 中不该出现的 NUL 字节（无 BOM 的 UTF-16 特征）
    if raw.startswith((b"\xff\xfe", b"\xfe\xff")) or b"\x00" in raw[:64]:
        chain = ["utf-16"] + chain
    for enc in chain:
        try:
            return raw.decode(enc), enc
        except UnicodeError:
            continue
    raise UnicodeDecodeError("auto", raw, 0, len(raw), "无法识别文件编码")


@st.cache_data(show_spinner=False)
def load_csv(file, encoding: str):
    raw = file.getvalue()
    text, used_enc = decode_bytes(raw, encoding)
    df = pd.read_csv(io.StringIO(text))
    return df, used_enc


uploaded = st.file_uploader("上传 CSV 文件", type=["csv"])
if not uploaded:
    st.stop()

# 换新文件时重置预览行数
if st.session_state.get("last_file_id") != uploaded.file_id:
    st.session_state.last_file_id = uploaded.file_id
    st.session_state.preview_rows = 100

encoding = st.selectbox(
    "文件编码",
    ENCODING_OPTIONS,
    help="默认自动识别；中文 Excel 导出的 CSV 若出现乱码，可手动改为 GBK",
)

try:
    df, used_enc = load_csv(uploaded, encoding)
except UnicodeDecodeError:
    st.error("无法解码文件：请在上方手动选择其他编码（如 GBK / UTF-16）后重试。")
    st.stop()
except pd.errors.EmptyDataError:
    st.error("文件为空，或没有可解析的数据。")
    st.stop()
except pd.errors.ParserError as e:
    st.error(f"CSV 格式解析失败，请检查文件是否完整、分隔符是否为逗号。详情：{e}")
    st.stop()

if df.empty:
    st.warning("文件只有表头，没有数据行。")
    st.stop()

if encoding == "自动":
    st.caption(f"已自动识别编码：{used_enc}")

all_cols = df.columns.tolist()
numeric_cols = df.select_dtypes(include=["number"]).columns.tolist()

# ========== 数据预览：可折叠加载 ==========
preview_rows = st.session_state.get("preview_rows", 100)

with st.expander("📄 数据预览（点击展开）"):
    st.dataframe(df.head(preview_rows))
    if preview_rows < len(df):
        cols = st.columns([10, 20])          # 让按钮靠左
        with cols[0]:
            if st.button("加载更多（+100 行）", help="点击预览下 100 行数据", key="load_more"):
                st.session_state.preview_rows = preview_rows + 100
                st.rerun()

# ========== 绘图配置 ==========
st.subheader("折线图配置")
col1, col2 = st.columns([1, 3])

with col1:
    # X 轴：可选 None
    x_sel = st.selectbox("X 轴（选 None 则用索引）", ["None"] + all_cols)

    # Y 轴：多选
    y_sel = st.multiselect("Y 轴（多选）", numeric_cols, default=numeric_cols[:3])

    if not y_sel:
        st.warning("请至少选择一列 Y 轴数据")
        st.stop()

# 大文件降采样，保证绘图流畅
df_plot = df
if len(df) > MAX_PLOT_POINTS:
    stride = math.ceil(len(df) / MAX_PLOT_POINTS)
    df_plot = df.iloc[::stride]
    st.info(f"数据共 {len(df):,} 行，已每 {stride} 行取 1 点，降采样至 {len(df_plot):,} 点绘图。")

# 准备 X 数据
if x_sel == "None":
    x_data = list(range(len(df_plot)))
    x_name = "index"
else:
    x_data = df_plot[x_sel]
    x_name = x_sel

# 画图
fig = go.Figure()
for col in y_sel:
    fig.add_trace(go.Scatter(x=x_data, y=df_plot[col], mode="lines", name=col))

fig.update_layout(
    title=f"折线图：{', '.join(y_sel)}",
    xaxis_title=x_name,
    yaxis_title="值",
    # 不用 "x unified"：Streamlit 1.32 内置 plotly.js 的 unified hover 实测每次悬停
    # 卡 6 秒（与点数无关，5k 点同样卡）；"x" 模式同样显示各曲线同 x 的值，仅 0.09 秒。
    hovermode="x",
    template="plotly_white",
)
st.plotly_chart(fig, use_container_width=True)
