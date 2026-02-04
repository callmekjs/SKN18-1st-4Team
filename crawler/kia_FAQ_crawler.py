from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import time
import os
import pandas as pd
from datetime import datetime

print("=" * 80)
print("🚀 기아 FAQ 크롤러 시작")
print("=" * 80)

driver = webdriver.Chrome()
print(f"✅ Chrome 드라이버 초기화 완료")

print(f"\n📡 페이지 로딩 중: https://www.kia.com/kr/customer-service/center/faq")
driver.get("https://www.kia.com/kr/customer-service/center/faq")
print(f"⏳ 초기 로딩 대기 (3초)...")
time.sleep(3)

# 현재 URL 확인
current_url = driver.current_url
print(f"📍 현재 URL: {current_url}")

# 페이지 제목 확인
page_title = driver.title
print(f"📄 페이지 제목: {page_title}")

OUTPUT_DIR = os.path.join("data", "Kia_Faq")
os.makedirs(OUTPUT_DIR, exist_ok=True)
OUTPUT_PATH = os.path.join(OUTPUT_DIR, "kia_faq_full.csv")

results = []
TOTAL_PAGES = 23

wait = WebDriverWait(driver, 20)

# "전체" 탭 찾기 및 클릭
print(f"\n{'=' * 80}")
print("🔍 '전체' 탭 찾는 중...")
print(f"{'=' * 80}")

try:
    # HTML 구조: <button class="tabs__btn"><span class="name">전체</span></button>
    print("   - XPath로 '전체' 버튼 찾기 시도: //button[@class='tabs__btn']//span[text()='전체']/parent::button")
    all_tab = wait.until(
        EC.element_to_be_clickable((By.XPATH, "//button[@class='tabs__btn']//span[@class='name' and text()='전체']/parent::button"))
    )
    print(f"   ✅ '전체' 탭 발견됨")
    print(f"   - 탭 텍스트: {all_tab.text}")
    print(f"   - 탭 클래스: {all_tab.get_attribute('class')}")
    print(f"   - 탭 ID: {all_tab.get_attribute('id')}")
    
    print("   - '전체' 탭 클릭 중...")
    driver.execute_script("arguments[0].click();", all_tab)
    print("   ✅ '전체' 탭 클릭 완료")
    
    print("   ⏳ FAQ 로드 대기 (5초)...")
    time.sleep(5)
    print("   ✅ 대기 완료")
    
except Exception as e:
    print(f"   ❌ '전체' 탭 클릭 실패: {e}")
    print(f"   - 예외 타입: {type(e).__name__}")
    print(f"   - 예외 메시지: {str(e)}")
    
    # 대체 방법 시도
    print("\n   🔄 대체 방법 시도 중...")
    try:
        # 방법 1: CSS 선택자로 찾기
        try:
            all_tab = driver.find_element(By.CSS_SELECTOR, "button.tabs__btn span.name")
            all_tab = all_tab.find_element(By.XPATH, "./parent::button")
            if '전체' in all_tab.text:
                print(f"      ✅ CSS 선택자로 '전체' 버튼 발견! 클릭 시도...")
                driver.execute_script("arguments[0].click();", all_tab)
                time.sleep(5)
        except:
            # 방법 2: 모든 버튼에서 찾기
            all_buttons = driver.find_elements(By.CSS_SELECTOR, "button.tabs__btn")
            print(f"   - 발견된 tabs__btn 버튼 개수: {len(all_buttons)}")
            for i, btn in enumerate(all_buttons, 1):
                btn_text = btn.text.strip()
                print(f"      {i}. 버튼 텍스트: '{btn_text}' | 클래스: {btn.get_attribute('class')}")
                if '전체' in btn_text:
                    print(f"      ✅ '전체' 버튼 발견! 클릭 시도...")
                    driver.execute_script("arguments[0].click();", btn)
                    time.sleep(5)
                    break
    except Exception as e2:
        print(f"   ❌ 대체 방법도 실패: {e2}")

# FAQ 요소가 나타날 때까지 명시적으로 대기
print(f"\n{'=' * 80}")
print("⏳ FAQ 요소 로딩 대기 중...")
print(f"{'=' * 80}")

try:
    print("   - 선택자: div.cmp-accordion__item, button.cmp-accordion__button")
    wait.until(
        EC.presence_of_element_located((By.CSS_SELECTOR, "div.cmp-accordion__item, button.cmp-accordion__button"))
    )
    print("   ✅ FAQ 요소 발견됨")
