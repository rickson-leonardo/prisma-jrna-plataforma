# Cria (ou recria) a caixa de areia do D4: copia fiel dos esquemas erp, auditoria e acervo do Supabase
# num banco LOCAL separado (lab_d4_caixa). Nunca escreve no Supabase: so le (pg_dump).
#
# Uso (PowerShell, na pasta plataforma):
#   powershell -ExecutionPolicy Bypass -File docs\planos_d4\caixa_areia\criar_caixa.ps1            # cria se nao existir
#   powershell -ExecutionPolicy Bypass -File docs\planos_d4\caixa_areia\criar_caixa.ps1 -Recriar   # apaga e recria (teste de fogo)
#
# Origem: $env:SUPABASE_DB_URL; se vazio, o script pede a URL (entrada oculta, nao gravada em disco).
# Destino: usuario/senha/porta do DATABASE_URL local em plataforma\.env; banco lab_d4_caixa.
# Saida: plataforma\.env.d4 com D4_CAIXA_URL (ignorado pelo git) e caixa_areia\ultima_criacao.txt.
param([switch]$Recriar)
$ErrorActionPreference = 'Stop'
$bin  = 'C:\Program Files\PostgreSQL\17\bin'
$plat = (Resolve-Path (Join-Path $PSScriptRoot '..\..\..')).Path
$caixa = 'lab_d4_caixa'

function Ler-Url([string]$arquivo, [string]$chave) {
  foreach ($l in Get-Content $arquivo) {
    if ($l -match "^\s*$chave\s*=\s*(.+)$") { return $Matches[1].Trim().Trim('"').Trim("'") }
  }
  return $null
}

# 1. Origem (Supabase). O Vercel guarda DATABASE_URL como sensivel e nao devolve o valor; por isso a URL e colada uma vez.
$src = $env:SUPABASE_DB_URL
if (-not $src) {
  Write-Host 'Cole a connection string do Supabase (Dashboard > Connect > Session pooler, com a senha). Ela nao aparece na tela nem e gravada.'
  $sec = Read-Host -AsSecureString 'SUPABASE_DB_URL'
  $src = [Runtime.InteropServices.Marshal]::PtrToStringAuto([Runtime.InteropServices.Marshal]::SecureStringToBSTR($sec))
}
if (-not $src) { throw 'Sem URL do Supabase.' }
if ($src -match '@(localhost|127\.0\.0\.1)') { throw 'A origem precisa ser o Supabase, nao o banco local.' }

# 2. Destino (Postgres local)
$loc = [uri](Ler-Url (Join-Path $plat '.env') 'DATABASE_URL')
if ($loc.Host -notin @('localhost', '127.0.0.1')) { throw 'O DATABASE_URL de plataforma\.env deve ser local.' }
$luser, $lpass = $loc.UserInfo.Split(':', 2)
$lpass = [uri]::UnescapeDataString($lpass)
$lport = if ($loc.Port -gt 0) { $loc.Port } else { 5432 }
$env:PGPASSWORD = $lpass
$env:PGCLIENTENCODING = 'UTF8'
$psqlBase = @('-h', 'localhost', '-p', "$lport", '-U', $luser)

$existe = (& "$bin\psql.exe" @psqlBase -d postgres -tAc "SELECT 1 FROM pg_database WHERE datname='$caixa'") -eq '1'
if ($existe -and -not $Recriar) { Write-Host "A caixa $caixa ja existe. Use -Recriar para apagar e copiar de novo."; exit 0 }

# 3. Dump do Supabase (somente leitura)
$dump = Join-Path $env:TEMP ("d4_caixa_" + (Get-Date -Format 'yyyyMMdd_HHmmss') + '.dump')
Write-Host 'Copiando do Supabase (pg_dump)...'
& "$bin\pg_dump.exe" "--dbname=$src" -Fc --no-owner --no-privileges -n erp -n auditoria -n acervo -f $dump
if ($LASTEXITCODE -ne 0) { throw 'pg_dump falhou.' }

