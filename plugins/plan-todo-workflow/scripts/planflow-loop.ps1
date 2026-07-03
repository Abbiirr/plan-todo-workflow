param(
    [ValidateSet('codex', 'puku', 'opencode')]
    [string]$Agent,
    [string]$Root = (Get-Location).Path,
    [int]$MaxIterations = 10
)

$ErrorActionPreference = 'Stop'

if (-not $Agent) {
    Write-Error 'error: -Agent is required'
}

$RootDir = (Resolve-Path $Root).Path
$ScriptDir = Split-Path -Parent $PSCommandPath
$PluginRoot = (Resolve-Path (Join-Path $ScriptDir '..')).Path
$PluginDir = if ($env:PLANFLOW_PLUGIN_DIR) {
    $env:PLANFLOW_PLUGIN_DIR
} elseif (Test-Path (Join-Path $PluginRoot 'plugins\plan-todo-workflow')) {
    Join-Path $PluginRoot 'plugins\plan-todo-workflow'
} else {
    $PluginRoot
}
$RunId = [guid]::NewGuid().ToString()

function Invoke-Planflow {
    param([Parameter(ValueFromRemainingArguments = $true)][string[]]$PlanflowArgs)

    $Cmd = Join-Path $PluginRoot 'bin\planflow.cmd'
    $Ps1 = Join-Path $PluginRoot 'bin\planflow.ps1'
    $Py = Join-Path $PluginRoot 'scripts\planflow.py'
    if ($env:PLANFLOW_HELPER) {
        & $env:PLANFLOW_HELPER --root $RootDir @PlanflowArgs
    } elseif (Test-Path $Cmd) {
        & $Cmd --root $RootDir @PlanflowArgs
    } elseif (Test-Path $Ps1) {
        & $Ps1 --root $RootDir @PlanflowArgs
    } elseif (Test-Path $Py) {
        & python $Py --root $RootDir @PlanflowArgs
    } else {
        Write-Error "error: planflow helper not found under $PluginRoot"
    }
    if ($LASTEXITCODE -ne 0) {
        exit $LASTEXITCODE
    }
}

function Get-UtcNow {
    return (Get-Date).ToUniversalTime().ToString('o')
}

function Get-PlanflowStatus {
    $Status = Invoke-Planflow status
    $Total = 0
    $Open = 0
    foreach ($Line in $Status) {
        if ($Line -match 'todos:\s+(\d+)\s+total,\s+(\d+)\s+open') {
            $Total = [int]$Matches[1]
            $Open = [int]$Matches[2]
        }
    }
    [pscustomobject]@{
        Total = $Total
        Open = $Open
    }
}

