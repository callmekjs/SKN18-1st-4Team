import psycopg2
from psycopg2.extras import RealDictCursor

def connect_db():
    return psycopg2.connect(
        host="localhost",
        port=5432,
        dbname="skn_project",
        user="postgres",
        password="post1234",
        cursor_factory=RealDictCursor
    )

def get_conn():
    return connect_db()
# 🔽 여기부터가 "1번 테스트 코드"
# if __name__ == "__main__":
#     print("DB 연결 시도 중...")

#     conn = connect_db()        # 1. DB랑 전화 연결
#     cur = conn.cursor()        # 2. 말할 수 있는 마이크 꺼냄

#     cur.execute("SELECT NOW();")   # 3. DB에게 "지금 시간 뭐야?" 질문
#     result = cur.fetchone()        # 4. 답변 받기

#     print("DB 응답:", result)      # 5. 화면에 출력

#     cur.close()    # 6. 마이크 반납
#     conn.close()   # 7. 전화 끊기

#     print("DB 연결 테스트 성공 🎉")
