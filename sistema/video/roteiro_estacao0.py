"""Tutorial — Estacao 0: Painel da Contadora.  python -m sistema.video.roteiro_estacao0 [--forcar]"""

from __future__ import annotations

from sistema.video.comum import Cena, F, Gravacao, card, cartao_abertura, fim, saltar

TAG = "Estação 0 · Painel da Contadora"
NOME = "Tutorial_Estacao0_Painel"


def visao(g: Gravacao) -> None:
    g.destacar(".topbar")
    g.mover(".topbar h2")
    g.na_frase(1)
    g.destacar("details.guia > summary", 4)
    g.mover("details.guia > summary", clicar=True)


def kpis(g: Gravacao) -> None:
    g.destacar(".grid-kpi")
    g.mover(".grid-kpi .kpi:nth-child(2) .val")
    g.na_frase(1)
    g.destacar(".grid-kpi .kpi:nth-child(3)")
    g.mover(".grid-kpi .kpi:nth-child(3) .val")
    g.na_frase(2)
    g.destacar(".grid-kpi .kpi:nth-child(6)")
    g.mover(".grid-kpi .kpi:nth-child(6) .val")


def alertas(g: Gravacao) -> None:
    sel = card(g, "Alertas de coerência", "alertas")
    g.rolar(sel)
    g.destacar(".alerta .badge", 4)
    g.mover(".alerta .badge")
    g.na_frase(1)
    g.destacar(".alerta")
    g.mover(".alerta strong")
    g.na_frase(2)
    g.destacar(".alerta a.btn", 4)
    g.mover(".alerta a.btn")


def em_alertas(g: Gravacao) -> None:
    saltar(g, card(g, "Alertas de coerência", "alertas"))


def ir_registro(g: Gravacao) -> None:
    with g.page.expect_navigation(wait_until="networkidle"):
        g.mover(".alerta a.btn", clicar=True)
    g.page.mouse.move(*g.mouse)
    g.tag("Estação 4 · aberta pelo atalho do alerta")


def registro(g: Gravacao) -> None:
    g.rolar("tr.sel", bloco="center")  # a ancora deixa a linha sob a barra fixa do modo consulta
    g.destacar("tr.sel")
    g.mover("tr.sel a")


def quarentena(g: Gravacao) -> None:
    q = card(g, "Quarentena e homologação", "quar")
    g.rolar(q)
    g.destacar(q)
    g.mover(f"{q} tbody tr:first-child td:last-child")
    g.na_frase(1)
    p = card(g, "Placar de conformidade", "placar")
    g.destacar(p)
    g.mover(f"{p} tbody tr:first-child td:last-child")


def revalidar(g: Gravacao) -> None:
    g.rolar("body", margem=0)
    g.destacar('form[action="/auditoria/revalidar"]', 6)
    g.mover('form[action="/auditoria/revalidar"] button')


CENAS = [
    Cena("Abertura", [
        F("Neste vídeo você vai conhecer o Painel da Contadora, a primeira tela da plataforma."),
        F("Ele resume o cenário financeiro oficial e aponta tudo o que ainda precisa da sua atenção."),
    ], preparar=cartao_abertura("Estação 0 — Painel da Contadora", "Cenário oficial, radar de coerência, quarentena e placar das matrizes"), pausa_final=1.0),
    Cena("Visão geral", [
        F("O Painel abre sempre que você entra no sistema e reúne as duas camadas: a operação contábil e a sustentação do Dossiê 1."),
        F("Como em todas as telas, “Como usar esta estação” explica o que fazer aqui.", "Como em todas as telas, o botão Como usar esta estação explica o que fazer aqui."),
    ], acoes=visao, tag=TAG),
    Cena("Indicadores", [
        F("Os cartões mostram os números do cenário oficial, calculados pelo motor contábil: receita, DAS, lucro, VPL e TIR."),
        F("O DAS vem acompanhado do Fator R: abaixo de 28%, parte da receita cai no Anexo V do Simples.",
          "O DAS vem acompanhado do Fator R: abaixo de vinte e oito por cento, parte da receita cai no Anexo cinco do Simples."),
        F("O Check do balanço precisa ser sempre zero: é a prova de que ativo é igual a passivo mais patrimônio líquido."),
    ], acoes=kpis, tag=TAG),
    Cena("Radar de coerência", [
        F("O radar compara os módulos entre si e aponta contradições, como uma premissa que ainda não foi validada."),
        F("Cada alerta traz a severidade escrita, a explicação e a ação recomendada."),
        F("O botão “Ir ao registro” leva direto ao item que gerou o alerta.", "O botão Ir ao registro leva direto ao item que gerou o alerta."),
    ], acoes=alertas, tag=TAG),
    Cena("Atalho do alerta", [
        F("Aqui, a Estação 4 abriu com o cenário de origem do alerta já destacado em azul."),
        F("Depois de corrigir, volte ao Painel para conferir se o alerta sumiu."),
    ], acoes=registro, antes=ir_registro, preparar=em_alertas, tag=TAG),
    Cena("Quarentena e placar", [
        F("A tabela de quarentena mostra, por módulo, quantos registros já foram homologados e quantos ainda estão pendentes."),
        F("O placar das quatro matrizes começa em zero e só sobe quando você avalia cada critério na Estação 5."),
    ], acoes=quarentena, tag=TAG),
    Cena("Reexecutar auditoria", [
        F("Sempre que mudar algo importante, clique em “Reexecutar auditoria cruzada” para atualizar todos os alertas.",
          "Sempre que mudar algo importante, clique em Reexecutar auditoria cruzada para atualizar todos os alertas."),
    ], acoes=revalidar, tag=TAG),
    fim("Resumo do Painel", ["Confira os indicadores do cenário oficial", "Resolva os alertas pelo atalho “Ir ao registro”",
                             "Acompanhe a quarentena e o placar"], "Próximo vídeo: Estação 1 — Cadastro, QSA e RT", [
        F("Resumindo: confira os indicadores, resolva os alertas pelo atalho e acompanhe a quarentena."),
    ]),
]


def main() -> None:
    import sys

    from sistema.video.motor_video import gravar_por_cenas

    print(gravar_por_cenas(NOME, CENAS, "--forcar" in sys.argv))


if __name__ == "__main__":
    main()
