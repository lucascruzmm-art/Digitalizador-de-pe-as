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
 cancelado.clear()
 j.concluido(Path('instalador-ficticio.exe'));r.update();assert j.pronto
 assert j.window.state()=='withdrawn' and instalados==[Path('instalador-ficticio.exe')]
 assert not any(b.cget('text') in ('Instalar agora','Instalar depois') for b in j.botoes.winfo_children())
 j.concluido(Path('instalador-ficticio.exe'));assert len(instalados)==1
 print('PASSOU: progresso, segundo plano, cancelamento e abertura automática do instalador uma única vez.')

 # Integração real dos polls Tk com download e processo externo simulados.
 import atualizacoes,time
 from unittest.mock import patch
 avisos=[]
 app=NS(root=r,executando=False,fechar_aviso_controle=lambda:None,mostrar_aviso=lambda t,m,b:avisos.append((t,b)))
 def ate(condicao):
  limite=time.monotonic()+4
  while not condicao() and time.monotonic()<limite:r.update();time.sleep(.01)
  assert condicao(),'Prazo do atualizador'
 with patch.object(atualizacoes,'consultar',return_value={'versao':'v1.4.12'}),patch.object(atualizacoes,'baixar',return_value=Path('instalador-ficticio.exe')),patch.object(atualizacoes.subprocess,'Popen') as abrir,patch.object(r,'destroy') as destruir:
  atualizacoes.iniciar(app,'1.4.11');ate(lambda:bool(avisos));avisos[0][1][0][1]()
  app.executando=True
  inicio=time.monotonic()
  while time.monotonic()-inicio<.25:r.update();time.sleep(.01)
  abrir.assert_not_called();app.executando=False
  ate(lambda:abrir.called);abrir.assert_called_once();destruir.assert_called_once()
  assert len(avisos)==1,'Não deve haver confirmação adicional após o download'
 app._atualizacao_janela.fechar()
 print('PASSOU: instalador aguarda rotina ativa e abre automaticamente após download verificado.')

finally:j.fechar();r.destroy()
