# 파일: crawler/test_hyundai_runner.py
from selenium import webdriver
from selenium.webdriver.common.by import By
import os
import time

# 현재 파일 기준으로 test_hyundai.html 경로 계산
BASE_DIR = os.path.dirname(__file__)
HTML_PATH = os.path.join(BASE_DIR, "test_hyundai.html")

if not os.path.exists(HTML_PATH):
    raise FileNotFoundError(f"HTML 파일을 찾을 수 없습니다: {HTML_PATH}")

# Chrome 드라이버 실행
driver = webdriver.Chrome()

# 로컬 HTML 파일 열기
file_url = "file://" + HTML_PATH.replace("\\", "/")
print(f"📄 로컬 HTML 열기: {file_url}")
driver.get(file_url)

# 화면을 10초 동안 보여주기
time.sleep(10)

# (선택) 탭 메뉴 버튼들 출력해서 확인
try:
    buttons = driver.find_elements(By.CSS_SELECTOR, ".tab-menu__icon button span")
    print(f"\n✅ 발견된 탭 버튼 수: {len(buttons)}")
    for i, span in enumerate(buttons, start=1):
        print(f"  {i}. {span.text.strip()}")
except Exception as e:
    print(f"⚠️ 탭 버튼 정보 출력 중 오류: {e}")

driver.quit()