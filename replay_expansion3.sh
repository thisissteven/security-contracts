#!/usr/bin/env bash
#
# replay_expansion3.sh - POSIX driver for the 20 merged strict-Grade-A replays.
#
# Runs the 10 Aider and 10 OpenCode cases in prep/phase5/grade_a_expansion3.*.
# Every fix commit is an ancestor of the upstream default branch. For each case
# the script checks out the recorded pre-fix tree, transplants the fix tree's
# regression test, runs it (expect FAIL), checks out the fix commit, and runs
# the same test again (expect PASS). Logs go to <Root>/logs; the summary goes
# to <Root>/replay-results.md and .json.
#
# Clones and virtual environments are kept outside the thesis repository.
# The default root is $HOME/replay.
#
# Usage:
#   ./replay_expansion3.sh --plan                  print the case plan
#   ./replay_expansion3.sh                         all 20 cases into $HOME/replay
#   ./replay_expansion3.sh --harness Aider         the 10 Aider cases
#   ./replay_expansion3.sh --harness OpenCode      the 10 OpenCode cases
#   ./replay_expansion3.sh --case AIDER-a9fe4532c  one case (repeatable, comma lists ok)
#   ./replay_expansion3.sh --root /tmp/replay      different work directory
#
# Flags: --reinstall, --skip-install.
#
# Requires Git and, for OpenCode, Bun 1.4.5 or newer. Aider needs Python
# 3.10-3.14. Network is used only for clone/fetch, pip and bun install; the
# tests themselves make no model or network calls.
#
# Needs bash 3.2+, so no associative arrays or mapfile.

set -u

# Husky's prepare script is irrelevant to the tests and can fail on some
# platforms; skip it.
export HUSKY=0

# ---------------------------------------------------------------------------
# Options
# ---------------------------------------------------------------------------

ROOT="${HOME:-$PWD}/replay"
HARNESS=All
CASE_IDS=()
PLAN=0
REINSTALL=0
SKIP_INSTALL=0

usage() {
    awk 'NR > 2 { if ($0 !~ /^#/) exit; sub(/^# ?/, ""); print }' "$0"
}

add_cases() {
    local spec=$1 part
    local IFS=','
    for part in $spec; do
        part=$(printf '%s' "$part" | tr -d '[:space:]' | tr '[:lower:]' '[:upper:]')
        [ -n "$part" ] && CASE_IDS+=("$part")
    done
}

while [ $# -gt 0 ]; do
    case "$1" in
        --root)
            [ $# -ge 2 ] || { echo "--root needs a value" >&2; exit 2; }
            ROOT=$2; shift 2 ;;
        --root=*) ROOT=${1#--root=}; shift ;;
        --harness)
            [ $# -ge 2 ] || { echo "--harness needs a value" >&2; exit 2; }
            HARNESS=$2; shift 2 ;;
        --harness=*) HARNESS=${1#--harness=}; shift ;;
        --case|--caseid|--case-id)
            [ $# -ge 2 ] || { echo "--case needs a value" >&2; exit 2; }
            add_cases "$2"; shift 2 ;;
        --case=*|--caseid=*|--case-id=*) add_cases "${1#*=}"; shift ;;
        --plan) PLAN=1; shift ;;
        --reinstall) REINSTALL=1; shift ;;
        --skip-install) SKIP_INSTALL=1; shift ;;
        -h|--help) usage; exit 0 ;;
        *) echo "Unknown argument: $1 (try --help)" >&2; exit 2 ;;
    esac
done

case "$HARNESS" in
    All|all) HARNESS=All ;;
    Aider|aider) HARNESS=Aider ;;
    OpenCode|opencode) HARNESS=OpenCode ;;
    *) echo "Unknown harness '$HARNESS' (use All, Aider or OpenCode)" >&2; exit 2 ;;
esac

say() { printf '%s\n' "$*" >&2; }
warn() { printf 'WARNING: %s\n' "$*" >&2; }

# ---------------------------------------------------------------------------
# Case definitions
# ---------------------------------------------------------------------------
# Each loader sets:
#   Aider:    BASE, FIX, FILES[], ARGS[], PATTERN
#   OpenCode: BASE, FIX, PKG_DIR, PKG_TESTS[], TIMEOUT, FILTER, PATTERN

AIDER_IDS=(
    AIDER-a9fe4532c
    AIDER-c1e55614
    AIDER-a57d9e55
    AIDER-1a5a6186
    AIDER-e8e1bd55
    AIDER-c71a92ac
    AIDER-5c92491b
    AIDER-bc1272f0
    AIDER-bfaad12c
    AIDER-66e9c383
)

