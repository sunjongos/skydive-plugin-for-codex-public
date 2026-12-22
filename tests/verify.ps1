$ErrorActionPreference='Stop'
node "$PSScriptRoot\fast75.mjs"
if($LASTEXITCODE -ne 0){throw 'Compact observation tests failed'}
node "$PSScriptRoot\computer74.mjs"
if($LASTEXITCODE -ne 0){throw 'Computer Use simulation failed'}
python -B -X utf8 "$PSScriptRoot\routes74.py"
if($LASTEXITCODE -ne 0){throw 'Offline route test failed'}
$base=Split-Path $PSScriptRoot
$kit=Join-Path $base 'plugins\skydive\skills\skydive'
$dest=Join-Path ([IO.Path]::GetTempPath()) ('CodexSkydiveTest-'+[guid]::NewGuid().ToString('N'))
& "$kit\windows\local.ps1" test -BuildRoot $dest
$exe=(Get-ChildItem $dest -Recurse -Filter 'Skydive-Local.exe').FullName
python -B -X utf8 "$PSScriptRoot\Loop.py" $exe
if($LASTEXITCODE -ne 0){throw 'CLI simulation failed'}
python -B -X utf8 "$PSScriptRoot\phone_test.py" "$kit\scripts"
if($LASTEXITCODE -ne 0){throw 'Loopback media test failed'}
python -B -X utf8 "$kit\scripts\evolve4.py" --state "$dest\test.cycle.sqlite"
if($LASTEXITCODE -ne 0){throw 'Regression failure'}
