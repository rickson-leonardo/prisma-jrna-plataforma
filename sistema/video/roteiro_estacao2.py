"""Tutorial — Estacao 2: Contrato Social e MoU.  python -m sistema.video.roteiro_estacao2 [--forcar]"""

from __future__ import annotations

from sistema.video.comum import Cena, F, Gravacao, cartao_abertura, fim, ir_por_menu, saltar

TAG = "Estação 2 · Contrato Social e MoU"
NOME = "Tutorial_Estacao2_Contrato_MoU"
CL = "#lista-clausulas details[data-item]:not([hidden])"


def menu(g: Gravacao) -> None:
    g.destacar(".progs")
    g.mover(".progs .prog:first-child .prog-txt")
    g.na_frase(1)
    g.destacar("#modo-bar", 4)
    g.mover("#modo-badge")


def abas_busca(g: Gravacao) -> None:
    g.rolar(".tabs")
    g.destacar(".tabs", 4)
    g.mover(".tabs a:nth-child(2)")
    g.esperar(0.6)
    g.mover(".tabs a:nth-child(3)")
    g.na_frase(1)
    g.destacar('[data-filtra="lista-clausulas"]', 4)
    g.digitar('[data-filtra="lista-clausulas"] [data-busca]', "Cl. 18")
    g.limpar()


def clausula_18(g: Gravacao) -> None:
    g.page.fill('[data-filtra="lista-clausulas"] [data-busca]', "Cl. 18")
    saltar(g, ".tabs")


def abrir_clausula(g: Gravacao) -> None:
    g.mover(f"{CL} > summary", clicar=True)
    g.esperar(0.5)
    g.rolar(f"{CL} .compare", margem=110)
    g.destacar(f"{CL} .compare")
    g.mover(f"{CL} .compare .ref-at")
    g.na_frase(1)
    g.destacar(f"{CL} label:has(select[name=metodo_haveres])")
    g.mover(f"{CL} select[name=metodo_haveres]")
    g.na_frase(2)
    g.destacar(f"{CL} label:has(select[name=quorum_tipo])")
    g.mover(f"{CL} select[name=quorum_tipo]")


def clausula_aberta(g: Gravacao) -> None:
    clausula_18(g)
    g.page.locator(f"{CL} > summary").first.click()
    saltar(g, f"{CL} .crud-ctrl", margem=140)


def editar(g: Gravacao) -> None:
    g.mover(f"{CL} .js-crud-editar", clicar=True)
    g.destacar(f"{CL} .crud-ctrl", 4)
    g.na_frase(1)
    g.rolar(f"{CL} textarea[name=regra_texto]", margem=160)
    g.destacar(f"{CL} label:has(textarea[name=regra_texto])")
    g.mover(f"{CL} textarea[name=regra_texto]", dy=0.3)
    g.na_frase(2)
    g.destacar(f"{CL} label.check:has(input[name=aplica_contrato])", 4)
    g.mover(f"{CL} label.check:has(input[name=aplica_contrato])")
    g.na_frase(3)
    g.limpar()
    g.digitar(f"{CL} input[name=justificativa_contadora]", "")
    g.mover(f'{CL} button[value="homologar"]', clicar=True)
    g.destacar(f"{CL} label:has(input[name=justificativa_contadora])")
    g.esperar(2.5)
    g.limpar()
    g.mover(f"{CL} .js-crud-bloquear", clicar=True)


def nova(g: Gravacao) -> None:
    ult = "#lista-clausulas > details.item:last-child"
    g.rolar(ult, bloco="center")
    g.mover(f"{ult} > summary", clicar=True)
    g.destacar(ult)
    g.mover(f"{ult} .js-crud-editar")


def no_fim_da_lista(g: Gravacao) -> None:
    saltar(g, "#lista-clausulas > details.item:last-child", margem=300)


