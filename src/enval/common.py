from enum import StrEnum


class Language(StrEnum):
    ALL = 'all'
    GOLANG = 'go'
    JAVA = 'java'
    JAVASCRIPT = 'javascript'
    PYTHON = 'python'
    RUST = 'rust'
    TYPESCRIPT = 'typescript'


class bcolors:
    HEADER = '\033[95m'
    OKBLUE = '\033[94m'
    OKCYAN = '\033[96m'
    OKGREEN = '\033[92m'
    WARNING = '\033[93m'
    FAIL = '\033[91m'
    CRITICAL = '\033[91m'
    ENDC = '\033[0m'
    BOLD = '\033[1m'
    UNDERLINE = '\033[4m'


JS_TS_TEST_COMMANDS = [
    'npm test',
    'npm run test',
    'yarn test',
    'pnpm test',
    'pnpm run test',
    'bun test',
    'jest',
    'mocha',
    'vitest',
    'deno test',
    'deno task test',
    'bun test',
    'bun run test',
]
