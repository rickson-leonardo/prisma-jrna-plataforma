"""Tutorial — Estacao 4: Planejamento financeiro e tributario.  python -m sistema.video.roteiro_estacao4 [--forcar]"""

from __future__ import annotations

from sistema.video.comum import Cena, F, Gravacao, card, cartao_abertura, fim, ir_por_menu, saltar

TAG = "Estação 4 · Financeiro e tributário"
NOME = "Tutorial_Estacao4_Planejamento"
P = "#premissas"


def alertas(g: Gravacao) -> None:
    g.destacar(".alerta")
    g.mover(".alerta strong")
    g.na_frase(1)
    t = card(g, "Comparativo de Teses", "teses")
    g.rolar(t)
    g.destacar(t)
    g.mover(f"{t} thead th:nth-child(3)")


def teses(g: Gravacao) -> None:
    t = card(g, "Comparativo de Teses", "teses")
    g.destacar(f"{t} tr.sel")
    g.mover(f"{t} tr.sel .badge.b-ok")
    g.na_frase(1)
    g.destacar(f"{t} tbody tr:nth-child(2)")
    g.mover(f"{t} tbody tr:nth-child(2) td:nth-child(4)")


def em_teses(g: Gravacao) -> None:
    saltar(g, card(g, "Comparativo de Teses", "teses"))


def premissas(g: Gravacao) -> None:
    g.rolar(P)
    g.destacar(f"{P} .legenda", 4)
    g.mover(f"{P} .legenda span:first-child")
    g.na_frase(1)
    g.rolar(f"{P} .vinc", margem=260)
    g.destacar(f"{P} label:has(input[name=capital_social_reais])")
    g.mover(f"{P} .vinc")


def em_premissas(g: Gravacao) -> None:
    saltar(g, f"{P} h4")


def simular(g: Gravacao) -> None:
    g.mover(f"{P} .js-crud-editar", clicar=True)
    g.rolar(f"{P} input[name=prolabore_m1_3_reais]", margem=250)
    g.destacar(f"{P} label:has(input[name=prolabore_m1_3_reais])")
    g.digitar(f"{P} input[name=prolabore_m1_3_reais]", "4500")
    g.page.evaluate("document.activeElement.blur()")
    g.na_frase(1)
    g.limpar()
    g.rolar(f'{P} button[value="rascunho"]', bloco="center")
    g.destacar(f'{P} button[value="rascunho"]', 6)
    g.mover(f'{P} button[value="rascunho"]')
    g.na_frase(1, 5.0)
    g.limpar()
    g.mover(f"{P} .js-crud-bloquear", clicar=True)


def resultados(g: Gravacao) -> None:
    g.rolar(".zona + .grid-kpi", margem=120)
    g.destacar(".zona + .grid-kpi")
    g.mover(".zona + .grid-kpi .kpi:first-child .val")
    g.na_frase(1)
    dre = card(g, "DRE projetada", "dre")
    bp = card(g, "Balanço patrimonial", "bp")
    g.rolar(dre)
    g.destacar(dre)
    g.mover(f"{dre} tr.total td:last-child")
    g.na_frase(2)
    g.destacar(f"{bp} tbody tr:last-child")
    g.mover(f"{bp} tbody tr:last-child .badge")


def em_resultados(g: Gravacao) -> None:
    saltar(g, "#premissas .barra-acoes:last-of-type", margem=500)


def sensibilidade(g: Gravacao) -> None:
    c = card(g, "Cenários estratégicos", "cen")
    s = card(g, "Sensibilidade do VPL", "sens")
    g.rolar(c)
    g.destacar(c)
    g.mover(f"{c} tbody tr:first-child td:first-child")
    g.na_frase(1)
    g.destacar(s)
    g.mover(f"{s} tbody tr:nth-child(3) td:nth-child(4)")
    g.na_frase(2)
    g.rolar("#mensal", margem=160)
    g.destacar("#mensal")
    g.mover("#mensal thead th:nth-child(5)")


def em_sensibilidade(g: Gravacao) -> None:
    saltar(g, card(g, "DRE projetada", "dre"))


def acoes_cenario(g: Gravacao) -> None:
    # Os botoes so aparecem com a edicao habilitada (protecao contra clique acidental)
    g.rolar(f"{P} .crud-ctrl", margem=160)
    g.mover(f"{P} .js-crud-editar", clicar=True)
    sel = f'{P} form[action$="/clonar"]'
    g.rolar(sel, bloco="center")
    g.destacar(f"{P} > .barra-acoes:last-child", 6)
    g.mover(f"{sel} button")
    g.na_frase(1)
    g.limpar()
    g.rolar(f"{P} .crud-ctrl", margem=160)
    g.mover(f"{P} .js-crud-bloquear", clicar=True)


