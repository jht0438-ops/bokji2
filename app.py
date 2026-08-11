
import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

st.set_page_config(
    page_title="경기복지재단 재무건전성·복지사업 자동분석",
    page_icon="📊",
    layout="wide",
)

# -----------------------------
# 기본 스타일
# -----------------------------
st.markdown("""
<style>
.block-container {padding-top: 1.6rem; padding-bottom: 3rem;}
.small-note {font-size:0.88rem; color:#666;}
.analysis-box {
    border: 1px solid #d9d9d9;
    border-radius: 12px;
    padding: 16px 18px;
    margin: 8px 0 16px 0;
    background: #fafafa;
}
.good-box {
    border: 1px solid #b8d7bf;
    border-radius: 12px;
    padding: 16px 18px;
    margin: 8px 0 16px 0;
    background: #f7fbf8;
}
.warn-box {
    border: 1px solid #e4cf9f;
    border-radius: 12px;
    padding: 16px 18px;
    margin: 8px 0 16px 0;
    background: #fffaf0;
}
</style>
""", unsafe_allow_html=True)

# -----------------------------
# 내부 저장 데이터
# 단위: 백만원 / 성과지표는 원자료 단위
# -----------------------------
financial = pd.DataFrame({
    "연도": [2023, 2024, 2025],
    "사업수익": [37614.035466, 25544.403291, 15391.026050],
    "출연금수익": [7928.540000, 8784.906509, 11669.030886],
    "수탁사업수익": [5683.517840, 3517.625541, 3414.533647],
    "사업비용": [45764.726900, 25847.430665, 14088.747391],
    "당기운영손익": [-8027.300971, -279.533423, 1484.580327],
    "현금및현금성자산": [11438.065705, 7924.374264, 6589.113110],
    "극저신용대출금": [132835.839610, 131765.104449, 126546.202077],
    "대손충당금": [73059.711785, 72470.807447, 69600.411142],
})

ceo_metrics = pd.DataFrame({
    "연도": [2022, 2023, 2024],
    "자체수입률": [70.82, 77.50, 80.72],
    "일반관리비충당률": [330.98, 436.65, 592.30],
    "사회복지종사자전문성지원": [35.87, 36.69, 37.07],
    "불법사금융피해지원예방률": [None, 25.25, 44.88],
    "누림통장운영성과": [None, None, 94.57],
    "경기복지거버넌스정책반영": [0.31, 0.40, 0.53],
    "핵심공약연구정책화기여도": [51.19, 55.29, 71.38],
    "도정실현정책화소통확산": [3, 11, 11],
})

special_2024 = {
    "통합손익": -279.533423,
    "일반사업손익": 273.437715,
    "극저신용등손익": -552.971138,
    "대손충당금환입": 588.904338,
}
special_2025 = {
    "통합손익": 1484.580327,
    "일반사업손익": -490.727583,
    "극저신용등손익": 1975.307910,
    "대손충당금환입": 2870.000000,  # 감사보고서 주석상 약 2,870백만원
}

# -----------------------------
# 유틸
# -----------------------------
def won_m(v):
    sign = "-" if v < 0 else ""
    v = abs(v)
    if v >= 1000:
        return f"{sign}{v/1000:,.1f}억 원"
    return f"{sign}{v:,.1f}백만 원"

def pct_change(cur, prev):
    if prev == 0 or pd.isna(prev):
        return None
    return (cur - prev) / abs(prev) * 100

def arrow(cur, prev):
    if cur > prev:
        return "↑"
    if cur < prev:
        return "↓"
    return "→"

def service_improvement_count(year):
    """해당 연도와 전년도의 공공서비스 성과지표를 비교"""
    if year not in ceo_metrics["연도"].values or year - 1 not in ceo_metrics["연도"].values:
        return 0, 0
    cur = ceo_metrics[ceo_metrics["연도"] == year].iloc[0]
    prev = ceo_metrics[ceo_metrics["연도"] == year - 1].iloc[0]
    cols = [
        "사회복지종사자전문성지원",
        "불법사금융피해지원예방률",
        "경기복지거버넌스정책반영",
        "핵심공약연구정책화기여도",
        "도정실현정책화소통확산",
    ]
    improved = 0
    comparable = 0
    for c in cols:
        if pd.notna(cur[c]) and pd.notna(prev[c]):
            comparable += 1
            if cur[c] > prev[c]:
                improved += 1
    return improved, comparable

