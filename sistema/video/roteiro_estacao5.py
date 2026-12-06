"""Tutorial — Estacao 5: Conformidade (200 criterios), Q1-Q10 e Diario de IA.  python -m sistema.video.roteiro_estacao5 [--forcar]"""

from __future__ import annotations

from sistema.video.comum import Cena, F, Gravacao, cartao_abertura, fim, ir_por_menu, saltar

TAG = "Estação 5 · Conformidade, Q1–Q10 e IA"
NOME = "Tutorial_Estacao5_Sustentacao"
CR = '[data-v="crit"]'
Q = "#lista-consultas details[data-item]"
IA = "#diario-ia details[data-item]"


def placar(g: Gravacao) -> None:
    g.destacar(".grid-kpi")
    g.mover(".grid-kpi .kpi:first-child .val")
    g.na_frase(1)
    g.rolar("#criterios .tabs", margem=200)
    g.destacar("#criterios .tabs", 4)
    g.mover("#criterios .tabs a:nth-child(2)")
    g.esperar(0.5)
    g.mover("#criterios .tabs a:last-child")
    g.na_frase(2)
    g.destacar('[data-filtra="lista-criterios"]', 4)
    g.mover('[data-filtra="lista-criterios"] .chip[data-st="pendente_revisao"]')


def marcar_criterio_com_critica(g: Gravacao) -> None:
    g.page.evaluate("""() => { const it = [...document.querySelectorAll('#lista-criterios details[data-item]')]
                                    .find(d => d.querySelector('.ref-at')); if (it) it.setAttribute('data-v', 'crit'); }""")


def em_criterio(g: Gravacao) -> None:
    marcar_criterio_com_critica(g)
    saltar(g, CR, margem=160)


def criterio(g: Gravacao) -> None:
    g.mover(f"{CR} > summary", clicar=True)
    g.destacar(f"{CR} > summary")
    g.na_frase(1)
    g.destacar(f"{CR} .ref-at")
    g.mover(f"{CR} .ref-at")
    g.na_frase(2)
    g.limpar()
    g.mover(f"{CR} .js-crud-editar", clicar=True)
    g.page.locator(f"{CR} select[name=nota]").select_option("3")
    g.destacar(f"{CR} label:has(select[name=nota])")
    g.mover(f"{CR} select[name=nota]")
    g.digitar(f"{CR} input[name=referencia_localizacao]", "Plano de Negócios, seção 4.1")
    g.destacar(f"{CR} label:has(input[name=referencia_localizacao])")
    g.na_frase(3)
    g.limpar()
    g.mover(f'{CR} button[value="homologar"]')
    g.destacar(f"{CR} .barra-acoes", 4)
    g.na_frase(3, 5.0)
    g.limpar()
    g.mover(f"{CR} .js-crud-bloquear", clicar=True)


def consultas(g: Gravacao) -> None:
    g.rolar("#consultas")
    g.mover(f"{Q} > summary", clicar=True)
    g.destacar(f"{Q} > summary")
    g.na_frase(1)
    g.rolar(f"{Q} label:has(input[name=data_acesso])", margem=220)
    g.destacar(f"{Q} label:has(input[name=data_acesso])")
    g.mover(f"{Q} input[name=data_acesso]")
    g.na_frase(2)
    g.limpar()
    g.page.locator(f"{Q} > summary").first.click()
    g.rolar("#consultas .tabela-wrap", margem=160)
    g.destacar("#consultas .tabela-wrap")
    g.mover("#consultas .tabela-wrap tbody tr:first-child td:nth-child(3)")


def em_consultas(g: Gravacao) -> None:
    saltar(g, "#criterios .tabs", margem=200)


def diario(g: Gravacao) -> None:
    g.rolar("#diario-ia")
    g.mover(f"{IA} > summary", clicar=True)
    g.destacar(f"{IA} > summary")
    g.na_frase(1)
    g.rolar(f"{IA} label:has(textarea[name=revisao_humana])", margem=260)
    g.destacar(f"{IA} label:has(textarea[name=revisao_humana])")
    g.mover(f"{IA} textarea[name=revisao_humana]", dy=0.3)