load_aider_case() {
    ID=$1
    FILES=()
    ARGS=()
    PATTERN=''
    case "$ID" in
        AIDER-a9fe4532c)
            BASE=5e60417e5d282c43d5fe69921e9ca8b8a2973cff
            FIX=a9fe4532c7ab722c02982a7702fbb502b39c4886
            FILES=('tests/test_coder.py' 'tests/test_commands.py')
            ARGS=(
                'tests/test_coder.py::TestCoder::test_skip_aiderignored_files'
                'tests/test_commands.py::TestCommands::test_cmd_add_aiderignored_file'
            )
            PATTERN='ignoreme3|test_skip_aiderignored_files|test_cmd_add_aiderignored_file'
            ;;
        AIDER-c1e55614)
            BASE=ea97d0844947d0f6ec1472dd8f7b7f6455680476
            FIX=c1e55614f7bf5850e858cff17209d472c3c6dbe6
            FILES=('aider/tests/test_commands.py')
            ARGS=('aider/tests/test_commands.py::TestCommands::test_cmd_undo_with_dirty_files_not_in_last_commit')
            PATTERN='AssertionError|not made by aider'
            ;;
        AIDER-a57d9e55)
            BASE=2192a5efb2dd97fb8eb210595d6c8469a08fd7db
            FIX=a57d9e55d6f7c528af0cd27ea42fce429848bdb0
            FILES=('tests/basic/test_main.py')
            ARGS=('tests/basic/test_main.py::TestMain::test_setup_git_home_directory_creation_error')
            PATTERN='OSError: Permission denied'
            ;;
        AIDER-1a5a6186)
            BASE=653f0c77effd9271e3d076c373d2cce6988151d8
            FIX=1a5a618608137182fb980e91b92dbf6f580557b9
            FILES=('tests/basic/test_main.py')
            ARGS=('tests/basic/test_main.py::TestMain::test_main_exit_with_git_command_not_found')
            PATTERN='GitCommandNotFound|SystemExit'
            ;;
        AIDER-e8e1bd55)
            BASE=301c4265b76a5b8c4a939acb59314e091cacebec
            FIX=e8e1bd556f4dd1ad175a76fb402134f658824804
            FILES=('tests/basic/test_editblock.py')
            ARGS=('tests/basic/test_editblock.py::TestUtils::test_new_file_created_in_same_folder')
            PATTERN='path/to/a/file1.txt|AssertionError'
            ;;
        AIDER-c71a92ac)
            BASE=85f23b3408191e044079f1d0ad3ab85fc7628371
            FIX=c71a92ac845bea652e6fb29968b8449ec6ee69ea
            FILES=('tests/basic/test_editblock.py')
            ARGS=('-p' 'replay_llm_guard' 'tests/basic/test_editblock.py::TestUtils::test_create_new_file_with_other_file_in_chat')
            PATTERN='AssertionError|creating a new file'
            ;;
        AIDER-5c92491b)
            BASE=083605e2d762e6281a9230f5ea2de9ddaa88a1a9
            FIX=5c92491bc085d5d10c80bced00d07a916bf4ad2f
            FILES=('tests/basic/test_sanity_check_repo.py')
            ARGS=('tests/basic/test_sanity_check_repo.py::test_sanity_check_repo_with_corrupt_index')
            PATTERN="codec can't decode|AssertionError"
            ;;
        AIDER-bc1272f0)
            BASE=0049e78250513a98195ac3255224823d9d18869d
            FIX=bc1272f02906be9f118ebd40fc8e9a5f236b74f9
            FILES=('tests/basic/test_main.py')
            ARGS=('tests/basic/test_main.py::TestMain::test_argv_file_respects_git')
            PATTERN='not_in_git.txt|AssertionError'
            ;;
        AIDER-bfaad12c)
            BASE=395188043bf30e59aaec0dab0331d876ea68792d
            FIX=bfaad12cac828cd098294c7d7980a6bef614f3f1
            FILES=('tests/basic/test_repo.py')
            ARGS=('tests/basic/test_repo.py::TestRepo::test_diffs_with_single_byte_encoding')
            PATTERN='UnicodeEncodeError|surrogates not allowed'
            ;;
        AIDER-66e9c383)
            BASE=a716fda897be96df81e6a805533c4139e5793875
            FIX=66e9c3834a62b969ad6d1ead4c9199f9625e41ef
            FILES=('tests/basic/test_editblock.py')
            ARGS=('tests/basic/test_editblock.py::TestUtils::test_find_filename')
            PATTERN="'file3.py' != 'dir/file3.py'|AssertionError"
            ;;
        *) printf 'Unknown Aider case id: %s\n' "$ID" >&2; return 1 ;;
    esac
}

OPENCODE_IDS=(
    OPENCODE-c29392d085
    OPENCODE-ca28dd02ec
    OPENCODE-e76cf967e6
    OPENCODE-748fcb7ebd
    OPENCODE-5970c12d90
    OPENCODE-42a3cf9645
    OPENCODE-a2dcf2dff0
    OPENCODE-d484f070d1
    OPENCODE-820c984d47
    OPENCODE-49593c1ec4
)

