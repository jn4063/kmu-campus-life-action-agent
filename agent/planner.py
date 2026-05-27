"""Plan tool calls and next actions for a classified query."""

from __future__ import annotations


NEXT_ACTIONS = {
    "attendance": [
        {
            "action_id": "draft_attendance_recognition_form",
            "label": "출석인정신청서 초안 작성",
            "description": "결석일, 수업명, 증빙서류 등 필요한 항목을 받아 신청서 초안을 작성합니다.",
        }
    ],
    "leave_return": [
        {
            "action_id": "draft_leave_checklist",
            "label": "휴학/복학 준비 체크리스트 생성",
            "description": "신청 경로, 기간, 서류 확인 항목을 정리합니다.",
        }
    ],
    "course_registration": [
        {
            "action_id": "course_registration_checklist",
            "label": "수강신청/폐강 확인 체크리스트 생성",
            "description": "나의 시간표, 개인수업시간표, 폐강 후 내역 확인 항목을 정리합니다.",
        }
    ],
    "certificate": [
        {
            "action_id": "certificate_issue_guide",
            "label": "증명서 발급 경로 확인",
            "description": "발급 가능한 증명서와 문의처를 확인합니다.",
        }
    ],
    "graduation": [
        {
            "action_id": "graduation_audit",
            "label": "졸업요건 간이 진단",
            "description": "비식별 이수학점 요약을 바탕으로 부족 학점을 계산합니다.",
        },
        {
            "action_id": "recommend_course_plan",
            "label": "수강계획 방향 추천",
            "description": "부족 학점과 관심 분야를 바탕으로 다음 학기 수강계획 방향을 정리합니다.",
        },
    ],
    "contact": [
        {
            "action_id": "draft_contact_message",
            "label": "문의문 초안 작성",
            "description": "담당 부서나 교강사에게 보낼 개인정보 없는 문의문 초안을 작성합니다.",
        }
    ],
    # --- 신규 유형 ---
    "military": [
        {
            "action_id": "draft_attendance_recognition_form",
            "label": "출석인정신청서 초안 작성 (훈련용)",
            "description": "예비군·훈련 일자, 수업명, 훈련 확인서 등 필요 항목을 받아 신청서 초안을 작성합니다.",
        }
    ],
    "scholarship": [
        {
            "action_id": "scholarship_checklist",
            "label": "장학금 신청 체크리스트 생성",
            "description": "교내외 장학금 유형별 신청 경로, 자격 요건, 제출 서류를 정리합니다.",
        },
        {
            "action_id": "draft_contact_message",
            "label": "장학 담당 부서 문의문 초안 작성",
            "description": "장학팀 또는 한국장학재단에 보낼 문의문 초안을 작성합니다.",
        },
    ],
    "tuition": [
        {
            "action_id": "tuition_checklist",
            "label": "등록금 납부/환불 체크리스트 생성",
            "description": "등록 기간, 납부 방법, 환불 규정 확인 항목을 정리합니다.",
        }
    ],
    "student_support": [
        {
            "action_id": "draft_contact_message",
            "label": "학생지원팀 문의문 초안 작성",
            "description": "학생증, 상담, 기숙사 등 복지 관련 부서에 보낼 문의문 초안을 작성합니다.",
        }
    ],
    "schedule": [
        {
            "action_id": "draft_contact_message",
            "label": "학사지원팀 일정 확인 문의문 작성",
            "description": "신청 기간·마감일 등 학사일정 관련 문의문 초안을 작성합니다.",
        }
    ],
}


def suggest_actions(issue_type: str, chunks: list[dict]) -> list[dict]:
    """Suggest next actions suitable for the issue type and retrieved chunks."""
    actions = list(NEXT_ACTIONS.get(issue_type, []))
    chunk_actions = []
    for chunk in chunks:
        for action_id in chunk.get("actions", []) or []:
            chunk_actions.append(action_id)
    if "draft_attendance_recognition_form" in chunk_actions and issue_type != "attendance":
        actions.insert(0, NEXT_ACTIONS["attendance"][0])
    if "draft_contact_message" in chunk_actions:
        contact_action = NEXT_ACTIONS["contact"][0]
        if contact_action not in actions:
            actions.append(contact_action)
    return actions
