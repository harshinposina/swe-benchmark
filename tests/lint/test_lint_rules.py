# ruff: noqa: F405
import inspect
from unittest.mock import MagicMock, patch

import pytest

from enval.common import Language
from enval.lint.lint import *  # noqa F403


class TestLintResultStr:
    def test_passed_result_format(self):
        """Test string representation of a passed lint result"""
        result = LintResult(passed=True, severity=Severity.LOW, rule_name='TestRule')
        result_str = str(result)

        assert 'TestRule' in result_str
        assert 'No issues detected' in result_str
        assert '\n' not in result_str

    @pytest.mark.parametrize(
        'severity',
        [Severity.LOW, Severity.MEDIUM, Severity.HIGH, Severity.CRITICAL],
    )
    def test_failed_result_all_severities(self, severity):
        """Test failed results for all severity levels"""
        result = LintResult(
            passed=False,
            severity=severity,
            rule_name='TestRule',
            fix='Fix this issue',
        )
        result_str = str(result)

        assert f'[{severity.value}]' in result_str


class TestScriptHeader:
    def test_correct_header_sh(self):
        data: dict[str, str | list[str]] = {}
        data['test_script'] = '#! /usr/bin/env sh\nset -euxo pipefail\n'
        lint_result = TestScriptHeaderRule().check(data, Language.ALL)
        assert lint_result.passed

    def test_correct_header_bash(self):
        data: dict[str, str | list[str]] = {}
        data['test_script'] = '#! /usr/bin/env bash\nset -euxo pipefail\n'
        lint_result = TestScriptHeaderRule().check(data, Language.ALL)
        assert lint_result.passed

    def test_incorrect_header(self):
        data: dict[str, str | list[str]] = {}
        data['test_script'] = '#! /usr/bin/env zsh\nset -euxo pipefail\n'
        lint_result = TestScriptHeaderRule().check(data, Language.ALL)
        assert not lint_result.passed


