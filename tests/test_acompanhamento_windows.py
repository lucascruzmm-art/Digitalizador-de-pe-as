"""Treeview real: acompanhamento nos quatro modos sem alterar fila ou foco."""
import sys,tkinter as tk
from tkinter import ttk
from types import SimpleNamespace as NS
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from acompanhamento_execucao import acompanhar
from controle_execucao import SinalExecucao
root=tk.Tk();root.geometry('640x330+30+30');entry=ttk.Entry(root);entry.pack();tree=ttk.Treeview(root,columns=('processo',),show='headings',height=7);tree.heading('processo',text='Processo');tree.pack(fill='both',expand=True)
try:
 dados=[dict(linha=i,processo=f'{1500000+i}-00.2026.8.26.0090') for i in range(1,121)]
 for r in dados:tree.insert('','end',iid=str(r['linha']),values=(r['processo'],))
 root.update();entry.focus_force();root.update()
 for modo in ('saj','relacionamento','minutar','desdobramento'):
  sinal=SinalExecucao();sinal.iniciar((str(r['linha']),r['processo']) for r in dados)
  app=NS(executando=True,parar=sinal,modo_execucao=lambda m=modo:m,tabela=tree,rel_tabela=tree,min_tabela=tree,des_tabela=tree,rel_dados=dados,min_dados=dados,des_dados=dados)
  fila=sinal.alvos;tree.selection_set(['1','2','3']);tree.yview_moveto(0);root.update();assert not tree.bbox('100')
  sinal.antes_processo(dados[99]['processo']);acompanhar(app);root.update()
  assert tree.selection()==('100',) and tree.bbox('100'),modo
  assert root.focus_get() is entry,'Acompanhamento não pode tomar foco do teclado'
  assert sinal.alvos==fila and len(sinal.alvos)==120
  sinal.antes_processo(dados[109]['processo']);acompanhar(app);root.update();assert tree.selection()==('110',) and tree.bbox('110')
  app.executando=False;acompanhar(app);assert tree.selection()==('110',)
  tree.yview_moveto(0);app.executando=True;acompanhar(app);root.update();assert tree.bbox('110')
 # Acompanha todos os registros associados a um processo agrupado.
 dados[100]['processo']=dados[99]['processo'];sinal.antes_processo(dados[99]['processo']);acompanhar(app);root.update();assert tree.selection()==('100','101')
 print('PASSOU: rolagem, seleção e foco do item nos quatro modos; fila e foco do teclado preservados; pausa e retomada.')
finally:root.destroy()
