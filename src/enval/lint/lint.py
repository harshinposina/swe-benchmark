#! /usr/bin/env python3

import inspect
import logging
import os
import re
import shutil
import subprocess
import sys
import tempfile
from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum

from ..common import JS_TS_TEST_COMMANDS, Language, bcolors

logger = logging.getLogger(__name__)


class Severity(Enum):
    LOW = 'LOW'
    MEDIUM = 'MEDIUM'
    HIGH = 'HIGH'
    CRITICAL = 'CRITICAL'


@dataclass
class LintResult:
    passed: bool
    severity: Severity | None = None
    fix: str | None = None
    rule_name: str | None = None

    def __str__(self) -> str:
        if self.passed:
            return (
                f'{bcolors.OKGREEN}{self.rule_name}: No issues detected{bcolors.ENDC}'
            )

        assert self.severity is not None, 'severity must be set for failed checks'

        color = {
            Severity.LOW: bcolors.OKCYAN,
            Severity.MEDIUM: bcolors.WARNING,
            Severity.HIGH: bcolors.WARNING,
            Severity.CRITICAL: bcolors.FAIL,
        }.get(self.severity, bcolors.ENDC)

        severity_str = f'[{self.severity.value}]'
        separator = f'{bcolors.BOLD}{"─" * 80}{bcolors.ENDC}'

        output = [
            f'{color + bcolors.BOLD}{severity_str} {self.rule_name}:{bcolors.ENDC}',
        ]

        if self.fix:
            output.append(
                f'{color}{bcolors.BOLD}Fix:{bcolors.ENDC}{color} {self.fix}{bcolors.ENDC}'
            )

        output.append(separator)

        return '\n'.join(output)


class Target(Enum):
    DOCKERFILE = 'dockerfile'
    TEST_SCRIPT = 'test_script'
    REPO_FILES = 'repo_files'


class Rule(ABC):
    severity: Severity
    language: Language
    target: Target

    @abstractmethod
    def check(self, data: dict[str, str | list[str]], language: str) -> LintResult:
        pass


class TestScriptHeaderRule(Rule):
    severity = Severity.CRITICAL
    language = Language.ALL
    target = Target.TEST_SCRIPT

    valid_headers = [
        '#! /usr/bin/env sh\nset -euxo pipefail\n',
        '#! /usr/bin/env bash\nset -euxo pipefail\n',
    ]

    def check(self, data: dict[str, str | list[str]], language: str) -> LintResult:
        test_script = data['test_script']

        if any(test_script.startswith(header) for header in self.valid_headers):
            return LintResult(passed=True, severity=self.severity)

        fix_options = '\n\nor\n\n'.join(header.strip() for header in self.valid_headers)
        return LintResult(
            passed=False,
            fix=f'Add one of the following headers to the test script: \n\n{fix_options}',
            severity=self.severity,
        )


class DockerfileNoCommentsRule(Rule):
    severity = Severity.LOW
    language = Language.ALL
    target = Target.DOCKERFILE

    def check(self, data: dict[str, str | list[str]], language: str) -> LintResult:
        dockerfile = data['dockerfile']
        lines = dockerfile.splitlines()

        for line in lines:
            stripped_line = line.strip()
            if stripped_line.startswith('#'):
                return LintResult(
                    passed=False,
                    fix='Please remove all comments from the Dockerfile.',
                    severity=self.severity,
                )
        return LintResult(passed=True, severity=self.severity)


class TestScriptNoCommentsRule(Rule):
    severity = Severity.LOW
    language = Language.ALL
    target = Target.TEST_SCRIPT

    def check(self, data: dict[str, str | list[str]], language: str) -> LintResult:
        test_script = data['test_script']
        lines = test_script.splitlines()

        for line in lines:
            stripped_line = line.strip()
            if stripped_line.startswith('#') and not stripped_line.startswith('#!'):
                return LintResult(
                    passed=False,
                    fix='Please remove all comments from the test script.',
                    severity=self.severity,
                )
        return LintResult(passed=True, severity=self.severity)


VERSION_STRING_MIN_1_DOT = r'.*\..*'
VERSION_STRING_MIN_2_DOT = VERSION_STRING_MIN_1_DOT + VERSION_STRING_MIN_1_DOT
WILDCARD = r'.*'