load_opencode_case() {
    ID=$1
    PKG_DIR=''
    PKG_TESTS=()
    TIMEOUT=''
    FILTER=''
    PATTERN='[1-9][0-9]* fail'
    case "$ID" in
        OPENCODE-c29392d085)
            BASE=46f243fea71c65464471fcf1f5a807dd860c0f8f
            FIX=c29392d0857f11208753bd95be76c6069c070289
            PKG_DIR=packages/opencode
            PKG_TESTS=('test/session/message-v2.test.ts' 'test/session/processor-effect.test.ts')
            ;;
        OPENCODE-ca28dd02ec)
            BASE=2017dc165c7c2bf07c3578d1405caf1c82d66598
            FIX=ca28dd02ec8eb98a7ad8afea83fdbc3105c48453
            PKG_DIR=packages/opencode
            PKG_TESTS=('test/session/compaction.test.ts' 'test/session/messages-pagination.test.ts')
            TIMEOUT=30000
            FILTER='tail|pre-compaction|repeated'
            ;;
        OPENCODE-e76cf967e6)
            BASE=c2723b5ea070ed7e45cc241ac64c0760d427fc56
            FIX=e76cf967e60995986a4dd99d818fc900fa82f904
            PKG_DIR=packages/opencode
            PKG_TESTS=('test/session/prompt.test.ts')
            TIMEOUT=30000
            FILTER='finalizes assistant when cancelled before processor creation completes'
            ;;
        OPENCODE-748fcb7ebd)
            BASE=d5f397a2da98be28df257325ca49a6c2bdf44a84
            FIX=748fcb7ebd2df3c6b24948f5fdddeeb3fa26b867
            PKG_DIR=packages/opencode
            PKG_TESTS=('test/session/prompt.test.ts')
            TIMEOUT=30000
            FILTER='loop exits without an LLM request for interrupted orphan tool calls'
            ;;
        OPENCODE-5970c12d90)
            BASE=116a4e33baaf32b9e52550b719d71bf85ea81574
            FIX=5970c12d9058a3e39d62d57e74e2540573592d30
            PKG_DIR=packages/opencode
            PKG_TESTS=('test/cli/run/stream.transport.test.ts' 'test/cli/run/scrollback.surface.test.ts')
            TIMEOUT=30000
            ;;
        OPENCODE-42a3cf9645)
            BASE=04c6bed240ea466bbe70d08ea47394a62d794a4b
            FIX=42a3cf964597c3b4aa9226d4a5f0b2465c769cf2
            PKG_DIR=packages/core
            PKG_TESTS=('test/session-prompt.test.ts')
            TIMEOUT=30000
            FILTER='commits a staged revert before admitting a new prompt'
            ;;
        OPENCODE-a2dcf2dff0)
            BASE=7477e21b021a3998758747634fff9cbeaaf76ae7
            FIX=a2dcf2dff03be3f738c3ba5c480f326464706665
            PKG_DIR=packages/core
            PKG_TESTS=('test/session-execution.test.ts')
            TIMEOUT=30000
            FILTER="wakes idle shell owners and delivers recovered notices exactly once|wakes the owner for a silent shell failure persisted before its completion notification|does not bypass a claimed owner's restart budget for a shell notice"
            ;;
        OPENCODE-d484f070d1)
            BASE=8890294bf05de375ea5a7bf7e0e42b0e2aa43e54
            FIX=d484f070d16132f6b8dc7416f8d3777f09a13650
            PKG_DIR=packages/core
            PKG_TESTS=('test/tool-read.test.ts')
            TIMEOUT=30000
            FILTER='recovers a unique file whose non-breaking spaces differ|does not recover ambiguous files|does not recover a directory'
            ;;
        OPENCODE-820c984d47)
            BASE=c814f84c87e9acb647b4c88047a26f5f49217979
            FIX=820c984d475c5ad0b60c8a2f5aabc715e57eaf4c
            PKG_DIR=packages/core
            PKG_TESTS=('test/session-runner.test.ts')
            TIMEOUT=30000
            ;;
        OPENCODE-49593c1ec4)
            BASE=ff837fe949bd19726c2de12bfae8516b71fa1ac7
            FIX=49593c1ec41deab3730861f1842e2835cd8dfe98
            PKG_DIR=packages/core
            PKG_TESTS=('test/session-runner.test.ts' 'test/session-runner-message.test.ts')
            TIMEOUT=30000
            ;;
        *) printf 'Unknown OpenCode case id: %s\n' "$ID" >&2; return 1 ;;
    esac
}

# ---------------------------------------------------------------------------
# Paths and helpers
# ---------------------------------------------------------------------------

AIDER_REPO=''
OC_REPO=''
LOG_DIR=''
STUB_DIR=''
REPORT_MD=''
REPORT_JSON=''
ERR_FILE=''
ACTIVE_INSTALL=''
VENV_PY=''
AIDER_INSTALL_TREE=5dc9490bb35f9729ef2c95d00a19ccd30c26339c

MISSING_MODULE_PATTERN='Cannot find module|Cannot find package|Could not resolve|Please install|No module named'
SETUP_ERROR_PATTERN='Cannot find module|Cannot find package|Could not resolve|Please install|ERROR collecting|No module named|no tests ran|file or directory not found'

RUN_CODE=0
RUN_OUT=''
REV=''
PYTHON_CMD=()

die() {
    printf '%s' "$*" > "$ERR_FILE" 2>/dev/null || true
    printf 'ERROR: %s\n' "$*" >&2
    exit 1
}

run() {
    local dir='' out
    if [ "${1:-}" = "--dir" ]; then
        dir=$2
        shift 2
    fi
    if [ -n "$dir" ]; then
        out=$( cd "$dir" 2>/dev/null && "$@" 2>&1 )
    else
        out=$( "$@" 2>&1 )
    fi
    RUN_CODE=$?
    RUN_OUT=$out
}

require_ok() {
    [ "$RUN_CODE" -eq 0 ] || die "$1 failed (exit $RUN_CODE):
$RUN_OUT"
}

git_in() {
    local repo=$1
    shift
    run --dir "$repo" git "$@"
}

reset_repo() {
    git_in "$1" reset --hard "$2"
    require_ok "git reset --hard $2"
}

remove_stray_test_files() {
    local repo=$1 rev=$2
    shift 2
    local file path
    for file in "$@"; do
        git_in "$repo" cat-file -e "$rev:$file"
        if [ "$RUN_CODE" -ne 0 ]; then
            path="$repo/$file"
            [ -e "$path" ] && rm -f "$path"
        fi
    done
}

