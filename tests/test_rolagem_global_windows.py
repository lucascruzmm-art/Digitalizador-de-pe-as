"""Barras e larguras reais em janela pequena, nas quatro funções e em popup."""
import sys,json,tkinter as tk,importlib.machinery,importlib.util
from tkinter import ttk
from pathlib import Path
b=Path(__file__).resolve().parents[1];sys.path.insert(0,str(b));loader=importlib.machinery.SourceFileLoader('rolagem_ui',str(b/'robosisbajud_integrado_5func_v1.PY'));spec=importlib.util.spec_from_loader(loader.name,loader);m=importlib.util.module_from_spec(spec);loader.exec_module(m)
root=tk.Tk();app=m.AplicativoVisual(root);root.geometry('1050x700+0+0');root.update()
try:
 assert root.title()==m.TITULO
 assert m.TITULO==json.loads((b/'VERSAO.json').read_text(encoding='utf-8'))['titulo']
 def filhos(w):
  for f in w.winfo_children():
   yield f
   yield from filhos(f)
 assert any(isinstance(w,tk.Button) and w.cget('text')=='Versão '+m.VERSAO+' ↻' for w in filhos(root))
 for a,v in app.acoes_vars.items():v.set(a in ('juntada','peticoes','sigilo','liberacao','observacao'))
 app.atualizar_opcoes();root.update()
 for col,minimum in [('processo',190),('status',85),('codigo',50)]:assert app.tabela.column(col,'width')>=minimum,(col,app.tabela.column(col))
 assert app.tabela.heading('processo','text')=='Processo'
 app.registros['1']={'linha':2,'processo':'1500018-07.2019.8.26.0090','status':'PARCIAL','codigo':'939','erro':''}
 app.tabela.insert('','end',iid='1',values=(app.registros['1']['processo'],'PARCIAL','939','Pronto'))
 root.update();bar=app.tabela._barra_horizontal_integrada
 assert bar.winfo_ismapped() and app.tabela.xview()[1]<1
 for modo,tree in [('relacionamento',app.rel_tabela),('desdobrar',app.des_tabela),('minutar',app.min_tabela)]:
  for k,v in app.sisbajud_vars.items():v.set(k==modo)
  for v in app.acoes_vars.values():v.set(False)
  app.atualizar_opcoes();root.update()
  bar=tree._barra_horizontal_integrada
  assert bar.winfo_ismapped(),(modo,bar.winfo_manager(),tree.winfo_ismapped())
  assert bar.winfo_rooty()+bar.winfo_height()<=root.winfo_rooty()+root.winfo_height()
  assert tree.xview()[1]-tree.xview()[0]<1,('Colunas comprimidas',modo)
  assert all(not tree.column(c,'stretch') for c in tuple(tree['columns']))
  tree.xview_moveto(0);root.update();antes=tree.xview()[0]
  bar.tk.call(bar.cget('command'),'moveto',1);root.update()
  if tree.xview()[1]-tree.xview()[0]<1:assert tree.xview()[0]>antes
 # Any later Treeview also receives a bar, including review dialogs.
 pop=tk.Toplevel(root);pop.geometry('480x250');frame=ttk.Frame(pop);frame.pack(fill='both',expand=True);frame.columnconfigure(0,weight=1);frame.rowconfigure(0,weight=1)
 tree=ttk.Treeview(frame,columns=('parte','banco'),show='headings');tree.column('parte',width=350);tree.column('banco',width=350);tree.grid(row=0,column=0,sticky='nsew');root.update()
 assert tree._barra_horizontal_integrada.winfo_ismapped() and tree.xview()[1]<1
 pop.destroy()
 if sys.platform=='win32':
  from PIL import ImageGrab
  pasta=b/'dist'/'validacao';pasta.mkdir(parents=True,exist_ok=True);ImageGrab.grab().save(pasta/'rolagem_1.4.30.png')
 print('PASSOU: Processo/Status/Código legíveis, barra visível no SAJ, Consultas, Desdobramento e Minutar, comando de rolagem funcional e popup futuro coberto.')
finally:root.destroy()
