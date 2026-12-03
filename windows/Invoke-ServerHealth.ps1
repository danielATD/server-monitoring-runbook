<#
.SYNOPSIS
    Runs the Windows Server health checks and prints a table, or JSON for the ticket.
.EXAMPLE
    .\Invoke-ServerHealth.ps1
    .\Invoke-ServerHealth.ps1 -Json -OutFile health.json
.NOTES
    Exit code: 0 all OK, 1 at least one WARN, 2 at least one CRIT. Read only.
#>
[CmdletBinding()]
param(
    [switch]$Json,
    [string]$OutFile,
    [int]$EventHours = 24
)
Import-Module (Join-Path $PSScriptRoot 'ServerHealth.psm1') -Force
$results = Get-ServerHealth -EventHours $EventHours
$os = Get-CimInstance -ClassName Win32_OperatingSystem
$report = [pscustomobject]@{
    host    = $env:COMPUTERNAME
    os      = $os.Caption
    checked = (Get-Date).ToString('yyyy-MM-ddTHH:mm:sszzz')
    results = $results
}
if ($Json) {
    $text = $report | ConvertTo-Json -Depth 4
} else {
    $text = "$($report.host), $($report.os), checked $($report.checked)`n" + ($results | Format-Table -AutoSize | Out-String -Width 200)
}
if ($OutFile) { $text | Set-Content -Path $OutFile -Encoding utf8 }
$text
exit (Get-HealthExitCode -Results $results)
