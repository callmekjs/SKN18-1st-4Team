# -*- coding: utf-8 -*-
"""
분석 3: 보조금·정책과 실제 등록 증가의 관계
- ev_subsidy: 차종별 보조금 현황
- year_env_car_change: 구분별 2023→2024 등록 증감
- year_car_by_region: 연도별 전국 전기·수소 등록 추이
"""
import os
import re
import streamlit as st
import pandas as pd
import plotly.express as px
from database.database import connect_db

st.set_page_config(
    page_title="분석 3 | 보조금·정책과 실제 등록 증가의 관계",
    page_icon="📊",
    layout="wide",
)

st.title("📊 분석 3: 보조금·정책과 실제 등록 증가의 관계")
st.markdown("**ev_subsidy**, **year_env_car_change**, **year_car_by_region** 데이터를 활용해 보조금 수혜 차종과 실제 등록 증가 간의 관계를 분석합니다.")


def _parse_subsidy(s):
    """보조금 문자열을 숫자(만원 단위)로 변환"""
    if pd.isna(s) or s == "":
        return 0
    s = str(s).replace(",", "").replace(" ", "").replace("만원", "").replace("만", "").replace("원", "").strip()
    nums = re.findall(r"[\d.]+", s)
    try:
        return float(nums[0]) if nums else 0
    except (ValueError, IndexError):
        return 0


def _format_int_comma(x):
    """표시용: 숫자를 천 단위 구분(쉼표) 문자열로."""
    if pd.isna(x):
        return ""
    try:
        return f"{int(float(x)):,}"
    except (ValueError, TypeError):
        return str(x)


def _format_float_comma(x, decimals=1):
    """표시용: 소수를 천 단위 구분 문자열로."""
    if pd.isna(x):
        return ""
    try:
        return f"{float(x):,.{decimals}f}"
    except (ValueError, TypeError):
        return str(x)


# ---- 1) ev_subsidy: 차종별 보조금 현황 ----
st.subheader("1) 차종별 보조금 현황 (ev_subsidy)")
conn = None
try:
    conn = connect_db()
    # 필수 쿼리: SELECT category AS 차종, COUNT(*) AS 보조금_모델_수 FROM ev_subsidy GROUP BY category
    cur = conn.cursor()
    cur.execute(
        """SELECT category AS 차종, COUNT(*) AS 보조금_모델_수
           FROM ev_subsidy
           GROUP BY category
           ORDER BY 보조금_모델_수 DESC"""
    )
    rows = cur.fetchall()
    col_names = [desc[0] for desc in cur.description]
    cur.close()
    df_subsidy_count = pd.DataFrame(rows, columns=col_names)
    # 헤더가 데이터로 들어온 행 제거 (차종 컬럼값이 컬럼명 '차종'과 같은 행)
    if not df_subsidy_count.empty:
        df_subsidy_count = df_subsidy_count[
            df_subsidy_count.iloc[:, 0].astype(str).str.strip() != "차종"
        ].copy()
    if not df_subsidy_count.empty:
        df_subsidy_count["차종"] = df_subsidy_count["차종"].fillna("차종 미지정")
        df_show = df_subsidy_count.copy()
        if "보조금_모델_수" in df_show.columns:
            df_show["보조금_모델_수"] = df_show["보조금_모델_수"].apply(_format_int_comma)
        st.dataframe(df_show, width="stretch", hide_index=True)
        st.caption("차종(category)별 보조금 수혜 모델 수 (GROUP BY category)")
    df_subsidy_raw = pd.read_sql(
        "SELECT category, subsidy FROM ev_subsidy",
        conn,
    )
except Exception as e:
    st.error(f"DB 조회 실패: {e}")
    df_subsidy_count = pd.DataFrame()
    df_subsidy_raw = pd.DataFrame()
finally:
    if conn:
        conn.close()

