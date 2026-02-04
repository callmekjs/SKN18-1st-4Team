"""
data 폴더의 CSV를 DB(ev_subsidy, faq)에 넣는 스크립트.
실행: 프로젝트 루트에서 python load_data_to_db.py
"""
import os
import pandas as pd
from database.database import connect_db

# 프로젝트 루트 기준 경로
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
SUBSIDY_DIR = os.path.join(DATA_DIR, "subsidy")

# 보조금 CSV 8개 + 차종 매핑 (파일명 → 탭/선택 옵션)
SUBSIDY_FILE_TO_CATEGORY = {
    "env_car_subsidy.csv": "전기 승용차",
    "env_truck_subsidy.csv": "전기 트럭",
    "env_van_subsidy.csv": "전기 승합차",
    "env_motorcycle_subsidy.csv": "전기 이륜차",
    "hydro_car_subsidy.csv": "수소 승용차",
    "hydro_truck_subsidy.csv": "수소 트럭",
    "hydro_van_subsidy.csv": "수소 승합차",
    "hydro_special_subsidy.csv": "수소 특수차",
}
SUBSIDY_FILES = list(SUBSIDY_FILE_TO_CATEGORY.keys())


def _read_csv(path, encodings=("utf-8-sig", "utf-8", "cp949", "euc-kr")):
    for enc in encodings:
        try:
            return pd.read_csv(path, encoding=enc)
        except (UnicodeDecodeError, Exception):
            continue
    return None


def _row_to_subsidy(row):
    """CSV 한 행을 ev_subsidy 컬럼 순서로 변환 (영문/한글 컬럼 모두 처리)"""
    maker = row.get("maker") if pd.notna(row.get("maker")) else row.get("제조사", "")
    model = row.get("model") if pd.notna(row.get("model")) else row.get("모델명", "")
    image = row.get("image") if pd.notna(row.get("image")) else row.get("이미지", "")
    subsidy = row.get("subsidy") if pd.notna(row.get("subsidy")) else row.get("국고보조금", "")
    page = row.get("page")
    if pd.isna(page):
        page = 1
    crawled_at = row.get("crawled_at")
    if pd.isna(crawled_at):
        crawled_at = None
    return (maker, model, image, subsidy, int(page) if page is not None else 1, crawled_at)


def load_subsidy(conn):
    """보조금 CSV 8개 → ev_subsidy (파일별 category 저장)"""
    cur = conn.cursor()
    try:
        cur.execute("ALTER TABLE ev_subsidy ADD COLUMN IF NOT EXISTS category VARCHAR(100);")
        conn.commit()
    except Exception:
        pass
    inserted = 0
    for fname in SUBSIDY_FILES:
        category = SUBSIDY_FILE_TO_CATEGORY.get(fname, "")
        path = os.path.join(SUBSIDY_DIR, fname)
        if not os.path.exists(path):
            print(f"  ⚠ 건너뜀 (없음): {fname}")
            continue
        df = _read_csv(path)
        if df is None or df.empty:
            print(f"  ⚠ 읽기 실패 또는 비어 있음: {fname}")
            continue
        for _, row in df.iterrows():
            try:
                vals = _row_to_subsidy(row)
                cur.execute(
                    """
                    INSERT INTO ev_subsidy (maker, model, image, subsidy, page, crawled_at, category)
                    VALUES (%s, %s, %s, %s, %s, %s, %s)
                    """,
                    (*vals, category),
                )
                inserted += 1
            except Exception as e:
                print(f"  ⚠ 행 INSERT 오류 ({fname}): {e}")
    cur.close()
    return inserted


def load_hyundai_faq(conn):
    """현대 FAQ CSV → faq (brand='hyundai')"""
    path = os.path.join(DATA_DIR, "Hyundai_Faq", "hyundai_faq_full.csv")
    if not os.path.exists(path):
        print("  ⚠ 없음: Hyundai_Faq/hyundai_faq_full.csv")
        return 0
    df = _read_csv(path)
    if df is None or df.empty:
        return 0
    cur = conn.cursor()
    inserted = 0
    for _, row in df.iterrows():
        try:
            category = row.get("category")
            question = row.get("question")
            answer = row.get("answer")
            tab_index = row.get("tab_index")
            faq_index = row.get("faq_index")
            crawled_at = row.get("crawled_at")
            page = int(tab_index) if pd.notna(tab_index) else None
            if pd.isna(faq_index):
                faq_index = None
            cur.execute(
                """
                INSERT INTO faq (brand, category, question, answer, page, faq_index, crawled_at)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                """,
                ("hyundai", category, question, answer, page, faq_index, crawled_at),
            )
            inserted += 1
        except Exception as e:
            print(f"  ⚠ 현대 FAQ 행 오류: {e}")
    cur.close()
    return inserted


