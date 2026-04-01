"""
Loto6 分析ツール (Streamlit版)
KYO's LOTO6 サイトのCSVから直近30回分のデータを取得・分析する
データソース: https://loto6.thekyo.jp/data/loto6.csv
"""

import streamlit as st
import pandas as pd
import requests
from datetime import date
import io

# ── 定数 ──────────────────────────────────────────────
CSV_URL = "https://loto6.thekyo.jp/data/loto6.csv"
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    )
}
TARGET_ROWS = 30
RECENT_ROWS = 10

# ── データ取得（キャッシュ付き・1時間で自動更新） ──────────
@st.cache_data(ttl=3600, show_spinner=False)
def fetch_loto6_csv():
    """
    CSVをダウンロードして直近30回分を返す。
    st.cache_data により1時間キャッシュされる。
    戻り値: (DataFrame or None, エラーメッセージ)
    """
    try:
        resp = requests.get(CSV_URL, headers=HEADERS, timeout=15)
        resp.raise_for_status()

        df_all = pd.read_csv(
            io.StringIO(resp.content.decode("shift-jis")),
            header=0,
            usecols=[0, 1, 2, 3, 4, 5, 6, 7],
        )
        df_all.columns = ["回号", "開催日", "n1", "n2", "n3", "n4", "n5", "n6"]
        df_all = df_all.dropna()
        df_all["回号"] = df_all["回号"].astype(int)
        df_all = df_all.sort_values("回号", ascending=False).reset_index(drop=True)
        return df_all.head(TARGET_ROWS), ""

    except requests.exceptions.RequestException as e:
        return None, f"通信エラー: {e}"
    except Exception as e:
        return None, f"データ解析エラー: {e}"


# ── 分析関数 ───────────────────────────────────────────
def get_number_counts(df):
    all_nums = pd.concat([df[c] for c in ["n1", "n2", "n3", "n4", "n5", "n6"]])
    counts = all_nums.astype(int).value_counts()
    return counts.reindex(range(1, 44), fill_value=0)


def get_hot_cold(df, top_n=7):
    counts = get_number_counts(df)
    return counts.nlargest(top_n).index.tolist(), counts.nsmallest(top_n).index.tolist()


def get_sum_trend(df, n=RECENT_ROWS):
    recent = df.head(n).copy()
    recent["合計"] = recent[["n1", "n2", "n3", "n4", "n5", "n6"]].astype(int).sum(axis=1)
    return recent[["回号", "開催日", "合計"]].reset_index(drop=True)


# ── UI部品 ─────────────────────────────────────────────
def number_badge(n, color="#1a73e8"):
    return (
        f'<span style="display:inline-flex;align-items:center;justify-content:center;'
        f'width:44px;height:44px;border-radius:50%;background:{color};color:white;'
        f'font-size:18px;font-weight:bold;margin:4px;">{n}</span>'
    )


def render_numbers(numbers, color="#1a73e8"):
    html = "".join(number_badge(n, color) for n in numbers)
    st.markdown(f'<div style="display:flex;flex-wrap:wrap;gap:4px;">{html}</div>',
                unsafe_allow_html=True)


# ── メインアプリ ───────────────────────────────────────
def main():
    st.set_page_config(page_title="Loto6 分析ツール", page_icon="🎱", layout="centered")

    st.markdown("""
    <style>
        .block-container { padding: 1rem 1rem 2rem; max-width: 600px; }
        .section-title {
            font-size: 1.1rem; font-weight: bold;
            border-left: 4px solid #1a73e8;
            padding-left: 8px; margin: 1.2rem 0 0.6rem;
        }
        .latest-info {
            background: linear-gradient(135deg, #1a73e8, #0d47a1);
            color: white; border-radius: 12px;
            padding: 16px; margin-bottom: 1rem;
        }
        .sum-card {
            background: #f8f9fa; border-radius: 8px;
            padding: 10px 14px; margin: 4px 0;
            display: flex; justify-content: space-between;
        }
    </style>
    """, unsafe_allow_html=True)

    st.markdown("# 🎱 Loto6 分析ツール")
    st.markdown(f"**今日の日付:** {date.today().strftime('%Y年%m月%d日')}")

    # ─── 更新ボタン ───
    col_btn, col_status = st.columns([1, 3])
    with col_btn:
        if st.button("🔄 データ更新", use_container_width=True):
            fetch_loto6_csv.clear()   # キャッシュをクリアして再取得
            st.rerun()
    with col_status:
        st.caption("データは自動で1時間ごとに更新されます")

    # ─── データ取得 ───
    with st.spinner("データ読み込み中..."):
        df, err = fetch_loto6_csv()

    if df is None or df.empty:
        st.error(f"データ取得失敗: {err}")
        st.stop()

    # ─── 最新回の情報 ───
    latest = df.iloc[0]
    latest_nums = [int(latest[f"n{i}"]) for i in range(1, 7)]

    st.markdown(
        f'<div class="latest-info">'
        f'<div style="font-size:0.85rem;opacity:0.85;">最新結果</div>'
        f'<div style="font-size:1.5rem;font-weight:bold;">第 {int(latest["回号"])} 回</div>'
        f'<div style="font-size:0.9rem;opacity:0.85;">{latest["開催日"]}</div>'
        f'</div>',
        unsafe_allow_html=True,
    )

    # ─── 最新当選番号 ───
    st.markdown('<div class="section-title">🔢 最新当選番号</div>', unsafe_allow_html=True)
    render_numbers(latest_nums, "#1a73e8")

    # ─── ホット/コールドナンバー ───
    hot, cold = get_hot_cold(df, top_n=7)
    counts = get_number_counts(df)

    st.markdown('<div class="section-title">🔥 ホットナンバー（直近30回）</div>', unsafe_allow_html=True)
    st.caption("出現頻度が高い数字")
    render_numbers(hot, "#d32f2f")
    st.markdown("<small>" + "　".join(f"**{n}** ({counts[n]}回)" for n in hot) + "</small>",
                unsafe_allow_html=True)

    st.markdown('<div class="section-title">❄️ コールドナンバー（直近30回）</div>', unsafe_allow_html=True)
    st.caption("出現頻度が低い数字")
    render_numbers(cold, "#0288d1")
    st.markdown("<small>" + "　".join(f"**{n}** ({counts[n]}回)" for n in cold) + "</small>",
                unsafe_allow_html=True)

    # ─── 合計値推移 ───
    st.markdown('<div class="section-title">📊 合計値推移（直近10回）</div>', unsafe_allow_html=True)
    sum_df = get_sum_trend(df)
    st.line_chart(sum_df.set_index("回号")[["合計"]], height=180)

    for _, row in sum_df.iterrows():
        avg_marker = " 📈" if row["合計"] > 150 else (" 📉" if row["合計"] < 100 else "")
        st.markdown(
            f'<div class="sum-card">'
            f'<span>第{int(row["回号"])}回　{row["開催日"]}</span>'
            f'<span style="font-weight:bold;color:#1a73e8;">{int(row["合計"])}{avg_marker}</span>'
            f'</div>',
            unsafe_allow_html=True,
        )

    st.markdown("---")
    st.caption(f"データ件数: {len(df)}回分　|　データソース: KYO's LOTO6 (loto6.thekyo.jp)")


if __name__ == "__main__":
    main()