class DockerfileBaseImageRule(Rule):
    severity = Severity.CRITICAL
    language = Language.ALL
    target = Target.DOCKERFILE

    # Not using a dict[Language, list[str]], because sometimes its easier to set up e.g. JS + Python proj from UV

    ALLOWED_IMAGE_PATTERNS: list[str] = [
        # Python
        f'astral/uv:{VERSION_STRING_MIN_2_DOT}-python{VERSION_STRING_MIN_1_DOT}-alpine',
        f'astral/uv:{VERSION_STRING_MIN_2_DOT}-python{VERSION_STRING_MIN_1_DOT}-bookworm-slim',
        'python:3.7.17-slim-bookworm',
        'python:3.5.10-slim-buster',
        # JavaScript / TypeScript
        f'node:{VERSION_STRING_MIN_2_DOT}-alpine{WILDCARD}',
        f'node:{VERSION_STRING_MIN_2_DOT}-bookworm-slim',
        'node:4.8.4-alpine',
        'node:6.17.1-stretch-slim',
        'node:10.24.0-buster-slim',
        'node:14.19.3-bullseye-slim',
        'denoland/deno:alpine-2.6.1',
        'oven/bun:1.3.4-alpine',
        # Go
        f'golang:{VERSION_STRING_MIN_2_DOT}-alpine{VERSION_STRING_MIN_1_DOT}',
        f'golang:{VERSION_STRING_MIN_2_DOT}-bookworm',
        # Rust
        f'rust:{VERSION_STRING_MIN_2_DOT}-alpine{VERSION_STRING_MIN_1_DOT}',
        f'rust:{VERSION_STRING_MIN_2_DOT}-slim-bookworm',
        # Java
        f'eclipse-temurin:{VERSION_STRING_MIN_2_DOT}-jdk-alpine{VERSION_STRING_MIN_1_DOT}',
        f'eclipse-temurin:{VERSION_STRING_MIN_2_DOT}-jdk-jammy',
        'eclipse-temurin:8u472-b08-jdk-jammy',
    ]

    SUGGESTED_IMAGES = {
        Language.PYTHON: [
            'astral/uv:0.9.10-python3.13-alpine',
            'astral/uv:0.9.10-python3.13-bookworm-slim',
        ],
        Language.JAVASCRIPT: [
            'node:20.19.5-alpine3.22',
            'node:20.19.5-bookworm-slim',
            'node:4.8.4-alpine',
        ],
        Language.TYPESCRIPT: [
            'node:20.19.5-alpine3.22',
            'node:20.19.5-bookworm-slim',
            'node:4.8.4-alpine',
        ],
        Language.GOLANG: [
            'golang:1.24.10-alpine3.22',
            'golang:1.24.10-bookworm',
        ],
        Language.RUST: [
            'rust:1.91.1-alpine3.22',
            'rust:1.91.1-slim-bookworm',
        ],
        Language.JAVA: [
            'eclipse-temurin:25.0.1_8-jdk-alpine-3.22',
            'eclipse-temurin:25.0.1_8-jdk-jammy',
        ],
    }

    def check(self, data: dict[str, str | list[str]], language: str) -> LintResult:
        dockerfile = data['dockerfile']
        lines = dockerfile.splitlines()

        lang_enum = Language(language) if language != Language.ALL else None

        for line in lines:
            stripped_line = line.strip()

            if not stripped_line.startswith('FROM '):
                continue

            image = stripped_line[5:].strip()

            for allowed_pattern in self.ALLOWED_IMAGE_PATTERNS:
                if re.fullmatch(allowed_pattern, image):
                    return LintResult(
                        passed=True,
                        severity=self.severity,
                    )
            else:
                fix_message = f"Expected one of the following base image patterns: {', '.join(self.ALLOWED_IMAGE_PATTERNS)}\nBut found 'FROM {image}'."
                if lang_enum is not None:
                    fix_message += f'\n\nSuggested base images for {lang_enum.value}:\n {", ".join(self.SUGGESTED_IMAGES[lang_enum])}'

                return LintResult(
                    passed=False,
                    fix=fix_message,
                    severity=self.severity,
                )
        else:
            fix_message = 'No FROM statement found in the Dockerfile. Please specify a valid base image.'

            return LintResult(
                passed=False,
                fix=fix_message,
                severity=self.severity,
            )

        # We will never get here


class TestScriptTestCommandRule(Rule):
    severity = Severity.LOW
    language = Language.ALL
    target = Target.TEST_SCRIPT

    def check(self, data: dict[str, str | list[str]], language: str) -> LintResult:
        test_script = data['test_script']
        test_commands: dict[str, list[str]] = {
            'python': ['pytest', 'python -m pytest', 'python -m unittest'],
            'javascript': JS_TS_TEST_COMMANDS,
            'typescript': JS_TS_TEST_COMMANDS,
            'rust': ['cargo test'],
            'java': ['mvn test', 'gradle test', './gradlew test', './mvnw test'],
            'go': ['go test', 'make test', 'make ut-local', 'make unit-test'],
        }

        expected_commands = test_commands.get(language)
        if expected_commands is None:
            return LintResult(
                passed=False,
                fix=f'Unsupported language: {language}',
                severity=self.severity,
            )

        if not any(cmd in test_script for cmd in expected_commands):
            return LintResult(
                passed=False,
                fix=f'Add one of the following test commands to the test script: {", ".join(expected_commands)}\nIf none of these are suitable, please leave feedback regarding test commands/test frameworks used to verify the environment.',
                severity=self.severity,
            )

        return LintResult(passed=True, severity=self.severity)