copy_test_files() {
    local repo=$1 from=$2
    shift 2
    [ $# -gt 0 ] || return 0
    git_in "$repo" checkout "$from" -- "$@"
    require_ok "transplant tests from $from"
}

resolve_rev() {
    local repo=$1 rev=$2
    git_in "$repo" rev-parse --verify "$rev^{commit}"
    if [ "$RUN_CODE" -ne 0 ]; then
        warn "commit $rev not found in $repo; fetching it by SHA"
        git_in "$repo" fetch --no-tags origin "$rev"
        git_in "$repo" rev-parse --verify "$rev^{commit}"
        [ "$RUN_CODE" -eq 0 ] || die "cannot resolve '$rev' in $repo"
    fi
    REV=$(printf '%s\n' "$RUN_OUT" | tail -n 1)
}

save_log() {
    local name=$1 text=$2
    printf '%s' "$text" > "$LOG_DIR/$name.txt"
}

find_python() {
    local cand major minor
    for cand in python3.14 python3.13 python3.12 python3.11 python3.10 python3 python; do
        command -v "$cand" >/dev/null 2>&1 || continue
        run "$cand" -c 'import sys; print(sys.version_info[0], sys.version_info[1])'
        [ "$RUN_CODE" -eq 0 ] || continue
        major=$(printf '%s' "$RUN_OUT" | awk 'NR==1{print $1}')
        minor=$(printf '%s' "$RUN_OUT" | awk 'NR==1{print $2}')
        if [ "$major" = 3 ] && [ "$minor" -ge 10 ] 2>/dev/null && [ "$minor" -le 14 ] 2>/dev/null; then
            PYTHON_CMD=("$cand")
            return 0
        fi
    done
    if command -v py >/dev/null 2>&1; then
        for minor in 14 13 12 11 10; do
            run py "-3.$minor" -c 'import sys; print(sys.version_info[0], sys.version_info[1])'
            [ "$RUN_CODE" -eq 0 ] || continue
            major=$(printf '%s' "$RUN_OUT" | awk 'NR==1{print $1}')
            if [ "$major" = 3 ]; then
                PYTHON_CMD=(py "-3.$minor")
                return 0
            fi
        done
    fi
    die 'No Python 3.10-3.14 found. Install Python 3.12 or 3.13 and re-run.'
}

ensure_aider_stub() {
    mkdir -p "$STUB_DIR"
    local stub="$STUB_DIR/tree_sitter_languages.py"
    if [ ! -f "$stub" ]; then
        cat > "$stub" <<'PY'
def get_parser(*args, **kwargs):
    return None


def get_language(*args, **kwargs):
    return None
PY
    fi
    local guard="$STUB_DIR/replay_llm_guard.py"
    if [ ! -f "$guard" ]; then
        cat > "$guard" <<'PY'
"""Pytest plugin for offline replay. Stops incidental model calls in tests."""


def pytest_configure(config):
    import aider.sendchat as sendchat

    def _no_llm(*args, **kwargs):
        return None

    sendchat.simple_send_with_retries = _no_llm
PY
    fi
    if [ -n "${PYTHONPATH:-}" ]; then
        export PYTHONPATH="$STUB_DIR:$PYTHONPATH"
    else
        export PYTHONPATH="$STUB_DIR"
    fi
}

venv_python() {
    local venv=$1
    if [ -x "$venv/bin/python" ]; then
        printf '%s' "$venv/bin/python"
    elif [ -x "$venv/Scripts/python.exe" ]; then
        printf '%s' "$venv/Scripts/python.exe"
    fi
}

version_lt() {
    awk -v a="$1" -v b="$2" 'BEGIN {
        n = split(a, x, "."); m = split(b, y, ".")
        k = (n > m ? n : m)
        for (i = 1; i <= k; i++) {
            xi = (i in x ? x[i] + 0 : 0)
            yi = (i in y ? y[i] + 0 : 0)
            if (xi < yi) exit 0
            if (xi > yi) exit 1
        }
        exit 1
    }'
}

join_by_comma() {
    local first=1 item
    for item in "$@"; do
        [ -n "$item" ] || continue
        if [ "$first" -eq 1 ]; then
            printf '%s' "$item"
            first=0
        else
            printf ', %s' "$item"
        fi
    done
}

sanitize() {
    printf '%s' "$1" | tr '\n|' ' ;'
}

json_escape() {
    printf '%s' "$1" \
        | sed -e 's/\\/\\\\/g' -e 's/"/\\"/g' \
        | awk 'BEGIN { ORS = "" } { if (NR > 1) printf "\\n"; print }'
}

# ---------------------------------------------------------------------------
# Setup
# ---------------------------------------------------------------------------