function Get-AgentCommandLine {
    switch ($Agent) {
        'codex' {
            $Extra = if ($env:PLANFLOW_CODEX_FLAGS) { " $env:PLANFLOW_CODEX_FLAGS" } else { '' }
            return "codex exec -C `"$RootDir`" --skip-git-repo-check$Extra"
        }
        'puku' {
            $Extra = if ($env:PLANFLOW_PUKU_FLAGS) { " $env:PLANFLOW_PUKU_FLAGS" } else { '' }
            return "puku-cli --plugin-dir `"$PluginDir`" -p /plan-todo-implement$Extra"
        }
        'opencode' {
            if ($env:PLANFLOW_OPENCODE_MODEL) {
                return "opencode run --dir `"$RootDir`" --model $env:PLANFLOW_OPENCODE_MODEL --command implement"
            }
            return "opencode run --dir `"$RootDir`" --command implement"
        }
    }
}

function Test-ResumeFlagsUsed {
    param([string]$CommandLine)
    return $CommandLine -match '(^|\s)(--continue|--session|resume)(\s|$)'
}

function Invoke-RunlogAppend {
    param(
        [int]$Iteration,
        [string]$StartedAt,
        [string]$EndedAt,
        [int]$ExitCode,
        [object]$BeforeStatus,
        [object]$AfterStatus,
        [string]$Prompt,
        [string]$CommandLine,
        [string]$ErrorMessage
    )

    $HadPromptEnv = Test-Path Env:\PLANFLOW_PROMPT
    $OldPromptEnv = $env:PLANFLOW_PROMPT
    try {
        $env:PLANFLOW_PROMPT = $Prompt
        $ResumeFlagsUsed = if (Test-ResumeFlagsUsed $CommandLine) { 'true' } else { 'false' }
        $RunlogArgs = @(
            'runlog-append',
            '--run-id', $RunId,
            '--agent', $Agent,
            '--iteration', "$Iteration",
            '--started-at', $StartedAt,
            '--ended-at', $EndedAt,
            '--exit-code', "$ExitCode",
            '--total-before', "$($BeforeStatus.Total)",
            '--open-before', "$($BeforeStatus.Open)",
            '--total-after', "$($AfterStatus.Total)",
            '--open-after', "$($AfterStatus.Open)",
            '--command-line', $CommandLine,
            '--resume-flags-used', $ResumeFlagsUsed
        )
        if ($ErrorMessage) {
            $RunlogArgs += @('--error', $ErrorMessage)
        }
        Invoke-Planflow @RunlogArgs | Out-Null
    } finally {
        if ($HadPromptEnv) {
            $env:PLANFLOW_PROMPT = $OldPromptEnv
        } else {
            Remove-Item Env:\PLANFLOW_PROMPT -ErrorAction SilentlyContinue
        }
    }
}

function Invoke-RunlogSummary {
    param([string]$Reason)
    Invoke-Planflow runlog-summary --run-id $RunId --agent $Agent --reason $Reason
}

function Get-PromptText {
    $PlanflowForPrompt = if ($env:PLANFLOW_HELPER) {
        "`"$env:PLANFLOW_HELPER`" --root `"$RootDir`""
    } elseif (Test-Path (Join-Path $PluginRoot 'bin\planflow.cmd')) {
        "`"$(Join-Path $PluginRoot 'bin\planflow.cmd')`" --root `"$RootDir`""
    } elseif (Test-Path (Join-Path $PluginRoot 'bin\planflow.ps1')) {
        "`"$(Join-Path $PluginRoot 'bin\planflow.ps1')`" --root `"$RootDir`""
    } else {
        "python `"$(Join-Path $PluginRoot 'scripts\planflow.py')`" --root `"$RootDir`""
    }
@'
Read .planflow/HANDOFF.md first.
Continue the Plan Todo Workflow implement loop.
Complete at most one unchecked TODO item.
Run the TESTING.md gate for that item.
Mark the TODO complete only after verification passes.
Rewrite temp-research/context-summary.md for the next open TODO.
Run the planflow helper before ending:
'@ + "`n$PlanflowForPrompt checkpoint`n" + @'
Do not use /compact.
End after one completed task, one proven blocker, or no open TODO remains.
'@
}

for ($Iteration = 1; $Iteration -le $MaxIterations; $Iteration++) {
    Invoke-Planflow checkpoint | Out-Null
    $BeforeStatus = Get-PlanflowStatus
    $Remaining = $BeforeStatus.Open

    if ($Remaining -eq 0) {
        Write-Host 'planflow-loop: no open TODO items remain'
        Invoke-RunlogSummary -Reason 'complete'
        exit 0
    }

    Write-Host "planflow-loop: iteration $Iteration/$MaxIterations with $Remaining open TODO item(s)"
    $Prompt = Get-PromptText
    $CommandLine = Get-AgentCommandLine
    $StartedAt = Get-UtcNow
    $ExitCode = 0
    $ErrorMessage = ''

    try {
        $global:LASTEXITCODE = 0
        switch ($Agent) {
            'codex' {
                $Extra = if ($env:PLANFLOW_CODEX_FLAGS) { $env:PLANFLOW_CODEX_FLAGS -split '\s+' } else { @() }
                & codex exec -C $RootDir --skip-git-repo-check @Extra $Prompt
            }
            'puku' {
                $Extra = if ($env:PLANFLOW_PUKU_FLAGS) { $env:PLANFLOW_PUKU_FLAGS -split '\s+' } else { @() }
                & puku-cli --plugin-dir $PluginDir -p "/plan-todo-implement`n$Prompt" @Extra
            }
            'opencode' {
                if ($env:PLANFLOW_OPENCODE_MODEL) {
                    & opencode run --dir $RootDir --model $env:PLANFLOW_OPENCODE_MODEL --command implement $Prompt
                } else {
                    & opencode run --dir $RootDir --command implement $Prompt
                }
            }
        }
        $ExitCode = if ($null -eq $LASTEXITCODE) { 0 } else { [int]$LASTEXITCODE }
    } catch {
        $ExitCode = 1
        $ErrorMessage = $_.Exception.Message
    }

    $EndedAt = Get-UtcNow
    $AfterStatus = Get-PlanflowStatus
    Invoke-RunlogAppend `
        -Iteration $Iteration `
        -StartedAt $StartedAt `
        -EndedAt $EndedAt `
        -ExitCode $ExitCode `
        -BeforeStatus $BeforeStatus `
        -AfterStatus $AfterStatus `
        -Prompt $Prompt `
        -CommandLine $CommandLine `
        -ErrorMessage $ErrorMessage

    if ($ExitCode -ne 0) {
        if ($ErrorMessage) {
            Write-Host "planflow-loop: worker error: $ErrorMessage"
        }
        Invoke-RunlogSummary -Reason 'failed'
        exit $ExitCode
    }
}

Write-Host "planflow-loop: reached max iterations ($MaxIterations)"
Invoke-RunlogSummary -Reason 'max-iterations'
