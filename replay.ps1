<#
.SYNOPSIS
    Re-runs the 20 strict Grade-A Aider and OpenCode replays.

.DESCRIPTION
    For each case the script checks out the recorded pre-fix tree, transplants
    the fix branch's regression test, runs it (expect FAIL), checks out the fix
    commit, and runs the same test again (expect PASS). Outputs are saved under
    <Root>\logs and a summary is written to <Root>\replay-results.md/.json.

    Clones and virtual environments are kept outside the thesis repository.
    The default root is C:\replay.

.PARAMETER Root
    Working directory for clones, venvs, logs and reports. Default: C:\replay

.PARAMETER Harness
    All (default), Aider, or OpenCode.

.PARAMETER CaseId
    One or more case ids, for example AIDER-882 or OPENCODE-63282.
    -Case is accepted as an alias.

.PARAMETER Plan
    Print the case plan and exit without cloning, installing or testing.

.PARAMETER Reinstall
    Recreate the Aider venv/package install and force OpenCode installs.

.PARAMETER SkipFetch
    Do not fetch PR branches; use the refs already present in the clones.

.PARAMETER SkipInstall
    Do not run bun install; assume the current node_modules works.

.EXAMPLE
    .\replay.ps1 -Plan

.EXAMPLE
    .\replay.ps1

.EXAMPLE
    .\replay.ps1 -Harness Aider -Case AIDER-882,AIDER-5874

.NOTES
    Requires Git and, for OpenCode, Bun 1.4.5 or newer. Aider needs Python
    3.10-3.14. Network is used only for clone, fetch, pip and bun install;
    the tests themselves make no model or network calls.
#>

[CmdletBinding()]
param(
    [string]$Root = 'C:\replay',
    [ValidateSet('All', 'Aider', 'OpenCode')]
    [string]$Harness = 'All',
    [Alias('Case')]
    [string[]]$CaseId = @(),
    [switch]$Plan,
    [switch]$Reinstall,
    [switch]$SkipFetch,
    [switch]$SkipInstall
)

$ErrorActionPreference = 'Stop'

# Husky's prepare script tries to copy a shell script that Bun 1.4.5 does not
# unpack on Windows; HUSKY=0 skips it. Git hooks are irrelevant to the tests.
$env:HUSKY = '0'

# ---------------------------------------------------------------------------
# Case definitions
# ---------------------------------------------------------------------------

$aiderCases = @(
    [pscustomobject]@{
        Id = 'AIDER-882'
        Base = 'e7f29c2d'
        Fix = '5dc9490bb3'
        FixCommit = '5dc9490bb3'
        From = $null
        Files = @()
        Args = @('tests/basic/test_commands.py::TestCommands::test_cmd_undo_with_newly_committed_file')
        BasePattern = 'pathspec'
    },
    [pscustomobject]@{
        Id = 'AIDER-5874'
        Base = '5dc9490bb35f9729ef2c95d00a19ccd30c26339c'
        Fix = 'pr5881'
        FixCommit = '02b8799e9797'
        From = 'pr5881'
        Files = @('tests/basic/test_commands.py')
        Args = @('tests/basic/test_commands.py::TestCommands::test_cmd_undo_returns_model_reply')
        BasePattern = 'None|undo_command_reply'
    },
    [pscustomobject]@{
        Id = 'AIDER-5878'
        Base = '5dc9490bb35f9729ef2c95d00a19ccd30c26339c'
        Fix = 'pr5892'
        FixCommit = '5307a3a0d7b4'
        From = 'pr5892'
        Files = @('tests/basic/test_commands.py')
        Args = @('tests/basic/test_commands.py', '-k', 'test_cmd_code_without_prompt_preserves_history or test_cmd_code_with_prompt_uses_model_edit_format')
        BasePattern = 'failed'
    },
    [pscustomobject]@{
        Id = 'AIDER-5689'
        Base = '5dc9490bb35f9729ef2c95d00a19ccd30c26339c'
        Fix = 'pr5689'
        FixCommit = '98ea8baed0ac'
        From = 'pr5689'
        Files = @('tests/basic/test_coder.py')
        Args = @('tests/basic/test_coder.py::TestCoder::test_summarization_failure_preserves_history')
        BasePattern = 'done_messages|AssertionError'
    },
    [pscustomobject]@{
        Id = 'AIDER-6048'
        Base = '5dc9490bb35f9729ef2c95d00a19ccd30c26339c'
        Fix = 'pr6048'
        FixCommit = 'df90ed9db60b'
        From = 'pr6048'
        Files = @('tests/basic/test_utils.py')
        Args = @('tests/basic/test_utils.py::test_restore_chat_history_preserves_assistant_hash_lines')
        BasePattern = '# Summary|Keep this comment'
    },
    [pscustomobject]@{
        Id = 'AIDER-5410'
        Base = '5dc9490bb35f9729ef2c95d00a19ccd30c26339c'
        Fix = 'pr5410'
        FixCommit = 'f95bffe7a4aa'
        From = 'pr5410'
        Files = @('tests/basic/test_utils.py')
        Args = @('tests/basic/test_utils.py::test_split_chat_history_keeps_trailing_tool')
        BasePattern = 'trailing tool output|AssertionError'
    },
    [pscustomobject]@{
        Id = 'AIDER-6017'
        Base = '5dc9490bb35f9729ef2c95d00a19ccd30c26339c'
        Fix = 'pr6017'
        FixCommit = '9c554ac72bce'
        From = 'pr6017'
        Files = @('tests/basic/test_repo_detached_diff.py')
        Args = @('tests/basic/test_repo_detached_diff.py')
        BasePattern = 'failed'
    },
    [pscustomobject]@{
        Id = 'AIDER-5845'
        Base = '5dc9490bb35f9729ef2c95d00a19ccd30c26339c'
        Fix = 'pr5845'
        FixCommit = 'da9821cb7847'
        From = 'pr5845'
        Files = @('tests/basic/test_repo_dirty_paths.py')
        Args = @('tests/basic/test_repo_dirty_paths.py::test_dirty_files_preserve_unicode_paths')
        BasePattern = 'caf|AssertionError'
    },
    [pscustomobject]@{
        Id = 'AIDER-5085'
        Base = '3ec8ec5a7d69'
        Fix = 'pr5085'
        FixCommit = 'a38747a7e778'
        From = 'pr5085'
        Files = @('tests/basic/test_sanity_check_repo.py')
        Args = @('tests/basic/test_sanity_check_repo.py::test_sanity_check_repo_with_corrupt_git_index')
        BasePattern = 'struct.error'
    },
    [pscustomobject]@{
        Id = 'AIDER-5987'
        Base = '5dc9490bb35f9729ef2c95d00a19ccd30c26339c'
        Fix = 'pr5987'
        FixCommit = '4d5f67f20ac4'
        From = 'pr5987'
        Files = @('tests/basic/test_repo.py')
        Args = @('tests/basic/test_repo.py::TestRepo::test_commit_without_git_user_name')
        BasePattern = 'GitCommandError|user.name'
    }
)

