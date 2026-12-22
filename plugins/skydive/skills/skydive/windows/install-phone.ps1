# Optional isolated receiver. No connection to any existing desktop or phone apps.
[CmdletBinding()]
param([string]$InstallRoot, [string]$DesktopDir)
$ErrorActionPreference='Stop'
if(!$InstallRoot){$InstallRoot=Join-Path ([Environment]::GetFolderPath('LocalApplicationData')) 'SkydiveCodex\Mobile'}
if(!$DesktopDir){$DesktopDir=[Environment]::GetFolderPath('DesktopDirectory')}
$python=(Get-Command python.exe -CommandType Application | Select-Object -First 1).Source
$pythonw=Join-Path (Split-Path $python) 'pythonw.exe'
if(!(Test-Path -LiteralPath $pythonw)){throw 'Install Windows Python 3.11+ including tkinter.'}
& $python -E -B -X utf8 -c "import tkinter,cv2,sys; assert sys.version_info>=(3,11); assert hasattr(cv2,'QRCodeEncoder_create')"
if($LASTEXITCODE -ne 0){throw 'Needs Python 3.11+ with Tk and opencv-python. Run python -m pip install opencv-python first.'}
$src=Join-Path (Split-Path $PSScriptRoot) 'scripts'
$files=@('phone72.py','safe4.py')
$dest=Join-Path $InstallRoot ((Get-FileHash -LiteralPath (Join-Path $src 'phone72.py')).Hash.Substring(0,16))
$null=New-Item -ItemType Directory -Path $dest -Force
foreach($f in $files){
 $a=Join-Path $src $f
 $b=Join-Path $dest $f
 if(!(Test-Path -LiteralPath $b)){[IO.File]::Copy($a,$b,$false)}
 if((Get-FileHash -LiteralPath $a).Hash -ne (Get-FileHash -LiteralPath $b).Hash){throw 'File verification failed.'}
}
$path=Join-Path $DesktopDir 'Codex Skydive Mobile.lnk'
$builder=New-Object -ComObject WScript.Shell
$shortcut=$builder.CreateShortcut($path)
$arguments='-E -B -X utf8 "'+(Join-Path $dest 'phone72.py')+'" open'
if(Test-Path -LiteralPath $path){
 if($shortcut.TargetPath -ne $pythonw -or $shortcut.Arguments -ne $arguments){throw 'Existing shortcut preserved. Choose another DesktopDir.'}
}else{
 $shortcut.TargetPath=$pythonw
 $shortcut.Arguments=$arguments
 $shortcut.WorkingDirectory=$dest
 $shortcut.Description='Codex Skydive Mobile | Local photo and video inbox'
 $shortcut.Save()
}
$verify=$builder.CreateShortcut($path)
if($verify.Arguments -ne $arguments -or $verify.TargetPath -ne $pythonw){throw 'Shortcut verification failed.'}
Write-Output $path
