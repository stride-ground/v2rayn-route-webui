# 在桌面创建「v2rayN 路由管理」快捷方式。
# 双击快捷方式：后台无窗口启动本地服务并自动打开 WebUI；服务已在运行时只打开页面，不重复启动。
# 用法：右键 -> 使用 PowerShell 运行，或在 PowerShell 中执行：
#   powershell -ExecutionPolicy Bypass -File scripts\New-DesktopShortcut.ps1
$ErrorActionPreference = 'Stop'

$repoRoot = Split-Path -Parent $PSScriptRoot
$appPath = Join-Path $repoRoot 'app.py'
$iconPath = Join-Path $repoRoot 'web\favicon.ico'

if (-not (Test-Path $appPath)) { throw "未找到 app.py：$appPath" }

# 优先 pythonw.exe（无控制台窗口），退回 python.exe（会保留控制台窗口）
$pythonExe = $null
$cmd = Get-Command python.exe -ErrorAction SilentlyContinue
if ($cmd) { $pythonExe = $cmd.Source }
if (-not $pythonExe) {
    $py = Get-Command py.exe -ErrorAction SilentlyContinue
    if ($py) {
        # py 启动器没有 pythonw 形态，直接使用并提示
        $pythonExe = $py.Source
    }
}
if (-not $pythonExe) { throw '未找到 python.exe 或 py.exe；请先安装 Python 3.10+ 并加入 PATH。' }

$dir = Split-Path -Parent $pythonExe
$pythonw = Join-Path $dir 'pythonw.exe'
$usedConsole = $false
if (Test-Path $pythonw) {
    $launcher = $pythonw
    $argsPrefix = ''
} elseif ((Split-Path -Leaf $pythonExe) -ieq 'py.exe') {
    $launcher = $pythonExe
    $argsPrefix = '-3 '
    $usedConsole = $true
} else {
    $launcher = $pythonExe
    $argsPrefix = ''
    $usedConsole = $true
}

$desktop = [Environment]::GetFolderPath('Desktop')
$lnkPath = Join-Path $desktop 'v2rayN 路由管理.lnk'

$shell = New-Object -ComObject WScript.Shell
$lnk = $shell.CreateShortcut($lnkPath)
$lnk.TargetPath = $launcher
$lnk.Arguments = "$argsPrefix-X utf8 `"$appPath`""
$lnk.WorkingDirectory = $repoRoot
if (Test-Path $iconPath) { $lnk.IconLocation = $iconPath }
$lnk.Description = 'v2rayN 路由管理 WebUI（本地服务 + 自动打开页面）'
$lnk.Save()

Write-Host "已创建桌面快捷方式：$lnkPath"
Write-Host "启动器：$launcher"
if ($usedConsole) {
    Write-Host '提示：未找到 pythonw.exe，启动时会保留一个控制台窗口；关闭该窗口即停止服务。'
}
Write-Host '双击快捷方式即可启动服务并打开 WebUI；重复点击不会重复启动服务。'
