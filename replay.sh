#!/usr/bin/env bash
#
# replay.sh - POSIX driver for the 20 strict Grade-A Aider and OpenCode replays.
#
# Mirrors replay.ps1 for macOS, Linux, WSL and Git Bash. For each case the
# script checks out the recorded pre-fix tree, transplants the fix branch's
# regression test, runs it (expect FAIL), checks out the fix commit, and runs
# the same test again (expect PASS). Logs go to <Root>/logs and the summary to
# <Root>/replay-results.md and .json.
#
# Clones and virtual environments are kept outside the thesis repository.
# The default root is $HOME/replay.
#
# Usage:
#   ./replay.sh --plan                  print the case/era plan, do nothing else
#   ./replay.sh                         all 20 cases into $HOME/replay
#   ./replay.sh --harness Aider         the 10 Aider cases
#   ./replay.sh --harness OpenCode      the 10 OpenCode cases
#   ./replay.sh --case OPENCODE-63282   one case (repeatable, comma lists ok)
#   ./replay.sh --root /tmp/replay      different work directory
#
# Flags: --reinstall, --skip-fetch, --skip-install.
#
# Requires Git and, for OpenCode, Bun 1.4.5 or newer. Aider needs Python
# 3.10-3.14. Network is used only for clone, fetch, pip and bun install; the
# tests themselves make no model or network calls.
#
# Needs bash 3.2+ (the macOS default), so no associative arrays or mapfile.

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
SKIP_FETCH=0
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
        --skip-fetch) SKIP_FETCH=1; shift ;;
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
# Each loader sets: BASE, FIX, FIX_COMMIT, FROM, FILES[], ARGS[], PATTERN
# (Aider) or BASE, FIX, FIX_COMMIT, INSTALL, PKG_DIRS[], PKG_TESTS[], FILTER,
# NOTE (OpenCode).

AIDER_IDS=(
    AIDER-882
    AIDER-5085
    AIDER-5410
    AIDER-5689
    AIDER-5845
    AIDER-5874
    AIDER-5878
    AIDER-5987
    AIDER-6017
    AIDER-6048
)

load_aider_case() {
    ID=$1
    FROM=''
    FILES=()
    ARGS=()
    PATTERN=''
    case "$ID" in
        AIDER-882)
            BASE=e7f29c2d
            FIX=5dc9490bb3
            FIX_COMMIT=5dc9490bb3
            FILES=()
            ARGS=('tests/basic/test_commands.py::TestCommands::test_cmd_undo_with_newly_committed_file')
            PATTERN='pathspec'
            ;;
        AIDER-5874)
            BASE=5dc9490bb35f9729ef2c95d00a19ccd30c26339c
            FIX=pr5881
            FIX_COMMIT=02b8799e9797
            FROM=pr5881
            FILES=('tests/basic/test_commands.py')
            ARGS=('tests/basic/test_commands.py::TestCommands::test_cmd_undo_returns_model_reply')
            PATTERN='None|undo_command_reply'
            ;;
        AIDER-5878)
            BASE=5dc9490bb35f9729ef2c95d00a19ccd30c26339c
            FIX=pr5892
            FIX_COMMIT=5307a3a0d7b4
            FROM=pr5892
            FILES=('tests/basic/test_commands.py')
            ARGS=('tests/basic/test_commands.py' '-k' 'test_cmd_code_without_prompt_preserves_history or test_cmd_code_with_prompt_uses_model_edit_format')
            PATTERN='failed'
            ;;
        AIDER-5689)
            BASE=5dc9490bb35f9729ef2c95d00a19ccd30c26339c
            FIX=pr5689
            FIX_COMMIT=98ea8baed0ac
            FROM=pr5689
            FILES=('tests/basic/test_coder.py')
            ARGS=('tests/basic/test_coder.py::TestCoder::test_summarization_failure_preserves_history')
            PATTERN='done_messages|AssertionError'
            ;;
        AIDER-6048)
            BASE=5dc9490bb35f9729ef2c95d00a19ccd30c26339c
            FIX=pr6048
            FIX_COMMIT=df90ed9db60b
            FROM=pr6048
            FILES=('tests/basic/test_utils.py')
            ARGS=('tests/basic/test_utils.py::test_restore_chat_history_preserves_assistant_hash_lines')
            PATTERN='# Summary|Keep this comment'
            ;;
        AIDER-5410)
            BASE=5dc9490bb35f9729ef2c95d00a19ccd30c26339c
            FIX=pr5410
            FIX_COMMIT=f95bffe7a4aa
            FROM=pr5410
            FILES=('tests/basic/test_utils.py')
            ARGS=('tests/basic/test_utils.py::test_split_chat_history_keeps_trailing_tool')
            PATTERN='trailing tool output|AssertionError'
            ;;
        AIDER-6017)
            BASE=5dc9490bb35f9729ef2c95d00a19ccd30c26339c
            FIX=pr6017
            FIX_COMMIT=9c554ac72bce
            FROM=pr6017
            FILES=('tests/basic/test_repo_detached_diff.py')
            ARGS=('tests/basic/test_repo_detached_diff.py')
            PATTERN='failed'
            ;;
        AIDER-5845)
            BASE=5dc9490bb35f9729ef2c95d00a19ccd30c26339c
            FIX=pr5845
            FIX_COMMIT=da9821cb7847
            FROM=pr5845
            FILES=('tests/basic/test_repo_dirty_paths.py')
            ARGS=('tests/basic/test_repo_dirty_paths.py::test_dirty_files_preserve_unicode_paths')
            PATTERN='caf|AssertionError'
            ;;
        AIDER-5085)
            BASE=3ec8ec5a7d69
            FIX=pr5085
            FIX_COMMIT=a38747a7e778
            FROM=pr5085
            FILES=('tests/basic/test_sanity_check_repo.py')
            ARGS=('tests/basic/test_sanity_check_repo.py::test_sanity_check_repo_with_corrupt_git_index')
            PATTERN='struct.error'
            ;;
        AIDER-5987)
            BASE=5dc9490bb35f9729ef2c95d00a19ccd30c26339c
            FIX=pr5987
            FIX_COMMIT=4d5f67f20ac4
            FROM=pr5987
            FILES=('tests/basic/test_repo.py')
            ARGS=('tests/basic/test_repo.py::TestRepo::test_commit_without_git_user_name')
            PATTERN='GitCommandError|user.name'
            ;;
        *) printf 'Unknown Aider case id: %s\n' "$ID" >&2; return 1 ;;
    esac
}

