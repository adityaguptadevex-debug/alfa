
$ws = New-Object -ComObject WScript.Shell
$desktop = [System.Environment]::GetFolderPath("Desktop")

# Create Run Shortcut
$runShortcut = $ws.CreateShortcut("$desktop\Run Resume AI.lnk")
$runShortcut.TargetPath = "C:\Users\AdityaGupta_jtu92ns\.gemini\antigravity\scratch\resume_ai\run_resume_ai.bat"
$runShortcut.WorkingDirectory = "C:\Users\AdityaGupta_jtu92ns\.gemini\antigravity\scratch\resume_ai"
$runShortcut.Description = "Start Resume AI Backend and Frontend"
$runShortcut.Save()

# Create Stop Shortcut
$stopShortcut = $ws.CreateShortcut("$desktop\Stop Resume AI.lnk")
$stopShortcut.TargetPath = "C:\Users\AdityaGupta_jtu92ns\.gemini\antigravity\scratch\resume_ai\stop_resume_ai.bat"
$stopShortcut.WorkingDirectory = "C:\Users\AdityaGupta_jtu92ns\.gemini\antigravity\scratch\resume_ai"
$stopShortcut.Description = "Stop Resume AI"
$stopShortcut.Save()

Write-Host "Shortcuts created on Desktop."
