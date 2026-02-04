import pandas as pd
from database.database import get_conn

# 1. CSV 읽기
df = pd.read_csv("data/subsidy/ev_subsidy_core.csv")

# 2. DB 연결
conn = get_conn()
cur = conn.cursor()

# 3. 한 줄씩 DB에 넣기
for _, row in df.iterrows():
    cur.execute(
        """
        INSERT INTO ev_subsidy
        (maker, model, image, subsidy, page, crawled_at)
        VALUES (%s, %s, %s, %s, %s, %s)
        """,
        (
            row["maker"],
            row["model"],
            row["image"],
            row["subsidy"],
            row["page"],
            row["crawled_at"],
        )
    )

# 4. 저장 + 닫기
conn.commit()
cur.close()
conn.close()

print("✅ ev_subsidy 데이터 저장 완료")


# =========================
# FAQ 데이터 저장
# =========================

df_faq = pd.read_csv("data/Kia_Faq/kia_faq_full.csv")

conn = get_conn()
cur = conn.cursor()

for _, row in df_faq.iterrows():
    cur.execute(
        """
        INSERT INTO faq
        (brand, category, question, answer, page, faq_index, crawled_at)
        VALUES (%s, %s, %s, %s, %s, %s, %s)
        """,
        (
            "kia",
            None,
            row["question"],
            row["answer"],
            row["page"],
            row["index"],
            row["crawled_at"],
        )
    )

conn.commit()
cur.close()
conn.close()

print("✅ faq 데이터 저장 완료")
