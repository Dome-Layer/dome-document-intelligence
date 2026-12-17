"""The development sign-in bypass and the service key check."""

import asyncio

import pytest
from fastapi import HTTPException
from pydantic import ValidationError

from app.api import deps
from app.core.config import Settings

REQUIRED = {"supabase_url": "https://example.supabase.co", "supabase_service_role_key": "x"}


@pytest.mark.parametrize("environment", ["staging", "production"])
def test_bypass_is_refused_outside_development(environment):
    with pytest.raises(ValidationError, match="DEV_BYPASS_AUTH"):
        Settings(_env_file=None, environment=environment, dev_bypass_auth=True, **REQUIRED)


def test_bypass_is_allowed_in_development():
    assert Settings(_env_file=None, environment="development", dev_bypass_auth=True).dev_bypass_auth


@pytest.mark.parametrize("environment", ["staging", "production"])
def test_settings_load_without_the_bypass(environment):
    settings = Settings(_env_file=None, environment=environment, dev_bypass_auth=False, **REQUIRED)
    assert settings.environment == environment


@pytest.mark.parametrize("configured", ["", "right-key"])
def test_wrong_service_key_is_refused(monkeypatch, configured):
    monkeypatch.setattr(deps.settings, "agent_flow_service_key", configured)
    with pytest.raises(HTTPException) as refused:
        asyncio.run(deps.get_current_user(x_service_key="wrong-key", credentials=None))
    assert refused.value.status_code == 401


def test_right_service_key_is_accepted_without_a_user(monkeypatch):
    monkeypatch.setattr(deps.settings, "agent_flow_service_key", "right-key")
    assert asyncio.run(deps.get_current_user(x_service_key="right-key", credentials=None)) is None