# Install maps the replay's dependency eras. If a mapped era cannot resolve the
# tree's modules, the script falls back to bun install at the case's base tree.
$opencodeCases = @(
    [pscustomobject]@{
        Id = 'OPENCODE-39736'
        Base = 'caf8d6a554'
        Fix = 'pr62727'
        FixCommit = 'd96c28465b'
        Install = 'eeeeaa0db3'
        Files = @('packages/core/test/session-revert.test.ts', 'packages/core/test/session-prompt.test.ts')
        Packages = @([pscustomobject]@{ Dir = 'packages/core'; Tests = @('test/session-revert.test.ts', 'test/session-prompt.test.ts') })
        Note = 'core-side fix PR 62727; four Session.MessageNotFoundError failures on base'
    },
    [pscustomobject]@{
        Id = 'OPENCODE-54150'
        Base = '5cfe3b4271'
        Fix = 'pr54163'
        FixCommit = '29bdd1f558c7'
        Install = '8c173a8f38'
        Files = @('packages/tui/test/session-undo.test.tsx')
        Packages = @([pscustomobject]@{ Dir = 'packages/tui'; Tests = @('test/session-undo.test.tsx') })
        Note = 'teardown warning on the fix run is expected'
    },
    [pscustomobject]@{
        Id = 'OPENCODE-56667'
        Base = '63c1a27af5'
        Fix = 'pr56691'
        FixCommit = '829405fac24e'
        Install = '63c1a27af5'
        Files = @('packages/core/test/session-revert.test.ts', 'packages/core/test/session-shell.test.ts')
        Packages = @([pscustomobject]@{ Dir = 'packages/core'; Tests = @('test/session-revert.test.ts', 'test/session-shell.test.ts') })
        Note = 'Windows echo token changed to accepted-after-undo on both trees'
    },
    [pscustomobject]@{
        Id = 'OPENCODE-61550'
        Base = 'fe04656465'
        Fix = 'pr61551'
        FixCommit = '192ba5d83cd9'
        Install = 'fe04656465'
        Files = @('packages/core/test/session-projector.test.ts', 'packages/core/test/session-runner.test.ts')
        Packages = @([pscustomobject]@{ Dir = 'packages/core'; Tests = @('test/session-projector.test.ts', 'test/session-runner.test.ts') })
        Note = ''
    },
    [pscustomobject]@{
        Id = 'OPENCODE-62027'
        Base = '3698a9b43f'
        Fix = 'pr62028'
        FixCommit = 'b42e774ad970'
        Install = 'f6e0c2d083'
        Files = @('packages/core/test/session-projector.test.ts', 'packages/core/test/session-runner.test.ts')
        Packages = @([pscustomobject]@{ Dir = 'packages/core'; Tests = @('test/session-projector.test.ts', 'test/session-runner.test.ts') })
        Note = 'fix parent used instead of recorded PR creation base'
    },
    [pscustomobject]@{
        Id = 'OPENCODE-62138'
        Base = '8bad789e11'
        Fix = 'pr62504'
        FixCommit = 'a9693b0b1d5b'
        Install = 'f6e0c2d083'
        Files = @('packages/core/test/plugin/goal.test.ts')
        Packages = @([pscustomobject]@{ Dir = 'packages/core'; Tests = @('test/plugin/goal.test.ts') })
        Note = ''
    },
    [pscustomobject]@{
        Id = 'OPENCODE-63282'
        Base = 'e0bf30832b'
        Fix = 'pr66405'
        FixCommit = 'ea97dd3f609b'
        Install = 'eeeeaa0db3'
        Files = @('packages/core/test/session-projector.test.ts')
        Packages = @([pscustomobject]@{ Dir = 'packages/core'; Tests = @('test/session-projector.test.ts') })
        Filter = 'revert'
        Note = ''
    },
    [pscustomobject]@{
        Id = 'OPENCODE-61189'
        Base = '70c69f06f9'
        Fix = 'pr57581'
        FixCommit = 'c33a824a5dd5'
        Install = 'fe04656465'
        Files = @(
            'packages/client/test/solid-data.test.ts',
            'packages/app/src/session/session-domain.test.ts',
            'packages/app/src/session/timeline/controller-projection.test.ts',
            'packages/tui/test/cli/tui/session-rows.test.ts'
        )
        Packages = @(
            [pscustomobject]@{ Dir = 'packages/client'; Tests = @('test/solid-data.test.ts') },
            [pscustomobject]@{ Dir = 'packages/app'; Tests = @('src/session/session-domain.test.ts', 'src/session/timeline/controller-projection.test.ts') },
            [pscustomobject]@{ Dir = 'packages/tui'; Tests = @('test/cli/tui/session-rows.test.ts') }
        )
        Note = 'base app/TUI load errors are expected (messagesBefore export absent); client failures are the evidence'
    },
    [pscustomobject]@{
        Id = 'OPENCODE-37751'
        Base = '8c173a8f38'
        Fix = 'pr55394'
        FixCommit = 'e29dc6a0ff75'
        Install = '8c173a8f38'
        Files = @('packages/core/test/session-owned.test.ts', 'packages/core/test/session-runner.test.ts')
        Packages = @([pscustomobject]@{ Dir = 'packages/core'; Tests = @('test/session-owned.test.ts', 'test/session-runner.test.ts') })
        Note = ''
    },
    [pscustomobject]@{
        Id = 'OPENCODE-44357'
        Base = '8c173a8f38'
        Fix = 'pr55403'
        FixCommit = 'da4198cd2efb'
        Install = '8c173a8f38'
        Files = @('packages/client/test/solid-data.test.ts')
        Packages = @([pscustomobject]@{ Dir = 'packages/client'; Tests = @('test/solid-data.test.ts') })
        Note = ''
    }
)

