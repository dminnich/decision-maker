from unittest.mock import AsyncMock, patch

import pytest

from app.config import Settings
from app.git_service import commit_results


@pytest.fixture
def git_settings():
    return Settings(
        secret_key="test", admin_api_token="test",
        git_forge_type="gitlab",
        git_api_url="https://gitlab.example.com/api/v4",
        git_api_token="glpat-test",
        git_repo="group/project",
        git_branch="main",
        git_results_dir="decisions/",
        _env_file=None,
    )


async def test_commit_gitlab(git_settings):
    git_settings.git_forge_type = "gitlab"
    mock_resp = AsyncMock()
    mock_resp.raise_for_status = lambda: None

    with patch("app.git_service.httpx.AsyncClient") as mock_client_cls:
        mock_client = AsyncMock()
        mock_client.post.return_value = mock_resp
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=False)
        mock_client_cls.return_value = mock_client

        url = await commit_results("test.md", "# Results", git_settings)
        assert "gitlab.example.com" in url
        mock_client.post.assert_called_once()


async def test_commit_github(git_settings):
    git_settings.git_forge_type = "github"
    git_settings.git_repo = "org/repo"
    mock_resp = AsyncMock()
    mock_resp.raise_for_status = lambda: None
    mock_resp.json = lambda: {"content": {"html_url": "https://github.com/org/repo/blob/main/test.md"}}

    with patch("app.git_service.httpx.AsyncClient") as mock_client_cls:
        mock_client = AsyncMock()
        mock_client.put.return_value = mock_resp
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=False)
        mock_client_cls.return_value = mock_client

        url = await commit_results("test.md", "# Results", git_settings)
        assert "github.com" in url


async def test_commit_gitea(git_settings):
    git_settings.git_forge_type = "gitea"
    git_settings.git_api_url = "https://gitea.example.com/api/v1"
    mock_resp = AsyncMock()
    mock_resp.raise_for_status = lambda: None
    mock_resp.json = lambda: {"content": {"html_url": "https://gitea.example.com/file"}}

    with patch("app.git_service.httpx.AsyncClient") as mock_client_cls:
        mock_client = AsyncMock()
        mock_client.post.return_value = mock_resp
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=False)
        mock_client_cls.return_value = mock_client

        url = await commit_results("test.md", "# Results", git_settings)
        assert url != ""


async def test_unsupported_forge(git_settings):
    git_settings.git_forge_type = "bitbucket"
    with pytest.raises(ValueError, match="Unsupported"):
        await commit_results("test.md", "# Results", git_settings)
