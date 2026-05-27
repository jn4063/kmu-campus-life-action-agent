"""Checklist generation from grounded policy chunks."""

from __future__ import annotations


def generate_checklist(issue_type: str, policy_chunks: list[dict]) -> dict:
    """Generate action items and required documents from official chunks."""
    documents: list[str] = []
    tasks: list[str] = []
    paths: list[str] = []
    submit_to: list[str] = []

    for chunk in policy_chunks:
        for document in chunk.get("required_documents", []) or []:
            if document not in documents:
                documents.append(document)
        path = chunk.get("application_path")
        if path and path not in paths:
            paths.append(path)
        target = chunk.get("submit_to")
        if target and target not in submit_to:
            submit_to.append(target)

    if issue_type == "attendance":
        tasks.extend(["결석 사유와 날짜를 확인합니다.", "출석인정신청서와 증빙서류를 준비합니다.", "기한 내 담당 교강사에게 제출합니다."])
    elif issue_type == "leave_return":
        tasks.extend(["휴학/복학 유형과 신청 기간을 확인합니다.", "ON국민 포털 신청 경로를 확인합니다.", "필요 서류가 있는 경우 제출 전 원본/사본 요건을 확인합니다."])
    elif issue_type == "course_registration":
        tasks.extend(["수강신청시스템 나의 시간표 또는 ON국민 개인수업시간표를 확인합니다.", "폐강 공지가 있는 경우 본인 수강신청 내역을 다시 확인합니다."])
    elif issue_type == "certificate":
        tasks.extend(["필요한 증명서 종류를 고릅니다.", "인터넷 증명 발급신청 페이지에서 발급 가능 여부를 확인합니다.", "수수료 및 원본확인 방법을 확인합니다."])
    elif issue_type == "graduation":
        tasks.extend(["요람/규정집에서 소속 학과 졸업요건을 확인합니다.", "총 이수학점, 전공 이수학점, 필수과목, 교양영역을 나누어 점검합니다.", "최종 졸업 판정은 소속 학과사무실 또는 교무팀에 확인합니다."])
    elif issue_type == "military":
        tasks.extend([
            "예비군·훈련 일자와 훈련 확인서(증빙서류)를 준비합니다.",
            "출석인정신청서를 작성하여 사유 발생 7일 이내에 제출합니다.",
            "담당 교강사에게 훈련 일정을 미리 알립니다.",
        ])
    elif issue_type == "scholarship":
        tasks.extend([
            "교내 장학금과 국가장학금(한국장학재단) 신청 기간을 각각 확인합니다.",
            "자격 요건(이수학점, 직전 학기 성적 기준 등)을 확인합니다.",
            "신청 서류를 준비하고 ON국민 포털 또는 한국장학재단 홈페이지에서 신청합니다.",
        ])
    elif issue_type == "tuition":
        tasks.extend([
            "ON국민 포털에서 등록 기간과 납부 금액을 확인합니다.",
            "분할납부 가능 여부와 신청 방법을 확인합니다.",
            "납부 후 영수증을 보관합니다.",
        ])
    elif issue_type == "student_support":
        tasks.extend([
            "필요한 서비스 항목(학생증, 상담, 기숙사 등)을 정확히 파악합니다.",
            "담당 부서 또는 ON국민 포털에서 신청 경로를 확인합니다.",
            "이용 요건·신청 기간이 있는 경우 사전에 확인합니다.",
        ])
    elif issue_type == "schedule":
        tasks.extend([
            "ON국민 포털 공지사항에서 최신 학사일정을 확인합니다.",
            "신청 기간과 마감일을 캘린더에 기록합니다.",
            "기간 관련 추가 문의는 학사지원팀에 확인합니다.",
        ])
    elif issue_type == "contact":
        tasks.extend(["문의 주제에 맞는 담당 부서를 고릅니다.", "개인정보를 제외한 질문 요약을 준비합니다.", "공식 포털 또는 담당 부서 안내에 따라 후속 확인을 진행합니다."])
    else:
        tasks.append("공식 근거와 담당 부서를 확인합니다.")

    return {
        "tasks": tasks,
        "required_documents": documents,
        "application_paths": paths,
        "submit_to": submit_to,
    }
