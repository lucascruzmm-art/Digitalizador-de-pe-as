"""Erros do site antes do envio; nunca autoriza repetir salvamento/protocolo."""
from relacionamento_bancario.sisbajud_core import PAINEIS_AVISO,_erro_aviso,_cor_aviso
class ErroSisbajud(RuntimeError):pass
class ReuNaoParte(ErroSisbajud):pass
def conferir(page):
    for painel in page.locator(PAINEIS_AVISO).all():
        if not painel.is_visible():continue
        texto=painel.inner_text().strip()
        if texto and _cor_aviso(painel)=='vermelho' and _erro_aviso(texto) is not None:
            from .grade import norm
            if 'nao e parte do processo' in norm(texto):raise ReuNaoParte(texto)
            raise ErroSisbajud(texto)
