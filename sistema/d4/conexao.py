"""Conexao com a caixa de areia do D4 (banco local lab_d4_caixa). Nunca com o Supabase.

A URL vem de D4_CAIXA_URL (ambiente) ou de plataforma/.env.d4, criado por
docs/planos_d4/caixa_areia/criar_caixa.ps1. Em worktrees do dispatch-queue o .env.d4
e procurado tambem no repositorio principal (git common dir).
"""

from __future__ import annotations

import os
import subprocess
from pathlib import Path
from urllib.parse import urlparse

import psycopg2
from psycopg2.extras import RealDictCursor

BANCO_CAIXA = "lab_d4_caixa"
HOSTS_LOCAIS = {"localhost", "127.0.0.1", "::1"}
_PLATAFORMA = Path(__file__).resolve().parents[2]


def _candidatos_env() -> list[Path]:
    caminhos = [_PLATAFORMA / ".env.d4"]
    try:
        comum = subprocess.run(
            ["git", "rev-parse", "--git-common-dir"], cwd=_PLATAFORMA,
            capture_output=True, text=True, check=True,
        ).stdout.strip()
        caminhos.append((_PLATAFORMA / comum).resolve().parent / ".env.d4")
    except (OSError, subprocess.CalledProcessError):
        pass
    return caminhos


def url_caixa() -> str:
    url = os.environ.get("D4_CAIXA_URL", "").strip()
    if not url:
        for env in _candidatos_env():
            if env.exists():
                for linha in env.read_text(encoding="utf-8").splitlines():
                    if linha.startswith("D4_CAIXA_URL="):
                        url = linha.split("=", 1)[1].strip()
                        break
            if url:
                break
    if not url:
        raise RuntimeError("Caixa de areia nao configurada: rode docs/planos_d4/caixa_areia/criar_caixa.ps1")
    validar_url_caixa(url)
    return url


def validar_url_caixa(url: str) -> None:
    """Recusa qualquer banco que nao seja a caixa local. Protege o Supabase (producao)."""
    u = urlparse(url)
    if (u.hostname or "") not in HOSTS_LOCAIS or u.path.lstrip("/") != BANCO_CAIXA:
        raise RuntimeError(
            f"Conexao recusada: o D4 so usa o banco local {BANCO_CAIXA}. "
            "O Supabase e producao e so recebe SQL aplicado pela usuaria."
        )


def conectar_caixa():
    """Conexao psycopg2 com cursor dict para a caixa de areia."""
    return psycopg2.connect(url_caixa(), cursor_factory=RealDictCursor)
