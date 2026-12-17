"""Editor de células da sessão; Enter/Tab salva, Esc cancela."""
import tkinter as tk
from tkinter import ttk

class EditorTabela:
    def __init__(self,tabela,salvar,permitido,detalhar=None):
        self.tabela=tabela;self.confirmar=salvar;self.permitido=permitido;self.detalhar=detalhar;self.entrada=None;self.celula=None;self.coluna="#1"
        tabela.bind('<Double-1>',self.abrir)
        tabela.bind('<F2>',self.abrir)
        tabela.bind('<Button-1>',self.lembrar,add='+')
    def lembrar(self,event):
        coluna=self.tabela.identify_column(event.x)
        if coluna.startswith('#') and coluna!='#0':self.coluna=coluna
    def abrir(self,event=None):
        if not self.permitido():return 'break'
        if self.entrada is not None:self.salvar()
        tree=self.tabela
        teclado=event is None or getattr(event,'keysym','')=='F2'
        iid=tree.focus() if teclado else tree.identify_row(event.y)
        if not iid and tree.selection():iid=tree.selection()[0]
        col=self.coluna if teclado else tree.identify_column(event.x)
        if not iid or col=='#0':
            if self.detalhar:self.detalhar(event)
            return 'break'
        tree.see(iid);tree.selection_set(iid);tree.focus(iid)
        caixa=tree.bbox(iid,col)
        if not caixa:return 'break'
        self.coluna=col
        chave=tree['columns'][int(col[1:])-1];self.celula=(iid,chave)
        self.entrada=ttk.Entry(tree);self.entrada.insert(0,tree.set(iid,chave));self.original=self.entrada.get();self.entrada.place(x=caixa[0],y=caixa[1],width=caixa[2],height=caixa[3]);self.entrada.focus_set();self.entrada.selection_range(0,'end')
        self.entrada.bind('<FocusOut>',self.salvar)
        self.entrada.bind('<Return>',self.salvar);self.entrada.bind('<Tab>',self.salvar);self.entrada.bind('<Escape>',self.cancelar)
        return 'break'
    def salvar(self,event=None):
        if self.entrada is None:return 'break'
        if not self.permitido():return self.cancelar()
        celula,valor=self.celula,self.entrada.get();igual=valor==self.original;self.cancelar()
        if igual:return 'break'
        try:self.confirmar(*celula,valor)
        except ValueError as exc:
            from tkinter import messagebox
            messagebox.showerror('Editar campo',str(exc),parent=self.tabela.winfo_toplevel())
        return 'break'
    def cancelar(self,event=None):
        if self.entrada is not None:
            self.entrada.destroy();self.tabela.focus_set()
        self.entrada=None;self.celula=None
        return 'break'
