import streamlit as st
from utilities.money_utility import get_subsidy_data

# 페이지 설정
st.set_page_config(
    page_title="보조금 정보",
    page_icon="💰",
    layout="wide"
)

st.title("💰 친환경 자동차 보조금 정보")

st.header("보조금 정보")

# 차종 선택
OPTIONS = [
    "전기 승용차", "전기 트럭", "전기 승합차", "전기 이륜차",
    "수소 승용차", "수소 트럭", "수소 승합차", "수소 특수차",
]
car_type = st.selectbox("차종 선택:", OPTIONS)

# DB(ev_subsidy)에서 보조금 데이터 로드
all_data = get_subsidy_data(car_type)

if all_data is not None and not all_data.empty:
    st.subheader(f"{car_type} 보조금 목록")
    all_data = all_data.reset_index(drop=True)

    # 헤더
    h1, h2, h3, h4, h5 = st.columns([0.5, 1, 2, 1.2, 1])
    with h1:
        st.markdown("**순번**")
    with h2:
        st.markdown("**제조사**")
    with h3:
        st.markdown("**모델명**")
    with h4:
        st.markdown("**이미지**")
    with h5:
        st.markdown("**국고보조금**")

    st.divider()

    for i, (_, row) in enumerate(all_data.iterrows(), 1):
        c1, c2, c3, c4, c5 = st.columns([0.5, 1, 2, 1.2, 1])
        with c1:
            st.write(i)
        with c2:
            st.write(row["제조사"])
        with c3:
            st.write(row["모델명"])
        with c4:
            img_url = str(row.get("이미지", "")).strip()
            if img_url and "null" not in img_url.lower():
                if not img_url.startswith("http"):
                    img_url = "https://ev.or.kr" + (img_url if img_url.startswith("/") else "/" + img_url)
                with st.expander("🖼️ 이미지 보기", expanded=False):
                    try:
                        st.image(img_url, use_container_width=True)
                    except Exception:
                        st.caption(f"[링크]({img_url})")
            else:
                st.caption("-")
        with c5:
            st.write(row["국고보조금"])
        st.divider()

else:
    st.info(f"{car_type} 보조금 데이터가 없습니다. DB(ev_subsidy)에 데이터를 넣은 뒤 다시 시도해주세요.")
