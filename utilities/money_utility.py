import os
import re
import pandas as pd
import numpy as np
from database.database import connect_db

# CSV 기준 경로 (data/subsidy)
SUBSIDY_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "subsidy")

# 차종별 CSV 파일 매핑 (선택 옵션 → 파일명)
CATEGORY_TO_CSV = {
    "전기 승용차": "env_car_subsidy.csv",
    "전기 트럭": "env_truck_subsidy.csv",
    "전기 승합차": "env_van_subsidy.csv",
    "전기 이륜차": "env_motorcycle_subsidy.csv",
    "수소 승용차": "hydro_car_subsidy.csv",
    "수소 트럭": "hydro_truck_subsidy.csv",
    "수소 승합차": "hydro_van_subsidy.csv",
    "수소 특수차": "hydro_special_subsidy.csv",
}


def get_announcement_data(vehicle_type="electric"):
    """DB에서 공고 현황 데이터 조회 (테이블 없으면 None)"""
    try:
        conn = connect_db()
        cursor = conn.cursor()

        table_name = "electronic_car" if vehicle_type == "electric" else "hydrogen_car"

        query = f"""
        SELECT 
            년도 as year,
            지역 as region,
            차종 as vehicle_type,
            민간공고대수 as announced_count,
            출고대수 as released_count,
            출고잔여대수 as remaining_count
        FROM {table_name}
        WHERE 년도 BETWEEN 2020 AND 2024
        ORDER BY 년도, 지역
        """

        cursor.execute(query)
        data = cursor.fetchall()
        columns = ['year', 'region', 'vehicle_type', 'announced_count', 'released_count', 'remaining_count']
        df = pd.DataFrame(data, columns=columns)

        cursor.close()
        conn.close()

        if df.empty:
            return None

        yearly_data = df.groupby('year').agg({
            'announced_count': 'sum',
            'released_count': 'sum',
            'remaining_count': 'sum'
        }).reset_index()

        yearly_data['released_ratio'] = (yearly_data['released_count'] / yearly_data['announced_count']) * 100
        yearly_data['remaining_ratio'] = (yearly_data['remaining_count'] / yearly_data['announced_count']) * 100

        return yearly_data

    except Exception as e:
        if "does not exist" not in str(e).lower():
            print(f"데이터베이스 연결 오류: {e}")
        return None


def _load_subsidy_csv(path):
    """단일 CSV 로드 후 컬럼명 정규화 (제조사, 모델명, 이미지, 국고보조금)"""
    for enc in ["utf-8-sig", "utf-8", "cp949", "euc-kr"]:
        try:
            df = pd.read_csv(path, encoding=enc)
            break
        except (UnicodeDecodeError, Exception):
            continue
    else:
        return None

    # 컬럼명 통일 (maker/model/image/subsidy → 제조사/모델명/이미지/국고보조금)
    col_map = {
        "maker": "제조사", "model": "모델명", "image": "이미지", "subsidy": "국고보조금",
        "Maker": "제조사", "Model": "모델명", "Image": "이미지", "Subsidy": "국고보조금",
    }
    df = df.rename(columns=col_map)

    need = {"제조사", "모델명", "이미지", "국고보조금"}
    has = set(df.columns)
    if not need.issubset(has):
        # 필요한 컬럼만 추출 (없는 건 빈값)
        out = pd.DataFrame()
        for c in ["제조사", "모델명", "이미지", "국고보조금"]:
            out[c] = df[c] if c in df.columns else ""
        return out

    return df[["제조사", "모델명", "이미지", "국고보조금"]].copy()


def get_subsidy_data(category):
    """
    DB(ev_subsidy)에서 보조금 정보 로드 (선택한 차종만)
    category: "전기 승용차", "전기 트럭", ... 등
    반환: DataFrame (제조사, 모델명, 이미지, 국고보조금)
    """
    try:
        conn = connect_db()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT maker, model, image, subsidy FROM ev_subsidy WHERE category = %s ORDER BY id",
            (category,),
        )
        rows = cursor.fetchall()
        cursor.close()
        conn.close()

        if not rows:
            return None

        df = pd.DataFrame(rows, columns=["maker", "model", "image", "subsidy"])
        df = df.rename(columns={
            "maker": "제조사",
            "model": "모델명",
            "image": "이미지",
            "subsidy": "국고보조금",
        })

        # 국고보조금 앞쪽 "-", " - " 등 제거
        df["국고보조금"] = df["국고보조금"].astype(str).str.replace(r"^[\s\-]+", "", regex=True).str.strip()

        def _parse_subsidy(s):
            if pd.isna(s):
                return 0
            s = str(s).replace(",", "").replace(" ", "").replace("만원", "").replace("원", "").strip()
            nums = re.findall(r"[\d.]+", s)
            try:
                return float(nums[0]) if nums else 0
            except (ValueError, IndexError):
                return 0

        df["_sort"] = df["국고보조금"].apply(_parse_subsidy)
        df = df.sort_values("_sort", ascending=False).drop(columns=["_sort"]).reset_index(drop=True)
        return df

    except Exception as e:
        print(f"보조금 DB 조회 오류: {e}")
        return None
