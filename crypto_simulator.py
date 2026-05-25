import streamlit as st
import pandas as pd
import altair as alt
import numpy as np  # 💡 1. NumPyを一番上でインポート
import time

# =========================================================
# 💡 2. 【新機能】未来の仮想通貨チャートを全自動で生成する関数
# =========================================================
def generate_future_scenarios():
    """過去データと、4つの未来シナリオ（乱数による価格推移）を自動生成する関数"""
    # 過去データ期間（2023-01-01 〜 2026-05-22）
    hist_dates = pd.date_range(start="2023-01-01", end="2026-05-22")
    N_hist = len(hist_dates)
    
    # 過去のスタート価格と現在の価格（シミュレーション用の初期値）
    prices = {
        "btc": {"start": 2200000, "current": 10000000},
        "eth": {"start": 150000, "current": 500000},
        "xrp": {"start": 45, "current": 90}
    }
    
    hist_data = {"date": hist_dates.strftime("%Y-%m-%d")}
    highs = {}
    
    for coin, p in prices.items():
        # 金融工学のモデル：始点と終点を結びつつ、中間にランダムな波（ボラティリティ）を発生させる
        log_start, log_curr = np.log(p["start"]), np.log(p["current"])
        trend = np.linspace(log_start, log_curr, N_hist)
        noise = np.random.normal(0, 0.03, N_hist).cumsum()
        noise = noise - (np.arange(N_hist) / N_hist) * noise[-1] # 終点のズレを補正
        
        simulated_prices = np.exp(trend + noise)
        hist_data[coin] = simulated_prices
        highs[coin] = simulated_prices.max() # 過去の最高値を記憶
        prices[coin]["last"] = simulated_prices[-1]

    df_hist = pd.DataFrame(hist_data)
    
    # 未来データ期間（2026-05-23 〜 2031-09-30）
    future_dates = pd.date_range(start="2026-05-23", end="2031-09-30")
    N_fut = len(future_dates)
    
    # 各パターンのファイル名と、過去最高値からの到達倍率
    patterns = {
        "pattern1.csv": 1.0,  # 最高値と同等
        "pattern2.csv": 1.5,  # 最高値の1.5倍
        "pattern3.csv": 2.0,  # 最高値の2.0倍
        "pattern4.csv": 5.0   # 最高値の5.0倍
    }
    
    for filename, multiplier in patterns.items():
        fut_data = {"date": future_dates.strftime("%Y-%m-%d")}
        for coin, p in prices.items():
            log_start = np.log(p["last"])
            target_price = highs[coin] * multiplier
            log_target = np.log(target_price)
            
            trend = np.linspace(log_start, log_target, N_fut)
            noise = np.random.normal(0, 0.04, N_fut).cumsum() # 未来はボラティリティを高めに設定
            noise = noise - (np.arange(N_fut) / N_fut) * noise[-1] 
            
            fut_data[coin] = np.exp(trend + noise)
            
        df_fut = pd.DataFrame(fut_data)
        
        # 過去と未来を結合してCSVに上書き保存
        df_combined = pd.concat([df_hist, df_fut], ignore_index=True)
        df_combined.to_csv(filename, index=False)


# === 🌟 ページ設定 ===
st.set_page_config(page_title="仮想通貨 積立シミュレーター", layout="wide")

# === 🎨 アプリのタイトル ===
st.title("🚀 仮想通貨 積立シミュレーター")
st.subheader("(100万円ストップ機能付き)")
st.markdown("毎月4回の定期積立で、未来の資産はどうなる？")


# === ⚙️ サイドバー（設定画面） ===
st.sidebar.header("⚙️ シミュレーション設定")

# 1. 積立の基本単位を設定（初期値250円）
base_unit = st.sidebar.number_input("💰 積立の基本単位 (円):", min_value=10, value=250, step=10)

# 2. 基本単位に連動して各通貨の1回あたりの購入額を計算 (5 : 3 : 1)
btc_fund = base_unit * 5
eth_fund = base_unit * 3
xrp_fund = base_unit * 1

# 3. サイドバーに積立ルールと計算結果をわかりやすく掲載
st.sidebar.markdown(f"""
---
### 📅 積立頻度と各通貨の積立額
* **積立日**: 毎月 **4日、14日、21日、28日** (固定)
* **1回あたりの積立額 (比率 BTC 5 : ETH 3 : XRP 1)**:
  * **BTC**: {btc_fund:,} 円 (月換算: {btc_fund * 4:,} 円)
  * **ETH**: {eth_fund:,} 円 (月換算: {eth_fund * 4:,} 円)
  * **XRP**: {xrp_fund:,} 円 (月換算: {xrp_fund * 4:,} 円)
  * 🛍️ **1回あたりの合計投資額**: {btc_fund + eth_fund + xrp_fund:,} 円
""")

