@echo off
rem Starts theMind with whichever Python this computer has; see the file "themind".
setlocal
rem never a "python" lying in the folder someone is working in
set "NoDefaultCurrentDirectoryInExePath=1"
for %%P in ("python" "python3" "py -3") do (
    %%~P -c "import sys; sys.exit(sys.version_info < (3, 9))" <nul >nul 2>nul && (
        %%~P "%~dp0server.py" %*
        exit /b
    )
)
echo theMind needs Python 3.9 or newer, and didn't find it. Get it from https://www.python.org/downloads/ and start a new session. 1>&2
exit /b 1
