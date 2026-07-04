"""
Thin wrapper around PyGithub for the operations this app needs:
listing a user's public repos, and getting repo metadata.
"""
from github import Github, Auth
from github.GithubException import GithubException


def get_client(access_token: str) -> Github:
    return Github(auth=Auth.Token(access_token))


def list_public_repos(access_token: str) -> list[dict]:
    """Lists the authenticated user's public, non-fork-preferred repos."""
    gh = get_client(access_token)
    user = gh.get_user()
    repos = []
    for repo in user.get_repos(type="owner", sort="updated"):
        if repo.private:
            continue
        repos.append({
            "full_name": repo.full_name,
            "description": repo.description,
            "default_branch": repo.default_branch,
            "stargazers_count": repo.stargazers_count,
            "language": repo.language,
            "updated_at": repo.updated_at.isoformat() if repo.updated_at else None,
        })
    return repos


def get_repo_head_sha(access_token: str, full_name: str, branch: str) -> str:
    gh = get_client(access_token)
    repo = gh.get_repo(full_name)
    branch_obj = repo.get_branch(branch)
    return branch_obj.commit.sha


def repo_exists_and_public(access_token: str, full_name: str) -> bool:
    gh = get_client(access_token)
    try:
        repo = gh.get_repo(full_name)
        return not repo.private
    except GithubException:
        return False
