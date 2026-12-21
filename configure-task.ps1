$ErrorActionPreference = 'Stop'

$taskName = 'DailyAINewsBriefing'
$action = New-ScheduledTaskAction `
    -Execute 'cmd.exe' `
    -Argument '/c "C:\Users\kenhu\research\daily-news-automation\daily-run.bat"' `
    -WorkingDirectory 'C:\Users\kenhu\research\daily-news-automation'

$trigger = New-ScheduledTaskTrigger `
    -Daily `
    -At 6:00am
# Start tomorrow (2026-12-22) at 6:00 AM, floating local wall-clock time (no offset suffix)
# so it stays 6:00 AM ET year-round across EST/EDT
$trigger.StartBoundary = (Get-Date -Year 2026 -Month 12 -Day 22 -Hour 6 -Minute 0 -Second 0).ToString('yyyy-MM-ddTHH:mm:ss')

$settings = New-ScheduledTaskSettingsSet `
    -WakeToRun `
    -AllowStartIfOnBatteries `
    -DontStopIfGoingOnBatteries `
    -ExecutionTimeLimit (New-TimeSpan -Minutes 30) `
    -MultipleInstances IgnoreNew

Register-ScheduledTask `
    -TaskName $taskName `
    -Action $action `
    -Trigger $trigger `
    -Settings $settings `
    -Description 'Daily Agentic AI News Briefing - runs every day at 6:00 AM ET starting 2026-12-22' `
    -Force | Out-Null

$t = Get-ScheduledTask -TaskName $taskName
$info = Get-ScheduledTaskInfo -TaskName $taskName
Write-Output ("TaskName: " + $t.TaskName)
Write-Output ("State: " + $t.State)
Write-Output ("DaysOfWeek: " + $t.Triggers[0].DaysOfWeek)
Write-Output ("StartBoundary: " + $t.Triggers[0].StartBoundary)
Write-Output ("NextRunTime: " + $info.NextRunTime)
Write-Output ("WakeToRun: " + $t.Settings.WakeToRun)
Write-Output ("DisallowStartIfOnBatteries: " + $t.Settings.DisallowStartIfOnBatteries)
Write-Output ("StopIfGoingOnBatteries: " + $t.Settings.StopIfGoingOnBatteries)