except Exception as e:
    print(f"   ⚠️ FAQ 요소 대기 실패: {e}")
    print(f"   - 예외 타입: {type(e).__name__}")

# 페이지 소스 일부 확인
print(f"\n{'=' * 80}")
print("🔍 페이지 구조 분석 중...")
print(f"{'=' * 80}")

try:
    page_source = driver.page_source
    print(f"   - 페이지 소스 길이: {len(page_source)} 문자")
    print(f"   - 'accordion' 포함 여부: {'accordion' in page_source.lower()}")
    print(f"   - 'cmp-accordion' 포함 여부: {'cmp-accordion' in page_source}")
    print(f"   - 'accordion__item' 포함 여부: {'accordion__item' in page_source}")
    print(f"   - 'accordion__button' 포함 여부: {'accordion__button' in page_source}")
    
    # 페이지 소스에서 관련 부분 찾기
    if 'accordion' in page_source.lower():
        import re
        accordion_matches = re.findall(r'class="[^"]*accordion[^"]*"', page_source, re.IGNORECASE)
        print(f"   - 발견된 accordion 관련 클래스 (최대 10개):")
        for i, match in enumerate(accordion_matches[:10], 1):
            print(f"      {i}. {match}")
except Exception as e:
    print(f"   ❌ 페이지 구조 분석 실패: {e}")

