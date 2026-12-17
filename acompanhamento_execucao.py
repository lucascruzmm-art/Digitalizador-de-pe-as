"""Acompanha o processo atual nas quatro tabelas sem tomar foco do SAJ/browser."""
import re

def codigo(v):return re.sub(r'\D','',str(v)) or str(v)

def acompanhar(app):
    if not app.executando:
        app._linha_acompanhada=None;return
    atual=app.parar.processo_atual()
    if atual is None:return
    modo=app.modo_execucao()
    atributo,dados={'minutar':('min_tabela','min_dados'),'relacionamento':('rel_tabela','rel_dados'),'desdobramento':('des_tabela','des_dados')}.get(modo,('tabela',None))
    tree=getattr(app,atributo,None)
    if tree is None:return
    if dados is None:ids=[str(atual[0])]
    else:ids=[str(r['linha']) for r in getattr(app,dados,()) if codigo(r['processo'])==codigo(atual[1])]
    ids=[i for i in ids if tree.exists(i)]
    if not ids:return
    chave=(modo,tuple(ids))
    if getattr(app,'_linha_acompanhada',None)==chave and tuple(tree.selection())==tuple(ids):return
    tree.selection_set(ids);tree.focus(ids[0]);tree.see(ids[0])
    # focus(iid) só define o item: não usar focus_set/focus_force, pois a
    # automação precisa manter o foco no SAJ ou no navegador.
    app._linha_acompanhada=chave

    def reposicionar():
        if app.executando and getattr(app,'_linha_acompanhada',None)==chave and tree.winfo_exists() and tree.exists(ids[0]):
            tree.see(ids[0])
    # No Windows, yview e a geometria podem ser aplicados apenas no idle.
    tree.after_idle(reposicionar)