class TestScriptMultipleJsTsTestCommandsRule(Rule):
    severity = Severity.MEDIUM
    language = Language.ALL
    target = Target.TEST_SCRIPT

    def check(self, data: dict[str, str | list[str]], language: str) -> LintResult:
        test_script = data['test_script']

        test_cmd_count = 0
        for cmd in JS_TS_TEST_COMMANDS:
            if cmd in test_script:
                test_cmd_count += 1
        if test_cmd_count > 1:
            return LintResult(
                passed=False,
                fix=f'Please try to use only one of the following test commands: {", ".join(JS_TS_TEST_COMMANDS)}',
                severity=self.severity,
            )
        return LintResult(passed=True, severity=self.severity)


class TestScriptTestCommandJavaWrapperRule(Rule):
    severity = Severity.HIGH
    language = Language.JAVA
    target = Target.REPO_FILES

    def check(self, data: dict[str, str | list[str]], language: str) -> LintResult:
        repo_files = data['repo_files']
        test_script = data['test_script']
        wrapper_commands = ['mvnw', 'gradlew']
        wrapper_commands_found = []

        for wrapper_command in wrapper_commands:
            if wrapper_command in repo_files:
                wrapper_commands_found.append(wrapper_command)
                if f'./{wrapper_command} test' in test_script:
                    return LintResult(passed=True, severity=self.severity)

        if wrapper_commands_found:
            return LintResult(
                passed=False,
                fix=f'Detected wrapper commands `{", ".join(wrapper_commands_found)}` in the repo files. Please use one of them to run the tests in the test script.',
                severity=self.severity,
            )

        return LintResult(passed=True, severity=self.severity)


class RepoGitExistsRule(Rule):
    severity = Severity.CRITICAL
    language = Language.ALL
    target = Target.REPO_FILES

    def check(self, data: dict[str, str | list[str]], language: str) -> LintResult:
        repo_files = data['repo_files']

        if '.git' in repo_files:
            return LintResult(passed=True, severity=self.severity)

        return LintResult(
            passed=False,
            fix='Git must exist in the repository. Ensure a .git directory is present at the root of the repository.',
            severity=self.severity,
        )


class DockerFileGitCheckoutRule(Rule):
    severity = Severity.CRITICAL
    language = Language.ALL
    target = Target.DOCKERFILE

    def check(self, data: dict[str, str | list[str]], language: str) -> LintResult:
        dockerfile = data['dockerfile']

        git_run_cmd = """RUN git init && \\
  git remote add origin ${SWEBENCH_REPO} && \\
  git fetch --depth 1 origin ${SWEBENCH_COMMIT_HASH} && \\
  git checkout FETCH_HEAD && \\
  git remote remove origin"""

        # Normalize both strings by removing all whitespace and backslash line continuations
        def normalize_whitespace(s: str) -> str:
            # Remove backslash line continuations (\ followed by newline)
            s = s.replace('\\\n', '').replace('\\\r\n', '')
            # Remove all whitespace
            return ''.join(s.split())

        normalized_expected = normalize_whitespace(git_run_cmd)
        normalized_dockerfile = normalize_whitespace(dockerfile)

        if normalized_expected in normalized_dockerfile:
            return LintResult(passed=True, severity=self.severity)

        return LintResult(
            passed=False,
            fix=f'Please ensure the Dockerfile uses the following commands to checkout the correct commit:\n\n{git_run_cmd}',
            severity=self.severity,
        )


class DockerfileTestbedPermissionRule(Rule):
    severity = Severity.MEDIUM
    language = Language.ALL
    target = Target.DOCKERFILE

    def check(self, data: dict[str, str | list[str]], language: str) -> LintResult:
        dockerfile = data['dockerfile']
        lines = dockerfile.splitlines()

        for line in lines:
            stripped_line = line.strip()
            if 'CHMOD 777 /testbed'.lower() in stripped_line.lower():
                return LintResult(passed=True, severity=self.severity)
        return LintResult(
            passed=False,
            fix="Add 'RUN chmod 777 /testbed' to the Dockerfile to set the correct permissions.",
            severity=self.severity,
        )


class DockerfileWorkdirRule(Rule):
    severity = Severity.CRITICAL
    language = Language.ALL
    target = Target.DOCKERFILE

    def check(self, data: dict[str, str | list[str]], language: str) -> LintResult:
        dockerfile = data['dockerfile']
        lines = dockerfile.splitlines()

        workdir_lines = [
            line.strip() for line in lines if line.strip().upper().startswith('WORKDIR')
        ]
        if not workdir_lines:
            return LintResult(
                passed=False,
                fix="Add 'WORKDIR /testbed' to the Dockerfile.",
                severity=self.severity,
            )

        for workdir_line in workdir_lines:
            parts = workdir_line.split()
            if len(parts) == 2 and parts[1] == '/testbed':
                return LintResult(passed=True, severity=self.severity)

        return LintResult(
            passed=False,
            fix='Set WORKDIR to /testbed in the Dockerfile.',
            severity=self.severity,
        )


