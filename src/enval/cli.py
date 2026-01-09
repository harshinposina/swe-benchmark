#! /usr/bin/env python3

import logging
import os
import re
import sys
import time
from pathlib import Path
from tempfile import TemporaryDirectory

import docker

from .config import Settings, get_config
from .lint.lint import LintResult, Severity, display
from .lint.lint import run as lint_run
from .logger import setup_logging

logger = logging.getLogger(__name__)

TEST_RUNTIME_WARNING_THRESHOLD = 180
TEST_RUNTIME_ERROR_THRESHOLD = 300


def validate_docker_connection(config: Settings) -> docker.DockerClient:
    """Validate Docker connection and return client if successful."""
    logger.info(f'Validating Docker connection to: {config.docker_host}')

    try:
        os.environ['DOCKER_HOST'] = config.docker_host
        client = docker.from_env()
        # Try to get Docker version to verify connection
        version_info = client.version()
        logger.info(f'✓ Connected to Docker {version_info.get("Version", "unknown")}')
        logger.debug(f'Docker API version: {version_info.get("ApiVersion", "unknown")}')
        return client

    except docker.errors.DockerException as e:
        error_str = str(e)

        if 'FileNotFoundError' in error_str or 'No such file or directory' in error_str:
            logger.error(f'✗ Docker socket not found: {config.docker_host}')
            logger.error(
                'Common paths: unix:///var/run/docker.sock (Linux/macOS), unix:///Users/$USER/.rd/docker.sock (Rancher)'
            )
            logger.error('Update SWEBENCH_DOCKER_ENDPOINT in .env file')
        else:
            logger.error(f'✗ Failed to connect to Docker: {e}')
            logger.error(f'Endpoint: {config.docker_host}')
            logger.error(
                'Check: 1) Docker is running 2) Permissions 3) Correct socket path'
            )

        sys.exit(1)

    except Exception as e:
        logger.error('✗ Unexpected error connecting to Docker!')
        logger.error(f'Error: {e}')
        if config.debug:
            logger.exception('Detailed traceback:')
        sys.exit(1)


def parse_dockerfile_env_vars(dockerfile_path: Path) -> dict[str, str]:
    """Parse environment variables from Dockerfile and create a mapping."""
    env_vars = {}

    with open(dockerfile_path) as f:
        content = f.read()

    # Pattern to match ENV declarations
    # Supports both: ENV KEY value and ENV KEY=value and ENV KEY: value
    env_pattern = r'^\s*ENV\s+([A-Za-z_][A-Za-z0-9_]*)[=:\s]+(.+)$'

    for line in content.split('\n'):
        match = re.match(env_pattern, line)
        if match:
            key = match.group(1)
            value = match.group(2).strip()

            # Substitute already defined env vars in the value
            for existing_key, existing_value in env_vars.items():
                value = value.replace(f'${existing_key}', existing_value)
                value = value.replace(f'${{{existing_key}}}', existing_value)

            env_vars[key] = value

    return env_vars


def sanitize_docker_image_name(name: str) -> str:
    """Sanitize a string to be a valid Docker image name."""
    if not name or not isinstance(name, str):
        return 'default'

    sanitized = name.lower()  # Convert to lowercase
    sanitized = re.sub(
        r'[^a-z0-9._-]', '_', sanitized
    )  # Replace invalid characters with underscores
    sanitized = sanitized.strip('._-')  # Remove leading/trailing separators
    sanitized = re.sub(
        r'[._-]+', '_', sanitized
    )  # Replace consecutive separators with a single underscore
    sanitized = sanitized.lstrip(
        '._-'
    )  # Ensure it doesn't start with a separator (double-check after replacements)

    # Limit length to 200 characters
    if len(sanitized) > 200:
        sanitized = sanitized[:200].rstrip('._-')

    # Validate the result - must contain at least one alphanumeric character
    if not sanitized or not re.search(r'[a-z0-9]', sanitized):
        logger.warning(f"Failed to sanitize image name '{name}', using 'default'")
        return 'default'

    # Final validation: ensure it matches Docker's naming rules
    if not re.match(r'^[a-z0-9]+(?:[._-][a-z0-9]+)*$', sanitized):
        logger.warning(
            f"Sanitized name '{sanitized}' doesn't match Docker rules, using 'default'"
        )
        return 'default'

    return sanitized


