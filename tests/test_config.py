import sys
from unittest.mock import patch

import pytest

from enval.config import Settings


class TestConfig:
    def test_single_commit(self):
        commit_hash = '40b6bfcb1729b8aa55acc4eeffd7550150dcd37e'
        sys.argv = ['enval', '--commit-hash', commit_hash]
        assert Settings().commit_hash == [commit_hash]

    def test_multiple_commits(self):
        commit_hash = '40b6bfcb1729b8aa55acc4eeffd7550150dcd37e,40b6bfcb1729b8aa55acc4eeffd7550150dcd37e'
        sys.argv = ['enval', '--commit-hash', commit_hash]
        assert Settings().commit_hash == commit_hash.split(',')

    @patch('platform.machine')
    def test_platform_default_auto_x86(self, mock_machine):
        mock_machine.return_value = 'x86_64'
        sys.argv = ['enval', '--commit-hash', 'abc123']
        assert Settings().platform == 'linux/amd64'

    @patch('platform.machine')
    def test_platform_default_auto_not_x86(self, mock_machine):
        mock_machine.return_value = 'aarch64'
        sys.argv = ['enval', '--commit-hash', 'abc123']
        assert Settings().platform == 'linux/arm64'

    @patch('platform.machine')
    def test_platform_default_auto_explicit(self, mock_machine):
        mock_machine.return_value = 'aarch64'
        sys.argv = ['enval', '--commit-hash', 'abc123', '--platform', 'auto']
        assert Settings().platform == 'linux/arm64'

    @patch('platform.machine')
    def test_platform_default_arm(self, mock_machine):
        sys.argv = ['enval', '--commit-hash', 'abc123', '--platform', 'arm']
        assert Settings().platform == 'linux/arm64'

    @patch('platform.machine')
    def test_platform_default_x86(self, mock_machine):
        sys.argv = ['enval', '--commit-hash', 'abc123', '--platform', 'x86']
        assert Settings().platform == 'linux/amd64'

    def test_platform_set_x86(self):
        sys.argv = ['enval', '--commit-hash', 'abc123', '--platform', 'linux/amd64']
        assert Settings().platform == 'linux/amd64'

    def test_platform_set_arm(self):
        sys.argv = ['enval', '--commit-hash', 'abc123', '--platform', 'linux/arm64']
        assert Settings().platform == 'linux/arm64'

    def test_test_time_multiplier_default(self):
        sys.argv = ['enval', '--commit-hash', 'abc123']
        assert Settings().test_time_multiplier == 1.0

    def test_test_time_multiplier_positive(self):
        sys.argv = ['enval', '--commit-hash', 'abc123', '--test-time-multiplier', '1.5']
        assert Settings().test_time_multiplier == 1.5

    def test_test_time_multiplier_negative(self):
        sys.argv = ['enval', '--commit-hash', 'abc123', '--test-time-multiplier', '-1']
        with pytest.raises(ValueError):
            Settings()

    def test_test_time_multiplier_zero(self):
        sys.argv = ['enval', '--commit-hash', 'abc123', '--test-time-multiplier', '0']
        with pytest.raises(ValueError):
            Settings()