OPENCODE_IDS=(
    OPENCODE-37751
    OPENCODE-39736
    OPENCODE-44357
    OPENCODE-54150
    OPENCODE-56667
    OPENCODE-61189
    OPENCODE-61550
    OPENCODE-62027
    OPENCODE-62138
    OPENCODE-63282
)

load_opencode_case() {
    ID=$1
    FILTER=''
    NOTE=''
    PKG_DIRS=()
    PKG_TESTS=()
    case "$ID" in
        OPENCODE-39736)
            BASE=caf8d6a554
            FIX=pr62727
            FIX_COMMIT=d96c28465b
            INSTALL=eeeeaa0db3
            PKG_DIRS=('packages/core')
            PKG_TESTS=('test/session-revert.test.ts test/session-prompt.test.ts')
            NOTE='core-side fix PR 62727; four Session.MessageNotFoundError failures on base'
            ;;
        OPENCODE-54150)
            BASE=5cfe3b4271
            FIX=pr54163
            FIX_COMMIT=29bdd1f558c7
            INSTALL=8c173a8f38
            PKG_DIRS=('packages/tui')
            PKG_TESTS=('test/session-undo.test.tsx')
            NOTE='teardown warning on the fix run is expected'
            ;;
        OPENCODE-56667)
            BASE=63c1a27af5
            FIX=pr56691
            FIX_COMMIT=829405fac24e
            INSTALL=63c1a27af5
            PKG_DIRS=('packages/core')
            PKG_TESTS=('test/session-revert.test.ts test/session-shell.test.ts')
            NOTE='Windows echo token changed to accepted-after-undo on both trees'
            ;;
        OPENCODE-61550)
            BASE=fe04656465
            FIX=pr61551
            FIX_COMMIT=192ba5d83cd9
            INSTALL=fe04656465
            PKG_DIRS=('packages/core')
            PKG_TESTS=('test/session-projector.test.ts test/session-runner.test.ts')
            ;;
        OPENCODE-62027)
            BASE=3698a9b43f
            FIX=pr62028
            FIX_COMMIT=b42e774ad970
            INSTALL=f6e0c2d083
            PKG_DIRS=('packages/core')
            PKG_TESTS=('test/session-projector.test.ts test/session-runner.test.ts')
            NOTE='fix parent used instead of recorded PR creation base'
            ;;
        OPENCODE-62138)
            BASE=8bad789e11
            FIX=pr62504
            FIX_COMMIT=a9693b0b1d5b
            INSTALL=f6e0c2d083
            PKG_DIRS=('packages/core')
            PKG_TESTS=('test/plugin/goal.test.ts')
            ;;
        OPENCODE-63282)
            BASE=e0bf30832b
            FIX=pr66405
            FIX_COMMIT=ea97dd3f609b
            INSTALL=eeeeaa0db3
            PKG_DIRS=('packages/core')
            PKG_TESTS=('test/session-projector.test.ts')
            FILTER=revert
            ;;
        OPENCODE-61189)
            BASE=70c69f06f9
            FIX=pr57581
            FIX_COMMIT=c33a824a5dd5
            INSTALL=fe04656465
            PKG_DIRS=('packages/client' 'packages/app' 'packages/tui')
            PKG_TESTS=(
                'test/solid-data.test.ts'
                'src/session/session-domain.test.ts src/session/timeline/controller-projection.test.ts'
                'test/cli/tui/session-rows.test.ts'
            )
            NOTE='base app/TUI load errors are expected (messagesBefore export absent); client failures are the evidence'
            ;;
        OPENCODE-37751)
            BASE=8c173a8f38
            FIX=pr55394
            FIX_COMMIT=e29dc6a0ff75
            INSTALL=8c173a8f38
            PKG_DIRS=('packages/core')
            PKG_TESTS=('test/session-owned.test.ts test/session-runner.test.ts')
            ;;
        OPENCODE-44357)
            BASE=8c173a8f38
            FIX=pr55403
            FIX_COMMIT=da4198cd2efb
            INSTALL=8c173a8f38
            PKG_DIRS=('packages/client')
            PKG_TESTS=('test/solid-data.test.ts')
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

