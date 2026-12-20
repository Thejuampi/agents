# Ownership fixture for install/opencode.ps1 (in-repo projection): a local
# skill folder the projector did not generate must survive a re-run untouched,
# and the statechart upstream test corpus must stay out of the projection.
# Runs the real installer against this repo's gitignored .opencode/ output.
#   pwsh -NoProfile -File install/opencode-projection.tests.ps1
$ErrorActionPreference = 'Continue'
$Repo = Split-Path $PSScriptRoot -Parent
$installer = Join-Path $PSScriptRoot 'opencode.ps1'
$fixtureName = 'correct-fixture-' + [guid]::NewGuid().ToString('N').Substring(0, 8)
$dummyDir = Join-Path $Repo ".opencode\skills\$fixtureName"
$dummyFile = Join-Path $dummyDir 'SKILL.md'
$failures = @()

try {
  New-Item -ItemType Directory -Path $dummyDir -Force | Out-Null
  Set-Content -LiteralPath $dummyFile -Value 'local only, not projected by install/opencode.ps1' -Encoding utf8

  $output = & pwsh -NoProfile -ExecutionPolicy Bypass -File $installer -Target . 2>&1 | ForEach-Object { "$_" }
  $code = $LASTEXITCODE
  if ($code -ne 0) { $failures += "installer exited $code" }

  if (-not (Test-Path -LiteralPath $dummyFile)) {
    $failures += 'unknown local skill was deleted by the projection'
  } elseif ((Get-Content -LiteralPath $dummyFile -Raw) -notmatch 'local only') {
    $failures += 'unknown local skill content was modified by the projection'
  } else {
    Write-Output "PASS: unknown local skill '$fixtureName' preserved"
  }

  $corpus = Join-Path $Repo '.opencode\skills\statechart\scripts\test'
  if (Test-Path -LiteralPath $corpus) {
    $failures += 'statechart upstream test corpus leaked into the projection'
  } else {
    Write-Output 'PASS: statechart test corpus excluded from projection'
  }

  foreach ($required in @(
    (Join-Path $Repo '.opencode\skills\PSTACK-LICENSE.txt'),
    (Join-Path $Repo '.opencode\pstack-opencode-adapter.md')
  )) {
    if (Test-Path -LiteralPath $required) {
      Write-Output "PASS: projected $($required.Substring($Repo.Length).TrimStart('\'))"
    } else {
      $failures += "missing projected file: $required"
    }
  }
}
finally {
  if (Test-Path -LiteralPath $dummyDir) { Remove-Item -LiteralPath $dummyDir -Recurse -Force }
}

if ($failures.Count -gt 0) {
  foreach ($f in $failures) { Write-Output "FAIL: $f" }
  exit 1
}
Write-Output 'All opencode projection ownership checks passed.'
exit 0