# ---------------------------------------------------------------------------
# Paths and helpers
# ---------------------------------------------------------------------------

$script:Root = [IO.Path]::GetFullPath($Root)
$script:AiderRepo = Join-Path $script:Root 'aider'
$script:OCRepo = Join-Path $script:Root 'opencode'
$script:LogDir = Join-Path $script:Root 'logs'
$script:StubDir = Join-Path $script:Root 'stubs'
$script:ReportMd = Join-Path $script:Root 'replay-results.md'
$script:ReportJson = Join-Path $script:Root 'replay-results.json'
$script:ActiveInstall = $null
$script:VenvPython = $null
$script:AiderInstallTree = '5dc9490bb35f9729ef2c95d00a19ccd30c26339c'

$script:MissingModulePattern = 'Cannot find module|Cannot find package|Could not resolve|Please install|No module named'
$script:SetupErrorPattern = 'Cannot find module|Cannot find package|Could not resolve|Please install|ERROR collecting|No module named|no tests ran|file or directory not found'

function Invoke-Native {
    param(
        [Parameter(Mandatory = $true)][string]$Exe,
        [string[]]$ArgList = @(),
        [string]$WorkDir = $null
    )
    $previous = $null
    if ($WorkDir) {
        $previous = (Get-Location).Path
        Set-Location -LiteralPath $WorkDir
    }
    $oldEap = $ErrorActionPreference
    $ErrorActionPreference = 'Continue'
    try {
        $lines = & $Exe @ArgList 2>&1 | ForEach-Object { $_.ToString() }
        $code = $LASTEXITCODE
        if ($null -eq $code) { $code = 0 }
        [pscustomobject]@{ Code = $code; Output = ($lines -join "`n") }
    }
    finally {
        $ErrorActionPreference = $oldEap
        if ($previous) { Set-Location -LiteralPath $previous }
    }
}

