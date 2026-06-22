param(
    [string]$PluginModule,
    [string]$ProjectDir = (Get-Location).Path
)

$ErrorActionPreference = 'Stop'

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$PluginRoot = Resolve-Path (Join-Path $ScriptDir '..')

if (-not $PluginModule) {
    $PluginModule = Join-Path $PluginRoot 'opencode\plan-todo-workflow.ts'
}

$ProjectRoot = Resolve-Path $ProjectDir
$ConfigDir = Join-Path $ProjectRoot '.opencode'
$ConfigFile = Join-Path $ConfigDir 'opencode.json'
$CommandDir = Join-Path $ConfigDir 'commands'

New-Item -ItemType Directory -Force -Path $ConfigDir | Out-Null
New-Item -ItemType Directory -Force -Path $CommandDir | Out-Null

if (Test-Path $ConfigFile) {
    $Payload = Get-Content -Raw $ConfigFile | ConvertFrom-Json
} else {
    $Payload = [pscustomobject]@{
        '$schema' = 'https://opencode.ai/config.json'
    }
}

$Plugins = @()
if ($Payload.PSObject.Properties.Name -contains 'plugin') {
    if ($Payload.plugin -is [string]) {
        $Plugins = @($Payload.plugin)
    } elseif ($Payload.plugin -is [System.Collections.IEnumerable]) {
        $Plugins = @($Payload.plugin)
    } elseif ($null -ne $Payload.plugin) {
        throw 'error: existing .opencode/opencode.json has non-list plugin field'
    }
}

if ($Plugins -notcontains $PluginModule) {
    $Plugins += $PluginModule
}

if ($Payload.PSObject.Properties.Name -contains 'plugin') {
    $Payload.plugin = $Plugins
} else {
    $Payload | Add-Member -NotePropertyName 'plugin' -NotePropertyValue $Plugins
}

$Payload | ConvertTo-Json -Depth 10 | Set-Content -Encoding UTF8 $ConfigFile

Copy-Item -Force -Path (Join-Path $PluginRoot '.opencode\commands\*.md') -Destination $CommandDir

Write-Host "installed OpenCode project config: $ConfigFile"
Write-Host "plugin module: $PluginModule"
Write-Host "installed OpenCode command files: $CommandDir"