# 4. Banco local novo
if ($existe) { & "$bin\psql.exe" @psqlBase -d postgres -c "DROP DATABASE $caixa WITH (FORCE)" | Out-Null }
& "$bin\psql.exe" @psqlBase -d postgres -c "CREATE DATABASE $caixa" | Out-Null
$prep = @"
CREATE SCHEMA IF NOT EXISTS extensions;
CREATE EXTENSION IF NOT EXISTS pgcrypto WITH SCHEMA extensions;
CREATE EXTENSION IF NOT EXISTS "uuid-ossp" WITH SCHEMA extensions;
ALTER DATABASE $caixa SET search_path = public, extensions;
"@
$prep | & "$bin\psql.exe" @psqlBase -d $caixa -q | Out-Null

Write-Host 'Restaurando na caixa local (pg_restore)...'
$logRestore = Join-Path $env:TEMP 'd4_caixa_restore.log'
$sqlBruto = "$dump.sql"; $sqlLimpo = "$dump.limpo.sql"
# O Supabase grava a opcao de coluna pg_attver, que o Postgres comum nao aceita: converter para SQL e remover essas linhas.
& "$bin\pg_restore.exe" --no-owner --no-privileges -f $sqlBruto $dump
python -c "import sys; o=open(sys.argv[2],'w',encoding='utf-8',newline=''); [o.write(l) for l in open(sys.argv[1],encoding='utf-8',newline='') if 'SET (pg_attver=' not in l]; o.close()" $sqlBruto $sqlLimpo
$ErrorActionPreference = 'Continue'
cmd /c "`"$bin\psql.exe`" -h localhost -p $lport -U $luser -d $caixa -q -f `"$sqlLimpo`" > `"$logRestore`" 2>&1"
$ErrorActionPreference = 'Stop'
$restoreLog = Get-Content $logRestore
$erros = ($restoreLog | Select-String 'ERRO|ERROR').Count
Remove-Item $sqlBruto, $sqlLimpo -Force
Remove-Item $dump -Force

# 5. Arquivo de conexao da caixa (gitignored por .env*)
$u = "postgresql://${luser}:$([uri]::EscapeDataString($lpass))@localhost:$lport/$caixa"
Set-Content -Path (Join-Path $plat '.env.d4') -Value "D4_CAIXA_URL=$u" -Encoding ascii

# 6. Conferencia: impressao digital das tabelas centrais do D4
$q = "SELECT string_agg(t||'='||(xpath('/row/h/text()', query_to_xml(format('select md5(coalesce(string_agg((to_jsonb(x) - ''criado_em'' - ''atualizado_em'')::text, ''|'' order by x.id),'''')) h from erp.%I x', t), false, true, '')))[1]::text, ' ' ORDER BY t) FROM unnest(ARRAY['lancamento','partida','movimento_bancario','documento_fiscal','documento_fiscal_item','pessoa']) t"
$hash = & "$bin\psql.exe" @psqlBase -d $caixa -tAc $q
$cont = & "$bin\psql.exe" @psqlBase -d $caixa -tAc "SELECT (SELECT count(*) FROM erp.lancamento)||' lancamentos, '||(SELECT count(*) FROM erp.movimento_bancario)||' movimentos, '||(SELECT count(*) FROM erp.documento_fiscal)||' documentos fiscais, '||(SELECT count(*) FROM erp.documento_secao)||' secoes'"
$info = @("Caixa de areia D4 criada em $(Get-Date -Format 'yyyy-MM-dd HH:mm') a partir do Supabase.", "Erros do pg_restore: $erros", "Contagens: $cont", "Hashes: $hash")
Set-Content -Path (Join-Path $PSScriptRoot 'ultima_criacao.txt') -Value $info -Encoding utf8
$info | ForEach-Object { Write-Host $_ }
if ($erros -gt 0) { $restoreLog | Select-String 'ERRO|ERROR' | Select-Object -First 15 | ForEach-Object { Write-Host $_ } }
