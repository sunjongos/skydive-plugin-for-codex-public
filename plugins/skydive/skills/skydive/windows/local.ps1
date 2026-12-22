# PowerShell 5.1+; receives one UTF-8 request from the pipeline. No app launches on check/test.
[CmdletBinding()]
param(
 [Parameter(Position=0,Mandatory=$true)][ValidateSet('check','test','demo','run','plan')][string]$Mode,
 [Parameter(ValueFromPipeline=$true)][string]$CommandText,
 [ValidateRange(1,99)][int]$Monitor,
 [switch]$Office,
 [switch]$Fast,
 [string]$BuildRoot
)
begin {
 $ErrorActionPreference='Stop'
 $lines=New-Object 'System.Collections.Generic.List[string]'
}
process { if($null -ne $CommandText){$lines.Add($CommandText)} }
end {
 if($Mode -eq 'run' -and !$Office){throw 'Nonclinical Windows environment required.'}
 if($Mode -in @('plan','demo','run') -and ($lines.Count -ne 1 -or [string]::IsNullOrWhiteSpace($lines[0]))){throw 'Exactly one request required.'}
 if(!$BuildRoot){$BuildRoot=Join-Path ([Environment]::GetFolderPath('LocalApplicationData')) 'SkydiveCodex'}
 $code=Join-Path $PSScriptRoot 'SkydiveLocal.cs'
 $key=(Get-FileHash -LiteralPath $code -Algorithm SHA256).Hash
 $dir=Join-Path $BuildRoot $key
 $exe=Join-Path $dir 'Skydive-Local.exe'
 $pin=Join-Path $dir 'verified.sha256'
 if(!(Test-Path -LiteralPath $dir)){
    $null=New-Item -ItemType Directory -Path $BuildRoot -Force
    $stage=Join-Path $BuildRoot ([guid]::NewGuid().ToString('N'))
    $null=& (Join-Path $PSScriptRoot 'build-local.ps1') -OutDir $stage
    $hash=(Get-FileHash -LiteralPath (Join-Path $stage 'Skydive-Local.exe')).Hash
    Set-Content -Encoding ascii -LiteralPath (Join-Path $stage 'verified.sha256') -Value $hash
    [IO.Directory]::Move($stage,$dir)
 }
 if((Get-FileHash -LiteralPath $exe).Hash -ne (Get-Content -LiteralPath $pin -Raw).Trim()){throw 'Build verification failed. Use a new trusted build directory.'}
 $options=@($Mode.ToLowerInvariant())
 if($Mode -eq 'run'){
    $options+='--office'
    if($Monitor){$options+="--monitor=$Monitor"}
 }
 if($Fast -and $Mode -in @('run','demo')){$options+='--fast'}
 $OutputEncoding=[Text.UTF8Encoding]::new($false)
 if($Mode -in @('check','test')){& $exe @options}else{$lines[0] | & $exe @options}
 if($LASTEXITCODE -ne 0){throw 'Stopped. Do not retry.'}
}
