$t = Get-ScheduledTask -TaskName 'DailyAINewsBriefing'
$s = $t.Settings
$s.WakeToRun = $true
$s.DisallowStartIfOnBatteries = $false
$s.StopIfGoingOnBatteries = $false
$s.ExecutionTimeLimit = 'PT30M'
Set-ScheduledTask -TaskName 'DailyAINewsBriefing' -Settings $s | Out-Null
$t = Get-ScheduledTask -TaskName 'DailyAINewsBriefing'
Write-Output ("WakeToRun: " + $t.Settings.WakeToRun)
Write-Output ("DisallowStartIfOnBatteries: " + $t.Settings.DisallowStartIfOnBatteries)
Write-Output ("StopIfGoingOnBatteries: " + $t.Settings.StopIfGoingOnBatteries)