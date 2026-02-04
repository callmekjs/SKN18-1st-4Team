import pandas as pd
from database.database import connect_db


# ==============================
# 1️⃣ 자동차 등록 현황 (ev_subsidy)
# ==============================
def get_vehicle_registration_data():
    """
    ev_subsidy 테이블을 기반으로
    연도별 자동차 등록 현황 데이터를 반환
    """
    conn = connect_db()

    query = """
    SELECT
        page AS year,
        COUNT(*) AS total_vehicles,
        SUM(CASE WHEN maker = '전기차' THEN 1 ELSE 0 END) AS electric_vehicles,
        SUM(CASE WHEN maker = '수소차' THEN 1 ELSE 0 END) AS hydrogen_vehicles,
        SUM(CASE WHEN maker = '하이브리드' THEN 1 ELSE 0 END) AS hybrid_vehicles
    FROM ev_subsidy
    GROUP BY page
    ORDER BY page;
    """

    df = pd.read_sql(query, conn)
    conn.close()

    if df.empty:
        return None

    # DB에서 문자열로 올 수 있으므로 숫자형으로 변환
    for col in ['year', 'total_vehicles', 'electric_vehicles', 'hydrogen_vehicles', 'hybrid_vehicles']:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors='coerce')
    df = df.dropna(subset=['total_vehicles']).reset_index(drop=True)
    denom = df['total_vehicles'].replace(0, 1)  # 0으로 나누기 방지

    # 비율 계산 (Streamlit에서 사용)
    df['electric_ratio'] = df['electric_vehicles'] / denom * 100
    df['hydrogen_ratio'] = df['hydrogen_vehicles'] / denom * 100
    df['hybrid_ratio'] = df['hybrid_vehicles'] / denom * 100

    return df
