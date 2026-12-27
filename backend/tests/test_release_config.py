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
