from pathlib import Path

from tests.promptfoo_test_utils import load_dotenv, run_promptfoo_eval


ROOT_DIR = Path(__file__).resolve().parents[1]
ANSWER_RELEVANCE_DIR = ROOT_DIR / "testdata" / "answer-relevance"
PROMPTFOO_RUNNER = ROOT_DIR / "scripts" / "promptfoo-runner.mjs"
DOTENV_PATH = ROOT_DIR / ".env"


def _run_answer_relevance_eval(config_name: str) -> None:
    config_path = ANSWER_RELEVANCE_DIR / config_name
    run_promptfoo_eval(
        root_dir=ROOT_DIR,
        promptfoo_runner=PROMPTFOO_RUNNER,
        config_path=config_path,
        required_env_vars=("HF_SPACE_URL", "HF_TOKEN", "OPENAI_API_KEY"),
    )


load_dotenv(DOTENV_PATH)


def test_answer_relevance01_yaml() -> None:
    _run_answer_relevance_eval("answer-relevance01.yaml")


def test_answer_relevance02_yaml() -> None:
    _run_answer_relevance_eval("answer-relevance02.yaml")