function Invoke-Git {
    param([string]$Repo, [string[]]$ArgList)
    Invoke-Native -Exe 'git' -ArgList (@('-C', $Repo) + $ArgList)
}

function Require-Ok {
    param($Result, [string]$What)
    if ($Result.Code -ne 0) {
        throw "$What failed (exit $($Result.Code)):`n$($Result.Output)"
    }
}

function Reset-Repo {
    param([string]$Repo, [string]$Rev)
    Require-Ok (Invoke-Git $Repo @('reset', '--hard', $Rev)) "git reset --hard $Rev"
}

function Remove-StrayTestFiles {
    param([string]$Repo, [string]$Rev, [string[]]$Files)
    foreach ($file in $Files) {
        $probe = Invoke-Git $Repo @('cat-file', '-e', "${Rev}:$file")
        if ($probe.Code -ne 0) {
            $path = Join-Path $Repo $file
            if (Test-Path -LiteralPath $path) {
                Remove-Item -LiteralPath $path -Force -ErrorAction SilentlyContinue
            }
        }
    }
}

function Copy-TestFiles {
    param([string]$Repo, [string]$FromRev, [string[]]$Files)
    if (-not $Files -or $Files.Count -eq 0) { return }
    Require-Ok (Invoke-Git $Repo (@('checkout', $FromRev, '--') + $Files)) "transplant tests from $FromRev"
}

function Resolve-Rev {
    param([string]$Repo, [string]$Rev)
    $probe = Invoke-Git $Repo @('rev-parse', '--verify', "$Rev^{commit}")
    if ($probe.Code -ne 0) {
        throw "cannot resolve '$Rev' in $Repo. Fetch the refs or fix the case table."
    }
    return $probe.Output.Trim()
}

function Resolve-FixRef {
    param([string]$Repo, [string]$Branch, [string]$Commit)
    if ($Commit) {
        $probe = Invoke-Git $Repo @('rev-parse', '--verify', "$Commit^{commit}")
        if ($probe.Code -eq 0) { return $probe.Output.Trim() }
        Write-Warning "recorded fix commit $Commit not found; falling back to $Branch"
    }
    return Resolve-Rev $Repo $Branch
}

function Save-Log {
    param([string]$Name, [string]$Text)
    $path = Join-Path $script:LogDir "$Name.txt"
    [IO.File]::WriteAllText($path, $Text, (New-Object System.Text.UTF8Encoding($false)))
}

function Write-TextNoBom {
    param([string]$Path, [string]$Text)
    [IO.File]::WriteAllText($Path, $Text, (New-Object System.Text.UTF8Encoding($false)))
}

function Apply-WindowsAdaptation {
    param([string]$Repo, [string[]]$Files, [string]$CaseId)
    if ($CaseId -ne 'OPENCODE-56667') { return }
    foreach ($file in $Files) {
        $path = Join-Path $Repo $file
        if (Test-Path -LiteralPath $path) {
            $text = [IO.File]::ReadAllText($path)
            if ($text -match 'accepted after undo') {
                $text = $text.Replace('accepted after undo', 'accepted-after-undo')
                Write-TextNoBom -Path $path -Text $text
            }
        }
    }
}

function Find-Python {
    $candidates = @()
    if (Get-Command python -ErrorAction SilentlyContinue) {
        $candidates += [pscustomobject]@{ Exe = 'python'; Args = @() }
    }
    if (Get-Command py -ErrorAction SilentlyContinue) {
        foreach ($minor in 14, 13, 12, 11, 10) {
            $candidates += [pscustomobject]@{ Exe = 'py'; Args = @("-$minor") }
        }
    }
    foreach ($candidate in $candidates) {
        $probe = Invoke-Native -Exe $candidate.Exe -ArgList ($candidate.Args + @('-c', 'import sys; print(sys.version_info[0], sys.version_info[1])'))
        if ($probe.Code -eq 0) {
            $parts = $probe.Output.Trim() -split '\s+'
            if ($parts.Count -ge 2) {
                $major = [int]$parts[0]
                $minor = [int]$parts[1]
                if ($major -eq 3 -and $minor -ge 10 -and $minor -le 14) {
                    return $candidate
                }
            }
        }
    }
    throw 'No Python 3.10-3.14 found. Install Python 3.12 or 3.13 and re-run.'
}

function Ensure-AiderStub {
    New-Item -ItemType Directory -Force -Path $script:StubDir | Out-Null
    $stub = Join-Path $script:StubDir 'tree_sitter_languages.py'
    if (-not (Test-Path -LiteralPath $stub)) {
        $body = @'
def get_parser(*args, **kwargs):
    return None


def get_language(*args, **kwargs):
    return None
'@
        Write-TextNoBom -Path $stub -Text $body
    }
    $env:PYTHONPATH = $script:StubDir + [IO.Path]::PathSeparator + $env:PYTHONPATH
}