def build_repo_image(
    client: docker.DockerClient,
    config: Settings,
    repo_url: str,
    commit_hash: str,
):
    """Build the Docker image for the repo."""
    repo_name = repo_url.split('/')[-1].replace('.git', '')
    repo_image_tag = f'{sanitize_docker_image_name(repo_name)}:{commit_hash[:6]}'
    logger.debug(f'Building Docker image for repo {repo_url} at commit {commit_hash}')
    dockerfile_content = f"""FROM alpine:3.22.1
WORKDIR /testbed

RUN apk add --no-cache git

RUN git init && \\
  git remote add origin {repo_url} && \\
  git fetch --depth 1 origin {commit_hash} && \\
  git checkout FETCH_HEAD && \\
  git remote remove origin"""  # keeping last line because it might cache the RUN command

    logger.debug(f'Dockerfile content for {repo_image_tag}:\n\n{dockerfile_content}')
    import io

    try:
        build_logs = client.api.build(
            fileobj=io.BytesIO(dockerfile_content.encode('utf-8')),
            tag=repo_image_tag,
            rm=True,
            decode=True,
            platform=config.platform,
        )

        for log in build_logs:
            if 'stream' in log:
                msg = log['stream']
                logger.debug(msg)

            elif 'error' in log:
                logger.error(log['error'])
                raise Exception(log['error'])

        logger.debug(f'✓ Successfully built repo image: {repo_image_tag}')
        return _get_image_with_retry(client, repo_image_tag)

    except Exception as e:
        logger.error(f'Failed to build repo image: {e}')
        raise


def get_repo_files(
    client: docker.DockerClient,
    config: Settings,
    repo_image: docker.models.images.Image,
) -> list[str]:
    """Check if the repo contains the files at the commit hash."""
    repo_image_tag = repo_image.tags[0]
    logger.info(f'Getting list of files from repo {repo_image_tag}')

    try:
        output = client.containers.run(
            repo_image_tag,
            command='ls -1a /testbed',
            remove=True,
            platform=config.platform,
        )

        files = output.decode('utf-8').splitlines()
        logger.debug(f'Found {len(files)} files in repo: {files}')
        return files

    except Exception as e:
        logger.error(f'Failed to get list of files from repo: {e}')
        raise


def build_docker_image(
    client: docker.DockerClient,
    config: Settings,
    image_name: str,
    dockerfile_path: Path,
    commit_hash: str,
):
    """Build the Docker image."""
    image_tag = f'{image_name}:{commit_hash[:6]}'
    logger.info(f'Building Docker image: {image_tag}')
    logger.info('This may take a while...')

    try:
        build_logs = client.api.build(
            path=str(dockerfile_path.parent.absolute()),
            dockerfile=str(dockerfile_path.name),
            tag=image_tag,
            rm=True,
            decode=True,
            buildargs={'SWEBENCH_COMMIT_HASH': commit_hash},
            platform=config.platform,
        )

        for log in build_logs:
            if 'stream' in log:
                msg = log['stream']
                # Always show Step commands; show everything in verbose mode
                if 'Step ' in msg:
                    # Print the message, ensuring it ends with a newline
                    logger.info(msg)
                else:
                    logger.debug(msg)

            elif 'error' in log:
                logger.error(log['error'])
                raise Exception(log['error'])

        logger.info(f'✓ Successfully built image: {image_tag}')
        return _get_image_with_retry(client, image_tag)

    except Exception as e:
        logger.error(f'Failed to build image: {e}')
        raise


