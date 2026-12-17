param(
    [string]$Message = "docs: update project records",
    [string]$Remote = "origin",
    [string]$Branch = "main"
)

$ErrorActionPreference = "Stop"

$repo = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $repo

if (-not (Test-Path (Join-Path $repo ".git"))) {
    throw "Not a Git repository: $repo"
}

git diff --check
if ($LASTEXITCODE -ne 0) {
    throw "git diff --check failed"
}

$changes = git status --porcelain
if (-not $changes) {
    Write-Host "No local changes to commit; checking remote status."
} else {
    git add -- CHANGELOG.md README.md reports sync_push.ps1
    $staged = git diff --cached --name-only
    if (-not $staged) {
        Write-Host "No publishable changes found in tracked report files."
        exit 0
    }
    Write-Host "Publishing:"
    $staged
    git commit -m $Message
}

git push $Remote $Branch
if ($LASTEXITCODE -ne 0) {
    throw "git push failed"
}

Write-Host "Synchronized $repo with $Remote/$Branch."
