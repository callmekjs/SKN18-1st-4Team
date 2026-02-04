# -*- coding: utf-8 -*-
"""
분석 1: 25년도 친환경 자동차 증가율
- data/Env_car/year_env_car_change.csv 파일만 사용
"""
import os
import streamlit as st
import pandas as pd
import plotly.express as px

st.set_page_config(
    page_title="분석 1 | 25년도 친환경 자동차 증가율",
    page_icon="📊",
    layout="wide",
)

st.title("📊 분석 1: 25년도 친환경 자동차 증가율")
st.markdown("**data/Env_car/year_env_car_change.csv** 기준 23·24년 친환경 자동차 증감 현황입니다.")

# ---- CSV 경로 ----
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CSV_PATH = os.path.join(BASE_DIR, "data", "Env_car", "year_env_car_change.csv")


def _parse_num(val):
    """쉼표, % 제거 후 숫자로 변환. 마이너스(－ 등) 처리."""
    if pd.isna(val) or val == "" or val is None:
        return 0
    s = str(val).strip().replace(",", "").replace("%", "")
    for c in ("－", "−", "–", "¡â", "-"):
        s = s.replace(c, "-")
    try:
        return float(s)
    except ValueError:
        return 0


def _format_int_comma(x):
    """표시용: 숫자를 천 단위 구분(쉼표) 문자열로."""
    if pd.isna(x):
        return ""
    try:
        return f"{int(float(x)):,}"
    except (ValueError, TypeError):
        return str(x)


@st.cache_data(ttl=300)
def load_env_car_change_csv():
    """year_env_car_change.csv 로드."""
    if not os.path.isfile(CSV_PATH):
        return None
    for enc in ("cp949", "euc-kr", "utf-8-sig", "utf-8"):
        try:
            df = pd.read_csv(CSV_PATH, encoding=enc)
            break
        except Exception:
            continue
    else:
        return None
    if df.empty or len(df.columns) < 5:
        return None
    rows = []
    for _, row in df.iterrows():
        구분 = str(row.iloc[0]).strip() if pd.notna(row.iloc[0]) else ""
        if not 구분:
            continue
        rows.append({
            "구분": 구분,
            "2023년말": _parse_num(row.iloc[1]),
            "2024년말": _parse_num(row.iloc[2]),
            "증감대수": _parse_num(row.iloc[3]),
            "증감률": _parse_num(row.iloc[4]),
        })
    return pd.DataFrame(rows)


df = load_env_car_change_csv()
if df is None or df.empty:
    st.warning(f"CSV를 읽을 수 없습니다: `{CSV_PATH}` (인코딩: cp949 등 확인)")
    st.stop()

# ---- 1. 데이터 테이블 (증감률은 아래 그래프에서 표시) ----
st.subheader("1. 23~24년 친환경 자동차 증감 데이터")
df_display = df.drop(columns=["증감률"], errors="ignore").copy()
for col in ("2023년말", "2024년말", "증감대수"):
    if col in df_display.columns:
        df_display[col] = df_display[col].apply(_format_int_comma)
st.dataframe(df_display, width="stretch", hide_index=True)

# ---- 2. 그래프: 증감률(%) (친환경 소계·내연기관 소계·합계 제외, 값 기준 내림차순) ----
st.subheader("2. 구분별 증감률 (%)")
df_chart = df[
    ~df["구분"].str.contains("친환경 소계", na=False)
    & ~df["구분"].str.contains("내연기관 소계", na=False)
    & (df["구분"].str.strip() != "합계")
]
df_rate = df_chart.sort_values("증감률", ascending=False).reset_index(drop=True)
fig_rate = px.bar(
    df_rate,
    x="구분",
    y="증감률",
    title="23→24년 구분별 증감률",
    labels={"증감률": "증감률 (%)", "구분": "구분"},
    color="증감률",
    color_continuous_scale=["red", "lightgray", "green"],
    color_continuous_midpoint=0,
)
fig_rate.update_layout(xaxis_tickangle=-45, height=400, showlegend=False)
st.plotly_chart(fig_rate, use_container_width=True)

# ---- 3. 2025년 친환경차 예측 (친환경 소계 기준) ----
st.subheader("3. 2025년 친환경차 예측 (전년 증감률 적용)")
eco_row = df[df["구분"].str.contains("친환경 소계", na=False)]
if not eco_row.empty:
    row = eco_row.iloc[0]
    y2024 = float(row["2024년말"])
    rate = float(row["증감률"])
    pred_2025 = y2024 * (1 + rate / 100.0)
    st.metric("2025(예측) 친환경차 등록 대수", f"{pred_2025:,.0f}대")
    st.caption("계산: 2024년말 × (1 + 증감률/100) — '(친환경 소계)' 행 기준")
else:
    st.info("'(친환경 소계)' 행이 없어 예측값을 계산할 수 없습니다.")
