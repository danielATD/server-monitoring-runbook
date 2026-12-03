# Windows Server health checks for a monitoring shift.
# CPU, memory, disks, automatic services that are stopped, recent errors in the event log,
# pending reboot and last boot time (to validate a patch reboot). Read only: it changes nothing.

$script:Limits = @{
    Cpu        = @(80, 95)
    MemoryUsed = @(85, 95)
    DiskUsed   = @(85, 95)
    EventErrors = @(20, 100)
}

# Automatic services that are often stopped on purpose (trigger start or delayed start that ends).
$script:IgnoredServices = @('gupdate', 'gupdatem', 'edgeupdate', 'edgeupdatem', 'sppsvc', 'RemoteRegistry',
    'MapsBroker', 'tiledatamodelsvc', 'WbioSrvc', 'CDPSvc', 'sysmain', 'GoogleUpdaterService*', 'GoogleUpdaterInternalService*',
    'clr_optimization*', 'MicrosoftEdgeElevationService', 'ShellHWDetection', 'TrustedInstaller', 'wuauserv', 'BITS')

function Get-HealthStatus {
    param([double]$Value, [double]$Warn, [double]$Crit)
    if ($Value -ge $Crit) { return 'CRIT' }
    if ($Value -ge $Warn) { return 'WARN' }
    return 'OK'
}

function Get-LimitStatus {
    param([double]$Value, [string]$Name)
    Get-HealthStatus -Value $Value -Warn $script:Limits[$Name][0] -Crit $script:Limits[$Name][1]
}

function New-HealthResult {
    param([string]$Check, [string]$Status, [string]$Value, [string]$Detail)
    [pscustomobject]@{ Check = $Check; Status = $Status; Value = $Value; Detail = $Detail }
}

function Test-CpuHealth {
    $load = (Get-CimInstance -ClassName Win32_Processor | Measure-Object -Property LoadPercentage -Average).Average
    if ($null -eq $load) { $load = 0 }
    $v = [math]::Round([double]$load, 1)
    New-HealthResult 'CPU' (Get-LimitStatus $v 'Cpu') "$v%" 'average load of all processors'
}

function Test-MemoryHealth {
    $os = Get-CimInstance -ClassName Win32_OperatingSystem
    $used = [math]::Round(100 * (1 - $os.FreePhysicalMemory / $os.TotalVisibleMemorySize), 1)
    $freeGb = [math]::Round($os.FreePhysicalMemory / 1MB, 1)
    New-HealthResult 'Memory' (Get-LimitStatus $used 'MemoryUsed') "$used%" "$freeGb GB free"
}

function Test-DiskHealth {
    foreach ($d in Get-CimInstance -ClassName Win32_LogicalDisk -Filter 'DriveType=3') {
        if (-not $d.Size) { continue }
        $used = [math]::Round(100 * (1 - $d.FreeSpace / $d.Size), 1)
        $freeGb = [math]::Round($d.FreeSpace / 1GB, 1)
        New-HealthResult "Disk $($d.DeviceID)" (Get-LimitStatus $used 'DiskUsed') "$used%" "$freeGb GB free"
    }
}

function Test-ServiceHealth {
    $stopped = @(Get-CimInstance -ClassName Win32_Service -Filter "StartMode='Auto' AND State<>'Running'" |
        Where-Object { $name = $_.Name; -not ($script:IgnoredServices | Where-Object { $name -like $_ }) })
    $names = ($stopped | Select-Object -ExpandProperty Name) -join ', '
    if (-not $names) { $names = 'none' }
    $st = if ($stopped.Count -gt 0) { 'CRIT' } else { 'OK' }
    New-HealthResult 'Automatic services stopped' $st "$($stopped.Count)" $names
}

function Test-EventLogHealth {
    param([int]$Hours = 24)
    $since = (Get-Date).AddHours(-$Hours)
    $events = @(Get-WinEvent -FilterHashtable @{ LogName = 'System', 'Application'; Level = 1, 2; StartTime = $since } -ErrorAction SilentlyContinue)
    $top = $events | Group-Object -Property ProviderName, Id | Sort-Object -Property Count -Descending | Select-Object -First 3
    $detail = ($top | ForEach-Object { "$($_.Name) x$($_.Count)" }) -join '; '
    if (-not $detail) { $detail = 'none' }
    New-HealthResult "Event log errors ${Hours}h" (Get-LimitStatus $events.Count 'EventErrors') "$($events.Count)" $detail
}

function Get-PendingRebootReason {
    $reasons = @()
    if (Test-Path 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Component Based Servicing\RebootPending') { $reasons += 'CBS' }
    if (Test-Path 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\WindowsUpdate\Auto Update\RebootRequired') { $reasons += 'WindowsUpdate' }
    $pfro = Get-ItemProperty -Path 'HKLM:\SYSTEM\CurrentControlSet\Control\Session Manager' -Name PendingFileRenameOperations -ErrorAction SilentlyContinue
    if ($pfro -and $pfro.PendingFileRenameOperations) { $reasons += 'PendingFileRename' }
    return $reasons
}

function Test-RebootHealth {
    $reasons = @(Get-PendingRebootReason)
    $boot = (Get-CimInstance -ClassName Win32_OperatingSystem).LastBootUpTime
    $hotfix = Get-HotFix -ErrorAction SilentlyContinue | Where-Object InstalledOn | Sort-Object -Property InstalledOn -Descending | Select-Object -First 1
    $patch = if ($hotfix) { "last update $($hotfix.HotFixID) on $($hotfix.InstalledOn.ToString('yyyy-MM-dd'))" } else { 'no update history' }
    $detail = "last boot $($boot.ToString('yyyy-MM-dd HH:mm')), $patch"
    if ($reasons.Count -gt 0) {
        return New-HealthResult 'Reboot pending' 'WARN' 'yes' "$($reasons -join ', '); $detail"
    }
    New-HealthResult 'Reboot pending' 'OK' 'no' $detail
}

function Get-ServerHealth {
    [CmdletBinding()]
    param([int]$EventHours = 24)
    @(Test-CpuHealth; Test-MemoryHealth; Test-DiskHealth; Test-ServiceHealth; Test-EventLogHealth -Hours $EventHours; Test-RebootHealth)
}

function Get-HealthExitCode {
    param([object[]]$Results)
    if ($Results.Status -contains 'CRIT') { return 2 }
    if ($Results.Status -contains 'WARN') { return 1 }
    return 0
}

Export-ModuleMember -Function Get-ServerHealth, Get-HealthStatus, Get-HealthExitCode, Get-PendingRebootReason,
    Test-CpuHealth, Test-MemoryHealth, Test-DiskHealth, Test-ServiceHealth, Test-EventLogHealth, Test-RebootHealth
