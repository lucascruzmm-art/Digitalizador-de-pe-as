"""Barra horizontal reservada e colunas legíveis em todas as tabelas do integrado."""
from tkinter import ttk


def garantir(tree):
    if not tree.winfo_exists():return
    for nome in ('#0',)+tuple(tree['columns']):tree.column(nome,stretch=False)
    barra=getattr(tree,'_barra_horizontal_integrada',None)
    if barra is None or not barra.winfo_exists():
        barras=[w for w in tree.master.winfo_children() if isinstance(w,ttk.Scrollbar) and str(w.cget('orient'))=='horizontal']
        barra=barras[0] if len(barras)==1 else ttk.Scrollbar(tree.master,orient='horizontal',command=tree.xview)
        tree._barra_horizontal_integrada=barra
    barra.configure(command=tree.xview)
    tree.configure(xscrollcommand=barra.set)
    info=tree.grid_info()
    if info:
        linha=int(info.get('row',0))+int(info.get('rowspan',1))
        barra.grid(row=linha,column=int(info.get('column',0)),columnspan=int(info.get('columnspan',1)),sticky='ew')
        tree.master.rowconfigure(linha,minsize=max(18,barra.winfo_reqheight()),weight=0)
    elif tree.winfo_manager()=='pack':
        barra.pack(side='bottom',fill='x',before=tree)
    return barra


def instalar(app):
    def visitar(w):
        if isinstance(w,ttk.Treeview):garantir(w)
        for filho in w.winfo_children():visitar(filho)
    visitar(app.root)
    if getattr(app.root,'_rolagem_tabelas_instalada',False):return
    app.root._rolagem_tabelas_instalada=True
    def mapeada(event):
        if isinstance(event.widget,ttk.Treeview):garantir(event.widget)
    app.root.bind_all('<Map>',mapeada,add='+')
