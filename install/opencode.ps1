param([string]$Target = '.', [switch]$Global)
$ErrorActionPreference = 'Stop'
. "$PSScriptRoot\common.ps1"
$Repo = Get-RepoRoot

function Get-DirManifest {
  param([string]$Root)
  $map = @{}
  if (Test-Path -LiteralPath $Root) {
    $rootNorm = (Normalize-Path -Path (Resolve-Path -LiteralPath $Root).Path)
    Get-ChildItem -LiteralPath $Root -Recurse -File | ForEach-Object {
      $rel = $_.FullName.Substring($rootNorm.Length).TrimStart('\', '/')
      $map[$rel] = (Get-FileHash -LiteralPath $_.FullName -Algorithm SHA256).Hash
    }
  }
  return $map
}

function Test-DirEqual {
  param([string]$A, [string]$B)
  $ma = Get-DirManifest -Root $A
  $mb = Get-DirManifest -Root $B
  if ($ma.Count -ne $mb.Count) { return $false }
  foreach ($k in $ma.Keys) {
    if (-not $mb.ContainsKey($k) -or $mb[$k] -ne $ma[$k]) { return $false }
  }
  return $true
}

function Copy-SkillStaged {
  param([string]$Name, [string]$StageRoot)
  $src = Join-Path $Repo "skills\$Name"
  $stage = Join-Path $StageRoot $Name
  Copy-Item -LiteralPath $src -Destination $stage -Recurse -Force
  # Execution projections never ship upstream test fixtures.
  $testDir = Join-Path $stage 'scripts\test'
  if ($Name -eq 'statechart' -and (Test-Path -LiteralPath $testDir)) {
    Remove-Item -LiteralPath $testDir -Recurse -Force
  }
  return $stage
}

if ($Global) {
  # Personal OpenCode install: skills/ in this repo is the canonical source.
  # Replacement is staged first; a differing destination is backed up, never
  # deleted outright. The live opencode.json/jsonc is never overwritten.
  $cfgRoot = Join-Path $env:USERPROFILE '.config\opencode'
  $skillsDst = Join-Path $cfgRoot 'skills'
  New-Item -ItemType Directory -Path $skillsDst -Force | Out-Null
  $stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
  $stageRoot = Join-Path ([System.IO.Path]::GetTempPath()) ("opencode-skills-" + [guid]::NewGuid().ToString('N'))
  New-Item -ItemType Directory -Path $stageRoot -Force | Out-Null
  try {
    Get-ChildItem (Join-Path $Repo 'skills') -Directory | ForEach-Object {
      $stage = Copy-SkillStaged -Name $_.Name -StageRoot $stageRoot
      $d = Join-Path $skillsDst $_.Name
      if (-not (Test-Path -LiteralPath $d)) {
        Move-Item -LiteralPath $stage -Destination $d -Force
      }
      elseif (Test-DirEqual -A $stage -B $d) {
        Remove-Item -LiteralPath $stage -Recurse -Force
      }
      else {
        $backup = Join-Path $cfgRoot "skills-backup\$stamp\$($_.Name)"
        New-Item -ItemType Directory -Path (Split-Path $backup -Parent) -Force | Out-Null
        Move-Item -LiteralPath $d -Destination $backup -Force
        Move-Item -LiteralPath $stage -Destination $d -Force
        Write-Host "opencode global: backed up differing skill '$($_.Name)' -> $backup"
      }
    }
  }
  finally {
    if (Test-Path -LiteralPath $stageRoot) { Remove-Item -LiteralPath $stageRoot -Recurse -Force }
  }
  Copy-Item (Join-Path $Repo 'skills\PSTACK-LICENSE.txt') (Join-Path $skillsDst 'PSTACK-LICENSE.txt') -Force

  # Adapter the installed skill headers point at.
  $adapterSrc = Join-Path $Repo 'adapters\pstack-opencode.md'
  $adapterDst = Join-Path $cfgRoot 'pstack-opencode-adapter.md'
  if ((Test-Path -LiteralPath $adapterDst) -and ((Get-FileHash $adapterSrc).Hash -ne (Get-FileHash $adapterDst).Hash)) {
    Copy-Item -LiteralPath $adapterDst -Destination "$adapterDst.bak-$stamp" -Force
  }
  Copy-Item -LiteralPath $adapterSrc -Destination $adapterDst -Force

  $agentDstDir = Join-Path $cfgRoot 'agents'
  New-Item -ItemType Directory -Path $agentDstDir -Force | Out-Null
  $agentSrc = Join-Path $Repo 'opencode\agents\poteto-agent.md'
  $agentDst = Join-Path $agentDstDir 'poteto-agent.md'
  if ((Test-Path -LiteralPath $agentDst) -and ((Get-FileHash $agentSrc).Hash -ne (Get-FileHash $agentDst).Hash)) {
    Copy-Item -LiteralPath $agentDst -Destination "$agentDst.bak-$stamp" -Force
  }
  Copy-Item -LiteralPath $agentSrc -Destination $agentDst -Force

  foreach ($name in @('AGENTS.md', 'pstack-models.md')) {
    $s = Join-Path $Repo "opencode\$name"; $d = Join-Path $cfgRoot $name
    if ((Test-Path $d) -and ((Get-FileHash $s).Hash -ne (Get-FileHash $d).Hash)) { Copy-Item $d "$d.bak-$stamp" -Force }
    Copy-Item $s $d -Force
  }
  $cfgSrc = Join-Path $Repo 'opencode\opencode.jsonc'
  $cfgDstJsonc = Join-Path $cfgRoot 'opencode.jsonc'
  $cfgDstJson = Join-Path $cfgRoot 'opencode.json'
  if (-not (Test-Path $cfgDstJsonc) -and -not (Test-Path $cfgDstJson)) {
    Copy-Item $cfgSrc $cfgDstJsonc -Force
    Write-Host "opencode: installed opencode.jsonc template (no live config existed; check provider prerequisites in adapters/opencode.md)"
  }
  else {
    Write-Host "opencode: kept live opencode config (repo copy is a template; merge manually)"
  }
  Write-Host "opencode global: skills + poteto-agent + adapter + AGENTS.md + pstack-models.md -> $cfgRoot"
  Write-Host "opencode: config applies live; run /reload in OpenCode."
  exit 0
}

if ([string]::IsNullOrWhiteSpace($Target) -or $Target -eq '.') {
  $TargetPath = $Repo
}
else {
  $tp = Resolve-Path -LiteralPath $Target -ErrorAction SilentlyContinue
  if ($tp -and ((Normalize-Path -Path $tp.Path) -eq (Normalize-Path -Path $Repo))) {
    $TargetPath = $Repo
  }
  else {
    Write-Error "opencode install is in-repo only (target must be this repo). For other opencode projects, add this repo as a 'reference' (see adapters/opencode.md)."
    exit 1
  }
}

$OcDir = Join-Path $TargetPath '.opencode'
$CmdDir = Join-Path $OcDir 'commands'
New-Item -ItemType Directory -Path $OcDir -Force | Out-Null
New-Item -ItemType Directory -Path $CmdDir -Force | Out-Null

$agents = Get-AgentFiles -Repo $Repo | Sort-Object Name
$commands = Get-CommandFiles -Repo $Repo | Sort-Object Name

# 5.1 (F-7): permission.task identity block, derived from Get-RoleMeta's frozen
# `opencodeTaskPolicy` field — never hand-picked here. Leaf role names are
# discovered from the real agents/*.md set (not a hardcoded literal list), so a
# 10th role added later via the amendment protocol is picked up automatically
# instead of silently omitted. Every entry is explicit allow/deny; no wildcard
# key is used for the orchestrator's own list, removing the load-bearing
# key-ordering fragility a wildcard-first design would have.
$leafRoleNames = @($agents.Name | Where-Object { (Get-RoleMeta -Name $_).opencodeTaskPolicy -eq 'leaf' })

# 5.2 (F-6): model/temperature, derived from Get-RoleMeta's frozen `tier` field.
# Model values reuse this repo's own existing tier-alias convention (the same
# `opus`/`sonnet` strings install/claude.ps1 already emits) rather than a
# literal provider-qualified model id, which this session could not verify
# against OpenCode's exact resolution scheme (no network access from this
# role) — see adapters/opencode.md and plan.v3.md open decision #6.
function Get-OpenCodeModelForTier {
  param([string]$Tier)
  if ($Tier -eq 'Highest') { return 'opus' }
  return 'sonnet'
}
# Explicit list per task 5.2 — analysis/judgment roles get low temperature so
# review output stays deterministic; generation/action roles keep default.
$analysisRoles = @('sensei', 'advisor', 'planner', 'reviewer')
$analysisTemperature = 0.1

$agentObj = [ordered]@{}
foreach ($a in $agents) {
  $desc = Get-AgentDescription -Path $a.Path
  $meta = Get-OpenCodeAgentMeta -Name $a.Name
  $roleMeta = Get-RoleMeta -Name $a.Name

  $perm = [ordered]@{}
  foreach ($k in $meta.permission.Keys) { $perm[$k] = $meta.permission[$k] }
  if ($roleMeta.opencodeTaskPolicy -eq 'orchestrator') {
    $taskAllow = [ordered]@{}
    foreach ($n in $leafRoleNames) { $taskAllow[$n] = 'allow' }
    $perm['task'] = $taskAllow
  }
  else {
    $perm['task'] = [ordered]@{ '*' = 'deny' }
  }

  $entry = [ordered]@{
    description = $desc
    mode        = $meta.mode
    model       = (Get-OpenCodeModelForTier -Tier $roleMeta.tier)
  }
  if ($analysisRoles -contains $a.Name) { $entry['temperature'] = $analysisTemperature }
  $entry['permission'] = $perm
  $entry['prompt'] = "{file:../agents/$($a.Name).md}"
  $agentObj[$a.Name] = $entry
}

$config = [ordered]@{
  '$schema'    = 'https://opencode.ai/config.json'
  agents       = $agentObj
}

$json = $config | ConvertTo-Json -Depth 10
$cfgPath = Join-Path $OcDir 'opencode.json'
if ((Test-Path -LiteralPath $cfgPath) -and -not (Test-Path -LiteralPath "$cfgPath.bak")) {
  Copy-Item -LiteralPath $cfgPath -Destination "$cfgPath.bak"
}
Set-Content -LiteralPath $cfgPath -Value $json -Encoding utf8

$genFiles = @($cfgPath)

foreach ($c in $commands) {
  $agent = Get-CommandAgent -Path $c.Path
  if (-not $agent) { continue }
  $display = Get-DisplayAgentName -Name $agent
  # 5.3: /e2e and /e2e-resume must run as the main agent (identity rule — a
  # nested orchestrator loses context); every other command is a leaf and is
  # safe to run as an OpenCode subtask.
  $isPrimaryContext = ($c.Name -eq 'e2e' -or $c.Name -eq 'e2e-resume')
  $subtaskLine = if ($isPrimaryContext) { '' } else { "subtask: true`n" }
  $body = @'
---
# generated by `make install-opencode`; source: commands/{CMD}.md
description: Run the {DISPLAY}.
agent: {AGENT}
{SUBTASK}---
@commands/{CMD}.md
'@ -replace '\{CMD\}', $c.Name -replace '\{DISPLAY\}', $display -replace '\{AGENT\}', $agent -replace '\{SUBTASK\}', $subtaskLine
  $body = $body + "`n"
  $cpath = Join-Path $CmdDir "$($c.Name).md"
  Set-Content -LiteralPath $cpath -Value $body -Encoding utf8 -NoNewline
  $genFiles += $cpath
}

# Skills projection: only files this projector previously generated (per the
# manifest) are removed; unknown files/directories under .opencode/skills are
# preserved. Canonical skills/ stays the source of truth.
$projSkills = Join-Path $OcDir 'skills'
New-Item -ItemType Directory -Path $projSkills -Force | Out-Null
$prevManifest = @(Read-Manifest -Target $TargetPath | Where-Object { $_.harness -eq 'opencode' })
foreach ($entry in $prevManifest) {
  foreach ($f in @($entry.files)) {
    if ($f -like "$projSkills*" -and (Test-Path -LiteralPath $f)) {
      Remove-Item -LiteralPath $f -Force
      Remove-EmptyParents -Path $f -StopRoot $projSkills
    }
  }
}
$stageRoot = Join-Path ([System.IO.Path]::GetTempPath()) ("opencode-skills-" + [guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $stageRoot -Force | Out-Null
try {
  Get-ChildItem (Join-Path $Repo 'skills') -Directory | ForEach-Object {
    $stage = Copy-SkillStaged -Name $_.Name -StageRoot $stageRoot
    $d = Join-Path $projSkills $_.Name
    New-Item -ItemType Directory -Path $d -Force | Out-Null
    Copy-Item (Join-Path $stage '*') $d -Recurse -Force
    Get-ChildItem $d -Recurse -File | Where-Object { $_.FullName -notlike "$stageRoot*" } | ForEach-Object {
      # Track only files that came from this projection (staged names), so the
      # manifest never claims unknown local files.
      $rel = $_.FullName.Substring((Normalize-Path -Path $d).Length).TrimStart('\', '/')
      if (Test-Path -LiteralPath (Join-Path $stage $rel)) { $genFiles += $_.FullName }
    }
  }
}
finally {
  if (Test-Path -LiteralPath $stageRoot) { Remove-Item -LiteralPath $stageRoot -Recurse -Force }
}
# Distribute the pstack adapter and its license alongside the projection.
$adapterDst = Join-Path $OcDir 'pstack-opencode-adapter.md'
Copy-Item (Join-Path $Repo 'adapters\pstack-opencode.md') $adapterDst -Force
$genFiles += $adapterDst
$licenseDst = Join-Path $projSkills 'PSTACK-LICENSE.txt'
Copy-Item (Join-Path $Repo 'skills\PSTACK-LICENSE.txt') $licenseDst -Force
$genFiles += $licenseDst

Set-ManifestHarness -Target $TargetPath -Harness 'opencode' -Files $genFiles
Write-Host "opencode: $($agents.Count) agents, $($commands.Count) commands -> $OcDir"
Write-Host "opencode: agents reference ../agents/*.md via {file:...}; commands reference @commands/*.md; skills projected to .opencode/skills"
Write-Host "opencode: config applies live; run /reload in OpenCode."
