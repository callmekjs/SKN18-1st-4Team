"""
친환경 전기이륜차 크롤러 (env_van_crawler.py, test_env_motorcycle.html 참조)
- Selenium 사용, 전기이륜차(label for="ev04") 탭
- div.infoBox에서 제조사, 모델명, 이미지, 국고보조금 추출 (12페이지까지) → data/subsidy 저장
"""
import os
import time

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import pandas as pd

# 로컬 테스트: True → test_env_motorcycle.html, False → ev.or.kr 실서버
USE_LOCAL_TEST = False

ENV_MOTORCYCLE_URL = "https://ev.or.kr/nportal/buySupprt/initSubsidyTargetVehicleAction.do"


def _el_text(el) -> str:
    if not el:
        return ""
    t = el.text or el.get_attribute("textContent") or ""
    return t.strip()


def crawl_one_box(box) -> dict | None:
    """단일 infoBox에서 제조사, 모델명, 이미지, 국고보조금 추출"""
    try:
        maker_el = box.find_element(By.CSS_SELECTOR, "h4 span")
        maker = _el_text(maker_el)

        model_el = box.find_element(By.CSS_SELECTOR, "h4 p")
        model = _el_text(model_el)

        img_el = box.find_element(By.CSS_SELECTOR, "dt img")
        image = img_el.get_attribute("src") or ""
        if image and image.startswith("/"):
            image = "https://ev.or.kr" + image

        subsidy = ""
        dds = box.find_elements(By.TAG_NAME, "dd")
        for dd in dds:
            txt = _el_text(dd)
            if "국고보조금" in txt or "보조금" in txt:
                subsidy = txt.split(":", 1)[-1].strip() if ":" in txt else txt.replace("국고보조금", "").replace("보조금", "").strip()
                break

        return {"제조사": maker, "모델명": model, "이미지": image, "국고보조금": subsidy}
    except Exception:
        return None


def main():
    driver = webdriver.Chrome()

    if USE_LOCAL_TEST:
        file_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "test_env_motorcycle.html"))
        driver.get("file:///" + file_path)
        print("📄 로컬 테스트: test_env_motorcycle.html")
    else:
        driver.get(ENV_MOTORCYCLE_URL)
        print(f"📄 실서버: {ENV_MOTORCYCLE_URL}")
        time.sleep(2)

        # 전기이륜차 탭 선택 (label for="ev04")
        try:
            label = driver.find_element(By.CSS_SELECTOR, "label[for='ev04']")
            driver.execute_script("arguments[0].click();", label)
            print("📌 전기이륜차 필터 선택")
            time.sleep(5)
            try:
                WebDriverWait(driver, 20).until(
                    EC.visibility_of_element_located((By.CSS_SELECTOR, "div.infoBox h4 span"))
                )
            except Exception:
                pass
            time.sleep(3)
        except Exception:
            try:
                ev04 = driver.find_element(By.ID, "ev04")
                driver.execute_script("arguments[0].click();", ev04)
                print("📌 전기이륜차 필터 선택 (ev04)")
                time.sleep(5)
            except Exception as e:
                print("⚠️ 전기이륜차 탭을 찾지 못했습니다.", e)

    time.sleep(2)
    results = []
    page = 1
    prev_signature = None

    while page <= 12:
        print(f"📄 {page}페이지 크롤링 중...")
        time.sleep(2)

        boxes = driver.find_elements(By.CSS_SELECTOR, "div.infoBox")
        if not boxes:
            print("  (데이터 없음, 종료)")
            break

        page_rows = []
        for box in boxes:
            row = crawl_one_box(box)
            if row and (row["제조사"] or row["모델명"]):
                results.append(row)
                page_rows.append(row)
                print(f"  → {row['제조사']} {row['모델명']} | 국고보조금: {row['국고보조금']}")

        if USE_LOCAL_TEST:
            break

        curr_signature = tuple((r["제조사"], r["모델명"]) for r in page_rows)
        if prev_signature is not None and curr_signature == prev_signature:
            print("  (페이지 끝, 종료)")
            break
        prev_signature = curr_signature

        if page >= 12:
            print("  (12페이지 도달, 종료)")
            break

        try:
            next_btn = driver.find_element(By.CSS_SELECTOR, "a.next")
            cls = next_btn.get_attribute("class") or ""
            if "off" in cls or "disabled" in cls:
                break
            driver.execute_script("arguments[0].click();", next_btn)
        except Exception:
            break

        page += 1

    driver.quit()

    output_dir = os.path.join(os.path.dirname(__file__), "..", "data", "subsidy")
    os.makedirs(output_dir, exist_ok=True)
    output_path = os.path.join(output_dir, "env_motorcycle_subsidy.csv")
    df = pd.DataFrame(results)
    if not df.empty:
        df = df[["제조사", "모델명", "이미지", "국고보조금"]]
        df.to_csv(output_path, index=False, encoding="utf-8-sig")

    print(f"✅ 총 {len(results)}건 저장 완료 → {output_path}")


if __name__ == "__main__":
    main()
