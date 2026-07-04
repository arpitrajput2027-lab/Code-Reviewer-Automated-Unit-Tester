"""
ChromaDB wrapper: init/persist/query, one collection per repo+commit
(`repo_{repo_id}_{commit_sha}`), persisted to disk.
"""
from langchain_community.vectorstores import Chroma
from langchain.docstore.document import Document

from app.core.config import get_settings
from app.analysis.embeddings import get_embeddings
from app.analysis.chunking import CodeChunk

settings = get_settings()


def collection_name_for(repo_id: int, commit_sha: str) -> str:
    short_sha = commit_sha[:12]
    return f"repo_{repo_id}_{short_sha}"


def build_vectorstore(collection_name: str, chunks: list[CodeChunk]) -> Chroma:
    docs = [
        Document(
            page_content=c.content,
            metadata={
                "file_path": c.file_path,
                "start_line": c.start_line,
                "end_line": c.end_line,
                "language": c.language,
            },
        )
        for c in chunks
    ]

    store = Chroma(
        collection_name=collection_name,
        embedding_function=get_embeddings(),
        persist_directory=settings.CHROMA_PERSIST_DIR,
    )

    # Batch to stay well under provider payload limits.
    batch_size = 100
    for i in range(0, len(docs), batch_size):
        store.add_documents(docs[i:i + batch_size])

    store.persist()
    return store


def load_vectorstore(collection_name: str) -> Chroma:
    return Chroma(
        collection_name=collection_name,
        embedding_function=get_embeddings(),
        persist_directory=settings.CHROMA_PERSIST_DIR,
    )