class DockerfileArgsRule(Rule):
    severity = Severity.CRITICAL
    language = Language.ALL
    target = Target.DOCKERFILE

    def check(self, data: dict[str, str | list[str]], language: str) -> LintResult:
        dockerfile = data['dockerfile']
        lines = dockerfile.split('\n')

        arg_name = 'SWEBENCH_COMMIT_HASH'

        # Check if ARG has a default value (contains '=')
        for line in lines:
            stripped = line.strip().upper()
            if stripped.startswith('ARG') and '=' in stripped:
                # Extract the argument name from "ARG NAME=VALUE"
                arg_part = stripped.split('=')[0]
                if arg_name in arg_part:
                    return LintResult(
                        passed=False,
                        fix=f"Remove the default value from 'ARG {arg_name}'. It should be 'ARG {arg_name}' with no default value.",
                        severity=self.severity,
                    )

        # Check if ARG exists without a default value
        arg_found = False
        for line in lines:
            stripped = line.strip().upper()
            if stripped.startswith('ARG'):
                parts = stripped.split()
                if len(parts) == 2 and parts[1] == arg_name:
                    arg_found = True
                    break

        if not arg_found:
            return LintResult(
                passed=False,
                fix=f"Add 'ARG {arg_name}' to the Dockerfile without a default value.",
                severity=self.severity,
            )

        return LintResult(passed=True, severity=self.severity)


class DockerfileEnvvarsRule(Rule):
    severity = Severity.CRITICAL
    language = Language.ALL
    target = Target.DOCKERFILE

    def check(self, data: dict[str, str | list[str]], language: str) -> LintResult:
        dockerfile = data['dockerfile']
        lines = dockerfile.split('\n')

        needed_envs = ['SWEBENCH_REPO']
        missing_envs = []
        for env in needed_envs:
            env_found = any(
                line.strip().upper().startswith(f'ENV {env}=') for line in lines
            )
            if not env_found:
                missing_envs.append(env)
        if missing_envs:
            return LintResult(
                passed=False,
                fix=f'Add the following ENV statements to the Dockerfile with default values: {", ".join(missing_envs)}\n\n'
                + '\n'.join(
                    [
                        f'ENV {env}=https://github.com/astral-sh/ruff.git'
                        for env in missing_envs
                    ]
                ),
                severity=self.severity,
            )
        return LintResult(passed=True, severity=self.severity)


class DockerfileCargoTestRule(Rule):
    severity = Severity.CRITICAL
    language = Language.RUST
    target = Target.DOCKERFILE

    def check(self, data: dict[str, str | list[str]], language: str) -> LintResult:
        dockerfile = data['dockerfile']
        test_script = data['test_script']

        if 'cargo test' in test_script and 'cargo test --no-run' not in dockerfile:
            return LintResult(
                passed=False,
                fix="Add 'RUN cargo test --no-run' to the Dockerfile to compile tests without running them. This is to help ensure the test script does not compile again. Please leave feedback regarding any false positives/negatives for this rule.",
                severity=self.severity,
            )
        return LintResult(passed=True, severity=self.severity)


class DockerFileGoTestRule(Rule):
    severity = Severity.CRITICAL
    language = Language.GOLANG
    target = Target.DOCKERFILE

    def check(self, data: dict[str, str | list[str]], language: str) -> LintResult:
        dockerfile = data['dockerfile']
        test_script = data['test_script']

        if 'go test' in test_script and 'go test -c' not in dockerfile:
            return LintResult(
                passed=False,
                fix="Add 'RUN go test -c' to the Dockerfile to compile tests without running them. This is to help ensure the test script does not compile again. Please leave feedback regarding any false positives/negatives for this rule.",
                severity=self.severity,
            )

        return LintResult(passed=True, severity=self.severity)


class DockerfileMultilpleWorkdirRule(Rule):
    severity = Severity.CRITICAL
    language = Language.ALL
    target = Target.DOCKERFILE

    def check(self, data: dict[str, str | list[str]], language: str) -> LintResult:
        dockerfile = data['dockerfile']
        lines = dockerfile.splitlines()

        workdir_count = 0
        for line in lines:
            stripped_line = line.strip()
            if stripped_line.upper().startswith('WORKDIR'):
                workdir_count += 1

        if workdir_count > 1:
            return LintResult(
                passed=False,
                fix='Dockerfile should contain only one WORKDIR instruction. Please use cd in RUN commands instead.',
                severity=self.severity,
            )
        return LintResult(passed=True, severity=self.severity)