function Initialize-Aider {
    if (-not (Test-Path -LiteralPath $script:AiderRepo)) {
        Write-Host 'Cloning Aider...'
        Require-Ok (Invoke-Native -Exe 'git' -ArgList @('clone', '--filter=blob:none', 'https://github.com/Aider-AI/aider.git', $script:AiderRepo)) 'git clone aider'
    }

    $venv = Join-Path $script:AiderRepo '.venv'
    $venvPy = Join-Path $venv 'Scripts\python.exe'
    $venvWorks = $false
    if (Test-Path -LiteralPath $venvPy) {
        $probe = Invoke-Native -Exe $venvPy -ArgList @('--version')
        $venvWorks = ($probe.Code -eq 0)
        if (-not $venvWorks) { Write-Warning 'The existing .venv is broken; recreating it.' }
    }
    if (-not $venvWorks) {
        $python = Find-Python
        Write-Host "Creating venv with $($python.Exe) $($python.Args -join ' ')..."
        if (Test-Path -LiteralPath $venv) { Remove-Item -LiteralPath $venv -Recurse -Force }
        Require-Ok (Invoke-Native -Exe $python.Exe -ArgList ($python.Args + @('-m', 'venv', $venv))) 'create venv'
    }

    $script:VenvPython = $venvPy

    # Install at a tree whose pyproject supports the running Python. The clone
    # may be sitting on an unrelated commit (for example AIDER-882's old base,
    # which has no pyproject.toml at all), so never install from HEAD.
    Reset-Repo $script:AiderRepo $script:AiderInstallTree
    Ensure-AiderStub

    $import = Invoke-Native -Exe $script:VenvPython -ArgList @('-c', 'import aider') -WorkDir $script:AiderRepo
    if ($import.Code -ne 0 -or $Reinstall) {
        Write-Host 'Installing Aider and pytest (editable)...'
        $upgrade = Invoke-Native -Exe $script:VenvPython -ArgList @('-m', 'pip', 'install', '-U', 'pip')
        if ($upgrade.Code -ne 0) { Write-Warning 'pip upgrade failed; continuing with the existing pip.' }
        $install = Invoke-Native -Exe $script:VenvPython -ArgList @('-m', 'pip', 'install', '-e', '.', 'pytest') -WorkDir $script:AiderRepo
        if ($install.Code -ne 0) {
            throw "pip install -e . failed (exit $($install.Code)). If it mentions 'requires a different Python', delete $venv and re-run with Python 3.12 or 3.13.`n$($install.Output)"
        }
    }

    foreach ($number in 5881, 5892, 5689, 6048, 5410, 6017, 5845, 5085, 5987) {
        $ref = "refs/heads/pr$number"
        $exists = Invoke-Git $script:AiderRepo @('show-ref', '--verify', '--quiet', $ref)
        if ($SkipFetch -and $exists.Code -eq 0) { continue }
        $fetch = Invoke-Git $script:AiderRepo @('fetch', '--force', 'origin', "pull/$number/head:pr$number")
        if ($fetch.Code -ne 0) { Write-Warning "Could not fetch Aider PR #$number; using existing ref if present." }
    }
}

function Initialize-OpenCode {
    if (-not (Test-Path -LiteralPath $script:OCRepo)) {
        Write-Host 'Cloning OpenCode...'
        Require-Ok (Invoke-Native -Exe 'git' -ArgList @('clone', '--filter=blob:none', 'https://github.com/anomalyco/opencode.git', $script:OCRepo)) 'git clone opencode'
    }

    $bun = Invoke-Native -Exe 'bun' -ArgList @('--version')
    if ($bun.Code -ne 0) { throw 'Bun is not installed or not on PATH. Install Bun 1.4.5 or newer.' }
    $version = [version]$bun.Output.Trim()
    if ($version -lt [version]'1.4.5') {
        throw "Bun $version is too old. Run 'bun upgrade'; 1.4.5 or newer is required (1.3.14 cannot load psychoscript)."
    }

    foreach ($number in 62727, 54163, 56691, 61551, 62028, 62504, 66405, 57581, 55394, 55403) {
        $ref = "refs/heads/pr$number"
        $exists = Invoke-Git $script:OCRepo @('show-ref', '--verify', '--quiet', $ref)
        if ($SkipFetch -and $exists.Code -eq 0) { continue }
        $fetch = Invoke-Git $script:OCRepo @('fetch', '--force', 'origin', "pull/$number/head:pr$number")
        if ($fetch.Code -ne 0) { Write-Warning "Could not fetch OpenCode PR #$number; using existing ref if present." }
    }
}