initialize_aider() {
    if [ ! -d "$AIDER_REPO/.git" ]; then
        say 'Cloning Aider...'
        run git clone --filter=blob:none https://github.com/Aider-AI/aider.git "$AIDER_REPO"
        require_ok 'git clone aider'
    fi

    local venv="$AIDER_REPO/.venv"
    local venv_py
    venv_py=$(venv_python "$venv")
    if [ -n "$venv_py" ]; then
        run "$venv_py" --version
        if [ "$RUN_CODE" -ne 0 ]; then
            warn 'The existing .venv is broken; recreating it.'
            venv_py=''
        fi
    fi
    if [ -z "$venv_py" ]; then
        find_python
        say "Creating venv with ${PYTHON_CMD[*]}..."
        [ -d "$venv" ] && rm -rf "$venv"
        run "${PYTHON_CMD[@]}" -m venv "$venv"
        require_ok 'create venv'
        venv_py=$(venv_python "$venv")
        [ -n "$venv_py" ] || die "venv was created but no python was found under $venv"
    fi
    VENV_PY=$venv_py

    # Install at a tree whose packaging supports the running Python; editable
    # installs then import the source tree at whatever commit is checked out.
    reset_repo "$AIDER_REPO" "$AIDER_INSTALL_TREE"
    ensure_aider_stub

    run --dir "$AIDER_REPO" "$VENV_PY" -c 'import aider, playwright, pkg_resources'
    if [ "$RUN_CODE" -ne 0 ] || [ "$REINSTALL" -eq 1 ]; then
        say 'Installing Aider, pytest, playwright and setuptools (editable)...'
        run "$VENV_PY" -m pip install -U pip
        [ "$RUN_CODE" -eq 0 ] || warn 'pip upgrade failed; continuing with the existing pip.'
        run --dir "$AIDER_REPO" "$VENV_PY" -m pip install -e . pytest playwright 'setuptools<81'
        if [ "$RUN_CODE" -ne 0 ]; then
            die "pip install -e . failed (exit $RUN_CODE):
$RUN_OUT"
        fi
    fi
}

initialize_opencode() {
    if [ ! -d "$OC_REPO/.git" ]; then
        say 'Cloning OpenCode...'
        run git clone --filter=blob:none https://github.com/anomalyco/opencode.git "$OC_REPO"
        require_ok 'git clone opencode'
    fi

    run bun --version
    [ "$RUN_CODE" -eq 0 ] || die 'Bun is not installed or not on PATH. Install Bun 1.4.5 or newer.'
    local version
    version=$(printf '%s' "$RUN_OUT" | tr -d '[:space:]' | sed 's/^v//')
    if version_lt "$version" 1.4.5; then
        die "Bun $version is too old. 1.4.5 or newer is required."
    fi
}

remove_photon_patch() {
    local pkg=$1 tmp
    tmp=$(mktemp "${TMPDIR:-/tmp}/pkgjson.XXXXXX") || die 'mktemp failed'
    awk -v key='"@silvia-odwyer/photon-node@0.3.4"' '
        { L[NR] = $0 }
        END {
            idx = 0
            for (i = 1; i <= NR; i++) if (index(L[i], key) > 0) idx = i
            if (idx == 0) exit 3
            next_nb = 0
            for (i = idx + 1; i <= NR; i++) if (L[i] ~ /[^ \t\r]/) { next_nb = i; break }
            prev_nb = 0
            for (i = idx - 1; i >= 1; i--) if (L[i] ~ /[^ \t\r]/) { prev_nb = i; break }
            drop_comma = (next_nb && L[next_nb] ~ /^[ \t\r]*}/)
            for (i = 1; i <= NR; i++) {
                if (i == idx) continue
                s = L[i]
                if (drop_comma && i == prev_nb) {
                    match(s, /,[ \t\r]*$/)
                    if (RSTART > 0 && RSTART > 1) s = substr(s, 1, RSTART - 1)
                }
                print s
            }
        }' "$pkg" > "$tmp"
    local status=$?
    if [ "$status" -eq 0 ]; then
        cat "$tmp" > "$pkg"
        say '  removed the photon-node patch entry'
    fi
    rm -f "$tmp"
    return "$status"
}

ensure_opencode_install() {
    local tree=$1 node_modules="$OC_REPO/node_modules"
    if [ -f "$ROOT/.active-install" ]; then
        ACTIVE_INSTALL=$(cat "$ROOT/.active-install" 2>/dev/null)
    fi
    if [ "$REINSTALL" -eq 0 ] && [ "$ACTIVE_INSTALL" = "$tree" ] && [ -d "$node_modules" ]; then
        return 0
    fi
    if [ "$SKIP_INSTALL" -eq 1 ]; then
        [ -d "$node_modules" ] || die 'SkipInstall was set but node_modules is missing.'
        ACTIVE_INSTALL=$tree
        printf '%s' "$tree" > "$ROOT/.active-install"
        return 0
    fi

    say "  installing dependencies at $tree (this can take a few minutes)..."
    reset_repo "$OC_REPO" "$tree"
    run --dir "$OC_REPO" bun install
    if [ "$RUN_CODE" -ne 0 ] && printf '%s' "$RUN_OUT" | grep -Eqi 'photon|failed applying patch'; then
        remove_photon_patch "$OC_REPO/package.json" || true
        run --dir "$OC_REPO" bun install
    fi
    save_log "install-$tree" "$RUN_OUT"
    [ "$RUN_CODE" -eq 0 ] || die "bun install failed at $tree. See logs/install-$tree.txt"
    reset_repo "$OC_REPO" "$tree"
    ACTIVE_INSTALL=$tree
    printf '%s' "$tree" > "$ROOT/.active-install"
}

# ---------------------------------------------------------------------------
# Case runners - each prints one pipe-delimited result line
# ---------------------------------------------------------------------------

