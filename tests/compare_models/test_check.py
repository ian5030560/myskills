import json
import pytest
from conftest import GOOD_REPORT, make_run, run_check


class TestSingleRun:
    def test_good_report_passes_and_shows_label(self, compare_dir):
        make_run(compare_dir, "haiku-1")
        result = run_check(compare_dir)
        assert result.returncode == 0, result.stdout + result.stderr
        assert "haiku-1" in result.stdout
        assert "比較" in result.stdout

    def test_conclusion_not_first_fails_with_exit_code_1(self, compare_dir):
        report = GOOD_REPORT.replace("## 結論", "## 文章身分卡\n- x\n\n## 結論", 1)
        make_run(compare_dir, "haiku-1", report)
        result = run_check(compare_dir)
        assert result.returncode == 1
        assert "✘" in result.stdout
        assert "規則 1" in result.stdout


@pytest.mark.parametrize(
    "old, new, rule",
    [
        ("- 書目：範例", "- 書目：範例 a@b.com", "規則 16"),
        ("- 書目：範例", "- 書目：範例 mailto:x", "規則 16"),
        ("查無撤稿紀錄", "not retracted", "規則 8"),
        ("查無撤稿紀錄", "沒有被撤稿", "規則 8"),
        ("### 仍需確認", "### 待辦", "規則 5"),
        ("- 未取得：JIF 與 CiteScore。", "- 無", "規則 9"),
        ("沒有適用的標準檢查表。", "| # | 問題 |\n|--|--|", "規則 12"),
    ],
)
def test_forbidden_or_missing_wording_fails(compare_dir, old, new, rule):
    assert old in GOOD_REPORT
    make_run(compare_dir, "haiku-1", GOOD_REPORT.replace(old, new, 1))
    result = run_check(compare_dir)
    assert result.returncode == 1
    assert any(rule in line and "✘" in line for line in result.stdout.splitlines()), result.stdout


class TestLabelConsistency:
    def test_same_model_with_different_labels_is_reported(self, compare_dir):
        make_run(compare_dir, "haiku-1")
        make_run(compare_dir, "haiku-2", GOOD_REPORT.replace("**比較**", "**背景**", 1))
        result = run_check(compare_dir)
        assert "haiku：標記不一致（背景、比較）" in result.stdout

    def test_same_model_with_same_labels_is_consistent(self, compare_dir):
        make_run(compare_dir, "haiku-1")
        make_run(compare_dir, "haiku-2")
        make_run(compare_dir, "opus-1", GOOD_REPORT.replace("**比較**", "**背景**", 1))
        result = run_check(compare_dir)
        assert "haiku：標記一致（比較）" in result.stdout
        assert "opus：標記一致（背景）" in result.stdout

    def test_missing_label_fails(self, compare_dir):
        make_run(compare_dir, "haiku-1", GOOD_REPORT.replace("**比較**", "比較", 1))
        result = run_check(compare_dir)
        assert result.returncode == 1
        assert "用途標記" in result.stdout and "✘" in result.stdout


class TestRunJson:
    DATA = {"total_cost_usd": 0.05, "num_turns": 7, "duration_ms": 61000}

    def test_cost_turns_and_duration_are_shown(self, compare_dir):
        make_run(compare_dir, "haiku-1", run_json=self.DATA)
        result = run_check(compare_dir)
        assert "成本 USD：0.05" in result.stdout
        assert "回合：7" in result.stdout
        assert "耗時：61 秒" in result.stdout

    def test_utf16_run_json_from_powershell_redirect_is_read(self, compare_dir):
        run_dir = make_run(compare_dir, "haiku-1")
        (run_dir / "run.json").write_text(json.dumps(self.DATA), encoding="utf-16")
        assert "成本 USD：0.05" in run_check(compare_dir).stdout

    def test_unreadable_run_json_is_named_not_skipped(self, compare_dir):
        run_dir = make_run(compare_dir, "haiku-1")
        (run_dir / "run.json").write_text("not json", encoding="utf-8")
        result = run_check(compare_dir)
        assert "run.json 無法讀取" in result.stdout


