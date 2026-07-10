import os
from app.config_loader import load_config, list_features, feature_config_path, load_feature_config


def test_load_config_parses_key_value_and_strips_inline_comments(tmp_path):
    cfg = tmp_path / "config.md"
    cfg.write_text(
        "# header comment\n"
        "release_version: 3.28.1   # inline comment\n"
        "squad_name: GrowthProduct\n"
        "\n"
        "empty_line_ignored\n"
    )
    result = load_config(str(cfg))
    assert result["release_version"] == "3.28.1"
    assert result["squad_name"] == "GrowthProduct"
    assert "empty_line_ignored" not in result


def test_list_features_returns_only_dirs_with_config(tmp_path):
    (tmp_path / "feat-a").mkdir()
    (tmp_path / "feat-a" / "config.md").write_text("squad_name: X\n")
    (tmp_path / "feat-b").mkdir()  # no config.md
    assert list_features(str(tmp_path)) == ["feat-a"]


def test_feature_config_path_joins_correctly(tmp_path):
    p = feature_config_path(str(tmp_path), "feat-a")
    assert p == os.path.join(str(tmp_path), "feat-a", "config.md")


def test_load_feature_config_overrides_pwd_from_env(tmp_path, monkeypatch):
    (tmp_path / "feat").mkdir()
    (tmp_path / "feat" / "config.md").write_text("test_account_pwd: CHANGEME\nsquad_name: GP\n")
    monkeypatch.setenv("TEST_ACCOUNT_PWD", "real-secret")
    cfg = load_feature_config(str(tmp_path), "feat")
    assert cfg["test_account_pwd"] == "real-secret"  # env overrides the placeholder
    assert cfg["squad_name"] == "GP"                  # non-secret keys untouched


def test_load_feature_config_keeps_file_value_when_env_absent(tmp_path, monkeypatch):
    monkeypatch.delenv("TEST_ACCOUNT_PWD", raising=False)
    (tmp_path / "feat").mkdir()
    (tmp_path / "feat" / "config.md").write_text("test_account_pwd: CHANGEME\n")
    cfg = load_feature_config(str(tmp_path), "feat")
    assert cfg["test_account_pwd"] == "CHANGEME"