def build_test_image(
    client: docker.DockerClient,
    config: Settings,
    build_image: docker.models.images.Image,
):
    """Build the Docker test image."""
    build_image_tag = build_image.tags[0]
    test_image_tag = build_image_tag.replace(':', '-test:')
    logger.info(f'Building Docker test image {test_image_tag} from {build_image_tag}')
    logger.info('This one should be quick...')
    dockerfile_content = f'FROM {build_image_tag}\nCOPY test.sh ./\nRUN chmod +x ./test.sh\nENTRYPOINT ["/testbed/test.sh"]\n'
    logger.debug(f'Dockerfile content for {test_image_tag}:\n\n{dockerfile_content}')

    try:
        with TemporaryDirectory(prefix='enval-test-image-') as temp_dir:
            dockerfile_path = Path(temp_dir) / 'Dockerfile'
            dockerfile_path.write_text(dockerfile_content)
            build_logs = client.api.build(
                dockerfile=str(dockerfile_path),
                path=str(config.base_path.absolute()),
                tag=test_image_tag,
                rm=True,
                decode=True,
                platform=config.platform,
            )

        for log in build_logs:
            if 'stream' in log:
                msg = log['stream']
                # Always show Step commands; show everything in verbose mode
                if 'Step ' in msg:
                    logger.info(msg)
                else:
                    logger.debug(msg)

            elif 'error' in log:
                logger.error(log['error'])
                raise Exception(log['error'])

        logger.info(f'✓ Successfully built test image: {test_image_tag}')
        return _get_image_with_retry(client, test_image_tag)

    except Exception as e:
        logger.error(f'Failed to build image: {e}')
        raise


def run_test_container(
    client: docker.DockerClient,
    config: Settings,
    test_image: docker.models.images.Image,
) -> bool:
    """Run the Docker test image."""
    test_image_tag = test_image.tags[0]
    logger.info(f'Running Docker test image: {test_image_tag}')

    try:
        start_time = time.time()
        output = client.containers.run(
            test_image_tag,
            remove=True,
            platform=config.platform,
        )
        elapsed_seconds = time.time() - start_time

        for line in output.decode('utf-8').splitlines():
            logger.debug(line)

        adjusted_warning_threshold = (
            TEST_RUNTIME_WARNING_THRESHOLD * config.test_time_multiplier
        )
        adjusted_error_threshold = (
            TEST_RUNTIME_ERROR_THRESHOLD * config.test_time_multiplier
        )

        if elapsed_seconds < adjusted_warning_threshold:
            log_level = logging.INFO
            message = f'✓ Tests ran successfully in {elapsed_seconds:.2f} seconds'
        elif elapsed_seconds < adjusted_error_threshold:
            log_level = logging.WARNING
            message = (
                f'⚠ Tests completed in {elapsed_seconds:.2f} seconds. '
                f'Ensure test artifacts are pre-compiled in the Dockerfile and '
                f'consider reducing test coverage if running on a fast machine.'
            )
        else:
            log_level = logging.ERROR
            message = (
                f'✗ Tests took {elapsed_seconds:.2f} seconds. '
                f'Please reduce test coverage and verify no compilation is '
                f'happening in the test script. '
                f'Tests exceed the maximum adjusted time of {adjusted_error_threshold:.2f} seconds.'
            )

        logger.log(log_level, message)
        return True

    except Exception as e:
        logger.error(f'Failed to run test image: {e}')
        return False


def _get_image_with_retry(
    client: docker.DockerClient, image_tag: str, retries: int = 5, delay: float = 1.0
):
    """Retry fetching an image after build to handle asynchronous tagging."""
    last_error = None
    for attempt in range(1, retries + 1):
        try:
            return client.images.get(image_tag)
        except docker.errors.ImageNotFound as exc:
            last_error = exc
            logger.debug(
                f"Image '{image_tag}' not visible yet (attempt {attempt}/{retries}), "
                f'retrying in {delay}s'
            )
            time.sleep(delay)
        except docker.errors.DockerException as exc:
            last_error = exc
            logger.debug(
                f"Docker error while retrieving image '{image_tag}' "
                f'(attempt {attempt}/{retries}): {exc}'
            )
            time.sleep(delay)
    raise last_error


def run_interactive(
    config: Settings,
    build_image: docker.models.images.Image,
    container_name: str,
):
    """Run the container in interactive mode using subprocess."""
    build_image_tag = build_image.tags[0]
    logger.info(f'Running container interactively: {build_image_tag}')

    try:
        # Check if we're running in a TTY
        import sys

        if not sys.stdin.isatty() or not sys.stdout.isatty():
            logger.error('Interactive mode requires a TTY (terminal)')
            logger.error(
                'Please run this command directly in a terminal, not through a script or IDE'
            )
            logger.error('Example: python validate.py --interactive')
            return

        # Use subprocess to run docker directly for proper interactive mode
        import subprocess

        logger.info('Starting interactive container...')
        logger.info("Type 'exit' to quit the container")
        logger.info('--- Container session started ---')

        # Run docker run -it with the image
        cmd = [
            'docker',
            'run',
            '-it',
            '--rm',
            '--name',
            container_name,
            '--platform',
            config.platform,
            build_image_tag,
            '/bin/sh',
        ]

        # Use subprocess to run docker with proper terminal handling
        subprocess.run(cmd, check=False)

        logger.info('Interactive session ended')

    except KeyboardInterrupt:
        logger.info('Interactive session interrupted')
    except Exception as e:
        logger.error(f'Error running interactive container: {e}')
        raise


