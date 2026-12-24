import numpy as np
import pandas as pd
import streamlit as st
import yfinance as yf
import plotly.graph_objects as go
import plotly.express as px
import time
from zoneinfo import ZoneInfo

from stock_data import get_sector_data
from config import SECTORS

st.set_page_config(page_title="日本株比較ツール", layout="wide")

st.markdown("""
<style>
.main { background-color: #fdfdfd; }
.stMetric {
    background-color: #ffffff; padding: 20px; border-radius: 15px;
    box-shadow: 0 4px 12px rgba(0,0,0,0.08); border: 1px solid #eef0f2;
}
.stDataFrame { border: 1px solid #eef0f2; border-radius: 15px; background-color: #ffffff; }
</style>
""", unsafe_allow_html=True)

st.title("🇯🇵 日本株 セクター比較")


def confirmed_closes(data, ticker):
    """市場の終値確定前は当日分を除き、確定日足だけを返す。"""
    if data.empty or "Close" not in data:
        return pd.Series(dtype="float64")
    close = data["Close"]
    if isinstance(close, pd.DataFrame):
        close = close.iloc[:, 0]
    close = pd.to_numeric(close, errors="coerce").dropna()
    if close.empty:
        return close

    market = {
        "^N225": ("Asia/Tokyo", 15, 30),
        "^GSPC": ("America/New_York", 16, 10),
        "JPY=X": ("America/New_York", 17, 10),
    }
    timezone, close_hour, close_minute = market[ticker]
    now = pd.Timestamp.now(tz=ZoneInfo(timezone))
    last_date = pd.Timestamp(close.index[-1])
    if last_date.tzinfo is not None:
        last_date = last_date.tz_convert(timezone)
    before_close = now.hour < close_hour or (now.hour == close_hour and now.minute < close_minute)
    if last_date.date() == now.date() and before_close:
        close = close.iloc[:-1]
    return close


# 市場指標
st.subheader("📈 市場指標")
indices = {"日経平均": "^N225", "S&P500": "^GSPC", "ドル円": "JPY=X"}
cols = st.columns(3)
for (label, ticker), col in zip(indices.items(), cols):
    with col:
        try:
            data = yf.download(ticker, period="5d", interval="1d", progress=False, auto_adjust=False)
            close = confirmed_closes(data, ticker)
            if close.empty:
                st.warning(f"{label}の価格データがありません。")
                continue
            value = float(close.iloc[-1])
            if len(close) >= 2:
                previous = float(close.iloc[-2])
                change = value - previous
                pct = change / previous * 100 if previous else 0.0
            else:
                change, pct = 0.0, 0.0
            st.metric(label, f"{value:,.2f}", f"{change:+,.2f} ({pct:+.2f}%)")
            fig = go.Figure(go.Scatter(y=close.tail(5), mode="lines", line=dict(color="#2e7d32", width=3)))
            fig.update_layout(height=65, margin=dict(l=0, r=0, t=0, b=0),
                              paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                              xaxis=dict(visible=False), yaxis=dict(visible=False))
            st.plotly_chart(fig, use_container_width=True)
        except Exception as exc:
            st.warning(f"{label}の取得中にエラーが発生しました: {exc}")

st.divider()
st.subheader("🔍 セクター別重要銘柄比較")
st.write("主要なセクターごとの主要銘柄を比較します。")

with st.sidebar:
    st.header("⚙️ 設定")
    sector_names = list(SECTORS.keys())
    if not sector_names:
        st.error("config.py の SECTORS にセクターが登録されていません。")
        st.stop()
    selected_sector = st.selectbox("セクターを選択してください", sector_names)
    show_ticker = st.checkbox("ティッカーを表示", value=True)
    show_weekly_avg = st.checkbox("週平均価格を表示", value=True)
    refresh_button = st.button("データを手動更新")

cache_key = f"sector_df_{selected_sector}"
fetched_key = f"{cache_key}_fetched_at"
last_fetched = st.session_state.get(fetched_key, 0)
needs_refresh = refresh_button or cache_key not in st.session_state or time.time() - last_fetched >= 60

if needs_refresh:
    with st.spinner(f"{selected_sector} のデータを取得中..."):
        st.session_state[cache_key] = get_sector_data(selected_sector)
        st.session_state[fetched_key] = time.time()

df = st.session_state[cache_key]
if df is None or df.empty:
    st.warning("株価データを取得できませんでした。ティッカーや通信状況を確認してください。")
    st.stop()

# データ列を補完し、表示用の日本語カラムを作成
required = ["name", "ticker", "price", "price_date", "change_amount", "change_pct", "weekly_avg"]
for column in required:
    if column not in df.columns:
        df[column] = np.nan

for column in ["price", "change_amount", "change_pct", "weekly_avg"]:
    df[column] = pd.to_numeric(df[column], errors="coerce")

display_df = pd.DataFrame({
    "銘柄名": df["name"].fillna(df["ticker"]),
    "ティッカー": df["ticker"],
    "終値日": df["price_date"],
    "終値": df["price"],
    "前日比": df["change_amount"],
    "騰落率": df["change_pct"],
    "週平均価格": df["weekly_avg"],
})

col_left, col_right = st.columns([2, 1])
with col_left:
    bar_df = display_df[["銘柄名", "終値"]].dropna(subset=["終値"])
    if not bar_df.empty:
        fig_bar = px.bar(bar_df, x="銘柄名", y="終値",
                         title=f"{selected_sector} 主要銘柄終値比較",
                         labels={"終値": "価格（円）"}, color="銘柄名",
                         color_discrete_sequence=px.colors.qualitative.Pastel)
        fig_bar.update_layout(height=400, margin=dict(l=20, r=20, t=40, b=20))
        st.plotly_chart(fig_bar, use_container_width=True)
    else:
        st.info("棒グラフに表示できる価格データがありません。")

with col_right:
    st.markdown("#### 📊 騰落率ランキング")
    ranking_df = display_df.sort_values("騰落率", ascending=False, na_position="last")
    rank_display = ranking_df[["銘柄名", "前日比", "週平均価格", "騰落率"]].copy()
    styled_rank = rank_display.style.format({
        "前日比": "{:,.0f}円", "週平均価格": "{:,.0f}円", "騰落率": "{:+.2f}%"
    }, na_rep="-").map(
        lambda value: "color: #2e7d32; font-weight: bold" if pd.notna(value) and value > 0
        else ("color: #d32f2f; font-weight: bold" if pd.notna(value) and value < 0 else ""),
        subset=["前日比", "騰落率"]
    )
    st.dataframe(styled_rank, use_container_width=True, hide_index=True)

st.markdown("---")
st.subheader("📋 詳細データ")
final_cols = ["銘柄名"]
if show_ticker:
    final_cols.append("ティッカー")
final_cols.extend(["終値日", "終値", "前日比"])
if show_weekly_avg:
    final_cols.append("週平均価格")
final_df_base = display_df[final_cols].copy()

styled_final = final_df_base.style.format({
    "終値": "{:,.2f}円", "前日比": "{:+,.2f}円", "週平均価格": "{:,.2f}円"
}, na_rep="-").map(
    lambda value: "color: #2e7d32; font-weight: bold" if pd.notna(value) and value > 0
    else ("color: #d32f2f; font-weight: bold" if pd.notna(value) and value < 0 else ""),
    subset=["前日比"]
)
st.dataframe(styled_final, use_container_width=True, hide_index=True)
st.caption("※価格はYahoo Financeの最新確定終値です。場中の現在値ではありません。")

