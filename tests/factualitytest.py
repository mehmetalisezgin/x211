from pathlib import Path

from tests.promptfoo_test_utils import load_dotenv, run_promptfoo_eval


ROOT_DIR = Path(__file__).resolve().parents[1]
FACTUALITY_DIR = ROOT_DIR / "testdata" / "factuality"
PROMPTFOO_RUNNER = ROOT_DIR / "scripts" / "promptfoo-runner.mjs"
DOTENV_PATH = ROOT_DIR / ".env"


def _run_factuality_eval(config_name: str) -> None:
    config_path = FACTUALITY_DIR / config_name
    run_promptfoo_eval(
        root_dir=ROOT_DIR,
        promptfoo_runner=PROMPTFOO_RUNNER,
        config_path=config_path,
        required_env_vars=("HF_SPACE_URL", "HF_TOKEN"),
    )


load_dotenv(DOTENV_PATH)


def test_factuality01_yaml() -> None:
    _run_factuality_eval("factuality01.yaml")


def test_factuality02_yaml() -> None:
    _run_factuality_eval("factuality02.yaml")
