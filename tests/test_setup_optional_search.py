"""Exercise optional search under Windows PowerShell 5.1 with a fake Docker CLI."""
import base64
import os
from pathlib import Path
import shutil
import subprocess

import pytest

POWERSHELL = shutil.which("powershell.exe")
ROOT = Path(__file__).resolve().parent.parent


@pytest.mark.skipif(os.name != "nt" or POWERSHELL is None, reason="Windows PowerShell regression")
@pytest.mark.parametrize("case", ["missing", "daemon-stderr", "daemon-exit", "compose-stderr", "compose-exit", "ready"])
def test_optional_search_never_blocks_setup(case, tmp_path):
    cli = tmp_path / "bin"
    cli.mkdir()
    trace = tmp_path / "docker-calls.txt"
    if case != "missing":
        (cli / "docker.cmd").write_text(r'''@echo off
 echo %*>>"%ANNIE_DOCKER_TRACE%"
 if "%1"=="info" (
   if "%ANNIE_DOCKER_CASE%"=="daemon-stderr" (
     echo Cannot connect to Docker engine 1>&2
     exit /b 1
   )
   if "%ANNIE_DOCKER_CASE%"=="daemon-exit" exit /b 1
   exit /b 0
 )
 if "%1"=="compose" (
   if "%ANNIE_DOCKER_CASE%"=="compose-stderr" (
     echo Search container could not start 1>&2
     exit /b 1
   )
   if "%ANNIE_DOCKER_CASE%"=="compose-exit" exit /b 1
   exit /b 0
 )
 exit /b 99
''', encoding="ascii")
    script = r'''
$ErrorActionPreference = "Stop"
$env:Path = if ($env:ANNIE_DOCKER_CASE -eq "missing") { $env:ANNIE_DOCKER_BIN } else { $env:ANNIE_DOCKER_BIN + ";" + $env:Path }
$tokens = $null
$parseErrors = $null
$ast = [System.Management.Automation.Language.Parser]::ParseFile($env:ANNIE_SETUP_UNDER_TEST, [ref]$tokens, [ref]$parseErrors)
if ($parseErrors.Count -ne 0) { throw $parseErrors[0] }
$definition = $ast.Find({ param($node) $node -is [System.Management.Automation.Language.FunctionDefinitionAst] -and $node.Name -eq "Start-OptionalSearch" }, $true)
if (-not $definition) { throw "Optional-search function missing" }
function Info($message) { Write-Output $message }
function Warn($message) { Write-Output $message }
. ([scriptblock]::Create($definition.Extent.Text))
Start-OptionalSearch
if ($ErrorActionPreference -ne "Stop") { throw "Global error handling was weakened" }
Write-Output "AFTER_OPTIONAL_SEARCH"
exit 0
'''
    env = {**os.environ, "ANNIE_DOCKER_CASE": case, "ANNIE_DOCKER_BIN": str(cli),
           "ANNIE_DOCKER_TRACE": str(trace), "ANNIE_SETUP_UNDER_TEST": str(ROOT / "setup.ps1")}
    encoded = base64.b64encode(script.encode("utf-16-le")).decode("ascii")
    result = subprocess.run([POWERSHELL, "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-EncodedCommand", encoded],
                            env=env, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30)
    assert result.returncode == 0, result.stdout + result.stderr
    assert "AFTER_OPTIONAL_SEARCH" in result.stdout
    assert ("Search ready" in result.stdout) is (case == "ready")
    assert ("DuckDuckGo" in result.stdout) is (case != "ready")
    calls = trace.read_text().splitlines() if trace.exists() else []
    assert ("compose up -d" in calls) is case.startswith(("compose-", "ready"))