def load_kia_faq(conn):
    """기아 FAQ CSV → faq (brand='kia')"""
    path = os.path.join(DATA_DIR, "Kia_Faq", "kia_faq_full.csv")
    if not os.path.exists(path):
        print("  ⚠ 없음: Kia_Faq/kia_faq_full.csv")
        return 0
    df = _read_csv(path)
    if df is None or df.empty:
        return 0
    cur = conn.cursor()
    inserted = 0
    for _, row in df.iterrows():
        try:
            page = row.get("page")
            faq_index = row.get("index")
            question = row.get("question")
            answer = row.get("answer")
            crawled_at = row.get("crawled_at")
            cur.execute(
                """
                INSERT INTO faq (brand, category, question, answer, page, faq_index, crawled_at)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                """,
                ("kia", None, question, answer, page, faq_index, crawled_at),
            )
            inserted += 1
        except Exception as e:
            print(f"  ⚠ 기아 FAQ 행 오류: {e}")
    cur.close()
    return inserted


def load_year_car_by_region(conn):
    """year_car_19~21, year_car_22~24 → year_car_by_region (지역별 연도별 차종 데이터)"""
    env_car_dir = os.path.join(DATA_DIR, "Env_car")
    files = ["year_car_19^F21.csv", "year_car_22^F24.csv"]
    
    cur = conn.cursor()
    try:
        cur.execute("""
            CREATE TABLE IF NOT EXISTS year_car_by_region (
                id SERIAL PRIMARY KEY,
                지역 VARCHAR(50),
                연도 INT,
                전기 INT,
                수소 INT,
                하이브리드 INT,
                친환경차 INT,
                created_at TIMESTAMP DEFAULT NOW()
            );
        """)
        conn.commit()
    except Exception as e:
        print(f"  ⚠ year_car_by_region 테이블 생성 오류: {e}")
        cur.close()
        return 0

    inserted = 0
    for fname in files:
        path = os.path.join(env_car_dir, fname)
        if not os.path.exists(path):
            continue
        
        for enc in ("cp949", "euc-kr", "utf-8-sig"):
            try:
                df = pd.read_csv(path, encoding=enc, header=None)
                break
            except:
                continue
        else:
            continue

        if df.shape[0] < 4:
            continue

        years_row = df.iloc[1]
        years = []
        for i, val in enumerate(years_row):
            if pd.notna(val) and str(val).strip().isdigit():
                years.append(int(val))

        # CSV 블록 고정: 연도별 4칸(전기,수소,하이브리드,친환경차)이 열 1,5,9에서 시작 (연도 위치 1,6,9와 무관)
        def safe_parse_int(val):
            """퍼센트, 소수점, 쉼표 등을 안전하게 정수로 변환"""
            if pd.isna(val):
                return 0
            s = str(val).replace(",", "").replace("%", "").strip()
            try:
                return int(float(s))
            except:
                return 0
        
        for row_idx in range(3, len(df)):
            row = df.iloc[row_idx]
            지역 = row.iloc[0]
            if pd.isna(지역) or str(지역).strip() == "":
                continue
            지역 = str(지역).strip()
            
            for k, year in enumerate(years):
                block_start = 1 + k * 4  # 1번 블록=1, 2번=5, 3번=9
                if block_start + 4 > len(row):
                    continue
                
                try:
                    전기 = safe_parse_int(row.iloc[block_start])
                    수소 = safe_parse_int(row.iloc[block_start + 1])
                    하이브리드 = safe_parse_int(row.iloc[block_start + 2])
                    친환경차 = safe_parse_int(row.iloc[block_start + 3])
                    
                    cur.execute("""
                        INSERT INTO year_car_by_region (지역, 연도, 전기, 수소, 하이브리드, 친환경차)
                        VALUES (%s, %s, %s, %s, %s, %s)
                    """, (지역, year, 전기, 수소, 하이브리드, 친환경차))
                    inserted += 1
                except Exception as e:
                    print(f"  ⚠ year_car_by_region INSERT 오류: {e}")
                    continue
    
    cur.close()
    return inserted


