import sys
from unittest import TestCase
from unittest.mock import patch

from enval.lint.__main__ import main
from enval.lint.lint import LintResult, Severity


class TestMain(TestCase):
    def setUp(self):
        sys.argv = ['enval-lint', '-c', 'abcefg']

    @patch('enval.lint.__main__.run')
    @patch('enval.lint.__main__.display')
    @patch('sys.exit')
    def test_main_exits_zero_on_all_passed(self, mock_exit, mock_display, mock_run):
        """Test that main exits with 0 when all checks pass"""

        # Mock run to return all passed results
        mock_run.return_value = [
            LintResult(passed=True, severity=Severity.LOW, rule_name='Rule1'),
            LintResult(passed=True, severity=Severity.MEDIUM, rule_name='Rule2'),
        ]

        from enval.lint.__main__ import main

        main()

        # Should exit with 0
        mock_exit.assert_called_once_with(0)

    @patch('enval.lint.__main__.run')
    @patch('enval.lint.__main__.display')
    @patch('sys.exit')
    def test_main_exits_one_on_failures(self, mock_exit, mock_display, mock_run):
        """Test that main exits with 1 when checks fail"""

        # Mock run to return some failed results
        mock_run.return_value = [
            LintResult(
                passed=False, severity=Severity.HIGH, rule_name='Rule1', fix='Fix it'
            ),
            LintResult(passed=True, severity=Severity.LOW, rule_name='Rule2'),
        ]

        main()

        # Should exit with 1
        mock_exit.assert_called_once_with(1)

    @patch('enval.lint.__main__.run')
    @patch('enval.lint.__main__.display')
    @patch('sys.exit')
    def test_main_calls_display(self, mock_exit, mock_display, mock_run):
        """Test that main calls display with results"""

        results = [
            LintResult(passed=True, severity=Severity.LOW, rule_name='Rule1'),
        ]
        mock_run.return_value = results

        main()

        # Should call display with results
        mock_display.assert_called_once_with(results)

    @patch('enval.lint.__main__.run')
    @patch('enval.lint.__main__.display')
    @patch('sys.exit')
    def test_main_uses_config_paths(self, mock_exit, mock_display, mock_run):
        """Test that main uses paths from config"""

        mock_run.return_value = [
            LintResult(passed=True, severity=Severity.LOW, rule_name='Rule1'),
        ]

        main()

        # Verify run was called (paths will be from config)
        assert mock_run.called
        # Check that run was called with string paths
        call_args = mock_run.call_args
        assert isinstance(call_args[1]['dockerfile_path'], str)
        assert isinstance(call_args[1]['test_script_path'], str)

    @patch('enval.lint.__main__.run')
    @patch('enval.lint.__main__.display')
    @patch('sys.exit')
    def test_main_counts_failures_correctly(self, mock_exit, mock_display, mock_run):
        """Test that main correctly counts failed checks"""

        # Mock run to return mixed results
        mock_run.return_value = [
            LintResult(
                passed=False, severity=Severity.HIGH, rule_name='Rule1', fix='Fix 1'
            ),
            LintResult(
                passed=False, severity=Severity.MEDIUM, rule_name='Rule2', fix='Fix 2'
            ),
            LintResult(passed=True, severity=Severity.LOW, rule_name='Rule3'),
            LintResult(
                passed=False, severity=Severity.CRITICAL, rule_name='Rule4', fix='Fix 4'
            ),
        ]

        main()

        # Should exit with 1 (3 failures)
        mock_exit.assert_called_once_with(1)
