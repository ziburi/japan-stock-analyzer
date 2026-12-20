import streamlit as st
import pandas as pd
import yfinance as yf
import plotly.graph_objects as go
import plotly.express as px
from stock_data import get_sector_data
from config import SECTORS

st.set_page_config(page_title="日本株比較ツール", layout="wide")

# カスタムCSSで見た目を調整
st.markdown("""
    <style>
    .main {
        background-color: #f8f9fa;
    }
    .stMetric {
        background-color: #ffffff;
        padding: 20px;
        border-radius: 15px;
        box-shadow: 0 4px 12px rgba(0,0,0,0.08);
        border: 1px solid #eef0f2;
    }
    .stDataFrame {
        border: 1px solid #eef0f2;
        border-radius: 15px;
        background-color: #ffffff;
    }
    </style>
    """, unsafe_allow_html=True)

# タイトル
st.title("🇯🇵 日本株 セクター比較")

# --- 市場指標セクション ---
st.subheader("📈 市場指標")
try:
    indices = {
        "日経平均": "^N225",
        "S&P500": "^GSPC",
        "ドル円": "JPY=X"
    }
    
    col1, col2, col3 = st.columns(3)
    
    index_results = {}
    for label, ticker in indices.items():
        # 2週分取得してスパークラインを作成
        data = yf.download(ticker, period='2w', interval='1d', progress=False)
        
        if not data.empty:
            # マルチインデックス（複数銘柄取得時など）を解消して単純なDataFrameにする
            if isinstance(data.columns, pd.MultiIndex):
                data.columns = data.columns.get_level_values(0)
            
            # Close列を確実に取得
            if 'Close' in data.columns:
                close_series = data['Close']
                # データが少なくとも2件以上あるか確認
                if len(close_series) >= 2:
                    val = float(close_series.iloc[-1])
                    prev_val = float(close_series.iloc[-2])
                    change = val - prev_val
                    pct = (change / prev_val) * 100
                    spark = close_series.iloc[-10:].tolist()
                    index_results[label] = {
                        "val": val,
                        "change": change,
                        "pct": pct,
                        "spark": spark
                    }
                else:
                    # 1件しかデータがない場合
                    val = float(close_series.iloc[-1])
                    index_results[label] = {
                        "val": val,
                        "change": 0.0,
                        "pct": 0.0,
                        "spark": [val]
                    }
            else:
                index_results[label] = "データなし"
        else:
            index_results[label] = "データ取得失敗"

    with col1:
        res = index_results.get("日経平均")
        if res and isinstance(res, dict):
            st.metric("日経平均", f"{res['val']:.2f}", f"{res['change']:,.0f} ({res['pct']:+.2f}%)")
            fig = go.Figure(data=go.Scatter(y=res['spark'], mode='lines', line=dict(color='#2e7d32', width=3)))
            fig.update_layout(height=60, margin=dict(l=0, r=0, t=0, b=0), paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)')
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.write(res if res else "データ取得失敗")

    with col2:
        res = index_results.get("S&P500")
        if res and isinstance(res, dict):
            st.metric("S&P500", f"{res['val']:.2f}", f"{res['change']:,.0f} ({res['pct']:+.2f}%)")
            fig = go.Figure(data=go.Scatter(y=res['spark'], mode='lines', line=dict(color='#2e7d32', width=3)))
            fig.update_layout(height=60, margin=dict(l=0, r=0, t=0, b=0), paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)')
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.write(res if res else "データ取得失敗")

    with col3:
        res = index_results.get("ドル円")
        if res and isinstance(res, dict):
            st.metric("ドル円", f"{res['val']:.2f}", f"{res['change']:,.0f} ({res['pct']:+.2f}%)")
            fig = go.Figure(data=go.Scatter(y=res['spark'], mode='lines', line=dict(color='#2e7d32', width=3)))
            fig.update_layout(height=60, margin=dict(l=0, r=0, t=0, b=0), paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)')
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.write(res if res else "データ取得失敗")

except Exception as e:
    st.warning(f"市場指標の取得中にエラーが発生しました: {e}")

st.divider()

# --- セクター比較セクション ---
st.subheader("🔍 セクター別重要銘柄比較")
st.write("主要なセクターごとの主要銘柄を比較します。")

# サイドバー
with st.sidebar:
    st.header("⚙️ 設定")
    
    # セクター選択
    selected_sector = st.selectbox("セクターを選択してください", list(SECTORS.keys()))
    
    # 表示項目の設定
    show_ticker = st.checkbox("ティッカーを表示", value=True)
    show_weekly_avg = st.checkbox("週平均価格を表示", value=True)
    
    # 更新ボタン
    refresh_button = st.button("データを手動更新")

# データ取得
df = None
if selected_sector:
    if 'df_cache' not in st.session_state or st.session_state.get('last_sector') != selected_sector or refresh_button:
        with st.spinner(f'{selected_sector} のデータを取得中...'):
            df = get_sector_data(selected_sector)
            st.session_state['df_cache'] = df
            st.session_state['last_sector'] = selected_sector

if df is not None and not df.empty:
    # 表示用のデータフレーム作成
    display_df = pd.DataFrame({
        "銘柄名": df['name'],
        "ティッカー": df['ticker'],
        "現在価格": df['price'].apply(lambda x: f"{x:,.0f}円" if pd.notna(x) else "N/A"),
        "前日比": df['change_amount'],
        "週平均価格": df['weekly_avg'].apply(lambda x: f"{x:,.0f}円" if pd.notna(x) else "N/A")
    })

    # 前日比を数値型に強制変換
    display_df['前日比'] = pd.to_numeric(display_df['前日比'], errors='coerce')

    # 必要な列の抽出
    final_cols = ["銘柄名"]
    if show_ticker:
        final_cols.append("ティッカー")
    final_cols.append("現在価格")
    final_cols.append("前日比")
    if show_weekly_avg:
        final_cols.append("週平均価格")
    
    # 必要な列だけのデータフレームを作成
    filtered_df = display_df[final_cols].copy()

    # スタイル適用用の関数
    def color_change(s):
        results = []
        for v in s:
            if pd.isna(v):
                results.append("")
            elif v >= 0:
                results.append('color: #2e7d32; font-weight: bold')
            else:
                results.append('color: #d32f2f; font-weight: bold')
        return pd.Series(results, index=s.index)

    # スタイルを適用
    styled_df = filtered_df.style.format({
        '前日比': '{:,.0f}円'
    }).apply(color_change, subset=['前日比'])

    st.dataframe(styled_df, use_container_width=True, hide_index=True)
    
    st.info(f"※データはYahoo Financeから取得しています。リアルタイムではありません。")
else:
    st.error("データの取得に失敗しました。もう一度お試しください。")
