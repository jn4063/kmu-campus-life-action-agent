"""Grounded answer assembly for the campus-life action agent."""

from __future__ import annotations

from agent.citation import build_citations, cite
from tools.checklist import generate_checklist
from tools.contact_router import route_contact
from tools.deadline import calculate_deadline, extract_event_date


def _first_chunk(chunks: list[dict], predicate) -> dict | None:
    for chunk in chunks:
        if predicate(chunk):
            return chunk
    return chunks[0] if chunks else None


def build_final_answer(query: str, issue_type: str, chunks: list[dict], next_actions: list[dict]) -> dict:
    """Build the final grounded answer with citations, tool results, and source metadata."""
    labels, citations = build_citations(chunks)
    checklist = generate_checklist(issue_type, chunks)
    contacts = route_contact(issue_type, chunks)
    deadline = None

    deadline_chunk = _first_chunk(chunks, lambda c: bool(c.get("deadline_rule")))
    event_date = extract_event_date(query)
    if deadline_chunk and event_date:
        days = int(deadline_chunk["deadline_rule"].get("days", 0))
        if days:
            deadline = calculate_deadline(event_date, days)

    summary = _build_summary(query, issue_type, chunks, labels, deadline)
    lines = [
        "[답변 요약]",
        summary,
        "",
        "[해야 할 일]",
    ]
    lines.extend([f"{idx}. {task}" for idx, task in enumerate(checklist["tasks"], 1)])

    lines.extend(["", "[필요 서류]"])
    if checklist["required_documents"]:
        lines.extend([f"- {document}" for document in checklist["required_documents"]])
    else:
        lines.append("- 공식 근거에서 별도 제출서류가 확인되지 않았습니다. 담당 부서 확인이 필요합니다.")

    lines.extend(["", "[신청 경로]"])
    if checklist["application_paths"]:
        lines.extend([f"- {path}" for path in checklist["application_paths"]])
    else:
        lines.append("- 공식 근거에 명시된 신청 경로가 부족합니다. 관련 공식 페이지 또는 담당 부서를 확인하세요.")

    lines.extend(["", "[기한]"])
    schedule_chunks = [chunk for chunk in chunks if chunk.get("schedule")]
    if deadline:
        lines.append(f"- {deadline['description']}")
    if schedule_chunks:
        for chunk in schedule_chunks:
            marker = cite(chunk, labels)
            schedule = chunk["schedule"]
            lines.append(f"- {schedule['label']}: {schedule['start_date']} ~ {schedule['end_date']} {marker}")
    if not deadline and not schedule_chunks:
        lines.append("- 날짜 계산 또는 신청기간 근거가 부족합니다. 최신 학사일정/공지 확인이 필요합니다.")

    lines.extend(["", "[문의처 추천]"])
    for contact in contacts:
        phone = f" ({contact['phone']})" if contact.get("phone") else ""
        lines.append(f"- {contact.get('label', '문의')}: {contact.get('name')}{phone}")

    lines.extend(["", "[다음 행동]"])
    if next_actions:
        for action in next_actions:
            lines.append(f"- {action['label']}: {action['description']}")
    else:
        lines.append("- 공식 근거를 확인한 뒤 필요한 절차를 직접 진행하세요.")

    lines.extend(["", "[근거]"])
    for source in citations:
        excerpt = (source.get("text") or "").strip()
        if len(excerpt) > 140:
            excerpt = excerpt[:137] + "..."
        lines.append(f"- [{source['id']}] {source['title']} / {source['url']} / {excerpt}")

    lines.extend(
        [
            "",
            "[주의]",
            "최종 처리는 국민대학교 공식 포털, 담당 부서, 학과사무실 또는 담당 교강사 확인이 필요합니다. 실제 개인정보나 로그인 정보는 입력하지 마세요.",
        ]
    )
    return {
        "answer": "\n".join(lines),
        "citations": citations,
        "checklist": checklist,
        "contacts": contacts,
        "deadline": deadline,
    }


