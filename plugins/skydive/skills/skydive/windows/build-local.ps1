# Build an unsigned Windows CLI from the adjacent source. Never run a live command.
param([Parameter(Mandatory=$true)][string]$OutDir)
$ErrorActionPreference='Stop'
$net=Join-Path ([Environment]::GetFolderPath('Windows')) 'Microsoft.NET\Framework64\v4.0.30319'
$source=Join-Path $PSScriptRoot 'SkydiveLocal.cs'
$compiler=Join-Path $net 'csc.exe'
$refs='/reference:'+(('UIAutomationClient.dll','UIAutomationTypes.dll','WindowsBase.dll' | ForEach-Object {Join-Path "$net\WPF" $_}) -join ',')
if(Test-Path -LiteralPath $OutDir){throw 'Choose a new local build directory.'}
$dest=New-Item -ItemType Directory -Path $OutDir -ErrorAction Stop
$exe=Join-Path $dest.FullName 'Skydive-Local.exe'
& $compiler /nologo /optimize+ /platform:x64 /target:exe /codepage:65001 "/out:$exe" $refs $source
if($LASTEXITCODE -ne 0){throw 'Local build failed.'}
& $exe check
if($LASTEXITCODE -ne 0){throw 'Windows UI Automation unavailable.'}
& $exe test
if($LASTEXITCODE -ne 0){throw 'Local self-test failed.'}
Get-FileHash -Algorithm SHA256 -LiteralPath $exe | Select-Object Hash,Path