function Remove-PhotonPatch {
    param([string]$PackageJson)
    $raw = [IO.File]::ReadAllText($PackageJson)
    $json = $raw | ConvertFrom-Json
    if (-not ($json.PSObject.Properties.Name -contains 'patchedDependencies')) { return }
    $patched = $json.patchedDependencies
    $key = '@silvia-odwyer/photon-node@0.3.4'
    if ($patched.PSObject.Properties.Name -contains $key) {
        $patched.PSObject.Properties.Remove($key)
        $text = $json | ConvertTo-Json -Depth 100
        Write-TextNoBom -Path $PackageJson -Text $text
        Write-Host '  removed the photon-node patch entry'
    }
}

function Ensure-OpenCodeInstall {
    param([string]$Tree)
    $nodeModules = Join-Path $script:OCRepo 'node_modules'
    if (-not $Reinstall -and $script:ActiveInstall -eq $Tree -and (Test-Path -LiteralPath $nodeModules)) {
        return
    }
    if ($SkipInstall) {
        if (-not (Test-Path -LiteralPath $nodeModules)) { throw 'SkipInstall was set but node_modules is missing.' }
        $script:ActiveInstall = $Tree
        return
    }

    Write-Host "  installing dependencies at $Tree (this can take several minutes)..."
    Reset-Repo $script:OCRepo $Tree
    $install = Invoke-Native -Exe 'bun' -ArgList @('install') -WorkDir $script:OCRepo
    if ($install.Code -ne 0 -and $install.Output -match 'photon|failed applying patch') {
        Remove-PhotonPatch (Join-Path $script:OCRepo 'package.json')
        $install = Invoke-Native -Exe 'bun' -ArgList @('install') -WorkDir $script:OCRepo
    }
    Save-Log "install-$Tree" $install.Output
    if ($install.Code -ne 0) { throw "bun install failed at $Tree. See logs\install-$Tree.txt" }
    Reset-Repo $script:OCRepo $Tree
    $script:ActiveInstall = $Tree
}

# ---------------------------------------------------------------------------
# Case runners
# ---------------------------------------------------------------------------

function Run-AiderCase {
    param($Case)

    Write-Host "[$($Case.Id)] Aider"
    $baseRef = Resolve-Rev $script:AiderRepo $Case.Base
    $fixRef = Resolve-FixRef $script:AiderRepo $Case.Fix $Case.FixCommit

    Reset-Repo $script:AiderRepo $baseRef
    Remove-StrayTestFiles $script:AiderRepo $baseRef $Case.Files
    if ($Case.From) {
        Copy-TestFiles $script:AiderRepo $fixRef $Case.Files
    }

    $command = "$($script:VenvPython) -m pytest " + (($Case.Args + @('-q')) -join ' ')
    $base = Invoke-Native -Exe $script:VenvPython -ArgList (@('-m', 'pytest') + $Case.Args + @('-q')) -WorkDir $script:AiderRepo
    Save-Log "$($Case.Id).base" "# base: $baseRef`n# command: $command`n`n$($base.Output)"

    Reset-Repo $script:AiderRepo $fixRef
    $fix = Invoke-Native -Exe $script:VenvPython -ArgList (@('-m', 'pytest') + $Case.Args + @('-q')) -WorkDir $script:AiderRepo
    Save-Log "$($Case.Id).fix" "# fix: $fixRef`n# command: $command`n`n$($fix.Output)"

    $setup = $base.Output -match $script:SetupErrorPattern
    $marker = $base.Output -match $Case.BasePattern
    if ($setup) {
        $verdict = 'SETUP-ERROR'
    }
    elseif ($base.Code -eq 0 -or $fix.Code -ne 0) {
        $verdict = 'FAIL'
    }
    elseif (-not $marker) {
        $verdict = 'DIRECTION-ONLY'
    }
    else {
        $verdict = 'REPRODUCED'
    }

    $note = "base exit $($base.Code), fix exit $($fix.Code)"
    if (-not $marker -and -not $setup) { $note += "; expected base marker '$($Case.BasePattern)' not found" }

    [pscustomobject]@{
        Case = $Case.Id
        Harness = 'Aider'
        Base = $base.Code
        Fix = $fix.Code
        BaseRev = $baseRef.Substring(0, 12)
        FixRev = $fixRef.Substring(0, 12)
        Verdict = $verdict
        Note = $note
    }
}

function Run-OpenCodePackages {
    param($Case)
    $results = @()
    foreach ($package in $Case.Packages) {
        $dir = Join-Path $script:OCRepo $package.Dir
        $arguments = @('test') + $package.Tests
        if ($Case.Filter) { $arguments += @('-t', $Case.Filter) }
        $result = Invoke-Native -Exe 'bun' -ArgList $arguments -WorkDir $dir
        $results += [pscustomobject]@{
            Dir = $package.Dir
            Cmd = 'bun ' + ($arguments -join ' ')
            Code = $result.Code
            Output = $result.Output
        }
    }
    return $results
}

function Format-PackageResults {
    param($Results)
    ($Results | ForEach-Object { "== $($_.Dir) :: $($_.Cmd) (exit $($_.Code)) ==`n$($_.Output)" }) -join "`n`n"
}

