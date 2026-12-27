import pytest
from pydantic import ValidationError

from app.core.config import Settings


@pytest.mark.parametrize("name,digest", [(" owner ", "b"), ("Reviewer", "a"), (" ", "b")])
def test_invalid_account_configuration(name, digest):
    with pytest.raises(ValidationError) as error:
        Settings(_env_file=None, access_accounts=[
            {"name": "Owner", "role": "admin", "digest": "a" * 64},
            {"name": name, "role": "reviewer", "digest": digest * 64},
        ])
    assert "a" * 64 not in str(error.value)


def test_valid_accounts():
    settings = Settings(_env_file=None, access_accounts=[
        {"name": "Owner", "role": "admin", "digest": "a" * 64},
        {"name": "Reviewer", "role": "reviewer", "digest": "b" * 64},
    ])
    assert len(settings.access_accounts) == 2


@pytest.mark.parametrize("scheme", ["postgres", "postgresql", "postgresql+psycopg"])
def test_managed_postgres(scheme):
    suffix = "db.invalid/test?application_name=report%20service"
    settings = Settings(_env_file=None, database_url=f"{scheme}://{suffix}")
    assert settings.database_url == "postgresql+psycopg://" + suffix


def test_shared_access_requires_named_admin_and_explicit_origins():
    config = Settings(_env_file=None, app_env="staging", access_accounts=[],
                      local_docker_dashboard=False, cors_origins=["https://dashboard.example"])
    with pytest.raises(ValueError):
        config.check_shared_access()
    from app.core.config import AccessAccount

    config.access_accounts = [AccessAccount(name="Owner", role="admin", digest="a" * 64)]
    config.check_shared_access()
    config.local_docker_dashboard = True
    with pytest.raises(ValueError):
        config.check_shared_access()
    config.local_docker_dashboard = False
    for url in ["*", "http://example.org", "https://*.example.org", "https://a:b@host",
                "https://example.org/x", "https://host:bad"]:
        config.cors_origins = [url]
        with pytest.raises(ValueError):
            config.check_shared_access()
