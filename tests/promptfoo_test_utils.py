import json
import os
import re
import subprocess
import time
from datetime import UTC, datetime
from pathlib import Path

import pytest


ANSI_ESCAPE_RE = re.compile(r"\x1B\[[0-?]*[ -/]*[@-~]")
TOTAL_TOKENS_RE = re.compile(r"Total Tokens:\s*([\d,]+)")
EVAL_ID_RE = re.compile(r"Eval complete \(ID:\s*([^)]+)\)")
STARTING_EVAL_ID_RE = re.compile(r"Starting evaluation\s+([^\s]+)")
PASSED_RE = re.compile(r"(\d+)\s+passed")
FAILED_RE = re.compile(r"(\d+)\s+failed")
RUNNING_CASES_RE = re.compile(r"Running\s+(\d+)\s+test cases")


def load_dotenv(dotenv_path: Path) -> None:
    if not dotenv_path.exists():
        return

    for raw_line in dotenv_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue

        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip())


def run_promptfoo_eval(
    *,
    root_dir: Path,
    promptfoo_runner: Path,
    config_path: Path,
    required_env_vars: tuple[str, ...],
) -> None:
    if not config_path.exists():
        pytest.fail(f"Config file not found: {config_path}")

    missing_env_vars = [name for name in required_env_vars if not os.getenv(name)]
    if missing_env_vars:
        pytest.skip(f"Missing env vars: {', '.join(missing_env_vars)}")

    env = os.environ.copy()
    env.pop("NO_COLOR", None)
    env.setdefault("FORCE_COLOR", "1")
    env.setdefault("CLICOLOR_FORCE", "1")
    env.setdefault("TERM", "xterm-256color")

    build_judges_script = root_dir / "scripts" / "build-judges.mjs"
    if build_judges_script.exists():
        build_result = subprocess.run(
            ["node", str(build_judges_script)],
            cwd=root_dir,
            capture_output=True,
            text=True,
            env=env,
        )
        if build_result.returncode != 0:
            pytest.fail(
                "Judge build failed\n"
                f"STDOUT:\n{build_result.stdout}\nSTDERR:\n{build_result.stderr}"
            )

    started_at = datetime.now(UTC)
    started_monotonic = time.perf_counter()
    result = subprocess.run(
        [
            "node",
            str(promptfoo_runner),
            "eval",
            "-c",
            str(config_path),
        ],
        cwd=root_dir,
        capture_output=True,
        text=True,
        env=env,
    )
    duration_seconds = round(time.perf_counter() - started_monotonic, 2)

    _write_report(
        root_dir=root_dir,
        config_path=config_path,
        started_at=started_at,
        duration_seconds=duration_seconds,
        result=result,
    )

    if result.returncode != 0:
        pytest.fail(
            "Promptfoo eval failed for "
            f"{config_path.name}\nSTDOUT:\n{result.stdout}\nSTDERR:\n{result.stderr}"
        )


def _strip_ansi(text: str) -> str:
    return ANSI_ESCAPE_RE.sub("", text)


def _match_int(pattern: re.Pattern[str], text: str) -> int | None:
    match = pattern.search(text)
    if not match:
        return None
    return int(match.group(1).replace(",", ""))


def _match_text(pattern: re.Pattern[str], text: str) -> str | None:
    match = pattern.search(text)
    if not match:
        return None
    return match.group(1).strip()


def _build_report_payload(
    *,
    config_path: Path,
    started_at: datetime,
    duration_seconds: float,
    result: subprocess.CompletedProcess[str],
) -> dict:
    combined_output = "\n".join(part for part in (result.stdout, result.stderr) if part)
    plain_output = _strip_ansi(combined_output)

    passed = _match_int(PASSED_RE, plain_output) or 0
    failed = _match_int(FAILED_RE, plain_output) or 0
    total_cases = _match_int(RUNNING_CASES_RE, plain_output)
    if total_cases is None:
        total_cases = passed + failed
    total_tokens = _match_int(TOTAL_TOKENS_RE, plain_output)
    eval_id = _match_text(EVAL_ID_RE, plain_output) or _match_text(STARTING_EVAL_ID_RE, plain_output)

    return {
        "test_name": config_path.stem,
        "config_path": str(config_path),
        "status": "passed" if result.returncode == 0 else "failed",
        "passed_tests": passed,
        "failed_tests": failed,
        "total_tests": total_cases,
        "total_tokens": total_tokens,
        "duration_seconds": duration_seconds,
        "return_code": result.returncode,
        "eval_id": eval_id,
        "started_at_utc": started_at.isoformat(),
        "report_generated_at_utc": datetime.now(UTC).isoformat(),
    }


def _write_report(
    *,
    root_dir: Path,
    config_path: Path,
    started_at: datetime,
    duration_seconds: float,
    result: subprocess.CompletedProcess[str],
) -> None:
    reports_dir = root_dir / "reports"
    reports_dir.mkdir(exist_ok=True)

    payload = _build_report_payload(
        config_path=config_path,
        started_at=started_at,
        duration_seconds=duration_seconds,
        result=result,
    )

    report_stem = config_path.stem
    json_report_path = reports_dir / f"{report_stem}.json"
    markdown_report_path = reports_dir / f"{report_stem}.md"

    json_report_path.write_text(
        json.dumps(payload, indent=2, ensure_ascii=True) + "\n",
        encoding="utf-8",
    )

    markdown_report = "\n".join(
        [
            f"# {payload['test_name']}",
            "",
            f"- Status: {payload['status']}",
            f"- Passed: {payload['passed_tests']}",
            f"- Failed: {payload['failed_tests']}",
            f"- Total: {payload['total_tests']}",
            f"- Total tokens: {payload['total_tokens']}",
            f"- Duration (seconds): {payload['duration_seconds']}",
            f"- Eval ID: {payload['eval_id']}",
            f"- Config: `{payload['config_path']}`",
            f"- Started at (UTC): {payload['started_at_utc']}",
            f"- Report generated at (UTC): {payload['report_generated_at_utc']}",
            "",
        ]
    )
    markdown_report_path.write_text(markdown_report, encoding="utf-8")