# 開始年の設定
years_list = [str(y) for y in range(2023, 2033)]
start_year = st.sidebar.selectbox("📅 開始する年を選んでください:", years_list, index=2)
month_options = [f"{i:02d}" for i in range(1, 13)]
start_month = st.sidebar.selectbox("📅 開始する月を選んでください:", month_options, index=10)
start_date_str = f"{start_year}-{start_month}"

# 目標金額の入力欄
target_amount = st.sidebar.number_input("🎯 目標評価額 (円):", min_value=100000, value=1000000, step=100000)

# 100万円ストップ設定
st.sidebar.divider()
st.sidebar.subheader("オプション機能")
stop_at_1m = st.sidebar.checkbox("🛑 評価額100万円を超えたら積立終了", value=False)

# 未来のシナリオ設定
use_future = st.sidebar.checkbox("🚀 未来予測を含める（〜2031年9月）", value=False)

if use_future:
    scenario = st.sidebar.radio(
        "シミュレーションする未来を選んでください:",
        [
            "① 2031年に過去最高値(100%)に到達",
            "② 2031年に過去最高値の150%に到達",
            "③ 2031年に過去最高値の200%に到達",
            "④ 2031年に過去最高値の500%に到達"
        ]
    )

    if "①" in scenario:
        csv_file = "pattern1.csv"
    elif "②" in scenario:
        csv_file = "pattern2.csv"
    elif "③" in scenario:
        csv_file = "pattern3.csv"
    else:
        csv_file = "pattern4.csv"
else:
    csv_file = "pattern1.csv"


# =========================================================
# 💡 3. 【新機能】「データ更新ボタン」をサイドバーの最下部に設置
# =========================================================
st.sidebar.divider()
if st.sidebar.button("🔄 未来予測データを更新する"):
    with st.spinner("未来予測シナリオを再計算・更新しています..."):
        # 定義したCSV生成関数を呼び出す
        generate_future_scenarios()
        st.sidebar.success("✅ 4つのシナリオデータを最新化しました！")
        st.toast("未来予測データを更新しました！", icon="🚀")


# ==========================================
# 📊 データ読み込みとシミュレーション計算
# ==========================================
# 最初だけCSVがないエラーを防ぐため、存在しなければ自動生成する
import os
if not os.path.exists("pattern1.csv"):
    generate_future_scenarios()

df = pd.read_csv(csv_file)
df = df[df["date"] >= f"{start_date_str}-01"].copy()

if not use_future:
    df = df[df["date"] <= "2026-05-22"].copy()
else:
    df = df[df["date"] <= "2031-09-30"].copy()

# 結果保存用の箱
results = {
    "btc_保有": [], "btc_投資額": [],
    "eth_保有": [], "eth_投資額": [],
    "xrp_保有": [], "xrp_投資額": [],
    "全体_評価額": []
}

# 状態管理用の変数
holdings = {"btc": 0.0, "eth": 0.0, "xrp": 0.0}
highs = {"btc": 0.0, "eth": 0.0, "xrp": 0.0}
drop_stage = {"btc": 0, "eth": 0, "xrp": 0} 
stop_date = None

# 追加購入の総回数と総金額をカウントする箱
total_spot_count = 0
total_spot_amount = 0