is_windows() {
    case "$(uname -s 2>/dev/null)" in
        MINGW*|MSYS*|CYGWIN*) return 0 ;;
        *) return 1 ;;
    esac
}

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
    git_in "$1" rev-parse --verify "$2^{commit}"
    [ "$RUN_CODE" -eq 0 ] || die "cannot resolve '$2' in $1. Fetch the refs or fix the case table."
    REV=$(printf '%s\n' "$RUN_OUT" | tail -n 1)
}

resolve_fix_ref() {
    local repo=$1 branch=$2 commit=$3
    if [ -n "$commit" ]; then
        git_in "$repo" rev-parse --verify "$commit^{commit}"
        if [ "$RUN_CODE" -eq 0 ]; then
            REV=$(printf '%s\n' "$RUN_OUT" | tail -n 1)
            return 0
        fi
        warn "recorded fix commit $commit not found; falling back to $branch"
    fi
    resolve_rev "$repo" "$branch"
}

save_log() {
    local name=$1 text=$2
    printf '%s' "$text" > "$LOG_DIR/$name.txt"
}

replace_literal() {
    local file=$1 old=$2 new=$3 tmp
    tmp=$(mktemp "${TMPDIR:-/tmp}/replay.XXXXXX") || die 'mktemp failed'
    awk -v old="$old" -v new="$new" '
        {
            line = $0
            out = ""
            while ((i = index(line, old)) > 0) {
                out = out substr(line, 1, i - 1) new
                line = substr(line, i + length(old))
            }
            print out line
        }' "$file" > "$tmp" || { rm -f "$tmp"; die "rewrite failed: $file"; }
    cat "$tmp" > "$file"
    rm -f "$tmp"
}