run_aider_case() {
    local id=$1
    load_aider_case "$id" || die "unknown case $id"

    say "[$ID] Aider"
    resolve_rev "$AIDER_REPO" "$BASE"
    local base_ref=$REV
    resolve_rev "$AIDER_REPO" "$FIX"
    local fix_ref=$REV

    reset_repo "$AIDER_REPO" "$base_ref"
    if [ ${#FILES[@]} -gt 0 ]; then
        remove_stray_test_files "$AIDER_REPO" "$base_ref" "${FILES[@]}"
        copy_test_files "$AIDER_REPO" "$fix_ref" "${FILES[@]}"
    fi

    [ ${#ARGS[@]} -gt 0 ] || die "case $ID has no pytest arguments"
    local command="$VENV_PY -m pytest ${ARGS[*]} -q"
    run --dir "$AIDER_REPO" "$VENV_PY" -m pytest "${ARGS[@]}" -q
    local base_code=$RUN_CODE base_out=$RUN_OUT
    save_log "$ID.base" "# base: $base_ref
# command: $command

$base_out"

    reset_repo "$AIDER_REPO" "$fix_ref"
    run --dir "$AIDER_REPO" "$VENV_PY" -m pytest "${ARGS[@]}" -q
    local fix_code=$RUN_CODE fix_out=$RUN_OUT
    save_log "$ID.fix" "# fix: $fix_ref
# command: $command

$fix_out"

    local setup=0 marker=0 verdict note
    printf '%s' "$base_out" | grep -Eq "$SETUP_ERROR_PATTERN" && setup=1
    printf '%s' "$base_out" | grep -Eq "$PATTERN" && marker=1

    if [ "$setup" -eq 1 ]; then
        verdict=SETUP-ERROR
    elif [ "$base_code" -eq 0 ] || [ "$fix_code" -ne 0 ]; then
        verdict=FAIL
    elif [ "$marker" -eq 0 ]; then
        verdict=DIRECTION-ONLY
    else
        verdict=REPRODUCED
    fi

    note="base exit $base_code, fix exit $fix_code"
    if [ "$marker" -eq 0 ] && [ "$setup" -eq 0 ]; then
        note="$note; expected base marker '$PATTERN' not found"
    fi

    printf '%s|Aider|%s|%s|%s|%s|%s|%s\n' \
        "$ID" "$base_code" "$fix_code" \
        "${base_ref:0:12}" "${fix_ref:0:12}" "$verdict" "$(sanitize "$note")"
}

OC_CMD=''
OC_CODE=0
OC_OUT=''

run_opencode_package() {
    local pkg_dir="$OC_REPO/$PKG_DIR"
    local args=(test)
    if [ -n "$TIMEOUT" ]; then
        args+=(--timeout "$TIMEOUT")
    fi
    if [ -n "$FILTER" ]; then
        args+=(-t "$FILTER")
    fi
    args+=("${PKG_TESTS[@]}")
    OC_CMD="bun ${args[*]}"
    run --dir "$pkg_dir" bun "${args[@]}"
    OC_CODE=$RUN_CODE
    OC_OUT=$RUN_OUT
}

transplant_paths() {
    local t
    for t in "${PKG_TESTS[@]}"; do
        printf '%s/%s\n' "$PKG_DIR" "$t"
    done
}

run_opencode_case() {
    local id=$1
    load_opencode_case "$id" || die "unknown case $id"

    say "[$ID] OpenCode"
    resolve_rev "$OC_REPO" "$BASE"
    local base_ref=$REV
    resolve_rev "$OC_REPO" "$FIX"
    local fix_ref=$REV

    local transplant=()
    local line
    while IFS= read -r line; do
        [ -n "$line" ] && transplant+=("$line")
    done <<< "$(transplant_paths)"

    # Each merged case is installed at its recorded pre-fix tree. The fix commit
    # is a child commit and does not change package manifests.
    ensure_opencode_install "$base_ref"
    reset_repo "$OC_REPO" "$base_ref"
    remove_stray_test_files "$OC_REPO" "$base_ref" "${transplant[@]}"
    copy_test_files "$OC_REPO" "$fix_ref" "${transplant[@]}"

    run_opencode_package
    local base_code=$OC_CODE base_out=$OC_OUT base_cmd=$OC_CMD
    local base_text
    base_text="== $PKG_DIR :: $base_cmd (exit $base_code) ==
$base_out"
    save_log "$ID.base" "# base: $base_ref
# command: cd $PKG_DIR && $base_cmd

$base_text"

    if printf '%s' "$base_text" | grep -Eq "$MISSING_MODULE_PATTERN"; then
        say '  missing modules on base; reinstalling at the base tree and retrying'
        ensure_opencode_install "$base_ref"
        reset_repo "$OC_REPO" "$base_ref"
        copy_test_files "$OC_REPO" "$fix_ref" "${transplant[@]}"
        run_opencode_package
        base_code=$OC_CODE
        base_out=$OC_OUT
        base_cmd=$OC_CMD
        base_text="== $PKG_DIR :: $base_cmd (exit $base_code) ==
$base_out"
        save_log "$ID.base" "# base: $base_ref (retry after install)
# command: cd $PKG_DIR && $base_cmd

$base_text"
    fi

    reset_repo "$OC_REPO" "$fix_ref"
    run_opencode_package
    local fix_code=$OC_CODE fix_out=$OC_OUT fix_cmd=$OC_CMD
    local fix_text
    fix_text="== $PKG_DIR :: $fix_cmd (exit $fix_code) ==
$fix_out"
    save_log "$ID.fix" "# fix: $fix_ref
# command: cd $PKG_DIR && $fix_cmd

$fix_text"

    if printf '%s' "$fix_text" | grep -Eq "$MISSING_MODULE_PATTERN"; then
        say '  missing modules on fix; installing at the fix tree and retrying'
        ensure_opencode_install "$fix_ref"
        reset_repo "$OC_REPO" "$fix_ref"
        run_opencode_package
        fix_code=$OC_CODE
        fix_out=$OC_OUT
        fix_cmd=$OC_CMD
        fix_text="== $PKG_DIR :: $fix_cmd (exit $fix_code) ==
$fix_out"
        save_log "$ID.fix" "# fix: $fix_ref (retry after install)
# command: cd $PKG_DIR && $fix_cmd

$fix_text"
    fi

    local setup=0 marker=0 verdict note
    if printf '%s' "$base_text" | grep -Eq "$MISSING_MODULE_PATTERN"; then
        setup=1
    fi
    if printf '%s' "$fix_text" | grep -Eq "$MISSING_MODULE_PATTERN"; then
        setup=1
    fi
    printf '%s' "$base_text" | grep -Eq "$PATTERN" && marker=1

    if [ "$setup" -eq 1 ]; then
        verdict=SETUP-ERROR
    elif [ "$base_code" -eq 0 ] || [ "$fix_code" -ne 0 ]; then
        verdict=FAIL
    elif [ "$marker" -eq 0 ]; then
        verdict=DIRECTION-ONLY
    else
        verdict=REPRODUCED
    fi

    note="base exit $base_code, fix exit $fix_code"
    if [ "$marker" -eq 0 ] && [ "$setup" -eq 0 ]; then
        note="$note; expected base marker '$PATTERN' not found"
    fi

    printf '%s|OpenCode|%s|%s|%s|%s|%s|%s\n' \
        "$ID" "$base_code" "$fix_code" \
        "${base_ref:0:12}" "${fix_ref:0:12}" "$verdict" "$(sanitize "$note")"
}

# ---------------------------------------------------------------------------
# Plan
# ---------------------------------------------------------------------------

print_plan() {
    printf 'Root: %s\n' "$ROOT"
    local id files_text
    if { [ "$HARNESS" = All ] || [ "$HARNESS" = Aider ]; } && [ ${#AIDER_SELECTED[@]} -gt 0 ]; then
        printf '\nAider cases:\n'
        for id in "${AIDER_SELECTED[@]}"; do
            load_aider_case "$id"
            files_text=$(join_by_comma "${FILES[@]}")
            printf '  %s  base=%s  fix=%s  tests=%s\n' \
                "$ID" "$BASE" "$FIX" "$files_text"
        done
    fi
    if { [ "$HARNESS" = All ] || [ "$HARNESS" = OpenCode ]; } && [ ${#OC_SELECTED[@]} -gt 0 ]; then
        printf '\nOpenCode cases:\n'
        for id in "${OC_SELECTED[@]}"; do
            load_opencode_case "$id"
            local extra=''
            if [ -n "$FILTER" ]; then
                extra="  filter=$FILTER"
            fi
            printf '  %s  base=%s  fix=%s  pkg=%s%s\n' \
                "$ID" "$BASE" "$FIX" "$PKG_DIR" "$extra"
        done
    fi
}

# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

AIDER_SELECTED=()
OC_SELECTED=()

if [ ${#CASE_IDS[@]} -gt 0 ]; then
    for id in "${AIDER_IDS[@]}"; do
        for local_id in "${CASE_IDS[@]}"; do
            [ "$local_id" = "$id" ] && AIDER_SELECTED+=("$id")
        done
    done
    for id in "${OPENCODE_IDS[@]}"; do
        for local_id in "${CASE_IDS[@]}"; do
            [ "$local_id" = "$id" ] && OC_SELECTED+=("$id")
        done
    done
    if [ ${#AIDER_SELECTED[@]} -eq 0 ] && [ ${#OC_SELECTED[@]} -eq 0 ]; then
        printf 'No matching case id in: %s\n' "${CASE_IDS[*]}" >&2
        exit 2
    fi
else
    AIDER_SELECTED=("${AIDER_IDS[@]}")
    OC_SELECTED=("${OPENCODE_IDS[@]}")
fi

if [ "$PLAN" -eq 1 ]; then
    print_plan
    exit 0
fi

mkdir -p "$ROOT" || { echo "Cannot create $ROOT" >&2; exit 1; }
ROOT=$( cd "$ROOT" && pwd )
AIDER_REPO="$ROOT/aider"
OC_REPO="$ROOT/opencode"
LOG_DIR="$ROOT/logs"
STUB_DIR="$ROOT/stubs"
REPORT_MD="$ROOT/replay-results.md"
REPORT_JSON="$ROOT/replay-results.json"
ERR_FILE="$ROOT/.replay-error"

mkdir -p "$LOG_DIR"
: > "$ERR_FILE"

SCOPE=''
if [ ${#CASE_IDS[@]} -eq 1 ]; then
    SCOPE=$(printf '%s' "${CASE_IDS[0]}" | tr '[:upper:]' '[:lower:]')
elif [ ${#CASE_IDS[@]} -gt 1 ]; then
    SCOPE="cases-${#CASE_IDS[@]}"
elif [ "$HARNESS" != All ]; then
    SCOPE=$(printf '%s' "$HARNESS" | tr '[:upper:]' '[:lower:]')
fi
if [ -n "$SCOPE" ]; then
    REPORT_MD="$ROOT/replay-results-$SCOPE.md"
    REPORT_JSON="$ROOT/replay-results-$SCOPE.json"
fi

RESULTS=()
STARTED=$(date -u '+%Y-%m-%dT%H:%M:%SZ')

note_error() {
    local id=$1 harness=$2 msg
    msg=$(cat "$ERR_FILE" 2>/dev/null)
    [ -n "$msg" ] || msg='case failed before producing a result'
    RESULTS+=("$id|$harness|?|?|?|?|ERROR|$(sanitize "$msg")")
    warn "$id failed: $msg"
}

announce_last() {
    local last=${RESULTS[${#RESULTS[@]}-1]}
    local verdict note
    IFS='|' read -r _ _ _ _ _ _ verdict note <<< "$last"
    printf '  -> %s (%s)\n' "$verdict" "$note" >&2
}

if [ "$HARNESS" = All ] || [ "$HARNESS" = Aider ]; then
    if [ ${#AIDER_SELECTED[@]} -gt 0 ]; then
        initialize_aider
        for id in "${AIDER_SELECTED[@]}"; do
            : > "$ERR_FILE"
            if line=$(run_aider_case "$id"); then
                RESULTS+=("$line")
            else
                note_error "$id" Aider
            fi
            announce_last
        done
    fi
fi

if [ "$HARNESS" = All ] || [ "$HARNESS" = OpenCode ]; then
    if [ ${#OC_SELECTED[@]} -gt 0 ]; then
        initialize_opencode
        for id in "${OC_SELECTED[@]}"; do
            : > "$ERR_FILE"
            if line=$(run_opencode_case "$id"); then
                RESULTS+=("$line")
            else
                note_error "$id" OpenCode
            fi
            announce_last
        done
    fi
fi

FINISHED=$(date -u '+%Y-%m-%dT%H:%M:%SZ')
run git --version
GIT_VERSION=$RUN_OUT
OS_NAME=$(uname -srm 2>/dev/null || echo unknown)
run bun --version
BUN_VERSION=$RUN_OUT
PYTHON_VERSION=''
if [ -n "$VENV_PY" ] && [ -x "$VENV_PY" ]; then
    run "$VENV_PY" --version
    PYTHON_VERSION=$RUN_OUT
fi

REPRODUCED=0
if [ ${#RESULTS[@]} -gt 0 ]; then
    for line in "${RESULTS[@]}"; do
        case "$line" in
            *'|REPRODUCED|'*) REPRODUCED=$((REPRODUCED + 1)) ;;
        esac
    done
fi

REPORT=()
REPORT+=('# Grade-A replay results')
REPORT+=('')
REPORT+=("- Batch: grade_a_expansion3 (merged to default branch)")
REPORT+=("- Generated: $STARTED")
REPORT+=("- Finished: $FINISHED")
REPORT+=("- Root: $ROOT")
REPORT+=("- OS: $OS_NAME")
REPORT+=("- Git: $GIT_VERSION")
REPORT+=("- Bun: $BUN_VERSION")
REPORT+=("- Python: $PYTHON_VERSION")
REPORT+=("- Reproduced: $REPRODUCED / ${#RESULTS[@]}")
REPORT+=('')
REPORT+=('| Case | Harness | Base tree | Fix tree | Base exit | Fix exit | Verdict | Note |')
REPORT+=('|---|---|---|---|---:|---:|---|---|')

JSON='['
FIRST=1
if [ ${#RESULTS[@]} -gt 0 ]; then
    for line in "${RESULTS[@]}"; do
        IFS='|' read -r r_case r_harness r_base r_fix r_brev r_frev r_verdict r_note <<< "$line"
        REPORT+=("| $r_case | $r_harness | $r_brev | $r_frev | $r_base | $r_fix | $r_verdict | $r_note |")
        [ "$FIRST" -eq 1 ] || JSON="$JSON,"
        FIRST=0
        JSON="$JSON{\"Case\":\"$(json_escape "$r_case")\",\"Harness\":\"$(json_escape "$r_harness")\",\"Base\":\"$(json_escape "$r_base")\",\"Fix\":\"$(json_escape "$r_fix")\",\"BaseRev\":\"$(json_escape "$r_brev")\",\"FixRev\":\"$(json_escape "$r_frev")\",\"Verdict\":\"$(json_escape "$r_verdict")\",\"Note\":\"$(json_escape "$r_note")\"}"
    done
fi
JSON="$JSON]"

REPORT+=('')
REPORT+=('Verdicts: REPRODUCED = base failed and fix passed; DIRECTION-ONLY = direction held but the expected base marker was absent; FAIL / SETUP-ERROR / ERROR = investigate.')

printf '%s\n' "${REPORT[@]}" > "$REPORT_MD"
printf '%s\n' "$JSON" > "$REPORT_JSON"

printf '\nReport: %s\n' "$REPORT_MD" >&2
printf 'Logs:   %s\n' "$LOG_DIR" >&2
printf 'Result: %s / %s reproduced\n' "$REPRODUCED" "${#RESULTS[@]}" >&2

if [ "$REPRODUCED" -eq "${#RESULTS[@]}" ]; then
    exit 0
fi
exit 1