class DockerfileUVNoPkgManagerPythonRule(Rule):
    severity = Severity.HIGH
    language = Language.ALL
    target = Target.DOCKERFILE

    def check(self, data: dict[str, str | list[str]], language: str) -> LintResult:
        dockerfile = data['dockerfile']
        if 'astral/uv' not in dockerfile:
            return LintResult(passed=True, severity=self.severity)

        lines = dockerfile.splitlines()
        in_install = False

        for line in lines:
            stripped = line.strip()
            if (
                'apt-get install' in stripped
                or 'apt install' in stripped
                or 'apk add' in stripped
            ):
                in_install = True
            if in_install and 'python' in stripped:
                return LintResult(
                    passed=False,
                    fix='When using astral/uv base image, Python is already included. Do not install Python packages via apt-get, apt, or apk.',
                    severity=self.severity,
                )
            if in_install and not line.rstrip().endswith('\\'):
                in_install = False

        return LintResult(passed=True, severity=self.severity)


class DockerfileUVVenvRule(Rule):
    severity = Severity.HIGH
    language = Language.PYTHON
    target = Target.DOCKERFILE

    def check(self, data: dict[str, str | list[str]], language: str) -> LintResult:
        dockerfile = data['dockerfile']
        if 'astral/uv' not in dockerfile:
            return LintResult(passed=True, severity=self.severity)

        if 'RUN uv venv' not in dockerfile:
            return LintResult(
                passed=False,
                fix='Please create a virtual environment using "RUN uv venv" in the Dockerfile when using the astral/uv base image.',
                severity=self.severity,
            )

        return LintResult(passed=True, severity=self.severity)


class DockerfileUVVenvpathRule(Rule):
    severity = Severity.HIGH
    language = Language.PYTHON
    target = Target.DOCKERFILE

    def check(self, data: dict[str, str | list[str]], language: str) -> LintResult:
        dockerfile = data['dockerfile']
        if 'astral/uv' not in dockerfile:
            return LintResult(passed=True, severity=self.severity)

        lines = dockerfile.splitlines()
        uv_venv_line_idx = None
        env_path_line_idx = None

        for idx, line in enumerate(lines):
            stripped_line = line.strip()
            if 'RUN uv venv' in stripped_line:
                uv_venv_line_idx = idx
            if 'ENV PATH="/testbed/.venv/bin:${PATH}"' in stripped_line:
                env_path_line_idx = idx

        if env_path_line_idx is None:
            return LintResult(
                passed=False,
                fix='Please add `ENV PATH="/testbed/.venv/bin:${PATH}"` to the Dockerfile to ensure the uv venv is used.',
                severity=self.severity,
            )

        if uv_venv_line_idx is not None and env_path_line_idx < uv_venv_line_idx:
            return LintResult(
                passed=False,
                fix='`ENV PATH="/testbed/.venv/bin:${PATH}"` must come AFTER `RUN uv venv`.',
                severity=self.severity,
            )

        return LintResult(passed=True, severity=self.severity)


class DockerfileUVPipInstallRule(Rule):
    severity = Severity.HIGH
    language = Language.PYTHON
    target = Target.DOCKERFILE

    def check(self, data: dict[str, str | list[str]], language: str) -> LintResult:
        dockerfile = data['dockerfile']
        if 'astral/uv' not in dockerfile:
            return LintResult(passed=True, severity=self.severity)

        lines = dockerfile.splitlines()
        disallowed_patterns = [
            'pip install',
            'pip3 install',
            'python -m pip install',
            'python3 -m pip install',
        ]

        for line in lines:
            stripped = line.strip()
            if 'uv pip install' in stripped:
                continue

            for pattern in disallowed_patterns:
                if pattern in stripped:
                    return LintResult(
                        passed=False,
                        fix='When using the astral/uv base image, please use uv to install packages with `uv pip install`.',
                        severity=self.severity,
                    )

        return LintResult(passed=True, severity=self.severity)


class TestScriptNoInstallRule(Rule):
    severity = Severity.MEDIUM
    language = Language.ALL
    target = Target.TEST_SCRIPT

    def check(self, data: dict[str, str | list[str]], language: str) -> LintResult:
        test_script = data['test_script']
        install_commands = [
            'apt-get install',
            'apt install',
            'yum install',
            'brew install',
            'pip install',
            'npm install',
            'yarn add',
            'cargo install',
            'go get',
            'mvn install',
            './mvnw install',
            'gradle install',
            './gradlew install',
        ]

        for cmd in install_commands:
            if cmd in test_script:
                return LintResult(
                    passed=False,
                    fix=f"Remove installation command '{cmd}' from the test script. Dependencies should be installed in the Dockerfile.",
                    severity=self.severity,
                )

        return LintResult(passed=True, severity=self.severity)