apply_platform_adaptation() {
    # Windows `echo accepted after undo` splits the words onto separate lines,
    # so the 56667 literal assertion cannot pass there. POSIX shells keep them
    # on one line, so the token change is only applied when the host is Windows
    # (Git Bash / MSYS / Cygwin). Native WSL reports Linux and needs no change.
    local repo=$1 case_id=$2
    shift 2
    [ "$case_id" = 'OPENCODE-56667' ] || return 0
    is_windows || return 0
    local file path
    for file in "$@"; do
        path="$repo/$file"
        if [ -f "$path" ] && grep -q 'accepted after undo' "$path"; then
            replace_literal "$path" 'accepted after undo' 'accepted-after-undo'
        fi
    done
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
    # Windows Python launcher, common under Git Bash when only `py` is on PATH.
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
    # exit 0 when $1 < $2; numeric dotted compare, no sort -V dependency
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
    if [ ! -d "$AIDER_REPO" ]; then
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

    # Install at a tree whose pyproject supports the running Python; never at
    # whatever commit the clone happens to be on (AIDER-882's base predates it).
    reset_repo "$AIDER_REPO" "$AIDER_INSTALL_TREE"
    ensure_aider_stub

    run --dir "$AIDER_REPO" "$VENV_PY" -c 'import aider'
    if [ "$RUN_CODE" -ne 0 ] || [ "$REINSTALL" -eq 1 ]; then
        say 'Installing Aider and pytest (editable)...'
        run "$VENV_PY" -m pip install -U pip
        [ "$RUN_CODE" -eq 0 ] || warn 'pip upgrade failed; continuing with the existing pip.'
        run --dir "$AIDER_REPO" "$VENV_PY" -m pip install -e . pytest
        if [ "$RUN_CODE" -ne 0 ]; then
            die "pip install -e . failed (exit $RUN_CODE). If it mentions 'requires a different Python', delete $venv and re-run with Python 3.12 or 3.13.
$RUN_OUT"
        fi
    fi

    local n ref
    for n in 5881 5892 5689 6048 5410 6017 5845 5085 5987; do
        ref="refs/heads/pr$n"
        if [ "$SKIP_FETCH" -eq 1 ]; then
            git_in "$AIDER_REPO" show-ref --verify --quiet "$ref"
            [ "$RUN_CODE" -eq 0 ] && continue
        fi
        git_in "$AIDER_REPO" fetch --force origin "pull/$n/head:pr$n"
        [ "$RUN_CODE" -eq 0 ] || warn "Could not fetch Aider PR #$n; using existing ref if present."
    done
}

initialize_opencode() {
    if [ ! -d "$OC_REPO" ]; then
        say 'Cloning OpenCode...'
        run git clone --filter=blob:none https://github.com/anomalyco/opencode.git "$OC_REPO"
        require_ok 'git clone opencode'
    fi

    run bun --version
    [ "$RUN_CODE" -eq 0 ] || die 'Bun is not installed or not on PATH. Install Bun 1.4.5 or newer.'
    local version
    version=$(printf '%s' "$RUN_OUT" | tr -d '[:space:]' | sed 's/^v//')
    if version_lt "$version" 1.4.5; then
        die "Bun $version is too old. Run 'bun upgrade'; 1.4.5 or newer is required (1.3.14 cannot load psychoscript)."
    fi

    local n ref
    for n in 62727 54163 56691 61551 62028 62504 66405 57581 55394 55403; do
        ref="refs/heads/pr$n"
        if [ "$SKIP_FETCH" -eq 1 ]; then
            git_in "$OC_REPO" show-ref --verify --quiet "$ref"
            [ "$RUN_CODE" -eq 0 ] && continue
        fi
        git_in "$OC_REPO" fetch --force origin "pull/$n/head:pr$n"
        [ "$RUN_CODE" -eq 0 ] || warn "Could not fetch OpenCode PR #$n; using existing ref if present."
    done
}

