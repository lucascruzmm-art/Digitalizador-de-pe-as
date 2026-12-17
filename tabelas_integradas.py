"""Seleção por intervalos e edição comuns às tabelas do integrado."""
from relacionamento_bancario.edicao import EditorTabela

def selecionar(tree,iid,state=0,caixa=False):
    ids=list(tree.get_children());ancora=getattr(tree,'_ancora_integrada',None)
    if iid not in ids:return
    if state&5 and ancora in ids and tree.selection():
        a,b=sorted((ids.index(ancora),ids.index(iid)))
        if state&4:tree.selection_add(ids[a:b+1])
        else:tree.selection_set(ids[a:b+1])
    elif caixa or state&4:
        if iid in tree.selection():tree.selection_remove(iid)
        else:tree.selection_add(iid)
        tree._ancora_integrada=iid
    else:
        tree.selection_set(iid);tree._ancora_integrada=iid
    tree.focus(iid)

class SelecaoTabela:
    def __init__(self,app,tree,editor=None,abrir=None,salvar=None):
        self.app=app;self.tree=tree;self.editor=editor;self.abrir=abrir;self.salvar=salvar;self.pendente=None;self.estados={}
        tree.configure(show='tree headings',selectmode='extended');tree.column('#0',width=32,minwidth=32,stretch=False)
        tree.heading('#0',command=self.todos)
        tree.bind('<Button-1>',self.clique)
        tree.bind('<Control-a>',lambda e:self.todos());tree.bind('<Control-A>',lambda e:self.todos())
        tree.bind('<<TreeviewSelect>>',lambda e:app.root.after_idle(self.desenhar),add='+')
        self.desenhar()
    def todos(self):
        if self.app.executando:return 'break'
        ids=self.tree.get_children()
        if len(self.tree.selection())==len(ids):self.tree.selection_remove(ids)
        else:self.tree.selection_set(ids)
        self.desenhar();return 'break'
    def desenhar(self):
        if not self.tree.winfo_exists():return
        escolhidos=set(self.tree.selection());ids=self.tree.get_children()
        for iid in ids:
            ativo=iid in escolhidos
            if self.estados.get(iid)!=ativo:
                self.tree.item(iid,image=self.app.icone('box_checked' if ativo else 'box','#0876dc' if ativo else '#a1afc2',17));self.estados[iid]=ativo
        self.estados={i:self.estados[i] for i in ids}
        self.tree.heading('#0',image=self.app.icone('box_checked' if ids and len(escolhidos)==len(ids) else 'box','#7189a4',17))
    def clique(self,event):
        if self.app.executando:return 'break'
        if self.pendente is not None:self.app.root.after_cancel(self.pendente);self.pendente=None
        if self.editor:self.editor.salvar()
        if self.salvar and not self.salvar():return 'break'
        tree=self.tree;iid=tree.identify_row(event.y);col=tree.identify_column(event.x)
        if not iid:return
        selecionar(tree,iid,event.state,col=='#0');self.desenhar()
        if col!='#0' and not event.state&5:
            def editar():
                self.pendente=None
                if self.app.executando:return
                if self.editor:self.editor.abrir(event)
                elif self.abrir:self.abrir(event)
            self.pendente=self.app.root.after(300,editar)
        return 'break'

def instalar(app):
    from minutar_sisbajud.planilha import validate
    def des_editar(iid,coluna,valor):
        from desdobramento_sem_transferencia.regras import processo_cnj
        r=next(r for r in app.des_dados if str(r['linha'])==str(iid))
        if coluna=='processo':
            valor=processo_cnj(valor)
            if any(x is not r and x['processo']==valor for x in app.des_dados):raise ValueError('Processo já existe na lista.')
            r.update(processo=valor,estado='PENDENTE',resultado='Pronto para consultar',ordens=[],pdf='')
        else:r[coluna]=valor
        app.des_plano=[];app.des_renderizar()
    des_editor=EditorTabela(app.des_tabela,des_editar,lambda:not app.executando)
    app.des_editor=des_editor
    app._selecoes_integradas=[
        SelecaoTabela(app,app.tabela,abrir=app.editar_celula,salvar=app.salvar_edicao_codigo),
        SelecaoTabela(app,app.rel_tabela,editor=app.rel_editor),
        SelecaoTabela(app,app.des_tabela,editor=des_editor),
        SelecaoTabela(app,app.min_tabela,editor=app.min_editor)]

def editar_badge(app,tree,iid,coluna):
    if app.executando:return 'break'
    tree.focus(iid)
    for controle in getattr(app,'_selecoes_integradas',[]):
        if controle.tree is tree and controle.editor:
            controle.editor.coluna='#'+str(tuple(tree['columns']).index(coluna)+1)
            controle.editor.abrir();break
    return 'break'