class TestScriptNoDockerCommandsRule(Rule):
    severity = Severity.MEDIUM
    language = Language.ALL
    target = Target.TEST_SCRIPT

    def check(self, data: dict[str, str | list[str]], language: str) -> LintResult:
        test_script = data['test_script']
        docker_commands = [
            'docker build',
            'docker run',
            'docker pull',
            'docker push',
            'docker-compose',
            'docker exec',
            'docker stop',
            'docker start',
        ]

        for cmd in docker_commands:
            if cmd in test_script:
                return LintResult(
                    passed=False,
                    fix=f"Remove Docker command '{cmd}' from the test script. The test script should not manage Docker containers.",
                    severity=self.severity,
                )

        return LintResult(passed=True, severity=self.severity)


class DockerFileNoCloneRule(Rule):
    severity = Severity.HIGH
    language = Language.ALL
    target = Target.DOCKERFILE

    def check(self, data: dict[str, str | list[str]], language: str) -> LintResult:
        dockerfile = data['dockerfile']
        lines = dockerfile.splitlines()

        git_run_cmd = """RUN git init && \\
  git remote add origin ${SWEBENCH_REPO} && \\
  git fetch --depth 1 origin ${SWEBENCH_COMMIT_HASH} && \\
  git checkout FETCH_HEAD && \\
  git remote remove origin"""

        git_clone_pattern = re.compile(r'\bgit\s+clone\b', re.IGNORECASE)

        for line in lines:
            stripped_line = line.strip()
            if git_clone_pattern.search(stripped_line):
                return LintResult(
                    passed=False,
                    fix="Please do not use 'git clone' in the Dockerfile. Please directly fetch the commit.\n\n"
                    f'{git_run_cmd}',
                    severity=self.severity,
                )
        return LintResult(passed=True, severity=self.severity)


class DockerfilePyenvVersionRule(Rule):
    """Ensure pyenv version is pinned when using pyenv.run installation."""

    severity = Severity.MEDIUM
    language = Language.ALL
    target = Target.DOCKERFILE

    PYENV_URL_PATTERN = re.compile(r'pyenv\.run', re.IGNORECASE)
    PYENV_GIT_TAG_PATTERN = re.compile(
        r'ENV\s+PYENV_GIT_TAG\s*=\s*v?[\d.]+', re.IGNORECASE
    )

    def check(self, data: dict[str, str | list[str]], language: str) -> LintResult:
        dockerfile = data['dockerfile']
        lines = dockerfile.splitlines()

        pyenv_install_line_idx = None
        pyenv_git_tag_line_idx = None

        for idx, line in enumerate(lines):
            stripped_line = line.strip()

            # Check for pyenv.run URL (installation)
            if self.PYENV_URL_PATTERN.search(stripped_line):
                pyenv_install_line_idx = idx

            # Check for PYENV_GIT_TAG environment variable
            if self.PYENV_GIT_TAG_PATTERN.search(stripped_line):
                pyenv_git_tag_line_idx = idx

        # If pyenv.run is not used, this rule passes (not applicable)
        if pyenv_install_line_idx is None:
            return LintResult(passed=True, severity=self.severity)

        # If pyenv.run is used but PYENV_GIT_TAG is not set
        if pyenv_git_tag_line_idx is None:
            return LintResult(
                passed=False,
                fix='When using pyenv, you must pin the version by setting ENV PYENV_GIT_TAG before the installation.\n\n'
                'Add the following line BEFORE `curl -fsSL https://pyenv.run | bash`:\n\n'
                'ENV PYENV_GIT_TAG=v2.6.13',
                severity=self.severity,
            )

        # If PYENV_GIT_TAG is set but AFTER the pyenv.run installation
        if pyenv_git_tag_line_idx > pyenv_install_line_idx:
            return LintResult(
                passed=False,
                fix='ENV PYENV_GIT_TAG must be set BEFORE the pyenv installation command.\n\n'
                'Move `ENV PYENV_GIT_TAG=...` to appear before `curl -fsSL https://pyenv.run | bash`.',
                severity=self.severity,
            )

        return LintResult(passed=True, severity=self.severity)


class DockerfileHadolintRule(Rule):
    severity = Severity.HIGH
    language = Language.ALL
    target = Target.DOCKERFILE

    def check(self, data: dict[str, str | list[str]], language: str) -> LintResult:
        if not shutil.which('docker'):
            return LintResult(passed=True, severity=self.severity)

        IGNORE_ERROR_CODES = [
            'DL3020',  # ADD rule
            'DL3007',  # no latest rule
            'DL3029',  # no platform rule
            'DL3018',  # apk pin
            'DL3008',  # apt pin
            'DL3059',  # multiple run
            'DL3003',  # workdir over cd
        ]

        with tempfile.NamedTemporaryFile(
            mode='w', suffix='.Dockerfile', delete=False
        ) as f:
            f.write(data['dockerfile'])
            temp_path = f.name

        try:
            cmd = f'docker run --rm -i -e HADOLINT_IGNORE={",".join(IGNORE_ERROR_CODES)} hadolint/hadolint:v2.14.0-alpine < "{temp_path}"'
            result = subprocess.run(cmd, shell=True, capture_output=True, text=True)

            if not result.stdout and not result.stderr:
                return LintResult(passed=True, severity=self.severity)

            output = result.stdout + result.stderr

            output_lower = output.lower()
            if (
                'unexpected' in output_lower
                and 'expecting' in output_lower
                or 'error:' in output_lower
            ):
                highest_severity = Severity.CRITICAL
            elif 'warning:' in output_lower:
                highest_severity = Severity.HIGH
            elif 'info:' in output_lower:
                highest_severity = Severity.MEDIUM
            else:
                highest_severity = Severity.MEDIUM

            return LintResult(
                passed=False,
                fix=f'Address the following hadolint errors:\n{output.strip()}',
                severity=highest_severity,
            )
        finally:
            os.unlink(temp_path)


