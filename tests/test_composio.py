from app.modules.generate.generate_prompts import composio_brief
from app.modules.generate.generate_tools import parse_toolkit

GITHUB_TOOLKIT = {
    "name": "GitHub",
    "slug": "github",
    "composio_managed_auth_schemes": ["OAUTH2"],
    "auth_guide_url": None,
    "auth_config_details": [
        {
            "name": "github_oauth",
            "mode": "OAUTH2",
            "fields": {
                "auth_config_creation": {
                    "required": [
                        {"name": "client_id", "displayName": "Client id", "user_visible": True},
                        {"name": "client_secret", "displayName": "Client secret", "user_visible": True},
                    ],
                    "optional": [
                        {"name": "oauth_redirect_uri", "displayName": "Redirect URI", "default": "https://backend.composio.dev/api/v1/auth-apps/add", "user_visible": True},
                        {"name": "scopes", "displayName": "Scopes", "default": "repo,user", "user_visible": True},
                    ],
                },
                "connected_account_initiation": {"required": [], "optional": []},
            },
            "deprecated_auth_provider_details": {
                "authorization_url": "https://github.com/login/oauth/authorize",
                "token_url": "https://github.com/login/oauth/access_token",
            },
        },
        {
            "name": "github_api_key",
            "mode": "API_KEY",
            "fields": {"auth_config_creation": {"required": [], "optional": []}, "connected_account_initiation": {"required": [{"name": "generic_api_key", "displayName": "API Key"}], "optional": []}},
        },
    ],
}


def test_parse_toolkit_reads_fields_redirect_and_managed_status():
    status = parse_toolkit(GITHUB_TOOLKIT)

    assert status.managed_oauth == "yes"
    assert status.checked_via == "api"
    assert status.source_url == "https://docs.composio.dev/toolkits/github"
    oauth, api_key = status.auth_schemes
    assert oauth.managed is True
    assert oauth.config_fields == ["Client id", "Client secret"]
    assert oauth.redirect_uri == "https://backend.composio.dev/api/v1/auth-apps/add"
    assert oauth.default_scopes == "repo,user"
    assert oauth.optional_fields == []
    assert api_key.managed is False
    assert api_key.connect_fields == ["API Key"]
    assert "Client id, Client secret" in status.detail


def test_parse_toolkit_without_oauth_is_not_oauth():
    data = {"name": "Acme", "slug": "acme", "composio_managed_auth_schemes": [], "auth_config_details": [{"mode": "API_KEY", "fields": {}}]}

    status = parse_toolkit(data)

    assert status.managed_oauth == "not_oauth"
    assert "API_KEY" in status.detail


def test_composio_brief_gives_the_agent_exact_values():
    brief = composio_brief(parse_toolkit(GITHUB_TOOLKIT))

    assert "auth config requires: Client id, Client secret" in brief
    assert "redirect URI: https://backend.composio.dev/api/v1/auth-apps/add" in brief
