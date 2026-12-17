import streamlit as st
import pandas as pd
from config import SECTORS
from stock_data import get_sector_data

# アプリのタイトル設定
st.set_page_config(page_title="日本株セクター比較ダッシュボード", layout="wide")

st.title("📊 日本株セクター比較ダッシュボード")
st.markdown("セクターを選択して、主要企業の動きを比較しましょう。")

# サイドバーでセクターを選択
sector_list = list(SECTORS.keys())
selected_sector = st.sidebar.radio("比較したいセクターを選択してください", sector_list)

if selected_sector:
    st.subheader(f"🔍 セクター: {selected_sector}")
    
    # データ取得
    with st.spinner('データを取得中...'):
        df = get_sector_data(selected_sector)
    
    if df is not None and not df.empty:
        # 表示の調整
        # 株価を「円」として整形
        df['price'] = df['price'].apply(lambda x: f"{x:,.0f}円" if x else "N/A")
        # 変動率を「%」として整形
        df['change_pct'] = df['change_pct'].apply(lambda x: f"{x:+.2f}%" if x is not None else "0.00%")
        # 時価総額を「億円」単位に変換（概算）
        df['market_cap'] = df['market_cap'].apply(lambda x: f"{x/100000000:,.0f}億円" if x else "N/A")
        
        # メインの表を表示
        st.dataframe(df, use_container_width=True)
        
        # グラフの表示
        st.divider()
        st.subheader("📈 前日比の比較（騰落率）")
        
        # グラフ用に数値データのみのDFを再作成
        df_graph = get_sector_data(selected_sector)
        if not df_graph.empty:
            # グラフ用には文字列ではない数値が必要
            df_graph_numeric = df_graph.copy()
            df_graph_numeric['change_pct'] = df_graph_numeric['change_pct'].apply(lambda x: float(x) if isinstance(x, float) else 0.0)
            
            st.bar_chart(data=df_graph_numeric, x="name", y="change_pct")
    else:
        st.warning("データが取得できませんでした。銘柄コードが正しいか、ネットワーク接続を確認してください。")
else:
    st.info("サイドバーからセクターを選択してください。")
