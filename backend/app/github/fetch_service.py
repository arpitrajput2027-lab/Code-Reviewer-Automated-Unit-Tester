"""
Recursively fetches all relevant file contents from a repo's default branch
using the GitHub Contents API (via PyGithub), with filtering and rate-limit
backoff.
"""
import base64
import time
from pathlib import PurePosixPath

from github import Github, Auth
from github.GithubException import RateLimitExceededException, GithubException

from app.core.config import get_settings

settings = get_settings()


def _should_skip(path: str, size: int) -> bool:
    p = PurePosixPath(path)

    if any(part in settings.IGNORED_DIRS for part in p.parts):
        return True
    if p.name in settings.IGNORED_FILENAMES:
        return True
    if p.suffix.lower() in settings.IGNORED_EXTENSIONS:
        return True
    if size > settings.MAX_FILE_SIZE_BYTES:
        return True
    return False


def _get_with_backoff(repo, path: str, ref: str, max_retries: int = 5):
    delay = 2
    for attempt in range(max_retries):
        try:
            return repo.get_contents(path, ref=ref)
        except RateLimitExceededException:
            time.sleep(delay)
            delay *= 2
        except GithubException as e:
            if e.status in (403,) and attempt < max_retries - 1:
                time.sleep(delay)
                delay *= 2
                continue
            raise
    raise RuntimeError(f"Exceeded retries fetching {path} due to rate limiting")


def fetch_repo_files(access_token: str, full_name: str, branch: str) -> list[dict]:
    """
    Returns a list of {path, content, language_hint, size} for every text file
    in the repo that survives filtering. `content` is decoded UTF-8 text
    (binary/undecodable files are skipped).
    """
    gh = Github(auth=Auth.Token(access_token))
    repo = gh.get_repo(full_name)

    files: list[dict] = []
    stack = [""]

    while stack:
        dir_path = stack.pop()
        contents = _get_with_backoff(repo, dir_path or "", branch)
        if not isinstance(contents, list):
            contents = [contents]

        for item in contents:
            if item.type == "dir":
                if item.name in settings.IGNORED_DIRS:
                    continue
                stack.append(item.path)
                continue

            if _should_skip(item.path, item.size or 0):
                continue

            try:
                file_obj = _get_with_backoff(repo, item.path, branch)
                raw = base64.b64decode(file_obj.content)
                text = raw.decode("utf-8")
            except (UnicodeDecodeError, ValueError):
                continue  # binary or undecodable, skip
            except GithubException:
                continue  # transient fetch failure for this single file, skip it

            files.append({
                "path": item.path,
                "content": text,
                "size": item.size,
            })

    return files
