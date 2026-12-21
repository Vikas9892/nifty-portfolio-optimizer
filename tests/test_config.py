import pytest
from pydantic import ValidationError

from backend.app.core.config import Settings


@pytest.mark.parametrize(
    "secret",
    ["", "change-me-generate-a-real-secret-before-deploying", "REPLACE_WITH_GENERATED_SECRET"],
)
def test_production_rejects_placeholder_secret(secret):
    with pytest.raises(ValidationError):
        Settings(environment="production", jwt_secret_key=secret)


def test_production_accepts_real_secret():
    assert Settings(environment="production", jwt_secret_key="x" * 64).is_production


def test_development_allows_placeholder():
    Settings(environment="development", jwt_secret_key="dev-secret-change-in-production")