CENAS = [
    Cena("Abertura", [
        F("Neste vídeo você vai aprender a usar a Estação 2: o Contrato Social e o Memorando de Entendimentos, o MoU.",
          "Neste vídeo você vai aprender a usar a Estação 2: o Contrato Social e o Memorando de Entendimentos entre as sócias."),
        F("Aqui você redige as cláusulas e o sistema confere se os dois instrumentos dizem a mesma coisa."),
    ], preparar=cartao_abertura("Estação 2 — Contrato Social e MoU", "Cláusulas, comparação com a v1 e detecção de conflitos entre os instrumentos"), pausa_final=1.0),
    Cena("Menu e progresso", [
        F("Abra a Estação 2 pelo menu. As barras mostram quantas cláusulas do Contrato e do MoU já foram homologadas.",
          "Abra a Estação 2 pelo menu. As barras mostram quantas cláusulas do Contrato e do Memorando já foram homologadas."),
        F("A tela abre em Modo Consulta, com os campos travados contra alterações acidentais."),
    ], acoes=menu, antes=ir_por_menu("/instrumentos", TAG)),
    Cena("Abas e busca", [
        F("As abas separam as cláusulas do Contrato Social, do MoU e as que ainda não foram homologadas.",
          "As abas separam as cláusulas do Contrato Social, do Memorando e as que ainda não foram homologadas."),
        F("A busca encontra qualquer cláusula por palavra ou código, como a cláusula 18, de apuração de haveres."),
    ], acoes=abas_busca, rota="/instrumentos", tag=TAG),
    Cena("Comparar e conferir", [
        F("Ao abrir a cláusula, você vê lado a lado o texto da primeira entrega e o apontamento da banca."),
        F("O critério de apuração de haveres precisa ser o mesmo no Contrato e no MoU; se divergir, o Painel acusa conflito crítico.",
          "O critério de apuração de haveres precisa ser o mesmo no Contrato e no Memorando. Se divergir, o Painel acusa um conflito crítico."),
        F("E numa sociedade meio a meio, maioria simples não desempata: use unanimidade com uma regra de desempate."),
    ], acoes=abrir_clausula, rota="/instrumentos", tag=TAG, preparar=clausula_18),
    Cena("Editar a redação", [
        F("Para alterar, clique em “Habilitar edição”. Só esta cláusula é destravada.", "Para alterar, clique em Habilitar edição. Só esta cláusula é destravada."),
        F("A redação aceita negrito e listas, e sai justificada no PDF do Contrato."),
        F("Marque em qual instrumento a cláusula vale: Contrato Social, MoU ou ambos.", "Marque em qual instrumento a cláusula vale: Contrato Social, Memorando, ou ambos."),
        F("Para homologar, a justificativa técnica é obrigatória. Neste vídeo não gravamos nada e travamos o bloco de novo."),
    ], acoes=editar, rota="/instrumentos", tag=TAG, preparar=clausula_aberta),
    Cena("Nova cláusula", [
        F("No fim da lista, “Inserir nova cláusula” cria uma cláusula que já nasce pendente de revisão.",
          "No fim da lista, Inserir nova cláusula cria uma cláusula que já nasce pendente de revisão."),
    ], acoes=nova, rota="/instrumentos", tag=TAG, preparar=no_fim_da_lista),
    fim("Resumo da Estação 2", ["Compare a v1 com o apontamento da banca", "Alinhe haveres, quórum e alçada entre Contrato e MoU",
                                "Justifique e homologue cada cláusula"], "Próximo vídeo: Estação 3 — Legalização no DF", [
        F("Resumindo: compare com a primeira entrega, alinhe os dois instrumentos e homologue cada cláusula com justificativa."),
        F("Essas cláusulas geram os PDFs do Contrato Social e do MoU. No próximo vídeo: a Estação 3.",
          "Essas cláusulas geram os PDFs do Contrato Social e do Memorando. No próximo vídeo: a Estação 3."),
    ]),
]


def main() -> None:
    import sys

    from sistema.video.motor_video import gravar_por_cenas

    print(gravar_por_cenas(NOME, CENAS, "--forcar" in sys.argv))


if __name__ == "__main__":
    main()
