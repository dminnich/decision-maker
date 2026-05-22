import base64

import httpx
import structlog

from app.config import Settings

logger = structlog.get_logger()


async def commit_results(filename: str, content: str, settings: Settings) -> str:
    forge = settings.git_forge_type.lower()
    if forge == "gitlab":
        return await _commit_gitlab(filename, content, settings)
    elif forge == "gitea":
        return await _commit_gitea(filename, content, settings)
    elif forge == "github":
        return await _commit_github(filename, content, settings)
    else:
        raise ValueError(f"Unsupported git forge type: {forge}")


async def _commit_gitlab(filename: str, content: str, settings: Settings) -> str:
    import urllib.parse
    encoded_repo = urllib.parse.quote(settings.git_repo, safe="")
    filepath = f"{settings.git_results_dir}{filename}"
    encoded_path = urllib.parse.quote(filepath, safe="")
    url = f"{settings.git_api_url}/projects/{encoded_repo}/repository/files/{encoded_path}"

    async with httpx.AsyncClient(timeout=30.0) as client:
        resp = await client.post(
            url,
            headers={"PRIVATE-TOKEN": settings.git_api_token},
            json={
                "branch": settings.git_branch,
                "content": content,
                "commit_message": f"Decision results: {filename}",
            },
        )
        resp.raise_for_status()

    file_url = f"{settings.git_api_url.replace('/api/v4', '')}/{settings.git_repo}/-/blob/{settings.git_branch}/{filepath}"
    logger.info("git_commit_success", forge="gitlab", file=filepath)
    return file_url


async def _commit_gitea(filename: str, content: str, settings: Settings) -> str:
    filepath = f"{settings.git_results_dir}{filename}"
    url = f"{settings.git_api_url}/repos/{settings.git_repo}/contents/{filepath}"
    encoded = base64.b64encode(content.encode()).decode()

    async with httpx.AsyncClient(timeout=30.0) as client:
        resp = await client.post(
            url,
            headers={"Authorization": f"token {settings.git_api_token}"},
            json={
                "content": encoded,
                "message": f"Decision results: {filename}",
                "branch": settings.git_branch,
            },
        )
        resp.raise_for_status()
        data = resp.json()

    file_url = data.get("content", {}).get("html_url", "")
    logger.info("git_commit_success", forge="gitea", file=filepath)
    return file_url


async def _commit_github(filename: str, content: str, settings: Settings) -> str:
    filepath = f"{settings.git_results_dir}{filename}"
    url = f"https://api.github.com/repos/{settings.git_repo}/contents/{filepath}"
    encoded = base64.b64encode(content.encode()).decode()

    async with httpx.AsyncClient(timeout=30.0) as client:
        resp = await client.put(
            url,
            headers={
                "Authorization": f"Bearer {settings.git_api_token}",
                "Accept": "application/vnd.github+json",
            },
            json={
                "message": f"Decision results: {filename}",
                "content": encoded,
                "branch": settings.git_branch,
            },
        )
        resp.raise_for_status()
        data = resp.json()

    file_url = data.get("content", {}).get("html_url", "")
    logger.info("git_commit_success", forge="github", file=filepath)
    return file_url
