from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from datetime import datetime
import pandas as pd
import time
import os
import traceback

print("=" * 80)
print("🚀 현대자동차 FAQ 크롤러 시작")
print("=" * 80)

# ▼ 1. 크롬 드라이버 준비
driver = webdriver.Chrome()
print(f"✅ Chrome 드라이버 초기화 완료")
wait = WebDriverWait(driver, 20)

# ▼ 2. 현대 FAQ 실제 페이지 열기
URL = "https://www.hyundai.com/kr/ko/e/customer/center/faq"
print(f"\n📡 페이지 로딩 중: {URL}")
driver.get(URL)
print(f"⏳ 초기 로딩 대기 (3초)...")
time.sleep(3)

# 현재 URL 확인
current_url = driver.current_url
print(f"📍 현재 URL: {current_url}")

# 페이지 제목 확인
page_title = driver.title
print(f"📄 페이지 제목: {page_title}")

# ▼ 3. 탭 메뉴 로딩 대기
print(f"\n{'=' * 80}")
print("⏳ 탭 메뉴 로딩 대기 중...")
print(f"{'=' * 80}")

try:
    print("   - 선택자: ul.tab-menu__icon-wrapper li.tab-menu__icon")
    wait.until(
        EC.presence_of_element_located((By.CSS_SELECTOR, "ul.tab-menu__icon-wrapper li.tab-menu__icon"))
    )
    print("   ✅ 탭 메뉴 요소 발견됨")
except Exception as e:
    print(f"   ⚠️ 탭 메뉴 대기 실패: {e}")
    print(f"   - 예외 타입: {type(e).__name__}")
    import traceback
    print(f"   - 상세 오류:\n{traceback.format_exc()}")

# 페이지 소스 일부 확인
print(f"\n{'=' * 80}")
print("🔍 페이지 구조 분석 중...")
print(f"{'=' * 80}")

try:
    page_source = driver.page_source
    print(f"   - 페이지 소스 길이: {len(page_source)} 문자")
    print(f"   - 'tab-menu' 포함 여부: {'tab-menu' in page_source.lower()}")
    print(f"   - 'tab-menu__icon-wrapper' 포함 여부: {'tab-menu__icon-wrapper' in page_source}")
    print(f"   - 'tab-menu__icon' 포함 여부: {'tab-menu__icon' in page_source}")
    print(f"   - 'accordion' 포함 여부: {'accordion' in page_source.lower()}")
    print(f"   - 'cmp-accordion' 포함 여부: {'cmp-accordion' in page_source}")
    
    # 페이지 소스에서 관련 부분 찾기
    if 'tab-menu' in page_source.lower():
        import re
        tab_matches = re.findall(r'class="[^"]*tab-menu[^"]*"', page_source, re.IGNORECASE)
        print(f"   - 발견된 tab-menu 관련 클래스 (최대 10개):")
        for i, match in enumerate(tab_matches[:10], 1):
            print(f"      {i}. {match}")
except Exception as e:
    print(f"   ❌ 페이지 구조 분석 실패: {e}")

# 탭 버튼들 수집
print(f"\n{'=' * 80}")
print("🔍 탭 버튼 찾는 중...")
print(f"{'=' * 80}")

try:
    tab_items = driver.find_elements(By.CSS_SELECTOR, "ul.tab-menu__icon-wrapper li.tab-menu__icon")
    print(f"   ✅ 발견된 탭 개수: {len(tab_items)}")
    
    if len(tab_items) > 0:
        print(f"   - 탭 목록:")
        for i, li in enumerate(tab_items, 1):
            try:
                button = li.find_element(By.TAG_NAME, "button")
                span = button.find_element(By.TAG_NAME, "span")
                tab_text = span.text.strip()
                button_class = button.get_attribute('class') or ""
                is_active = 'active' in button_class.lower()
                print(f"      {i}. '{tab_text}' (활성화: {is_active}, 클래스: {button_class})")
            except Exception as e:
                print(f"      {i}. 탭 정보 추출 실패: {e}")
    else:
        print(f"   ⚠️ 탭을 찾을 수 없습니다. 디버깅 정보 출력...")
        # 대체 방법 시도
        try:
            all_buttons = driver.find_elements(By.TAG_NAME, "button")
            print(f"   - 전체 버튼 개수: {len(all_buttons)}")
            print(f"   - 처음 10개 버튼 정보:")
            for i, btn in enumerate(all_buttons[:10], 1):
                try:
                    btn_text = btn.text[:50] if btn.text else "(텍스트 없음)"
                    btn_class = btn.get_attribute('class') or "(클래스 없음)"
                    print(f"      {i}. 텍스트: '{btn_text}' | 클래스: {btn_class}")
                except:
                    print(f"      {i}. 정보 추출 실패")
        except Exception as e:
            print(f"   - 디버깅 실패: {e}")
