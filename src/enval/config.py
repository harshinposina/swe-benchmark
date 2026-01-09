from pathlib import Path
from typing import Annotated, Literal

from pydantic import AfterValidator, AliasChoices, Field
from pydantic_settings import BaseSettings

from .common import Language

type DockerPlatform = Literal['auto', 'linux/amd64', 'linux/arm64', 'x86', 'arm']


def positive_float_validator(value: float) -> float:
    """Validate that a float is positive."""
    if value <= 0:
        raise ValueError('Value must be positive.')
    return value


def platform_validator(docker_platform: DockerPlatform) -> DockerPlatform:
    """Detect system architecture and return Docker platform string."""
    if docker_platform == 'auto':
        import platform

        machine = platform.machine().lower()
        if 'x86' in machine or 'amd' in machine:
            return 'linux/amd64'
        else:
            return 'linux/arm64'
    elif docker_platform == 'arm':
        return 'linux/arm64'
    elif docker_platform == 'x86':
        return 'linux/amd64'
    else:
        return docker_platform


class Settings(
    BaseSettings,
    cli_parse_args=True,
    cli_implicit_flags=True,
    cli_kebab_case=True,
    env_prefix='SWEBENCH_',
    env_file=('.env', '.env.prod'),
    env_ignore_empty=True,
):
    debug: bool = False
    interactive: bool = Field(False, validation_alias=AliasChoices('interactive', 'i'))
    base_path: Path = Field(Path('./'), validation_alias=AliasChoices('base-path', 'b'))
    # patch: Path
    dockerfile: Path = Path('Dockerfile')
    test_script: Path = Path('test.sh')
    language: Language = Field(
        Language.PYTHON, validation_alias=AliasChoices('language', 'l')
    )
    docker_host: str = 'unix:///var/run/docker.sock'
    skip_lint: bool = False
    commit_hash: list[str] = Field(
        ..., validation_alias=AliasChoices('commit-hash', 'c')
    )
    platform: Annotated[DockerPlatform, AfterValidator(platform_validator)] = Field(
        'auto', validation_alias=AliasChoices('platform', 'p')
    )
    test_time_multiplier: Annotated[float, AfterValidator(positive_float_validator)] = (
        1.0
    )


def get_config() -> Settings:
    if not hasattr(get_config, 'config'):
        get_config.config = Settings()
    return get_config.config
