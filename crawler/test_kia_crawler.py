from selenium import webdriver
import tempfile
import time
import os

html = """
<!DOCTYPE html>
<html lang="ko">
<head>
    <meta charset="UTF-8">
    <title>FAQ Test</title>
</head>
<body>
<div class="cmp-accordion__item" data-cmp-hook-accordion="item" data-cmp-expanded="" id="accordion-item-0">
    <div class="cmp-accordion__header">
        <button id="accordion-item-0-button"
            class="cmp-accordion__button cmp-accordion__button--expanded"
            aria-expanded="true"
            aria-controls="accordion-item-0-panel">
            <span class="cmp-accordion__title">
                빌트인 캠 이벤트 알림을 설정했는데도 알림 메세지가 오지 않습니다. 어떻게 해야 하나요?
            </span>
            <span class="cmp-accordion__icon">
                <span class="line"></span>
                <span class="line"></span>
            </span>
        </button>
    </div>

    <div id="accordion-item-0-panel"
         class="cmp-accordion__panel cmp-accordion__panel--expanded"
         role="region"
         aria-labelledby="accordion-item-0-button">
        <div class="container responsivegrid">
            <div class="faqinner__wrap">
                <div>
                    <p>① 이벤트 알림은 민감도 설정값이 3단계 이하인 경우만 제공하고 있습니다.&nbsp;</p>
                    <p>민감도 4단계 이상 설정한 경우에도, 이벤트 알림 여부와 상관없이 녹화기능은 작동하고 있으니, 걱정마세요.&nbsp;</p>
                    <p>*&nbsp;민감도 4,5단계 이벤트 알림 없는 이유 : 이벤트 알림은 주차 후 최대 5회까지 제공되며, 민감도를 높게 설정할 경우 정말 중요한 이벤트 알림을 받을 수 없어 민감도 보통 이하에서만 알림을 제공하고 있습니다.</p>
                    <p>* 이벤트 알림 설정 방법 : 인포테인먼트 시스템의 빌트인 캠 화면에서 '빌트인 캠 설정&gt;녹화&gt;주차 중 이벤트 알림'을 선택하면 커넥티드 서비스 앱을 통해 알림을 받을 수 있습니다. 단, 커넥티드 서비스에 가입 후 앱에서도 알림을 받도록 설정하여야 합니다.</p>
                    <p>&nbsp;</p>
                    <p>② 이벤트 알림은 불필요한 알림이 가지 않도록 차량 잠금(도난경보장치 경계 상태) 후 발생한 이벤트에 대해서만 알림을 보내고 있습니다. 녹화 기능은 작동하고 있으니, 걱정 마세요.</p>
                </div>
                <ul class="thumb-img__list colum-1 border"></ul>
            </div>
        </div>
    </div>
</div>
</body>
</html>
"""

with tempfile.NamedTemporaryFile(delete=False, suffix=".html", mode="w", encoding="utf-8") as f:
    f.write(html)
    file_path = f.name

driver = webdriver.Chrome()
driver.get("file://" + file_path)

time.sleep(10)

driver.quit()
os.remove(file_path)