remove_photon_patch() {
    # Drops the patchedDependencies entry Bun 1.4.5 cannot apply on some old
    # lockfiles. Pure awk, so no Python or Perl dependency for this step.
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
    # Cases run in a command substitution, so the active install is also kept
    # on disk; otherwise each case would reinstall its era.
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

    say "  installing dependencies at $tree (this can take several minutes)..."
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
    resolve_fix_ref "$AIDER_REPO" "$FIX" "$FIX_COMMIT"
    local fix_ref=$REV

    reset_repo "$AIDER_REPO" "$base_ref"
    if [ ${#FILES[@]} -gt 0 ]; then
        remove_stray_test_files "$AIDER_REPO" "$base_ref" "${FILES[@]}"
    fi
    if [ -n "$FROM" ] && [ ${#FILES[@]} -gt 0 ]; then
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

RES_DIR=()
RES_CMD=()
RES_CODE=()
RES_OUT=()

run_opencode_packages() {
    RES_DIR=()
    RES_CMD=()
    RES_CODE=()
    RES_OUT=()
    local i dir args tests
    for i in "${!PKG_DIRS[@]}"; do
        dir="$OC_REPO/${PKG_DIRS[$i]}"
        args=(test)
        tests=()
        read -r -a tests <<< "${PKG_TESTS[$i]}"
        args+=("${tests[@]}")
        if [ -n "$FILTER" ]; then
            args+=(-t "$FILTER")
        fi
        run --dir "$dir" bun "${args[@]}"
        RES_DIR+=("${PKG_DIRS[$i]}")
        RES_CMD+=("bun ${args[*]}")
        RES_CODE+=("$RUN_CODE")
        RES_OUT+=("$RUN_OUT")
    done
}

format_package_results() {
    local i
    for i in "${!RES_DIR[@]}"; do
        printf '== %s :: %s (exit %s) ==\n%s\n\n' \
            "${RES_DIR[$i]}" "${RES_CMD[$i]}" "${RES_CODE[$i]}" "${RES_OUT[$i]}"
    done
}

transplant_paths() {
    # Prints repo-relative test paths for the loaded case, one per line.
    local i tests t
    for i in "${!PKG_DIRS[@]}"; do
        tests=()
        read -r -a tests <<< "${PKG_TESTS[$i]}"
        for t in "${tests[@]}"; do
            printf '%s/%s\n' "${PKG_DIRS[$i]}" "$t"
        done
    done
}

codes_joined() {
    local first=1 code
    for code in "$@"; do
        if [ "$first" -eq 1 ]; then
            printf '%s' "$code"
            first=0
        else
            printf ',%s' "$code"
        fi
    done
}

all_failed() {
    local code
    for code in "$@"; do
        [ "$code" -ne 0 ] || return 1
    done
    return 0
}

all_passed() {
    local code
    for code in "$@"; do
        [ "$code" -eq 0 ] || return 1
    done
    return 0
}

run_opencode_case() {
    local id=$1
    load_opencode_case "$id" || die "unknown case $id"

    say "[$ID] OpenCode"
    resolve_rev "$OC_REPO" "$BASE"
    local base_ref=$REV
    resolve_fix_ref "$OC_REPO" "$FIX" "$FIX_COMMIT"
    local fix_ref=$REV

    local transplant
    transplant=()
    local line
    while IFS= read -r line; do
        [ -n "$line" ] && transplant+=("$line")
    done <<< "$(transplant_paths)"

    ensure_opencode_install "$INSTALL"
    reset_repo "$OC_REPO" "$base_ref"
    remove_stray_test_files "$OC_REPO" "$base_ref" "${transplant[@]}"
    copy_test_files "$OC_REPO" "$fix_ref" "${transplant[@]}"
    apply_platform_adaptation "$OC_REPO" "$ID" "${transplant[@]}"

    run_opencode_packages
    local base_codes
    base_codes=("${RES_CODE[@]}")
    local base_text
    base_text=$(format_package_results)
    save_log "$ID.base" "# base: $base_ref

$base_text"

    if printf '%s' "$base_text" | grep -Eq "$MISSING_MODULE_PATTERN"; then
        say '  missing modules on base; installing at the base tree and retrying'
        ensure_opencode_install "$base_ref"
        reset_repo "$OC_REPO" "$base_ref"
        copy_test_files "$OC_REPO" "$fix_ref" "${transplant[@]}"
        apply_platform_adaptation "$OC_REPO" "$ID" "${transplant[@]}"
        run_opencode_packages
        base_codes=("${RES_CODE[@]}")
        base_text=$(format_package_results)
        save_log "$ID.base" "# base: $base_ref (retry after install)

$base_text"
    fi

    reset_repo "$OC_REPO" "$fix_ref"
    apply_platform_adaptation "$OC_REPO" "$ID" "${transplant[@]}"
    run_opencode_packages
    local fix_codes
    fix_codes=("${RES_CODE[@]}")
    local fix_text
    fix_text=$(format_package_results)
    save_log "$ID.fix" "# fix: $fix_ref

$fix_text"

    if printf '%s' "$fix_text" | grep -Eq "$MISSING_MODULE_PATTERN"; then
        say '  missing modules on fix; installing at the fix tree and retrying'
        ensure_opencode_install "$fix_ref"
        reset_repo "$OC_REPO" "$fix_ref"
        apply_platform_adaptation "$OC_REPO" "$ID" "${transplant[@]}"
        run_opencode_packages
        fix_codes=("${RES_CODE[@]}")
        fix_text=$(format_package_results)
        save_log "$ID.fix" "# fix: $fix_ref (retry after install)

$fix_text"
    fi

    local setup=0 verdict note
    printf '%s' "$base_text" | grep -Eq "$MISSING_MODULE_PATTERN" && setup=1

    if [ "$setup" -eq 1 ]; then
        verdict=SETUP-ERROR
    elif ! all_failed "${base_codes[@]}" || ! all_passed "${fix_codes[@]}"; then
        verdict=FAIL
    else
        verdict=REPRODUCED
    fi

    note="$(codes_joined "${base_codes[@]}") -> $(codes_joined "${fix_codes[@]}")"
    if [ -n "$NOTE" ]; then
        note="$note; $NOTE"
    fi

    printf '%s|OpenCode|%s|%s|%s|%s|%s|%s\n' \
        "$ID" "$(codes_joined "${base_codes[@]}")" "$(codes_joined "${fix_codes[@]}")" \
        "${base_ref:0:12}" "${fix_ref:0:12}" "$verdict" "$(sanitize "$note")"
}

# ---------------------------------------------------------------------------
# Plan
# ---------------------------------------------------------------------------

print_plan() {
    printf 'Root: %s\n' "$ROOT"
    local id sorted files_text
    if { [ "$HARNESS" = All ] || [ "$HARNESS" = Aider ]; } && [ ${#AIDER_SELECTED[@]} -gt 0 ]; then
        printf '\nAider cases:\n'
        sorted=$(printf '%s\n' "${AIDER_SELECTED[@]}" | sort)
        while IFS= read -r id; do
            [ -n "$id" ] || continue
            load_aider_case "$id"
            files_text=''
            if [ ${#FILES[@]} -gt 0 ]; then
                files_text=$(join_by_comma "${FILES[@]}")
            fi
            printf '  %s  base=%s  fix=%s (%s)  tests=%s\n' \
                "$ID" "$BASE" "$FIX" "$FIX_COMMIT" "$files_text"
        done <<< "$sorted"
    fi
    if { [ "$HARNESS" = All ] || [ "$HARNESS" = OpenCode ]; } && [ ${#OC_SELECTED[@]} -gt 0 ]; then
        printf '\nOpenCode cases (grouped by install era):\n'
        {
            for id in "${OC_SELECTED[@]}"; do
                load_opencode_case "$id"
                printf '%s|%s|%s|%s|%s|%s\n' \
                    "$INSTALL" "$ID" "$BASE" "$FIX" "$FIX_COMMIT" "$FILTER"
            done
        } | sort | awk -F'|' '
            {
                if ($1 != prev) { printf "  install %s:\n", $1; prev = $1 }
                extra = ($6 != "" ? "  filter=-t " $6 : "")
                printf "    %s  base=%s  fix=%s (%s)%s\n", $2, $3, $4, $5, extra
            }'
    fi
}

# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

AIDER_SELECTED=()
OC_SELECTED=()

if [ ${#CASE_IDS[@]} -gt 0 ]; then
    local_id=''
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

# Deterministic order: Aider by id; OpenCode by install era then id, so each
# dependency era is installed once instead of thrashing between cases.
AIDER_ORDER=()
if [ ${#AIDER_SELECTED[@]} -gt 0 ]; then
    while IFS= read -r id; do
        [ -n "$id" ] && AIDER_ORDER+=("$id")
    done <<< "$(printf '%s\n' "${AIDER_SELECTED[@]}" | sort)"
fi

OC_ORDER=()
if [ ${#OC_SELECTED[@]} -gt 0 ]; then
    while IFS= read -r pair; do
        [ -n "$pair" ] && OC_ORDER+=("${pair#*|}")
    done <<< "$(
        for id in "${OC_SELECTED[@]}"; do
            load_opencode_case "$id"
            printf '%s|%s\n' "$INSTALL" "$id"
        done | sort
    )"
fi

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
    if [ ${#AIDER_ORDER[@]} -gt 0 ]; then
        initialize_aider
        for id in "${AIDER_ORDER[@]}"; do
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
    if [ ${#OC_ORDER[@]} -gt 0 ]; then
        initialize_opencode
        for id in "${OC_ORDER[@]}"; do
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