function Run-OpenCodeCase {
    param($Case)

    Write-Host "[$($Case.Id)] OpenCode"
    $baseRef = Resolve-Rev $script:OCRepo $Case.Base
    $fixRef = Resolve-FixRef $script:OCRepo $Case.Fix $Case.FixCommit

    Ensure-OpenCodeInstall $Case.Install
    Reset-Repo $script:OCRepo $baseRef
    Remove-StrayTestFiles $script:OCRepo $baseRef $Case.Files
    Copy-TestFiles $script:OCRepo $fixRef $Case.Files
    Apply-WindowsAdaptation $script:OCRepo $Case.Files $Case.Id

    $base = @(Run-OpenCodePackages $Case)
    $baseText = Format-PackageResults $base
    Save-Log "$($Case.Id).base" "# base: $baseRef`n`n$baseText"

    if ($baseText -match $script:MissingModulePattern) {
        Write-Host '  missing modules on base; installing at the base tree and retrying'
        Ensure-OpenCodeInstall $baseRef
        Reset-Repo $script:OCRepo $baseRef
        Copy-TestFiles $script:OCRepo $fixRef $Case.Files
        Apply-WindowsAdaptation $script:OCRepo $Case.Files $Case.Id
        $base = @(Run-OpenCodePackages $Case)
        $baseText = Format-PackageResults $base
        Save-Log "$($Case.Id).base" "# base: $baseRef (retry after install)`n`n$baseText"
    }

    Reset-Repo $script:OCRepo $fixRef
    Apply-WindowsAdaptation $script:OCRepo $Case.Files $Case.Id
    $fix = @(Run-OpenCodePackages $Case)
    $fixText = Format-PackageResults $fix
    Save-Log "$($Case.Id).fix" "# fix: $fixRef`n`n$fixText"

    if ($fixText -match $script:MissingModulePattern) {
        Write-Host '  missing modules on fix; installing at the fix tree and retrying'
        Ensure-OpenCodeInstall $fixRef
        Reset-Repo $script:OCRepo $fixRef
        Apply-WindowsAdaptation $script:OCRepo $Case.Files $Case.Id
        $fix = @(Run-OpenCodePackages $Case)
        $fixText = Format-PackageResults $fix
        Save-Log "$($Case.Id).fix" "# fix: $fixRef (retry after install)`n`n$fixText"
    }

    $setup = $baseText -match $script:MissingModulePattern
    $allBaseFailed = (@($base | Where-Object { $_.Code -ne 0 }).Count -eq $base.Count)
    $allFixPassed = (@($fix | Where-Object { $_.Code -eq 0 }).Count -eq $fix.Count)

    if ($setup) {
        $verdict = 'SETUP-ERROR'
    }
    elseif (-not $allBaseFailed -or -not $allFixPassed) {
        $verdict = 'FAIL'
    }
    else {
        $verdict = 'REPRODUCED'
    }

    $note = (($base | ForEach-Object { "$($_.Dir)=$($_.Code)" }) -join ', ') + ' -> ' + (($fix | ForEach-Object { "$($_.Dir)=$($_.Code)" }) -join ', ')
    if ($Case.Note) { $note += "; $($Case.Note)" }

    [pscustomobject]@{
        Case = $Case.Id
        Harness = 'OpenCode'
        Base = ($base | ForEach-Object { $_.Code }) -join ','
        Fix = ($fix | ForEach-Object { $_.Code }) -join ','
        BaseRev = $baseRef.Substring(0, 12)
        FixRev = $fixRef.Substring(0, 12)
        Verdict = $verdict
        Note = $note
    }
}

# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

if ($CaseId.Count -gt 0) {
    $wanted = @($CaseId | ForEach-Object { $_.ToUpperInvariant() })
    $aiderCases = @($aiderCases | Where-Object { $wanted -contains $_.Id })
    $opencodeCases = @($opencodeCases | Where-Object { $wanted -contains $_.Id })
    if ($aiderCases.Count -eq 0 -and $opencodeCases.Count -eq 0) {
        throw "No matching case id in: $($CaseId -join ', ')"
    }
}

$aiderCases = @($aiderCases | Sort-Object Id)
$opencodeCases = @($opencodeCases | Sort-Object Id)

if ($Plan) {
    Write-Host "Root: $script:Root"
    if ($Harness -in 'All', 'Aider') {
        Write-Host ''
        Write-Host 'Aider cases:'
        foreach ($case in $aiderCases) {
            Write-Host ("  {0}  base={1}  fix={2} ({3})  tests={4}" -f $case.Id, $case.Base, $case.Fix, $case.FixCommit, ($case.Files -join ', '))
        }
    }
    if ($Harness -in 'All', 'OpenCode') {
        Write-Host ''
        Write-Host 'OpenCode cases (grouped by install era):'
        foreach ($group in ($opencodeCases | Group-Object Install | Sort-Object Name)) {
            Write-Host ("  install {0}:" -f $group.Name)
            foreach ($case in $group.Group) {
                $extra = ''
                if ($case.Filter) { $extra = "  filter=-t $($case.Filter)" }
                Write-Host ("    {0}  base={1}  fix={2} ({3}){4}" -f $case.Id, $case.Base, $case.Fix, $case.FixCommit, $extra)
            }
        }
    }
    return
}