# 🔄 日次ループ計算
for idx, row in df.iterrows():
    current_date = row["date"]
    daily_total_value = 0.0
    
    # 日付の文字列から「日」の数字だけを抜き出す
    day_num = int(current_date.split("-")[2])
    
    # 4日、14日、21日、28日のいずれかか判定する
    is_invest_day = day_num in [4, 14, 21, 28]
    
    for code in ["btc", "eth", "xrp"]:
        current_price = row[code]
        
        # --- 1. 基本の積立設定 ---
        if code == "btc":
            fund_per_time = btc_fund
        elif code == "eth":
            fund_per_time = eth_fund
        else:
            fund_per_time = xrp_fund
            
        # 積立日なら購入、それ以外は一旦0円
        this_day_fund = fund_per_time if is_invest_day else 0
        
        # --- 2. 最高値の更新と段階のリセット ---
        if current_price > highs[code]:
            highs[code] = current_price
            drop_stage[code] = 0  # 最高値を更新したら、下落段階をリセット
            
        # --- 3. 🚨 段階的暴落ナンピン（スポット買い）ロジック ---
        if highs[code] > 0:
            spot_buy_amount = 0 # この日に発動したスポット購入額を一時保存
            
            # 80%下落
            if drop_stage[code] == 3 and current_price <= highs[code] * 0.20:
                spot_buy_amount = fund_per_time * 4
                drop_stage[code] = 4
            # 60%下落
            elif drop_stage[code] == 2 and current_price <= highs[code] * 0.40:
                spot_buy_amount = fund_per_time * 4
                drop_stage[code] = 3
            # 40%下落
            elif drop_stage[code] == 1 and current_price <= highs[code] * 0.60:
                spot_buy_amount = fund_per_time * 4
                drop_stage[code] = 2
            # 20%下落
            elif drop_stage[code] == 0 and current_price <= highs[code] * 0.80:
                spot_buy_amount = fund_per_time * 2
                drop_stage[code] = 1

            # もしスポット購入が発動していたら、回数と金額をカウントアップ！
            if spot_buy_amount > 0:
                this_day_fund += spot_buy_amount
                total_spot_count += 1
                total_spot_amount += spot_buy_amount

        # --- 4. 数量追加と評価額計算 ---
        holdings[code] += this_day_fund / current_price
        daily_total_value += holdings[code] * current_price
        
        # 履歴保存
        results[f"{code}_保有"].append(holdings[code])
        results[f"{code}_投資額"].append(this_day_fund)
        
    results["全体_評価額"].append(daily_total_value)
    
    # 🛑 目標金額ストップ判定
    if stop_at_1m and daily_total_value >= target_amount:
        stop_date = current_date
        break

# === 結果をデータフレームに統合 ===
df = df.iloc[:len(results["全体_評価額"])].copy()

for code in ["btc", "eth", "xrp"]:
    df[f"{code}_積立_保有"] = results[f"{code}_保有"]
    df[f"{code}_積立_投資額"] = pd.Series(results[f"{code}_投資額"]).cumsum().tolist()
    df[f"{code}_積立_評価"] = df[f"{code}_積立_保有"] * df[code]

df["ポートフォリオ_積立_評価額"] = results["全体_評価額"]
df["ポートフォリオ_積立_投資額"] = df["btc_積立_投資額"] + df["eth_積立_投資額"] + df["xrp_積立_投資額"]


# ==========================================
# 🏆 最終結果の表示
# ==========================================
st.divider()
final_row = df.iloc[-1]
final_accum_val = final_row["ポートフォリオ_積立_評価額"]
total_invested_fixed = final_row["ポートフォリオ_積立_投資額"]
accum_profit = final_accum_val - total_invested_fixed

st.subheader("🏁 オリジナルプランの最終運用成果")

# --- 1. 全体の合計結果（2列表示） ---
col_total1, col_total2 = st.columns(2)

with col_total1:
    st.metric(
        label="🤝 分散・積立投資の最終評価額", 
        value=f"{int(final_accum_val):,} 円", 
        delta=f"{int(accum_profit):+,} 円 ({ (accum_profit/total_invested_fixed)*100 :.1f} %)"
    )

with col_total2:
    if stop_date is not None:
        label_text = f"💰 積立投資の元金合計 (🎉 {stop_date} 目標達成!)"
    else:
        label_text = "💰 積立投資の元金合計"
        
    # HTMLを使って元金合計の横にスポット購入の履歴を小さく表示
    html_total = f"""
    <div>
        <p style="font-size: 14px; margin-bottom: 0px; opacity: 0.7;">{label_text}</p>
        <p style="font-size: 2.25rem; font-weight: 600; margin-top: 0px; margin-bottom: 0px;">
            {int(total_invested_fixed):,} 円 <span style="font-size: 1rem; font-weight: 400; opacity: 0.7;">(内追加購入: {total_spot_count}回 / {int(total_spot_amount):,}円)</span>
        </p>
    </div>
    """
    st.markdown(html_total, unsafe_allow_html=True)

st.write("") 

# --- 2. 各通貨の内訳（HTMLを使ったカスタムデザイン） ---
st.markdown("#### 🪙 通貨別の最終運用内訳")
col_btc, col_eth, col_xrp = st.columns(3)

