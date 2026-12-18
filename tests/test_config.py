from pathlib import Path

from rawlake.core.config import Config, _repo_env_file


def test_config_ignores_variables_owned_by_other_services(tmp_path: Path) -> None:
    """The .env file is shared with Docker Compose, so unrelated keys must not break the app."""
    env_file = tmp_path / ".env"
    env_file.write_text(
        "RAWLAKE_DB_USER=rawlake\nPREFECT_UI_PORT=4200\nPREFECT_SERVER_UI_API_URL=http://localhost:4200/api\n",
        encoding="utf-8",
    )

    config = Config(_env_file=env_file)

    assert config.RAWLAKE_DB_USER == "rawlake"


def test_configs_dir_defaults_to_the_repository_directory() -> None:
    """The default only holds for a checkout; containers override it with RAWLAKE_CONFIGS_DIR."""
    configs_dir = Path(Config(_env_file=None).RAWLAKE_CONFIGS_DIR)

    assert (configs_dir / "products").is_dir()


def test_local_root_defaults_inside_the_repository(monkeypatch) -> None:
    """The default must not require root, and must not depend on the current working directory."""
    monkeypatch.delenv("RAWLAKE_LOCAL_ROOT", raising=False)
    local_root = Path(Config(_env_file=None).RAWLAKE_LOCAL_ROOT)

    assert local_root.is_absolute()
    assert local_root.name == "data"


def test_generic_db_variables_are_ignored(monkeypatch) -> None:
    """Hosts like Airflow may define DB_*; rawlake reads only RAWLAKE_*."""
    monkeypatch.setenv("DB_USER", "airflow")
    monkeypatch.delenv("RAWLAKE_DB_USER", raising=False)

    assert Config(_env_file=None).RAWLAKE_DB_USER == "rawlake"


def test_env_file_in_cwd_is_not_read(tmp_path: Path, monkeypatch) -> None:
    """A project importing rawlake must not have its own .env read by rawlake."""
    (tmp_path / ".env").write_text("RAWLAKE_DB_USER=from-cwd\n", encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("RAWLAKE_DB_USER", raising=False)

    assert Config().RAWLAKE_DB_USER != "from-cwd"


def test_repo_env_file_in_source_checkout(tmp_path: Path) -> None:
    (tmp_path / "src" / "rawlake").mkdir(parents=True)

    assert _repo_env_file(tmp_path) == tmp_path / ".env"


def test_repo_env_file_ignored_for_installed_package(tmp_path: Path) -> None:
    """Installed, the computed root is <env>/lib/python3.X: its .env is not ours."""
    lib = tmp_path / "lib" / "python3.12"
    lib.mkdir(parents=True)
    (lib / ".env").write_text("RAWLAKE_DB_USER=unexpected\n", encoding="utf-8")

    assert _repo_env_file(lib) is None


def test_current_checkout_uses_repo_env_file() -> None:
    root = Path(__file__).resolve().parents[1]

    assert Config.model_config["env_file"] == root / ".env"
