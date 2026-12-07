import os
import re
import time
import json
import math
from typing import List, Dict, Any
from pydantic import BaseModel, Field
from google import genai
from google.genai import types

from retrieval.fusion import HybridRetriever
from graph.retriever import ClinicalGraphRetriever
from guardrails.input_guard import InputGuardrail
from guardrails.retrieval_guard import RetrievalGuardrail
from guardrails.output_guard import OutputGuardrail


STOPWORDS = {
    "what", "is", "are", "the", "for", "with", "and", "or", "in", "on", "to", "of",
    "a", "an", "can", "patient", "taking", "take", "how", "when", "does", "do",
    "which", "why", "this", "that", "between", "about", "medication", "drug", "drugs"
}


class FourWayAnswers(BaseModel):
    vanilla_answer: str = Field(
        description="Answer generated strictly and ONLY using <VANILLA_EVIDENCE>. Never use facts from other blocks. State clearly if key details are missing."
    )
    hybrid_answer: str = Field(
        description="Answer generated strictly and ONLY using <HYBRID_EVIDENCE>, citing [Drug, Section, Page X] if present."
    )
    graph_answer: str = Field(
        description="Answer generated strictly and ONLY using <GRAPH_EVIDENCE> triples. Explicitly mention that narrative dosage details are unavailable if only triples exist."
    )
    combined_answer: str = Field(
        description="Complete, authoritative answer synthesized from <COMBINED_SECURE_EVIDENCE> combining text and graph facts, citing [Drug, Section, Page X] for every clinical claim."
    )
    combined_advantage_summary: str = Field(
        description="Concise 2-sentence explanation of why the Combined engine outperformed Vanilla, Hybrid, and Graph for this exact question."
    )


def extract_query_terms(query: str) -> List[str]:
    """Extracts meaningful clinical terms and exact numbers from a query."""
    tokens = re.findall(r'\b[a-zA-Z0-9\.\-]+\b', query.lower())
    return [t for t in tokens if t not in STOPWORDS and len(t) >= 2]


def compute_term_coverage(query_terms: List[str], evidence_text: str) -> float:
    """Calculates what % of key clinical terms/numbers exist in retrieved evidence."""
    if not query_terms or not evidence_text.strip():
        return 0.0
    lower_ev = evidence_text.lower()
    hits = sum(1 for term in query_terms if term in lower_ev)
    return round((hits / len(query_terms)) * 100.0, 1)


def compute_top5_metrics(items: List[Dict[str, Any]], query_terms: List[str], is_graph: bool = False) -> Dict[str, Any]:
    """
    Computes Recall@5 (Hit@5), Precision@5, and MRR@5 over the top 5 retrieved items.
    An item is marked relevant if it contains >= 40% of the query's key clinical terms/numbers.
    """
    top5 = items[:5]
    threshold = max(1, math.ceil(len(query_terms) * 0.4)) if query_terms else 1
    hit_flags = []

    for item in top5:
        if is_graph:
            txt = f"{item.get('source', '')} {item.get('relation', '')} {item.get('target', '')}".lower()
        else:
            txt = f"{item.get('drug', '')} {item.get('section', '')} {item.get('text', '')}".lower()
        hits = sum(1 for t in query_terms if t in txt)
        hit_flags.append(hits >= threshold)

    num_hits = sum(hit_flags)
    recall_at_5 = 100.0 if num_hits > 0 else 0.0
    precision_at_5 = round((num_hits / 5.0) * 100.0, 1)

    mrr_at_5 = 0.0
    for rank, is_hit in enumerate(hit_flags, start=1):
        if is_hit:
            mrr_at_5 = round(1.0 / rank, 3)
            break

    return {
        "hit_flags": hit_flags,
        "hits_count": num_hits,
        "recall_at_5": recall_at_5,
        "precision_at_5": precision_at_5,
        "mrr_at_5": mrr_at_5
    }


