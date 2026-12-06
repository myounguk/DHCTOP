import streamlit as st
import pandas as pd
from PIL import Image, ImageDraw, ImageFont
import io
import os

st.set_page_config(page_title="DHC 3기 예산 및 월례회 결산기", page_icon="📈", layout="wide")

CSV_FILE = "budget_2027.csv"

# 폰트 로드 유틸
def get_font(size):
    font_paths = [
        "/usr/share/fonts/truetype/nanum/NanumGothicBold.ttf",
        "/usr/share/fonts/truetype/nanum/NanumGothic.ttf",
        "C:/Windows/Fonts/malgun.ttf",
        "/System/Library/Fonts/AppleSDGothicNeo.ttc"
    ]
    for p in font_paths:
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size)
            except:
                continue
    return ImageFont.load_default()

# 1. 데이터 불러오기
if os.path.exists(CSV_FILE):
    df_budget = pd.read_csv(CSV_FILE)
else:
    st.error(f"{CSV_FILE} 파일을 찾을 수 없습니다.")
    st.stop()

st.title("🏛️ DHC 최고위 3기 2027년 예산 운영 & 월례회 결산 시스템")

# 탭 구성
tab1, tab2 = st.tabs(["📊 2027 연간 예산 대시보드", "📝 월례회 지출 정산 & 공지 생성"])

# ==========================================
# TAB 1: 연간 예산 대시보드
# ==========================================
with tab1:
    st.subheader("2027년도 사업계획 및 예산 집행 현황")
    
    total_budget = df_budget["budget"].sum()
    total_spent = df_budget["spent"].sum()
    balance = total_budget - total_spent
    burn_rate = (total_spent / total_budget * 100) if total_budget > 0 else 0

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("총 편성 예산", f"{total_budget:,} 원")
    col2.metric("총 집행 금액", f"{total_spent:,} 원")
    col3.metric("예산 잔여액", f"{balance:,} 원", delta=f"{-total_spent:,} 원")
    col4.metric("연간 예산 소진율", f"{burn_rate:.1f}%")

    st.progress(burn_rate / 100)

    st.markdown("#### 📋 2027년 세부 사업계획표")
    edited_df = st.data_editor(
        df_budget,
        column_config={
            "month": "구분(월)",
            "event_name": "행사 및 항목명",
            "budget": st.column_config.NumberColumn("편성 예산(원)", format="%d 원"),
            "spent": st.column_config.NumberColumn("실 집행액(원)", format="%d 원"),
            "status": "진행 상태"
        },
        disabled=["month"],
        use_container_width=True
    )
    
    if st.button("💾 예산 수정사항 저장하기"):
        edited_df.to_csv(CSV_FILE, index=False)
        st.success("2027년 예산 장부가 성공적으로 업데이트되었습니다!")