New-Item -ItemType Directory -Force -Path $script:Root | Out-Null
New-Item -ItemType Directory -Force -Path $script:LogDir | Out-Null

$scope = ''
if ($CaseId.Count -eq 1) { $scope = $CaseId[0].ToLowerInvariant() }
elseif ($CaseId.Count -gt 1) { $scope = "cases-$($CaseId.Count)" }
elseif ($Harness -ne 'All') { $scope = $Harness.ToLowerInvariant() }
if ($scope) {
    $script:ReportMd = Join-Path $script:Root "replay-results-$scope.md"
    $script:ReportJson = Join-Path $script:Root "replay-results-$scope.json"
}

$results = @()
$started = Get-Date

if ($Harness -in 'All', 'Aider' -and $aiderCases.Count -gt 0) {
    Initialize-Aider
    foreach ($case in $aiderCases) {
        try {
            $results += Run-AiderCase $case
        }
        catch {
            Write-Warning "$($case.Id) failed: $($_.Exception.Message)"
            $results += [pscustomobject]@{
                Case = $case.Id; Harness = 'Aider'; Base = '?'; Fix = '?'; BaseRev = '?'; FixRev = '?'; Verdict = 'ERROR'; Note = $_.Exception.Message
            }
        }
        $last = $results[-1]
        Write-Host ("  -> {0} ({1})" -f $last.Verdict, $last.Note)
    }
}

if ($Harness -in 'All', 'OpenCode' -and $opencodeCases.Count -gt 0) {
    Initialize-OpenCode
    foreach ($group in ($opencodeCases | Group-Object Install | Sort-Object Name)) {
        foreach ($case in $group.Group) {
            try {
                $results += Run-OpenCodeCase $case
            }
            catch {
                Write-Warning "$($case.Id) failed: $($_.Exception.Message)"
                $results += [pscustomobject]@{
                    Case = $case.Id; Harness = 'OpenCode'; Base = '?'; Fix = '?'; BaseRev = '?'; FixRev = '?'; Verdict = 'ERROR'; Note = $_.Exception.Message
                }
            }
            $last = $results[-1]
            Write-Host ("  -> {0} ({1})" -f $last.Verdict, $last.Note)
        }
    }
}

$finished = Get-Date
$gitVersion = (Invoke-Native -Exe 'git' -ArgList @('--version')).Output
$os = [System.Environment]::OSVersion.VersionString
$bunVersion = (Invoke-Native -Exe 'bun' -ArgList @('--version')).Output
$pythonVersion = ''
if ($script:VenvPython -and (Test-Path -LiteralPath $script:VenvPython)) {
    $pythonVersion = (Invoke-Native -Exe $script:VenvPython -ArgList @('--version')).Output
}

$reproduced = @($results | Where-Object { $_.Verdict -eq 'REPRODUCED' }).Count
$lines = @(
    '# Grade-A replay results',
    '',
    "- Generated: $($started.ToString('o'))",
    "- Finished: $($finished.ToString('o'))",
    "- Root: $script:Root",
    "- OS: $os",
    "- Git: $gitVersion",
    "- Bun: $bunVersion",
    "- Python: $pythonVersion",
    "- Reproduced: $reproduced / $($results.Count)",
    '',
    '| Case | Harness | Base tree | Fix tree | Base exit | Fix exit | Verdict | Note |',
    '|---|---|---|---|---:|---:|---|---|'
)
foreach ($result in $results) {
    $lines += "| $($result.Case) | $($result.Harness) | $($result.BaseRev) | $($result.FixRev) | $($result.Base) | $($result.Fix) | $($result.Verdict) | $($result.Note) |"
}
$lines += ''
$lines += 'Verdicts: REPRODUCED = base failed and fix passed; DIRECTION-ONLY = direction held but the expected base marker was absent; FAIL / SETUP-ERROR / ERROR = investigate.'
Write-TextNoBom -Path $script:ReportMd -Text ($lines -join "`n")
$json = ConvertTo-Json -InputObject @($results) -Depth 5
Write-TextNoBom -Path $script:ReportJson -Text $json

Write-Host ''
Write-Host "Report: $script:ReportMd"
Write-Host "Logs:   $script:LogDir"
Write-Host "Result: $reproduced / $($results.Count) reproduced"

$bad = @($results | Where-Object { $_.Verdict -ne 'REPRODUCED' })
if ($bad.Count -gt 0) { exit 1 }
exit 0
