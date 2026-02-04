# -*- coding: utf-8 -*-
import os
import streamlit as st
import plotly.graph_objects as go
import pandas as pd


# 페이지 설정
st.set_page_config(
    page_title="친환경 자동차 대시보드",
    page_icon="🚗",
    layout="wide"
)

# ----- PDF 친환경차 연도별 누적 (국토부 2025.1.22 보도자료) -----
ECO_CAR_DATA = {
    "year": [2019, 2020, 2021, 2022, 2023, 2024],
    "친환경차_누적": [601_048, 820_329, 1_159_087, 1_589_985, 2_120_290, 2_746_655],
}

def _parse_val(v):
    if pd.isna(v) or v == "-" or v == "":
        return 0
    if isinstance(v, (int, float)):
        return int(v)
    s = str(v).replace(",", "").strip()
    try:
        return int(float(s)) if s else 0
    except ValueError:
        return 0


# ----- 전국 자동차 등록현황 CSV 로드 (2015~2024) -----
def load_national_car_data():
    """data/National_Cars/전국_자동차등록현황(15~24)_excel.csv 파싱. 등록대수(만대) → 대 단위 반환."""
    csv_path = os.path.join(
        os.path.dirname(__file__),
        "data", "National_Cars",
        "전국_자동차등록현황(15~24)_excel.csv"
    )
    if not os.path.isfile(csv_path):
        return None
    for enc in ("utf-8", "cp949", "euc-kr"):
        try:
            df_raw = pd.read_csv(csv_path, header=None, encoding=enc)
            if df_raw.empty or len(df_raw) < 4:
                continue
            years = []
            for x in df_raw.iloc[2, 1:11].tolist():
                if pd.notna(x):
                    sx = str(x).strip()
                    if sx.isdigit():
                        years.append(int(sx))
            row_reg = df_raw.iloc[3]
            vals = []
            for i in range(1, min(11, len(row_reg))):
                v = _parse_val(row_reg.iloc[i])
                if 1000 <= v <= 5000:  # 만대 단위 (2099~2630)
                    vals.append(v * 10_000)
                elif v > 0:
                    vals.append(v)
            if len(years) == len(vals) and len(years) >= 5:
                return pd.DataFrame({"year": years, "등록대수": vals})
        except Exception:
            continue
    return None


# ----- 화면 구성 -----
st.title("🚗 친환경 자동차 대시보드")
st.caption("전국 자동차 등록 현황 및 친환경차 추이")

# 1. 전국 자동차 등록 현황 (2015~2024)
national_data = load_national_car_data()
if national_data is not None and not national_data.empty:
    st.subheader("🚗 전국 자동차 등록 현황 (2015~2024)")
    fig_nat = go.Figure()
    fig_nat.add_trace(go.Scatter(
        x=national_data["year"],
        y=national_data["등록대수"],
        name="전국 등록대수",
        mode="lines+markers",
        line=dict(width=3, color="#0077b6"),
        marker=dict(size=10),
        hovertemplate="%{x}년: %{y:,.0f}대<extra></extra>"
    ))
    fig_nat.update_layout(
        title="전국 연도별 자동차 누적 등록대수",
        xaxis_title="연도",
        yaxis_title="등록대수(대)",
        height=450,
        hovermode="x unified",
        xaxis=dict(dtick=1, tickmode="linear")
    )
    st.plotly_chart(fig_nat, use_container_width=True)
    st.caption("출처: data/National_Cars/전국_자동차등록현황(15~24)_excel.csv")

st.divider()

# 2. 친환경 자동차 증가 추이 그래프 (국토부 PDF 데이터)
st.subheader("🌱 친환경 자동차 누적 등록 추이 (전국)")
df_eco = pd.DataFrame(ECO_CAR_DATA)
fig_eco = go.Figure()
fig_eco.add_trace(go.Scatter(
    x=df_eco["year"],
    y=df_eco["친환경차_누적"],
    name="친환경차(전기·수소·하이브리드)",
    mode="lines+markers",
    line=dict(width=3, color="#16a34a"),
    marker=dict(size=10),
    hovertemplate="%{x}년: %{y:,.0f}대<extra></extra>"
))
fig_eco.update_layout(
    title="전국 친환경차 누적등록 대수 (2019~2024)",
    xaxis_title="연도",
    yaxis_title="누적등록대수(대)",
    height=450,
    hovermode="x unified",
    xaxis=dict(dtick=1, tickmode="linear")
)
st.plotly_chart(fig_eco, use_container_width=True)

# 2024년 전년대비 차종별 증가 (도넛 차트)
labels = ["하이브리드 +48만대", "전기차 +14만대", "수소차 +4천대"]
values = [480_000, 140_000, 4_000]
colors = ["#16a34a", "#22c55e", "#4ade80"]
fig_eco_pie = go.Figure(data=[go.Pie(
    labels=labels,
    values=values,
    hole=0.5,
    marker=dict(colors=colors),
    textinfo="label+percent",
    hovertemplate="%{label}<br>비중: %{percent}<extra></extra>"
)])
fig_eco_pie.update_layout(
    title="2024년 전년 대비 친환경차 증가 62만 6천대 중",
    height=400,
    showlegend=False,
    margin=dict(t=60, b=40),
    annotations=[dict(text="총 62만 6천대<br>증가", x=0.5, y=0.5, font_size=14, showarrow=False)]
)
st.plotly_chart(fig_eco_pie, use_container_width=True)
st.caption("2024년 신규등록 자동차 중 40%가 친환경차 · *(출처: 국토교통부 자동차운영보험과, 2025.1.22)*")
