import sys
from pathlib import Path

from ..config import get_config
from ..logger import setup_logging
from .lint import display, run


def main():
    config = get_config()
    setup_logging(config)

    # Determine paths
    base_path = (
        config.base_path
        if config.base_path.is_absolute()
        else Path.cwd() / config.base_path
    )
    dockerfile_path = (
        config.dockerfile
        if config.dockerfile.is_absolute()
        else base_path / config.dockerfile
    )
    test_script_path = (
        config.test_script
        if config.test_script.is_absolute()
        else base_path / config.test_script
    )

    lint_checks = run(
        config.language.value,
        dockerfile_path=str(dockerfile_path),
        test_script_path=str(test_script_path),
    )
    display(lint_checks)

    # format_and_save()

    failed_checks = sum(1 for check in lint_checks if not check.passed)
    sys.exit(1 if failed_checks > 0 else 0)


if __name__ == '__main__':
    main()
