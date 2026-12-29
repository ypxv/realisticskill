# Install the /realistic skill for WorkBuddy, opencode, and Codex on Windows.
# Usage: .\install.ps1 [-All] [-WorkBuddy] [-Agents]
#   -Agents installs to $HOME\.agents\skills\realistic (read by opencode and Codex).
# Default: -All.

param(
    [switch]$All,
    [switch]$WorkBuddy,
    [switch]$Agents,
    [switch]$Help
)

$ErrorActionPreference = "Stop"
$SkillName = "realistic"
$SrcDir = Split-Path -Parent $MyInvocation.MyCommand.Path

if ($Help) {
    Write-Host "Usage: .\install.ps1 [-All] [-WorkBuddy] [-Agents]"
    Write-Host "  -WorkBuddy  Install to `$HOME\.workbuddy-ai\skills\realistic"
    Write-Host "  -Agents     Install to `$HOME\.agents\skills\realistic (opencode + Codex)"
    exit 0
}

if (-not ($All -or $WorkBuddy -or $Agents)) {
    $All = $true
}

function Copy-Skill {
    param([string]$DestParent)

    $Dest = Join-Path $DestParent $SkillName
    if (-not (Test-Path -LiteralPath $DestParent)) {
        New-Item -ItemType Directory -Path $DestParent -Force | Out-Null
    }

    $SrcFull = (Resolve-Path -LiteralPath $SrcDir).Path.TrimEnd('\')
    if (Test-Path -LiteralPath $Dest) {
        $DestFull = (Resolve-Path -LiteralPath $Dest).Path.TrimEnd('\')
        if ($SrcFull -ieq $DestFull) {
            Write-Host "Already installed at $Dest (source directory); skipping."
            return
        }
        Remove-Item -LiteralPath $Dest -Recurse -Force
    }

    New-Item -ItemType Directory -Path $Dest -Force | Out-Null
    foreach ($Item in @("SKILL.md", "README.md", "LICENSE")) {
        Copy-Item -LiteralPath (Join-Path $SrcDir $Item) -Destination (Join-Path $Dest $Item) -Force
    }
    foreach ($Dir in @("references", "scripts", "assets", "agents")) {
        Copy-Item -LiteralPath (Join-Path $SrcDir $Dir) -Destination (Join-Path $Dest $Dir) -Recurse -Force
    }
    Write-Host "Installed $SkillName -> $Dest"
}

if ($All -or $WorkBuddy) {
    Copy-Skill (Join-Path $HOME ".workbuddy-ai\skills")
}

if ($All -or $Agents) {
    Copy-Skill (Join-Path $HOME ".agents\skills")
}

Write-Host ""
Write-Host "Done. Invoke it with:"
Write-Host "  WorkBuddy: /realistic"
Write-Host "  Codex:     `$realistic  (or /skills)"
Write-Host "  opencode:  ask for the 'realistic' skill"
Write-Host "Restart the host if the skill does not appear immediately."