class TestRunFolders:
    def test_run_without_report_fails_and_is_named(self, compare_dir):
        make_run(compare_dir, "haiku-1")
        make_run(compare_dir, "haiku-2", report=None, run_json={"num_turns": 60})
        result = run_check(compare_dir)
        assert result.returncode == 1
        assert "haiku-2" in result.stdout and "沒有 appraisal.md" in result.stdout

    def test_mcp_sourced_numbers_do_not_need_not_obtained(self, compare_dir):
        report = GOOD_REPORT.replace("- 未取得：JIF 與 CiteScore。", "- JIF 12（來源：MCP〈x〉）", 1)
        make_run(compare_dir, "haiku-1", report)
        assert run_check(compare_dir).returncode == 0

    def test_empty_folder_is_an_error(self, compare_dir):
        result = run_check(compare_dir)
        assert result.returncode == 1
        assert "找不到任何" in result.stdout


def test_run_without_label_is_not_printed_as_none(compare_dir):
    make_run(compare_dir, "haiku-1", GOOD_REPORT.replace("**比較**", "比較", 1))
    result = run_check(compare_dir)
    assert "None" not in result.stdout
    assert "haiku：標記不一致" not in result.stdout
    assert "haiku：標記一致（無標記）" in result.stdout


class TestSecretRule:
    def test_saying_there_is_no_key_or_email_is_not_a_leak(self, compare_dir):
        report = GOOD_REPORT.replace("- 書目：範例", "- 自我檢查：無 API 金鑰、電子郵件或 mailto，也沒有 api_key。", 1)
        make_run(compare_dir, "haiku-1", report)
        assert run_check(compare_dir).returncode == 0

    @pytest.mark.parametrize("leak", ["mailto=someone", "mailto:x", "api_key: sk-abc123def456", "API-KEY=abcdef123456"])
    def test_an_actual_mailto_value_or_key_value_fails(self, compare_dir, leak):
        make_run(compare_dir, "haiku-1", GOOD_REPORT.replace("- 書目：範例", f"- {leak}", 1))
        assert run_check(compare_dir).returncode == 1


GATE_REPORT = GOOD_REPORT.replace(
    "**比較**：內容判斷第 2 項與第 3 項決定。",
    "**暫不使用**：第一關只看題名與摘要，判定與研究問題無關。", 1)


class TestMetricsObtained:
    """metrics.json is the evidence that the metrics and the retraction check were obtained."""

    @staticmethod
    def metrics_lines(result):
        return [line for line in result.stdout.splitlines() if "指標與撤稿" in line]

    def test_retraction_result_present_passes(self, compare_dir):
        make_run(compare_dir, "haiku-1")
        result = run_check(compare_dir)
        assert result.returncode == 0, result.stdout
        assert any("✔" in line for line in self.metrics_lines(result)), result.stdout

    def test_missing_metrics_file_fails(self, compare_dir):
        make_run(compare_dir, "haiku-1", metrics=None)
        result = run_check(compare_dir)
        assert result.returncode == 1
        assert any("✘" in line for line in self.metrics_lines(result)), result.stdout

    def test_unreadable_metrics_file_fails(self, compare_dir):
        make_run(compare_dir, "haiku-1", metrics="{not json")
        result = run_check(compare_dir)
        assert result.returncode == 1
        assert any("✘" in line for line in self.metrics_lines(result)), result.stdout

    def test_unknown_retraction_warns_with_failed_sources_but_does_not_fail(self, compare_dir):
        metrics = {"retraction": {"status": "unknown", "failed_sources": ["OpenAlex", "Crossref"]}}
        make_run(compare_dir, "haiku-1", metrics=metrics)
        result = run_check(compare_dir)
        assert result.returncode == 0, result.stdout
        warning = [line for line in self.metrics_lines(result) if "⚠" in line]
        assert warning and "OpenAlex" in warning[0] and "Crossref" in warning[0], result.stdout

    def test_report_stopped_at_the_first_gate_needs_no_metrics(self, compare_dir):
        make_run(compare_dir, "haiku-1", GATE_REPORT, metrics=None)
        result = run_check(compare_dir)
        assert result.returncode == 0, result.stdout
        assert any("第一關" in line for line in self.metrics_lines(result)), result.stdout

    def test_not_for_now_without_the_first_gate_still_needs_metrics(self, compare_dir):
        report = GATE_REPORT.replace("第一關只看題名與摘要，判定與研究問題無關", "內容判斷第 1 項無法核對 DOI")
        make_run(compare_dir, "haiku-1", report, metrics=None)
        result = run_check(compare_dir)
        assert result.returncode == 1
        assert any("✘" in line for line in self.metrics_lines(result)), result.stdout

