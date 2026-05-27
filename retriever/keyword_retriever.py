"""Simple JSONL keyword retriever used as the reliable fallback search path."""

from __future__ import annotations

import json
import re
from pathlib import Path


TOKEN_RE = re.compile(r"[0-9A-Za-z가-힣]+")

# 가중치 상수 — 변경 시 이 곳에서만 수정
_W_BODY = 1.0       # 본문 토큰 교집합
_W_TITLE = 3.0      # 제목 토큰 교집합 (제목 매칭이 훨씬 신뢰도 높음)
_W_HINT = 2.5       # search_hints 명시적 일치
_W_KEYWORD = 2.0    # chunk.keywords 명시적 일치 (기존 유지)
_W_ISSUE = 2.0      # issue_type 일치 보너스
_W_TIER_MAX = 1.0   # tier_bonus 최대값 (tier 1 → 1.0, tier 9 → 0.0)


def tokenize(text: str) -> list[str]:
    """Tokenize Korean/English text for a lightweight keyword score."""
    return [token.lower() for token in TOKEN_RE.findall(text or "") if len(token) >= 2]


class KeywordRetriever:
    """Search official chunks with keyword and metadata matching.

    스코어링 개선
    -------------
    - 제목(title) 토큰 매칭에 본문(body)보다 3× 높은 가중치 부여.
    - search_hints 명시적 일치에 별도 가중치(_W_HINT) 부여.
    - tier_bonus를 0~1 범위로 정규화하고 최대값 상수(_W_TIER_MAX) 분리.
    - 본문 토큰 교집합은 여전히 계산하되 제목/hints 매칭이 우선됨.
    """

    def __init__(self, chunks_path: str | Path = "data/processed/chunks.jsonl"):
        self.chunks_path = Path(chunks_path)
        self.chunks = self._load_chunks()

    def _load_chunks(self) -> list[dict]:
        if not self.chunks_path.exists():
            return []
        chunks = []
        with self.chunks_path.open("r", encoding="utf-8") as handle:
            for line in handle:
                line = line.strip()
                if line:
                    chunks.append(json.loads(line))
        return chunks

    def search(self, query: str, issue_type: str | None = None, limit: int = 6) -> list[dict]:
        """Return the most relevant chunks for a query."""
        query_lower = (query or "").lower()
        query_tokens = set(tokenize(query))
        results: list[dict] = []

        for chunk in self.chunks:
            # --- 개별 필드 토큰 교집합 계산 ---
            body_tokens = set(tokenize(chunk.get("text", "")))
            title_tokens = set(tokenize(chunk.get("title", "")))

            body_hits = query_tokens & body_tokens
            title_hits = query_tokens & title_tokens

            # search_hints: 힌트 문구가 쿼리에 포함되면 카운트
            hint_hits = [
                h for h in (chunk.get("search_hints") or [])
                if h and h.lower() in query_lower
            ]

            # keywords: 키워드 문구가 쿼리에 포함되면 카운트
            explicit_hits = [
                kw for kw in (chunk.get("keywords") or [])
                if kw and kw.lower() in query_lower
            ]

            issue_bonus = _W_ISSUE if issue_type and issue_type in (chunk.get("issue_types") or []) else 0
            tier = int(chunk.get("source_tier", 9))
            tier_bonus = max(0.0, (9 - tier) / 8) * _W_TIER_MAX  # 0(tier 9) ~ 1.0(tier 1)

            score = (
                len(body_hits) * _W_BODY
                + len(title_hits) * _W_TITLE
                + len(hint_hits) * _W_HINT
                + len(explicit_hits) * _W_KEYWORD
                + issue_bonus
                + tier_bonus
            )

            if score > 0:
                enriched = dict(chunk)
                enriched["score"] = round(score, 3)
                enriched["matched_keywords"] = sorted(
                    body_hits | title_hits | set(hint_hits) | set(explicit_hits)
                )
                results.append(enriched)

        return sorted(results, key=lambda item: (-item["score"], int(item.get("source_tier", 9))))[:limit]

    def all_sources(self) -> list[dict]:
        """Return all chunks for source inspection."""
        return list(self.chunks)

