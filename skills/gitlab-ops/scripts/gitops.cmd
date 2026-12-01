@echo off
setlocal
set "GITOPS_SCRIPT=%~dp0..\skills\gitlab-ops\scripts\gitops.py"
if not exist "%GITOPS_SCRIPT%" (
    echo gitops: CLI script not found: "%GITOPS_SCRIPT%" 1>&2
    exit /b 1
)
python "%GITOPS_SCRIPT%" %*
exit /b %ERRORLEVEL%