if not df_subsidy_raw.empty:
    # category가 NULL이면 '차종 미지정'으로 채움 (save_crawl_data.py로 넣은 데이터 등)
    df_subsidy_raw["category"] = df_subsidy_raw["category"].fillna("차종 미지정")
    # 헤더가 데이터로 들어온 행만 제거 (컬럼명 'category'와 동일한 문자열인 행)
    df_subsidy_raw = df_subsidy_raw[
        df_subsidy_raw["category"].astype(str).str.strip().str.lower() != "category"
    ].copy()
    if not df_subsidy_raw.empty:
        df_subsidy_raw["보조금_만원"] = df_subsidy_raw["subsidy"].apply(_parse_subsidy)
        df_subsidy = (
            df_subsidy_raw.groupby("category", as_index=False)
            .agg(모델_수=("subsidy", "count"), 평균_보조금_만원=("보조금_만원", "mean"))
            .round(1)
        )
        df_subsidy = df_subsidy.rename(columns={"category": "차종"})
        df_subsidy_show = df_subsidy.copy()
        df_subsidy_show["모델_수"] = df_subsidy_show["모델_수"].apply(_format_int_comma)
        df_subsidy_show["평균_보조금_만원"] = df_subsidy_show["평균_보조금_만원"].apply(
            lambda x: "" if pd.isna(x) else f"{float(x):,.1f}만원"
        )
        st.dataframe(df_subsidy_show, width="stretch", hide_index=True)
        st.caption("보조금 수혜 차종별 모델 수와 평균 국고보조금(만원)입니다. category가 비어 있는 행은 '차종 미지정'으로 표시됩니다.")
else:
    st.info("ev_subsidy 데이터가 없습니다. `python load_data_to_db.py`로 보조금 CSV를 DB에 넣은 뒤 다시 시도해 주세요.")

# ---- 2) year_env_car_change: 구분별 등록 증감 ----
st.subheader("2) 구분별 등록 증감 (2023년말 → 2024년말)")
df_change = pd.DataFrame()
df_display = pd.DataFrame()
conn = None
try:
    conn = connect_db()
    # 필수 쿼리: SELECT 구분 AS 차종, 증감률 FROM year_env_car_change WHERE 구분 IN ('전기','하이브리드','수소') ORDER BY 증감률 DESC
    cur = conn.cursor()
    cur.execute(
        """SELECT 구분 AS 차종, 증감률
           FROM year_env_car_change
           WHERE 구분 IN ('전기', '하이브리드', '수소')
           ORDER BY 증감률 DESC NULLS LAST"""
    )
    rows = cur.fetchall()
    col_names = [desc[0] for desc in cur.description]
    cur.close()
    df_차종_증감률 = pd.DataFrame(rows, columns=col_names)
    # 헤더가 데이터로 들어온 행 제거 (차종 컬럼값이 '차종'인 행)
    if not df_차종_증감률.empty:
        df_차종_증감률 = df_차종_증감률[
            df_차종_증감률.iloc[:, 0].astype(str).str.strip() != "차종"
        ].copy()
    if not df_차종_증감률.empty:
        df_증감_show = df_차종_증감률.copy()
        if "증감률" in df_증감_show.columns:
            df_증감_show["증감률"] = df_증감_show["증감률"].apply(
                lambda x: _format_float_comma(x, 1) if pd.notna(x) else ""
            )
        st.dataframe(df_증감_show, width="stretch", hide_index=True)
        st.caption("전기·하이브리드·수소 구분별 증감률 (WHERE 구분 IN ('전기','하이브리드','수소'))")
    df_change = pd.read_sql(
        """SELECT 구분, year_2023, year_2024, 증감대수, 증감률
           FROM year_env_car_change
           WHERE 구분 IS NOT NULL AND TRIM(구분) != ''
           ORDER BY 증감률 DESC NULLS LAST""",
        conn,
    )
except Exception as e:
    st.error(f"DB 조회 실패: {e}")
finally:
    if conn:
        conn.close()

