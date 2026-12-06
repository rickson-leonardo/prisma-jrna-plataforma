"""Ensaio rapido dos roteiros: executa todas as cenas sem gravar, sem narracao e sem esperas,
e lista seletores que nao existem na tela. Uso: python -m sistema.video.ensaio [0 2 3 ...]"""

from __future__ import annotations

import importlib
import sys
import traceback

from sistema.video.motor_video import Gravacao, iniciar_servidor


class Ensaio(Gravacao):
    def __init__(self, page, base: str) -> None:
        super().__init__(page, base)
        self.problemas: list[str] = []
        self.cena = ""

    def esperar(self, s: float) -> None:  # sem esperas
        self.page.wait_for_timeout(30)

    def na_frase(self, i: int, atraso: float = 0.0) -> None:
        if i >= len(self._cena.frases):
            self.problemas.append(f"{self.cena}: na_frase({i}) mas a cena tem {len(self._cena.frases)} frases")

    def _existe(self, sel: str | None, onde: str) -> None:
        if sel and not self.page.evaluate("s => !!document.querySelector(s)", sel):
            self.problemas.append(f"{self.cena}: {onde} sem alvo -> {sel}")

    def rolar(self, sel: str, bloco: str = "start", margem: int = 70) -> None:
        self._existe(sel, "rolar")
        super().rolar(sel, bloco, margem)

    def destacar(self, sel: str | None, pad: int = 6) -> None:
        self._existe(sel, "destacar")
        super().destacar(sel, pad)

    def mover(self, sel: str, clicar: bool = False, passos: int = 28, dx: float = 0.5, dy: float = 0.5) -> None:
        if self.page.locator(sel).count() == 0:
            self.problemas.append(f"{self.cena}: mover sem alvo -> {sel}")
            return
        super().mover(sel, clicar, 1, dx, dy)

    def digitar(self, sel: str, texto: str, limpar: bool = True) -> None:
        if self.page.locator(sel).count() == 0:
            self.problemas.append(f"{self.cena}: digitar sem alvo -> {sel}")
            return
        self.mover(sel, clicar=True)
        self.page.locator(sel).first.fill(texto)

    def executar(self, c) -> None:
        self.cena = c.titulo
        self._cena = c
        self._cena_ini = self.agora()
        c.offsets = [0.0] * len(c.frases)
        for fn in (c.antes, c.acoes, c.depois):
            if fn:
                fn(self)


def ensaiar(modulos: list[str]) -> int:
    from playwright.sync_api import sync_playwright

    from sistema.video.motor_video import OVERLAY_JS

    base, parar = iniciar_servidor()
    total = 0
    try:
        with sync_playwright() as pw:
            nav = pw.chromium.launch(channel="msedge")
            for nome in modulos:
                mod = importlib.import_module(f"sistema.video.{nome}")
                for c in mod.CENAS:
                    ctx = nav.new_context(viewport={"width": 1600, "height": 900})
                    ctx.add_init_script(OVERLAY_JS)
                    ctx.route("**/*", lambda r: r.abort() if r.request.method == "POST" else r.continue_())
                    page = ctx.new_page()
                    page.set_default_timeout(5000)
                    g = Ensaio(page, base)
                    try:
                        g.abrir(c.rota)
                        if c.tag:
                            g.tag(c.tag)
                        if c.preparar:
                            g.cena = c.titulo
                            c.preparar(g)
                        g.executar(c)
                    except Exception as exc:  # noqa: BLE001
                        g.problemas.append(f"{c.titulo}: ERRO {type(exc).__name__}: {str(exc).splitlines()[0][:160]}")
                        traceback.print_exc(limit=1)
                    for pb in g.problemas:
                        print(f"[{nome}] {pb}")
                    total += len(g.problemas)
                    ctx.close()
                print(f"[{nome}] ensaio concluído")
            nav.close()
    finally:
        parar()
    return total


if __name__ == "__main__":
    alvos = [f"roteiro_estacao{n}" for n in (sys.argv[1:] or ["0", "2", "3", "4", "5", "6"])]
    n = ensaiar(alvos)
    print("PROBLEMAS:", n)
    sys.exit(1 if n else 0)
