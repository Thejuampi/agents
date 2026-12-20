# Negative fixtures for verify-pstack.ps1. Each scenario reproduces a real past
# false-PASS: absent/empty canonical root (Astra B3) and a dual-owner adapter
# Paths line that the old substring check let through. Run:
#   pwsh -NoProfile -File skills/setup-pstack/scripts/verify-pstack.tests.ps1
$ErrorActionPreference = 'Continue'
$verify = Join-Path $PSScriptRoot 'verify-pstack.ps1'
# scripts/ -> setup-pstack/ -> skills/ -> repo root
$repoRoot = Split-Path (Split-Path (Split-Path $PSScriptRoot -Parent) -Parent) -Parent
$repoSkills = Join-Path $repoRoot 'skills'
$repoOpencode = Join-Path $repoRoot 'opencode'
$repoAdapter = Join-Path $repoRoot 'adapters\pstack-opencode.md'

$script:failures = 0
function Invoke-Verify {
  param([string[]]$VerifyArgs)
  $output = & pwsh -NoProfile -ExecutionPolicy Bypass -File $verify @VerifyArgs 2>&1 | ForEach-Object { "$_" }
  return @{ Output = ($output -join "`n"); Exit = $LASTEXITCODE }
}
function Assert-Scenario {
  param(
    [string]$Name,
    [string[]]$VerifyArgs,
    [string[]]$MustContain = @(),
    [string[]]$MustNotContain = @(),
    $ExpectFailure = $null
  )
  $r = Invoke-Verify -VerifyArgs $VerifyArgs
  $problems = @()
  if ($null -ne $ExpectFailure) {
    if ($ExpectFailure -and $r.Exit -eq 0) { $problems += 'expected non-zero exit, got 0' }
    if (-not $ExpectFailure -and $r.Exit -ne 0) { $problems += "expected exit 0, got $($r.Exit)" }
  }
  foreach ($needle in $MustContain) {
    if (-not $r.Output.Contains($needle)) { $problems += "missing expected text: $needle" }
  }
  foreach ($needle in $MustNotContain) {
    if ($r.Output.Contains($needle)) { $problems += "found forbidden text: $needle" }
  }
  if ($problems.Count -gt 0) {
    $script:failures++
    Write-Output "FAIL: $Name"
    foreach ($p in $problems) { Write-Output "  - $p" }
    Write-Output $r.Output
  }
  else {
    Write-Output "PASS: $Name"
  }
}

$tmp = Join-Path ([System.IO.Path]::GetTempPath()) ("verify-pstack-tests-" + [guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $tmp -Force | Out-Null
try {
  $absentAgents = Join-Path $tmp 'absent-agents'
  $emptyCanonical = Join-Path $tmp 'empty-canonical'
  New-Item -ItemType Directory -Path $emptyCanonical -Force | Out-Null
  $emptyConfig = Join-Path $tmp 'empty-config'
  New-Item -ItemType Directory -Path $emptyConfig -Force | Out-Null

  # The exact dual-owner Paths line a previous adapter shipped: canonical
  # location + private port + .agents destinations in one prescription.
  $badAdapter = Join-Path $tmp 'bad-adapter.md'
  Set-Content -LiteralPath $badAdapter -Value @(
    '# pstack in OpenCode'
    'The pstack skills for OpenCode live in `~/.config/opencode/skills` (the OpenCode global source) and in `<pstack>/skills` where `<pstack>` is `C:/Users/Juan/.codex/pstack-codex-0.15.51`. Repository skills go in `.agents/skills`; user skills go in `~/.agents/skills` or `~/.config/opencode/skills`.'
  )

  Assert-Scenario -Name 'absent canonical root fails (no empty-set PASS)' `
    -VerifyArgs @('-ConfigRoot', $repoOpencode, '-CanonicalRoot', (Join-Path $tmp 'absent-skills'), '-AgentsRoot', $absentAgents, '-AdapterPath', $repoAdapter) `
    -MustContain @('FAIL [canonical-root]') `
    -MustNotContain @('RESULT: PASS') `
    -ExpectFailure $true

  Assert-Scenario -Name 'empty canonical root fails' `
    -VerifyArgs @('-ConfigRoot', $repoOpencode, '-CanonicalRoot', $emptyCanonical, '-AgentsRoot', $absentAgents, '-AdapterPath', $repoAdapter) `
    -MustContain @('FAIL [canonical-root]') `
    -MustNotContain @('RESULT: PASS') `
    -ExpectFailure $true

  Assert-Scenario -Name 'missing installed skills root fails' `
    -VerifyArgs @('-ConfigRoot', $emptyConfig, '-CanonicalRoot', $repoSkills, '-AgentsRoot', $absentAgents, '-AdapterPath', $repoAdapter) `
    -MustContain @('installed skills root missing', 'FAIL [single-owner]') `
    -MustNotContain @('RESULT: PASS') `
    -ExpectFailure $true

  Assert-Scenario -Name 'dual-owner adapter line fails adapter-path' `
    -VerifyArgs @('-ConfigRoot', $emptyConfig, '-CanonicalRoot', $repoSkills, '-AgentsRoot', $absentAgents, '-AdapterPath', $badAdapter) `
    -MustContain @('FAIL [adapter-path]') `
    -MustNotContain @('PASS [adapter-path]') `
    -ExpectFailure $null

  Assert-Scenario -Name 'repo adapter passes adapter-path' `
    -VerifyArgs @('-ConfigRoot', $emptyConfig, '-CanonicalRoot', $repoSkills, '-AgentsRoot', $absentAgents, '-AdapterPath', $repoAdapter) `
    -MustContain @('PASS [adapter-path]') `
    -MustNotContain @('FAIL [adapter-path]') `
    -ExpectFailure $null
}
finally {
  if (Test-Path -LiteralPath $tmp) { Remove-Item -LiteralPath $tmp -Recurse -Force }
}

if ($script:failures -gt 0) {
  Write-Output "$($script:failures) scenario(s) failed."
  exit 1
}
Write-Output 'All verify-pstack negative fixtures passed.'
exit 0