def apply_patch_in_container(
    client: docker.DockerClient,
    config: Settings,
    image_name: str,
    container_name: str,
):
    """Apply git patch inside the Docker container and commit changes to image."""
    if not config.patch_file.exists():
        logger.error(f'Patch file not found: {config.patch_file}')
        sys.exit(1)

    logger.info(f'Applying patch from: {config.patch_file}')

    # Read the patch file
    with open(config.patch_file, 'rb') as f:
        patch_content = f.read()

    # Create a tar archive containing the patch file
    import io
    import tarfile

    tar_stream = io.BytesIO()
    tar = tarfile.TarFile(fileobj=tar_stream, mode='w')
    tarinfo = tarfile.TarInfo(name='git.diff')
    tarinfo.size = len(patch_content)
    tarinfo.mode = 0o644
    tar.addfile(tarinfo, io.BytesIO(patch_content))
    tar.close()
    tar_stream.seek(0)

    try:
        # Start container
        logger.debug('Starting container for patch application')
        container = client.containers.run(
            image_name,
            command='tail -f /dev/null',
            detach=True,
            remove=False,  # Don't auto-remove so we can commit
            name=container_name,
            platform=config.platform,
        )

        try:
            # Inject the patch file
            logger.debug('Injecting patch file into container')
            container.put_archive('/tmp', tar_stream)

            # First check if the patch can be applied
            logger.info('Checking if patch can be applied...')
            exec_id = client.api.exec_create(
                container.id,
                'git apply --check /tmp/git.diff',
                stdout=True,
                stderr=True,
            )['Id']

            output = client.api.exec_start(exec_id, stream=True, demux=True)
            stdout_data = []
            stderr_data = []
            for stdout, stderr in output:
                if stdout:
                    stdout_data.append(stdout.decode('utf-8'))
                if stderr:
                    stderr_data.append(stderr.decode('utf-8'))

            # Check exit code
            exec_inspect = client.api.exec_inspect(exec_id)
            exit_code = exec_inspect.get('ExitCode')

            if exit_code != 0:
                logger.error('✗ Patch check failed')
                if stdout_data:
                    logger.error('stdout: ' + ''.join(stdout_data))
                if stderr_data:
                    logger.error('stderr: ' + ''.join(stderr_data))
                sys.exit(1)

            logger.info('✓ Patch can be applied')

            # Now apply the patch
            logger.info('Applying patch...')
            exec_id = client.api.exec_create(
                container.id, 'git apply /tmp/git.diff', stdout=True, stderr=True
            )['Id']

            output = client.api.exec_start(exec_id, stream=True, demux=True)
            stdout_data = []
            stderr_data = []
            for stdout, stderr in output:
                if stdout:
                    stdout_data.append(stdout.decode('utf-8'))
                if stderr:
                    stderr_data.append(stderr.decode('utf-8'))

            # Check exit code
            exec_inspect = client.api.exec_inspect(exec_id)
            exit_code = exec_inspect.get('ExitCode')

            if exit_code != 0:
                logger.error('✗ Failed to apply patch')
                if stdout_data:
                    logger.error('stdout: ' + ''.join(stdout_data))
                if stderr_data:
                    logger.error('stderr: ' + ''.join(stderr_data))
                sys.exit(1)

            logger.info('✓ Patch applied successfully')

            # Commit the container changes back to the image
            logger.info('Committing patched container to image...')
            container.commit(repository=image_name, tag='latest')
            logger.info('✓ Image updated with patch')

        finally:
            # Clean up container
            logger.debug('Cleaning up patch container')
            container.stop(timeout=2)
            container.remove()

    except Exception as e:
        logger.error(f'✗ Unexpected error applying patch: {e}')
        sys.exit(1)