def load_year_car_type(conn):
    """year_car_type.csv → year_car_by_type (연도별 차종별 통계)"""
    path = os.path.join(DATA_DIR, "Env_car", "year_car_type.csv")
    if not os.path.exists(path):
        return 0
    
    for enc in ("cp949", "euc-kr", "utf-8-sig"):
        try:
            df = pd.read_csv(path, encoding=enc)
            break
        except:
            continue
    else:
        return 0

    cur = conn.cursor()
    try:
        cur.execute("""
            CREATE TABLE IF NOT EXISTS year_car_by_type (
                id SERIAL PRIMARY KEY,
                연도 INT,
                구분 VARCHAR(50),
                계 BIGINT,
                휘발유 BIGINT,
                경유 BIGINT,
                LPG BIGINT,
                하이브리드 BIGINT,
                전기 BIGINT,
                수소 BIGINT,
                created_at TIMESTAMP DEFAULT NOW()
            );
        """)
        conn.commit()
    except Exception as e:
        print(f"  ⚠ year_car_by_type 테이블 생성 오류: {e}")
        cur.close()
        return 0

    inserted = 0
    col_map = {df.columns[0]: "연도", df.columns[1]: "구분"}
    for i, col in enumerate(df.columns[2:], 2):
        col_map[col] = col
    
    for _, row in df.iterrows():
        try:
            연도_val = row.iloc[0]
            if pd.isna(연도_val):
                continue
            연도 = int(연도_val) if str(연도_val).strip().isdigit() else None
            if 연도 is None:
                continue
            
            구분 = str(row.iloc[1]).strip() if pd.notna(row.iloc[1]) else ""
            
            def parse_int(val):
                if pd.isna(val):
                    return 0
                s = str(val).replace(",", "").strip()
                try:
                    return int(float(s))
                except:
                    return 0
            
            계 = parse_int(row.iloc[2]) if len(row) > 2 else 0
            휘발유 = parse_int(row.iloc[3]) if len(row) > 3 else 0
            경유 = parse_int(row.iloc[4]) if len(row) > 4 else 0
            LPG = parse_int(row.iloc[5]) if len(row) > 5 else 0
            하이브리드 = parse_int(row.iloc[6]) if len(row) > 6 else 0
            전기 = parse_int(row.iloc[7]) if len(row) > 7 else 0
            수소 = parse_int(row.iloc[8]) if len(row) > 8 else 0
            
            cur.execute("""
                INSERT INTO year_car_by_type (연도, 구분, 계, 휘발유, 경유, LPG, 하이브리드, 전기, 수소)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            """, (연도, 구분, 계, 휘발유, 경유, LPG, 하이브리드, 전기, 수소))
            inserted += 1
        except Exception as e:
            print(f"  ⚠ year_car_by_type INSERT 오류: {e}")
    
    cur.close()
    return inserted


def load_year_env_car_change(conn):
    """year_env_car_change.csv → year_env_car_change (2023~2024 증감)"""
    path = os.path.join(DATA_DIR, "Env_car", "year_env_car_change.csv")
    if not os.path.exists(path):
        return 0
    
    for enc in ("cp949", "euc-kr", "utf-8-sig"):
        try:
            df = pd.read_csv(path, encoding=enc)
            break
        except:
            continue
    else:
        return 0

    cur = conn.cursor()
    try:
        cur.execute("""
            CREATE TABLE IF NOT EXISTS year_env_car_change (
                id SERIAL PRIMARY KEY,
                구분 VARCHAR(100),
                year_2023 BIGINT,
                year_2024 BIGINT,
                증감대수 BIGINT,
                증감률 NUMERIC,
                created_at TIMESTAMP DEFAULT NOW()
            );
        """)
        conn.commit()
    except Exception as e:
        print(f"  ⚠ year_env_car_change 테이블 생성 오류: {e}")
        cur.close()
        return 0

    inserted = 0
    for _, row in df.iterrows():
        try:
            구분 = str(row.iloc[0]).strip() if pd.notna(row.iloc[0]) else ""
            if not 구분:
                continue
            
            def parse_val(val):
                if pd.isna(val):
                    return 0
                s = str(val).replace(",", "").replace("¡â", "-").strip()
                try:
                    return float(s)
                except:
                    return 0
            
            year_2023 = parse_val(row.iloc[1]) if len(row) > 1 else 0
            year_2024 = parse_val(row.iloc[2]) if len(row) > 2 else 0
            증감대수 = parse_val(row.iloc[3]) if len(row) > 3 else 0
            증감률 = parse_val(row.iloc[4]) if len(row) > 4 else 0
            
            cur.execute("""
                INSERT INTO year_env_car_change (구분, year_2023, year_2024, 증감대수, 증감률)
                VALUES (%s, %s, %s, %s, %s)
            """, (구분, int(year_2023), int(year_2024), int(증감대수), 증감률))
            inserted += 1
        except Exception as e:
            print(f"  ⚠ year_env_car_change INSERT 오류: {e}")
    
    cur.close()
    return inserted


