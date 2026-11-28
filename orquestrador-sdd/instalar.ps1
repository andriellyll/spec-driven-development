<#
.SYNOPSIS
  Instala o orquestrador /sdd (skill + subagentes + templates) em um projeto ou globalmente.

.EXAMPLE
  .\instalar.ps1                       # instala em ..\biblioteca
  .\instalar.ps1 -Destino C:\meu\repo  # instala em outro projeto
  .\instalar.ps1 -Global               # instala em ~\.claude (todos os projetos)
#>
param(
    [string]$Destino = (Join-Path $PSScriptRoot "..\biblioteca"),
    [switch]$Global
)

$origem = Join-Path $PSScriptRoot ".claude"
$alvo = if ($Global) { Join-Path $env:USERPROFILE ".claude" } else { Join-Path (Resolve-Path $Destino) ".claude" }

New-Item -ItemType Directory -Force (Join-Path $alvo "skills") | Out-Null
New-Item -ItemType Directory -Force (Join-Path $alvo "agents") | Out-Null

Copy-Item -Recurse -Force (Join-Path $origem "skills\sdd") (Join-Path $alvo "skills")
Copy-Item -Force (Join-Path $origem "agents\sdd-*.md") (Join-Path $alvo "agents")

# Permissões só para projetos (não mexe no settings global) e só se ainda não existir.
$settings = Join-Path $alvo "settings.json"
if (-not $Global -and -not (Test-Path $settings)) {
    Copy-Item (Join-Path $origem "settings.json") $settings
}

Write-Host "Orquestrador /sdd instalado em $alvo"
Write-Host "Abra o Claude Code no projeto e rode:  /sdd <sua demanda>"
