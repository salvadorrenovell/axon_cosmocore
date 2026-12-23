@echo off
setlocal
cd /d "%~dp0"
if not defined VCToolsInstallDir call "C:\Program Files\Microsoft Visual Studio\18\Community\VC\Auxiliary\Build\vcvars64.bat"
cl @c.rsp || exit /b 1
cl @cpp.rsp || exit /b 1
link /OUT:axon_class.exe /STACK:33554432 *.obj
