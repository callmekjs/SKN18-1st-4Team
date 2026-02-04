# -*- coding: utf-8 -*-
"""
분석 2: 전기차·수소차 지역별 확산 패턴 분석 (서울·경기 제외)
- data/Env_car/year_car_19^F21.csv, year_car_22^F24.csv 두 파일 사용
- 조건: 서울·경기·합계·전국 제외, 2019~2024년 누적
"""
import os
import streamlit as st
import pandas as pd

st.set_page_config(
    page_title="분석 2 | 전기차·수소차 지역별 확산 패턴",
    page_icon="📊",
    layout="wide",
)

st.title("📊 분석 2: 전기차·수소차 지역별 확산 패턴 분석 (서울·경기 제외)")
st.markdown("**year_car_19^F21.csv**, **year_car_22^F24.csv** 두 파일 기준으로, 2019~2024년 **서울·경기·합계·전국 제외** 지역 중 전기차·수소차 누적 등록대수 TOP 5를 소개합니다.")

# 제외할 지역 (서울, 경기, 합계, 전국 및 마지막 요약행 제외)
EXCLUDE = ("서울", "경기", "합계", "전국")


def _safe_int(val):
    """쉼표·% 제거 후 정수로 변환"""
    if pd.isna(val):
        return 0
    s = str(val).replace(",", "").replace("%", "").strip()
    try:
        return int(float(s))
    except ValueError:
        return 0


@st.cache_data(ttl=300)
def load_region_data_from_csv():
    """year_car_19^F21.csv, year_car_22^F24.csv 를 읽어 지역별 연도별 전기·수소 누적 데이터 반환."""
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

        # 데이터 행: load_data_to_db와 동일하게 3번째 행(인덱스 3)부터
        for row_idx in range(3, len(df)):
            row = df.iloc[row_idx]
            지역 = row.iloc[0]
            if pd.isna(지역):
                continue
            지역 = str(지역).strip().split("\n")[0].strip()  # "전국\n대도시" 등 처리
            if not 지역 or 지역 in EXCLUDE:
                continue
            if "%" in str(row.iloc[1]):  # 마지막 요약 행(증감률) 스킵
                continue

            for k, year in enumerate(years):
                block_start = 1 + k * 4
                if block_start + 4 > len(row):
                    continue
                전기 = _safe_int(row.iloc[block_start])
                수소 = _safe_int(row.iloc[block_start + 1])
                rows.append({"지역": 지역, "연도": year, "전기": 전기, "수소": 수소})

    if not rows:
        return pd.DataFrame()
    return pd.DataFrame(rows)


# ---- 데이터 로드 ----
df_all = load_region_data_from_csv()

if df_all.empty:
    st.warning("데이터를 불러오지 못했습니다. `data/Env_car/` 아래에 **year_car_19^F21.csv**, **year_car_22^F24.csv** 파일이 있는지 확인해 주세요.")
    st.stop()

# 서울·경기·합계·전국 제외
df = df_all[~df_all["지역"].isin(EXCLUDE)].copy()
지역_전기_합계 = df.groupby("지역")["전기"].sum().sort_values(ascending=False)
지역_수소_합계 = df.groupby("지역")["수소"].sum().sort_values(ascending=False)

# 1) 전기차 누적 등록대수 TOP 5
st.subheader("1) 전기 자동차 누적 등록대수 TOP 5 지역")
top5_전기 = 지역_전기_합계.head(5)
df_전기 = pd.DataFrame({
    "순위": range(1, 6),
    "지역": top5_전기.index.tolist(),
    "전기차_누적_등록대수": [f"{int(x):,}대" for x in top5_전기.values.tolist()],
})
st.dataframe(df_전기, width="stretch", hide_index=True)
st.caption("위 5개 지역이 2019~2024년 전기차 누적 등록대수가 가장 많습니다. 수도권을 제외했을 때 전기차 보급이 상대적으로 앞선 지역입니다.")

