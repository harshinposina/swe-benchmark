# environment-validation



## Getting started

This project aims to automate the validation of Dockerfile images and a corresponding test script as a healthy development environment.

Most of this is accomplished by linting your for specific development languages.


## Installation

The supported Python tool is `uv`. Please refer to the [uv installation doc](https://docs.astral.sh/uv/getting-started/installation/) for installation instructions for your system. `Docker` is also required. In a future version, only `Docker` will be strictly required.

After installing docker, please make sure your docker host variable in the `.env.prod` file is correct. Use `docker context ls` to figure out your Docker Endpoint.

To install simply run `uv sync`. This will allow you to run `enval-cli` or `uv run enval-cli`. Autocomplete is not implemented for the command yet.

## Usage

To run with the default dockerfile and test script names (Dockerfile and test.sh, respectively) simply run:
```shell
enval-cli --language python --commit-hash 40b6bfcb1729b8aa55acc4eeffd7550150dcd37e
```

to only lint the Dockerfile and test script, use:
```shell
uv run enval-lint --language python --commit-hash 40b6bfcb1729b8aa55acc4eeffd7550150dcd37e
```

To run default dockerfile with change of platform (i.e dev cpu is arm but target needs to be x86 for validation to work)
```shell
enval-cli --language JAVA --commit-hash fe1129820cb263b3fef18ab7e95d80c228c065a1 --platform linux/amd64
```

This assume the files are in the current working directory.

`commit-hash` may be the short hash as well. It is passed as a docker build arg called `SWEBENCH_COMMIT_HASH`.

You can override the working directory with `--base-path`.
Also the two files with `--dockerfile` and `test_script`.

**`--debug`** will increase the verbosity of the logger. use this whenever you want to know the error message of a failing build.

Default language is python. Short options will be added later.

Here is a sample Dockerfile and test script.
**NOTE**: **`ARG SWEBENCH_COMMIT_HASH`** is required and is passed via the cli.

## Base Images

Choose one of these base images depending on which language the repository uses:



- Java:
    * `eclipse-temurin:{VERSION_STRING_MIN_2_DOT}-jdk-alpine{VERSION_STRING_MIN_1_DOT}`
    * `eclipse-temurin:{VERSION_STRING_MIN_2_DOT}-jdk-jammy`
    * ✅ `eclipse-temurin:25.0.1_8-jdk-alpine-3.22`
    * ✅ `eclipse-temurin:25.0.1_8-jdk-jammy`
- Golang:
    * `golang:{VERSION_STRING_MIN_2_DOT}-alpine{VERSION_STRING_MIN_1_DOT}`
    * `golang:{VERSION_STRING_MIN_2_DOT}-bookworm`
    * ✅ `golang:1.24.10-alpine3.22`
    * ✅ `golang:1.24.10-bookworm`
- Rust:
    * `rust:{VERSION_STRING_MIN_2_DOT}-alpine{VERSION_STRING_MIN_1_DOT}`
    * `rust:{VERSION_STRING_MIN_2_DOT}-slim-bookworm`
    * ✅ `rust:1.91.1-alpine3.22`
    * ✅ `rust:1.91-slim-bookworm`
- JS/TS:
    * `node:{VERSION_STRING_MIN_2_DOT}-alpine{WILDCARD}`
    * `node:{VERSION_STRING_MIN_2_DOT}-bookworm-slim`
    * ✅ `node:20.19.5-alpine3.22`
    * ✅ `node:20.19.5-bookworm-slim`
- Python:
    * `astral/uv:{VERSION_STRING_MIN_2_DOT}-python{VERSION_STRING_MIN_1_DOT}-alpine`
    * `astral/uv:{VERSION_STRING_MIN_2_DOT}-python{VERSION_STRING_MIN_1_DOT}-bookworm-slim`
    * ✅ `astral/uv:0.9.10-python3.13-alpine`
    * ✅ `astral/uv:0.9.10-python3.13-bookworm-slim`

**Prefer alpine images due to their small size 🙏**

## Examples

examples can be found in the `examples/` directory

### demos

#### Python
```sh
uv run enval-cli --language python --base-path examples/demos/python/ --commit-hash 7f1baf1ce61251fa01df1395887d0831d15fcf28
```

#### GO
```sh
uv run enval-cli --language go --base-path examples/demos/go/ --commit-hash 1eef2e554c34fbf0ff48d8913c78c65d4f586e8d
```

#### Rust
```sh
uv run enval-cli --language rust --base-path examples/demos/rust/ --commit-hash 579aa9691590d9e1272a1792c15f17ef9adb16bf
```

#### Javascript
```sh
uv run enval-cli --language javascript --base-path examples/demos/javascript/ --commit-hash 8ae55b253b2a3a65cd5b8b32d9b1b5a2bbc02e77 --platform x86
```

#### Java
```sh
uv run enval-cli -l java -b examples/demos/java/ -c d9d3b58cfc66e1c47731b60026b73bab26eed920 -c 089dbc294b8be94f4e4a4e84f725cb249bc6014c -p x86
```

## Roadmap

❌ Docker in Docker for seamless deployment

❌ Autocomplete for command

❌ Short options

❌ Multiple parallelized commits


# 🏆 **THE GOLDEN DOCKERFILE GUIDE**
## *A Practical Handbook for SWE Benchmark Environment Validation*

---

## 📚 **TABLE OF CONTENTS**

### **PART I: FOUNDATIONS**
1. [Understanding the Task](#chapter-1)
2. [Tools & Environment Setup](#chapter-2)
3. [Core Guidelines & Rules](#chapter-3)

### **PART II: DOCKERFILE MASTERY**
4. [Dockerfile Best Practices](#chapter-4)
5. [Common Dockerfile Pitfalls](#chapter-5)
6. [Test Script Guidelines](#chapter-6)

### **PART III: TROUBLESHOOTING ARSENAL**
7. [General Troubleshooting Strategy](#chapter-7)
8. [Dependency Hell Solutions](#chapter-8)
9. [Compiler & Build Issues](#chapter-9)
10. [Platform & Architecture Issues](#chapter-10)

### **PART IV: ADVANCED TECHNIQUES**
11. [Side-by-Side Library Installation](#chapter-11)
12. [Cargo Patching Strategies](#chapter-12)
13. [Conditional Compilation](#chapter-13)

### **PART V: DECISION MAKING**
14. [When to Fix vs. Quarantine](#chapter-14)
15. [Cost-Benefit Analysis](#chapter-15)

### **APPENDIX**
- [Quick Reference Cheat Sheet](#appendix-a)
- [Error Message Decoder](#appendix-b)
- [Success Stories](#appendix-c)

---

## **PART I: FOUNDATIONS**

---

<a name="chapter-1"></a>
## **Chapter 1: Understanding the Task**

### **What Are We Building?**

You're creating a **reproducible Docker environment** that can:
1. Clone a specific commit from a repository
2. Compile the code (tests included)
3. Run tests successfully
4. Work across multiple commit hashes with **ONE** Dockerfile

### **The Goal**

Validate that historical commits can still build and test in a modern containerized environment. This helps:
- Reproduce bugs from specific points in time
- Create benchmarks for AI code generation
- Ensure research reproducibility

### **Key Concept: One Dockerfile, Many Commits**

Your Dockerfile must be **generic enough** to handle variations across commits while being **specific enough** to solve common issues.

---

<a name="chapter-2"></a>
## **Chapter 2: Tools & Environment Setup**

### **Essential Tools**

1. **`uv run enval-lint`** - Validates your Dockerfile & test.sh
   ```bash
   uv run enval-lint --language rust --commit-hash <HASH>
   ```

2. **`uv run enval-cli`** - Builds and tests your environment
   ```bash
   uv run enval-cli --language rust --commit-hash <HASH>
   ```

3. **`--debug` flag** - Your best friend for troubleshooting
   ```bash
   uv run enval-cli --language rust --commit-hash <HASH> --debug
   ```

4. **`--platform linux/amd64`** - For architecture issues
   ```bash
   uv run enval-cli --language rust --commit-hash <HASH> --platform linux/amd64
   ```

### **Pro Tips**

- Always run linter BEFORE testing with enval-cli
- Use `--debug` immediately when you hit build errors
- Test with reference commits (first, middle, last) before testing all

---

<a name="chapter-3"></a>
## **Chapter 3: Core Guidelines & Rules**

### **Dockerfile Rules** ✅

1. ✅ Use approved base images only (`rust:*-slim-bookworm`, `rust:*-alpine`)
2. ✅ Include `ARG SWEBENCH_COMMIT_HASH`
3. ✅ Include `ENV SWEBENCH_REPO=<repo_url>`
4. ✅ Use `git init/fetch/checkout` pattern (NOT `git clone`)
5. ✅ End with `RUN cargo test --no-run`
6. ✅ No comments allowed
7. ✅ Set `SHELL ["/bin/bash", "-o", "pipefail", "-c"]` EARLY (before pipes)

### **Dockerfile Rules** ❌

1. ❌ NO `|| true` to hide failures
2. ❌ NO `git clone`
3. ❌ NO comments
4. ❌ NO assuming tests will pass - they must actually pass

### **Test Script Rules** ✅

1. ✅ Must start with `#! /usr/bin/env bash`
2. ✅ Must include `set -euxo pipefail`
3. ✅ No comments allowed
4. ❌ NO `|| true` to hide failures

### **When to Quarantine**

Only quarantine when issues are **permanently unfixable**:
- ✅ Deleted git repositories (404 errors)
- ✅ All versions of a dependency are yanked AND no workarounds exist
- ❌ OpenSSL incompatibility (fixable with side-by-side installation)
- ❌ Crate version mismatches (fixable with cargo update)

**Golden Rule:** Try solving first. L1 reviewers expect creative problem-solving!

---

## **PART II: DOCKERFILE MASTERY**

---

<a name="chapter-4"></a>
## **Chapter 4: Dockerfile Best Practices**

### **The Perfect Rust Dockerfile Structure**

```dockerfile
FROM rust:X.Y.Z-slim-bookworm

# Set shell EARLY (before any pipes)
SHELL ["/bin/bash", "-o", "pipefail", "-c"]

# Build arguments
ARG SWEBENCH_COMMIT_HASH
ENV SWEBENCH_REPO=https://github.com/org/repo

# Workspace setup
WORKDIR /testbed
RUN chmod 777 /testbed

# System dependencies (if needed)
RUN apt-get update && \
    apt-get install -y --no-install-recommends \
        git \
        build-essential \
        pkg-config && \
    rm -rf /var/lib/apt/lists/*

# Clone repository
RUN git init && \
    git remote add origin ${SWEBENCH_REPO} && \
    git fetch --depth 1 origin ${SWEBENCH_COMMIT_HASH} && \
    git checkout FETCH_HEAD && \
    git remote remove origin

# Any patches/fixes (conditional if needed)
RUN <fixes_here>

# Pre-compile tests
RUN cargo test --no-run
```

### **Layer Optimization**

**Principle:** Expensive operations should come early; variable operations should come late.

**Good Order:**
1. Base image
2. SHELL command
3. ARG/ENV declarations
4. System packages (rarely change)
5. Git clone (changes per commit)
6. Code patches (changes per issue)
7. Cargo operations (changes per commit)

---

<a name="chapter-5"></a>
## **Chapter 5: Common Dockerfile Pitfalls**

### **Pitfall 1: ARG Placement Issues**

❌ **WRONG:**
```dockerfile
FROM rust:1.91.1-slim-bookworm
WORKDIR /testbed
ARG SWEBENCH_COMMIT_HASH  # Too late!
```

✅ **CORRECT:**
```dockerfile
FROM rust:1.91.1-slim-bookworm
ARG SWEBENCH_COMMIT_HASH  # Immediately after FROM
```

**Why:** Docker doesn't cache layers properly if ARG comes after commands.

---

### **Pitfall 2: Hidden Failures with || true**

❌ **WRONG:**
```dockerfile
RUN cargo test --no-run || true
```

✅ **CORRECT:**
```dockerfile
RUN cargo test --no-run
```

**Why:** `|| true` makes failures look like successes. L1 reviewers will reject this immediately.

---

### **Pitfall 3: Using git clone**

❌ **WRONG:**
```dockerfile
RUN git clone ${SWEBENCH_REPO} /testbed
RUN cd /testbed && git checkout ${SWEBENCH_COMMIT_HASH}
```

✅ **CORRECT:**
```dockerfile
RUN git init && \
    git remote add origin ${SWEBENCH_REPO} && \
    git fetch --depth 1 origin ${SWEBENCH_COMMIT_HASH} && \
    git checkout FETCH_HEAD && \
    git remote remove origin
```

**Why:** Linter specifically forbids `git clone`. Use shallow fetch instead.

---

### **Pitfall 4: SHELL Command Placement**

❌ **WRONG:**
```dockerfile
RUN apt-get update && \
    wget -q https://example.com | tar -xz  # Pipe BEFORE SHELL set!
    
SHELL ["/bin/bash", "-o", "pipefail", "-c"]
```

✅ **CORRECT:**
```dockerfile
SHELL ["/bin/bash", "-o", "pipefail", "-c"]

RUN apt-get update && \
    wget -q https://example.com | tar -xz
```

**Why:** `SHELL` only applies to commands AFTER it. Place it early (line 3-5).

---

### **Pitfall 5: Deprecated apt-key**

❌ **WRONG:**
```dockerfile
RUN apt-key add postgresql.asc
```

✅ **CORRECT:**
```dockerfile
RUN wget --quiet -O - https://example.com/key.asc | \
    gpg --dearmor -o /etc/apt/trusted.gpg.d/example.gpg
```

---

<a name="chapter-6"></a>
## **Chapter 6: Test Script Guidelines**

### **The Perfect Test Script**

```bash
#! /usr/bin/env bash
set -euxo pipefail

cargo test
```

### **With Skipped Tests**

```bash
#! /usr/bin/env bash
set -euxo pipefail

cargo test -- \
  --skip problematic_test_1 \
  --skip problematic_test_2
```

### **What Each Flag Means**

- `-e` : Exit on first error
- `-u` : Treat unset variables as errors
- `-x` : Print each command before executing (helpful for debugging)
- `-o pipefail` : Fail if any command in a pipe fails

---

## **PART III: TROUBLESHOOTING ARSENAL**

---

<a name="chapter-7"></a>
## **Chapter 7: General Troubleshooting Strategy**

### **The Debug Process (Step-by-Step)**

#### **Step 1: Read the Error**
Don't panic. Read the FULL error message carefully.

#### **Step 2: Add --debug Flag**
```bash
uv run enval-cli --language rust --commit-hash <HASH> --debug
```

#### **Step 3: Identify Error Category**

| Error Type | Keywords in Error |
|------------|-------------------|
| Dependency Issue | "yanked", "failed to select version", "not found" |
| Compilation Error | "error[E0308]", "mismatched types", "cannot find" |
| System Library | "could not find", "OpenSSL", "pkg-config" |
| Architecture | "Exec format error", "cannot execute binary" |
| Network | "Timeout", "Connection refused", "404" |

#### **Step 4: Apply Relevant Solution**
Jump to the appropriate chapter below.

#### **Step 5: Test Reference Commits**
Test 3 commits (first, middle, last) before testing all.

---

<a name="chapter-8"></a>
## **Chapter 8: Dependency Hell Solutions**

### **Problem 1: Yanked Rust Dependencies**

**Symptom:**
```
error: failed to select a version for the requirement `xml-rs = "^0.3"`
version 0.3.0 is yanked
version 0.3.1 is yanked
...
```

**Solution: Cargo Patching from Git**

```dockerfile
RUN mkdir -p .cargo && \
    echo '[patch.crates-io]' >> .cargo/config.toml && \
    echo 'xml-rs = { git = "https://github.com/netvl/xml-rs", tag = "0.8.4" }' >> .cargo/config.toml
```

**When to Use:** When ALL versions are yanked but source code exists on GitHub.

**Pro Tip:** Pair with older Rust version if needed:
```dockerfile
FROM rust:1.75.0-slim-bookworm
```

---

### **Problem 2: Deleted Git Dependencies**

**Symptom:**
```
fatal: could not read Username for 'https://github.com': No such device or address
revision a4f2064... not found
```

**Investigation Steps:**
1. Visit the repository URL in a browser
2. Check if it returns 404

**Solution:** If repository is permanently deleted (404), this is **unfixable**.

**Action:** Document as quarantined for affected commits.

```
Reason: Dependency X requires git submodule from https://github.com/org/repo 
which is permanently deleted (404). Cannot be fixed.
```

---

### **Problem 3: Crate Version Incompatibility**

**Symptom:**
```
error[E0308]: mismatched types
expected `&BigUint`, found `BigUint`
```

**Solution: Targeted Cargo Update**

```dockerfile
RUN cargo update -p <crate_name> --precise <version>
```

**Example:**
```dockerfile
RUN cargo update -p num-bigint --precise 0.4.6
```

**How to Find the Right Version:**
1. Check crates.io for available versions
2. Look at the error message for API hints
3. Try versions slightly newer than locked version
4. Use `--debug` to see what version is currently locked

---

### **Problem 4: Git Dependency with Non-existent Version**

**Symptom:**
```
connectorx = { git = "https://...", features = [...] }
```

**Solution: Replace with Crates.io Version**

```dockerfile
RUN if grep -q 'connectorx.*git' columnq/Cargo.toml; then \
        sed -i 's|connectorx = { git.*|connectorx = "0.3"|' columnq/Cargo.toml && \
        rm -f Cargo.lock && \
        cargo generate-lockfile; \
    fi
```

**Note:** Only works if the issue is with the dependency declaration, NOT if the git repo is deleted.

---

<a name="chapter-9"></a>
## **Chapter 9: Compiler & Build Issues**

### **Problem 1: Warnings Treated as Errors**

**Symptom:**
```
error: fields 'range' and 'major_dimension' are never read
note: `#[deny(warnings)]` on by default
```

**Root Cause:** Source code contains `#![deny(warnings)]` directive.

**Solution 1: Remove the Directive (Preferred)**

```dockerfile
RUN find . -name "*.rs" -type f -exec sed -i '/#!\[deny(warnings)\]/d' {} +
```

**Solution 2: Override with RUSTFLAGS (If Solution 1 Doesn't Work)**

```dockerfile
ENV RUSTFLAGS="-A warnings -A deprecated"
```

**Which to Use:**
- Try Solution 1 first (cleaner)
- Add Solution 2 if warnings persist from other sources

---

### **Problem 2: External Crate Bug (Unfixable)**

**Symptom:**
```
test table::parquet::tests::load_simple_parquet ... FAILED
thread panicked at 'misaligned pointer dereference'
```

**Investigation:**
```bash
cargo tree | grep parquet  # Check locked version
```

If `Cargo.lock` exists and version is old with known bugs:

**Solution: Skip the Specific Tests**

In `test.sh`:
```bash
#! /usr/bin/env bash
set -euxo pipefail

cargo test -- \
  --skip table::parquet::tests::load_simple_parquet \
  --skip table::parquet::tests::load_partitions
```

**When to Use:** External crate bug + locked Cargo.lock = can't update = skip tests.

**Document in Feedback:**
```
Skipped tests: Two parquet tests crash due to a memory alignment bug 
in the parquet v5.1.0 library (locked in Cargo.lock). Since we can't 
update this external dependency, we skip these specific tests.
```

---

### **Problem 3: Rust Version Too Old/New**

**Symptom:**
```
error: package requires Rust version 1.70.0 or later
```

**Solution: Use Specific Rust Version**

```dockerfile
FROM rust:1.75.0-slim-bookworm
```

**How to Choose Version:**
1. Look at commit date
2. Choose Rust version from ~6 months after that date
3. Common safe versions: `1.75.0`, `1.82.0`, `1.91.1`

---

<a name="chapter-10"></a>
## **Chapter 10: Platform & Architecture Issues**

### **Problem: Exec Format Error**

**Symptom:**
```
Failed to build image: Unexpected OS error "Exec format error", errno=8
```

**Root Cause:** Architecture mismatch (ARM host trying to run x86_64 image).

**Solution:**

```bash
uv run enval-cli --language rust --commit-hash <HASH> --platform linux/amd64
```

**Pro Tip:** Add this to your shell alias:
```bash
alias enval='uv run enval-cli --platform linux/amd64'
```

---

## **PART IV: ADVANCED TECHNIQUES**

---

<a name="chapter-11"></a>
## **Chapter 11: Side-by-Side Library Installation**

### **The Golden Technique for C/C++ Libraries**

When old code requires older versions of system libraries (OpenSSL 1.1.x, PostgreSQL 12, etc.), install them **alongside** the system version.

### **Case Study: OpenSSL 1.1.x on Bookworm (has OpenSSL 3.x)**

#### **The Problem**
```
error: openssl-sys v0.9.61 cannot compile against OpenSSL 3.x
```

Old Rust code uses `openssl-sys` v0.9.61 which only works with OpenSSL 1.1.x.
Debian Bookworm only provides OpenSSL 3.x.

#### **The Solution: Compile OpenSSL 1.1.x from Source**

```dockerfile
RUN apt-get update && \
    apt-get install -y --no-install-recommends \
        wget \
        build-essential \
        zlib1g-dev && \
    cd /tmp && \
    wget -q https://www.openssl.org/source/openssl-1.1.1w.tar.gz && \
    tar -xzf openssl-1.1.1w.tar.gz && \
    cd openssl-1.1.1w && \
    ./config --prefix=/usr/local/openssl-1.1.1 \
             --openssldir=/usr/local/openssl-1.1.1 \
             shared zlib && \
    make -j"$(nproc)" && \
    make install && \
    cd / && \
    rm -rf /tmp/openssl-1.1.1w* && \
    rm -rf /var/lib/apt/lists/*

ENV OPENSSL_DIR=/usr/local/openssl-1.1.1
ENV OPENSSL_LIB_DIR=/usr/local/openssl-1.1.1/lib
ENV OPENSSL_INCLUDE_DIR=/usr/local/openssl-1.1.1/include
ENV LD_LIBRARY_PATH=/usr/local/openssl-1.1.1/lib
ENV PKG_CONFIG_PATH=/usr/local/openssl-1.1.1/lib/pkgconfig
```

#### **Why This Works**

1. **Custom Prefix:** `--prefix=/usr/local/openssl-1.1.1` installs to separate location
2. **Environment Variables:** Tell Rust where to find it
3. **No Conflict:** System OpenSSL 3.x remains untouched
4. **LD_LIBRARY_PATH:** Ensures runtime loading works

#### **Template for Other Libraries**

```dockerfile
# Install build dependencies
RUN apt-get update && \
    apt-get install -y --no-install-recommends \
        wget \
        build-essential \
        <library-specific-deps> && \
    cd /tmp && \
    wget -q <source_tarball_url> && \
    tar -xzf <tarball> && \
    cd <source_dir> && \
    ./configure --prefix=/usr/local/<library_name> \
                --<other-flags> && \
    make -j"$(nproc)" && \
    make install && \
    cd / && \
    rm -rf /tmp/<source_dir>* && \
    rm -rf /var/lib/apt/lists/*

# Set environment variables for the build system
ENV <LIBRARY>_DIR=/usr/local/<library_name>
ENV <LIBRARY>_LIB_DIR=/usr/local/<library_name>/lib
ENV <LIBRARY>_INCLUDE_DIR=/usr/local/<library_name>/include
ENV LD_LIBRARY_PATH=/usr/local/<library_name>/lib
ENV PKG_CONFIG_PATH=/usr/local/<library_name>/lib/pkgconfig
```

### **When to Use Side-by-Side Installation**

✅ **Use When:**
- Old code requires older system library version
- Newer version breaks compatibility
- Library source code is available
- Build time increase is acceptable

❌ **Don't Use When:**
- Simple package update would work
- Library is Rust-native (use Cargo instead)
- Build would take >10 minutes

---

<a name="chapter-12"></a>
## **Chapter 12: Cargo Patching Strategies**

### **Strategy 1: Patch from Git**

**Use Case:** Dependency is yanked from crates.io but source exists on GitHub.

```dockerfile
RUN mkdir -p .cargo && \
    echo '[patch.crates-io]' >> .cargo/config.toml && \
    echo 'xml-rs = { git = "https://github.com/netvl/xml-rs", tag = "0.8.4" }' >> .cargo/config.toml
```

### **Strategy 2: Patch with Path**

**Use Case:** You've modified a dependency locally.

```dockerfile
RUN mkdir -p .cargo && \
    echo '[patch.crates-io]' >> .cargo/config.toml && \
    echo 'some-crate = { path = "/custom/path/to/crate" }' >> .cargo/config.toml
```

### **Strategy 3: Update Specific Crate**

**Use Case:** Locked version has bugs, newer version compatible.

```dockerfile
RUN cargo update -p <crate_name> --precise <version>
```

### **Strategy 4: Replace Git Dependency**

**Use Case:** Cargo.toml points to git but crates.io version works.

```dockerfile
RUN sed -i 's|package = { git.*|package = "version"|' path/to/Cargo.toml && \
    rm -f Cargo.lock && \
    cargo generate-lockfile
```

### **Decision Tree**

```
Is dependency yanked?
├─ YES: All versions yanked?
│  ├─ YES: Source on GitHub?
│  │  ├─ YES → Use Strategy 1 (patch from git)
│  │  └─ NO → Quarantine
│  └─ NO: Newer version works?
│     ├─ YES → Use Strategy 3 (cargo update)
│     └─ NO → Try Strategy 1
└─ NO: Is it a git dependency causing issues?
   ├─ YES: Crates.io version exists?
   │  ├─ YES → Use Strategy 4 (replace git with version)
   │  └─ NO: Git repo deleted?
   │     ├─ YES → Quarantine
   │     └─ NO → Debug further
   └─ NO → Different issue, check other chapters
```

---

<a name="chapter-13"></a>
## **Chapter 13: Conditional Compilation**

### **Why Conditional Logic?**

Different commits may have different structures. Your Dockerfile needs to adapt.

### **Pattern 1: Check File Existence**

```dockerfile
RUN if [ -f "path/to/file" ]; then \
        <commands_if_exists>; \
    fi
```

**Example:**
```dockerfile
RUN if [ -f Cargo.toml ]; then \
        cargo test --no-run; \
    fi
```

### **Pattern 2: Check Directory Existence**

```dockerfile
RUN if [ -d "directory_name" ]; then \
        cd directory_name && \
        <commands>; \
    fi
```

**Example:**
```dockerfile
RUN if [ -d "pg_search" ]; then \
        cd pg_search && \
        cargo pgrx install --features icu; \
    fi
```

### **Pattern 3: Check File Contents**

```dockerfile
RUN if grep -q 'pattern' file; then \
        <commands_if_found>; \
    fi
```

**Example:**
```dockerfile
RUN if grep -q 'connectorx.*git' columnq/Cargo.toml; then \
        sed -i 's|connectorx = { git.*|connectorx = "0.3"|' columnq/Cargo.toml; \
    fi
```

### **Pattern 4: Complex Multi-Condition**

```dockerfile
RUN if [ -d "pg_search" ]; then \
        cd pg_search && \
        if grep -q "pg17" Cargo.toml; then \
            cargo pgrx install --pg-config=/usr/lib/postgresql/17/bin/pg_config --features icu; \
        elif grep -q "pg16" Cargo.toml; then \
            cargo pgrx install --pg-config=/usr/lib/postgresql/17/bin/pg_config; \
        fi; \
    fi
```

### **Pattern 5: Extract and Use Variable**

```dockerfile
RUN VERSION=$(grep 'pgrx =' Cargo.toml | head -n 1 | grep -oP '"\K[^"]+' | tr -d '=') && \
    echo "Installing pgrx version: ${VERSION}" && \
    cargo install --locked cargo-pgrx --version "${VERSION}"
```

### **Best Practices**

1. **Always quote variables:** `"${VERSION}"` not `$VERSION`
2. **Use `set -e` within blocks** to catch errors
3. **Keep conditions simple** - complex logic is hard to debug
4. **Test both branches** - ensure both true and false cases work

---

## **PART V: DECISION MAKING**

---

<a name="chapter-14"></a>
## **Chapter 14: When to Fix vs. Quarantine**

### **The Decision Matrix**

| Issue Type | Fixable? | Action | Example |
|------------|----------|--------|---------|
| Yanked dependency + git source exists | ✅ YES | Cargo patch from git | `xml-rs` case |
| Yanked dependency + no git source | ❌ NO | Quarantine | (rare) |
| Git dependency deleted (404) | ❌ NO | Quarantine | `federated-query` |
| OpenSSL version incompatibility | ✅ YES | Side-by-side install | `openssl-sys` v0.9.61 |
| Crate version API mismatch | ✅ YES | `cargo update -p` | `num-bigint` |
| Compiler warnings as errors | ✅ YES | Remove `#![deny(warnings)]` | `roapi` case |
| External crate bug (locked) | ⚠️ PARTIAL | Skip specific tests | `parquet` v5.1.0 |
| Rust version incompatibility | ✅ YES | Use older/newer Rust | Use `rust:1.75.0` |
| Architecture mismatch | ✅ YES | Add `--platform` flag | ARM→x86_64 |

### **The L1 Reviewer's Mindset**

**L1 reviewers expect you to:**
1. ✅ Try creative solutions first
2. ✅ Document what you tried
3. ✅ Provide clear reasoning for quarantine
4. ✅ Maximize passing commits

**L1 reviewers will reject if you:**
1. ❌ Quarantine too early without trying solutions
2. ❌ Use `|| true` to hide failures
3. ❌ Don't test all commits
4. ❌ Provide vague explanations

### **Questions to Ask Before Quarantining**

1. Have I tried patching from git?
2. Have I tried different Rust versions?
3. Have I tried side-by-side library installation?
4. Have I tried cargo update for specific crates?
5. Have I checked if the issue is source code vs. ecosystem?
6. Can I skip specific tests instead of the entire commit?

**Only quarantine if ALL answers are yes AND issue remains unfixable.**

---

<a name="chapter-15"></a>
## **Chapter 15: Cost-Benefit Analysis**

### **Build Time Considerations**

| Technique | Build Time Impact | When Worth It |
|-----------|-------------------|---------------|
| `cargo update -p` | +5-10s | Almost always |
| Remove `#![deny(warnings)]` | +2-5s | Almost always |
| Side-by-side OpenSSL | +2-3 min | Fixes multiple commits |
| Side-by-side PostgreSQL | +5-10 min | Fixes multiple commits |
| Cargo patch from git | +10-30s | Fixes all commits |
| Complex conditionals | +5-15s | Fixes commit variations |

### **Commit Success Rate Goals**

| Success Rate | Rating | Action |
|--------------|--------|--------|
| 90-100% | ⭐⭐⭐ Excellent | Submit! |
| 70-89% | ⭐⭐ Good | Review failed commits once more |
| 50-69% | ⭐ Acceptable | Check if more commits fixable |
| <50% | 🔴 Poor | Reevaluate approach |

### **When to Stop Trying**

**Stop and quarantine when:**
1. You've spent >2 hours on a single commit
2. The issue is clearly ecosystem-level (deleted repos)
3. Build time would exceed 15 minutes
4. All documented strategies have been attempted

**The 80/20 Rule:** 80% of commits should work with 20% effort. Don't spend 80% effort on the last 20% of commits unless there's a clear path.

---

## **APPENDIX**

---

<a name="appendix-a"></a>
## **Appendix A: Quick Reference Cheat Sheet**

### **Command Cheat Sheet**

```bash
# Lint check
uv run enval-lint --language rust --commit-hash <HASH>

# Build and test
uv run enval-cli --language rust --commit-hash <HASH> --debug

# With platform flag
uv run enval-cli --language rust --commit-hash <HASH> --platform linux/amd64 --debug

# Test specific script
uv run enval-cli --language rust --commit-hash <HASH> --test-script ./custom_test.sh
```

### **Dockerfile Snippet Library**

**Git clone pattern:**
```dockerfile
RUN git init && \
    git remote add origin ${SWEBENCH_REPO} && \
    git fetch --depth 1 origin ${SWEBENCH_COMMIT_HASH} && \
    git checkout FETCH_HEAD && \
    git remote remove origin
```

**OpenSSL 1.1.x side-by-side:**
```dockerfile
RUN cd /tmp && \
    wget -q https://www.openssl.org/source/openssl-1.1.1w.tar.gz && \
    tar -xzf openssl-1.1.1w.tar.gz && \
    cd openssl-1.1.1w && \
    ./config --prefix=/usr/local/openssl-1.1.1 \
             --openssldir=/usr/local/openssl-1.1.1 shared zlib && \
    make -j"$(nproc)" && make install && \
    cd / && rm -rf /tmp/openssl-1.1.1w*

ENV OPENSSL_DIR=/usr/local/openssl-1.1.1
ENV OPENSSL_LIB_DIR=/usr/local/openssl-1.1.1/lib
ENV OPENSSL_INCLUDE_DIR=/usr/local/openssl-1.1.1/include
ENV LD_LIBRARY_PATH=/usr/local/openssl-1.1.1/lib
```

**Remove deny(warnings):**
```dockerfile
RUN find . -name "*.rs" -type f -exec sed -i '/#!\[deny(warnings)\]/d' {} +
```

**Cargo update specific crate:**
```dockerfile
RUN cargo update -p <crate_name> --precise <version>
```

**Cargo patch from git:**
```dockerfile
RUN mkdir -p .cargo && \
    echo '[patch.crates-io]' >> .cargo/config.toml && \
    echo '<crate> = { git = "<url>", tag = "<tag>" }' >> .cargo/config.toml
```

---

<a name="appendix-b"></a>
## **Appendix B: Error Message Decoder**

### **Dependency Errors**

| Error Message | Meaning | Chapter |
|---------------|---------|---------|
| `version X.Y.Z is yanked` | Crate removed from crates.io | Ch. 8 |
| `could not read Username` | Git dependency unreachable | Ch. 8 |
| `failed to select a version` | Version conflict/all yanked | Ch. 8 |
| `revision XXX not found` | Git commit doesn't exist | Ch. 8 |

### **Compilation Errors**

| Error Message | Meaning | Chapter |
|---------------|---------|---------|
| `error[E0308]: mismatched types` | API changed between versions | Ch. 8 |
| `#[deny(warnings)]` | Warnings treated as errors | Ch. 9 |
| `cannot find X in this scope` | Missing dependency/import | Ch. 9 |
| `requires Rust version X` | Wrong Rust version | Ch. 9 |

### **System Errors**

| Error Message | Meaning | Chapter |
|---------------|---------|---------|
| `Exec format error` | Architecture mismatch | Ch. 10 |
| `could not find OpenSSL` | Missing/wrong OpenSSL version | Ch. 11 |
| `pkg-config failed` | Missing system library | Ch. 11 |

---

<a name="appendix-c"></a>
## **Appendix C: Success Stories**

### **Success Story 1: PistonDevelopers/conrod**

**Challenge:** All 7 commits failed due to yanked `xml-rs` dependency.

**Initial Approach:** Recommended quarantine (incorrect).

**L1 Reviewer Feedback:** "Try patching from git source and using Rust 1.75.0"

**Solution Applied:**
```dockerfile
FROM rust:1.75.0-slim-bookworm

RUN mkdir -p .cargo && \
    echo '[patch.crates-io]' >> .cargo/config.toml && \
    echo 'xml-rs = { git = "https://github.com/netvl/xml-rs", tag = "0.8.4" }' >> .cargo/config.toml
```

**Result:** Some commits fixed!

**Lesson Learned:** Don't give up on yanked dependencies - check GitHub for source.

---

### **Success Story 2: roapi/roapi**

**Challenge:** 1/5 commits passing. Multiple issues:
- OpenSSL 3.x incompatibility
- `num-bigint` API mismatch
- `#![deny(warnings)]` blocking compilation
- Parquet crate bug causing test failures

**Initial Result:** 1/5 (20%)

**L1 Reviewer Feedback:** "Did you try installing OpenSSL 1.1.x?"

**Solutions Applied:**
1. Side-by-side OpenSSL 1.1.x installation
2. `cargo update -p num-bigint --precise 0.4.6`
3. Removed `#![deny(warnings)]` from source
4. Skipped problematic parquet tests

**Final Result:** 3/5 (60%) - 200% improvement!

**Lesson Learned:** Creative problem-solving and combining multiple techniques can dramatically improve results.

---

### **Success Story 3: paradedb/paradedb**

**Challenge:** Complex PostgreSQL + Rust + extensions project.

**Solutions Applied:**
1. Installed PostgreSQL 17 from official repository
2. Dynamically extracted and installed `pgrx` version from Cargo.toml
3. Compiled `pgvector` extension from source
4. Conditional compilation based on commit structure
5. Proper `SHELL` placement for pipefail

**Key Techniques:**
- Side-by-side C library installation
- Dynamic version extraction
- Conditional logic for commit variations
- Linter-compliant git patterns

**Lesson Learned:** Complex projects require multiple advanced techniques working together.

---

## **🏆 THE GENERALIZED STRATEGIES**

### **For C/C++ Libraries (OpenSSL, PostgreSQL, etc.)**

**When:** Old code requires older library versions.

**Strategy:** Side-by-side installation to custom prefix.

**Steps:**
1. Download source tarball
2. `./configure --prefix=/usr/local/<name>`
3. `make && make install`
4. Set environment variables pointing to custom location

**Time Cost:** 2-10 minutes build time

**Success Rate:** Very high for library version issues

---

### **For Rust Crate Versions**

**When:** Locked `Cargo.lock` has incompatible version.

**Strategy:** Targeted version update.

**Steps:**
```dockerfile
RUN cargo update -p <crate_name> --precise <version>
```

**How to find version:** Check crates.io, try slightly newer versions.

**Time Cost:** 5-10 seconds

**Success Rate:** High if API is compatible

---

### **For Yanked/Deleted Rust Crates**

**When:** Crates.io shows "yanked" for all versions.

**Strategy:** Cargo patch from git source.

**Steps:**
```dockerfile
RUN mkdir -p .cargo && \
    echo '[patch.crates-io]' >> .cargo/config.toml && \
    echo '<crate> = { git = "<github_url>", tag = "<tag>" }' >> .cargo/config.toml
```

**Fallback:** If git repo deleted (404) → Quarantine.

**Time Cost:** 10-30 seconds

**Success Rate:** Very high if source exists

---

### **For Rust Compiler Incompatibility**

**When:** Code written for older/newer Rust version.

**Strategy:** Match Rust version to commit era.

**Steps:**
```dockerfile
FROM rust:<version>-slim-bookworm
```

**Version Selection Guide:**
- 2018-2019 commits → Try `1.75.0`
- 2020-2022 commits → Try `1.75.0` to `1.82.0`
- 2023+ commits → Try `1.82.0` to `1.91.1`

**Time Cost:** No additional time

**Success Rate:** Medium (other issues may exist)

---

## **📖 CLOSING WORDS**

### **The Path to L1 Reviewer**

You're on the right track! Here's what separates L0 from L1:

**L0 Reviewer:**
- Follows instructions
- Creates working Dockerfiles
- Documents issues

**L1 Reviewer:**
- Thinks creatively about solutions
- Combines multiple techniques
- Pushes back on early quarantine
- Provides detailed technical feedback
- Mentors L0 reviewers

### **Your Growth Mindset**

1. **Never assume something is unfixable** until you've tried all strategies
2. **Document everything** - your future self will thank you
3. **Learn from L1 feedback** - they're showing you the path
4. **Build your pattern library** - save successful Dockerfiles
5. **Think in systems** - understand how pieces fit together

### **Next Steps**

1. ✅ Use this guide for every task
2. ✅ Add new learnings to relevant chapters
3. ✅ Build a personal snippet library
4. ✅ Track your success rates over time
5. ✅ Aim for 70%+ success rate consistently

---

## **📝 NOTES SECTION**

**Use this space to add your own discoveries:**

```
Task: 
Date: 
Issue: 
Solution: 
Success Rate: 
Time Spent: 
Key Learnings: 

---

Task: 
Date: 
Issue: 
Solution: 
Success Rate: 
Time Spent: 
Key Learnings: 

---
```

---

**🎯 Remember: Every failed commit is a learning opportunity. Every L1 feedback is a masterclass. Keep this guide close, keep learning, and you'll reach L1 reviewer status!**

**Good luck on your journey! 🚀**

---

*End of The Golden Dockerfile Guide v1.0*