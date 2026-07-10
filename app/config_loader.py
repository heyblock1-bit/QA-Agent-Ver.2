import os
import re


def update_config_value(path, key, value):
    """Set `key: value` in a config.md, replacing an existing line or appending a new one.

    Preserves the rest of the file (comments, blank lines, section headers).
    """
    with open(path, "r") as f:
        content = f.read()
    pattern = rf"^{re.escape(key)}\s*:[^\n]*"
    new_line = f"{key}: {value}"
    if re.search(pattern, content, flags=re.MULTILINE):
        content = re.sub(pattern, new_line, content, flags=re.MULTILINE)
    else:
        content = content.rstrip("\n") + f"\n{new_line}\n"
    with open(path, "w") as f:
        f.write(content)


def load_config(path):
    config = {}
    with open(path, "r") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            if ":" in line:
                key, _, value = line.partition(":")
                value = value.split("#")[0].strip()  # strip inline comment
                config[key.strip()] = value
    return config


# Sensitive config keys sourced from environment variables (.env) instead of the committed
# config.md. Keeps secrets out of the repo while config.md stays shareable.
_ENV_OVERRIDES = {"test_account_pwd": "TEST_ACCOUNT_PWD"}


def load_feature_config(features_dir, feature):
    """Load a feature's config.md, overlaying sensitive values from environment variables."""
    config = load_config(feature_config_path(features_dir, feature))
    for key, env_var in _ENV_OVERRIDES.items():
        val = os.getenv(env_var)
        if val:
            config[key] = val
    return config


def feature_config_path(features_dir, feature):
    return os.path.join(features_dir, feature, "config.md")


def feature_spec_path(features_dir, feature):
    return os.path.join(features_dir, feature, "spec.md")


def _feature_added_time(features_dir, name):
    """Best-effort 'added' timestamp for a feature: folder creation time
    (st_birthtime on macOS) with mtime fallback."""
    st = os.stat(os.path.join(features_dir, name))
    return getattr(st, "st_birthtime", None) or st.st_mtime


def list_features(features_dir):
    """Feature slugs, most recently ADDED first (newest feature at the top of the dropdown)."""
    if not os.path.isdir(features_dir):
        return []
    names = []
    for name in os.listdir(features_dir):
        if os.path.isfile(feature_config_path(features_dir, name)):
            names.append(name)
    return sorted(names, key=lambda n: _feature_added_time(features_dir, n), reverse=True)
