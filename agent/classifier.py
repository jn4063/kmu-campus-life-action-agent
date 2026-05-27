"""Rule-based issue classifier for the MVP agent."""

from __future__ import annotations


# 키워드 설계 원칙
# - schedule: 기존 "언제/기간/일정"은 모든 질문에 등장하므로 제거. 학사일정 전용 표현만 유지.
# - military: attendance에서 "예비군" 중복을 제거하고 military로 단일화.
# - scholarship / tuition: 신규 유형 추가.
# - 각 유형 키워드는 해당 유형을 강하게 시사하는 표현만 포함.
ISSUE_KEYWORDS: dict[str, list[str]] = {
    "attendance": [
        "출석", "출석인정", "결석", "공결", "출석체크", "출석확인",
        "지각", "조퇴", "출석부", "결석계",
    ],
    "leave_return": [
        "휴학", "복학", "질병휴학", "가사휴학", "군휴학",
        "휴학신청", "복학신청", "휴학기간", "휴학취소",
    ],
    "course_registration": [
        "수강신청", "폐강", "시간표", "장바구니", "수강변경",
        "수강취소", "수강정정", "교과목", "강의실",
    ],
    "certificate": [
        "증명서", "졸업예정증명서", "성적증명서", "재학증명서",
        "발급", "인터넷증명", "제증명",
    ],
    "graduation": [
        "졸업요건", "졸업", "이수학점", "요람", "전공필수",
        "전공선택", "졸업심사", "졸업사정", "이수구분",
    ],
    "schedule": [
        "학사일정", "신청기간", "마감일", "개강", "종강",
        "수강신청 기간", "학사 일정",
    ],
    "contact": [
        "문의", "어디에", "어디로", "담당 부서", "담당부서",
        "전화", "연락", "이메일", "학과사무실",
    ],
    "military": [
        "예비군", "병무", "군입대", "훈련", "동미참", "병역",
        "예비군훈련", "현역입영", "사회복무",
    ],
    "scholarship": [
        "장학금", "장학", "국가장학", "성적장학", "근로장학",
        "장학생", "장학 신청", "한국장학재단",
    ],
    "tuition": [
        "등록금", "수업료", "납부", "환불", "분할납부",
        "등록 기간", "등록금 고지", "등록금 납입",
    ],
    "student_support": [
        "학생증", "보험", "상담", "IT서비스", "기숙사",
        "도서관", "복지", "학생지원", "심리상담",
    ],
}


def classify_issue(query: str) -> dict:
    """Classify a user query into a campus-life issue type.

    개선 사항
    ---------
    - schedule 키워드를 학사일정 전용 표현으로 정밀화 (기존 "언제/기간/일정" 제거)
    - military/attendance 중복("예비군") 해소: military로 단일화
    - scholarship(장학금), tuition(등록금) 유형 추가
    - 동점 시 키워드 목록이 더 많은(더 구체적인) 유형을 우선
    """
    normalized = (query or "").lower()
    scores: dict[str, int] = {}
    for issue, keywords in ISSUE_KEYWORDS.items():
        score = sum(1 for kw in keywords if kw.lower() in normalized)
        if score:
            scores[issue] = score

    if not scores:
        return {"issue_type": "other", "confidence": 0.0, "scores": {}}

    # 동점 시 키워드 목록이 더 많은(더 구체적인) 유형을 우선
    ranked = sorted(
        scores.items(),
        key=lambda item: (-item[1], -len(ISSUE_KEYWORDS[item[0]]), item[0]),
    )
    issue_type, score = ranked[0]
    return {
        "issue_type": issue_type,
        "confidence": min(1.0, 0.35 + score * 0.2),
        "scores": scores,
    }
