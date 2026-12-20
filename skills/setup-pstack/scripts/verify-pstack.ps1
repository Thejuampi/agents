param(
  [string]$ConfigRoot = "$env:USERPROFILE\.config\opencode",
  [string]$AgentsRoot = "$env:USERPROFILE\.agents\skills",
  [string]$CanonicalRoot = "$env:USERPROFILE\.codex\pstack-codex-0.15.51\skills",
  [string]$AdapterPath = "$env:USERPROFILE\.codex\pstack-codex-0.15.51\docs\harness\opencode.md"
)
$ErrorActionPreference = 'Continue'
$fails = @()
function Fail($check, $where, $fix) {
  $script:fails += "[$check] $where -> $fix"
  Write-Output "FAIL [$check] $where -> $fix"
}
function Get-FrontmatterLines($path) {
  if (-not (Test-Path $path)) { return @() }
  $lines = Get-Content $path
  if ($lines.Count -eq 0 -or $lines[0].Trim() -ne '---') { return @() }
  $out = @()
  for ($i = 1; $i -lt $lines.Count; $i++) {
    if ($lines[$i].Trim() -eq '---') { break }
    $out += $lines[$i]
  }
  return $out
}
function Get-InvocationFields($path) {
  $fm = Get-FrontmatterLines $path
  $sel = $fm | Where-Object { $_ -match 'disable-model-invocation|opencode/autoinvoke|^\s*metadata:' } | ForEach-Object { $_.Trim() }
  return ($sel -join ' | ')
}

$skillsRoot = Join-Path $ConfigRoot "skills"
$canonicalNames = @(Get-ChildItem $CanonicalRoot -Directory -ErrorAction SilentlyContinue | Select-Object -ExpandProperty Name)
Write-Output "canonical pstack skills: $($canonicalNames.Count)"

# 1. Single owner: installed in ConfigRoot/skills, absent from shared .agents
$missing = @($canonicalNames | Where-Object { -not (Test-Path (Join-Path $skillsRoot "$_\SKILL.md")) })
if ($missing.Count -gt 0) {
  Fail "single-owner" "$($missing.Count) skills missing under $skillsRoot (first: $($missing[0..([Math]::Min(4,$missing.Count-1))] -join ', '))" "copy the canonical skill folders into ~/.config/opencode/skills"
} else { Write-Output "PASS [single-owner] all canonical skills present in $skillsRoot" }
$dual = @($canonicalNames | Where-Object { Test-Path (Join-Path $AgentsRoot $_) })
if ($dual.Count -gt 0) {
  Fail "single-owner" "also present in shared $AgentsRoot`: $($dual -join ', ')" "delete the ~/.agents/skills copies; ~/.config/opencode/skills is the only OpenCode source"
} else { Write-Output "PASS [single-owner] no pstack copies in $AgentsRoot" }

# 2. Headers must point at the OpenCode adapter, not Codex
$headerBad = @()
if (Test-Path $skillsRoot) {
  Get-ChildItem $skillsRoot -Directory | ForEach-Object {
    $f = Join-Path $_.FullName "SKILL.md"
    if (Test-Path $f) {
      $head = (Get-Content $f -TotalCount 15) -join "`n"
      if ($head -match 'docs/harness/codex\.md' -or $head -match '\[Codex adapter\]') { $headerBad += $f }
    }
  }
}
if ($headerBad.Count -gt 0) {
  Fail "adapter-header" "$($headerBad.Count) files (first: $($headerBad[0]))" "point the header at docs/harness/opencode.md (OpenCode adapter)"
} else { Write-Output "PASS [adapter-header] no Codex-adapter headers in installed skills" }

# 3. Invocation frontmatter must match canonical (no autoinvoke overrides)
$invBad = @()
foreach ($name in $canonicalNames) {
  $inst = Join-Path $skillsRoot "$name\SKILL.md"
  $canon = Join-Path $CanonicalRoot "$name\SKILL.md"
  if ((Test-Path $inst) -and (Test-Path $canon)) {
    $a = Get-InvocationFields $canon
    $b = Get-InvocationFields $inst
    if ($a -ne $b) { $invBad += "$name (canonical=[$a] installed=[$b])" }
  }
}
if ($invBad.Count -gt 0) {
  Fail "invocation-fields" "$($invBad[0])" "restore canonical invocation fields (preserve disable-model-invocation); invoke skills as @<id>, never override autoinvoke or shim a slash command"
} else { Write-Output "PASS [invocation-fields] frontmatter invocation fields match canonical" }

