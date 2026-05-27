"""HTML parsing helpers for crawler output."""

from __future__ import annotations

import re
from bs4 import BeautifulSoup

# 공식 본문 영역 선택자 — 우선순위 순으로 시도
_CONTENT_SELECTORS = [
    ".board_view .view_cont",   # KMU 공지 본문
    ".board_view",              # KMU 게시판 뷰 전체
    ".view_cont",               # 일반 본문
    "main",
    "#content",
    "#main",
    "article",
]

# 단독으로 쓰이면 네비게이션 노이즈로 처리할 단어 집합
_NAV_WORDS = frozenset({
    "목록", "이전글", "다음글", "홈으로", "닫기", "확인", "취소",
    "인쇄", "공유", "top", "위로", "목록으로", "print",
})

# "[부서명] 공지제목" 패턴 — 관련 공지 목록 줄 판별
_RELATED_NOTICE_RE = re.compile(r"^\[.{1,30}\].{5,}$")


def extract_visible_text(html: str, selector: str | None = None) -> str:
    """Extract visible text from HTML targeting content areas first.

    개선 사항
    ---------
    - 공지 본문 영역(.board_view .view_cont 등)을 우선 탐색하여 메뉴 노이즈 배제
    - 테이블: 행·셀 구조를 파이프(|) 구분 텍스트로 변환
    - 이미지: alt 속성 텍스트로 교체 (의미 있는 alt만)
    - 네비게이션 단어 및 말미 관련공지 목록 필터링
    - 중복 줄 제거
    """
    soup = BeautifulSoup(html or "", "html.parser")

    # 1. 레이아웃·노이즈 태그 제거
    for tag in soup(["script", "style", "nav", "footer", "header", "noscript", "aside"]):
        tag.decompose()

    # 2. 콘텐츠 영역 탐색 — 외부 selector > 자동감지 > 전체 문서 순
    target = None
    if selector:
        target = soup.select_one(selector)
    if target is None:
        for sel in _CONTENT_SELECTORS:
            candidate = soup.select_one(sel)
            if candidate and len(candidate.get_text(strip=True)) > 50:
                target = candidate
                break
    if target is None:
        target = soup

    # 3. 이미지 → alt 텍스트 교체 (alt가 3자 이상인 경우만 의미 있음)
    for img in target.find_all("img"):
        alt = (img.get("alt") or "").strip()
        if alt and len(alt) > 2:
            img.replace_with(f" {alt} ")
        else:
            img.decompose()

    # 4. 테이블 → 구조화 텍스트 교체 (행별 파이프 구분)
    for table in target.find_all("table"):
        rows_text: list[str] = []
        for tr in table.find_all("tr"):
            cells = [td.get_text(" ", strip=True) for td in tr.find_all(["td", "th"])]
            cells = [c for c in cells if c]
            if cells:
                rows_text.append(" | ".join(cells))
        if rows_text:
            table.replace_with("\n".join(rows_text))
        else:
            table.decompose()

    # 5. 텍스트 추출 및 정리
    raw_lines = target.get_text("\n").splitlines()
    cleaned = _clean_lines(raw_lines)
    return "\n".join(cleaned)


def _clean_lines(lines: list[str]) -> list[str]:
    """네비게이션 노이즈 제거, 중복 제거, 말미 관련공지 트리밍."""
    seen: set[str] = set()
    result: list[str] = []
    for line in lines:
        line = line.strip()
        if not line or len(line) <= 1:
            continue
        if line.lower() in _NAV_WORDS:
            continue
        if line in seen:
            continue
        seen.add(line)
        result.append(line)
    return _trim_trailing_related_notices(result)


def _trim_trailing_related_notices(lines: list[str]) -> list[str]:
    """말미에 붙은 '[부서] 제목' 패턴의 관련공지 목록 줄을 제거.

    연속 2줄 이상이 관련공지 패턴일 때만 잘라낸다.
    단독 1줄은 실제 본문일 수 있으므로 유지.
    본문이 최소 1줄은 남도록 cut > 0 보장.
    """
    cut = len(lines)
    consecutive = 0
    for i in range(len(lines) - 1, -1, -1):
        if _RELATED_NOTICE_RE.match(lines[i]):
            consecutive += 1
            cut = i
        else:
            break

    if consecutive >= 2 and cut > 0:
        return lines[:cut]
    return lines
