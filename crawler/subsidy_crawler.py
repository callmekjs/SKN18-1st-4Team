from selenium import webdriver
from selenium.webdriver.common.by import By
import time
import os
import pandas as pd
from datetime import datetime

driver = webdriver.Chrome()
driver.get("https://ev.or.kr/nportal/buySupprt/initSubsidyTargetVehicleAction.do")
time.sleep(3)

results = []
TOTAL_PAGES = 16

for page in range(1, TOTAL_PAGES + 1):
    print(f"📄 {page} 페이지 크롤링 중...")
    time.sleep(2)

    boxes = driver.find_elements(By.CSS_SELECTOR, "div.infoBox")

    for box in boxes:
        try:
            # 제조사
            maker = box.find_element(By.CSS_SELECTOR, "h4 span").text.strip()

            # 모델명
            model = box.find_element(By.CSS_SELECTOR, "h4 p").text.strip()

            # 이미지
            image = box.find_element(By.CSS_SELECTOR, "dt img").get_attribute("src")

            # 국고보조금
            subsidy = None
            dds = box.find_elements(By.TAG_NAME, "dd")
            for dd in dds:
                if "국고보조금" in dd.text:
                    subsidy = dd.text.replace("국고보조금", "").replace(":", "").strip()
                    break

            results.append({
                "maker": maker,
                "model": model,
                "image": image,
                "subsidy": subsidy,
                "page": page,
                "crawled_at": datetime.now()
            })

        except Exception:
            continue

    if page < TOTAL_PAGES:
        try:
            next_btn = driver.find_element(By.CSS_SELECTOR, "a.next")
            driver.execute_script("arguments[0].click();", next_btn)
        except Exception:
            break

driver.quit()

# CSV 저장
output_dir = "data/subsidy"
os.makedirs(output_dir, exist_ok=True)

output_path = os.path.join(output_dir, "ev_subsidy_core.csv")
df = pd.DataFrame(results)
df.to_csv(output_path, index=False, encoding="utf-8-sig")

print(f"✅ 총 {len(df)}대 저장 완료 → {output_path}")