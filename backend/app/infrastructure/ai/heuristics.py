import hashlib
import math
import re
from typing import Any, Optional
from app.infrastructure.ai.base import (
    ClassifiedTag,
    ClassifiedTagSet,
    GeneratedPracticeDraft,
    RawExtractedQuestion,
)

CONFIDENCE_THRESHOLD = 75
EMBEDDING_DIM = 128

QUESTION_BOUNDARY_RE = re.compile(
    r"(?m)^(?:\s*(?:Question\s+(\d+)|Problem\s+(\d+)|Q(\d+)|(\d{1,2})\s*[\.\)])\s*[:\-\)]?\s*)"
)

DOMAIN_TOPIC_KEYWORDS: dict[str, tuple[str, ...]] = {
    "Sorting": ("sort", "mergesort", "merge sort", "quicksort", "quick sort", "heapsort", "heap sort", "insertion sort", "bubble sort"),
    "Graph Traversal": ("graph", "dijkstra", "bfs", "dfs", "shortest path", "breadth-first", "depth-first", "mst", "kruskal", "prim", "topological"),
    "Dynamic Programming": ("dynamic programming", "knapsack", "recurrence", "memoization", "lcs", "optimal substructure", "bellman"),
    "Complexity Analysis": ("complexity", "big-o", "o(n", "master theorem", "asymptotic", "theta", "omega", "time bound"),
    "Greedy": ("greedy", "huffman", "activity selection", "coin change", "interval scheduling"),
    "Trees": ("tree", "bst", "avl", "red-black", "b-tree", "binary search tree", "height", "balanced"),
    "Hashing": ("hash", "collision", "chaining", "open addressing", "load factor", "probing"),
    "Network Flow": ("max flow", "min cut", "ford-fulkerson", "edmonds-karp", "residual graph", "network flow"),
    "Normalization": ("normal form", "1nf", "2nf", "3nf", "bcnf", "functional dependency", "normalization"),
    "SQL Joins": ("sql", "join", "inner join", "left join", "group by", "select", "query"),
    "Transactions": ("acid", "transaction", "deadlock", "serializability", "isolation", "two-phase locking", "2pl"),
    "TCP Congestion Control": ("tcp", "congestion", "cwnd", "slow start", "aimd", "reno", "cubic"),
    "Routing": ("routing", "ospf", "bgp", "rip", "distance vector", "link state", "forwarding"),
    "Subnetting": ("subnet", "cidr", "ip address", "netmask", "vlsm", "ipv4"),
    "Eigenvalues": ("eigenvalue", "eigenvector", "characteristic polynomial", "diagonalization", "spectral"),
    "Matrix Decomposition": ("svd", "lu decomposition", "qr", "cholesky", "orthogonal", "singular value"),
}


def cosine_similarity(vec_a: list[float], vec_b: list[float]) -> float:
    if not vec_a or not vec_b or len(vec_a) != len(vec_b):
        return 0.0
    dot = sum(a * b for a, b in zip(vec_a, vec_b))
    norm_a = math.sqrt(sum(a * a for a in vec_a))
    norm_b = math.sqrt(sum(b * b for b in vec_b))
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    return dot / (norm_a * norm_b)


def deterministic_embed_text(text: str, dim: int = EMBEDDING_DIM) -> list[float]:
    """Deterministic L2-normalized token + character 3-gram feature hashing vector for offline/CI fallback."""
    vec = [0.0] * dim
    cleaned = re.sub(r"[^a-z0-9\s]+", " ", (text or "").lower()).strip()
    tokens = cleaned.split()
    if not tokens:
        return vec

    features: list[tuple[str, float]] = []
    for tok in tokens:
        if len(tok) >= 2:
            features.append((f"w:{tok}", 2.0))
        if len(tok) >= 4:
            for i in range(len(tok) - 2):
                features.append((f"c:{tok[i:i+3]}", 0.5))
    for i in range(len(tokens) - 1):
        features.append((f"b:{tokens[i]}_{tokens[i+1]}", 1.5))

    for feat, weight in features:
        digest = hashlib.blake2b(feat.encode("utf-8"), digest_size=8).digest()
        val = int.from_bytes(digest, "big")
        idx = val % dim
        sign = 1.0 if ((val >> 8) & 1) == 0 else -1.0
        vec[idx] += sign * weight

    norm = math.sqrt(sum(x * x for x in vec))
    if norm > 0.0:
        vec = [round(x / norm, 6) for x in vec]
    return vec