class TestDockerFileNoComments:
    def test_comments(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = (
            'FROM alpine:3.22\n# This is a comment\nRUN echo "Hello, World!"'
        )
        lint_result = DockerfileNoCommentsRule().check(data, Language.ALL)
        assert not lint_result.passed

    def test_no_comments(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = 'FROM alpine:3.22\nRUN echo "Hello, World!"'
        lint_result = DockerfileNoCommentsRule().check(data, Language.ALL)
        assert lint_result.passed

    def test_comments_start(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = (
            '# This is a comment\nFROM alpine:3.22\nRUN echo "Hello, World!"'
        )
        lint_result = DockerfileNoCommentsRule().check(data, Language.ALL)
        assert not lint_result.passed

    def test_comments_end(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = (
            'FROM alpine:3.22\n# This is a comment\nRUN echo "Hello, World!"'
        )
        lint_result = DockerfileNoCommentsRule().check(data, Language.ALL)
        assert not lint_result.passed


class TestScriptNoComments:
    def test_no_comments_usr_bin_sh(self):
        data: dict[str, str | list[str]] = {}
        data['test_script'] = '#! /usr/bin/env sh\nset -euxo pipefail\n'
        lint_result = TestScriptNoCommentsRule().check(data, Language.ALL)
        assert lint_result.passed

    def test_no_comments_usr_bin_bash(self):
        data: dict[str, str | list[str]] = {}
        data['test_script'] = '#! /usr/bin/env bash\nset -euxo pipefail\n'
        lint_result = TestScriptNoCommentsRule().check(data, Language.ALL)
        assert lint_result.passed

    def test_comments_start(self):
        data: dict[str, str | list[str]] = {}
        data['test_script'] = '# This is a comment\nset -euxo pipefail\n'
        lint_result = TestScriptNoCommentsRule().check(data, Language.ALL)
        assert not lint_result.passed

    def test_comments_end(self):
        data: dict[str, str | list[str]] = {}
        data['test_script'] = (
            '#! /usr/bin/env sh\nset -euxo pipefail\n# This is a comment\n'
        )
        lint_result = TestScriptNoCommentsRule().check(data, Language.ALL)
        assert not lint_result.passed


class TestDockerFileBaseImage:
    def test_all_suggested_images_pass(self):
        suggested_images = [
            image
            for image_list in DockerfileBaseImageRule.SUGGESTED_IMAGES.values()
            for image in image_list
        ]

        for image in suggested_images:
            data: dict[str, str | list[str]] = {}
            data['dockerfile'] = f'FROM {image}\n'
            data['test_script'] = 'echo "Hello, World!"\n'
            lint_result = DockerfileBaseImageRule().check(data, Language.ALL)
            assert lint_result.passed, f'Image {image} did not pass linting'

    @pytest.mark.parametrize(
        'image',
        [
            'astral/uv:0.5.2-python3.11-alpine',  # uv >=2 dots, python >=1, alpine OK
            'astral/uv:1.0.0-python3.12.1-bookworm-slim',  # uv >=2 dots, python >=1, bookworm-slim OK
            'python:3.7.17-slim-bookworm',  # python 3.7.17, slim-bookworm OK
            'python:3.5.10-slim-buster',  # python 3.5.10, slim-buster OK
            'node:20.11.1-alpine',  # node >=2 dots, -alpine OK
            'node:22.1.0-alpine3.18',  # node >=2 dots, -alpine + extra suffix OK
            'node:20.11.1-bookworm-slim',  # node >=2 dots, -bookworm-slim OK
            'golang:1.22.5-alpine3.20',  # go >=2 dots, -alpine + extra suffix OK
            'golang:1.22.5-bookworm',  # go >=2 dots, -bookworm OK
            'rust:1.81.0-alpine3.20',  # rust >=1 dot, -alpine + extra suffix OK
            'rust:1.81.0-slim-bookworm',  # rust >=1 dot, -slim-bookworm OK
            'eclipse-temurin:21.0.4-jdk-alpine3.20',  # temurin >=2 dots, -jdk-alpine + extra suffix OK
            'eclipse-temurin:21.0.4-jdk-jammy',  # temurin >=2 dots, -jdk-jammy OK
            'node:4.8.4-alpine',  # Special case -- no alpine pinning on old node versions
            'node:6.17.1-stretch-slim',  # Special case -- no stretch pinning on old node versions
            'node:10.24.0-buster-slim',  # Special case -- no buster pinning on old node versions
            'node:14.19.3-bullseye-slim',  # Special case -- no bullseye pinning on old node versions
            'denoland/deno:alpine-2.6.1',  # deno >=2 dots, -alpine OK
            'oven/bun:1.3.4-alpine',  # Special case - bun no alpine pinning
            'eclipse-temurin:8u472-b08-jdk-jammy',  # JDK 8 jammy
        ],
    )
    def test_correct_image_passes(self, image):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = f'FROM {image}\n'
        data['test_script'] = 'echo "Hello, World!"\n'
        lint_result = DockerfileBaseImageRule().check(data, Language.ALL)
        assert lint_result.passed, f'Image {image} did not pass linting'

    @pytest.mark.parametrize(
        'image',
        [
            'astral/uv:1.0-python3.11-alpine',  # uv version has only one dot (needs >=2)
            'astral/uv:1.2.3-python312-alpine',  # python version missing a dot
            'astral/uv:1.2.3-python3.11-bullseye',  # invalid distro
            'astral/uv:latest',  # completely wrong format
            'node:20.11-alpine',  # version has only one dot (needs >=2)
            'node:20.11.1',  # missing required suffix
            'node:20.11.1-bullseye',  # invalid suffix
            'nodes:20.11.1-alpine',  # wrong repo
            'golang:1.22-alpine',  # version only one dot
            'golang:1.22.1',  # missing required suffix
            'golang:1.22.1-bullseye',  # invalid distro
            'rust:1-alpine',  # no dot in version (needs >=1)
            'rust:1.78-bullseye',  # invalid distro
            'rust:1.78',  # missing suffix entirely
            'eclipse-temurin:21.0-jdk-alpine',  # version has only one dot
            'eclipse-temurin:21.0.4-jdk-bullseye',  # invalid distro
            'eclipse-temurin:21.0.4',  # missing jdk suffix
            'temurin:21.0.4-jdk-alpine',  # wrong namespace
            'golang:1.22.5-alpine',  # alpine not pinned
            'rust:1.81.0-alpine',  # alpine not pinned
            'eclipse-temurin:21.0.4-jdk-alpine',  # alpine not pinned
            # --------------------------
            # Added JDK 8 failing images
            # --------------------------
            'eclipse-temurin:8u472-b08-jdk-alpine',  # alpine not pinned
            'eclipse-temurin:8u472-b08-jdk-bullseye',  # invalid distro
            'eclipse-temurin:8u472-b08-jdk-bookworm',  # invalid distro
            'temurin:8u472-b08-jdk-jammy',  # wrong namespace
            'eclipse-temurin:8u472-jdk-jammy',  # malformed version
            'eclipse-temurin:8u472-b08-jdk-alpine-3',  # incomplete alpine version
            'eclipse-temurin:8u472-b08-jdk-alpine-latest',  # invalid alpine version
        ],
    )
    def test_incorrect_image_fails(self, image):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = f'FROM {image}\n'
        data['test_script'] = 'echo "Hello, World!"\n'
        lint_result = DockerfileBaseImageRule().check(data, Language.ALL)
        assert not lint_result.passed, f'Image {image} unexpectedly passed linting'


class TestTestScriptTestCommand:
    def test_python_pytest(self):
        data: dict[str, str | list[str]] = {}
        data['test_script'] = '#! /usr/bin/env bash\nset -euxo pipefail\npytest\n'
        lint_result = TestScriptTestCommandRule().check(data, 'python')
        assert lint_result.passed

    def test_python_pytest_with_module(self):
        data: dict[str, str | list[str]] = {}
        data['test_script'] = (
            '#! /usr/bin/env bash\nset -euxo pipefail\npython -m pytest\n'
        )
        lint_result = TestScriptTestCommandRule().check(data, 'python')
        assert lint_result.passed

    @pytest.mark.parametrize(
        'language,expected_command',
        [
            ('python', 'pytest'),
            ('javascript', 'npm test'),
            ('javascript', 'deno test'),
            ('javascript', 'deno task test'),
            ('typescript', 'npm test'),
            ('typescript', 'deno test'),
            ('typescript', 'deno task test'),
            ('rust', 'cargo test'),
            ('java', 'mvn test'),
            ('java', 'gradle test'),
            ('java', './gradlew test'),
            ('java', './mvnw test'),
            ('go', 'go test'),
        ],
    )
    def test_missing_test_command(self, language, expected_command):
        data: dict[str, str | list[str]] = {}
        data['test_script'] = (
            "#! /usr/bin/env bash\nset -euxo pipefail\necho 'No tests'\n"
        )
        lint_result = TestScriptTestCommandRule().check(data, language)
        assert not lint_result.passed
        assert expected_command in lint_result.fix

    def test_unsupported_language(self):
        data: dict[str, str | list[str]] = {}
        data['test_script'] = "#! /usr/bin/env bash\nset -euxo pipefail\necho 'test'\n"
        lint_result = TestScriptTestCommandRule().check(data, 'cobol')
        assert not lint_result.passed
        assert 'Unsupported language' in lint_result.fix

    def test_command_in_middle_of_script(self):
        data: dict[str, str | list[str]] = {}
        data['test_script'] = (
            "#! /usr/bin/env bash\nset -euxo pipefail\ncd /app\npytest\necho 'done'\n"
        )
        lint_result = TestScriptTestCommandRule().check(data, 'python')
        assert lint_result.passed

    def test_command_with_options(self):
        data: dict[str, str | list[str]] = {}
        data['test_script'] = (
            '#! /usr/bin/env bash\nset -euxo pipefail\npytest -v --cov\n'
        )
        lint_result = TestScriptTestCommandRule().check(data, 'python')
        assert lint_result.passed

    @pytest.mark.parametrize(
        'language,command',
        [
            ('python', 'pytest'),
            ('python', 'python -m pytest'),
            ('python', 'python -m unittest'),
            ('javascript', 'npm test'),
            ('javascript', 'npm run test'),
            ('javascript', 'yarn test'),
            ('javascript', 'pnpm test'),
            ('javascript', 'pnpm run test'),
            ('javascript', 'bun test'),
            ('javascript', 'bun run test'),
            ('javascript', 'jest'),
            ('javascript', 'mocha'),
            ('javascript', 'vitest'),
            ('typescript', 'npm test'),
            ('typescript', 'yarn test'),
            ('typescript', 'pnpm test'),
            ('typescript', 'pnpm run test'),
            ('typescript', 'bun test'),
            ('typescript', 'bun run test'),
            ('typescript', 'jest'),
            ('typescript', 'mocha'),
            ('typescript', 'vitest'),
            ('rust', 'cargo test'),
            ('java', 'mvn test'),
            ('java', 'gradle test'),
            ('java', './gradlew test'),
            ('go', 'go test'),
            ('go', 'make test'),
            ('go', 'make ut-local'),
            ('go', 'make unit-test'),
        ],
    )
    def test_all_valid_commands_pass(self, language, command):
        data: dict[str, str | list[str]] = {}
        data['test_script'] = f'#! /usr/bin/env bash\nset -euxo pipefail\n{command}\n'
        lint_result = TestScriptTestCommandRule().check(data, language)
        assert lint_result.passed, (
            f"Command '{command}' for language '{language}' failed to pass"
        )


class TestTestScriptMultipleJsTsTestCommands:
    def test_only_one_test_command_passes(self):
        data: dict[str, str | list[str]] = {}
        data['test_script'] = '#! /usr/bin/env bash\nset -euxo pipefail\nnpm test\n'
        lint_result = TestScriptMultipleJsTsTestCommandsRule().check(data, 'javascript')
        assert lint_result.passed

    def test_multiple_test_commands_fails(self):
        data: dict[str, str | list[str]] = {}
        data['test_script'] = (
            '#! /usr/bin/env bash\nset -euxo pipefail\nnpm test\nnpx jest\n'
        )
        lint_result = TestScriptMultipleJsTsTestCommandsRule().check(data, 'typescript')
        assert not lint_result.passed


class TestScriptTestCommandJavaWrapper:
    def test_mvnw_passes(self):
        data: dict[str, str | list[str]] = {}
        data['test_script'] = '#! /usr/bin/env bash\nset -euxo pipefail\n./mvnw test\n'
        data['repo_files'] = ['mvnw']
        lint_result = TestScriptTestCommandJavaWrapperRule().check(data, 'java')
        assert lint_result.passed

    def test_mvnw_fails(self):
        data: dict[str, str | list[str]] = {}
        data['test_script'] = '#! /usr/bin/env bash\nset -euxo pipefail\nmvnw test\n'
        data['repo_files'] = ['mvnw']
        lint_result = TestScriptTestCommandJavaWrapperRule().check(data, 'java')
        assert not lint_result.passed

    def test_gradlew_passes(self):
        data: dict[str, str | list[str]] = {}
        data['test_script'] = (
            '#! /usr/bin/env bash\nset -euxo pipefail\n./gradlew test\n'
        )
        data['repo_files'] = ['gradlew']
        lint_result = TestScriptTestCommandJavaWrapperRule().check(data, 'java')
        assert lint_result.passed

    def test_gradlew_fails(self):
        data: dict[str, str | list[str]] = {}
        data['test_script'] = '#! /usr/bin/env bash\nset -euxo pipefail\ngradlew test\n'
        data['repo_files'] = ['gradlew']
        lint_result = TestScriptTestCommandJavaWrapperRule().check(data, 'java')
        assert not lint_result.passed

    def test_gradlew_and_mvnw_fails(self):
        data: dict[str, str | list[str]] = {}
        data['test_script'] = '#! /usr/bin/env bash\nset -euxo pipefail\ngradlew test\n'
        data['repo_files'] = ['gradlew', 'mvnw']
        lint_result = TestScriptTestCommandJavaWrapperRule().check(data, 'java')
        assert not lint_result.passed

    def test_gradlew_and_mvnw_pass_mvnw(self):
        data: dict[str, str | list[str]] = {}
        data['test_script'] = '#! /usr/bin/env bash\nset -euxo pipefail\n./mvnw test\n'
        data['repo_files'] = ['gradlew', 'mvnw']
        lint_result = TestScriptTestCommandJavaWrapperRule().check(data, 'java')
        assert lint_result.passed

    def test_gradlew_and_mvnw_pass_gradlew(self):
        data: dict[str, str | list[str]] = {}
        data['test_script'] = (
            '#! /usr/bin/env bash\nset -euxo pipefail\n./gradlew test\n'
        )
        data['repo_files'] = ['gradlew', 'mvnw']
        lint_result = TestScriptTestCommandJavaWrapperRule().check(data, 'java')
        assert lint_result.passed

    def test_no_wrapper_files_pass(self):
        data: dict[str, str | list[str]] = {}
        data['test_script'] = '#! /usr/bin/env bash\nset -euxo pipefail\ngradlew test\n'
        data['repo_files'] = []
        lint_result = TestScriptTestCommandJavaWrapperRule().check(data, 'java')
        assert lint_result.passed


class TestDockerFileGitCheckout:
    def test_correct_git_checkout(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = (
            'RUN git init && \n  git remote add origin ${SWEBENCH_REPO} && \n  git fetch --depth 1 origin ${SWEBENCH_COMMIT_HASH} && \n  git checkout FETCH_HEAD && \n  git remote remove origin'
        )
        lint_result = DockerFileGitCheckoutRule().check(data, Language.ALL)
        assert lint_result.passed

    def test_correct_git_checkout_with_extra_whitespace(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = (
            'RUN  git  init  &&  \n    git  remote  add  origin  ${SWEBENCH_REPO}  &&  \n    git  fetch  --depth  1  origin  ${SWEBENCH_COMMIT_HASH}  &&  \n    git  checkout  FETCH_HEAD  &&  \n    git  remote  remove  origin'
        )
        lint_result = DockerFileGitCheckoutRule().check(data, Language.ALL)
        assert lint_result.passed

    def test_correct_git_checkout_single_line(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = (
            'RUN git init && git remote add origin ${SWEBENCH_REPO} && git fetch --depth 1 origin ${SWEBENCH_COMMIT_HASH} && git checkout FETCH_HEAD && git remote remove origin'
        )
        lint_result = DockerFileGitCheckoutRule().check(data, Language.ALL)
        assert lint_result.passed

    def test_correct_git_checkout_with_tabs(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = (
            'RUN\tgit\tinit\t&&\t\\\n\t\tgit\tremote\tadd\torigin\t${SWEBENCH_REPO}\t&&\t\\\n\t\tgit\tfetch\t--depth\t1\torigin\t${SWEBENCH_COMMIT_HASH}\t&&\t\\\n\t\tgit\tcheckout\tFETCH_HEAD\t&&\t\\\n\t\tgit\tremote\tremove\torigin'
        )
        lint_result = DockerFileGitCheckoutRule().check(data, Language.ALL)
        assert lint_result.passed

    def test_correct_git_checkout_minimal_whitespace(self):
        data: dict[str, str | list[str]] = {}
        # Minimal whitespace but still valid Docker syntax
        data['dockerfile'] = (
            'RUN git init&&git remote add origin ${SWEBENCH_REPO}&&git fetch --depth 1 origin ${SWEBENCH_COMMIT_HASH}&&git checkout FETCH_HEAD&&git remote remove origin'
        )
        lint_result = DockerFileGitCheckoutRule().check(data, Language.ALL)
        assert lint_result.passed

    def test_correct_git_checkout_different_indentation(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = """RUN git init && \\
        git remote add origin ${SWEBENCH_REPO} && \\
        git fetch --depth 1 origin ${SWEBENCH_COMMIT_HASH} && \\
        git checkout FETCH_HEAD && \\
        git remote remove origin"""
        lint_result = DockerFileGitCheckoutRule().check(data, Language.ALL)
        assert lint_result.passed

    def test_correct_git_checkout_in_full_dockerfile(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = """FROM alpine:3.22
RUN apk add --no-cache git
RUN git init && \\
  git remote add origin ${SWEBENCH_REPO} && \\
  git fetch --depth 1 origin ${SWEBENCH_COMMIT_HASH} && \\
  git checkout FETCH_HEAD && \\
  git remote remove origin
WORKDIR /app
CMD ["sh"]"""
        lint_result = DockerFileGitCheckoutRule().check(data, Language.ALL)
        assert lint_result.passed

    def test_incorrect_git_checkout(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = 'RUN git clone ${SWEBENCH_REPO} ${SWEBENCH_COMMIT_HASH}'
        lint_result = DockerFileGitCheckoutRule().check(data, Language.ALL)
        assert not lint_result.passed

    def test_incorrect_git_checkout_missing_commands(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = (
            'RUN git init && git remote add origin ${SWEBENCH_REPO} && git fetch origin'
        )
        lint_result = DockerFileGitCheckoutRule().check(data, Language.ALL)
        assert not lint_result.passed

    def test_incorrect_git_checkout_wrong_order(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = (
            'RUN git init && git fetch --depth 1 origin ${SWEBENCH_COMMIT_HASH} && git remote add origin ${SWEBENCH_REPO} && git checkout FETCH_HEAD && git remote remove origin'
        )
        lint_result = DockerFileGitCheckoutRule().check(data, Language.ALL)
        assert not lint_result.passed


class TestDockerFileTestbedPermission:
    def test_correct_testbed_permission(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = 'RUN chmod 777 /testbed'
        lint_result = DockerfileTestbedPermissionRule().check(data, Language.ALL)
        assert lint_result.passed

    def test_correct_testbed_permission_uppercase(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = 'RUN CHMOD 777 /testbed'
        lint_result = DockerfileTestbedPermissionRule().check(data, Language.ALL)
        assert lint_result.passed

    def test_incorrect_testbed_permission(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = 'RUN chmod 666 /testbed'
        lint_result = DockerfileTestbedPermissionRule().check(data, Language.ALL)
        assert not lint_result.passed


class TestDockerfileWorkdir:
    def test_correct_workdir(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = 'FROM alpine:3.22\nWORKDIR /testbed'
        lint_result = DockerfileWorkdirRule().check(data, Language.ALL)
        assert lint_result.passed

    def test_correct_workdir_with_extra_whitespace(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = 'FROM alpine:3.22\nWORKDIR  /testbed'
        lint_result = DockerfileWorkdirRule().check(data, Language.ALL)
        assert lint_result.passed

    def test_missing_workdir(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = "FROM alpine:3.22\nRUN echo 'Hello'"
        lint_result = DockerfileWorkdirRule().check(data, Language.ALL)
        assert not lint_result.passed
        assert "Add 'WORKDIR /testbed'" in lint_result.fix

    def test_incorrect_workdir(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = 'FROM alpine:3.22\nWORKDIR /app'
        lint_result = DockerfileWorkdirRule().check(data, Language.ALL)
        assert not lint_result.passed
        assert 'Set WORKDIR to /testbed' in lint_result.fix

    def test_multiple_workdir_one_correct(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = 'FROM alpine:3.22\nWORKDIR /app\nWORKDIR /testbed'
        lint_result = DockerfileWorkdirRule().check(data, Language.ALL)
        assert lint_result.passed

    def test_multiple_workdir_none_correct(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = 'FROM alpine:3.22\nWORKDIR /app\nWORKDIR /usr/src'
        lint_result = DockerfileWorkdirRule().check(data, Language.ALL)
        assert not lint_result.passed

    def test_workdir_with_trailing_slash(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = 'FROM alpine:3.22\nWORKDIR /testbed/'
        lint_result = DockerfileWorkdirRule().check(data, Language.ALL)
        assert not lint_result.passed


class TestDockerfileArgs:
    def test_correct_arg_without_default(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = (
            'FROM alpine:3.22\nARG SWEBENCH_COMMIT_HASH\nRUN echo ${SWEBENCH_COMMIT_HASH}'
        )
        lint_result = DockerfileArgsRule().check(data, Language.ALL)
        assert lint_result.passed

    def test_correct_arg_lowercase_dockerfile(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = (
            'FROM alpine:3.22\narg SWEBENCH_COMMIT_HASH\nRUN echo ${SWEBENCH_COMMIT_HASH}'
        )
        lint_result = DockerfileArgsRule().check(data, Language.ALL)
        assert lint_result.passed

    def test_correct_arg_with_whitespace(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = (
            'FROM alpine:3.22\n  ARG   SWEBENCH_COMMIT_HASH  \nRUN echo ${SWEBENCH_COMMIT_HASH}'
        )
        lint_result = DockerfileArgsRule().check(data, Language.ALL)
        assert lint_result.passed

    def test_missing_arg(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = "FROM alpine:3.22\nRUN echo 'Hello'"
        lint_result = DockerfileArgsRule().check(data, Language.ALL)
        assert not lint_result.passed
        assert "Add 'ARG SWEBENCH_COMMIT_HASH'" in lint_result.fix

    def test_arg_with_default_value(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = (
            'FROM alpine:3.22\nARG SWEBENCH_COMMIT_HASH=abc123\nRUN echo ${SWEBENCH_COMMIT_HASH}'
        )
        lint_result = DockerfileArgsRule().check(data, Language.ALL)
        assert not lint_result.passed
        assert 'Remove the default value' in lint_result.fix

    def test_arg_with_empty_default_value(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = (
            'FROM alpine:3.22\nARG SWEBENCH_COMMIT_HASH=\nRUN echo ${SWEBENCH_COMMIT_HASH}'
        )
        lint_result = DockerfileArgsRule().check(data, Language.ALL)
        assert not lint_result.passed
        assert 'Remove the default value' in lint_result.fix

    def test_arg_with_quoted_default_value(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = (
            'FROM alpine:3.22\nARG SWEBENCH_COMMIT_HASH="abc123"\nRUN echo ${SWEBENCH_COMMIT_HASH}'
        )
        lint_result = DockerfileArgsRule().check(data, Language.ALL)
        assert not lint_result.passed
        assert 'Remove the default value' in lint_result.fix

    def test_multiple_args_one_is_swebench(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = (
            'FROM alpine:3.22\nARG OTHER_ARG=value\nARG SWEBENCH_COMMIT_HASH\nARG ANOTHER_ARG'
        )
        lint_result = DockerfileArgsRule().check(data, Language.ALL)
        assert lint_result.passed


class TestDockerfileEnvvars:
    def test_correct_env_with_value(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = (
            'FROM alpine:3.22\nENV SWEBENCH_REPO=https://github.com/astral-sh/ruff.git\nRUN echo ${SWEBENCH_REPO}'
        )
        lint_result = DockerfileEnvvarsRule().check(data, Language.ALL)
        assert lint_result.passed

    def test_correct_env_lowercase(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = (
            'FROM alpine:3.22\nenv SWEBENCH_REPO=https://github.com/astral-sh/ruff.git\nRUN echo ${SWEBENCH_REPO}'
        )
        lint_result = DockerfileEnvvarsRule().check(data, Language.ALL)
        assert lint_result.passed

    def test_correct_env_with_whitespace(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = (
            'FROM alpine:3.22\n  ENV SWEBENCH_REPO=https://github.com/astral-sh/ruff.git  \nRUN echo ${SWEBENCH_REPO}'
        )
        lint_result = DockerfileEnvvarsRule().check(data, Language.ALL)
        assert lint_result.passed

    def test_missing_env(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = "FROM alpine:3.22\nRUN echo 'Hello'"
        lint_result = DockerfileEnvvarsRule().check(data, Language.ALL)
        assert not lint_result.passed
        assert 'SWEBENCH_REPO' in lint_result.fix
        assert 'ENV SWEBENCH_REPO=' in lint_result.fix

    def test_env_without_value(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = (
            'FROM alpine:3.22\nENV SWEBENCH_REPO\nRUN echo ${SWEBENCH_REPO}'
        )
        lint_result = DockerfileEnvvarsRule().check(data, Language.ALL)
        assert not lint_result.passed

    def test_multiple_envs_with_swebench_repo(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = (
            'FROM alpine:3.22\nENV OTHER_VAR=value\nENV SWEBENCH_REPO=https://github.com/test/repo.git\nENV ANOTHER_VAR=value2'
        )
        lint_result = DockerfileEnvvarsRule().check(data, Language.ALL)
        assert lint_result.passed

    def test_env_with_different_repo_url(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = (
            'FROM alpine:3.22\nENV SWEBENCH_REPO=https://github.com/example/project.git'
        )
        lint_result = DockerfileEnvvarsRule().check(data, Language.ALL)
        assert lint_result.passed


class TestScriptNoInstall:
    def test_no_install_commands(self):
        data: dict[str, str | list[str]] = {}
        data['test_script'] = '#! /usr/bin/env bash\nset -euxo pipefail\npytest\n'
        lint_result = TestScriptNoInstallRule().check(data, Language.ALL)
        assert lint_result.passed

    def test_clean_script_with_various_commands(self):
        data: dict[str, str | list[str]] = {}
        data['test_script'] = (
            '#! /usr/bin/env bash\nset -euxo pipefail\ncd /testbed\nexport ENV=test\npytest -v\n'
        )
        lint_result = TestScriptNoInstallRule().check(data, Language.ALL)
        assert lint_result.passed

    @pytest.mark.parametrize(
        'install_command',
        [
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
            'gradle install',
        ],
    )
    def test_install_command_detected(self, install_command):
        data: dict[str, str | list[str]] = {}
        data['test_script'] = (
            f'#! /usr/bin/env bash\nset -euxo pipefail\n{install_command} package\npytest\n'
        )
        lint_result = TestScriptNoInstallRule().check(data, Language.ALL)
        assert not lint_result.passed
        assert install_command in lint_result.fix
        assert 'Dockerfile' in lint_result.fix

    def test_apt_get_install_with_flags(self):
        data: dict[str, str | list[str]] = {}
        data['test_script'] = (
            '#! /usr/bin/env bash\nset -euxo pipefail\napt-get install -y curl\npytest\n'
        )
        lint_result = TestScriptNoInstallRule().check(data, Language.ALL)
        assert not lint_result.passed

    def test_pip_install_requirements(self):
        data: dict[str, str | list[str]] = {}
        data['test_script'] = (
            '#! /usr/bin/env bash\nset -euxo pipefail\npip install -r requirements.txt\npytest\n'
        )
        lint_result = TestScriptNoInstallRule().check(data, Language.ALL)
        assert not lint_result.passed

    def test_npm_install_dependencies(self):
        data: dict[str, str | list[str]] = {}
        data['test_script'] = (
            '#! /usr/bin/env bash\nset -euxo pipefail\nnpm install\nnpm test\n'
        )
        lint_result = TestScriptNoInstallRule().check(data, Language.ALL)
        assert not lint_result.passed

    def test_cargo_install_in_middle(self):
        data: dict[str, str | list[str]] = {}
        data['test_script'] = (
            '#! /usr/bin/env bash\nset -euxo pipefail\ncd /app\ncargo install tool\ncargo test\n'
        )
        lint_result = TestScriptNoInstallRule().check(data, Language.ALL)
        assert not lint_result.passed

    def test_yarn_add_dev_dependency(self):
        data: dict[str, str | list[str]] = {}
        data['test_script'] = (
            '#! /usr/bin/env bash\nset -euxo pipefail\nyarn add --dev jest\nyarn test\n'
        )
        lint_result = TestScriptNoInstallRule().check(data, Language.ALL)
        assert not lint_result.passed

    def test_multiple_install_commands(self):
        data: dict[str, str | list[str]] = {}
        data['test_script'] = (
            '#! /usr/bin/env bash\nset -euxo pipefail\napt-get install -y git\npip install pytest\npytest\n'
        )
        lint_result = TestScriptNoInstallRule().check(data, Language.ALL)
        assert not lint_result.passed
        assert 'apt-get install' in lint_result.fix

    def test_commented_install_command_still_detected(self):
        data: dict[str, str | list[str]] = {}
        data['test_script'] = (
            '#! /usr/bin/env bash\nset -euxo pipefail\n# pip install package\npytest\n'
        )
        lint_result = TestScriptNoInstallRule().check(data, Language.ALL)
        assert not lint_result.passed

    def test_words_containing_install_are_ok(self):
        data: dict[str, str | list[str]] = {}
        data['test_script'] = (
            "#! /usr/bin/env bash\nset -euxo pipefail\n# Run tests after installation\necho 'reinstall if needed'\npytest\n"
        )
        lint_result = TestScriptNoInstallRule().check(data, Language.ALL)
        assert lint_result.passed


class TestScriptNoDockerCommands:
    def test_no_docker_commands(self):
        data: dict[str, str | list[str]] = {}
        data['test_script'] = '#! /usr/bin/env bash\nset -euxo pipefail\npytest\n'
        lint_result = TestScriptNoDockerCommandsRule().check(data, Language.ALL)
        assert lint_result.passed

    def test_clean_script_with_various_commands(self):
        data: dict[str, str | list[str]] = {}
        data['test_script'] = (
            "#! /usr/bin/env bash\nset -euxo pipefail\ncd /testbed\nexport ENV=test\npytest -v\necho 'Tests complete'\n"
        )
        lint_result = TestScriptNoDockerCommandsRule().check(data, Language.ALL)
        assert lint_result.passed

    @pytest.mark.parametrize(
        'docker_command',
        [
            'docker build',
            'docker run',
            'docker pull',
            'docker push',
            'docker-compose',
            'docker exec',
            'docker stop',
            'docker start',
        ],
    )
    def test_docker_command_detected(self, docker_command):
        data: dict[str, str | list[str]] = {}
        data['test_script'] = (
            f'#! /usr/bin/env bash\nset -euxo pipefail\n{docker_command} something\npytest\n'
        )
        lint_result = TestScriptNoDockerCommandsRule().check(data, Language.ALL)
        assert not lint_result.passed
        assert docker_command in lint_result.fix
        assert 'Docker command' in lint_result.fix

    def test_docker_build_with_flags(self):
        data: dict[str, str | list[str]] = {}
        data['test_script'] = (
            '#! /usr/bin/env bash\nset -euxo pipefail\ndocker build -t myimage .\npytest\n'
        )
        lint_result = TestScriptNoDockerCommandsRule().check(data, Language.ALL)
        assert not lint_result.passed

    def test_docker_run_with_options(self):
        data: dict[str, str | list[str]] = {}
        data['test_script'] = (
            '#! /usr/bin/env bash\nset -euxo pipefail\ndocker run -d -p 8080:80 nginx\npytest\n'
        )
        lint_result = TestScriptNoDockerCommandsRule().check(data, Language.ALL)
        assert not lint_result.passed

    def test_docker_compose_up(self):
        data: dict[str, str | list[str]] = {}
        data['test_script'] = (
            '#! /usr/bin/env bash\nset -euxo pipefail\ndocker-compose up -d\npytest\n'
        )
        lint_result = TestScriptNoDockerCommandsRule().check(data, Language.ALL)
        assert not lint_result.passed

    def test_docker_command_in_middle_of_script(self):
        data: dict[str, str | list[str]] = {}
        data['test_script'] = (
            "#! /usr/bin/env bash\nset -euxo pipefail\ncd /app\ndocker exec container pytest\necho 'done'\n"
        )
        lint_result = TestScriptNoDockerCommandsRule().check(data, Language.ALL)
        assert not lint_result.passed

    def test_multiple_docker_commands(self):
        data: dict[str, str | list[str]] = {}
        data['test_script'] = (
            '#! /usr/bin/env bash\nset -euxo pipefail\ndocker build -t test .\ndocker run test\npytest\n'
        )
        lint_result = TestScriptNoDockerCommandsRule().check(data, Language.ALL)
        assert not lint_result.passed
        assert 'docker build' in lint_result.fix

    def test_commented_docker_command_still_detected(self):
        data: dict[str, str | list[str]] = {}
        data['test_script'] = (
            '#! /usr/bin/env bash\nset -euxo pipefail\n# docker run test\npytest\n'
        )
        lint_result = TestScriptNoDockerCommandsRule().check(data, Language.ALL)
        assert not lint_result.passed

    def test_words_containing_docker_are_ok(self):
        data: dict[str, str | list[str]] = {}
        data['test_script'] = (
            "#! /usr/bin/env bash\nset -euxo pipefail\n# This test uses a dockerized environment\necho 'docker-like setup'\npytest\n"
        )
        lint_result = TestScriptNoDockerCommandsRule().check(data, Language.ALL)
        assert lint_result.passed


class TestDockerFileNoClone:
    def test_no_git_clone(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = (
            'FROM alpine:3.22\nRUN apk add --no-cache git\nRUN git init && git remote add origin ${SWEBENCH_REPO}'
        )
        lint_result = DockerFileNoCloneRule().check(data, Language.ALL)
        assert lint_result.passed

    def test_correct_git_pattern_no_clone(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = (
            'RUN git init && git remote add origin ${SWEBENCH_REPO} && git fetch --depth 1 origin ${SWEBENCH_COMMIT_HASH} && git checkout FETCH_HEAD && git remote remove origin'
        )
        lint_result = DockerFileNoCloneRule().check(data, Language.ALL)
        assert lint_result.passed

    def test_git_clone_detected(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = (
            'FROM alpine:3.22\nRUN git clone https://github.com/example/repo.git'
        )
        lint_result = DockerFileNoCloneRule().check(data, Language.ALL)
        assert not lint_result.passed
        assert 'git clone' in lint_result.fix
        assert 'git init' in lint_result.fix

    def test_git_clone_with_options(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = (
            'FROM alpine:3.22\nRUN git clone --depth 1 https://github.com/example/repo.git'
        )
        lint_result = DockerFileNoCloneRule().check(data, Language.ALL)
        assert not lint_result.passed

    def test_git_clone_with_destination(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = (
            'FROM alpine:3.22\nRUN git clone https://github.com/example/repo.git /app'
        )
        lint_result = DockerFileNoCloneRule().check(data, Language.ALL)
        assert not lint_result.passed

    def test_git_clone_uppercase(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = (
            'FROM alpine:3.22\nRUN GIT CLONE https://github.com/example/repo.git'
        )
        lint_result = DockerFileNoCloneRule().check(data, Language.ALL)
        assert not lint_result.passed

    def test_git_clone_mixed_case(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = (
            'FROM alpine:3.22\nRUN Git Clone https://github.com/example/repo.git'
        )
        lint_result = DockerFileNoCloneRule().check(data, Language.ALL)
        assert not lint_result.passed

    def test_git_clone_in_middle_of_dockerfile(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = (
            'FROM alpine:3.22\nRUN apk add git\nRUN git clone ${SWEBENCH_REPO}\nWORKDIR /app'
        )
        lint_result = DockerFileNoCloneRule().check(data, Language.ALL)
        assert not lint_result.passed

    def test_git_clone_with_whitespace(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = (
            'FROM alpine:3.22\nRUN   git   clone   https://github.com/example/repo.git'
        )
        lint_result = DockerFileNoCloneRule().check(data, Language.ALL)
        assert not lint_result.passed

    def test_commented_git_clone_detected(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = (
            "FROM alpine:3.22\n# RUN git clone https://github.com/example/repo.git\nRUN echo 'test'"
        )
        lint_result = DockerFileNoCloneRule().check(data, Language.ALL)
        assert not lint_result.passed

    def test_words_containing_clone_are_ok(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = (
            "FROM alpine:3.22\nRUN echo 'This is a clone-like setup'\nRUN echo 'cyclone weather'"
        )
        lint_result = DockerFileNoCloneRule().check(data, Language.ALL)
        assert lint_result.passed

    def test_multiple_lines_with_git_clone(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = (
            'FROM alpine:3.22\nRUN apk add git && \\\n    git clone https://github.com/example/repo.git && \\\n    cd repo'
        )
        lint_result = DockerFileNoCloneRule().check(data, Language.ALL)
        assert not lint_result.passed


class TestDockerfileHadolintRule:
    @patch('shutil.which')
    def test_docker_not_available(self, mock_which):
        """Test that rule passes when docker is not available"""
        mock_which.return_value = None
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = 'FROM alpine:3.22\nRUN echo "Hello, World!"'
        lint_result = DockerfileHadolintRule().check(data, Language.ALL)
        assert lint_result.passed
        mock_which.assert_called_once_with('docker')

    @patch('subprocess.run')
    @patch('shutil.which')
    def test_no_hadolint_errors(self, mock_which, mock_subprocess):
        """Test that rule passes when hadolint returns no errors"""
        mock_which.return_value = '/usr/bin/docker'
        mock_result = MagicMock()
        mock_result.stdout = ''
        mock_result.stderr = ''
        mock_subprocess.return_value = mock_result

        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = 'FROM alpine:3.22\nRUN echo "Hello, World!"'
        lint_result = DockerfileHadolintRule().check(data, Language.ALL)
        assert lint_result.passed

    @patch('subprocess.run')
    @patch('shutil.which')
    def test_hadolint_critical_error_with_unexpected(self, mock_which, mock_subprocess):
        """Test critical severity when hadolint reports unexpected/expecting error"""
        mock_which.return_value = '/usr/bin/docker'
        mock_result = MagicMock()
        mock_result.stdout = '/tmp/Dockerfile:1:1 unexpected token, expecting FROM'
        mock_result.stderr = ''
        mock_subprocess.return_value = mock_result

        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = 'INVALID DOCKERFILE'
        lint_result = DockerfileHadolintRule().check(data, Language.ALL)
        assert not lint_result.passed
        assert lint_result.severity == Severity.CRITICAL
        assert 'unexpected token' in lint_result.fix
        assert 'expecting' in lint_result.fix

    @patch('subprocess.run')
    @patch('shutil.which')
    def test_hadolint_critical_error_with_error_keyword(
        self, mock_which, mock_subprocess
    ):
        """Test critical severity when hadolint output contains 'error:'"""
        mock_which.return_value = '/usr/bin/docker'
        mock_result = MagicMock()
        mock_result.stdout = ''
        mock_result.stderr = 'error: Failed to parse Dockerfile'
        mock_subprocess.return_value = mock_result

        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = 'INVALID DOCKERFILE'
        lint_result = DockerfileHadolintRule().check(data, Language.ALL)
        assert not lint_result.passed
        assert lint_result.severity == Severity.CRITICAL
        assert 'error:' in lint_result.fix.lower()

    @patch('subprocess.run')
    @patch('shutil.which')
    def test_hadolint_warning_severity(self, mock_which, mock_subprocess):
        """Test high severity when hadolint output contains 'warning:'"""
        mock_which.return_value = '/usr/bin/docker'
        mock_result = MagicMock()
        mock_result.stdout = '/tmp/Dockerfile:5 warning: Some warning message'
        mock_result.stderr = ''
        mock_subprocess.return_value = mock_result

        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = 'FROM alpine:3.22\nRUN apt-get update'
        lint_result = DockerfileHadolintRule().check(data, Language.ALL)
        assert not lint_result.passed
        assert lint_result.severity == Severity.HIGH
        assert 'warning:' in lint_result.fix.lower()

    @patch('subprocess.run')
    @patch('shutil.which')
    def test_hadolint_info_severity(self, mock_which, mock_subprocess):
        """Test medium severity when hadolint output contains 'info:'"""
        mock_which.return_value = '/usr/bin/docker'
        mock_result = MagicMock()
        mock_result.stdout = '/tmp/Dockerfile:3 info: Some informational message'
        mock_result.stderr = ''
        mock_subprocess.return_value = mock_result

        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = 'FROM alpine:3.22\nRUN echo "test"'
        lint_result = DockerfileHadolintRule().check(data, Language.ALL)
        assert not lint_result.passed
        assert lint_result.severity == Severity.MEDIUM
        assert 'info:' in lint_result.fix.lower()

    @patch('subprocess.run')
    @patch('shutil.which')
    def test_hadolint_default_medium_severity(self, mock_which, mock_subprocess):
        """Test default medium severity when no specific keywords found"""
        mock_which.return_value = '/usr/bin/docker'
        mock_result = MagicMock()
        mock_result.stdout = '/tmp/Dockerfile:2 Some unknown message format'
        mock_result.stderr = ''
        mock_subprocess.return_value = mock_result

        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = 'FROM alpine:3.22\nRUN echo "test"'
        lint_result = DockerfileHadolintRule().check(data, Language.ALL)
        assert not lint_result.passed
        assert lint_result.severity == Severity.MEDIUM

    @patch('subprocess.run')
    @patch('shutil.which')
    def test_hadolint_combined_stdout_stderr(self, mock_which, mock_subprocess):
        """Test that both stdout and stderr are combined in output"""
        mock_which.return_value = '/usr/bin/docker'
        mock_result = MagicMock()
        mock_result.stdout = 'stdout message'
        mock_result.stderr = 'stderr message'
        mock_subprocess.return_value = mock_result

        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = 'FROM alpine:3.22'
        lint_result = DockerfileHadolintRule().check(data, Language.ALL)
        assert not lint_result.passed
        assert 'stdout message' in lint_result.fix
        assert 'stderr message' in lint_result.fix

    @patch('subprocess.run')
    @patch('shutil.which')
    def test_hadolint_multiple_errors(self, mock_which, mock_subprocess):
        """Test handling of multiple hadolint errors"""
        mock_which.return_value = '/usr/bin/docker'
        mock_result = MagicMock()
        mock_result.stdout = """/tmp/Dockerfile:1 DL3000 warning: Use absolute WORKDIR
/tmp/Dockerfile:2 DL3001 info: Consider pinning versions
/tmp/Dockerfile:3 DL3002 error: Last USER should not be root"""
        mock_result.stderr = ''
        mock_subprocess.return_value = mock_result

        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = 'FROM alpine:3.22\nWORKDIR relative\nUSER root'
        lint_result = DockerfileHadolintRule().check(data, Language.ALL)
        assert not lint_result.passed
        assert 'DL3000' in lint_result.fix
        assert 'DL3001' in lint_result.fix
        assert 'DL3002' in lint_result.fix
        # Should be critical due to 'error:' keyword
        assert lint_result.severity == Severity.CRITICAL

    @patch('subprocess.run')
    @patch('shutil.which')
    def test_hadolint_ignored_error_codes_in_command(self, mock_which, mock_subprocess):
        """Test that ignored error codes are passed to hadolint command"""
        mock_which.return_value = '/usr/bin/docker'
        mock_result = MagicMock()
        mock_result.stdout = ''
        mock_result.stderr = ''
        mock_subprocess.return_value = mock_result

        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = 'FROM alpine:3.22'
        DockerfileHadolintRule().check(data, Language.ALL)

        # Verify subprocess.run was called with correct ignore codes
        call_args = mock_subprocess.call_args
        cmd = call_args[0][0]
        assert 'HADOLINT_IGNORE=' in cmd
        assert 'DL3020' in cmd  # ADD rule
        assert 'DL3007' in cmd  # no latest rule
        assert 'DL3029' in cmd  # no platform rule
        assert 'DL3018' in cmd  # apk pin
        assert 'DL3008' in cmd  # apt pin
        assert 'DL3059' in cmd  # multiple run

    @patch('os.unlink')
    @patch('subprocess.run')
    @patch('shutil.which')
    def test_temp_file_cleanup_on_success(
        self, mock_which, mock_subprocess, mock_unlink
    ):
        """Test that temporary file is cleaned up after successful check"""
        mock_which.return_value = '/usr/bin/docker'
        mock_result = MagicMock()
        mock_result.stdout = ''
        mock_result.stderr = ''
        mock_subprocess.return_value = mock_result

        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = 'FROM alpine:3.22'
        DockerfileHadolintRule().check(data, Language.ALL)

        # Verify temp file was created and cleaned up
        assert mock_unlink.called

    @patch('os.unlink')
    @patch('subprocess.run')
    @patch('shutil.which')
    def test_temp_file_cleanup_on_error(self, mock_which, mock_subprocess, mock_unlink):
        """Test that temporary file is cleaned up even when hadolint reports errors"""
        mock_which.return_value = '/usr/bin/docker'
        mock_result = MagicMock()
        mock_result.stdout = 'error: syntax error'
        mock_result.stderr = ''
        mock_subprocess.return_value = mock_result

        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = 'INVALID'
        DockerfileHadolintRule().check(data, Language.ALL)

        # Verify temp file was cleaned up even with errors
        assert mock_unlink.called

    @patch('subprocess.run')
    @patch('shutil.which')
    def test_hadolint_with_complex_dockerfile(self, mock_which, mock_subprocess):
        """Test hadolint with a complex multi-line Dockerfile"""
        mock_which.return_value = '/usr/bin/docker'
        mock_result = MagicMock()
        mock_result.stdout = ''
        mock_result.stderr = ''
        mock_subprocess.return_value = mock_result

        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = """FROM alpine:3.22
ARG SWEBENCH_COMMIT_HASH
ENV SWEBENCH_REPO=https://github.com/test/repo.git
RUN apk add --no-cache git
RUN git init && \\
  git remote add origin ${SWEBENCH_REPO} && \\
  git fetch --depth 1 origin ${SWEBENCH_COMMIT_HASH} && \\
  git checkout FETCH_HEAD && \\
  git remote remove origin
WORKDIR /testbed
RUN chmod 777 /testbed"""

        lint_result = DockerfileHadolintRule().check(data, Language.ALL)
        assert lint_result.passed


class TestParseFiles:
    def test_parse_files_success(self, tmp_path):
        """Test successful parsing of both dockerfile and test_script"""
        # Create temporary files
        dockerfile_path = tmp_path / 'Dockerfile'
        test_script_path = tmp_path / 'test.sh'

        dockerfile_content = 'FROM alpine:3.22\nRUN echo "Hello, World!"'
        test_script_content = '#! /usr/bin/env bash\nset -euxo pipefail\npytest\n'

        dockerfile_path.write_text(dockerfile_content)
        test_script_path.write_text(test_script_content)

        # Parse files
        result = parse_files(str(dockerfile_path), str(test_script_path))

        # Verify results
        assert 'dockerfile' in result
        assert 'test_script' in result
        assert result['dockerfile'] == dockerfile_content
        assert result['test_script'] == test_script_content

    def test_parse_files_missing_dockerfile(self, tmp_path):
        """Test that missing dockerfile causes sys.exit(1)"""
        # Create only test_script
        test_script_path = tmp_path / 'test.sh'
        test_script_path.write_text('#! /usr/bin/env bash\npytest\n')

        # Non-existent dockerfile
        dockerfile_path = tmp_path / 'Dockerfile'

        # Should exit with code 1
        with pytest.raises(SystemExit) as exc_info:
            parse_files(str(dockerfile_path), str(test_script_path))
        assert exc_info.value.code == 1

    def test_parse_files_missing_test_script(self, tmp_path):
        """Test that missing test_script causes sys.exit(1)"""
        # Create only dockerfile
        dockerfile_path = tmp_path / 'Dockerfile'
        dockerfile_path.write_text('FROM alpine:3.22\n')

        # Non-existent test_script
        test_script_path = tmp_path / 'test.sh'

        # Should exit with code 1
        with pytest.raises(SystemExit) as exc_info:
            parse_files(str(dockerfile_path), str(test_script_path))
        assert exc_info.value.code == 1

    def test_parse_files_both_files_missing(self, tmp_path):
        """Test that both files missing causes sys.exit(1)"""
        # Non-existent paths
        dockerfile_path = tmp_path / 'Dockerfile'
        test_script_path = tmp_path / 'test.sh'

        # Should exit with code 1 (dockerfile checked first)
        with pytest.raises(SystemExit) as exc_info:
            parse_files(str(dockerfile_path), str(test_script_path))
        assert exc_info.value.code == 1

    def test_parse_files_empty_dockerfile(self, tmp_path, caplog):
        """Test parsing empty dockerfile logs a warning"""
        dockerfile_path = tmp_path / 'Dockerfile'
        test_script_path = tmp_path / 'test.sh'

        dockerfile_path.write_text('')
        test_script_path.write_text('#! /usr/bin/env bash\npytest\n')

        result = parse_files(str(dockerfile_path), str(test_script_path))

        assert result['dockerfile'] == ''
        assert result['test_script'] == '#! /usr/bin/env bash\npytest\n'
        # Check that warning was logged
        assert any(
            'is empty' in record.message and str(dockerfile_path) in record.message
            for record in caplog.records
        )

    def test_parse_files_empty_test_script(self, tmp_path, caplog):
        """Test parsing empty test_script logs a warning"""
        dockerfile_path = tmp_path / 'Dockerfile'
        test_script_path = tmp_path / 'test.sh'

        dockerfile_path.write_text('FROM alpine:3.22\n')
        test_script_path.write_text('')

        result = parse_files(str(dockerfile_path), str(test_script_path))

        assert result['dockerfile'] == 'FROM alpine:3.22\n'
        assert result['test_script'] == ''
        # Check that warning was logged
        assert any(
            'is empty' in record.message and str(test_script_path) in record.message
            for record in caplog.records
        )

    def test_parse_files_both_empty(self, tmp_path, caplog):
        """Test parsing both empty files logs warnings for both"""
        dockerfile_path = tmp_path / 'Dockerfile'
        test_script_path = tmp_path / 'test.sh'

        dockerfile_path.write_text('')
        test_script_path.write_text('')

        result = parse_files(str(dockerfile_path), str(test_script_path))

        assert result['dockerfile'] == ''
        assert result['test_script'] == ''
        # Check that warnings were logged for both files
        assert any(
            'is empty' in record.message and str(dockerfile_path) in record.message
            for record in caplog.records
        )
        assert any(
            'is empty' in record.message and str(test_script_path) in record.message
            for record in caplog.records
        )

    def test_parse_files_multiline_content(self, tmp_path):
        """Test parsing files with complex multiline content"""
        dockerfile_path = tmp_path / 'Dockerfile'
        test_script_path = tmp_path / 'test.sh'

        dockerfile_content = """FROM alpine:3.22
ARG SWEBENCH_COMMIT_HASH
ENV SWEBENCH_REPO=https://github.com/test/repo.git
RUN apk add --no-cache git
RUN git init && \\
  git remote add origin ${SWEBENCH_REPO} && \\
  git fetch --depth 1 origin ${SWEBENCH_COMMIT_HASH} && \\
  git checkout FETCH_HEAD && \\
  git remote remove origin
WORKDIR /testbed"""

        test_script_content = """#! /usr/bin/env bash
set -euxo pipefail

cd /testbed
export TEST_ENV=1
pytest -v --cov
"""

        dockerfile_path.write_text(dockerfile_content)
        test_script_path.write_text(test_script_content)

        result = parse_files(str(dockerfile_path), str(test_script_path))

        assert result['dockerfile'] == dockerfile_content
        assert result['test_script'] == test_script_content

    def test_parse_files_with_special_characters(self, tmp_path):
        """Test parsing files with special characters"""
        dockerfile_path = tmp_path / 'Dockerfile'
        test_script_path = tmp_path / 'test.sh'

        dockerfile_content = 'FROM alpine:3.22\nRUN echo "Hello $USER & friends!"'
        test_script_content = (
            '#! /usr/bin/env bash\necho "Test with $VAR & special chars"\n'
        )

        dockerfile_path.write_text(dockerfile_content)
        test_script_path.write_text(test_script_content)

        result = parse_files(str(dockerfile_path), str(test_script_path))

        assert result['dockerfile'] == dockerfile_content
        assert result['test_script'] == test_script_content


class TestGetAllRules:
    def test_get_all_rules_returns_list(self):
        """Test that get_all_rules returns a list"""

        rules = get_all_rules()
        assert isinstance(rules, list)

    def test_get_all_rules_contains_rule_classes(self):
        """Test that all returned items are Rule subclasses"""

        rules = get_all_rules()
        assert len(rules) > 0
        for rule_class in rules:
            assert inspect.isclass(rule_class)
            assert issubclass(rule_class, Rule)
            assert rule_class != Rule

    def test_get_all_rules_includes_known_rules(self):
        """Test that get_all_rules includes known rule classes"""

        rules = get_all_rules()
        rule_names = [rule.__name__ for rule in rules]

        # Check for some known rules
        assert 'TestScriptHeaderRule' in rule_names
        assert 'DockerfileBaseImageRule' in rule_names
        assert 'DockerFileGitCheckoutRule' in rule_names
        assert 'DockerfileWorkdirRule' in rule_names

    def test_get_all_rules_excludes_base_rule(self):
        """Test that base Rule class is excluded"""

        rules = get_all_rules()
        assert Rule not in rules


class TestDisplay:
    def test_display_with_all_passed_results(self, caplog):
        """Test display when all lint results passed"""

        results = [
            LintResult(passed=True, severity=Severity.LOW, rule_name='Rule1'),
            LintResult(passed=True, severity=Severity.MEDIUM, rule_name='Rule2'),
            LintResult(passed=True, severity=Severity.HIGH, rule_name='Rule3'),
        ]

        with caplog.at_level(logging.INFO):
            display(results)

        # Should show summary with all passed
        assert '3/3 passed' in caplog.text

    def test_display_with_failed_results(self, caplog):
        """Test display when some lint results failed"""

        results = [
            LintResult(
                passed=False, severity=Severity.HIGH, rule_name='Rule1', fix='Fix it'
            ),
            LintResult(passed=True, severity=Severity.LOW, rule_name='Rule2'),
        ]

        with caplog.at_level(logging.INFO):
            display(results)

        # Should show summary with failures
        assert '1/2 passed' in caplog.text
        assert 'Rule1' in caplog.text

    def test_display_with_critical_severity_logs_error(self, caplog):
        """Test that critical severity results are logged at ERROR level"""

        results = [
            LintResult(
                passed=False,
                severity=Severity.CRITICAL,
                rule_name='CriticalRule',
                fix='Critical fix',
            ),
        ]

        with caplog.at_level(logging.ERROR):
            display(results)

        # Check that error level was used
        assert any(record.levelname == 'ERROR' for record in caplog.records)
        assert 'CriticalRule' in caplog.text

    def test_display_with_high_severity_logs_warning(self, caplog):
        """Test that high severity results are logged at WARNING level"""

        results = [
            LintResult(
                passed=False,
                severity=Severity.HIGH,
                rule_name='HighRule',
                fix='High fix',
            ),
        ]

        with caplog.at_level(logging.WARNING):
            display(results)

        # Check that warning level was used
        assert any(record.levelname == 'WARNING' for record in caplog.records)
        assert 'HighRule' in caplog.text

    def test_display_with_medium_severity_logs_warning(self, caplog):
        """Test that medium severity results are logged at WARNING level"""

        results = [
            LintResult(
                passed=False,
                severity=Severity.MEDIUM,
                rule_name='MediumRule',
                fix='Medium fix',
            ),
        ]

        with caplog.at_level(logging.WARNING):
            display(results)

        # Check that warning level was used
        assert any(record.levelname == 'WARNING' for record in caplog.records)
        assert 'MediumRule' in caplog.text

    def test_display_with_low_severity_logs_info(self, caplog):
        """Test that low severity results are logged at INFO level"""

        results = [
            LintResult(
                passed=False, severity=Severity.LOW, rule_name='LowRule', fix='Low fix'
            ),
        ]

        with caplog.at_level(logging.INFO):
            display(results)

        # Check that info level was used
        assert any(record.levelname == 'INFO' for record in caplog.records)
        assert 'LowRule' in caplog.text

    def test_display_empty_results(self, caplog):
        """Test display with empty results list"""

        results = []

        with caplog.at_level(logging.INFO):
            display(results)

        # Should show 0/0 passed
        assert '0/0 passed' in caplog.text


class TestRun:
    def test_run_executes_all_rules(self, tmp_path):
        """Test that run executes all applicable rules"""

        # Create test files
        dockerfile_path = tmp_path / 'Dockerfile'
        test_script_path = tmp_path / 'test.sh'

        dockerfile_path.write_text('FROM alpine:3.22\nWORKDIR /testbed')
        test_script_path.write_text(
            '#! /usr/bin/env bash\nset -euxo pipefail\npytest\n'
        )

        results = run('python', str(dockerfile_path), str(test_script_path))

        # Should have multiple results
        assert len(results) > 0
        # All results should have rule names
        assert all(result.rule_name for result in results)

    def test_run_filters_by_target_dockerfile(self, tmp_path):
        """Test that run filters rules by target when DOCKERFILE is specified"""

        # Create test files
        dockerfile_path = tmp_path / 'Dockerfile'
        test_script_path = tmp_path / 'test.sh'

        dockerfile_path.write_text('FROM alpine:3.22')
        test_script_path.write_text(
            '#! /usr/bin/env bash\nset -euxo pipefail\npytest\n'
        )

        results = run(
            'python',
            str(dockerfile_path),
            str(test_script_path),
            target=Target.DOCKERFILE,
        )

        # All results should be for DOCKERFILE target
        assert len(results) > 0
        # Check that no test script rules were run by checking rule names
        rule_names = [result.rule_name for result in results]
        assert not any('TestScript' in name for name in rule_names if name)

    def test_run_filters_by_target_test_script(self, tmp_path):
        """Test that run filters rules by target when TEST_SCRIPT is specified"""

        # Create test files
        dockerfile_path = tmp_path / 'Dockerfile'
        test_script_path = tmp_path / 'test.sh'

        dockerfile_path.write_text('FROM alpine:3.22')
        test_script_path.write_text(
            '#! /usr/bin/env bash\nset -euxo pipefail\npytest\n'
        )

        results = run(
            'python',
            str(dockerfile_path),
            str(test_script_path),
            target=Target.TEST_SCRIPT,
        )

        # All results should be for TEST_SCRIPT target
        assert len(results) > 0
        # Check that some test script rules were run
        rule_names = [result.rule_name for result in results]
        assert any('TestScript' in name for name in rule_names if name)

    def test_run_filters_by_language(self, tmp_path):
        """Test that run filters rules by language"""

        # Create test files
        dockerfile_path = tmp_path / 'Dockerfile'
        test_script_path = tmp_path / 'test.sh'

        dockerfile_path.write_text('FROM alpine:3.22')
        test_script_path.write_text(
            '#! /usr/bin/env bash\nset -euxo pipefail\ncargo test\n'
        )

        results_python = run('python', str(dockerfile_path), str(test_script_path))
        results_rust = run('rust', str(dockerfile_path), str(test_script_path))

        # Both should return results (since many rules are Language.ALL)
        assert len(results_python) > 0
        assert len(results_rust) > 0

    def test_run_with_invalid_files(self, tmp_path):
        """Test that run handles missing files appropriately"""

        # Non-existent files
        dockerfile_path = tmp_path / 'Dockerfile'
        test_script_path = tmp_path / 'test.sh'

        # Should raise SystemExit from parse_files
        with pytest.raises(SystemExit):
            run('python', str(dockerfile_path), str(test_script_path))

    def test_run_sets_rule_names(self, tmp_path):
        """Test that run sets rule_name on all results"""

        # Create test files
        dockerfile_path = tmp_path / 'Dockerfile'
        test_script_path = tmp_path / 'test.sh'

        dockerfile_path.write_text('FROM alpine:3.22')
        test_script_path.write_text(
            '#! /usr/bin/env bash\nset -euxo pipefail\npytest\n'
        )

        results = run('python', str(dockerfile_path), str(test_script_path))

        # All results should have rule_name set
        assert all(result.rule_name is not None for result in results)
        assert all(result.rule_name != '' for result in results)


class TestDockerfilePyenvVersion:
    def test_no_pyenv_passes(self):
        """Dockerfile without pyenv should pass."""
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = (
            'FROM astral/uv:0.9.10-python3.13-bookworm-slim\n'
            'WORKDIR /testbed\n'
            'RUN apt update && apt install -y git\n'
        )
        lint_result = DockerfilePyenvVersionRule().check(data, Language.ALL)
        assert lint_result.passed

    def test_pyenv_with_version_pinned_before_passes(self):
        """Pyenv with PYENV_GIT_TAG set before installation should pass."""
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = (
            'FROM astral/uv:0.9.10-python3.13-bookworm-slim\n'
            'WORKDIR /testbed\n'
            'RUN apt update && apt install -y git curl\n'
            'ENV PYENV_GIT_TAG=v2.6.13\n'
            'RUN curl -fsSL https://pyenv.run | bash\n'
        )
        lint_result = DockerfilePyenvVersionRule().check(data, Language.ALL)
        assert lint_result.passed

    def test_pyenv_with_version_no_v_prefix_passes(self):
        """Pyenv with PYENV_GIT_TAG without v prefix should pass."""
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = (
            'FROM astral/uv:0.9.10-python3.13-bookworm-slim\n'
            'ENV PYENV_GIT_TAG=2.6.13\n'
            'RUN curl -fsSL https://pyenv.run | bash\n'
        )
        lint_result = DockerfilePyenvVersionRule().check(data, Language.ALL)
        assert lint_result.passed

    def test_pyenv_missing_version_fails(self):
        """Pyenv without PYENV_GIT_TAG should fail."""
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = (
            'FROM astral/uv:0.9.10-python3.13-bookworm-slim\n'
            'WORKDIR /testbed\n'
            'RUN apt update && apt install -y git curl\n'
            'RUN curl -fsSL https://pyenv.run | bash\n'
        )
        lint_result = DockerfilePyenvVersionRule().check(data, Language.ALL)
        assert not lint_result.passed
        assert 'PYENV_GIT_TAG' in lint_result.fix
        assert 'BEFORE' in lint_result.fix

    def test_pyenv_version_after_install_fails(self):
        """Pyenv with PYENV_GIT_TAG set after installation should fail."""
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = (
            'FROM astral/uv:0.9.10-python3.13-bookworm-slim\n'
            'WORKDIR /testbed\n'
            'RUN curl -fsSL https://pyenv.run | bash\n'
            'ENV PYENV_GIT_TAG=v2.6.13\n'
        )
        lint_result = DockerfilePyenvVersionRule().check(data, Language.ALL)
        assert not lint_result.passed
        assert 'BEFORE' in lint_result.fix

    def test_pyenv_full_dockerfile_example_passes(self):
        """Full Dockerfile example from Slack conversation should pass."""
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = """FROM astral/uv:0.9.10-python3.13-bookworm-slim
WORKDIR /testbed

RUN apt update && apt install -y git curl g++ gcc cpp make libssl-dev openssl zlib1g zlib1g-dev libsqlite3-dev

ENV PYENV_GIT_TAG=v2.6.13
RUN curl -fsSL https://pyenv.run | bash

ENV PYENV_PATH="/root/.pyenv/bin/pyenv"

RUN  ${PYENV_PATH} install 3.5.10

ENV PYTHON_PATH="/root/.pyenv/versions/3.5.10/bin/python"

RUN rm /usr/local/bin/python && cp ${PYTHON_PATH} /usr/local/bin/python

ARG SWEBENCH_COMMIT_HASH
ENV SWEBENCH_REPO=https://github.com/quantopian/zipline

RUN git init && \\
  git remote add origin ${SWEBENCH_REPO} && \\
  git fetch --depth 1 origin ${SWEBENCH_COMMIT_HASH} && \\
  git checkout FETCH_HEAD && \\
  git remote remove origin

RUN ${PYTHON_PATH} -m venv .venv

RUN . .venv/bin/activate && python -m pip install cython==0.26 setuptools-scm==1.15.5 numpy==1.11.1 && pip install -e . --no-deps

WORKDIR /testbed

RUN chmod 777 /testbed

ENTRYPOINT ["tail", "-f", "/dev/null"]"""
        lint_result = DockerfilePyenvVersionRule().check(data, Language.ALL)
        assert lint_result.passed

    def test_pyenv_case_insensitive_url(self):
        """Pyenv URL detection should be case insensitive."""
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = (
            'FROM astral/uv:0.9.10-python3.13-bookworm-slim\n'
            'RUN curl -fsSL https://PYENV.RUN | bash\n'
        )
        lint_result = DockerfilePyenvVersionRule().check(data, Language.ALL)
        assert not lint_result.passed

    def test_pyenv_env_case_insensitive(self):
        """ENV PYENV_GIT_TAG detection should be case insensitive."""
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = (
            'FROM astral/uv:0.9.10-python3.13-bookworm-slim\n'
            'env pyenv_git_tag=v2.6.13\n'
            'RUN curl -fsSL https://pyenv.run | bash\n'
        )
        lint_result = DockerfilePyenvVersionRule().check(data, Language.ALL)
        assert lint_result.passed

    def test_pyenv_with_spaces_in_env(self):
        """ENV with extra spaces should still be detected."""
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = (
            'FROM astral/uv:0.9.10-python3.13-bookworm-slim\n'
            'ENV   PYENV_GIT_TAG  =  v2.6.13\n'
            'RUN curl -fsSL https://pyenv.run | bash\n'
        )
        lint_result = DockerfilePyenvVersionRule().check(data, Language.ALL)
        assert lint_result.passed

    def test_pyenv_full_dockerfile_missing_version_fails(self):
        """Full Dockerfile with pyenv but missing PYENV_GIT_TAG should fail."""
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = """FROM astral/uv:0.9.10-python3.13-bookworm-slim
WORKDIR /testbed

RUN apt update && apt install -y git curl g++ gcc cpp make libssl-dev openssl zlib1g zlib1g-dev libsqlite3-dev

RUN curl -fsSL https://pyenv.run | bash

ENV PYENV_PATH="/root/.pyenv/bin/pyenv"

RUN  ${PYENV_PATH} install 3.5.10

ENV PYTHON_PATH="/root/.pyenv/versions/3.5.10/bin/python"

RUN rm /usr/local/bin/python && cp ${PYTHON_PATH} /usr/local/bin/python

ARG SWEBENCH_COMMIT_HASH
ENV SWEBENCH_REPO=https://github.com/quantopian/zipline

RUN git init && \\
  git remote add origin ${SWEBENCH_REPO} && \\
  git fetch --depth 1 origin ${SWEBENCH_COMMIT_HASH} && \\
  git checkout FETCH_HEAD && \\
  git remote remove origin

RUN ${PYTHON_PATH} -m venv .venv

RUN . .venv/bin/activate && python -m pip install cython==0.26 setuptools-scm==1.15.5 numpy==1.11.1 && pip install -e . --no-deps

WORKDIR /testbed

RUN chmod 777 /testbed

ENTRYPOINT ["tail", "-f", "/dev/null"]"""
        lint_result = DockerfilePyenvVersionRule().check(data, Language.ALL)
        assert not lint_result.passed
        assert 'PYENV_GIT_TAG' in lint_result.fix

    def test_unrelated_dockerfile_passes(self):
        """Dockerfile without pyenv should pass - rule should not raise false positives."""
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = """FROM astral/uv:0.9.10-python3.13-bookworm-slim
WORKDIR /testbed

RUN apt update && apt install -y git curl

ARG SWEBENCH_COMMIT_HASH
ENV SWEBENCH_REPO=https://github.com/astral-sh/ruff

RUN git init && \\
  git remote add origin ${SWEBENCH_REPO} && \\
  git fetch --depth 1 origin ${SWEBENCH_COMMIT_HASH} && \\
  git checkout FETCH_HEAD && \\
  git remote remove origin

RUN uv venv .venv && uv pip install -e .

WORKDIR /testbed

RUN chmod 777 /testbed

ENTRYPOINT ["tail", "-f", "/dev/null"]"""
        lint_result = DockerfilePyenvVersionRule().check(data, Language.ALL)
        assert lint_result.passed


class TestPipInstalledPinnedDepsRule:
    def test_editable_install_passes(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = 'RUN pip install -e .\n'
        lint_result = PipInstallPinnedDepsRule().check(data, Language.ALL)
        assert lint_result.passed

    def test_editable_install_directory_passes(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = 'RUN pip install -e /testbed\n'
        lint_result = PipInstallPinnedDepsRule().check(data, Language.ALL)
        assert lint_result.passed

    def test_all_pinned_dependencies_pass(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = (
            'RUN pip install requests==2.25.1 numpy==1.19.5 pandas==1.2.0\n'
        )
        lint_result = PipInstallPinnedDepsRule().check(data, Language.ALL)
        assert lint_result.passed

    def test_mixed_pinned_and_unpinned_fails(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = 'RUN pip install requests numpy pandas==1.2.0\n'
        lint_result = PipInstallPinnedDepsRule().check(data, Language.ALL)
        assert not lint_result.passed

    def test_unpinned_dependency_fails(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = 'RUN pip install requests numpy pandas\n'
        lint_result = PipInstallPinnedDepsRule().check(data, Language.ALL)
        assert not lint_result.passed

    def test_ge_dependency_fails(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = (
            'RUN pip install requests>=2.25.1 numpy==1.19.5 pandas==2\n'
        )
        lint_result = PipInstallPinnedDepsRule().check(data, Language.ALL)
        assert not lint_result.passed

    def test_le_dependency_fails(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = (
            'RUN pip install requests<=2.25.1 numpy==1.19.5 pandas==2\n'
        )
        lint_result = PipInstallPinnedDepsRule().check(data, Language.ALL)
        assert not lint_result.passed

    def test_flags_not_caught(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = (
            'RUN pip install --no-cache-dir requests==2.25.1 numpy==1.19.5 pandas==1.2.0\n'
        )
        lint_result = PipInstallPinnedDepsRule().check(data, Language.ALL)
        assert lint_result.passed

    def test_multiple_lines_pass(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = (
            'RUN pip install --no-cache-dir \\\nrequests==2.25.1 \\\nnumpy==1.19.5 \\\npandas==1.2.0\n'
        )
        lint_result = PipInstallPinnedDepsRule().check(data, Language.ALL)
        assert lint_result.passed

    def test_single_line_with_ampersand_and_pinned_deps_pass(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = (
            'RUN apt-get update && pip install requests==2.25.1 numpy==1.19.5\n'
        )
        lint_result = PipInstallPinnedDepsRule().check(data, Language.ALL)
        assert lint_result.passed

    def test_multiple_ampersands_with_pinned_deps_pass(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = (
            'RUN apt-get update && apt-get install -y python3 && pip install requests==2.25.1 numpy==1.19.5\n'
        )
        lint_result = PipInstallPinnedDepsRule().check(data, Language.ALL)
        assert lint_result.passed

    def test_ampersand_with_unpinned_deps_fails(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = 'RUN apt-get update && pip install requests numpy\n'
        lint_result = PipInstallPinnedDepsRule().check(data, Language.ALL)
        assert not lint_result.passed

    def test_backslash_continuation_with_pinned_deps_pass(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = (
            'RUN pip install requests==2.25.1 \\\n    numpy==1.19.5 \\\n    pandas==1.2.0\n'
        )
        lint_result = PipInstallPinnedDepsRule().check(data, Language.ALL)
        assert lint_result.passed

    def test_backslash_continuation_with_unpinned_deps_fails(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = 'RUN pip install requests \\\n    numpy \\\n    pandas\n'
        lint_result = PipInstallPinnedDepsRule().check(data, Language.ALL)
        assert not lint_result.passed

    def test_mixed_pinned_and_editable_with_backslash_pass(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = 'RUN pip install requests==2.25.1 \\\n    -e /testbed\n'
        lint_result = PipInstallPinnedDepsRule().check(data, Language.ALL)
        assert lint_result.passed

    def test_ampersand_with_backslash_continuation_pinned_pass(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = (
            'RUN apt-get update && \\\n    pip install requests==2.25.1 \\\n    numpy==1.19.5\n'
        )
        lint_result = PipInstallPinnedDepsRule().check(data, Language.ALL)
        assert lint_result.passed

    def test_ampersand_then_backslash_unpinned_fails(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = (
            'RUN apt-get update && \\\n    pip install requests==3.0 \\\n    numpy\n'
        )
        lint_result = PipInstallPinnedDepsRule().check(data, Language.ALL)
        assert not lint_result.passed

    def test_multiple_pip_installs_on_same_line_with_ampersand_pass(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = (
            'RUN pip install requests==2.25.1 && pip install numpy==1.19.5\n'
        )
        lint_result = PipInstallPinnedDepsRule().check(data, Language.ALL)
        assert lint_result.passed

    def test_multiple_pip_installs_on_same_line_one_unpinned_fails(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = 'RUN pip install requests && pip install numpy\n'
        lint_result = PipInstallPinnedDepsRule().check(data, Language.ALL)
        assert not lint_result.passed

    def test_dot_editable_on_continuation_line_pass(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = 'RUN pip install \\\n    requests==2.25.1 \\\n    -e .\n'
        lint_result = PipInstallPinnedDepsRule().check(data, Language.ALL)
        assert lint_result.passed

    def test_complex_multiline_with_ampersand_and_backslash_pass(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = (
            'RUN echo "hello"'
            'RUN apt-get update && \\\n'
            '    pip install \\\n'
            '    requests==2.25.1 \\\n'
            '    numpy==1.19.5 && \\\n'
            '    pandas==1.2.0\n'
        )
        lint_result = PipInstallPinnedDepsRule().check(data, Language.ALL)
        assert lint_result.passed

    def test_complex_multiline_with_ampersand_and_backslash_fails(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = (
            'RUN echo "hello"'
            'RUN apt-get update && \\\n'
            '    pip install \\\n'
            '    requests==2.25.1 \\\n'
            '    numpy==1.19.5 && \\\n'
            '    pip install pandas\n'
        )
        lint_result = PipInstallPinnedDepsRule().check(data, Language.ALL)
        assert not lint_result.passed


class TestDockerfileNoRequirementsFileRule:
    def test_no_requirements_file_passes(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = (
            'RUN pip install requests==2.25.1 numpy==1.19.5 pandas==1.2.0\n'
        )
        lint_result = DockerfileNoRequirementsFileRule().check(data, Language.ALL)
        assert lint_result.passed

    def test_requirements_file_fails(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = 'RUN pip install -r requirements.txt\n'
        lint_result = DockerfileNoRequirementsFileRule().check(data, Language.ALL)
        assert not lint_result.passed

    def test_multiple_lines_with_requirements_file_fails(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = (
            'RUN apt-get update && \\\n    apt-get install -y python3-pip && \\\n    pip install -r requirements.txt\n'
        )
        lint_result = DockerfileNoRequirementsFileRule().check(data, Language.ALL)
        assert not lint_result.passed

    def test_long_form_fails(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = 'RUN pip install --requirement requirements.txt\n'
        lint_result = DockerfileNoRequirementsFileRule().check(data, Language.ALL)
        assert not lint_result.passed


class TestDockerfileMultilpleWorkdir:
    def test_single_workdir_passes(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = 'FROM alpine:3.22\nWORKDIR /testbed\nRUN echo "test"'
        lint_result = DockerfileMultilpleWorkdirRule().check(data, Language.ALL)
        assert lint_result.passed

    def test_multiple_workdir_fails(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = (
            'FROM alpine:3.22\nWORKDIR /app\nRUN echo "test"\nWORKDIR /testbed'
        )
        lint_result = DockerfileMultilpleWorkdirRule().check(data, Language.ALL)
        assert not lint_result.passed
        assert 'only one workdir' in lint_result.fix.lower()

    def test_workdir_case_insensitive(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = 'FROM alpine:3.22\nworkdir /app\nWORKDIR /testbed'
        lint_result = DockerfileMultilpleWorkdirRule().check(data, Language.ALL)
        assert not lint_result.passed

    def test_workdir_with_whitespace(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = 'FROM alpine:3.22\n  WORKDIR /app\n  WORKDIR /testbed'
        lint_result = DockerfileMultilpleWorkdirRule().check(data, Language.ALL)
        assert not lint_result.passed

    def test_single_workdir_with_whitespace_passes(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = 'FROM alpine:3.22\n  WORKDIR  /testbed  '
        lint_result = DockerfileMultilpleWorkdirRule().check(data, Language.ALL)
        assert lint_result.passed

    def test_workdir_in_full_dockerfile(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = """FROM alpine:3.22
ARG SWEBENCH_COMMIT_HASH
ENV SWEBENCH_REPO=https://github.com/test/repo.git
WORKDIR /app
RUN apk add --no-cache git
RUN git init && \\
  git remote add origin ${SWEBENCH_REPO} && \\
  git fetch --depth 1 origin ${SWEBENCH_COMMIT_HASH} && \\
  git checkout FETCH_HEAD && \\
  git remote remove origin
WORKDIR /testbed
RUN chmod 777 /testbed"""
        lint_result = DockerfileMultilpleWorkdirRule().check(data, Language.ALL)
        assert not lint_result.passed


class TestDockerfileCargoTest:
    def test_cargo_test_in_script_with_test_no_run(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = 'FROM rust:1.81.0-alpine3.20\nRUN cargo test --no-run\n'
        data['test_script'] = '#!/bin/bash\ncargo test\n'
        lint_result = DockerfileCargoTestRule().check(data, Language.RUST)
        assert lint_result.passed

    def test_cargo_test_in_script_without_test_no_run(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = 'FROM rust:1.81.0-alpine3.20\nRUN cargo build\n'
        data['test_script'] = '#!/bin/bash\ncargo test\n'
        lint_result = DockerfileCargoTestRule().check(data, Language.RUST)
        assert not lint_result.passed
        assert 'cargo test --no-run' in lint_result.fix

    def test_no_cargo_test_in_script(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = (
            'FROM rust:1.81.0-alpine3.20\nRUN echo "No test building here"\n'
        )
        data['test_script'] = '#!/bin/bash\necho "test"\n'
        lint_result = DockerfileCargoTestRule().check(data, Language.RUST)
        assert lint_result.passed

    def test_cargo_test_in_script_no_dockerfile_build(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = (
            'FROM rust:1.81.0-alpine3.20\nRUN apk add --no-cache git\nWORKDIR /app'
        )
        data['test_script'] = '#!/bin/bash\ncargo test\n'
        lint_result = DockerfileCargoTestRule().check(data, Language.RUST)
        assert not lint_result.passed

    def test_cargo_test_no_run_with_flags(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = (
            'FROM rust:1.81.0-alpine3.20\nRUN cargo test --no-run --release\n'
        )
        data['test_script'] = '#!/bin/bash\ncargo test\n'
        lint_result = DockerfileCargoTestRule().check(data, Language.RUST)
        assert lint_result.passed

    def test_cargo_test_full_in_dockerfile(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = 'FROM rust:1.81.0-alpine3.20\nRUN cargo test\n'
        data['test_script'] = '#!/bin/bash\ncargo test\n'
        lint_result = DockerfileCargoTestRule().check(data, Language.RUST)
        assert not lint_result.passed

    def test_cargo_test_no_run_multiline_in_dockerfile(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = (
            'FROM rust:1.81.0-alpine3.20\nRUN cargo \\\n    test \\\n    --no-run\n'
        )
        data['test_script'] = '#!/bin/bash\ncargo test\n'
        lint_result = DockerfileCargoTestRule().check(data, Language.RUST)
        assert not lint_result.passed


class TestDockerfileGoTest:
    def test_go_test_in_script_with_test_c(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = 'FROM golang:1.24.10-alpine3.22\nRUN go test -c\n'
        data['test_script'] = '#!/bin/bash\ngo test\n'
        lint_result = DockerFileGoTestRule().check(data, Language.GOLANG)
        assert lint_result.passed

    def test_go_test_in_script_without_test_c(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = 'FROM golang:1.24.10-alpine3.22\nRUN go build\n'
        data['test_script'] = '#!/bin/bash\ngo test\n'
        lint_result = DockerFileGoTestRule().check(data, Language.GOLANG)
        assert not lint_result.passed
        assert 'go test -c' in lint_result.fix

    def test_no_go_test_in_script(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = (
            'FROM golang:1.24.10-alpine3.22\nRUN echo "No test building here"\n'
        )
        data['test_script'] = '#!/bin/bash\necho "test"\n'
        lint_result = DockerFileGoTestRule().check(data, Language.GOLANG)
        assert lint_result.passed

    def test_go_test_in_script_no_dockerfile_build(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = (
            'FROM golang:1.24.10-alpine3.22\nRUN apk add --no-cache git\nWORKDIR /app'
        )
        data['test_script'] = '#!/bin/bash\ngo test\n'
        lint_result = DockerFileGoTestRule().check(data, Language.GOLANG)
        assert not lint_result.passed

    def test_go_test_c_with_flags(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = 'FROM golang:1.24.10-alpine3.22\nRUN go test -c -race\n'
        data['test_script'] = '#!/bin/bash\ngo test\n'
        lint_result = DockerFileGoTestRule().check(data, Language.GOLANG)
        assert lint_result.passed

    def test_go_test_full_in_dockerfile(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = 'FROM golang:1.24.10-alpine3.22\nRUN go test\n'
        data['test_script'] = '#!/bin/bash\ngo test\n'
        lint_result = DockerFileGoTestRule().check(data, Language.GOLANG)
        assert not lint_result.passed

    def test_go_test_c_multiline_in_dockerfile(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = (
            'FROM golang:1.24.10-alpine3.22\nRUN go \\\n    test \\\n    -c\n'
        )
        data['test_script'] = '#!/bin/bash\ngo test\n'
        lint_result = DockerFileGoTestRule().check(data, Language.GOLANG)
        assert not lint_result.passed


class TestDockerfileUVNoPkgManagerPython:
    def test_uv_with_python_apt_install_fails(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = (
            'FROM astral/uv:0.9.10-python3.13-alpine\nRUN apt-get install -y python3\n'
        )
        lint_result = DockerfileUVNoPkgManagerPythonRule().check(data, Language.PYTHON)
        assert not lint_result.passed
        assert 'astral/uv' in lint_result.fix.lower()

    def test_uv_without_python_apt_install_passes(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = (
            'FROM astral/uv:0.9.10-python3.13-alpine\nRUN apt-get install -y git curl\n'
        )
        lint_result = DockerfileUVNoPkgManagerPythonRule().check(data, Language.PYTHON)
        assert lint_result.passed

    def test_non_uv_dockerfile_passes(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = 'FROM python:3.13-alpine\nRUN apt-get install -y python3\n'
        lint_result = DockerfileUVNoPkgManagerPythonRule().check(data, Language.PYTHON)
        assert lint_result.passed

    def test_uv_with_multiline_apt_install_with_python(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = (
            'FROM astral/uv:0.9.10-python3.13-alpine\n'
            'RUN apt-get install -y \\\n'
            '  git \\\n'
            '  python3 \\\n'
            '  curl\n'
        )
        lint_result = DockerfileUVNoPkgManagerPythonRule().check(data, Language.PYTHON)
        assert not lint_result.passed

    def test_uv_with_python_apk_add_fails(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = (
            'FROM astral/uv:0.9.10-python3.13-alpine\nRUN apk add python3\n'
        )
        lint_result = DockerfileUVNoPkgManagerPythonRule().check(data, Language.PYTHON)
        assert not lint_result.passed

    def test_uv_without_python_apk_add_passes(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = (
            'FROM astral/uv:0.9.10-python3.13-alpine\nRUN apk add git curl\n'
        )
        lint_result = DockerfileUVNoPkgManagerPythonRule().check(data, Language.PYTHON)
        assert lint_result.passed

    def test_uv_with_multiline_apk_add_with_python(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = (
            'FROM astral/uv:0.9.10-python3.13-alpine\n'
            'RUN apk add \\\n'
            '  git \\\n'
            '  python3 \\\n'
            '  curl\n'
        )
        lint_result = DockerfileUVNoPkgManagerPythonRule().check(data, Language.PYTHON)
        assert not lint_result.passed

    def test_uv_with_apt_install_prefix(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = (
            'FROM astral/uv:0.9.10-python3.13-alpine\nRUN apt install -y python3-dev\n'
        )
        lint_result = DockerfileUVNoPkgManagerPythonRule().check(data, Language.PYTHON)
        assert not lint_result.passed

    def test_uv_with_apt_multiline_without_python(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = (
            'FROM astral/uv:0.9.10-python3.13-alpine\n'
            'RUN apt-get install -y \\\n'
            '  git \\\n'
            '  curl\n'
        )
        lint_result = DockerfileUVNoPkgManagerPythonRule().check(data, Language.PYTHON)
        assert lint_result.passed


class TestDockerfileUVVenv:
    def test_uv_venv_created_passes(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = 'FROM astral/uv:0.9.10-python3.13-alpine\nRUN uv venv\n'
        lint_result = DockerfileUVVenvRule().check(data, Language.PYTHON)
        assert lint_result.passed

    def test_uv_venv_with_args_passes(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = (
            'FROM astral/uv:0.9.10-python3.13-alpine\nRUN uv venv --python 3.11\n'
        )
        lint_result = DockerfileUVVenvRule().check(data, Language.PYTHON)
        assert lint_result.passed

    def test_uv_without_venv_fails(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = (
            'FROM astral/uv:0.9.10-python3.13-alpine\nRUN echo "no venv created"\n'
        )
        lint_result = DockerfileUVVenvRule().check(data, Language.PYTHON)
        assert not lint_result.passed
        assert 'uv venv' in lint_result.fix

    def test_non_uv_dockerfile_passes(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = 'FROM python:3.13-alpine\nRUN python -m venv /venv\n'
        lint_result = DockerfileUVVenvRule().check(data, Language.PYTHON)
        assert lint_result.passed

    def test_uv_with_multiple_lines_before_venv(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = (
            'FROM astral/uv:0.9.10-python3.13-alpine\n'
            'RUN apt-get update\n'
            'RUN apt-get install -y git\n'
            'RUN uv venv\n'
        )
        lint_result = DockerfileUVVenvRule().check(data, Language.PYTHON)
        assert lint_result.passed


class TestDockerfileUVVenvpath:
    def test_uv_with_correct_path_passes(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = (
            'FROM astral/uv:0.9.10-python3.13-alpine\n'
            'RUN uv venv\n'
            'ENV PATH="/testbed/.venv/bin:${PATH}"\n'
        )
        lint_result = DockerfileUVVenvpathRule().check(data, Language.PYTHON)
        assert lint_result.passed

    def test_uv_without_path_env_fails(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = 'FROM astral/uv:0.9.10-python3.13-alpine\nRUN uv venv\n'
        lint_result = DockerfileUVVenvpathRule().check(data, Language.PYTHON)
        assert not lint_result.passed

    def test_uv_with_incorrect_path_fails(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = (
            'FROM astral/uv:0.9.10-python3.13-alpine\n'
            'ENV PATH="/app/venv/bin:${PATH}"\n'
        )
        lint_result = DockerfileUVVenvpathRule().check(data, Language.PYTHON)
        assert not lint_result.passed

    def test_non_uv_dockerfile_passes(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = 'FROM python:3.13-alpine\nRUN python -m venv /venv\n'
        lint_result = DockerfileUVVenvpathRule().check(data, Language.PYTHON)
        assert lint_result.passed

    def test_uv_env_path_before_venv_fails(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = (
            'FROM astral/uv:0.9.10-python3.13-alpine\n'
            'ENV PATH="/testbed/.venv/bin:${PATH}"\n'
            'RUN uv venv\n'
        )
        lint_result = DockerfileUVVenvpathRule().check(data, Language.PYTHON)
        assert not lint_result.passed
        assert 'must come AFTER' in lint_result.fix


class TestDockerfileUVPipInstall:
    def test_uv_pip_install_passes(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = (
            'FROM astral/uv:0.9.10-python3.13-alpine\n'
            'RUN uv pip install pytest==8.0.0\n'
        )
        lint_result = DockerfileUVPipInstallRule().check(data, Language.PYTHON)
        assert lint_result.passed

    def test_uv_pip_install_multiline_passes(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = (
            'FROM astral/uv:0.9.10-python3.13-alpine\n'
            'RUN uv pip --no-cache-dir install \\\n'
            '  pytest==8.0.0 \\\n'
            '  black==23.0.0\n'
        )
        lint_result = DockerfileUVPipInstallRule().check(data, Language.PYTHON)
        assert lint_result.passed

    def test_pip_install_fails(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = (
            'FROM astral/uv:0.9.10-python3.13-alpine\nRUN pip install pytest==8.0.0\n'
        )
        lint_result = DockerfileUVPipInstallRule().check(data, Language.PYTHON)
        assert not lint_result.passed

    def test_pip3_install_fails(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = (
            'FROM astral/uv:0.9.10-python3.13-alpine\nRUN pip3 install pytest==8.0.0\n'
        )
        lint_result = DockerfileUVPipInstallRule().check(data, Language.PYTHON)
        assert not lint_result.passed

    def test_python_m_pip_install_fails(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = (
            'FROM astral/uv:0.9.10-python3.13-alpine\n'
            'RUN python -m pip install pytest==8.0.0\n'
        )
        lint_result = DockerfileUVPipInstallRule().check(data, Language.PYTHON)
        assert not lint_result.passed

    def test_python3_m_pip_install_fails(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = (
            'FROM astral/uv:0.9.10-python3.13-alpine\n'
            'RUN python3 -m pip install pytest==8.0.0\n'
        )
        lint_result = DockerfileUVPipInstallRule().check(data, Language.PYTHON)
        assert not lint_result.passed

    def test_non_uv_dockerfile_passes(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = 'FROM python:3.13-alpine\nRUN pip install pytest==8.0.0\n'
        lint_result = DockerfileUVPipInstallRule().check(data, Language.PYTHON)
        assert lint_result.passed

    def test_uv_pip_install_with_pip_in_comment_passes(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = (
            'FROM astral/uv:0.9.10-python3.13-alpine\n'
            'RUN uv pip install pytest==8.0.0\n'
        )
        lint_result = DockerfileUVPipInstallRule().check(data, Language.PYTHON)
        assert lint_result.passed

    def test_mixed_uv_and_pip_fails(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = (
            'FROM astral/uv:0.9.10-python3.13-alpine\n'
            'RUN uv pip install pytest==8.0.0\n'
            'RUN pip install black==23.0.0\n'
        )
        lint_result = DockerfileUVPipInstallRule().check(data, Language.PYTHON)
        assert not lint_result.passed

    def test_uv_pip_install_with_flags_passes(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = (
            'FROM astral/uv:0.9.10-python3.13-alpine\n'
            'RUN uv pip install --upgrade pip setuptools\n'
        )
        lint_result = DockerfileUVPipInstallRule().check(data, Language.PYTHON)
        assert lint_result.passed

    def test_python_m_pip_in_multiline_fails(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = (
            'FROM astral/uv:0.9.10-python3.13-alpine\n'
            'RUN python -m pip install \\\n'
            '  pytest==8.0.0 \\\n'
            '  black==23.0.0\n'
        )
        lint_result = DockerfileUVPipInstallRule().check(data, Language.PYTHON)
        assert not lint_result.passed

    def test_uv_pip_with_cache_flag_passes(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = (
            'FROM astral/uv:0.9.10-python3.13-alpine\n'
            'RUN uv pip install --no-cache-dir pytest\n'
        )
        lint_result = DockerfileUVPipInstallRule().check(data, Language.PYTHON)
        assert lint_result.passed

    def test_multiple_uv_pip_installs_pass(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = (
            'FROM astral/uv:0.9.10-python3.13-alpine\n'
            'RUN uv pip install pytest\n'
            'RUN uv pip install black\n'
            'RUN uv pip install flake8\n'
        )
        lint_result = DockerfileUVPipInstallRule().check(data, Language.PYTHON)
        assert lint_result.passed


class TestRepoGitExists:
    def test_git_exists_passes(self):
        data: dict[str, str | list[str]] = {}
        data['repo_files'] = ['.git', 'README.md', 'src/main.py']
        lint_result = RepoGitExistsRule().check(data, Language.ALL)
        assert lint_result.passed

    def test_git_missing_fails(self):
        data: dict[str, str | list[str]] = {}
        data['repo_files'] = ['README.md', 'src/main.py']
        lint_result = RepoGitExistsRule().check(data, Language.ALL)
        assert not lint_result.passed
        assert lint_result.severity == Severity.CRITICAL

    def test_empty_repo_files_fails(self):
        data: dict[str, str | list[str]] = {}
        data['repo_files'] = []
        lint_result = RepoGitExistsRule().check(data, Language.ALL)
        assert not lint_result.passed
        assert lint_result.severity == Severity.CRITICAL

    def test_git_with_other_files_passes(self):
        data: dict[str, str | list[str]] = {}
        data['repo_files'] = [
            '.git',
            '.gitignore',
            'Dockerfile',
            'test.sh',
            'src/app.py',
            'src/utils.py',
        ]
        lint_result = RepoGitExistsRule().check(data, Language.ALL)
        assert lint_result.passed

    def test_fix_message_present_on_failure(self):
        data: dict[str, str | list[str]] = {}
        data['repo_files'] = ['README.md']
        lint_result = RepoGitExistsRule().check(data, Language.ALL)
        assert not lint_result.passed
        assert lint_result.fix is not None
        assert '.git' in lint_result.fix


class DockerfileNoEntrypoint:
    def test_no_entrypoint_passes(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = (
            'FROM python:3.5.10-slim-buster\nRUN echo "Hello, World!"\n'
        )
        lint_result = DockerfileNoEntrypointRule().check(data, Language.ALL)
        assert lint_result.passed

    def test_no_entrypoint_fails(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = (
            'FROM python:3.5.10-slim-buster\nENTRYPOINT ["echo", "Hello, World!"]\n'
        )
        lint_result = DockerfileNoEntrypointRule().check(data, Language.ALL)
        assert not lint_result.passed
        assert lint_result.fix is not None
        assert 'ENTRYPOINT' in lint_result.fix


class TestScriptNoOrTrue:
    def test_no_or_true_passes(self):
        data: dict[str, str | list[str]] = {}
        data['test_script'] = '#! /usr/bin/env bash\nset -euxo pipefail\npytest\n'
        lint_result = TestScriptNoOrTrueRule().check(data, Language.ALL)
        assert lint_result.passed

    def test_no_or_true_fails(self):
        data: dict[str, str | list[str]] = {}
        data['test_script'] = (
            '#! /usr/bin/env bash\nset -euxo pipefail\npytest || true\n'
        )
        lint_result = TestScriptNoOrTrueRule().check(data, Language.ALL)
        assert not lint_result.passed
        assert lint_result.fix is not None
        assert '|| true' in lint_result.fix


class TestNoExplicitExit0Rules:
    def test_dockerfile_explicit_exit_0_fails(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = (
            'FROM python:3.5.10-slim-buster\nRUN echo "Hello" && exit 0\n'
        )
        lint_result = DockerFileNoExplicitExit0Rule().check(data, Language.ALL)
        assert not lint_result.passed
        assert lint_result.fix is not None
        assert 'exit 0' in lint_result.fix

    def test_dockerfile_explicit_exit_0_whitespace_fails(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = 'FROM python:3.5.10-slim-buster\nRUN exit  0\n'
        lint_result = DockerFileNoExplicitExit0Rule().check(data, Language.ALL)
        assert not lint_result.passed
        assert lint_result.fix is not None
        assert 'exit 0' in lint_result.fix

    def test_dockerfile_no_explicit_exit_0_passes(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = (
            'FROM python:3.5.10-slim-buster\nRUN pip install requests\n'
        )
        lint_result = DockerFileNoExplicitExit0Rule().check(data, Language.ALL)
        assert lint_result.passed

    def test_test_script_explicit_exit_0_fails(self):
        data: dict[str, str | list[str]] = {}
        data['test_script'] = (
            '#! /usr/bin/env bash\nset -euxo pipefail\npytest\nexit 0\n'
        )
        lint_result = TestScriptNoExplicitExit0Rule().check(data, Language.ALL)
        assert not lint_result.passed
        assert lint_result.fix is not None
        assert 'exit 0' in lint_result.fix

    def test_test_script_explicit_exit_0_whitespace_fails(self):
        data: dict[str, str | list[str]] = {}
        data['test_script'] = (
            '#! /usr/bin/env bash\nset -euxo pipefail\npytest\nexit   0\n'
        )
        lint_result = TestScriptNoExplicitExit0Rule().check(data, Language.ALL)
        assert not lint_result.passed
        assert lint_result.fix is not None
        assert 'exit 0' in lint_result.fix

    def test_test_script_no_explicit_exit_0_passes(self):
        data: dict[str, str | list[str]] = {}
        data['test_script'] = '#! /usr/bin/env bash\nset -euxo pipefail\npytest\n'
        lint_result = TestScriptNoExplicitExit0Rule().check(data, Language.ALL)
        assert lint_result.passed


class TestPipInstallNoDepsRule:
    def test_install_with_no_deps_option_passes(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = (
            'RUN uv pip install --no-cache-dir --no-deps aiohappyeyeballs==2.6.1\n'
        )
        lint_result = PipInstallNoDepsRule().check(data, Language.PYTHON)
        assert lint_result.passed

    def test_install_with_no_deps_option_with_spaces_passes(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = (
            'RUN uv pip   install --no-cache-dir --no-deps aiohappyeyeballs==2.6.1\n'
        )
        lint_result = PipInstallNoDepsRule().check(data, Language.PYTHON)
        assert lint_result.passed

    def test_install_without_no_deps_option_fails(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = (
            'RUN uv pip install --no-cache-dir aiohappyeyeballs==2.6.1\n'
        )
        lint_result = PipInstallNoDepsRule().check(data, Language.PYTHON)
        assert not lint_result.passed
        assert lint_result.fix is not None
        assert '--no-deps' in lint_result.fix


class TestPipInstallNoCacheDirRule:
    def test_install_with_no_cache_option_passes(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = (
            'RUN uv pip install --no-cache-dir --no-deps aiohappyeyeballs==2.6.1\n'
        )
        lint_result = PipInstallNoCacheDirRule().check(data, Language.PYTHON)
        assert lint_result.passed

    def test_install_with_no_deps_option_with_spaces_passes(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = (
            'RUN uv pip   install --no-cache-dir --no-deps aiohappyeyeballs==2.6.1\n'
        )
        lint_result = PipInstallNoCacheDirRule().check(data, Language.PYTHON)
        assert lint_result.passed

    def test_install_without_no_deps_option_fails(self):
        data: dict[str, str | list[str]] = {}
        data['dockerfile'] = 'RUN uv pip install --no-deps aiohappyeyeballs==2.6.1\n'
        lint_result = PipInstallNoCacheDirRule().check(data, Language.PYTHON)
        assert not lint_result.passed
        assert lint_result.fix is not None
        assert '--no-cache-dir' in lint_result.fix
