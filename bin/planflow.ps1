$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$Planflow = Join-Path $ScriptDir '..\scripts\planflow.py'

if (Get-Command py -ErrorAction SilentlyContinue) {
    & py -3 $Planflow @args
    exit $LASTEXITCODE
}

& python $Planflow @args
exit $LASTEXITCODE