def load_national_cars(conn):
    """전국 자동차 등록 현황 CSV → national_car_registration (지표명, 연도, 값)"""
    national_cars_dir = os.path.join(DATA_DIR, "National_Cars")
    csv_name = "전국_자동차등록현황(15~24)_excel.csv"
    path = os.path.join(national_cars_dir, csv_name)
    if not os.path.exists(path):
        print(f"  ⚠ 없음: {csv_name}")
        return 0

    for enc in ("cp949", "euc-kr", "utf-8-sig", "utf-8"):
        try:
            df = pd.read_csv(path, encoding=enc, header=2)
            break
        except (UnicodeDecodeError, Exception):
            continue
    else:
        print(f"  ⚠ 읽기 실패 (인코딩): {csv_name}")
        return 0

    if df.empty or len(df.columns) < 2:
        return 0

    cur = conn.cursor()
    try:
        cur.execute("""
            CREATE TABLE IF NOT EXISTS national_car_registration (
                id SERIAL PRIMARY KEY,
                지표명 VARCHAR(200),
                연도 INT,
                값 NUMERIC,
                비고 TEXT,
                created_at TIMESTAMP DEFAULT NOW()
            );
        """)
        conn.commit()
    except Exception as e:
        print(f"  ⚠ 테이블 생성 오류: {e}")
        cur.close()
        return 0

    inserted = 0
    col0 = df.columns[0]
    year_cols = [c for c in df.columns[1:] if str(c).strip() and str(c).replace(".0", "").isdigit()]
    if not year_cols:
        year_cols = [c for c in df.columns[1:]]

    for _, row in df.iterrows():
        지표명 = row.iloc[0]
        if pd.isna(지표명) or str(지표명).strip() == "":
            continue
        지표명 = str(지표명).strip()
        for col in year_cols:
            try:
                raw = row.get(col)
                if pd.isna(raw):
                    continue
                raw = str(raw).replace(",", "").strip()
                if not raw:
                    continue
                val = float(raw)
            except (ValueError, TypeError):
                continue
            try:
                year_val = int(float(str(col).replace(",", "").strip()))
            except (ValueError, TypeError):
                continue
            try:
                cur.execute(
                    """
                    INSERT INTO national_car_registration (지표명, 연도, 값)
                    VALUES (%s, %s, %s)
                    """,
                    (지표명, year_val, val),
                )
                inserted += 1
            except Exception as e:
                print(f"  ⚠ national_car_registration INSERT 오류: {e}")
    cur.close()
    return inserted


def main():
    print("DB 연결 중...")
    try:
        conn = connect_db()
    except Exception as e:
        print(f"❌ DB 연결 실패: {e}")
        print("  → docker compose up -d 로 PostgreSQL이 떠 있는지 확인하세요.")
        return

    # 기존 데이터 전부 삭제 (중복 방지)
    print("\n⚠ 기존 데이터 삭제 중...")
    cur = conn.cursor()
    try:
        cur.execute("TRUNCATE TABLE ev_subsidy CASCADE;")
        cur.execute("TRUNCATE TABLE faq CASCADE;")
        cur.execute("TRUNCATE TABLE national_car_registration CASCADE;")
        cur.execute("TRUNCATE TABLE year_car_by_region CASCADE;")
        cur.execute("TRUNCATE TABLE year_car_by_type CASCADE;")
        cur.execute("TRUNCATE TABLE year_env_car_change CASCADE;")
        conn.commit()
        print("✅ 기존 데이터 삭제 완료\n")
    except Exception as e:
        print(f"⚠ 일부 테이블 삭제 실패 (테이블이 없을 수 있음): {e}\n")
    finally:
        cur.close()

    print("1) 보조금 CSV → ev_subsidy")
    n1 = load_subsidy(conn)
    print(f"   ✅ {n1}행 넣음")

    print("2) 현대 FAQ → faq")
    n2 = load_hyundai_faq(conn)
    print(f"   ✅ {n2}행 넣음")

    print("3) 기아 FAQ → faq")
    n3 = load_kia_faq(conn)
    print(f"   ✅ {n3}행 넣음")

    print("4) 전국 자동차 등록 현황 → national_car_registration")
    n4 = load_national_cars(conn)
    print(f"   ✅ {n4}행 넣음")

    print("5) 연도별 지역별 차종 데이터 → year_car_by_region")
    n5 = load_year_car_by_region(conn)
    print(f"   ✅ {n5}행 넣음")

    print("6) 연도별 차종별 통계 → year_car_by_type")
    n6 = load_year_car_type(conn)
    print(f"   ✅ {n6}행 넣음")

    print("7) 친환경차 증감 현황 → year_env_car_change")
    n7 = load_year_env_car_change(conn)
    print(f"   ✅ {n7}행 넣음")

    conn.commit()
    conn.close()
    print(f"\n✅ 완료. ev_subsidy {n1}행, faq {n2 + n3}행, national {n4}행, year_car_by_region {n5}행, year_car_by_type {n6}행, year_env_car_change {n7}행")


if __name__ == "__main__":
    main()
