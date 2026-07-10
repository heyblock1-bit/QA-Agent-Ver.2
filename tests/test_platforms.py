"""Guards against platform-set drift across modules (see design: single source of truth)."""
from app import sheets, jira


def test_platforms_derived_from_alias_map():
    assert sheets.PLATFORMS == list(sheets.PLATFORM_ALIASES.keys())


def test_jira_platform_keys_match_canonical_platforms():
    # Adding a platform to sheets.PLATFORMS without a jira.PLATFORM_KEYS entry (or vice
    # versa) fails here instead of silently breaking ticket creation for that platform.
    assert set(jira.PLATFORM_KEYS) == set(sheets.PLATFORMS)
