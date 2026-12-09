from pathlib import Path


def repo_root() -> Path:
    return Path(__file__).resolve().parents[1]


def prompts_dir() -> Path:
    return repo_root() / "prompts"


def schema_dir() -> Path:
    return repo_root() / "schema"


def taxonomy_path() -> Path:
    return repo_root() / "templates" / "taxonomy.yaml"
