"""
LangChain-based analysis chains:
- Map-reduce repo summary + tech stack detection
- Per-chunk bug/code-review pass returning structured JSON
- RAG Q&A (RetrievalQA) chain for chat-with-repo
"""
import json
import logging
from collections import defaultdict

from langchain.chains import RetrievalQA

from app.analysis.llm_router import invoke_with_fallback, get_llm
from app.analysis.chunking import CodeChunk

logger = logging.getLogger(__name__)

MAX_FILES_FOR_MAP_STEP = 60  # guardrail against huge repos blowing the token budget


# --------------------------------------------------------------------------
# Repo-level summary (map-reduce)
# --------------------------------------------------------------------------
def _group_chunks_by_file(chunks: list[CodeChunk]) -> dict[str, list[CodeChunk]]:
    by_file: dict[str, list[CodeChunk]] = defaultdict(list)
    for c in chunks:
        by_file[c.file_path].append(c)
    return by_file


def summarize_file(file_path: str, file_chunks: list[CodeChunk]) -> str:
    combined = "\n\n".join(c.content for c in file_chunks)[:6000]
    prompt = (
        f"You are reviewing a single source file from a codebase.\n"
        f"File: {file_path}\n\n"
        f"Content:\n```\n{combined}\n```\n\n"
        f"In 2-3 sentences, summarize this file's purpose and role in the project. "
        f"Be concise and specific."
    )
    try:
        return invoke_with_fallback("bulk", prompt).strip()
    except Exception as e:
        logger.error("File summary failed for %s: %s", file_path, e)
        return f"(summary unavailable for {file_path})"


def reduce_summaries(file_summaries: dict[str, str]) -> tuple[str, list[str]]:
    """Combines per-file summaries into one project summary + detected tech stack."""
    joined = "\n".join(f"- {path}: {summary}" for path, summary in file_summaries.items())
    prompt = (
        "Below are per-file summaries of a software repository.\n\n"
        f"{joined}\n\n"
        "Based on these, respond ONLY with a JSON object (no markdown fences, no preamble) "
        "with exactly two keys:\n"
        '  "overall_summary": a 4-6 sentence paragraph describing what this project does, '
        "its architecture, and its main components.\n"
        '  "tech_stack": a JSON array of strings naming the languages, frameworks, and '
        "notable libraries detected.\n"
    )
    raw = invoke_with_fallback("summary", prompt)
    try:
        cleaned = raw.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
        data = json.loads(cleaned)
        return data.get("overall_summary", raw), data.get("tech_stack", [])
    except (json.JSONDecodeError, AttributeError):
        logger.warning("Could not parse reduce_summaries JSON output; returning raw text")
        return raw, []


def generate_repo_summary(chunks: list[CodeChunk]) -> tuple[str, list[str]]:
    by_file = _group_chunks_by_file(chunks)
    file_paths = list(by_file.keys())[:MAX_FILES_FOR_MAP_STEP]

    file_summaries = {}
    for path in file_paths:
        file_summaries[path] = summarize_file(path, by_file[path])

    return reduce_summaries(file_summaries)


# --------------------------------------------------------------------------
# Bug / code-review pass
# --------------------------------------------------------------------------
BUG_PROMPT_TEMPLATE = """You are an expert code reviewer. Analyze the following code chunk for:
- Bugs / logic errors
- Anti-patterns
- Security issues
- Missing error handling

File: {file_path} (lines {start_line}-{end_line})

```
{content}
```

Respond ONLY with a JSON array (no markdown fences, no preamble). Each element must be an object with:
  "line_range": string, e.g. "12-18"
  "severity": one of "low", "medium", "high", "critical"
  "issue": short description of the problem
  "suggestion": short description of how to fix it

If there are no issues, respond with an empty JSON array: []
"""


def review_chunk(chunk: CodeChunk) -> list[dict]:
    prompt = BUG_PROMPT_TEMPLATE.format(
        file_path=chunk.file_path,
        start_line=chunk.start_line,
        end_line=chunk.end_line,
        content=chunk.content[:4000],
    )
    try:
        raw = invoke_with_fallback("bulk", prompt)
        cleaned = raw.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
        issues = json.loads(cleaned)
        if not isinstance(issues, list):
            return []
        for issue in issues:
            issue["file"] = chunk.file_path
        return issues
    except (json.JSONDecodeError, Exception) as e:
        logger.debug("review_chunk skipped (parse/LLM issue) for %s: %s", chunk.file_path, e)
        return []


def review_chunks(chunks: list[CodeChunk], max_chunks: int = 150) -> list[dict]:
    """Runs the bug-detection pass across chunks (capped to bound cost/latency)."""
    bugs: list[dict] = []
    # Prioritize larger, more substantive chunks first.
    ranked = sorted(chunks, key=lambda c: len(c.content), reverse=True)[:max_chunks]
    for chunk in ranked:
        bugs.extend(review_chunk(chunk))
    return bugs


def compute_score(chunks: list[CodeChunk], bugs: list[dict]) -> float:
    """Heuristic + LLM-informed score out of 100.

    Heuristic component: penalize by bug count/severity relative to codebase size.
    """
    if not chunks:
        return 0.0

    severity_weight = {"low": 1, "medium": 3, "high": 6, "critical": 10}
    penalty = sum(severity_weight.get(b.get("severity", "low"), 1) for b in bugs)

    # Normalize penalty against codebase size so bigger repos aren't unfairly punished
    normalized_penalty = penalty / max(len(chunks) / 20, 1)

    score = 100 - normalized_penalty
    return round(max(0.0, min(100.0, score)), 1)


# --------------------------------------------------------------------------
# RAG Q&A (chat with repo)
# --------------------------------------------------------------------------
def answer_question(vectorstore, question: str) -> tuple[str, list[str]]:
    retriever = vectorstore.as_retriever(search_kwargs={"k": 6})
    qa_chain = RetrievalQA.from_chain_type(
        llm=get_llm(task_type="summary"),
        chain_type="stuff",
        retriever=retriever,
        return_source_documents=True,
    )
    result = qa_chain.invoke({"query": question})
    answer = result.get("result", "")
    sources = []
    for doc in result.get("source_documents", []):
        fp = doc.metadata.get("file_path")
        if fp and fp not in sources:
            sources.append(fp)
    return answer, sources
