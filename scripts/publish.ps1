param(
    [string]$GitHubToken = $env:GITHUB_TOKEN
)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$sourceUrl = "https://ipa.yiheng.run/apps.json"

if ($GitHubToken) {
    $env:GITHUB_TOKEN = $GitHubToken
}

python "$PSScriptRoot\update_source.py" --source-url $sourceUrl --output "$root\apps.json"
if ($LASTEXITCODE -ne 0) {
    throw "update_source.py failed with exit code $LASTEXITCODE"
}

$json = Get-Content -LiteralPath "$root\apps.json" -Raw | ConvertFrom-Json
Write-Host "Updated $($json.apps.Count) apps."
Write-Host "Source: $sourceUrl"
Write-Host "Open: $root"
