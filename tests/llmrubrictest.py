from pathlib import Path

from tests.promptfoo_test_utils import load_dotenv, run_promptfoo_eval


ROOT_DIR = Path(__file__).resolve().parents[1]
LLM_RUBRIC_DIR = ROOT_DIR / "testdata" / "llm-rubric"
PROMPTFOO_RUNNER = ROOT_DIR / "scripts" / "promptfoo-runner.mjs"
DOTENV_PATH = ROOT_DIR / ".env"


def _run_llm_rubric_eval(config_name: str) -> None:
    config_path = LLM_RUBRIC_DIR / config_name
    run_promptfoo_eval(
        root_dir=ROOT_DIR,
        promptfoo_runner=PROMPTFOO_RUNNER,
        config_path=config_path,
        required_env_vars=("HF_SPACE_URL", "HF_TOKEN", "OPENAI_API_KEY"),
    )


load_dotenv(DOTENV_PATH)


def test_llm_rubric01_yaml() -> None:
    _run_llm_rubric_eval("llm-rubric01.yaml")


def test_llm_rubric02_yaml() -> None:
    _run_llm_rubric_eval("llm-rubric02.yaml")


def test_llm_rubric03_yaml() -> None:
    _run_llm_rubric_eval("llm-rubric03.yaml")
