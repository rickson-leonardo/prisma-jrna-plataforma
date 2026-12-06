"""Tutorial — Estacao 6: Emissao dos documentos do Dossie 1.  python -m sistema.video.roteiro_estacao6 [--forcar]"""

from __future__ import annotations

from sistema.video.comum import Cena, F, Gravacao, cartao_abertura, fim, ir_por_menu, saltar

TAG = "Estação 6 · Emissão dos documentos"
NOME = "Tutorial_Estacao6_Emissao"
SEC = "#lista-secoes details[data-item]:not([hidden])"


def quarentena(g: Gravacao) -> None:
    g.destacar("#quarentena .alerta")
    g.mover("#quarentena .alerta strong")
    g.na_frase(1)
    g.rolar("#quarentena table", margem=160)
    g.destacar("#quarentena table")
    g.mover("#quarentena table tbody tr:first-child a")


def pacote(g: Gravacao) -> None:
    g.rolar("#pacote")
    g.destacar("#pacote table")
    g.mover("#pacote tbody tr:first-child td:first-child strong")
    g.na_frase(1)
    g.destacar("#pacote tbody tr:first-child td:nth-child(4)")
    g.mover("#pacote tbody tr:first-child td:nth-child(4) .badge")
    g.na_frase(2)
    g.limpar()
    g.rolar("body", margem=0)
    g.destacar('.topbar form[action="/emissao/emitir"]', 6)
    g.mover('.topbar form[action="/emissao/emitir"] button')


def em_pacote(g: Gravacao) -> None:
    saltar(g, "#pacote")


def baixar(g: Gravacao) -> None:
    g.destacar('#pacote a[href$="pacote.zip"]', 4)
    g.mover('#pacote a[href$="pacote.zip"]')
    g.na_frase(1)
    g.destacar("#pacote tbody tr:first-child .acoes")
    g.mover("#pacote tbody tr:first-child .acoes a:nth-of-type(2)")


def em_secoes(g: Gravacao) -> None:
    g.page.fill('[data-filtra="lista-secoes"] [data-busca]', "S03")  # secao do Canvas no Plano
    saltar(g, "#secoes")


def secoes(g: Gravacao) -> None:
    g.destacar("#secoes .progs", 4)
    g.mover("#secoes .prog-txt")
    g.na_frase(1)
    g.limpar()
    g.mover(f"{SEC} > summary", clicar=True)
    g.esperar(0.4)
    g.mover(f"{SEC} .js-crud-editar", clicar=True)
    g.rolar(f"{SEC} textarea[name=conteudo_md]", margem=180)
    g.destacar(f"{SEC} label:has(textarea[name=conteudo_md])")
    g.mover(f"{SEC} textarea[name=conteudo_md]", dy=0.25)
    g.na_frase(1, 4.0)
    g.limpar()
    g.mover(f"{SEC} .js-crud-bloquear", clicar=True)


CENAS = [
    Cena("Abertura", [
        F("Neste vídeo você vai aprender a usar a Estação 6: a emissão dos documentos oficiais do Dossiê 1."),
        F("Os oito PDFs e a planilha são gerados direto do banco, no padrão visual da PRISMA JRNA.",
          "Os oito P D Fs e a planilha são gerados direto do banco, no padrão visual da Prisma J R N A."),
    ], preparar=cartao_abertura("Estação 6 — Emissão dos documentos", "Governança da quarentena, pacote em PDF e XLSX e textos narrativos"), pausa_final=1.0),
    Cena("Governança", [
        F("Abra a Estação 6 pelo menu. Primeiro, veja quantos registros ainda estão em quarentena."),
        F("Dá para emitir uma prévia mesmo assim, mas cada PDF sai com aviso de governança. O link “Abrir estação” leva direto ao que falta revisar.",
          "Dá para emitir uma prévia mesmo assim, mas cada P D F sai com aviso de governança. O link Abrir estação leva direto ao que falta revisar."),
    ], acoes=quarentena, antes=ir_por_menu("/emissao", TAG)),
    Cena("Pacote", [
        F("O pacote tem os oito documentos do Dossiê 1 e a planilha financeira editável."),
        F("A verificação editorial confere as fontes, a capa sem rodapé e se não há páginas quase vazias."),
        F("O botão “Emitir pacote completo” lê o banco e gera tudo em cerca de vinte segundos.",
          "O botão Emitir pacote completo lê o banco e gera tudo em cerca de vinte segundos."),
    ], acoes=pacote, rota="/emissao", tag=TAG, preparar=em_pacote),
    Cena("Baixar e prévia", [
        F("Depois, baixe tudo em um arquivo zip, ou um documento de cada vez."),
        F("A prévia abre o documento no navegador, e “Emitir só este” refaz apenas aquele PDF.",
          "A prévia abre o documento no navegador, e Emitir só este refaz apenas aquele P D F."),
    ], acoes=baixar, rota="/emissao", tag=TAG, preparar=em_pacote),
    Cena("Textos dos documentos", [
        F("Os textos narrativos, como o Canvas, o mercado e os riscos do Plano, ficam aqui, editáveis e em quarentena."),
        F("Use marcadores como VPL entre chaves duplas: o número entra vivo, calculado pelo motor, no PDF.",
          "Use marcadores como V P L entre chaves duplas: o número entra vivo, calculado pelo motor, no P D F."),
    ], acoes=secoes, rota="/emissao", tag=TAG, preparar=em_secoes),
    fim("Resumo da Estação 6", ["Zere a quarentena ou emita como prévia", "Revise os textos narrativos",
                                "Emita, confira a verificação e baixe o pacote"], "Fim da série: você conhece todas as estações", [
        F("Resumindo: confira a quarentena, revise os textos, emita e baixe o pacote."),
        F("Com isso, você conhece todas as estações da plataforma."),
    ]),
]


def main() -> None:
    import sys

    from sistema.video.motor_video import gravar_por_cenas

    print(gravar_por_cenas(NOME, CENAS, "--forcar" in sys.argv))


if __name__ == "__main__":
    main()