class DockerfileNoRequirementsFileRule(Rule):
    severity = Severity.MEDIUM
    language = Language.ALL
    target = Target.DOCKERFILE

    def check(self, data: dict[str, str | list[str]], language: str) -> LintResult:
        dockerfile = data['dockerfile']

        for line in dockerfile.splitlines():
            if 'pip install' in line and ('-r ' in line or '--requirement ' in line):
                return LintResult(
                    passed=False,
                    fix='Please do not use pip install with a requirements file in the Dockerfile. Install dependencies directly using pip install using pinned deps.',
                    severity=self.severity,
                )

        return LintResult(passed=True, severity=self.severity)


class PipInstallPinnedDepsRule(Rule):
    severity = Severity.MEDIUM
    language = Language.ALL
    target = Target.DOCKERFILE

    def check(self, data: dict[str, str | list[str]], language: str) -> LintResult:
        dockerfile = data['dockerfile']
        dockerfile = dockerfile.replace('\\\n', ' ')

        for line in dockerfile.splitlines():
            for command in line.split('&&'):
                if 'pip install' in command:
                    install_parts = command.split('pip install')[1].strip().split()
                    for part in install_parts:
                        if (
                            '==' not in part
                            and not part.startswith('-')
                            and part != '.'
                            and '/'
                            not in part  #  skip paths, might better to check if path exists, or it's some argument to a flag
                        ):
                            return LintResult(
                                passed=False,
                                fix='Please pin all Python package versions when using pip install in the Dockerfile. Use the format package==version. <= or >= pins do not count.',
                                severity=self.severity,
                            )

        return LintResult(passed=True, severity=self.severity)


class DockerfileNoEntrypointRule(Rule):
    severity = Severity.HIGH
    language = Language.ALL
    target = Target.DOCKERFILE

    def check(self, data: dict[str, str | list[str]], language: str) -> LintResult:
        dockerfile = data['dockerfile']

        if 'ENTRYPOINT' in dockerfile:
            return LintResult(
                passed=False,
                fix='Please do not change ENTRYPOINT in the Dockerfile',
                severity=self.severity,
            )

        return LintResult(passed=True, severity=self.severity)


class TestScriptNoExplicitExit0Rule(Rule):
    severity = Severity.HIGH
    language = Language.ALL
    target = Target.TEST_SCRIPT

    def check(self, data: dict[str, str | list[str]], language: str) -> LintResult:
        test_script = data['test_script']

        if not isinstance(test_script, str):  # make pyright happy
            raise ValueError('Test script should be a string')

        if re.search(r'\bexit\s+0\b', test_script):
            return LintResult(
                passed=False,
                fix='Please avoid use of explicit `exit 0` in the test script',
                severity=self.severity,
            )

        return LintResult(passed=True, severity=self.severity)


class DockerFileNoExplicitExit0Rule(Rule):
    severity = Severity.HIGH
    language = Language.ALL
    target = Target.DOCKERFILE

    def check(self, data: dict[str, str | list[str]], language: str) -> LintResult:
        dockerfile = data['dockerfile']

        if not isinstance(dockerfile, str):  # make pyright happy
            raise ValueError('Dockerfile should be a string')

        if re.search(r'\bexit\s+0\b', dockerfile):
            return LintResult(
                passed=False,
                fix='Please avoid use of explicit `exit 0` in the Dockerfile',
                severity=self.severity,
            )

        return LintResult(passed=True, severity=self.severity)


class TestScriptNoOrTrueRule(Rule):
    severity = Severity.CRITICAL
    language = Language.ALL
    target = Target.TEST_SCRIPT

    def check(self, data: dict[str, str | list[str]], language: str) -> LintResult:
        test_script = data['test_script']

        if '|| true' in test_script:
            return LintResult(
                passed=False,
                fix="Please do not use '|| true' in the test script.",
                severity=self.severity,
            )

        return LintResult(passed=True, severity=self.severity)