def em_diario(g: Gravacao) -> None:
    saltar(g, "#consultas .tabela-wrap", margem=160)


CENAS = [
    Cena("Abertura", [
        F("Neste vídeo você vai aprender a usar a Estação 5: a sustentação técnica do Dossiê 1."),
        F("Aqui você avalia os 200 critérios das matrizes, registra as questões normativas e o diário de uso de IA.",
          "Aqui você avalia os duzentos critérios das matrizes, registra as questões normativas e o diário de uso de I A."),
    ], preparar=cartao_abertura("Estação 5 — Conformidade, Q1–Q10 e IA", "Matriz IABP com 200 critérios, consultas normativas e diário de uso de IA"), pausa_final=1.0),
    Cena("Placar e filtros", [
        F("Abra a Estação 5 pelo menu. Cada cartão mostra a nota de uma matriz, que começa em zero e só sobe quando você avalia os critérios."),
        F("As abas trocam a matriz: Plano de Negócios, Contrato Social, MoU e Fluxo de Abertura.",
          "As abas trocam a matriz: Plano de Negócios, Contrato Social, Memorando e Fluxo de Abertura."),
        F("Os filtros rápidos mostram só o que ainda falta homologar."),
    ], acoes=placar, antes=ir_por_menu("/sustentacao", TAG)),
    Cena("Avaliar um critério", [
        F("Ao abrir um critério, você vê o código, o bloco e a nota que a banca deu na primeira entrega."),
        F("A crítica literal da banca fica em destaque, para você saber exatamente o que precisa ser corrigido."),
        F("Dê a nota de zero a quatro e informe onde o critério é atendido nos documentos."),
        F("Com a justificativa de sustentação preenchida, “Homologar avaliação” recalcula o placar na hora. Aqui, travamos sem gravar.",
          "Com a justificativa de sustentação preenchida, Homologar avaliação recalcula o placar na hora. Aqui, travamos o bloco sem gravar."),
    ], acoes=criterio, rota="/sustentacao", tag=TAG, preparar=em_criterio),
    Cena("Q1 a Q10", [
        F("As consultas normativas, de Q1 a Q10, guardam a resposta com as suas palavras, a norma, o link oficial e a data de acesso."),
        F("A banca exige datas de acesso diferentes para cada fonte consultada."),
        F("Logo abaixo, o quadro de decisões preliminares liga cada consulta a uma decisão do escritório."),
    ], acoes=consultas, rota="/sustentacao", tag=TAG, preparar=em_consultas),
    Cena("Diário de IA", [
        F("No Diário de IA, cada uso de inteligência artificial registra a ferramenta, a finalidade e a fonte oficial conferida."),
        F("A revisão humana é obrigatória: sem ela, o registro não pode ser homologado."),
    ], acoes=diario, rota="/sustentacao", tag=TAG, preparar=em_diario),
    fim("Resumo da Estação 5", ["Avalie e justifique os critérios das matrizes", "Revise Q1–Q10 com norma, link e data",
                                "Documente cada uso de IA com revisão humana"], "Próximo vídeo: Estação 6 — Emissão dos documentos", [
        F("Resumindo: avalie os critérios, revise as consultas e documente o uso de IA com revisão humana.",
          "Resumindo: avalie os critérios, revise as consultas, e documente o uso de I A com revisão humana."),
        F("Esses registros geram a Pesquisa, a Declaração de IA e o Índice do Dossiê. No próximo vídeo: a Estação 6.",
          "Esses registros geram a Pesquisa, a Declaração de I A e o Índice do Dossiê. No próximo vídeo: a Estação 6."),
    ]),
]


def main() -> None:
    import sys

    from sistema.video.motor_video import gravar_por_cenas

    print(gravar_por_cenas(NOME, CENAS, "--forcar" in sys.argv))


if __name__ == "__main__":
    main()