if not df_change.empty:
    # 헤더가 데이터로 들어온 행 제거 (구분이 컬럼명 '구분'과 같은 행)
    df_change = df_change[df_change["구분"].astype(str).str.strip() != "구분"].copy()
    # 소계·합계 등 요약 행 제외
    exclude_구분 = ("합계", "소계", "(친환경차", "(내연기관")

    # 보조금 있는 차종 vs 없는 차종 비교
    보조금_있는_구분 = ("전기차", "수소차", "하이브리드")
    df_change["보조금_유무"] = df_change["구분"].apply(
        lambda x: "보조금 수혜(전기·수소·하이브리드)" if x in 보조금_있는_구분 else "기타"
    )
    df_for_chart = df_change[~df_change["구분"].str.contains("|".join(exclude_구분), na=False, regex=False)].copy()
    if not df_for_chart.empty:
        fig = px.bar(
            df_for_chart,
            x="구분",
            y="증감률",
            color="보조금_유무",
            title="구분별 등록 증감률 (%)",
            color_discrete_map={
                "보조금 수혜(전기·수소·하이브리드)": "#2ecc71",
                "기타": "#95a5a6",
            },
        )
        fig.update_layout(xaxis_tickangle=-45, height=400, showlegend=True)
        st.plotly_chart(fig, use_container_width=True)
        st.caption("녹색: 보조금이 지원되는 전기차·수소차·하이브리드. 회색: 휘발유·경유·LPG 등. 보조금 수혜 차종의 증감률이 상대적으로 높은지 비교할 수 있습니다.")
else:
    st.info("year_env_car_change 데이터가 없습니다. `python load_data_to_db.py`로 Env_car 데이터를 넣은 뒤 다시 시도해 주세요.")

# ---- 3) CSV 기반 연도별 전기·수소 등록 추이 (꺾은선 그래프) ----
st.subheader("3) 연도별 전국 전기·수소 등록 추이 (2019~2024)")
st.markdown("**year_car_19^F21.csv**, **year_car_22^F24.csv** 기준으로, 1년마다 전기·수소 차량이 얼마나 늘었는지 표와 꺾은선 그래프로 보여줍니다.")

def _safe_int(val):
    if pd.isna(val):
        return 0
    s = str(val).replace(",", "").replace("%", "").strip()
    try:
        return int(float(s))
    except ValueError:
        return 0

@st.cache_data(ttl=300)
def _load_연도별_전기수소_from_csv():
    """year_car_19^F21.csv, year_car_22^F24.csv → 연도별 전국 전기·수소 합계"""
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    env_car_dir = os.path.join(base_dir, "data", "Env_car")
    files = [
        ("year_car_19^F21.csv", [2019, 2020, 2021]),
        ("year_car_22^F24.csv", [2022, 2023, 2024]),
    ]
    rows = []
    for fname, years in files:
        path = os.path.join(env_car_dir, fname)
        if not os.path.isfile(path):
            continue
        for enc in ("cp949", "euc-kr", "utf-8-sig", "utf-8"):
            try:
                df = pd.read_csv(path, encoding=enc, header=None)
                break
            except Exception:
                continue
        else:
            continue
        if df.shape[0] < 4:
            continue
        for row_idx in range(3, len(df)):
            row = df.iloc[row_idx]
            지역 = row.iloc[0]
            if pd.isna(지역):
                continue
            if "%" in str(row.iloc[1]):
                continue
            for k, year in enumerate(years):
                block_start = 1 + k * 4
                if block_start + 4 > len(row):
                    continue
                전기 = _safe_int(row.iloc[block_start])
                수소 = _safe_int(row.iloc[block_start + 1])
                rows.append({"연도": year, "전기": 전기, "수소": 수소})
    if not rows:
        return pd.DataFrame(), pd.DataFrame()
    df = pd.DataFrame(rows)
    # 연도별 전국 합계
    연도별 = df.groupby("연도").agg(전기=("전기", "sum"), 수소=("수소", "sum")).reset_index()
    연도별 = 연도별.sort_values("연도").reset_index(drop=True)
    # 전년 대비 증가량 (2019년은 전년 없으므로 0)
    연도별["전기_증가량"] = 연도별["전기"].diff().fillna(0).astype(int)
    연도별["수소_증가량"] = 연도별["수소"].diff().fillna(0).astype(int)
    return 연도별, df

df_연도별, _ = _load_연도별_전기수소_from_csv()

