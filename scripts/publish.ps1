param(
    [string]$GitHubToken = $env:GITHUB_TOKEN
)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$sourceUrl = "https://ipa.yiheng.run/apps.json"
$fallbackUrl = "https://ipa-source.pages.dev/apps-pages.json"
$fallbackProxyBase = "https://ipa-source.pages.dev/p.ipa?u="

if ($GitHubToken) {
    $env:GITHUB_TOKEN = $GitHubToken
}

python "$PSScriptRoot\update_source.py" --source-url $sourceUrl --output "$root\apps.json"
if ($LASTEXITCODE -ne 0) {
    throw "update_source.py failed with exit code $LASTEXITCODE"
}

python "$PSScriptRoot\update_source.py" --proxy-base $fallbackProxyBase --source-url $fallbackUrl --output "$root\apps-pages.json"
if ($LASTEXITCODE -ne 0) {
    throw "update_source.py failed with exit code $LASTEXITCODE"
}

$json = Get-Content -LiteralPath "$root\apps.json" -Raw | ConvertFrom-Json
$fallbackJson = Get-Content -LiteralPath "$root\apps-pages.json" -Raw | ConvertFrom-Json
Write-Host "Updated $($json.apps.Count) apps."
Write-Host "Source: $sourceUrl"
Write-Host "Fallback: $fallbackUrl"
Write-Host "Fallback apps: $($fallbackJson.apps.Count)"
Write-Host "Open: $root"
