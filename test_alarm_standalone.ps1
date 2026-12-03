# اختبار مستقل للتنبيه (نفس سلوك app/duplicate_alert.py بالضبط): نبضات بيب
# صوتية + إشعار ويندوز حقيقي (Action Center) بصوته الافتراضي - وليس نافذة أو
# صوت مخصص من داخل البرنامج. فقط PowerShell المدمج مع ويندوز - لا يحتاج
# Python ولا أي تثبيت. يمكن نسخ هذا الملف لأي جهاز وتشغيله مباشرة.

Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing

# [console]::beep و MessageBeep/SystemSounds تبيّن أنها بدون صوت على هذا
# الجهاز (تحقّقنا منها بالتجربة) حتى لو لم تصدر أي خطأ. تشغيل ملف wav فعلي
# عبر PlaySound هو ما ثبت أنه مسموع.
$bell = Join-Path $env:WINDIR "Media\chimes.wav"
$player = New-Object System.Media.SoundPlayer $bell
for ($i = 0; $i -lt 5; $i++) {
    $player.PlaySync()
    Start-Sleep -Milliseconds 150
}

$icon = New-Object System.Windows.Forms.NotifyIcon
$icon.Icon = [System.Drawing.SystemIcons]::Warning
$icon.Visible = $true
# NotifyIcon/ShowBalloonTip only actually paint once Windows messages are
# pumped - a plain Start-Sleep (with no message loop) leaves the balloon
# invisible even though the call itself raises no error.
[System.Windows.Forms.Application]::DoEvents()

$text = "هذا اختبار فقط للتنبيه (لا يوجد تكرار حقيقي).`n" +
        "- الكتاب «test.pdf» بالعدد 123 والتاريخ 2026-11-19 تمت أرشفته سابقاً.`n" +
        "إذا سمعتي نبضات البيب وشفتي هذا الإشعار، فالتنبيه يعمل تماماً على هذا الجهاز."

$icon.BalloonTipTitle = "تنبيه: مرفق مكرر - E-Mail AI AGENT"
$icon.BalloonTipText = $text
$icon.BalloonTipIcon = [System.Windows.Forms.ToolTipIcon]::Warning
$icon.ShowBalloonTip(8000)

$deadline = (Get-Date).AddSeconds(9)
while ((Get-Date) -lt $deadline) {
    [System.Windows.Forms.Application]::DoEvents()
    Start-Sleep -Milliseconds 100
}
$icon.Dispose()