# 2) 수소차 누적 등록대수 TOP 5
st.subheader("2) 수소 자동차 누적 등록대수 TOP 5 지역")
top5_수소 = 지역_수소_합계.head(5)
df_수소 = pd.DataFrame({
    "순위": range(1, 6),
    "지역": top5_수소.index.tolist(),
    "수소차_누적_등록대수": [f"{int(x):,}대" for x in top5_수소.values.tolist()],
})
st.dataframe(df_수소, width="stretch", hide_index=True)
st.caption("위 5개 지역이 2019~2024년 수소차 누적 등록대수가 가장 많습니다. 수소차 인프라·정책이 상대적으로 잘 갖춰진 지역을 파악할 수 있습니다.")

# 3) 종합 분석
st.subheader("3) 종합 분석: 전기차·수소차 지역별 확산 구조 비교 (2019~2024)")
st.markdown("""
본 분석은 2019~2024년 자동차 등록 데이터를 활용하여  
전기차와 수소차의 지역별 누적 등록 현황을 비교하고,  
서울·경기를 제외한 지역에서 나타나는 확산 패턴과 그 원인을 분석하였다.

---

#### 1. 전기차와 수소차 확산 구조의 차이

분석 결과, 전기차와 수소차는 동일한 친환경차 범주에 속하지만  
확산 메커니즘은 뚜렷하게 구분되는 양상을 보였다.

- 전기차는 다수 지역에서 비교적 고르게 확산되는 **생활형·도시형 확산 구조**
- 수소차는 일부 지역에 집중되는 **거점형·정책 주도 확산 구조**

이는 두 차종이 요구하는 인프라, 구매 주체, 활용 목적이 근본적으로 다르기 때문이다.

---

#### 2. 전기차 누적 등록 상위 지역의 특징

서울·경기를 제외한 전기차 누적 등록 상위 지역에는  
제주, 인천, 대구 등 생활·업무 중심 지역이 포함되었다.

이들 지역의 공통적인 특징은 다음과 같다.

- 충전 인프라 접근성이 상대적으로 높음
- 개인 또는 업무용 차량의 전기차 전환이 용이
- 지자체 보급 정책이 실제 등록 증가로 연결됨

특히 제주는 섬 지역이라는 지리적 특성과 관광·렌터카 정책이 결합되며  
전기차 확산이 가장 빠르게 이루어진 대표 사례로 나타났다.

---

#### 3. 수소차 누적 등록 상위 지역의 특징

수소차 누적 등록 상위 지역은 울산, 경남, 강원 등으로 나타났으며,  
이들 지역은 전기차 확산 지역과 뚜렷한 차이를 보였다.

주요 특징은 다음과 같다.

- 수소 생산·저장·운송 등 산업 인프라가 이미 구축되어 있음
- 개인 소비보다 공공·산업·상용 차량 수요가 중심
- 실증사업, 시범사업 등 정책적 개입의 비중이 큼

울산은 수소차 생산 및 산업 생태계의 중심지로서  
수소차가 '소비재'가 아닌 '산업 인프라'의 일부로 기능하고 있음을 보여준다.

---

#### 4. 정책적 시사점

본 분석은 친환경차 정책이 단일한 접근으로는 효과를 내기 어렵다는 점을 시사한다.

- 전기차는 충전 인프라 확충과 생활 편의성 개선이 핵심
- 수소차는 산업 거점 조성과 정책적 집중 투자가 필수

즉, 친환경차 보급 정책은 차종별·지역별 특성을 반영한  
**맞춤형 전략**으로 설계될 필요가 있다.

---

#### 5. 결론

2019~2024년 누적 데이터를 기준으로 볼 때,  
전기차는 생활·도시 중심으로 확산되는 반면  
수소차는 산업 및 정책 거점을 중심으로 제한적으로 확산되는 구조를 보였다.

이는 전기차와 수소차가 동일한 친환경차 범주에 있음에도 불구하고  
확산 경로와 정책 효과가 본질적으로 다름을 보여주는 결과이다.
""")
