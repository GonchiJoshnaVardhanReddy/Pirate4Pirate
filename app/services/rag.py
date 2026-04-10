from __future__ import annotations

import re

from sqlalchemy import text

from app.models.session import get_session
from app.schemas.rag import RAGDocument, RAGRetrieveRequest, RAGRetrieveResponse
from app.utils.config import settings

TOKEN_PATTERN = re.compile(r"[a-zA-Z0-9_]{2,}")


class RAGValidationError(ValueError):
    pass


class RAGEngineError(RuntimeError):
    pass


class NonVectorRAGService:
    def retrieve(self, request: RAGRetrieveRequest) -> RAGRetrieveResponse:
        fts_query = self._build_fts_query(request.query_text)
        language = request.language
        category = request.category
        limit = min(request.limit, settings.rag.max_results)

        sql = text(
            """
            SELECT
                p.id AS playbook_id,
                p.name AS name,
                p.category AS category,
                p.language AS language,
                p.trigger_condition AS trigger_condition,
                p.remediation_steps AS remediation_steps,
                bm25(playbooks_fts) AS score,
                snippet(playbooks_fts, 4, '[', ']', ' ... ', 14) AS snippet
            FROM playbooks_fts
            JOIN playbooks AS p ON p.id = playbooks_fts.rowid
            WHERE
                playbooks_fts MATCH :fts_query
                AND p.is_active = 1
                AND (:category IS NULL OR p.category = :category)
                AND (
                    :language IS NULL
                    OR p.language = :language
                    OR p.language = 'en'
                )
            ORDER BY score ASC
            LIMIT :limit
            """
        )

        with get_session() as session:
            try:
                rows = session.execute(
                    sql,
                    {
                        "fts_query": fts_query,
                        "language": language,
                        "category": category,
                        "limit": limit,
                    },
                ).mappings()
                results = [RAGDocument.model_validate(dict(row)) for row in rows]
            except Exception as exc:
                raise RAGEngineError(
                    "RAG query failed. Ensure FTS migration is applied and SQLite FTS5 is available."
                ) from exc

        return RAGRetrieveResponse(
            query_text=request.query_text,
            language=language,
            category=category,
            limit=limit,
            total_hits=len(results),
            results=results,
        )

    def build_assistant_context(
        self,
        query_text: str,
        language: str | None = None,
    ) -> str:
        response = self.retrieve(
            RAGRetrieveRequest(
                query_text=query_text,
                language=language,
                limit=settings.rag.assistant_context_limit,
            )
        )
        if not response.results:
            return "No matching playbook context found in local RAG knowledge base."

        lines = []
        for index, doc in enumerate(response.results, start=1):
            lines.append(
                (
                    f"{index}. Playbook='{doc.name}' | Category='{doc.category}' | Language='{doc.language}' | "
                    f"Trigger='{doc.trigger_condition}' | Steps='{doc.remediation_steps}' | Snippet='{doc.snippet}'"
                )
            )
        return "\n".join(lines)

    @staticmethod
    def _build_fts_query(query_text: str) -> str:
        tokens = [token.lower() for token in TOKEN_PATTERN.findall(query_text)]
        tokens = tokens[:10]
        if not tokens:
            raise RAGValidationError(
                "query_text must include at least one alphanumeric token for FTS retrieval."
            )
        return " OR ".join(f'"{token}"' for token in tokens)