except Exception as e:
    print(f"   ❌ 탭 버튼 찾기 실패: {e}")
    print(f"   - 예외 타입: {type(e).__name__}")
    import traceback
    print(f"   - 상세 오류:\n{traceback.format_exc()}")
    tab_items = []

results = []
num_tabs = len(tab_items)
TAB_NAMES = ["차량구매", "차량정비", "홈페이지", "블루멤버스", "모젠서비스", "블루링크", "현대 디지털 키", "빌트인캠", "기타"]
print(f"\n✅ 총 {num_tabs}개 탭 크롤링 예정: {TAB_NAMES[:num_tabs]}")

# ▼ 4. 각 탭(차량구매, 차량정비, 홈페이지, ... , 기타)을 차례대로 클릭하며 크롤링
for tab_index in range(1, num_tabs + 1):
    print(f"\n{'=' * 80}")
    print(f"📄 [{tab_index}/{num_tabs}] 탭 처리 중...")
    print(f"{'=' * 80}")
    
    try:
        # 매 반복마다 탭 요소를 다시 찾아 stale element 방지
        tab_items = driver.find_elements(By.CSS_SELECTOR, "ul.tab-menu__icon-wrapper li.tab-menu__icon")
        if tab_index > len(tab_items):
            print(f"   ⚠️ 탭 인덱스 {tab_index}가 범위를 벗어났습니다. 건너뜁니다.")
            continue
        li = tab_items[tab_index - 1]

        # 버튼과 탭 이름(span) 찾기
        print(f"\n🔍 탭 버튼 찾는 중...")
        try:
            button = li.find_element(By.TAG_NAME, "button")
            span = button.find_element(By.TAG_NAME, "span")
            category = span.text.strip()
            print(f"   ✅ 탭 발견: '{category}'")
            print(f"   - 버튼 클래스: {button.get_attribute('class')}")
            print(f"   - 버튼 title: {button.get_attribute('title')}")
        except Exception as e:
            print(f"   ❌ 탭 버튼 찾기 실패: {e}")
            print(f"   - 예외 타입: {type(e).__name__}")
            import traceback
            print(f"   - 상세 오류:\n{traceback.format_exc()}")
            continue

        # 탭 클릭
        print(f"\n🖱️ 탭 클릭 중: '{category}'")
        try:
            driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", button)
            time.sleep(0.2)
            driver.execute_script("arguments[0].click();", button)
            print(f"   ✅ 탭 클릭 완료")
            print(f"   ⏳ 탭 내용 로딩 대기 (1.5초)...")
            time.sleep(1.5)
            print(f"   ✅ 대기 완료")
        except Exception as e:
            print(f"   ❌ 탭 클릭 실패: {e}")
            print(f"   - 예외 타입: {type(e).__name__}")
            import traceback
            print(f"   - 상세 오류:\n{traceback.format_exc()}")
            continue

        # ▼ 4-1. 이 탭에서 질문/답변 목록(list-item) 수집 (페이지네이션 포함)
        page_num = 1
        tab_faq_count = 0
        while True:
            list_items = driver.find_elements(By.CSS_SELECTOR, "div.list-wrap div.list-item")
            if not list_items:
                if page_num == 1:
                    print(f"   ⚠️ '{category}' 탭에서 목록을 찾지 못했습니다.")
                break
            print(f"\n   📄 '{category}' 탭 — {page_num}페이지: {len(list_items)}개 항목")

            for idx, list_item in enumerate(list_items, start=1):
                try:
                    # 질문: button.list-title → span.list-content (또는 div.title 텍스트)
                    title_btn = list_item.find_element(By.CSS_SELECTOR, "button.list-title")
                    try:
                        content_span = list_item.find_element(By.CSS_SELECTOR, "span.list-content")
                        question = content_span.text.strip()
                    except Exception:
                        question = title_btn.text.strip()
                    if not question:
                        continue

                    # 클릭해서 답변 영역(div.conts) 펼치기
                    driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", title_btn)
                    time.sleep(0.1)
                    driver.execute_script("arguments[0].click();", title_btn)
                    time.sleep(0.4)

                    # 답변: div.conts 텍스트
                    answer = ""
                    try:
                        conts = list_item.find_element(By.CSS_SELECTOR, "div.conts")
                        answer = conts.text.strip()
                    except Exception:
                        try:
                            answer = driver.execute_script("""
                                const el = arguments[0];
                                const conts = el.querySelector('div.conts');
                                return conts ? conts.innerText.trim() : '';
                            """, list_item)
                        except Exception:
                            pass

                    results.append({
                        "category": category,
                        "question": question,
                        "answer": answer,
                        "tab_index": tab_index,
                        "faq_index": tab_faq_count + idx,
                        "crawled_at": datetime.now(),
                    })
                    tab_faq_count += 1
                except Exception as e:
                    print(f"      ⚠️ 항목 {idx} 수집 실패: {e}")
                    continue

            # 다음 페이지 버튼(다음) 클릭 — 마지막 페이지면 break
            try:
                # 현재 페이지 첫 질문 텍스트 저장 (클릭 후에도 같으면 같은 페이지 = 마지막 페이지)
                first_question_before = ""
                if list_items:
                    try:
                        first_btn = list_items[0].find_element(By.CSS_SELECTOR, "button.list-title")
                        first_question_before = first_btn.text.strip()
                    except Exception:
                        pass
                next_btn = driver.find_element(By.CSS_SELECTOR, "button.btn-next:not([disabled])")
                driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", next_btn)
                time.sleep(0.2)
                driver.execute_script("arguments[0].click();", next_btn)
                time.sleep(1.0)
                # 클릭 후 페이지가 바뀌었는지 확인
                list_items_after = driver.find_elements(By.CSS_SELECTOR, "div.list-wrap div.list-item")
                first_question_after = ""
                if list_items_after:
                    try:
                        first_btn_after = list_items_after[0].find_element(By.CSS_SELECTOR, "button.list-title")
                        first_question_after = first_btn_after.text.strip()
                    except Exception:
                        pass
                if first_question_before and first_question_after and first_question_before == first_question_after:
                    break  # 같은 페이지 = 마지막 페이지
                page_num += 1
            except Exception:
                break

        print(f"   ✅ '{category}' 탭 수집 완료: {tab_faq_count}개")

    except Exception as e:
        print(f"\n❌ 탭 {tab_index} 처리 실패: {e}")
        print(f"   - 예외 타입: {type(e).__name__}")
        import traceback
        print(f"   - 상세 오류:\n{traceback.format_exc()}")
        continue

# ▼ 5. 크롬 종료
print(f"\n{'=' * 80}")
print("🏁 크롤링 종료")
print(f"{'=' * 80}")

driver.quit()

# ▼ 6. CSV 저장
output_dir = os.path.join("data", "Hyundai_Faq")
os.makedirs(output_dir, exist_ok=True)
output_path = os.path.join(output_dir, "hyundai_faq_full.csv")

if results:
    df = pd.DataFrame(results)
    df.to_csv(output_path, index=False, encoding="utf-8-sig")
    print(f"\n✅ 총 {len(df)}개 현대 FAQ 크롤링 완료 → {output_path}")
    print(f"   - 카테고리별 통계:")
    if 'category' in df.columns:
        category_counts = df['category'].value_counts()
        for cat, count in category_counts.items():
            print(f"      - {cat}: {count}개")
else:
    print("\n❌ 크롤링된 FAQ 데이터가 없습니다.")
    print("💡 브라우저가 열려있는 동안 페이지를 확인하여 실제 구조를 확인해보세요.")
    print(f"💡 디버깅 파일 확인: {os.path.join(output_dir, 'debug_page_source.html')}")