for page in range(1, TOTAL_PAGES + 1):
    print(f"\n{'=' * 80}")
    print(f"📄 {page} 페이지 크롤링 중...")
    print(f"{'=' * 80}")
    time.sleep(2)
    
    # 각 페이지마다 "전체" 버튼이 클릭되어 있는지 확인
    print(f"\n🔍 '전체' 버튼 상태 확인 중...")
    try:
        # "전체" 버튼 찾기 (HTML 구조: <button class="tabs__btn"><span class="name">전체</span></button>)
        all_tab = None
        try:
            all_tab = driver.find_element(By.XPATH, "//button[@class='tabs__btn']//span[@class='name' and text()='전체']/parent::button")
        except:
            # 대체 방법 1: CSS 선택자
            try:
                span = driver.find_element(By.CSS_SELECTOR, "button.tabs__btn span.name")
                if '전체' in span.text:
                    all_tab = span.find_element(By.XPATH, "./parent::button")
            except:
                # 대체 방법 2: 모든 tabs__btn 버튼에서 찾기
                all_buttons = driver.find_elements(By.CSS_SELECTOR, "button.tabs__btn")
                for btn in all_buttons:
                    if '전체' in btn.text:
                        all_tab = btn
                        break
        
        if all_tab:
            # 버튼이 활성화되어 있는지 확인 (aria-selected, class 등)
            is_active = False
            aria_selected = all_tab.get_attribute('aria-selected')
            button_class = all_tab.get_attribute('class') or ''
            
            if aria_selected == 'true' or 'active' in button_class.lower() or 'selected' in button_class.lower() or 'is-active' in button_class.lower():
                is_active = True
                print(f"   ✅ '전체' 버튼이 이미 활성화되어 있습니다.")
            else:
                print(f"   ⚠️ '전체' 버튼이 비활성화되어 있습니다. 클릭합니다...")
                driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", all_tab)
                time.sleep(0.5)
                driver.execute_script("arguments[0].click();", all_tab)
                print(f"   ✅ '전체' 버튼 클릭 완료")
                time.sleep(3)  # FAQ 로드 대기
        else:
            print(f"   ⚠️ '전체' 버튼을 찾을 수 없습니다.")
    except Exception as e:
        print(f"   ⚠️ '전체' 버튼 확인 실패: {e}")
    
    # 여러 방법으로 FAQ 찾기 시도
    items = []
    
    print(f"\n🔍 방법 1: CSS 선택자로 찾기 (div.cmp-accordion__item)")
    try:
        items = driver.find_elements(By.CSS_SELECTOR, "div.cmp-accordion__item")
        print(f"   - 발견된 요소 수: {len(items)}")
        if items:
            print(f"   ✅ 방법 1 성공: {len(items)}개 FAQ 발견")
            # 첫 번째 요소 상세 정보
            try:
                first_item = items[0]
                print(f"   - 첫 번째 요소 클래스: {first_item.get_attribute('class')}")
                print(f"   - 첫 번째 요소 ID: {first_item.get_attribute('id')}")
            except:
                pass
    except Exception as e:
        print(f"   ❌ 방법 1 실패: {e}")
        print(f"   - 예외 타입: {type(e).__name__}")
    
    # 방법 2: 버튼으로 찾기
    if not items:
        print(f"\n🔍 방법 2: 버튼으로 찾기 (button.cmp-accordion__button)")
        try:
            buttons = driver.find_elements(By.CSS_SELECTOR, "button.cmp-accordion__button")
            print(f"   - 발견된 버튼 수: {len(buttons)}")
            if buttons:
                items = []
                for btn in buttons:
                    try:
                        item = btn.find_element(By.XPATH, "./ancestor::div[contains(@class, 'cmp-accordion__item')]")
                        if item not in items:
                            items.append(item)
                    except Exception as e:
                        print(f"   - 버튼의 부모 아이템 찾기 실패: {e}")
                if items:
                    print(f"   ✅ 방법 2 성공: {len(items)}개 FAQ 발견")
        except Exception as e:
            print(f"   ❌ 방법 2 실패: {e}")
            print(f"   - 예외 타입: {type(e).__name__}")
    
    # 방법 3: JavaScript로 찾기
    if not items:
        print(f"\n🔍 방법 3: JavaScript로 찾기")
        try:
            items = driver.execute_script("""
                const results = [];
                const items = document.querySelectorAll('div.cmp-accordion__item');
                items.forEach(item => results.push(item));
                return results;
            """)
            print(f"   - JavaScript로 발견된 요소 수: {len(items) if items else 0}")
            if items:
                print(f"   ✅ 방법 3 성공: {len(items)}개 FAQ 발견")
        except Exception as e:
            print(f"   ❌ 방법 3 실패: {e}")
            print(f"   - 예외 타입: {type(e).__name__}")
    
    # 방법 4: XPath로 찾기
    if not items:
        print(f"\n🔍 방법 4: XPath로 찾기 (//div[contains(@class, 'accordion')])")
        try:
            items = driver.find_elements(By.XPATH, "//div[contains(@class, 'accordion')]")
            print(f"   - 발견된 요소 수: {len(items)}")
            if items:
                print(f"   ✅ 방법 4 성공: {len(items)}개 FAQ 발견")
        except Exception as e:
            print(f"   ❌ 방법 4 실패: {e}")
            print(f"   - 예외 타입: {type(e).__name__}")
    
    print(f"\n📊 최종 결과: {len(items) if items else 0}개 FAQ 발견")
    
    # 디버깅: FAQ를 찾지 못한 경우 상세 정보
    if not items or len(items) == 0:
        print(f"\n⚠️ {page} 페이지에 FAQ가 없습니다. 상세 디버깅 시작...")
        print(f"{'=' * 80}")
        
        try:
            # 모든 버튼 확인
            all_buttons = driver.find_elements(By.TAG_NAME, "button")
            print(f"   - 전체 버튼 개수: {len(all_buttons)}")
            if len(all_buttons) > 0:
                print(f"   - 처음 10개 버튼 정보:")
                for i, btn in enumerate(all_buttons[:10], 1):
                    try:
                        btn_text = btn.text[:50] if btn.text else "(텍스트 없음)"
                        btn_class = btn.get_attribute('class') or "(클래스 없음)"
                        print(f"      {i}. 텍스트: '{btn_text}' | 클래스: {btn_class}")
                    except:
                        print(f"      {i}. 정보 추출 실패")
            
            # accordion 관련 요소 확인
            accordion_elements = driver.find_elements(By.CSS_SELECTOR, "[class*='accordion']")
            print(f"\n   - accordion 관련 요소: {len(accordion_elements)}개")
            if len(accordion_elements) > 0:
                print(f"   - 처음 5개 요소 정보:")
                for i, elem in enumerate(accordion_elements[:5], 1):
                    try:
                        elem_tag = elem.tag_name
                        elem_class = elem.get_attribute('class') or "(클래스 없음)"
                        print(f"      {i}. 태그: {elem_tag} | 클래스: {elem_class}")
                    except:
                        print(f"      {i}. 정보 추출 실패")
            
            # div 요소 확인
            all_divs = driver.find_elements(By.TAG_NAME, "div")
            print(f"\n   - 전체 div 개수: {len(all_divs)}")
            
            # 클래스에 'accordion'이 포함된 div 찾기
            accordion_divs = [div for div in all_divs if 'accordion' in (div.get_attribute('class') or '').lower()]
            print(f"   - 'accordion'이 포함된 div: {len(accordion_divs)}개")
            if len(accordion_divs) > 0:
                print(f"   - 처음 5개 div 정보:")
                for i, div in enumerate(accordion_divs[:5], 1):
                    try:
                        div_class = div.get_attribute('class')
                        div_id = div.get_attribute('id') or "(ID 없음)"
                        print(f"      {i}. 클래스: {div_class} | ID: {div_id}")
                    except:
                        print(f"      {i}. 정보 추출 실패")
            
            # 현재 페이지 URL 확인
            print(f"\n   - 현재 페이지 URL: {driver.current_url}")
            
            # 페이지 소스 일부 저장 (디버깅용)
            if page == 1:
                debug_file = os.path.join(OUTPUT_DIR, "debug_page_source.html")
                with open(debug_file, "w", encoding="utf-8") as f:
                    f.write(driver.page_source)
                print(f"   - 페이지 소스 저장됨: {debug_file}")
            
        except Exception as e:
            print(f"   ❌ 디버깅 실패: {e}")
            print(f"   - 예외 타입: {type(e).__name__}")
            import traceback
            print(f"   - 상세 오류:\n{traceback.format_exc()}")
    
    if not items or len(items) == 0:
        print(f"\n⚠️ {page} 페이지에 FAQ가 없습니다. 다음 페이지로 이동 시도...")
        if page < TOTAL_PAGES:
            try:
                # 여러 선택자로 다음 페이지 버튼 찾기
                next_selectors = [
                    # HTML 구조: <button class="pagigation-btn-next"><span class="ir-text">다음</span></button>
                    (By.XPATH, "//button[@class='pagigation-btn-next']//span[@class='ir-text' and text()='다음']/parent::button"),
                    (By.CSS_SELECTOR, "button.pagigation-btn-next"),
                    (By.XPATH, "//button[contains(@class, 'pagigation-btn-next')]"),
                    (By.CSS_SELECTOR, "a.next"),
                    (By.CSS_SELECTOR, "button.next"),
                    (By.CSS_SELECTOR, ".pagination .next"),
                    (By.XPATH, "//a[contains(text(), '다음')]"),
                    (By.XPATH, "//button[contains(text(), '다음')]"),
                    (By.XPATH, f"//a[text()='{page + 1}']"),
                ]
                
                next_btn = None
                for by, selector in next_selectors:
                    try:
                        next_btn = driver.find_element(by, selector)
                        print(f"   ✅ 다음 페이지 버튼 발견: {selector}")
                        break
                    except:
                        continue
                
                if next_btn:
                    driver.execute_script("arguments[0].scrollIntoView();", next_btn)
                    time.sleep(1)
                    driver.execute_script("arguments[0].click();", next_btn)
                    time.sleep(5)
                    print(f"   ✅ {page + 1} 페이지로 이동 완료")
                else:
                    print(f"   ❌ {page + 1} 페이지로 이동 실패 (다음 버튼을 찾을 수 없음)")
                    break
            except Exception as e:
                print(f"   ❌ {page + 1} 페이지로 이동 실패: {e}")
                print(f"   - 예외 타입: {type(e).__name__}")
                import traceback
                print(f"   - 상세 오류:\n{traceback.format_exc()}")
                break
        continue
    
    # 각 FAQ 아이템 처리 (전체)
    print(f"\n📝 FAQ 데이터 수집 시작 (전체 {len(items)}개)...")
    for idx, item in enumerate(items, start=1):
        try:
            print(f"\n   [{idx}/{len(items)}] FAQ 처리 중...")
            
            # 버튼 찾기
            button = item.find_element(By.CSS_SELECTOR, "button.cmp-accordion__button")
            
            # 질문 추출
            title_span = button.find_element(By.CSS_SELECTOR, "span.cmp-accordion__title")
            question = title_span.text.strip()
            print(f"      ✅ 질문 추출: {question[:50]}...")
            
            # 버튼 클릭하여 답변 열기
            driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", button)
            time.sleep(0.3)
            
            # 버튼이 이미 열려있는지 확인
            aria_expanded = button.get_attribute('aria-expanded')
            is_expanded = aria_expanded == 'true'
            
            if not is_expanded:
                print(f"      - 답변 패널이 닫혀있습니다. 버튼 클릭 중...")
                driver.execute_script("arguments[0].click();", button)
                time.sleep(0.5)  # 답변 로드 대기
            else:
                print(f"      - 답변 패널이 이미 열려있습니다.")
            
            # 답변 추출 (여러 방법 시도)
            answer = ""
            try:
                # 방법 1: 패널에서 직접 추출
                panel = item.find_element(By.CSS_SELECTOR, "div.cmp-accordion__panel")
                answer = panel.text.strip()
                
                if not answer:
                    # 방법 2: JavaScript로 추출
                    answer = driver.execute_script("""
                        const item = arguments[0];
                        const panel = item.querySelector('div.cmp-accordion__panel');
                        if (panel) {
                            return panel.innerText.trim();
                        }
                        return '';
                    """, item)
                
                if not answer:
                    # 방법 3: 패널 내부의 모든 텍스트 추출
                    try:
                        panel_elements = panel.find_elements(By.XPATH, ".//*")
                        answer_parts = []
                        for elem in panel_elements:
                            text = elem.text.strip()
                            if text and text not in answer_parts:
                                answer_parts.append(text)
                        answer = " ".join(answer_parts)
                    except:
                        pass
                
                print(f"      ✅ 답변 추출: {len(answer)} 문자")
            except Exception as e:
                print(f"      ⚠️ 답변 추출 실패: {e}")
                answer = ""
            
            results.append({
                "page": page,
                "index": idx,
                "question": question,
                "answer": answer,
                "crawled_at": datetime.now()
            })
            
            print(f"      ✅ {page}페이지 {idx}번 FAQ 수집 완료")
            
        except Exception as e:
            print(f"      ❌ {page}페이지 {idx}번 FAQ 수집 실패: {e}")
            print(f"      - 예외 타입: {type(e).__name__}")
            import traceback
            print(f"      - 상세 오류:\n{traceback.format_exc()}")
            continue
    
    # 다음 페이지로 이동
    if page < TOTAL_PAGES:
        print(f"\n➡️ 다음 페이지로 이동 준비 중...")
        try:
            # 여러 선택자로 다음 페이지 버튼 찾기
            next_selectors = [
                # HTML 구조: <button class="pagigation-btn-next"><span class="ir-text">다음</span></button>
                (By.XPATH, "//button[@class='pagigation-btn-next']//span[@class='ir-text' and text()='다음']/parent::button"),
                (By.CSS_SELECTOR, "button.pagigation-btn-next"),
                (By.XPATH, "//button[contains(@class, 'pagigation-btn-next')]"),
                (By.CSS_SELECTOR, "a.next"),
                (By.CSS_SELECTOR, "button.next"),
                (By.CSS_SELECTOR, ".pagination .next"),
                (By.XPATH, "//a[contains(text(), '다음')]"),
                (By.XPATH, "//button[contains(text(), '다음')]"),
                (By.XPATH, f"//a[text()='{page + 1}']"),
            ]
            
            next_btn = None
            for by, selector in next_selectors:
                try:
                    next_btn = driver.find_element(by, selector)
                    print(f"   ✅ 다음 페이지 버튼 발견: {selector}")
                    break
                except:
                    continue
            
            if next_btn:
                driver.execute_script("arguments[0].scrollIntoView();", next_btn)
                time.sleep(1)
                driver.execute_script("arguments[0].click();", next_btn)
                time.sleep(5)
                print(f"   ✅ {page + 1} 페이지로 이동 완료")
            else:
                print(f"   ❌ {page + 1} 페이지로 이동 실패 (다음 버튼을 찾을 수 없음)")
                break
        except Exception as e:
            print(f"   ❌ {page} 페이지 다음 페이지 버튼 클릭 실패: {e}")
            print(f"   - 예외 타입: {type(e).__name__}")
            import traceback
            print(f"   - 상세 오류:\n{traceback.format_exc()}")
            break

print(f"\n{'=' * 80}")
print("🏁 크롤링 종료")
print(f"{'=' * 80}")

driver.quit()

# CSV 저장
if results:
    df = pd.DataFrame(results)
    df.to_csv(OUTPUT_PATH, index=False, encoding="utf-8-sig")
    print(f"\n✅ 총 {len(df)}개 FAQ 크롤링 완료 → {OUTPUT_PATH}")
else:
    print("\n❌ 크롤링된 FAQ가 없습니다.")
    print("💡 브라우저가 열려있는 동안 페이지를 확인하여 실제 구조를 확인해보세요.")
    print(f"💡 디버깅 파일 확인: {os.path.join(OUTPUT_DIR, 'debug_page_source.html')}")