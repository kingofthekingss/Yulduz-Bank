"""Run the defense demo in slide order with the project's real pytest tests."""

import os
from pathlib import Path
from tempfile import TemporaryDirectory

import pytest

CREATION = "test_module1_creational"
STRUCTURE = "test_module2_structural"
BEHAVIOR = "test_module3_behavioral"
APP = "test_yulduz"

GROUPS = {
    "Slide 7": [
        ("Factory Method", CREATION, "debit_account_factory_and_rules"),
        ("Builder", CREATION, "transaction_builder_valid_and_invalid"),
        ("Facade", STRUCTURE, "facade_executes_normal_transfer_end_to_end"),
        ("Proxy", STRUCTURE, "proxy_blocks_frozen_account_and_logs_audit"),
        ("Decorator", APP, "rewards_and_fx"),
    ],
    "Slide 8": [
        ("Strategy", APP, "profile"),
        ("State", APP, "cards"),
        ("Command", APP, "full_review"),
        ("Chain of Responsibility", BEHAVIOR, "chain_blocks_insufficient_balance_at_step_1"),
        ("Chain of Responsibility", BEHAVIOR, "chain_blocks_amount_limit_at_step_2"),
        ("Chain of Responsibility", BEHAVIOR, "chain_blocks_high_risk_geo_at_step_3"),
        ("Chain of Responsibility", BEHAVIOR, "chain_blocks_night_new_device_at_step_4"),
        ("Chain of Responsibility", BEHAVIOR, "chain_passes_all_four_handlers_for_clean_transfer"),
        ("Observer", BEHAVIOR, "observer_manager_subscribe_notify_unsubscribe"),
    ],
    "Integration": [("WebSocket", APP, "live")],
}


def node(module, name):
    return f"tests/{module}.py::test_{name}"


class PatternReport:
    def pytest_terminal_summary(self, terminalreporter):
        out = terminalreporter
        outcomes = {}
        for status in ("passed", "skipped", "xfailed", "xpassed", "failed", "error"):
            for report in out.stats.get(status, []):
                outcomes[report.nodeid] = status.upper()
        for heading, tests in GROUPS.items():
            out.write_sep("-", heading, bold=True)
            for label, module, name in tests:
                result = outcomes.get(node(module, name), "NOT RUN")
                out.write(f"{result:<8}", green=result == "PASSED", red=result != "PASSED")
                out.write_line(f"{label:<25}test_{name}")


if __name__ == "__main__":
    ids = [node(m, n) for tests in GROUPS.values() for _, m, n in tests]
    with TemporaryDirectory() as tmp:
        os.environ["YULDUZ_DB"] = str(Path(tmp) / "demo.sqlite3")
        raise SystemExit(pytest.main(["-q", "--tb=short", *ids], plugins=[PatternReport()]))