# ==========================================
# TAB 2: 월례회 결산 및 보고서 생성
# ==========================================
with tab2:
    st.subheader("📢 월례회 행사 지출 정산 및 원우 공유")
    
    c_left, c_right = st.columns([1, 1], gap="large")
    
    with c_left:
        st.markdown("##### 1. 이번 달 행사 선택")
        selected_month = st.selectbox("정산할 월을 선택하세요", df_budget["month"].tolist())
        target_row = df_budget[df_budget["month"] == selected_month].iloc[0]
        
        assigned_budget = int(target_row["budget"])
        event_title = target_row["event_name"]
        
        st.info(f"📌 **행사명**: {event_title} | **배정 예산**: {assigned_budget:,} 원")
        
        st.markdown("##### 2. 실 지출 세부 내역 입력")
        actual_meeting_date = st.date_input("행사 일자")
        attendees = st.text_input("참석 원우 명단 (쉼표 구분)", "김회장, 이총무, 박원우, 최원우, 정원우")
        num_attendees = len([x for x in attendees.split(",") if x.strip()])
        
        rounds = st.number_input("지출 차수 개수", min_value=1, max_value=4, value=2)
        exp_details = []
        for i in range(1, rounds + 1):
            rc1, rc2 = st.columns([2, 2])
            with rc1:
                item_name = st.text_input(f"{i}차 항목 (예: 만찬, 2차 와인)", f"{i}차 모임", key=f"item_{i}")
            with rc2:
                item_cost = st.number_input(f"{i}차 금액(원)", min_value=0, value=300000 * i, step=10000, key=f"cost_{i}")
            exp_details.append({"item": item_name, "cost": item_cost})
            
        total_spent_monthly = sum(x["cost"] for x in exp_details)
        diff = assigned_budget - total_spent_monthly
        
        # 즉시 예산안 파일에 실집행 반영 버튼
        if st.button("📊 이 지출 내역을 연간 예산 장부에 반영"):
            df_budget.loc[df_budget["month"] == selected_month, "spent"] = total_spent_monthly
            df_budget.loc[df_budget["month"] == selected_month, "status"] = "집행 완료"
            df_budget.to_csv(CSV_FILE, index=False)
            st.success(f"{selected_month} 집행액({total_spent_monthly:,}원)이 연간 장부에 기록되었습니다! (탭1에서 확인 가능)")

    with c_right:
        st.markdown("##### 3. 카카오톡 공유용 공지문")
        diff_str = f"절감 +{diff:,}원" if diff >= 0 else f"초과 {diff:,}원"
        
        kakao_text = f"""[DHC 최고위 3기 {selected_month} 월례회 결산 보고]

원우님, 안녕하십니까.
{selected_month} 월례회 [{event_title}] 지출 내역 및 예산 집행 결과를 공지해 드립니다.

■ 일시: {actual_meeting_date.strftime('%Y년 %m월 %d일')}
■ 참석: 총 {num_attendees}명 ({attendees})

----------------------------------------
[💰 예산 대비 집행 결과]
• 배정 예산: {assigned_budget:,} 원
• 실제 지출: {total_spent_monthly:,} 원
• 예산 차액: {diff_str}
----------------------------------------

[📋 세부 지출 내역]
"""
        for e in exp_details:
            kakao_text += f"• {e['item']}: {e['cost']:,}원\n"

        kakao_text += f"""
※ 투명한 회계 운영을 위해 영수증 합산표를 함께 첨부합니다.
※ 남은 예산은 기수 이월금 및 총회 기금으로 적립/운영됩니다.

- DHC 최고위과정 3기 총무단 배상 -"""

        st.text_area("카톡 복사용 공지 텍스트", kakao_text, height=300)

        st.markdown("##### 4. 결산 리포트 이미지 생성")
        if st.button("🖼️ 월례 결산 카드 이미지 생성", type="primary"):
            # 이미지 생성 로직 (Pillow)
            W, H = 700, 520
            img = Image.new("RGB", (W, H), color=(255, 255, 255))
            draw = ImageDraw.Draw(img)
            
            f_title = get_font(22)
            f_body = get_font(16)
            f_bold = get_font(18)
            
            # 헤더
            draw.rectangle([(0, 0), (W, 70)], fill=(24, 43, 73))
            draw.text((25, 22), f"DHC 3기 {selected_month} 결산: {event_title}", fill=(255, 255, 255), font=f_title)
            
            # 예산 박스
            draw.rectangle([(25, 90), (W - 25, 170)], fill=(245, 247, 250), outline=(220, 225, 230), width=1)
            draw.text((45, 105), f"배정 예산 : {assigned_budget:,} 원", fill=(0, 0, 0), font=f_bold)
            draw.text((45, 135), f"실제 지출 : {total_spent_monthly:,} 원", fill=(217, 48, 37), font=f_bold)
            draw.text((380, 120), f"결과 : {diff_str}", fill=(13, 110, 253), font=f_bold)
            
            # 세부 내역 표
            y = 195
            draw.text((30, y), "■ 세부 지출 증빙 목록", fill=(0, 0, 0), font=f_bold)
            y += 35
            for e in exp_details:
                draw.text((45, y), f"• {e['item']}", fill=(60, 60, 60), font=f_body)
                draw.text((450, y), f"{e['cost']:,} 원", fill=(60, 60, 60), font=f_body)
                y += 28
                
            draw.line([(25, y + 10), (W - 25, y + 10)], fill=(200, 200, 200), width=1)
            y += 25
            draw.text((30, y), f"참석 원우 ({num_attendees}명): {attendees}", fill=(120, 120, 120), font=f_body)
            y += 30
            draw.text((30, y), "DHC 최고위과정 3기 원우회 총무단", fill=(24, 43, 73), font=f_bold)
            
            st.image(img, caption="생성된 결산 카드 미리보기", use_container_width=True)
            
            buf = io.BytesIO()
            img.save(buf, format="PNG")
            st.download_button(
                label="📥 결산 카드 이미지 다운로드",
                data=buf.getvalue(),
                file_name=f"DHC_3기_{selected_month}_결산보고서.png",
                mime="image/png"
            )