# 4. No command shims named after skills
$cmdRoot = Join-Path $ConfigRoot "commands"
$shims = @()
if (Test-Path $cmdRoot) {
  $shims = @(Get-ChildItem $cmdRoot -Filter "*.md" | Where-Object { $canonicalNames -contains $_.BaseName } | Select-Object -ExpandProperty FullName)
}
if ($shims.Count -gt 0) {
  Fail "command-shim" "$($shims -join ', ')" "delete the shim file; the slash menu lists commands and skills are invoked as @<id>"
} else { Write-Output "PASS [command-shim] no skill-named command shims" }

# 5. Adapter must prescribe the single owner location
if (Test-Path $AdapterPath) {
  $adapter = Get-Content $AdapterPath -Raw
  if ($adapter -match 'skills live in `~/.agents/skills`') {
    Fail "adapter-path" $AdapterPath "change Paths to prescribe ~/.config/opencode/skills as the OpenCode pstack location"
  } elseif ($adapter -notmatch '~/.config/opencode/skills') {
    Fail "adapter-path" $AdapterPath "state ~/.config/opencode/skills as the OpenCode pstack location"
  } else { Write-Output "PASS [adapter-path] adapter prescribes ~/.config/opencode/skills" }
} else {
  Fail "adapter-path" $AdapterPath "adapter file missing; restore docs/harness/opencode.md in the pstack port"
}

# 6. pstack-models.md format (setup-pstack defaults:3 shape)
$modelsPath = Join-Path $ConfigRoot "pstack-models.md"
if (-not (Test-Path $modelsPath)) {
  Fail "models-format" $modelsPath "run setup-pstack for OpenCode (writes ~/.config/opencode/pstack-models.md)"
} else {
  $text = Get-Content $modelsPath -Raw
  $lines = Get-Content $modelsPath
  $dashRoles = @($lines | Where-Object { $_ -match '^-\s+[a-z]' })
  if ($dashRoles.Count -gt 0) {
    Fail "models-format" "$modelsPath has $($dashRoles.Count) dash-prefixed role lines" "rewrite role lines as plain 'role: model' lines (defaults: 3 shape)"
  }
  $required = @('feature, refactoring','bug-fix','perf-issue','hillclimb','judgment and prose','arena runners','arena cross-judge pool','swarm workers','interrogate reviewers')
  $missingRoles = @($required | Where-Object { $text -notmatch ("(?m)^" + [regex]::Escape($_) + ":") })
  if ($missingRoles.Count -gt 0) {
    Fail "models-format" "missing role lines: $($missingRoles -join ', ')" "add every defaults: 3 role line to pstack-models.md"
  }
  if ($dashRoles.Count -eq 0 -and $missingRoles.Count -eq 0) { Write-Output "PASS [models-format] plain role lines, all defaults: 3 roles present" }
}

# 7. Execution reachability (separate from install correctness)
Write-Output "--- execution (not an install failure) ---"
$cfgPath = Join-Path $ConfigRoot "opencode.jsonc"
$modelsText = if (Test-Path $modelsPath) { Get-Content $modelsPath -Raw } else { "" }
if ((Test-Path $cfgPath) -and ($modelsText -match 'inkling-local/')) {
  $cfg = Get-Content $cfgPath -Raw
  $m = [regex]::Match($cfg, 'http://(127\.0\.0\.1|localhost):(\d+)')
  if ($m.Success) {
    $hostName = $m.Groups[1].Value; $port = [int]$m.Groups[2].Value
    $client = New-Object System.Net.Sockets.TcpClient
    try {
      $async = $client.BeginConnect($hostName, $port, $null, $null)
      $ok = $async.AsyncWaitHandle.WaitOne(2000)
      if ($ok -and $client.Connected) {
        Write-Output "EXECUTION OK: configured local provider reachable at ${hostName}:${port}"
      } else {
        Write-Output "EXECUTION PENDING: configured local provider unreachable at ${hostName}:${port}; configuration written, execution pending (start the provider, then smoke-test one subagent on the configured model)"
      }
    } catch {
      Write-Output "EXECUTION PENDING: cannot reach ${hostName}:${port} ($($_.Exception.Message))"
    } finally { $client.Close() }
  } else { Write-Output "EXECUTION SKIPPED: no local baseURL found in $cfgPath" }
} else {
  Write-Output "EXECUTION SKIPPED: no local-provider model in pstack-models.md or no config at $cfgPath"
}

Write-Output ""
if ($fails.Count -gt 0) {
  Write-Output "RESULT: FAIL ($($fails.Count) install failures)"
  exit 1
}
Write-Output "RESULT: PASS (install checks)"
exit 0
