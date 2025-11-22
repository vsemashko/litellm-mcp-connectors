"""Configuration management for MCP connectors."""

import os
from typing import Optional
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field
import yaml
import json


class Settings(BaseSettings):
    """Application settings."""

    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", case_sensitive=False
    )

    # LiteLLM settings
    litellm_master_key: str = Field(default="", env="LITELLM_MASTER_KEY")
    database_url: str = Field(default="", env="DATABASE_URL")

    # Jira settings
    jira_url: str = Field(default="", env="JIRA_URL")
    jira_oauth_client_id: str = Field(default="", env="JIRA_OAUTH_CLIENT_ID")
    jira_oauth_client_secret: str = Field(default="", env="JIRA_OAUTH_CLIENT_SECRET")
    jira_token_url: str = Field(
        default="https://auth.atlassian.com/oauth/token", env="JIRA_TOKEN_URL"
    )

    # Notion settings
    notion_oauth_client_id: str = Field(default="", env="NOTION_OAUTH_CLIENT_ID")
    notion_oauth_client_secret: str = Field(default="", env="NOTION_OAUTH_CLIENT_SECRET")
    notion_token_url: str = Field(
        default="https://api.notion.com/v1/oauth/token", env="NOTION_TOKEN_URL"
    )

    # GitLab settings
    gitlab_url: str = Field(default="https://gitlab.com", env="GITLAB_URL")
    gitlab_oauth_client_id: str = Field(default="", env="GITLAB_OAUTH_CLIENT_ID")
    gitlab_oauth_client_secret: str = Field(default="", env="GITLAB_OAUTH_CLIENT_SECRET")
    gitlab_token_url: str = Field(
        default="https://gitlab.com/oauth/token", env="GITLAB_TOKEN_URL"
    )

    # Slack settings
    slack_oauth_client_id: str = Field(default="", env="SLACK_OAUTH_CLIENT_ID")
    slack_oauth_client_secret: str = Field(default="", env="SLACK_OAUTH_CLIENT_SECRET")
    slack_token_url: str = Field(
        default="https://slack.com/api/oauth.v2.access", env="SLACK_TOKEN_URL"
    )

    # General settings
    log_level: str = Field(default="INFO", env="LOG_LEVEL")
    json_logs: bool = Field(default=False, env="JSON_LOGS")
    environment: str = Field(default="development", env="ENVIRONMENT")

    # LLM API Keys (for LiteLLM proxy)
    openai_api_key: Optional[str] = Field(default=None, env="OPENAI_API_KEY")
    anthropic_api_key: Optional[str] = Field(default=None, env="ANTHROPIC_API_KEY")


def load_config(config_path: str) -> dict:
    """Load configuration from YAML or JSON file.

    Args:
        config_path: Path to configuration file

    Returns:
        Configuration dictionary

    Raises:
        FileNotFoundError: If config file doesn't exist
        ValueError: If file format is unsupported
    """
    if not os.path.exists(config_path):
        raise FileNotFoundError(f"Configuration file not found: {config_path}")

    with open(config_path, "r") as f:
        if config_path.endswith(".yaml") or config_path.endswith(".yml"):
            return yaml.safe_load(f)
        elif config_path.endswith(".json"):
            return json.load(f)
        else:
            raise ValueError(f"Unsupported configuration file format: {config_path}")
