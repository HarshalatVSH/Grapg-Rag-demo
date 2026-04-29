"""Hybrid graph retriever: regex intent detection + vector similarity fallback.

Retrieval priority:
  1. Regex matches an exact identifier (claim ID, ADA code, payer name, denial code)
     → targeted Cypher query (fast, precise)
  2. Regex matches a semantic keyword (risk, pattern, payment, resubmission)
     → themed Cypher query
  3. No regex match → embed question → vector similarity search on Claim + DenialCode nodes
     → top-K semantically similar nodes merged into context
"""

import re
from neo4j import AsyncDriver
from src.rag.llm.embedder import embed_text
from src.graph.nodes import claim as claim_node, denial_code as dc_node

CLAIM_ID_RE    = re.compile(r'\bC[A-F0-9]{3,}\b|\bC\d{3,}\b', re.IGNORECASE)
PROCEDURE_RE   = re.compile(r'\bD\d{4}\b', re.IGNORECASE)
PAYER_RE       = re.compile(r'\b(aetna|cigna|delta dental|delta|metlife|guardian)\b', re.IGNORECASE)
DENIAL_CODE_RE = re.compile(r'\b(?:CO|PR|OA)-\d+\b', re.IGNORECASE)
RESUBMIT_RE    = re.compile(r'\b(?:resubmi|appeal|refile|correct)\w*\b', re.IGNORECASE)
DENIAL_RE      = re.compile(r'\b(?:deni|denial|denied|reject)\w*\b', re.IGNORECASE)
RISK_RE        = re.compile(r'\b(?:risk|predict|likely|at.risk)\b', re.IGNORECASE)
PATTERN_RE     = re.compile(r'\b(?:pattern|common|top|frequent|most)\b', re.IGNORECASE)
PAID_RE        = re.compile(r'\b(?:paid|payment|collect|revenue)\b', re.IGNORECASE)