class PipInstallNoDepsRule(Rule):
    severity = Severity.HIGH
    language = Language.PYTHON
    target = Target.DOCKERFILE

    def check(self, data: dict[str, str | list[str]], language: str) -> LintResult:
        dockerfile = data['dockerfile']
        pattern = re.compile(r'^.*\bpip\s+install\b.*$', re.MULTILINE)
        pip_installation_lines = pattern.findall(dockerfile)
        for line in pip_installation_lines:
            if '--no-deps' not in line:
                return LintResult(
                    passed=False,
                    fix='The `--no-deps` option is missing in your pip install command.',
                    severity=self.severity,
                )
        return LintResult(passed=True, severity=self.severity)


class PipInstallNoCacheDirRule(Rule):
    severity = Severity.HIGH
    language = Language.PYTHON
    target = Target.DOCKERFILE

    def check(self, data: dict[str, str | list[str]], language: str) -> LintResult:
        dockerfile = data['dockerfile']
        pattern = re.compile(r'^.*\bpip\s+install\b.*$', re.MULTILINE)
        pip_installation_lines = pattern.findall(dockerfile)
        for line in pip_installation_lines:
            if '--no-cache-dir' not in line:
                return LintResult(
                    passed=False,
                    fix='The `--no-cache-dir` option is missing in your pip install command.',
                    severity=self.severity,
                )
        return LintResult(passed=True, severity=self.severity)


def parse_files(
    dockerfile_path: str, test_script_path: str
) -> dict[str, str | list[str]]:
    data: dict[str, str | list[str]] = {}
    if not os.path.exists(dockerfile_path):
        logger.error(
            f"Cannot find '{dockerfile_path}' please ensure you are running the linter in the correct directory."
        )
        sys.exit(1)

    if not os.path.exists(test_script_path):
        logger.error(
            f"Cannot find '{test_script_path}' please ensure you are running the linter in the correct directory."
        )
        sys.exit(1)

    with open(dockerfile_path) as f:
        dockerfile = f.read()
        data['dockerfile'] = dockerfile
        if not dockerfile:
            logger.warning(f"'{dockerfile_path}' is empty")

    with open(test_script_path) as f:
        test_script = f.read()
        data['test_script'] = test_script
        if not test_script:
            logger.warning(f"'{test_script_path}' is empty")
    return data


def get_all_rules() -> list[type[Rule]]:
    rule_classes: list[type[Rule]] = []
    for _, obj in inspect.getmembers(sys.modules[__name__], inspect.isclass):
        if issubclass(obj, Rule) and obj != Rule:
            rule_classes.append(obj)
    return rule_classes


def display(lint_results: list[LintResult]) -> None:
    sorted_checks = sorted(
        lint_results,
        key=lambda x: ['CRITICAL', 'HIGH', 'MEDIUM', 'LOW'].index(
            x.severity.value if x.severity else 'LOW'
        ),
        reverse=True,
    )

    severity_to_log_level = {
        Severity.CRITICAL: logging.ERROR,
        Severity.HIGH: logging.WARNING,
        Severity.MEDIUM: logging.WARNING,
        Severity.LOW: logging.INFO,
    }

    failed = 0
    max_severity = None
    for check in sorted_checks:
        if not check.passed:
            log_level = severity_to_log_level.get(check.severity, logging.INFO)
            logger.log(log_level, str(check))
            failed += 1
            if max_severity is None or (
                check.severity
                and ['CRITICAL', 'HIGH', 'MEDIUM', 'LOW'].index(check.severity.value)
                < ['CRITICAL', 'HIGH', 'MEDIUM', 'LOW'].index(max_severity.value)
            ):
                max_severity = check.severity

    if failed > 0 and max_severity:
        summary_level = severity_to_log_level.get(max_severity, logging.INFO)
    else:
        summary_level = logging.INFO
    passed = len(sorted_checks) - failed
    total = len(sorted_checks)
    result_text = f'Lint Check: {passed}/{total} passed'
    logger.log(
        summary_level,
        f'{bcolors.OKGREEN if not failed else bcolors.FAIL}{bcolors.BOLD}{result_text}{bcolors.ENDC}',
    )


def run(
    language: Language,
    dockerfile_path: str = 'Dockerfile',
    test_script_path: str = 'test.sh',
    repo_files: list[str] = None,
    target: Target | None = None,
) -> list[LintResult]:
    """Run linting rules.

    Args:
        language: The programming language to lint for
        dockerfile_path: Path to the Dockerfile
        test_script_path: Path to the test script
        target: Optional Target to filter rules (DOCKERFILE or TEST_SCRIPT).
                If None, runs all rules.
    """
    data = parse_files(
        dockerfile_path=dockerfile_path, test_script_path=test_script_path
    )
    data['repo_files'] = repo_files or []
    rules = get_all_rules()

    results: list[LintResult] = []
    for rule in rules:
        if target is not None and rule.target != target:
            continue
        if rule.language != Language.ALL and rule.language.value != language:
            continue
        if repo_files is None and rule.target == Target.REPO_FILES:
            continue

        lint_result = rule().check(data, language)
        lint_result.rule_name = rule.__name__
        results.append(lint_result)

    return results