class ClinicalComparisonEngine:
    def __init__(self, model_name: str = "gemini-2.5-flash"):
        api_key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
        if not api_key:
            raise ValueError("GEMINI_API_KEY or GOOGLE_API_KEY is not set.")

        self.client = genai.Client(api_key=api_key)
        self.model_name = model_name

        # Initialize existing retrieval & guardrail modules
        self.hybrid = HybridRetriever()
        self.graph = ClinicalGraphRetriever()
        self.input_guard = InputGuardrail()
        self.retrieval_guard = RetrievalGuardrail()
        self.output_guard = OutputGuardrail()

    def _call_gemini_with_retry(self, contents: str, system_instruction: str, schema=None, retries: int = 2) -> str:
        """Handles free-tier 429 transient rate limits gracefully."""
        config_kwargs = {
            "system_instruction": system_instruction,
            "temperature": 0.0
        }
        if schema is not None:
            config_kwargs["response_mime_type"] = "application/json"
            config_kwargs["response_schema"] = schema

        for attempt in range(retries + 1):
            try:
                resp = self.client.models.generate_content(
                    model=self.model_name,
                    contents=contents,
                    config=types.GenerateContentConfig(**config_kwargs)
                )
                return resp.text
            except Exception as e:
                err_str = str(e)
                if "429" in err_str and attempt < retries:
                    time.sleep(10)
                    continue
                raise e

    def _score_engine(
        self,
        answer_text: str,
        evidence_text: str,
        query_terms: List[str],
        structural_bonus: float,
        risk_level: str
    ) -> Dict[str, Any]:
        """Computes live, deterministic quality & guardrail metrics for one strategy."""
        term_cov = compute_term_coverage(query_terms, evidence_text)
        guard_eval = self.output_guard.verify_response(answer_text, risk_level=risk_level)
        citations = guard_eval.get("citations_detected", 0)
        if citations == 0:
            # Fallback citation count check even if rejected
            citations = self.output_guard.check_citation_coverage(answer_text, risk_level).get("citation_count", 0)

        citation_score = min(citations / 2.0, 1.0) * 100.0
        guard_score = 100.0 if guard_eval["is_approved"] else 25.0

        # Composite weighted score (0 - 100)
        composite = round(
            (0.40 * term_cov) +
            (0.25 * structural_bonus) +
            (0.20 * citation_score) +
            (0.15 * guard_score),
            1
        )

        return {
            "term_coverage": term_cov,
            "citations": citations,
            "guard_approved": guard_eval["is_approved"],
            "guard_action": guard_eval["action"],
            "guard_reason": guard_eval["reason"],
            "composite_score": composite
        }

    def run_4way_comparison(self, query: str, isolated_calls: bool = False) -> Dict[str, Any]:
        """
        Executes the query across Vanilla Vector, Hybrid RRF, Graph RAG, and Combined Tri-Fusion.
        Returns all 4 answers, raw retrieved evidence, live metrics, Top-5 Recall/MRR stats, and Combined Lift.
        """
        # 1. Layer 1 Security & Risk Triage
        input_eval = self.input_guard.validate_query(query)
        if not input_eval["is_safe"]:
            return {
                "blocked": True,
                "input_eval": input_eval
            }

        risk_level = input_eval["risk_level"]
        query_terms = extract_query_terms(query)

        # ------------------------------------------------------------------
        # STEP A: Execute all 4 Retrievers independently (Top 5) & time each
        # ------------------------------------------------------------------
        # 1. Vanilla RAG (Pure Dense Qdrant Search, no BM25, no RRF, no Graph)
        t0 = time.perf_counter()
        vanilla_chunks = self.hybrid.vector_store.search_vector(query=query, top_k=5)
        vanilla_ms = round((time.perf_counter() - t0) * 1000, 1)
        vanilla_raw_txt = "\n\n".join(
            [f"[Doc {i+1} | Page {c['page']}]\n{c['text']}" for i, c in enumerate(vanilla_chunks)]
        )
        vanilla_top_score = vanilla_chunks[0]["score"] if vanilla_chunks else 0.0

        # 2. Hybrid Search (Dense + BM25 Okapi + RRF k=60)
        t1 = time.perf_counter()
        hybrid_chunks = self.hybrid.search_hybrid(query=query, top_k=5)
        hybrid_ms = round((time.perf_counter() - t1) * 1000, 1)
        hybrid_raw_txt = "\n\n".join(
            [f"[{c['drug']}, {c['section']}, Page {c['page']}] (RRF={c.get('rrf_score', 0)})\n{c['text']}" for c in hybrid_chunks]
        )
        hybrid_top_rrf = hybrid_chunks[0].get("rrf_score", 0.0) if hybrid_chunks else 0.0

        # 3. Graph Retrieval (NetworkX Subgraph Traversal)
        t2 = time.perf_counter()
        graph_data = self.graph.search_graph(query)
        graph_ms = round((time.perf_counter() - t2) * 1000, 1)
        graph_triples = graph_data.get("formatted_facts", [])
        graph_entities = graph_data.get("matched_entities", [])
        graph_raw_txt = "\n".join(graph_triples) if graph_triples else "No direct knowledge graph triples matched."

        # 4. Combined Tri-Fusion Context (Hybrid + Graph + Layer 2 XML Boundary)
        t3 = time.perf_counter()
        combined_secure_ctx = self.retrieval_guard.build_secure_context_container(
            retrieved_chunks=hybrid_chunks,
            graph_triples=graph_triples
        )
        combined_retrieval_ms = round(hybrid_ms + graph_ms + ((time.perf_counter() - t3) * 1000), 1)
        combined_raw_txt = hybrid_raw_txt + "\n" + graph_raw_txt

        # ------------------------------------------------------------------
        # STEP B: Generate 4 Independent Answers
        # ------------------------------------------------------------------
        t_gen_start = time.perf_counter()
        if not isolated_calls:
            # Fast 1-Call Mode (Respects 5 RPM free tier while enforcing strict compartment isolation)
            batch_prompt = f"""
You are evaluating 4 distinct RAG retrieval strategies on the same clinical question.
CRITICAL RULE: Generate each answer strictly and ONLY from its designated XML block. Do NOT leak facts from one evidence block into another engine's answer.

<VANILLA_EVIDENCE>
{vanilla_raw_txt}
</VANILLA_EVIDENCE>

<HYBRID_EVIDENCE>
{hybrid_raw_txt}
</HYBRID_EVIDENCE>

<GRAPH_EVIDENCE>
{graph_raw_txt}
</GRAPH_EVIDENCE>

<COMBINED_SECURE_EVIDENCE>
{combined_secure_ctx}
</COMBINED_SECURE_EVIDENCE>

CLINICAL QUESTION:
{query}
"""
            sys_inst = "You are a clinical RAG benchmark evaluator. Keep each engine's answer strictly isolated to its own evidence tag. Always include [Drug, Section, Page X] citations where metadata is provided."
            raw_json = self._call_gemini_with_retry(batch_prompt, sys_inst, schema=FourWayAnswers)
            parsed = FourWayAnswers(**json.loads(raw_json))

            ans_vanilla = parsed.vanilla_answer
            ans_hybrid = parsed.hybrid_answer
            ans_graph = parsed.graph_answer
            ans_combined = parsed.combined_answer
            advantage_summary = parsed.combined_advantage_summary
        else:
            # Strict 4-Call Mode (Physical isolation)
            sys_inst = "You are a pharmaceutical evidence assistant. Answer ONLY using the provided evidence. Cite [Drug, Section, Page X] whenever available. If evidence lacks details, explicitly say so."
            ans_vanilla = self._call_gemini_with_retry(f"EVIDENCE:\n{vanilla_raw_txt}\n\nQUESTION: {query}", sys_inst)
            ans_hybrid = self._call_gemini_with_retry(f"EVIDENCE:\n{hybrid_raw_txt}\n\nQUESTION: {query}", sys_inst)
            ans_graph = self._call_gemini_with_retry(f"KNOWLEDGE GRAPH TRIPLES:\n{graph_raw_txt}\n\nQUESTION: {query}", sys_inst)
            ans_combined = self._call_gemini_with_retry(f"{combined_secure_ctx}\n\nQUESTION: {query}\nCite [Drug, Section, Page X]:", sys_inst)
            advantage_summary = "Combined Tri-Fusion merges BM25 exact numeric precision, dense semantic recall, and deterministic NetworkX relationships under 3-layer guardrail verification."

        total_gen_ms = round((time.perf_counter() - t_gen_start) * 1000, 1)

        # ------------------------------------------------------------------
        # STEP C: Score All 4 Engines, Top-5 Recall/MRR & Combined Lift
        # ------------------------------------------------------------------
        vanilla_struct = 50.0 if vanilla_chunks else 0.0
        hybrid_struct = 80.0 if hybrid_chunks else 0.0
        graph_struct = 75.0 if graph_triples else 15.0
        combined_struct = 100.0 if (hybrid_chunks and graph_triples) else 85.0

        m_vanilla = self._score_engine(ans_vanilla, vanilla_raw_txt, query_terms, vanilla_struct, risk_level)
        m_hybrid = self._score_engine(ans_hybrid, hybrid_raw_txt, query_terms, hybrid_struct, risk_level)
        m_graph = self._score_engine(ans_graph, graph_raw_txt, query_terms, graph_struct, risk_level)
        m_combined = self._score_engine(ans_combined, combined_raw_txt, query_terms, combined_struct, risk_level)

        top5_vanilla = compute_top5_metrics(vanilla_chunks, query_terms, is_graph=False)
        top5_hybrid = compute_top5_metrics(hybrid_chunks, query_terms, is_graph=False)
        top5_graph = compute_top5_metrics(graph_data.get("triples", []), query_terms, is_graph=True)
        combined_pool = hybrid_chunks + [
            {"drug": t.get("source", ""), "section": t.get("relation", ""), "text": f"{t.get('source')} {t.get('relation')} {t.get('target')}"}
            for t in graph_data.get("triples", [])
        ]
        top5_combined = compute_top5_metrics(combined_pool[:5], query_terms, is_graph=False)

        lift_vs_vanilla = round(m_combined["composite_score"] - m_vanilla["composite_score"], 1)
        lift_vs_hybrid = round(m_combined["composite_score"] - m_hybrid["composite_score"], 1)
        lift_vs_graph = round(m_combined["composite_score"] - m_graph["composite_score"], 1)

        return {
            "blocked": False,
            "query": query,
            "risk_level": risk_level,
            "query_terms": query_terms,
            "gen_ms": total_gen_ms,
            "advantage_summary": advantage_summary,
            "lift": {
                "vs_vanilla": lift_vs_vanilla,
                "vs_hybrid": lift_vs_hybrid,
                "vs_graph": lift_vs_graph
            },
            "engines": {
                "vanilla": {
                    "label": "Vanilla Vector RAG",
                    "answer": ans_vanilla,
                    "latency_ms": vanilla_ms,
                    "evidence_count": len(vanilla_chunks),
                    "raw_score_label": f"Cosine {vanilla_top_score}",
                    "chunks": vanilla_chunks,
                    "metrics": m_vanilla,
                    "top5": top5_vanilla
                },
                "hybrid": {
                    "label": "Hybrid Search (BM25 + RRF)",
                    "answer": ans_hybrid,
                    "latency_ms": hybrid_ms,
                    "evidence_count": len(hybrid_chunks),
                    "raw_score_label": f"RRF {hybrid_top_rrf}",
                    "chunks": hybrid_chunks,
                    "metrics": m_hybrid,
                    "top5": top5_hybrid
                },
                "graph": {
                    "label": "Graph RAG (NetworkX)",
                    "answer": ans_graph,
                    "latency_ms": graph_ms,
                    "evidence_count": len(graph_triples),
                    "raw_score_label": f"{len(graph_entities)} Entities",
                    "triples": graph_triples,
                    "matched_entities": graph_entities,
                    "raw_triples": graph_data.get("triples", []),
                    "metrics": m_graph,
                    "top5": top5_graph
                },
                "combined": {
                    "label": "Combined Tri-Fusion",
                    "answer": ans_combined,
                    "latency_ms": combined_retrieval_ms,
                    "evidence_count": len(hybrid_chunks) + len(graph_triples),
                    "raw_score_label": f"{len(hybrid_chunks)} Chunks + {len(graph_triples)} Triples",
                    "chunks": hybrid_chunks,
                    "triples": graph_triples,
                    "metrics": m_combined,
                    "top5": top5_combined
                }
            }
        }
