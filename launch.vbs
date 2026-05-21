Set WshShell = CreateObject("WScript.Shell")
Set fso = CreateObject("Scripting.FileSystemObject")

' Get the directory of the current script
scriptPath = WScript.ScriptFullName
projectDir = fso.GetParentFolderName(scriptPath)

' Determine python executable path (check for virtual environment first)
pythonExe = "python"
venvPython = projectDir & "\.venv\Scripts\python.exe"
If fso.FileExists(venvPython) Then
    pythonExe = """" & venvPython & """"
End If

' Run backend (run.py) in the project directory
backendCmd = "cmd /c cd /d """ & projectDir & """ && " & pythonExe & " run.py"
WshShell.Run backendCmd, 0, False

' Run frontend (python HTTP server) in the frontend directory
frontendCmd = "cmd /c cd /d """ & projectDir & "\frontend"" && " & pythonExe & " -m http.server 8000"
WshShell.Run frontendCmd, 0, False

' Wait for servers to spin up
WScript.Sleep 1500

' Open the web interface in the default browser
WshShell.Run "http://localhost:8000", 9, False

Set WshShell = Nothing
Set fso = Nothing