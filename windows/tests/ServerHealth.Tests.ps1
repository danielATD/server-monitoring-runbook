BeforeAll {
    Import-Module (Join-Path $PSScriptRoot '..\ServerHealth.psm1') -Force
}

Describe 'Get-HealthStatus' {
    It 'is OK under the warning limit' { Get-HealthStatus -Value 50 -Warn 80 -Crit 95 | Should -Be 'OK' }
    It 'is WARN from the warning limit' { Get-HealthStatus -Value 80 -Warn 80 -Crit 95 | Should -Be 'WARN' }
    It 'is CRIT from the critical limit' { Get-HealthStatus -Value 97 -Warn 80 -Crit 95 | Should -Be 'CRIT' }
}

Describe 'Get-HealthExitCode' {
    It 'returns 0 when everything is OK' {
        Get-HealthExitCode -Results @([pscustomobject]@{ Status = 'OK' }) | Should -Be 0
    }
    It 'returns 1 for a warning' {
        Get-HealthExitCode -Results @([pscustomobject]@{ Status = 'OK' }, [pscustomobject]@{ Status = 'WARN' }) | Should -Be 1
    }
    It 'returns 2 when anything is critical' {
        Get-HealthExitCode -Results @([pscustomobject]@{ Status = 'WARN' }, [pscustomobject]@{ Status = 'CRIT' }) | Should -Be 2
    }
}

Describe 'Checks with mocked data' {
    It 'reports a full disk as CRIT' {
        Mock -ModuleName ServerHealth Get-CimInstance -ParameterFilter { $ClassName -eq 'Win32_LogicalDisk' } {
            @([pscustomobject]@{ DeviceID = 'C:'; Size = 100GB; FreeSpace = 40GB },
              [pscustomobject]@{ DeviceID = 'D:'; Size = 100GB; FreeSpace = 3GB })
        }
        $r = @(Test-DiskHealth)
        $r.Count | Should -Be 2
        ($r | Where-Object Check -eq 'Disk C:').Status | Should -Be 'OK'
        ($r | Where-Object Check -eq 'Disk D:').Status | Should -Be 'CRIT'
        ($r | Where-Object Check -eq 'Disk D:').Value | Should -Be '97%'
    }

    It 'reports low free memory as CRIT' {
        Mock -ModuleName ServerHealth Get-CimInstance -ParameterFilter { $ClassName -eq 'Win32_OperatingSystem' } {
            [pscustomobject]@{ FreePhysicalMemory = 400000; TotalVisibleMemorySize = 16000000 }
        }
        (Test-MemoryHealth).Status | Should -Be 'CRIT'
    }

    It 'reports high CPU as WARN' {
        Mock -ModuleName ServerHealth Get-CimInstance -ParameterFilter { $ClassName -eq 'Win32_Processor' } {
            @([pscustomobject]@{ LoadPercentage = 88 }, [pscustomobject]@{ LoadPercentage = 84 })
        }
        $r = Test-CpuHealth
        $r.Status | Should -Be 'WARN'
        $r.Value | Should -Be '86%'
    }

    It 'lists stopped automatic services and skips the ones that stop on purpose' {
        Mock -ModuleName ServerHealth Get-CimInstance -ParameterFilter { $ClassName -eq 'Win32_Service' } {
            @([pscustomobject]@{ Name = 'W3SVC' }, [pscustomobject]@{ Name = 'gupdate' }, [pscustomobject]@{ Name = 'sppsvc' })
        }
        $r = Test-ServiceHealth
        $r.Status | Should -Be 'CRIT'
        $r.Value | Should -Be '1'
        $r.Detail | Should -Be 'W3SVC'
    }

    It 'is OK when no automatic service is stopped' {
        Mock -ModuleName ServerHealth Get-CimInstance -ParameterFilter { $ClassName -eq 'Win32_Service' } { @() }
        (Test-ServiceHealth).Status | Should -Be 'OK'
    }

    It 'groups event log errors by source and ID' {
        Mock -ModuleName ServerHealth Get-WinEvent {
            $e = 1..25 | ForEach-Object { [pscustomobject]@{ ProviderName = 'disk'; Id = 153 } }
            $e + @([pscustomobject]@{ ProviderName = 'Service Control Manager'; Id = 7031 })
        }
        $r = Test-EventLogHealth -Hours 24
        $r.Value | Should -Be '26'
        $r.Status | Should -Be 'WARN'
        $r.Detail | Should -Match 'disk, 153 x25'
    }

    It 'warns when a reboot is pending and keeps the last boot time' {
        Mock -ModuleName ServerHealth Get-PendingRebootReason { @('CBS') }
        Mock -ModuleName ServerHealth Get-CimInstance -ParameterFilter { $ClassName -eq 'Win32_OperatingSystem' } {
            [pscustomobject]@{ LastBootUpTime = [datetime]'2026-12-06 03:10' }
        }
        Mock -ModuleName ServerHealth Get-HotFix { [pscustomobject]@{ HotFixID = 'KB5048661'; InstalledOn = [datetime]'2026-12-06' } }
        $r = Test-RebootHealth
        $r.Status | Should -Be 'WARN'
        $r.Detail | Should -Match 'CBS'
        $r.Detail | Should -Match 'last boot 2026-12-06 03:10'
        $r.Detail | Should -Match 'KB5048661'
    }

    It 'is OK after the reboot' {
        Mock -ModuleName ServerHealth Get-PendingRebootReason { @() }
        Mock -ModuleName ServerHealth Get-CimInstance -ParameterFilter { $ClassName -eq 'Win32_OperatingSystem' } {
            [pscustomobject]@{ LastBootUpTime = [datetime]'2026-12-07 02:40' }
        }
        Mock -ModuleName ServerHealth Get-HotFix { @() }
        (Test-RebootHealth).Status | Should -Be 'OK'
    }
}

Describe 'Get-ServerHealth on this machine' {
    It 'returns every check with a known status' {
        $r = @(Get-ServerHealth)
        $r.Count | Should -BeGreaterOrEqual 6
        foreach ($x in $r) { $x.Status | Should -BeIn @('OK', 'WARN', 'CRIT') }
        $r.Check | Should -Contain 'Reboot pending'
    }
}