if not df_연도별.empty:
    df_연도_show = df_연도별[["연도", "전기", "수소", "전기_증가량", "수소_증가량"]].copy()
    df_연도_show = df_연도_show.rename(columns={"전기": "전기_등록대수", "수소": "수소_등록대수"})
    for col in ("전기_등록대수", "수소_등록대수", "전기_증가량", "수소_증가량"):
        if col in df_연도_show.columns:
            df_연도_show[col] = df_연도_show[col].apply(_format_int_comma)
    st.dataframe(df_연도_show, width="stretch", hide_index=True)
    st.caption("연도별 전국 전기·수소 등록 대수와 전년 대비 증가량 (year_car_19^F21.csv, year_car_22^F24.csv 합계)")
    # 꺾은선 그래프: 연도별 전기·수소 등록대수
    df_melt = df_연도별.melt(
        id_vars=["연도"],
        value_vars=["전기", "수소"],
        var_name="차종",
        value_name="등록대수",
    )
    fig = px.line(
        df_melt,
        x="연도",
        y="등록대수",
        color="차종",
        title="연도별 전국 전기·수소 등록 대수 (꺾은선 그래프)",
        markers=True,
    )
    fig.update_layout(height=400, xaxis=dict(dtick=1))
    st.plotly_chart(fig, use_container_width=True)
    st.caption("2019~2024년 1년마다 전기·수소 차량 등록 대수가 얼마나 늘었는지 추이를 꺾은선으로 표시했습니다.")
else:
    st.info("데이터를 불러오지 못했습니다. `data/Env_car/` 아래 **year_car_19^F21.csv**, **year_car_22^F24.csv** 파일을 확인해 주세요.")

# ---- 4) 결론 ----
st.subheader("4) 📊 분석 3 | 보조금 정책은 친환경차 확산에 효과가 있었는가?")
st.markdown("""
본 분석은 전기차·수소차·하이브리드 차량의 등록 데이터를 바탕으로  
정부 보조금 및 정책 지원이 실제 친환경차 확산에 어떤 영향을 미쳤는지를 분석하는 것을 목표로 한다.

---

#### 1. 분석 배경

친환경차는 동일한 범주로 분류되지만,  
차종별로 정책 지원 수준과 시장 반응은 크게 달랐다.

- 전기차: 구매 보조금 및 충전 인프라 중심의 **지속적 정책 지원**
- 수소차: 산업 거점 및 실증 사업 중심의 **집중적 정책 개입**
- 하이브리드차: 보조금 축소 및 혜택 종료로 **정책 지원 약화**

이에 따라 "정책의 차이가 실제 등록 증가로 이어졌는가"를 확인하고자 했다.

---

#### 2. 차종별 정책 지원 현황

보조금 데이터(`ev_subsidy`)를 기준으로 볼 때,

- 전기차는 다수의 제조사·모델이 보조금 대상에 포함되어 있음
- 수소차는 특정 차종 중심이지만 국가 전략 산업으로 집중 지원
- 하이브리드차는 최근 보조금 및 세제 혜택이 단계적으로 축소됨

즉, 세 차종은 **정책 강도 자체가 동일하지 않은 상태**에서 시장에 노출되어 있다.

---

#### 3. 차종별 실제 등록 증가 결과

연도별 등록 증감 데이터를 분석한 결과는 다음과 같다.

- 전기차는 전국적으로 안정적인 증가세를 유지
- 수소차는 울산·경남·강원 등 정책 거점 지역을 중심으로 급격한 증가
- 하이브리드차는 증가율 둔화 또는 정체 현상 확인

이는 정책 지원이 유지된 차종일수록  
실제 등록 증가로 이어질 가능성이 높다는 점을 보여준다.

---

#### 4. 지역별 정책 효과 관찰

지역 단위 분석 결과,

- 수소차는 산업 인프라와 정책 실증이 결합된 지역에서만 높은 등록 수치를 보임
- 전기차는 생활·업무 수요와 충전 인프라 접근성이 확보된 지역에서 고르게 확산
- 정책적 개입이 없는 지역에서는 친환경차 확산이 제한적으로 나타남

이는 친환경차 확산이 단순한 소비자 선택이 아니라  
**정책·인프라·지역 특성의 결합 결과**임을 시사한다.

---

#### 5. 종합 결론

분석 결과, 친환경차 확산은 시장 자율에만 맡겨진 결과가 아니라  
정책 설계와 지원 강도에 크게 의존하고 있음을 확인하였다.

- 전기차와 수소차는 정책 지원이 유지·강화된 만큼 실제 등록 증가로 연결됨
- 반면, 하이브리드차는 정책 축소 이후 확산 속도가 눈에 띄게 둔화됨

이는 친환경차 보급 정책이  
차종별·지역별 특성을 반영한 **차별화된 전략**으로 설계되어야 함을 의미한다.
""")
