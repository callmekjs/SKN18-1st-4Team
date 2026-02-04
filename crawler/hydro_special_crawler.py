"""
수소특수차 크롤러 (test_hydro_sepcial.html 참조)
- Selenium 사용, 수소차(vt02) → 수소특수차(h204) 탭 선택
- div.infoBox에서 제조사, 모델명, 이미지, 국고보조금 추출 (1페이지) → data/subsidy 저장
"""
import os
import time

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import pandas as pd

# 로컬 테스트: True → test_hydro_sepcial.html, False → ev.or.kr 실서버
USE_LOCAL_TEST = False

HYDRO_SPECIAL_URL = "https://ev.or.kr/nportal/buySupprt/initSubsidyTargetVehicleAction.do"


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
        file_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "test_hydro_sepcial.html"))
        driver.get("file:///" + file_path)
        print("📄 로컬 테스트: test_hydro_sepcial.html")
    else:
        driver.get(HYDRO_SPECIAL_URL)
        print(f"📄 실서버: {HYDRO_SPECIAL_URL}")
        time.sleep(2)

        # 1단계: 수소차 탭 선택 (label for="vt02")
        try:
            label_vt02 = driver.find_element(By.CSS_SELECTOR, "label[for='vt02']")
            driver.execute_script("arguments[0].click();", label_vt02)
            print("📌 수소차 필터 선택")
            time.sleep(4)
        except Exception:
            try:
                vt02 = driver.find_element(By.ID, "vt02")
                driver.execute_script("arguments[0].click();", vt02)
                print("📌 수소차 필터 선택 (vt02)")
                time.sleep(4)
            except Exception as e:
                print("⚠️ 수소차 탭을 찾지 못했습니다.", e)

        # 2단계: 수소특수차 탭 선택 (label for="h204")
        try:
            label_h204 = driver.find_element(By.CSS_SELECTOR, "label[for='h204']")
            driver.execute_script("arguments[0].click();", label_h204)
            print("📌 수소특수차 필터 선택")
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
                h204 = driver.find_element(By.ID, "h204")
                driver.execute_script("arguments[0].click();", h204)
                print("📌 수소특수차 필터 선택 (h204)")
                time.sleep(5)
            except Exception as e:
                print("⚠️ 수소특수차 탭을 찾지 못했습니다.", e)

    time.sleep(2)
    results = []

    print("📄 1페이지 크롤링 중...")
    time.sleep(2)

    boxes = driver.find_elements(By.CSS_SELECTOR, "div.infoBox")
    if not boxes:
        print("  (데이터 없음)")

    for box in boxes:
        row = crawl_one_box(box)
        if row and (row["제조사"] or row["모델명"]):
            results.append(row)
            print(f"  → {row['제조사']} {row['모델명']} | 국고보조금: {row['국고보조금']}")

    driver.quit()

    output_dir = os.path.join(os.path.dirname(__file__), "..", "data", "subsidy")
    os.makedirs(output_dir, exist_ok=True)
    output_path = os.path.join(output_dir, "hydro_special_subsidy.csv")
    df = pd.DataFrame(results)
    if not df.empty:
        df = df[["제조사", "모델명", "이미지", "국고보조금"]]
        df.to_csv(output_path, index=False, encoding="utf-8-sig")

    print(f"✅ 총 {len(results)}건 저장 완료 → {output_path}")


if __name__ == "__main__":
    main()