def enforce_linting_rules(lint_results: list[LintResult]):
    """Enforce linting rules and exit if any critical issues found."""
    critical_issues = [
        result
        for result in lint_results
        if result.severity == Severity.CRITICAL and not result.passed
    ]

    if critical_issues:
        display(critical_issues)
        logger.error(
            '✗ Linting failed due to critical errors, please fix all of the issues listed above.'
        )
        sys.exit(1)


def single(config: Settings, commit_hash: str) -> bool:
    """Main validation workflow."""

    # Validate Docker connection first (fail fast if Docker is not available)
    client = validate_docker_connection(config)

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

    # Validate files exist
    if not dockerfile_path.exists():
        logger.error(f'Dockerfile not found: {dockerfile_path}')
        return False

    if not test_script_path.exists():
        logger.error(f'Test script not found: {test_script_path}')
        return False

    logger.info(f'Using Dockerfile: {dockerfile_path}')
    logger.info(f'Using test script: {test_script_path}')

    # Step 2: Parse environment variables (REPO_NAME, REPO_URL, REPO_COMMIT) to use in naming the image.
    logger.info('Parsing Dockerfile environment variables...')
    env_vars = parse_dockerfile_env_vars(dockerfile_path)
    if env_vars:
        logger.info('Found environment variables:')
        for key, value in env_vars.items():
            logger.info(f'  {key}: {value}')
    else:
        logger.info('No environment variables found')

    repo_url = env_vars.get('SWEBENCH_REPO', 'default')

    # Step 3: Build image
    # Extract repository path from URL (e.g., github.com/swc-project/swc.git -> swc-project__swc)
    match = re.search(r'https?://[^/]+/(.*?)(?:\.git)?$', repo_url)

    path = 'default'
    if match:
        path = match.group(1)
        # Split into segments, strip trailing hyphens, then join with '__'
        segments = [seg.rstrip('-') for seg in path.split('/')]
        path = '__'.join(segments)

    # Sanitize for Docker image name compatibility
    path = sanitize_docker_image_name(path)
    image_name = f'image-{path}'
    container_name = f'container-{path}-{commit_hash[:6]}'

    logger.info(f'Image name: {image_name}')

    try:
        build_image = build_docker_image(
            client, config, image_name, dockerfile_path, commit_hash
        )

        if config.skip_lint:
            logger.info('Skipping lint checks (--skip-lint)')
        else:
            logger.info('Running lint checks...')
            try:
                repo_files = get_repo_files(client, config, build_image)
            except Exception as e:
                logger.error(f'Failed to get list of files from repo: {e}')
                return False

            lint_results = lint_run(
                language=config.language,
                dockerfile_path=str(dockerfile_path),
                test_script_path=str(test_script_path),
                repo_files=repo_files,
            )

            enforce_linting_rules(lint_results)
            display(lint_results)

        # Step 5: Apply patch if requested
        if hasattr(config, 'patch') and config.patch:
            patch_path = (
                config.patch if config.patch.is_absolute() else base_path / config.patch
            )
            if patch_path.exists():
                apply_patch_in_container(client, config, image_name, container_name)
            else:
                raise FileNotFoundError(f'Patch file not found: {patch_path}')

        # Step 6: Run tests or interactive mode
        if config.interactive:
            logger.info('Running in interactive mode...')
            run_interactive(config, build_image, container_name)
            # Interactive mode doesn't return, so if we get here something went wrong
            return False
        else:
            test_image = build_test_image(client, config, build_image)
            success = run_test_container(client, config, test_image)

            if success:
                logger.info('✓ All validations passed!')
                return True
            else:
                logger.error('✗ Validation failed!')
                return False

    except Exception as e:
        logger.error(f'✗ Validation failed with error: {e}')
        if config.debug:
            logger.exception('Detailed traceback:')
        return False


def main():
    config = get_config()
    setup_logging(config)

    results = []
    for commit in config.commit_hash:
        logger.info(f'Processing commit: {commit}')
        results.append(single(config, commit))

    results_map = zip(config.commit_hash, results, strict=True)

    passed = True

    for commit, result in results_map:
        if result:
            logger.info(f'✓ Commit {commit} validated successfully!')
        else:
            logger.error(f'✗ Commit {commit} failed validation!')
            passed = False

    if passed:
        logger.info('✓ All commits validated successfully!')
        sys.exit(0)
    else:
        logger.error('✗ Some commits failed validation!')
        sys.exit(1)


if __name__ == '__main__':
    main()
