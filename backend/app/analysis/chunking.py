"""
Code chunking: tree-sitter function/class-level parsing where a grammar is
available, falling back to LangChain's RecursiveCharacterTextSplitter for
unsupported languages or plain text files.
"""
from dataclasses import dataclass

from langchain_text_splitters import RecursiveCharacterTextSplitter

EXT_TO_LANG = {
    ".py": "python",
    ".js": "javascript",
    ".jsx": "javascript",
    ".ts": "typescript",
    ".tsx": "tsx",
    ".java": "java",
    ".go": "go",
    ".rb": "ruby",
    ".rs": "rust",
    ".c": "c",
    ".h": "c",
    ".cpp": "cpp",
    ".hpp": "cpp",
    ".cs": "c_sharp",
    ".php": "php",
}

# Node types considered "definition-level" per language for tree-sitter chunking.
DEFINITION_NODE_TYPES = {
    "python": {"function_definition", "class_definition"},
    "javascript": {"function_declaration", "class_declaration", "method_definition"},
    "typescript": {"function_declaration", "class_declaration", "method_definition", "interface_declaration"},
    "tsx": {"function_declaration", "class_declaration", "method_definition", "interface_declaration"},
    "java": {"method_declaration", "class_declaration", "interface_declaration"},
    "go": {"function_declaration", "method_declaration", "type_declaration"},
    "ruby": {"method", "class", "module"},
    "rust": {"function_item", "impl_item", "struct_item", "enum_item"},
    "c": {"function_definition", "struct_specifier"},
    "cpp": {"function_definition", "class_specifier", "struct_specifier"},
    "c_sharp": {"method_declaration", "class_declaration", "interface_declaration"},
    "php": {"function_definition", "class_declaration", "method_declaration"},
}

_FALLBACK_SPLITTER = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=150)


@dataclass
class CodeChunk:
    file_path: str
    content: str
    start_line: int
    end_line: int
    language: str


def _lang_for_path(path: str) -> str | None:
    for ext, lang in EXT_TO_LANG.items():
        if path.endswith(ext):
            return lang
    return None


def _try_tree_sitter_chunks(path: str, content: str, lang: str) -> list[CodeChunk] | None:
    """Returns None if tree-sitter isn't available/usable for this language,
    signalling the caller to fall back to the text splitter."""
    try:
        from tree_sitter_languages import get_parser
    except ImportError:
        return None

    try:
        parser = get_parser(lang)
    except Exception:
        return None

    try:
        tree = parser.parse(bytes(content, "utf-8"))
    except Exception:
        return None

    definition_types = DEFINITION_NODE_TYPES.get(lang, set())
    if not definition_types:
        return None

    lines = content.splitlines()
    chunks: list[CodeChunk] = []

    def walk(node):
        if node.type in definition_types:
            start_line = node.start_point[0] + 1
            end_line = node.end_point[0] + 1
            snippet = "\n".join(lines[start_line - 1:end_line])
            if snippet.strip():
                chunks.append(CodeChunk(
                    file_path=path,
                    content=snippet,
                    start_line=start_line,
                    end_line=end_line,
                    language=lang,
                ))
            return  # don't descend into nested definitions to avoid duplication
        for child in node.children:
            walk(child)

    walk(tree.root_node)

    if not chunks:
        return None
    return chunks


def _fallback_chunks(path: str, content: str, lang: str | None) -> list[CodeChunk]:
    chunks: list[CodeChunk] = []
    docs = _FALLBACK_SPLITTER.create_documents([content])
    cursor = 0
    for doc in docs:
        text = doc.page_content
        start_line = content[:cursor].count("\n") + 1
        idx = content.find(text, cursor)
        if idx != -1:
            start_line = content[:idx].count("\n") + 1
            cursor = idx + len(text)
        end_line = start_line + text.count("\n")
        chunks.append(CodeChunk(
            file_path=path,
            content=text,
            start_line=start_line,
            end_line=end_line,
            language=lang or "text",
        ))
    return chunks


def chunk_file(path: str, content: str) -> list[CodeChunk]:
    if not content.strip():
        return []

    lang = _lang_for_path(path)
    if lang:
        ts_chunks = _try_tree_sitter_chunks(path, content, lang)
        if ts_chunks:
            return ts_chunks

    return _fallback_chunks(path, content, lang)


def chunk_files(files: list[dict]) -> list[CodeChunk]:
    all_chunks: list[CodeChunk] = []
    for f in files:
        all_chunks.extend(chunk_file(f["path"], f["content"]))
    return all_chunks
