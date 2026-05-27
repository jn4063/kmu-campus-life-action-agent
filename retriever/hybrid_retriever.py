"""Hybrid retriever combining keyword fallback and optional vector search."""

from __future__ import annotations

from retriever.keyword_retriever import KeywordRetriever
from retriever.vector_retriever import VectorRetriever

# RRF 상수 — 일반적으로 k=60 이 권장값
_RRF_K = 60


def _rrf_score(rank: int) -> float:
    """Reciprocal Rank Fusion 점수: 1 / (k + rank)."""
    return 1.0 / (_RRF_K + rank)


class HybridRetriever:
    """Search official sources with vector search when available and keyword fallback always.

    병합 개선 (Reciprocal Rank Fusion)
    ------------------------------------
    기존 단순 max(score) 병합은 vector 점수(코사인 유사도 0~1)와
    keyword 점수(토큰 교집합 기반 정수)의 스케일이 달라 신뢰성이 낮았음.
    RRF는 점수가 아닌 '순위' 기반이므로 두 검색기 점수 스케일에 무관하게
    공정하게 합산된다.
    """

    def __init__(self, chunks_path: str = "data/processed/chunks.jsonl"):
        self.chunks_path = chunks_path
        self.keyword = KeywordRetriever(chunks_path)
        self.vector = VectorRetriever()

    def search(self, query: str, issue_type: str | None = None, limit: int = 6) -> list[dict]:
        """Merge vector and keyword results with Reciprocal Rank Fusion."""
        # 각 검색기에서 결과 수집 (limit * 2 로 충분한 후보 확보)
        fetch = max(limit * 2, 12)
        vector_results = self.vector.search(query, issue_type, fetch)
        keyword_results = self.keyword.search(query, issue_type, fetch)

        # chunk_id → 원본 결과 dict 보존 (keyword 우선, vector로 보완)
        docs: dict[str, dict] = {}
        for r in keyword_results:
            docs[r["chunk_id"]] = r
        for r in vector_results:
            if r["chunk_id"] not in docs:
                docs[r["chunk_id"]] = r

        # RRF 점수 누적
        rrf: dict[str, float] = {}
        for rank, r in enumerate(vector_results, start=1):
            cid = r["chunk_id"]
            rrf[cid] = rrf.get(cid, 0.0) + _rrf_score(rank)
        for rank, r in enumerate(keyword_results, start=1):
            cid = r["chunk_id"]
            rrf[cid] = rrf.get(cid, 0.0) + _rrf_score(rank)

        # RRF 점수로 정렬, 동점은 source_tier 낮은 것 우선
        ranked = sorted(
            rrf.keys(),
            key=lambda cid: (-rrf[cid], int(docs[cid].get("source_tier", 9))),
        )[:limit]

        results = []
        for cid in ranked:
            enriched = dict(docs[cid])
            enriched["rrf_score"] = round(rrf[cid], 6)
            results.append(enriched)
        return results

    def all_sources(self) -> list[dict]:
        """Return all indexed official chunks."""
        return self.keyword.all_sources()

    def reload(self) -> None:
        """Reload JSONL chunks after ingestion."""
        self.keyword = KeywordRetriever(self.chunks_path)

    def status(self) -> dict:
        """Return retriever health details for admin surfaces."""
        return {
            "keyword_chunks": len(self.all_sources()),
            "vector_available": self.vector.available,
            "vector_indexed_count": self.vector.count(),
            "vector_error": self.vector.error,
        }