def _build_summary(query: str, issue_type: str, chunks: list[dict], labels: dict[str, str], deadline: dict | None) -> str:
    if not chunks:
        return "공식 문서 근거가 부족하므로 확인이 필요합니다."

    primary = chunks[0]
    marker = cite(primary, labels)
    if issue_type == "attendance":
        extra = f" 제출기한 계산 결과는 {deadline['deadline']}입니다." if deadline else ""
        return (
            f"출석인정 관련 공식 근거를 확인했습니다. "
            f"출석인정 사유 발생 후 7일 이내 신청서와 증빙서류를 담당 교강사에게 제출해야 합니다.{marker}{extra}"
        )
    if issue_type == "leave_return":
        return (
            f"휴학/복학 관련 공식 안내를 확인했습니다. "
            f"신청 경로와 필요서류는 휴학/복학 유형에 따라 달라지며, "
            f"ON국민 포털의 휴학·복학신청 메뉴를 우선 확인해야 합니다.{marker}"
        )
    if issue_type == "course_registration":
        return (
            f"수강신청/폐강 관련 공식 공지를 확인했습니다. "
            f"수강신청 완료 여부는 수강신청시스템 '나의 시간표' 또는 ON국민 포털 "
            f"'개인수업시간표 조회' 기준으로 확인합니다.{marker}"
        )
    if issue_type == "certificate":
        return (
            f"증명서 발급 관련 공식 학생지원 안내를 확인했습니다. "
            f"인터넷 증명 발급신청 페이지에서 발급 가능한 증명서 종류, 수수료, 문의처를 확인할 수 있습니다.{marker}"
        )
    if issue_type == "graduation":
        return (
            f"졸업요건은 요람/규정집과 학과별 교육과정 확인이 필요합니다. "
            f"이수학점·전공필수·교양영역을 나누어 점검하고, 최종 판정은 소속 학과사무실 또는 교무팀에 확인하세요.{marker}"
        )
    if issue_type == "military":
        extra = f" 제출기한 계산 결과는 {deadline['deadline']}입니다." if deadline else ""
        return (
            f"예비군·병무 관련 공식 안내를 확인했습니다. "
            f"훈련 참여 시 출석인정 신청이 가능하며, 사유 발생 후 증빙서류와 함께 담당 교강사에게 제출해야 합니다.{marker}{extra}"
        )
    if issue_type == "schedule":
        return (
            f"학사일정 관련 공식 공지를 확인했습니다. "
            f"정확한 신청 기간과 마감일은 ON국민 포털 공지사항 또는 학사지원팀을 통해 최신 일정을 확인하세요.{marker}"
        )
    if issue_type == "scholarship":
        return (
            f"장학금 관련 공식 안내를 확인했습니다. "
            f"국가장학금은 한국장학재단, 교내 장학금은 장학팀 또는 ON국민 포털 장학 메뉴에서 "
            f"신청 기간과 자격 요건을 확인하세요.{marker}"
        )
    if issue_type == "tuition":
        return (
            f"등록금 관련 공식 안내를 확인했습니다. "
            f"등록 기간·납부 방법·환불 규정은 ON국민 포털 등록 메뉴 또는 학생지원팀에서 확인할 수 있습니다.{marker}"
        )
    if issue_type == "student_support":
        return (
            f"학생 복지/지원 관련 공식 안내를 확인했습니다. "
            f"학생증, 상담, 기숙사, IT서비스 등 세부 문의는 각 담당 부서 또는 학생지원팀에 확인하세요.{marker}"
        )
    if issue_type == "contact":
        return (
            f"담당 부서 안내를 확인했습니다. "
            f"아래 문의처 추천 항목에서 해당 업무 담당 부서와 연락처를 확인하세요.{marker}"
        )
    return f"관련 공식 근거를 확인했습니다.{marker}"

