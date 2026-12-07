#!/usr/bin/env bash
# Roda o validador (Gemini, via agy-run) lote a lote, em segundo plano. Só lê PDFs e o CSV; escreve só relatórios.
# Pula o lote cujo relatório já termina com "## FIM". Pode ser interrompido e retomado.
# Uso (de plataforma/): bash docs/revisao_d3_sql/validacao/rodar_validador.sh [pasta]   (sem pasta = todos os lotes; "." = raiz)
set -u
PLAT="$(cd "$(dirname "$0")/../../.." && pwd)"
D4="$PLAT/../D4"
VAL="docs/revisao_d3_sql/validacao"
[ -f "$PLAT/$VAL/banco_registros.csv" ] || { echo "Falta $VAL/banco_registros.csv (exportação do banco)."; exit 1; }

lotes=(".")
for d in "$D4"/Goiania_PDFs_individuais/*/ "$D4"/Individuais_*/*/; do
  [ -d "$d" ] && lotes+=("$(realpath --relative-to="$D4" "$d")")
done

[ $# -ge 1 ] && lotes=("$1")
for pasta in "${lotes[@]}"; do
  nome="$(echo "$pasta" | sed 's|^\.$|raiz|; s|/|__|g')"
  rel="$VAL/relatorios/$nome.md"
  mkdir -p "$PLAT/$VAL/relatorios"
  if [ -f "$PLAT/$rel" ] && grep -q '^## FIM' "$PLAT/$rel"; then echo "[pula] $pasta"; continue; fi
  echo "[$(date +%H:%M)] lote $pasta -> $rel"
  agy-run -C "$PLAT" -y -m gemini-4-neon-high -f gemini-4-neon-medium -t 3600 \
"Read the file $VAL/INSTRUCOES_VALIDADOR.md. Follow it exactly.
PASTA = $pasta
Report file = $rel
If the report file exists, continue after its last progress line.
Do not change any other file. Do not run git commands.
At the end, print one line: LOTE <PASTA> FINDINGS=<number of table rows>." \
    > "$PLAT/$VAL/relatorios/$nome.log" 2>&1
  echo "[$(date +%H:%M)] fim $pasta (exit $?): $(tail -n 1 "$PLAT/$VAL/relatorios/$nome.log")"
done
echo "VALIDADOR CONCLUIDO"
