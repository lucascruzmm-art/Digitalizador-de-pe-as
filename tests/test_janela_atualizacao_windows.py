"""Janela real de atualização, sem download externo nem instalação."""
import sys,tkinter as tk,threading
from pathlib import Path
from types import SimpleNamespace as NS
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from janela_atualizacao import JanelaDownload
r=tk.Tk();r.geometry('1000x700');r.update();cancelado=threading.Event();instalados=[]
j=JanelaDownload(NS(root=r),{'versao':'v1.4.5'},cancelado.set,lambda p:instalados.append(p))
try:
 r.update();assert j.window.winfo_ismapped();assert str(j.window.transient())==str(r)
 assert j.window.winfo_width()<=440 and j.window.winfo_height()<=300
 assert not r.grab_current() # Permite usar o robô e baixar em segundo plano.
 j.atualizar(44,100);r.update();assert '44%' in j.texto.cget('text')
 j.ocultar();r.update();assert j.window.state()=='withdrawn' and not cancelado.is_set()
 j.mostrar();r.update();assert j.window.winfo_ismapped()
 j.btn_cancelar.invoke();assert cancelado.is_set()
 j.concluido(Path('instalador-ficticio.exe'));r.update();assert j.pronto
 botoes={b.cget('text'):b for b in j.botoes.winfo_children()}
 botoes['Instalar depois'].invoke();r.update();assert j.window.state()=='withdrawn' and not instalados
 j.mostrar();botoes['Instalar agora'].invoke();assert instalados==[Path('instalador-ficticio.exe')]
 print('PASSOU: janela compacta sobre o robô, 44%, segundo plano, cancelar e instalar agora/depois.')
finally:j.fechar();r.destroy()