class GraphRetriever:
    def __init__(self, driver: AsyncDriver, database: str) -> None:
        self.driver = driver
        self.database = database

    def _detect_intent(self, question: str) -> dict | None:
        """Return intent dict if regex matches, else None (triggers vector search)."""
        claim_ids     = CLAIM_ID_RE.findall(question)
        procedure_codes = PROCEDURE_RE.findall(question)
        payer_match   = PAYER_RE.search(question)
        denial_codes  = DENIAL_CODE_RE.findall(question)

        if claim_ids:
            return {"intent": "claim_lookup", "claim_id": claim_ids[0].upper()}
        if procedure_codes:
            return {"intent": "procedure_analysis", "procedure_code": procedure_codes[0].upper()}
        if payer_match:
            return {"intent": "payer_analysis", "payer_name": payer_match.group(0)}
        if denial_codes:
            return {"intent": "denial_code_analysis", "denial_code": denial_codes[0].upper()}
        if RISK_RE.search(question):
            return {"intent": "at_risk"}
        if PATTERN_RE.search(question) or DENIAL_RE.search(question):
            return {"intent": "denial_patterns"}
        if RESUBMIT_RE.search(question):
            return {"intent": "resubmission_patterns"}
        if PAID_RE.search(question):
            return {"intent": "payment_summary"}
        return None  # fall through to vector search

    async def retrieve(self, question: str) -> list[dict]:
        intent_info = self._detect_intent(question)

        # ── Regex path ────────────────────────────────────────────────────────
        if intent_info is not None:
            intent = intent_info["intent"]
            if intent == "claim_lookup":
                return await self._fetch_claim(intent_info["claim_id"])
            if intent == "procedure_analysis":
                return await self._fetch_procedure(intent_info["procedure_code"])
            if intent == "payer_analysis":
                return await self._fetch_payer(intent_info["payer_name"])
            if intent == "denial_code_analysis":
                return await self._fetch_denial_code(intent_info["denial_code"])
            if intent == "at_risk":
                return await self._fetch_at_risk()
            if intent in ("denial_patterns", "resubmission_patterns"):
                return await self._fetch_denial_patterns()
            if intent == "payment_summary":
                return await self._fetch_payment_summary()

        # ── Vector path — semantic similarity fallback ────────────────────────
        return await self._vector_retrieve(question)

    async def _vector_retrieve(self, question: str) -> list[dict]:
        """Embed the question and query both vector indexes, then merge results."""
        query_vec = await embed_text(question)

        # Run both searches concurrently via two separate sessions
        claim_results = []
        denial_results = []

        try:
            claim_results = await claim_node.vector_search(
                self.driver, self.database, query_vec, top_k=5
            )
        except Exception:
            # Vector index not yet created (old Neo4j or not seeded) — fall back
            pass

        try:
            denial_results = await dc_node.vector_search(
                self.driver, self.database, query_vec, top_k=3
            )
        except Exception:
            pass

        if not claim_results and not denial_results:
            # Last resort: return overview stats
            return await self._fetch_overview()

        merged = [
            {"source": "vector_claim", **r} for r in claim_results
        ] + [
            {"source": "vector_denial", **r} for r in denial_results
        ]
        return merged

    # ── Targeted Cypher queries (unchanged) ──────────────────────────────────

    async def _fetch_claim(self, claim_id: str) -> list[dict]:
        async with self.driver.session(database=self.database) as session:
            result = await session.run(
                """
                MATCH (c:Claim {claim_id: $claim_id})
                OPTIONAL MATCH (p:Payer {payer_id: c.payer_id})
                OPTIONAL MATCH (c)-[dw:DENIED_WITH]->(d:DenialCode)
                OPTIONAL MATCH (d)-[rb:RESOLVED_BY]->(rp:Payer)
                OPTIONAL MATCH (c)-[:RESUBMITTED_AS]->(r:Resubmission)
                OPTIONAL MATCH (c)-[:HAS_EOB]->(e:EOB)
                RETURN c.claim_id AS claim_id,
                       c.procedure_codes AS procedure_codes,
                       c.billed_amount AS billed_amount,
                       c.submission_date AS submission_date,
                       c.status AS status,
                       p.name AS payer_name,
                       collect(DISTINCT {code: d.code, description: d.description, denial_date: dw.denial_date}) AS denials,
                       collect(DISTINCT {action: rb.action, payer: rp.name, success_rate: rb.success_rate}) AS resolution_paths,
                       collect(DISTINCT {outcome: r.outcome, changes_made: r.changes_made, turnaround_days: r.turnaround_days}) AS resubmissions,
                       e.paid_amount AS paid_amount,
                       e.adjudication_date AS adjudication_date
                """,
                claim_id=claim_id,
            )
            return [r.data() async for r in result]

    async def _fetch_procedure(self, procedure_code: str) -> list[dict]:
        async with self.driver.session(database=self.database) as session:
            summary = await session.run(
                """
                MATCH (c:Claim) WHERE $code IN c.procedure_codes
                WITH count(c) AS total,
                     sum(CASE WHEN c.status = 'denied' THEN 1 ELSE 0 END) AS denied_count,
                     sum(c.billed_amount) AS total_billed
                RETURN total, denied_count, total_billed,
                       CASE WHEN total > 0 THEN toFloat(denied_count)/total ELSE 0 END AS denial_rate
                """,
                code=procedure_code,
            )
            stats = await summary.single()
            details = await session.run(
                """
                MATCH (c:Claim) WHERE $code IN c.procedure_codes
                OPTIONAL MATCH (c)-[:DENIED_WITH]->(d:DenialCode)
                OPTIONAL MATCH (p:Payer {payer_id: c.payer_id})
                RETURN c.claim_id AS claim_id, c.status AS status, c.billed_amount AS billed_amount,
                       c.submission_date AS submission_date, p.name AS payer_name,
                       collect(DISTINCT d.code) AS denial_codes
                ORDER BY c.submission_date DESC LIMIT 10
                """,
                code=procedure_code,
            )
            return [{"summary": stats.data() if stats else {}, "procedure_code": procedure_code},
                    *[r.data() async for r in details]]

    async def _fetch_payer(self, payer_name: str) -> list[dict]:
        async with self.driver.session(database=self.database) as session:
            result = await session.run(
                """
                MATCH (p:Payer)
                WHERE toLower(p.name) CONTAINS toLower($payer_name)
                   OR toLower(p.payer_id) CONTAINS toLower($payer_name)
                MATCH (c:Claim {payer_id: p.payer_id})
                OPTIONAL MATCH (c)-[:DENIED_WITH]->(d:DenialCode)
                RETURN p.name AS payer_name, p.average_days_to_pay AS avg_days_to_pay,
                       c.status AS status, count(DISTINCT c) AS count,
                       collect(DISTINCT d.code) AS denial_codes
                ORDER BY count DESC
                """,
                payer_name=payer_name,
            )
            return [r.data() async for r in result]

    async def _fetch_denial_code(self, denial_code: str) -> list[dict]:
        async with self.driver.session(database=self.database) as session:
            result = await session.run(
                """
                MATCH (d:DenialCode {code: $code})
                OPTIONAL MATCH (c:Claim)-[dw:DENIED_WITH]->(d)
                OPTIONAL MATCH (p:Payer {payer_id: c.payer_id})
                OPTIONAL MATCH (d)-[rb:RESOLVED_BY]->(rp:Payer)
                RETURN d.code AS code, d.description AS description,
                       count(DISTINCT c) AS affected_claims,
                       collect(DISTINCT p.name) AS payers_affected,
                       collect(DISTINCT {payer: rp.name, action: rb.action, success_rate: rb.success_rate}) AS resolution_paths
                """,
                code=denial_code,
            )
            return [r.data() async for r in result]

    async def _fetch_at_risk(self) -> list[dict]:
        async with self.driver.session(database=self.database) as session:
            result = await session.run(
                """
                MATCH (c:Claim) WHERE c.status = 'submitted'
                WITH c
                MATCH (hist:Claim)-[:DENIED_WITH]->(d:DenialCode)
                WHERE any(code IN c.procedure_codes WHERE code IN hist.procedure_codes)
                  AND hist.claim_id <> c.claim_id
                OPTIONAL MATCH (p:Payer {payer_id: c.payer_id})
                RETURN c.claim_id AS claim_id, c.procedure_codes AS procedure_codes,
                       c.billed_amount AS billed_amount, c.submission_date AS submission_date,
                       p.name AS payer_name, collect(DISTINCT d.code) AS risk_codes,
                       collect(DISTINCT d.description) AS risk_reasons
                ORDER BY c.submission_date ASC
                """
            )
            return [r.data() async for r in result]

    async def _fetch_denial_patterns(self) -> list[dict]:
        async with self.driver.session(database=self.database) as session:
            result = await session.run(
                """
                MATCH (c:Claim)-[:DENIED_WITH]->(d:DenialCode)
                OPTIONAL MATCH (d)-[rb:RESOLVED_BY]->(p:Payer)
                RETURN d.code AS code, d.description AS description,
                       count(DISTINCT c) AS total_denials,
                       collect(DISTINCT c.payer_id) AS payers,
                       collect(DISTINCT {payer: p.name, action: rb.action, success_rate: rb.success_rate}) AS resolution_paths
                ORDER BY total_denials DESC
                """
            )
            patterns = [r.data() async for r in result]
            resub = await session.run(
                """
                MATCH (c:Claim)-[:RESUBMITTED_AS]->(r:Resubmission)
                RETURN c.claim_id AS claim_id, c.payer_id AS payer_id,
                       c.procedure_codes AS procedure_codes,
                       r.outcome AS outcome, r.turnaround_days AS turnaround_days,
                       r.changes_made AS changes_made
                ORDER BY r.submission_date DESC LIMIT 10
                """
            )
            return [*patterns, *[r.data() async for r in resub]]

    async def _fetch_payment_summary(self) -> list[dict]:
        async with self.driver.session(database=self.database) as session:
            result = await session.run(
                """
                MATCH (p:Payer)
                OPTIONAL MATCH (c:Claim {payer_id: p.payer_id})-[:HAS_EOB]->(e:EOB)
                RETURN p.name AS payer_name, p.average_days_to_pay AS avg_days_to_pay,
                       count(DISTINCT e) AS paid_claims,
                       sum(e.paid_amount) AS total_paid,
                       sum(c.billed_amount) AS total_billed
                ORDER BY total_paid DESC
                """
            )
            return [r.data() async for r in result]

    async def _fetch_overview(self) -> list[dict]:
        async with self.driver.session(database=self.database) as session:
            result = await session.run(
                """
                MATCH (c:Claim)
                RETURN c.status AS status, count(*) AS count,
                       sum(c.billed_amount) AS total_billed
                ORDER BY count DESC
                """
            )
            return [r.data() async for r in result]
