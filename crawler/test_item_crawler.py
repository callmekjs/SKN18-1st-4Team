from selenium import webdriver
from selenium.webdriver.common.by import By
import time
import os

# 1. 크롬 실행
driver = webdriver.Chrome()

# 2. 로컬 HTML 파일 열기
file_path = os.path.abspath("crawler/test_item.html")
driver.get("file://" + file_path)
time.sleep(1)

# 3. infoBox 하나 잡기
box = driver.find_element(By.CSS_SELECTOR, "div.infoBox")

# 4. 1번: imglink URL
a_tag = box.find_element(By.TAG_NAME, "a")
onclick = a_tag.get_attribute("onclick")
print("링크(onclick):", onclick)

# 5. 2번: 제조사
maker = box.find_element(By.CSS_SELECTOR, "h4 span").text
print("제조사:", maker)

# 6. 3번: 모델명
model = box.find_element(By.CSS_SELECTOR, "h4 p").text
print("모델명:", model)

# 7. 4번: 이미지
img = box.find_element(By.CSS_SELECTOR, "dt img").get_attribute("src")
print("이미지:", img)

# 8. 5~11번: dd 태그들
dds = box.find_elements(By.TAG_NAME, "dd")
for dd in dds:
    print(dd.text)

# 9. 12번: sr-only
sr = box.find_element(By.CLASS_NAME, "sr-only").text
print("비고:", sr)

input("엔터 누르면 종료")
driver.quit()
