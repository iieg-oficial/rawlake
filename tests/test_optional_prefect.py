import subprocess
import sys

# Block prefect in a fresh interpreter, as if the extra were not installed.
_CODE = """
import sys
sys.modules["prefect"] = None
import rawlake.services.ingestion_service
from rawlake.cli.app import cli
"""


def test_core_and_cli_import_without_prefect():
    result = subprocess.run([sys.executable, "-c", _CODE], capture_output=True, text=True)
    assert result.returncode == 0, result.stderr


def test_ingest_run_without_prefect_explains_extra():
    code = _CODE + "cli(['ingest', 'run', '--dataset', 'x'])\n"
    result = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True)
    assert result.returncode != 0
    assert "rawlake[prefect]" in result.stderr


def test_ingest_run_other_missing_module_is_not_blamed_on_prefect():
    code = (
        "import sys\n"
        "sys.modules['rawlake.flows.ingestion_flow'] = None\n"
        "from rawlake.cli.app import cli\n"
        "cli(['ingest', 'run', '--dataset', 'x'])\n"
    )
    result = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True)
    assert result.returncode != 0
    assert "ModuleNotFoundError" in result.stderr
    assert "rawlake[prefect]" not in result.stderr
