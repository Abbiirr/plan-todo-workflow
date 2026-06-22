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
$PluginDir = if ($env:PLANFLOW_PLUGIN_DIR) {
    $env:PLANFLOW_PLUGIN_DIR
} else {
    Join-Path $RootDir 'plugins\plan-todo-workflow'
}

function Invoke-Planflow {
    param([Parameter(ValueFromRemainingArguments = $true)][string[]]$PlanflowArgs)

    $Cmd = Join-Path $RootDir 'bin\planflow.cmd'
    $Ps1 = Join-Path $RootDir 'bin\planflow.ps1'
    if (Test-Path $Cmd) {
        & $Cmd @PlanflowArgs
    } elseif (Test-Path $Ps1) {
        & $Ps1 @PlanflowArgs
    } else {
        & python (Join-Path $RootDir 'scripts\planflow.py') @PlanflowArgs
    }
    if ($LASTEXITCODE -ne 0) {
        exit $LASTEXITCODE
    }
}

function Get-PromptText {
@'
Read .planflow/HANDOFF.md first.
Continue the Plan Todo Workflow implement loop.
Complete at most one unchecked TODO item.
Run the TESTING.md gate for that item.
Mark the TODO complete only after verification passes.
Rewrite temp-research/context-summary.md for the next open TODO.
Run ./bin/planflow checkpoint before ending.
Do not use /compact.
End after one completed task, one proven blocker, or no open TODO remains.
'@
}

for ($Iteration = 1; $Iteration -le $MaxIterations; $Iteration++) {
    Invoke-Planflow --root $RootDir checkpoint | Out-Null
    $Status = Invoke-Planflow --root $RootDir status
    $Remaining = 0
    foreach ($Line in $Status) {
        if ($Line -match 'todos:\s+\d+\s+total,\s+(\d+)\s+open') {
            $Remaining = [int]$Matches[1]
        }
    }

    if ($Remaining -eq 0) {
        Write-Host 'planflow-loop: no open TODO items remain'
        exit 0
    }

    Write-Host "planflow-loop: iteration $Iteration/$MaxIterations with $Remaining open TODO item(s)"
    $Prompt = Get-PromptText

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

    if ($LASTEXITCODE -ne 0) {
        exit $LASTEXITCODE
    }
}

Write-Host "planflow-loop: reached max iterations ($MaxIterations)"