def em_acoes(g: Gravacao) -> None:
    saltar(g, "#mensal", margem=200)


CENAS = [
    Cena("Abertura", [
        F("Neste vídeo você vai aprender a usar a Estação 4: o planejamento financeiro e tributário de 36 meses.",
          "Neste vídeo você vai aprender a usar a Estação 4: o planejamento financeiro e tributário de trinta e seis meses."),
        F("Você define as premissas e o motor contábil calcula Simples Nacional, DRE, fluxo de caixa, balanço e viabilidade."),
    ], preparar=cartao_abertura("Estação 4 — Financeiro e tributário", "Teses do Simples e Fator R, premissas, DRE, balanço, VPL/TIR e sensibilidade"), pausa_final=1.0),
    Cena("Alertas e teses", [
        F("Abra a Estação 4 pelo menu. Os alertas no topo mostram premissas que exigem validação, como a divisão da receita entre CNAEs.",
          "Abra a Estação 4 pelo menu. Os alertas no topo mostram premissas que exigem validação, como a divisão da receita entre os C N A Es."),
        F("A primeira tabela compara as teses tributárias: DAS, Fator R, lucro e VPL de cada cenário."),
    ], acoes=alertas, antes=ir_por_menu("/planejamento", TAG)),
    Cena("Cenário oficial", [
        F("O cenário marcado como oficial é o que alimenta o Plano de Negócios e a planilha do Dossiê 1."),
        F("Compare com os outros: o cenário sem segregação de receitas, por exemplo, paga mais DAS no primeiro ano."),
    ], acoes=teses, rota="/planejamento", tag=TAG, preparar=em_teses),
    Cena("Premissas", [
        F("Nas premissas vale a convenção de papel de trabalho: azul é o que você digita, grafite é o que o motor calcula, verde vem de outro módulo."),
        F("O capital social confere automaticamente com o Quadro de Sócias da Estação 1."),
    ], acoes=premissas, rota="/planejamento", tag=TAG, preparar=em_teses),
    Cena("Simular", [
        F("Para simular, habilite a edição e altere uma premissa, por exemplo o pró-labore dos três primeiros meses."),
        F("“Salvar e recalcular” refaz os 36 meses só deste cenário. Aqui não vamos gravar: travamos o bloco de novo.",
          "Salvar e recalcular refaz os trinta e seis meses só deste cenário. Aqui não vamos gravar: travamos o bloco de novo."),
    ], acoes=simular, rota="/planejamento", tag=TAG, preparar=em_premissas),
    Cena("Resultados", [
        F("Os resultados vêm do motor: pontos de equilíbrio, LTV sobre CAC, payback e o mês de passagem para EPP."),
        F("A DRE projeta os três anos, sempre com os números calculados, nunca digitados."),
        F("No balanço, a linha Check precisa mostrar Conforme zero: ativo igual a passivo mais patrimônio líquido."),
    ], acoes=resultados, rota="/planejamento", tag=TAG, preparar=em_resultados),
    Cena("Cenários e mês a mês", [
        F("Os cenários pessimista, provável e otimista mostram como o resultado muda com clientes e inadimplência."),
        F("A matriz de sensibilidade cruza ticket e inadimplência e mostra o VPL de cada combinação: é o requisito H7."),
        F("Na apuração mensal você acompanha RBT12, Fator R, anexo, alíquota efetiva e DAS, mês a mês."),
    ], acoes=sensibilidade, rota="/planejamento", tag=TAG, preparar=em_sensibilidade),
    Cena("Clonar e tornar oficial", [
        F("Com a edição habilitada aparecem as ações do cenário: Clonar cria uma cópia para testar sem mexer no original."),
        F("Nos cenários que não são oficiais aparece também “Tornar oficial”, que troca o cenário usado nos documentos.",
          "Nos cenários que não são oficiais aparece também o botão Tornar oficial, que troca o cenário usado nos documentos."),
    ], acoes=acoes_cenario, rota="/planejamento", tag=TAG, preparar=em_acoes),
    fim("Resumo da Estação 4", ["Compare as teses tributárias", "Ajuste as premissas em azul e recalcule",
                                "Confira o Check do balanço e promova o cenário oficial"], "Próximo vídeo: Estação 5 — Conformidade, Q1–Q10 e IA", [
        F("Resumindo: compare as teses, ajuste as premissas, confira o balanço e promova o cenário oficial."),
        F("O cenário oficial gera a seção financeira do Plano e a planilha. No próximo vídeo: a Estação 5."),
    ]),
]


def main() -> None:
    import sys

    from sistema.video.motor_video import gravar_por_cenas

    print(gravar_por_cenas(NOME, CENAS, "--forcar" in sys.argv))


if __name__ == "__main__":
    main()