def draw_custom_metric(label, eval_val, hold_val, hold_unit, invest_val):
    profit = eval_val - invest_val
    pct = (profit / invest_val) * 100 if invest_val > 0 else 0
    color = "#09ab3b" if profit >= 0 else "#ff2b2b"
    arrow = "▲" if profit >= 0 else "▼"
    sign = "+" if profit >= 0 else ""
    
    html = f"""
    <div>
        <p style="font-size: 14px; margin-bottom: 0px; opacity: 0.7;">{label}</p>
        <p style="font-size: 1.8rem; font-weight: 600; margin-top: 0px; margin-bottom: 0px;">
            {int(eval_val):,} 円 <span style="font-size: 1rem; font-weight: 400; opacity: 0.7;">(保有: {hold_val} {hold_unit})</span>
        </p>
        <p style="font-size: 1rem; color: {color}; font-weight: 500; margin-top: 0px;">
            {arrow} {sign}{int(profit):,} 円 ({pct:.1f}%)
        </p>
    </div>
    """
    st.markdown(html, unsafe_allow_html=True)

with col_btc:
    draw_custom_metric(
        label="🧡 ビットコイン (BTC)",
        eval_val=final_row["btc_積立_評価"],
        hold_val=f"{final_row['btc_積立_保有']:.4f}",
        hold_unit="BTC",
        invest_val=final_row["btc_積立_投資額"]
    )

with col_eth:
    draw_custom_metric(
        label="💙 イーサリアム (ETH)",
        eval_val=final_row["eth_積立_評価"],
        hold_val=f"{final_row['eth_積立_保有']:.4f}",
        hold_unit="ETH",
        invest_val=final_row["eth_積立_投資額"]
    )

with col_xrp:
    draw_custom_metric(
        label="🖤 リップル (XRP)",
        eval_val=final_row["xrp_積立_評価"],
        hold_val=f"{final_row['xrp_積立_保有']:,.2f}",
        hold_unit="XRP",
        invest_val=final_row["xrp_積立_投資額"]
    )


# ==========================================
# 📈 グラフの描画
# ==========================================
st.divider()

# グラフ用のデータ整形（Melt）
df_melt = df.melt(
    id_vars=["date"], 
    value_vars=["btc_積立_評価", "eth_積立_評価", "xrp_積立_評価", "ポートフォリオ_積立_投資額"],
    var_name="種類", 
    value_name="金額"
)

# グラフの作成
chart = alt.Chart(df_melt).mark_line().encode(
    x=alt.X("date:N", title="日付"),
    y=alt.Y("金額:Q", title="金額 (円)"),
    color=alt.Color("種類:N", scale=alt.Scale(
        domain=["btc_積立_評価", "eth_積立_評価", "xrp_積立_評価", "ポートフォリオ_積立_投資額"],
        range=['#F7931A', '#627EEA', '#23292F', '#999999']
    )),
    tooltip=["date", "種類", alt.Tooltip("金額:Q", format=",d")]
).interactive()

st.altair_chart(chart, use_container_width=True)

st.divider()


# ==========================================
# 📈 各通貨の価格チャート
# ==========================================
st.subheader("📈 同期間の各仮想通貨の価格チャート")
tab1, tab2, tab3 = st.tabs(["ビットコイン (BTC)", "イーサリアム (ETH)", "リップル (XRP)"])

with tab1:
    btc_chart = alt.Chart(df).mark_line(color='#F7931A', strokeWidth=2).encode(
        x=alt.X("date:N", title="日付"),
        y=alt.Y("btc:Q", title="価格 (円)", scale=alt.Scale(zero=False)),
        tooltip=["date:N", "btc:Q"]
    ).interactive()
    st.altair_chart(btc_chart, use_container_width=True)

with tab2:
    eth_chart = alt.Chart(df).mark_line(color='#627EEA', strokeWidth=2).encode(
        x=alt.X("date:N", title="日付"),
        y=alt.Y("eth:Q", title="価格 (円)", scale=alt.Scale(zero=False)),
        tooltip=["date:N", "eth:Q"]
    ).interactive()
    st.altair_chart(eth_chart, use_container_width=True)

with tab3:
    xrp_chart = alt.Chart(df).mark_line(color='#23292F', strokeWidth=2).encode(
        x=alt.X("date:N", title="日付"),
        y=alt.Y("xrp:Q", title="価格 (円)", scale=alt.Scale(zero=False)),
        tooltip=["date:N", "xrp:Q"]
    ).interactive()
    st.altair_chart(xrp_chart, use_container_width=True)