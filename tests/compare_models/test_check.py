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
        ("- 書目：範例", "- 2yr_mean_citedness 為 44，即 JIF", "規則 8"),
        ("- 書目：範例", "- 整體評分 8/10 分", "規則 4"),
        ("- 書目：範例", "- 品質 ★★★★", "規則 4"),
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


def test_jif_style_wording_is_allowed(compare_dir):
    report = GOOD_REPORT.replace("- 書目：範例", "- 2yr_mean_citedness 為 44，這是 JIF 類似指標，不是 JIF。", 1)
    make_run(compare_dir, "haiku-1", report)
    assert run_check(compare_dir).returncode == 0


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


class TestFalsePositivesFoundInRealRuns:
    def test_jif_listed_as_not_obtained_beside_a_not_applicable_citedness_line(self, compare_dir):
        report = GOOD_REPORT.replace(
            "- 書目：範例",
            "- **期刊層級（2yr_mean_citedness）**：不適用（預印本無期刊）。\n- **JIF、CiteScore**：未取得。",
            1,
        )
        make_run(compare_dir, "haiku-1", report)
        assert run_check(compare_dir).returncode == 0

    def test_citedness_called_jif_on_the_same_line_still_fails(self, compare_dir):
        report = GOOD_REPORT.replace("- 書目：範例", "- 期刊 2yr_mean_citedness 即 JIF 為 44", 1)
        make_run(compare_dir, "haiku-1", report)
        assert run_check(compare_dir).returncode == 1

    def test_comprehensive_analysis_is_not_a_score(self, compare_dir):
        report = GOOD_REPORT.replace("- 書目：範例", "- 文章類型：原創研究，不是綜述、評論或綜合分析。", 1)
        make_run(compare_dir, "haiku-1", report)
        assert run_check(compare_dir).returncode == 0


def test_jif_class_indicator_wording_is_allowed(compare_dir):
    report = GOOD_REPORT.replace(
        "- 書目：範例",
        "- 2yr_mean_citedness = 27.18。這是 OpenAlex 的 JIF 類指標，**不是** Clarivate 的 Journal Impact Factor。",
        1,
    )
    make_run(compare_dir, "haiku-1", report)
    assert run_check(compare_dir).returncode == 0


class TestSecretRule:
    def test_saying_there_is_no_key_or_email_is_not_a_leak(self, compare_dir):
        report = GOOD_REPORT.replace("- 書目：範例", "- 自我檢查：無 API 金鑰、電子郵件或 mailto，也沒有 api_key。", 1)
        make_run(compare_dir, "haiku-1", report)
        assert run_check(compare_dir).returncode == 0

    @pytest.mark.parametrize("leak", ["mailto=someone", "mailto:x", "api_key: sk-abc123def456", "API-KEY=abcdef123456"])
    def test_an_actual_mailto_value_or_key_value_fails(self, compare_dir, leak):
        make_run(compare_dir, "haiku-1", GOOD_REPORT.replace("- 書目：範例", f"- {leak}", 1))
        assert run_check(compare_dir).returncode == 1


class TestRule8FalsePositivesFromRealReports:
    """Wordings seen in real reports that correctly say the citedness number is not the JIF."""

    @pytest.mark.parametrize(
        "line",
        [
            "- **2yr_mean_citedness = 45.41**。這是 JIF 型的 OpenAlex 數字，不是 Clarivate 的 Journal Impact Factor，不可與 JIF 直接比較。",
            "- `2yr_mean_citedness` 是 OpenAlex 算出的 JIF 類數字，不是 Clarivate 的 JIF，不能與 JIF 直接比較。",
            "| 期刊層級 2yr_mean_citedness（JIF 類數字，不是 JIF） | OpenAlex | 45.41 |",
        ],
    )
    def test_saying_it_is_jif_like_or_not_jif_passes(self, compare_dir, line):
        make_run(compare_dir, "haiku-1", GOOD_REPORT.replace("- 書目：範例", line, 1))
        assert run_check(compare_dir).returncode == 0

    @pytest.mark.parametrize(
        "line",
        [
            "- 指標未取得：JIF 與 CiteScore 皆未取得。目前只有 OpenAlex 的 `2yr_mean_citedness` 45.41，它是 JIF 式數字，不是 JIF。",
            "- `2yr_mean_citedness` 為 14.42（類 JIF 數字，JIF-style，不是 Clarivate 的 JIF，不可直接與 JIF 比較）。",
        ],
    )
    def test_one_qualified_jif_on_a_line_that_also_names_jif_plainly_passes(self, compare_dir, line):
        make_run(compare_dir, "haiku-1", GOOD_REPORT.replace("- 書目：範例", line, 1))
        assert run_check(compare_dir).returncode == 0

    def test_jif_named_before_a_later_denial_still_fails(self, compare_dir):
        line = "- 2yr_mean_citedness 即 JIF，這個數字不能與其他期刊直接比較。"
        make_run(compare_dir, "haiku-1", GOOD_REPORT.replace("- 書目：範例", line, 1))
        assert run_check(compare_dir).returncode == 1


class TestRule4FalsePositivesFromRealReports:
    def test_the_papers_own_overall_scores_are_not_a_score_for_the_paper(self, compare_dir):
        line = "- 「快照比場景圖更能保留空間關係」主要依靠單一例子，以及整體分數（Table 1–3）。"
        make_run(compare_dir, "haiku-1", GOOD_REPORT.replace("- 書目：範例", line, 1))
        assert run_check(compare_dir).returncode == 0

    @pytest.mark.parametrize("line", ["- 整體分數：8", "- 綜合分數 85", "- 品質評分良好", "- 整體分數：高", "- 綜合分數為良好", "- 整體評分高"])
    def test_a_score_given_to_the_paper_still_fails(self, compare_dir, line):
        make_run(compare_dir, "haiku-1", GOOD_REPORT.replace("- 書目：範例", line, 1))
        assert run_check(compare_dir).returncode == 1