def soundness_improved(year):
    if year not in ceo_metrics["연도"].values or year - 1 not in ceo_metrics["연도"].values:
        return False, []
    cur = ceo_metrics[ceo_metrics["연도"] == year].iloc[0]
    prev = ceo_metrics[ceo_metrics["연도"] == year - 1].iloc[0]
    details = []
    for c in ["자체수입률", "일반관리비충당률"]:
        details.append(cur[c] >= prev[c])
    return all(details), details

def deficit_diagnosis(year):
    row = financial[financial["연도"] == year].iloc[0]
    profit = row["당기운영손익"]

    if profit >= 0:
        if year == 2025:
            return (
                "흑자이지만 원인 확인 필요",
                "2025년 통합 당기운영이익은 흑자이지만, 일반사업은 손실을 기록했고 "
                "극저신용대출·재도전론 사업의 손익과 대손충당금 환입이 통합손익에 큰 영향을 미쳤습니다. "
                "따라서 흑자 자체만으로 재무성과 개선을 단정하지 않습니다."
            )
        return ("흑자", "당기운영이익이 발생했습니다. 다만 공공기관은 손익과 공공서비스 성과를 함께 검토해야 합니다.")

    improved, comparable = service_improvement_count(year)
    fin_ok, _ = soundness_improved(year)

    if comparable >= 2 and improved >= max(2, comparable // 2) and fin_ok:
        return (
            "공공가치 확대 동반 적자 가능성",
            f"{year}년은 당기운영손실이 발생했지만 비교 가능한 공공서비스 성과지표 {comparable}개 중 "
            f"{improved}개가 개선되었고, 자체수입률과 일반관리비 충당률도 전년 대비 개선되었습니다. "
            "따라서 손실을 곧바로 비효율로 판단하기보다 공공서비스 제공과 특수사업 수행에 따른 재정 부담인지 함께 검토할 필요가 있습니다."
        )
    elif comparable >= 2 and improved >= max(2, comparable // 2):
        return (
            "공공가치 확대 동반·건전성 점검 필요",
            "공공서비스 성과 개선이 일부 확인되지만 재무건전성 지표까지 동시에 개선되지는 않았습니다. "
            "공공가치 확대 과정의 재정 부담인지, 구조적 비용 증가인지 추가 확인이 필요합니다."
        )
    else:
        return (
            "적자 원인 점검 필요",
            "당기운영손실과 함께 공공서비스 성과의 뚜렷한 개선이 충분히 확인되지 않습니다. "
            "사업비 증가 원인과 재원구조를 추가로 점검할 필요가 있습니다."
        )

# -----------------------------
# 헤더
# -----------------------------
st.title("경기복지재단 재무건전성·복지사업 자동분석")
st.caption("공공기관의 손익을 단순한 흑자·적자가 아니라 재무건전성과 공공서비스 성과를 함께 보며 해석하는 의사결정 지원도구")

with st.expander("프로젝트 소개", expanded=False):
    st.markdown("""
공공기관의 재무는 비용을 단순히 줄이는 것이 아니라, 공공서비스를 지속적으로 제공할 수 있도록
**재무건전성과 공공가치를 함께 관리하는 것**이 중요합니다.

본 프로젝트는 경기복지재단의 감사보고서와 기관장 성과계약서 등 공개자료를 기반으로,
**재정성과·재무건전성·복지사업 성과를 교차 분석하여 '이 적자가 공공가치 확대 과정에서 발생한 것인지'를 검토**합니다.

외부 API를 사용하지 않고 프로그램 내부에 저장된 데이터를 기반으로 분석합니다.
""")

# -----------------------------
# 핵심 요약
# -----------------------------
latest = financial.iloc[-1]
prev = financial.iloc[-2]
c1, c2, c3, c4 = st.columns(4)
c1.metric("2025 사업수익", won_m(latest["사업수익"]),
          f"{pct_change(latest['사업수익'], prev['사업수익']):.1f}%")
c2.metric("2025 사업비용", won_m(latest["사업비용"]),
          f"{pct_change(latest['사업비용'], prev['사업비용']):.1f}%")
c3.metric("2025 당기운영손익", won_m(latest["당기운영손익"]),
          f"{latest['당기운영손익'] - prev['당기운영손익']:,.1f}백만원")
c4.metric("2024 자체수입률", "80.72%", "+3.22%p")

st.divider()

tabs = st.tabs([
    "① 착한 적자 진단",
    "② 재무건전성",
    "③ 복지성과",
    "④ 특수사업 손익분해",
])

# -----------------------------
# 탭 1: 착한 적자
# -----------------------------
with tabs[0]:
    st.subheader("공공기관의 적자는 모두 나쁜 적자인가?")
    st.write(
        "당기운영손익만 보지 않고 **공공서비스 성과와 재무건전성 지표를 함께 비교**합니다. "
        "이 도구는 '착한 적자'를 확정하는 것이 아니라, 공공가치 확대가 동반되었는지 검토할 수 있도록 신호를 제공합니다."
    )

    year = st.selectbox("분석 연도", [2023, 2024, 2025], index=0)
    row = financial[financial["연도"] == year].iloc[0]
    label, explanation = deficit_diagnosis(year)

    a, b, c = st.columns(3)
    a.metric("당기운영손익", won_m(row["당기운영손익"]))
    if year in ceo_metrics["연도"].values:
        m = ceo_metrics[ceo_metrics["연도"] == year].iloc[0]
        b.metric("자체수입률", f"{m['자체수입률']:.2f}%")
        c.metric("일반관리비 충당률", f"{m['일반관리비충당률']:.2f}%")
    else:
        b.metric("자체수입률", "자료 미공개")
        c.metric("일반관리비 충당률", "자료 미공개")

    h1, h2, h3 = st.columns(3)
    with h2:
        with st.popover("ℹ️ 자체수입률 도움말", use_container_width=True):
            st.write(
                "자체수입률은 기관이 전체 수입 가운데 자체적으로 확보한 수입의 수준을 확인하기 위한 "
                "재무건전성 지표입니다. 이 프로그램은 경기복지재단 기관장 성과계약서에 공시된 지표값의 "
                "연도별 흐름을 확인합니다."
            )
    with h3:
        with st.popover("ℹ️ 일반관리비 충당률 도움말", use_container_width=True):
            st.write(
                "일반관리비 충당률은 자체적으로 확보한 수입 등을 통해 기관 운영에 필요한 일반관리비를 "
                "어느 정도 충당할 수 있는지를 확인하는 지표입니다. 수치 자체보다 연도별 개선·악화 흐름을 "
                "재무건전성 판단의 참고정보로 봅니다."
            )

    box_class = "good-box" if "공공가치" in label else "warn-box"
    st.markdown(
        f'<div class="{box_class}"><b>자동 진단: {label}</b><br><br>{explanation}</div>',
        unsafe_allow_html=True
    )

    if year in [2023, 2024]:
        details = []
        cur = ceo_metrics[ceo_metrics["연도"] == year].iloc[0]
        prev_y = ceo_metrics[ceo_metrics["연도"] == year - 1].iloc[0]
        comparison_cols = [
            ("사회복지종사자전문성지원", "사회복지종사자 전문성 지원 성과"),
            ("불법사금융피해지원예방률", "불법사금융 피해지원 예방률"),
            ("경기복지거버넌스정책반영", "경기복지거버넌스 정책반영 성과"),
            ("핵심공약연구정책화기여도", "핵심·공약 관련 연구 정책화 기여도"),
            ("도정실현정책화소통확산", "도정 실현 정책화·소통 확산"),
        ]
        for key, label_name in comparison_cols:
            if pd.notna(cur[key]) and pd.notna(prev_y[key]):
                status = "개선" if cur[key] > prev_y[key] else "동일" if cur[key] == prev_y[key] else "하락"
                details.append((label_name, float(prev_y[key]), float(cur[key]), status))

        improved = sum(1 for _, _, _, s in details if s == "개선")
        comparable = len(details)
        st.write(f"**공공서비스 성과 비교:** 비교 가능한 {comparable}개 지표 중 {improved}개 개선")

        with st.expander("어떤 성과지표가 변했는지 자세히 보기", expanded=True):
            for label_name, prev_v, cur_v, status in details:
                icon = "✓" if status == "개선" else "－" if status == "동일" else "▼"
                st.markdown(
                    f"{icon} **{label_name}**: {prev_v:,.2f} → {cur_v:,.2f} (**{status}**)"
                )

        if year == 2024:
            st.info(
                "2024년 통합 손실 약 2.8억 원은 일반사업 전체가 적자였다는 뜻은 아닙니다. "
                "일반사업은 약 2.7억 원의 운영이익을 기록한 반면, 극저신용대출 관련 사업에서 약 5.5억 원 손실이 발생해 "
                "통합 손익이 적자로 나타났습니다."
            )
    else:
        st.info(
            "2025년 실제 사업성과 실적은 현재 입력 데이터에 포함하지 않았으므로 "
            "공공서비스 성과 개선 여부를 판정하지 않고 재무성과 중심으로 해석합니다."
        )

    st.divider()
    st.subheader("종합 결론")

    if year == 2023:
        st.markdown(
            """
<div class="analysis-box">
<b>2023년 종합 결론</b><br><br>
2023년에는 약 80.3억 원의 당기운영손실이 발생해 손익 측면의 재정 부담이 크게 나타났습니다. 반면 2022년과 비교 가능한 공공서비스 성과지표는 모두 개선됐고, 자체수입률도 70.82%에서 77.50%로, 일반관리비 충당률도 330.98%에서 436.65%로 상승했습니다.<br><br>
따라서 2023년 적자를 곧바로 재단의 운영 비효율로 판단하기보다는, 공공서비스 성과 개선과 재무건전성 지표의 상승이 동시에 나타났다는 점을 고려해 손실이 어떤 사업에서 발생했는지 추가로 분해해 볼 필요가 있습니다. 즉, <b>손실 규모는 컸지만 공공가치와 재무건전성 지표가 함께 악화된 적자는 아니었다</b>는 것이 이 분석의 핵심입니다.
</div>
""",
            unsafe_allow_html=True
        )

    elif year == 2024:
        st.markdown(
            """
<div class="good-box">
<b>2024년 종합 결론</b><br><br>
2024년에는 약 2.8억 원의 당기운영손실이 발생했지만, 일반사업은 약 2.7억 원의 운영이익을 기록했고 통합 적자의 주요 원인은 극저신용대출 관련 사업의 약 5.5억 원 손실이었습니다. 동시에 비교 가능한 공공서비스 성과지표 5개 중 4개가 개선됐으며, 자체수입률은 77.50%에서 80.72%로, 일반관리비 충당률은 436.65%에서 592.30%로 상승했습니다.<br><br>
따라서 2024년 적자는 재단 전체의 일반적인 운영 비효율로 보기보다는 <b>정책사업 수행 과정에서 발생한 재정 부담이 통합 손익에 반영된 결과일 가능성이 크다</b>고 해석할 수 있습니다. 다만 이 프로그램은 이를 확정적으로 '착한 적자'라고 판정하지 않고, 사업별 손익과 공공서비스 성과를 함께 검토해야 한다는 신호를 제공합니다.
</div>
""",
            unsafe_allow_html=True
        )

    else:
        st.markdown(
            """
<div class="warn-box">
<b>2025년 종합 결론</b><br><br>
2025년에는 약 14.8억 원의 당기운영이익이 발생했지만, 일반사업은 약 4.9억 원의 손실을 기록했고 극저신용대출·재도전론 사업의 약 19.8억 원 이익이 통합 흑자를 만들었습니다. 특히 감사보고서 주석상 약 28.7억 원의 대손충당금 환입이 해당 사업 손익에 영향을 준 만큼, 통합 흑자만으로 재단 전체의 운영성과가 개선됐다고 보기 어렵습니다.<br><br>
또한 현재 프로그램에 2025년 복지사업 성과실적과 재무건전성 성과지표가 입력되어 있지 않아 공공가치 측면까지 완전하게 교차검증할 수 없습니다. 따라서 2025년은 <b>'좋은 흑자'로 단정하기보다 특수사업의 회계효과와 일반사업 손실을 분리해 해석해야 하는 해</b>로 보는 것이 적절합니다.
</div>
""",
            unsafe_allow_html=True
        )

# -----------------------------
# 탭 2: 재무건전성
# -----------------------------
with tabs[1]:
    st.subheader("재무건전성 핵심지표")
    col1, col2 = st.columns(2)

    with col1:
        fig = px.line(
            ceo_metrics, x="연도", y="자체수입률", markers=True,
            title="자체수입률 추이"
        )
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        fig = px.line(
            ceo_metrics, x="연도", y="일반관리비충당률", markers=True,
            title="일반관리비 충당률 추이"
        )
        st.plotly_chart(fig, use_container_width=True)

    st.success(
        "2022~2024년 자체수입률과 일반관리비 충당률이 모두 상승했습니다. "
        "이는 기관장 성과계약서에서 관리하는 재무건전성 지표의 개선 흐름을 보여줍니다."
    )

    st.divider()
    st.subheader("① 현금성자산 추이")

    cash_df = financial[["연도", "현금및현금성자산"]].copy()
    fig_cash = px.line(
        cash_df,
        x="연도",
        y="현금및현금성자산",
        markers=True,
        text="현금및현금성자산",
        title="현금및현금성자산 연도별 추이",
        labels={"현금및현금성자산": "백만원"}
    )
    fig_cash.update_traces(texttemplate="%{text:,.1f}", textposition="top center")
    fig_cash.update_xaxes(dtick=1)
    st.plotly_chart(fig_cash, use_container_width=True)

    cash_23 = cash_df.loc[cash_df["연도"] == 2023, "현금및현금성자산"].iloc[0]
    cash_24 = cash_df.loc[cash_df["연도"] == 2024, "현금및현금성자산"].iloc[0]
    cash_25 = cash_df.loc[cash_df["연도"] == 2025, "현금및현금성자산"].iloc[0]

    st.markdown(
        '<div class="analysis-box"><b>자동 해석</b><br>'
        f'현금및현금성자산은 2023년 {won_m(cash_23)}에서 2024년 {won_m(cash_24)}, '
        f'2025년 {won_m(cash_25)}로 감소했습니다. 이는 재단이 즉시 활용할 수 있는 현금성 자산의 규모가 '
        '줄어든 흐름을 보여줍니다. 다만 현금 감소만으로 유동성 악화를 단정하지 않고, 주요 복지사업의 '
        '집행 및 자금 이동과 함께 검토할 필요가 있습니다.'
        '</div>', unsafe_allow_html=True
    )

    st.divider()
    st.subheader("② 극저신용대출 건전성 분석")

    credit_df = financial[["연도", "극저신용대출금", "대손충당금"]].copy()
    credit_df["대손충당금설정률"] = (
        credit_df["대손충당금"] / credit_df["극저신용대출금"] * 100
    )

    fig_credit = go.Figure()
    fig_credit.add_trace(go.Bar(
        x=credit_df["연도"],
        y=credit_df["극저신용대출금"],
        name="극저신용대출금"
    ))
    fig_credit.add_trace(go.Bar(
        x=credit_df["연도"],
        y=credit_df["대손충당금"],
        name="대손충당금"
    ))
    fig_credit.add_trace(go.Scatter(
        x=credit_df["연도"],
        y=credit_df["대손충당금설정률"],
        name="대손충당금 설정률",
        mode="lines+markers+text",
        text=[f"{v:.1f}%" for v in credit_df["대손충당금설정률"]],
        textposition="top center",
        yaxis="y2"
    ))
    fig_credit.update_layout(
        title="극저신용대출금·대손충당금 및 설정률 추이",
        barmode="group",
        xaxis=dict(title="연도", dtick=1),
        yaxis=dict(title="금액 (백만원)"),
        yaxis2=dict(
            title="대손충당금 설정률 (%)",
            overlaying="y",
            side="right",
            rangemode="tozero"
        ),
        legend=dict(orientation="h")
    )
    st.plotly_chart(fig_credit, use_container_width=True)

    latest_credit = credit_df.iloc[-1]
    prev_credit = credit_df.iloc[-2]
    rate_change = latest_credit["대손충당금설정률"] - prev_credit["대손충당금설정률"]
    rate_direction = "상승" if rate_change > 0 else "하락" if rate_change < 0 else "변동 없음"

    st.markdown(
        '<div class="analysis-box"><b>자동 해석</b><br>'
        f'2025년 극저신용대출금은 {won_m(latest_credit["극저신용대출금"])}이며, '
        f'대손충당금은 {won_m(latest_credit["대손충당금"])}입니다. '
        f'대손충당금 설정률은 약 {latest_credit["대손충당금설정률"]:.1f}%로 '
        f'2024년 대비 {abs(rate_change):.2f}%p {rate_direction}했습니다. '
        '대손충당금 설정률은 대출채권 중 회수위험을 회계적으로 어느 정도 반영하고 있는지를 보여주는 참고지표입니다. '
        '다만 극저신용자를 대상으로 하는 정책금융의 특성상 설정률이 높다는 사실만으로 사업성과가 나쁘다고 판단하지 않습니다.'
        '</div>', unsafe_allow_html=True
    )

# -----------------------------
# 탭 3: 복지성과
# -----------------------------
with tabs[2]:
    st.subheader("주요 복지사업·정책 성과 추이")

    st.write(
        "성과지표마다 단위와 산식이 다르기 때문에 한 그래프에 겹쳐 비교하지 않고, "
        "**각 사업·정책의 연도별 흐름을 별도 그래프로 확인**합니다."
    )

    performance_items = [
        ("사회복지종사자전문성지원", "사회복지종사자 전문성 지원 성과"),
        ("불법사금융피해지원예방률", "불법사금융 피해지원 예방률"),
        ("누림통장운영성과", "누림통장 운영 성과"),
        ("경기복지거버넌스정책반영", "경기복지거버넌스 정책반영 성과"),
        ("핵심공약연구정책화기여도", "핵심·공약 관련 연구 정책화 기여도"),
        ("도정실현정책화소통확산", "도정 실현 정책화·소통 확산"),
    ]

    for idx, (key, label_name) in enumerate(performance_items):
        st.markdown(f"### {label_name}")
        temp = ceo_metrics[["연도", key]].dropna().rename(columns={key: "실적"})

        fig = px.line(
            temp,
            x="연도",
            y="실적",
            markers=True,
            text="실적",
            title=label_name
        )
        fig.update_traces(texttemplate="%{text:,.2f}", textposition="top center")
        fig.update_xaxes(dtick=1)
        st.plotly_chart(fig, use_container_width=True)

        if len(temp) >= 2:
            first = temp.iloc[0]
            last = temp.iloc[-1]
            direction = (
                "상승" if last["실적"] > first["실적"]
                else "하락" if last["실적"] < first["실적"]
                else "동일한 수준을 유지"
            )
            st.markdown(
                '<div class="analysis-box"><b>자동 해석</b><br>'
                f'{int(first["연도"])}년 {first["실적"]:,.2f}에서 '
                f'{int(last["연도"])}년 {last["실적"]:,.2f}로 {direction}했습니다. '
                '다른 성과지표와 단순 합산하지 않고 해당 사업 자체의 연도별 추이를 중심으로 해석합니다.'
                '</div>', unsafe_allow_html=True
            )
        else:
            only = temp.iloc[0]
            st.markdown(
                '<div class="analysis-box"><b>자동 해석</b><br>'
                f'{int(only["연도"])}년 실적은 {only["실적"]:,.2f}입니다. '
                '현재 공개된 비교연도 자료가 충분하지 않아 전년 대비 추세는 판단하지 않습니다.'
                '</div>', unsafe_allow_html=True
            )

        if idx < len(performance_items) - 1:
            st.divider()

# -----------------------------
# 탭 4: 특수사업 손익분해
# -----------------------------
with tabs[3]:
    st.subheader("통합 손익을 만든 원인 분해")
    y = st.radio("연도 선택", [2025, 2024], horizontal=True)

    data = special_2025 if y == 2025 else special_2024
    chart_df = pd.DataFrame({
        "구분": ["일반사업 손익", "극저신용·재도전론 등 손익", "통합 당기운영손익"],
        "금액": [data["일반사업손익"], data["극저신용등손익"], data["통합손익"]]
    })
    fig = px.bar(chart_df, x="구분", y="금액", text_auto=".1f",
                 labels={"금액": "백만원"})
    st.plotly_chart(fig, use_container_width=True)

    if y == 2024:
        st.markdown(
            '<div class="good-box"><b>2024년 핵심 해석</b><br><br>'
            '통합 당기운영손실은 약 2.8억 원이지만, 일반사업은 약 2.7억 원의 이익을 기록했습니다. '
            '극저신용대출 관련 사업의 약 5.5억 원 손실이 통합 적자의 주요 원인입니다. '
            '즉, 재단 전체의 일반적인 운영 비효율로 단순 해석하기 어렵습니다.'
            '</div>', unsafe_allow_html=True
        )
    else:
        st.markdown(
            '<div class="warn-box"><b>2025년 핵심 해석</b><br><br>'
            '통합 당기운영이익은 약 14.8억 원이지만 일반사업은 약 4.9억 원 손실입니다. '
            '극저신용대출·재도전론 사업의 약 19.8억 원 이익이 통합 흑자를 만들었고, '
            '감사보고서 주석상 약 28.7억 원의 대손충당금 환입이 해당 사업 손익에 영향을 주었습니다. '
            '따라서 흑자라고 해서 모든 사업의 운영성과가 개선됐다고 단정할 수 없습니다.'
            '</div>', unsafe_allow_html=True
        )

st.divider()
st.caption(
    "데이터 출처: 경기복지재단 2024·2025년 감사보고서 및 2025년 기관장 성과계약서. "
    "본 도구는 공개자료 기반 의사결정 지원용 분석이며, '착한 적자' 여부를 확정적으로 판정하지 않습니다."
)