class HeuristicAiEngine:
    """Zero-credit deterministic fallback engine implementing OCR splitting, 5-tag classification, practice synthesis, and embeddings."""

    async def extract_questions_from_document(
        self,
        *,
        file_bytes: bytes,
        filename: str,
        mime_type: str,
        raw_text: str = "",
    ) -> list[RawExtractedQuestion]:
        source = (raw_text or "").strip()
        if not source and file_bytes:
            try:
                decoded = file_bytes.decode("utf-8", errors="ignore").strip()
                if len(re.findall(r"[A-Za-z]{3,}", decoded)) >= 4:
                    source = decoded
            except Exception:
                source = ""

        if not source:
            stem = re.sub(r"[_\-]+", " ", filename.rsplit(".", 1)[0]).strip()
            return [
                RawExtractedQuestion(
                    question_number=1,
                    number_label="Question 1",
                    text=f"Explain the core concepts and problem-solving methodology covered in {stem}.",
                    layout_metadata={"extractor": "heuristic-placeholder"},
                )
            ]

        matches = list(QUESTION_BOUNDARY_RE.finditer(source))
        if not matches:
            paragraphs = [p.strip() for p in re.split(r"\n{2,}", source) if len(p.strip()) >= 12]
            if not paragraphs:
                paragraphs = [source]
            return [
                RawExtractedQuestion(
                    question_number=idx + 1,
                    number_label=f"Question {idx + 1}",
                    text=para,
                    layout_metadata={"extractor": "heuristic-paragraph"},
                )
                for idx, para in enumerate(paragraphs)
            ]

        results: list[RawExtractedQuestion] = []
        for idx, match in enumerate(matches):
            start = match.end()
            end = matches[idx + 1].start() if idx + 1 < len(matches) else len(source)
            body = source[start:end].strip()
            if not body:
                continue
            num_str = next((g for g in match.groups() if g is not None), str(idx + 1))
            q_num = int(num_str)
            results.append(
                RawExtractedQuestion(
                    question_number=q_num,
                    number_label=f"Question {q_num}",
                    text=body,
                    layout_metadata={
                        "extractor": "heuristic-regex",
                        "hasMath": bool(re.search(r"O\(|[≤≥²∑]|log\s*n", body)),
                    },
                )
            )
        return results

    async def classify_question_tags(
        self,
        *,
        question_text: str,
        course_name: str,
        filename_meta: dict[str, Any],
        known_topics: list[str],
    ) -> ClassifiedTagSet:
        lower_q = question_text.lower()

        # 1. Topic matching across known topics and domain taxonomy
        scores: dict[str, int] = {}
        candidate_topics = list(dict.fromkeys([*known_topics, *DOMAIN_TOPIC_KEYWORDS.keys()]))
        for topic in candidate_topics:
            topic_l = topic.lower()
            score = 0
            if topic_l in lower_q:
                score += 3
            for kw in DOMAIN_TOPIC_KEYWORDS.get(topic, ()):
                if kw in lower_q:
                    score += 2
            if score > 0:
                scores[topic] = score

        if scores:
            ranked = sorted(scores.items(), key=lambda kv: kv[1], reverse=True)
            best_topic, best_score = ranked[0]
            second_score = ranked[1][1] if len(ranked) > 1 else 0
            # Ambiguous multi-topic overlap lowers confidence below 75%
            if second_score >= best_score and best_score <= 2:
                topic_conf = 64
            elif best_score >= 4:
                topic_conf = 94
            elif best_score >= 2:
                topic_conf = 84
            else:
                topic_conf = 68
        else:
            best_topic = known_topics[0] if known_topics else "General"
            topic_conf = 62

        # 2. Question type detection
        if re.search(r"\b(a\)|b\)|c\)|which of the following|multiple choice|select the correct)\b", lower_q):
            q_type, type_conf = "Multiple choice", 94
        elif re.search(r"\b(calculate|compute|solve|derive|find the value|prove|complexity|big-o|recurrence|o\(n)\b", lower_q):
            q_type, type_conf = "Calculation", 90
        else:
            q_type, type_conf = "Essay", 92

        year_val = str(filename_meta.get("year") or "2025")
        lecturer_val = str(filename_meta.get("lecturer") or "").strip()
        if not lecturer_val:
            lecturer_val = "Unknown"
        course_short = course_name.split(" and ")[0].strip() or course_name

        return ClassifiedTagSet(
            course=ClassifiedTag(label="Course", value=course_short, confidence=99, low_confidence=False),
            topic=ClassifiedTag(
                label="Topic",
                value=best_topic,
                confidence=topic_conf,
                low_confidence=topic_conf < CONFIDENCE_THRESHOLD,
            ),
            year=ClassifiedTag(label="Year", value=year_val, confidence=98, low_confidence=False),
            lecturer=ClassifiedTag(label="Lecturer", value=lecturer_val, confidence=91, low_confidence=False),
            type=ClassifiedTag(label="Type", value=q_type, confidence=type_conf, low_confidence=False),
        )

    async def generate_practice_questions(
        self,
        *,
        course_name: str,
        dossier: Optional[dict[str, Any]],
        topics: list[str],
        count: int,
        corpus_questions: list[str],
    ) -> list[GeneratedPracticeDraft]:
        active_topics = topics or (dossier or {}).get("topTopics") or ["Core Concepts"]
        q_types = (dossier or {}).get("questionTypes") or []
        mcq_pct = next((int(qt.get("percentage", 0)) for qt in q_types if qt.get("type") == "Multiple choice"), 34)
        calc_pct = next((int(qt.get("percentage", 0)) for qt in q_types if qt.get("type") == "Calculation"), 33)
        total_items = max(1, count)
        mcq_target = round(total_items * mcq_pct / 100) if q_types else total_items // 3
        calc_target = round(total_items * calc_pct / 100) if q_types else total_items // 3

        drafts: list[GeneratedPracticeDraft] = []
        for idx in range(total_items):
            topic = active_topics[idx % len(active_topics)]
            q_label = f"Q{idx + 1}"
            if idx < mcq_target:
                drafts.append(
                    GeneratedPracticeDraft(
                        number_label=q_label,
                        prompt=f"Which statement best characterizes {topic} in {course_name}?",
                        topic=topic,
                        choices=[
                            {"id": "a", "text": f"{topic} always requires exponential resources"},
                            {"id": "b", "text": f"{topic} optimizes problem structure using well-defined invariants", "isCorrect": True},
                            {"id": "c", "text": f"{topic} cannot be applied to multi-step problems"},
                            {"id": "d", "text": f"{topic} eliminates the need for boundary conditions"},
                        ],
                        model_answer=f"Option B is correct: {topic} relies on structural invariants to guarantee correctness and efficiency.",
                    )
                )
            elif idx < mcq_target + calc_target:
                drafts.append(
                    GeneratedPracticeDraft(
                        number_label=q_label,
                        prompt=f"Analyze and compare two standard approaches for {topic} in {course_name} by completing the comparison table.",
                        topic=topic,
                        table={
                            "headers": ["Approach", "Strength", "Limitation"],
                            "rows": [
                                [f"Standard {topic}", "Predictable baseline", "Higher overhead on edge cases"],
                                [f"Optimized {topic}", "Better asymptotic/practical efficiency", "More complex implementation"],
                            ],
                        },
                        model_answer=f"Compare baseline vs. optimized {topic} across worst-case guarantees, memory footprint, and practical trade-offs.",
                    )
                )
            else:
                drafts.append(
                    GeneratedPracticeDraft(
                        number_label=q_label,
                        prompt=f"Explain the key trade-offs and core invariant behind {topic} in {course_name}.",
                        topic=topic,
                        model_answer=f"A complete answer defines the main invariant of {topic}, analyzes its time/space or structural trade-offs, and contrasts it with a baseline alternative.",
                    )
                )
        return drafts

    async def embed_texts(self, texts: list[str]) -> list[list[float]]:
        return [deterministic_embed_text(t) for t in texts]

    async def embed_query(self, query: str) -> list[float]:
        return deterministic_embed_text(query)
