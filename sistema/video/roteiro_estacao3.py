"""Tutorial — Estacao 3: Legalizacao no DF (RedeSim).  python -m sistema.video.roteiro_estacao3 [--forcar]"""

from __future__ import annotations

from sistema.video.comum import Cena, F, Gravacao, card, cartao_abertura, fim, ir_por_menu, saltar

TAG = "Estação 3 · Legalização DF"
NOME = "Tutorial_Estacao3_Legalizacao_DF"
ET = "#lista-etapas details[data-item]:not([hidden])"


def progresso(g: Gravacao) -> None:
    g.destacar(".progs .prog:first-child", 6)
    g.mover(".progs .prog:first-child .prog-txt")
    g.na_frase(1)
    g.destacar(".progs .prog:nth-child(2)", 6)
    g.mover(".progs .prog:nth-child(2) .prog-txt")


def bpmn(g: Gravacao) -> None:
    fig = card(g, "BPMN do processo", "bpmn")
    g.destacar(fig)
    g.mover(f"{fig} .bpmn-box", dy=0.15)
    g.na_frase(1)
    g.rolar(f"{fig} .bpmn-box", margem=-260)
    g.mover(f"{fig} .bpmn-box", dx=0.83, dy=0.62)
    g.destacar(None)


def etapa_nire(g: Gravacao) -> None:
    g.page.fill('[data-filtra="lista-etapas"] [data-busca]', "NIRE")
    saltar(g, '[data-filtra="lista-etapas"]')


def etapas(g: Gravacao) -> None:
    g.destacar('[data-filtra="lista-etapas"]', 4)
    g.mover('[data-filtra="lista-etapas"] [data-busca]')
    g.na_frase(1)
    g.limpar()
    g.mover(f"{ET} > summary", clicar=True)
    g.esperar(0.4)
    g.rolar(f"{ET} label:has(input[name=orgao])", margem=150)
    g.destacar(f"{ET} label:has(input[name=orgao])")
    g.mover(f"{ET} input[name=orgao]")
    g.na_frase(2)
    g.rolar(f"{ET} label:has(textarea[name=saida_doc])", margem=200)
    g.destacar(f"{ET} label:has(textarea[name=saida_doc])")
    g.mover(f"{ET} textarea[name=saida_doc]", dy=0.3)
    g.na_frase(3)
    g.destacar(f"{ET} label:has(textarea[name=regra_retorno_exigencia])")
    g.mover(f"{ET} textarea[name=regra_retorno_exigencia]", dy=0.3)


def etapa_aberta(g: Gravacao) -> None:
    etapa_nire(g)
    g.page.locator(f"{ET} > summary").first.click()
    saltar(g, f"{ET} label:has(select[name=classificacao_risco])", margem=260)


def risco_editar(g: Gravacao) -> None:
    g.destacar(f"{ET} label:has(select[name=classificacao_risco])")
    g.mover(f"{ET} select[name=classificacao_risco]")
    g.na_frase(1)
    g.destacar(f"{ET} label:has(select[name=status])")
    g.mover(f"{ET} select[name=status]")
    g.na_frase(2)
    g.limpar()
    g.mover(f"{ET} .js-crud-editar", clicar=True)
    g.destacar(f"{ET} label:has(select[name=raia_responsavel])")
    g.mover(f"{ET} select[name=raia_responsavel]")
    g.na_frase(2, 4.5)
    g.limpar()
    g.mover(f"{ET} .js-crud-bloquear", clicar=True)


CENAS = [
    Cena("Abertura", [
        F("Neste vídeo você vai aprender a usar a Estação 3: o fluxo de abertura do escritório no Distrito Federal."),
        F("Aqui ficam as etapas da RedeSim, da viabilidade ao registro no C R C, e o diagrama BPMN gerado automaticamente.",
          "Aqui ficam as etapas da RedeSim, da viabilidade ao registro no C R C, e o diagrama B P M N gerado automaticamente."),
    ], preparar=cartao_abertura("Estação 3 — Legalização no Distrito Federal", "Workflow RedeSim, órgãos do DF, prazos, evidências e BPMN"), pausa_final=1.0),
    Cena("Menu e progresso", [
        F("Abra a Estação 3 pelo menu. A primeira barra mede quantas etapas você já revisou e homologou."),
        F("A segunda mostra o andamento real do processo: quantas etapas já foram concluídas."),
    ], acoes=progresso, antes=ir_por_menu("/legalizacao", TAG)),
    Cena("Diagrama BPMN", [
        F("À esquerda, o diagrama BPMN é desenhado a partir das etapas cadastradas no banco, em três raias: sócias, escritório e órgãos públicos."),
        F("O losango é o gateway de risco do licenciamento: baixo risco segue direto; alto risco passa pela etapa tracejada, que não se aplica ao escritório.",
          "O losango é a decisão de risco do licenciamento: baixo risco segue direto; alto risco passa pela etapa tracejada, que não se aplica ao escritório."),
    ], acoes=bpmn, rota="/legalizacao", tag=TAG),
    Cena("Etapas", [
        F("À direita estão as etapas. A busca encontra qualquer uma, por exemplo a do NIRE na JUCIS-DF.",
          "À direita estão as etapas. A busca encontra qualquer uma, por exemplo a do Nire, na Jucis D F."),
        F("Cada etapa registra o órgão responsável e a norma que o rege, com o link oficial e a data da consulta."),
        F("O documento gerado em uma etapa é o insumo obrigatório da seguinte: essa é a cadeia de evidências."),
        F("Em exigência, registre o que fazer e como o processo volta ao fluxo."),
    ], acoes=etapas, rota="/legalizacao", tag=TAG, preparar=etapa_nire),
    Cena("Risco e edição", [
        F("A classificação de risco no RLE define se a licença sai automática ou se exige vistoria prévia."),
        F("A situação da execução acompanha o processo real: a iniciar, em andamento, concluída ou em exigência."),
        F("Com a edição habilitada, mudar a raia ou a ordem e salvar redesenha o diagrama na hora."),
    ], acoes=risco_editar, rota="/legalizacao", tag=TAG, preparar=etapa_aberta),
    fim("Resumo da Estação 3", ["Revise órgão, link oficial e data de cada etapa", "Garanta a cadeia de evidências entre etapas",
                                "Homologue: o BPMN e o PDF 05 saem do banco"], "Próximo vídeo: Estação 4 — Financeiro e tributário", [
        F("Resumindo: confira órgão, prazo e evidência de cada etapa, e homologue."),
        F("As etapas geram o PDF do fluxo de abertura, com o BPMN em uma única página. No próximo vídeo: a Estação 4.",
          "As etapas geram o P D F do fluxo de abertura, com o diagrama em uma única página. No próximo vídeo: a Estação 4."),
    ]),
]


def main() -> None:
    import sys

    from sistema.video.motor_video import gravar_por_cenas

    print(gravar_por_cenas(NOME, CENAS, "--forcar" in sys.argv))


if __name__ == "__main__":
    main()
