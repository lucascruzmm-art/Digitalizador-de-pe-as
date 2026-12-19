"""Atalhos reais em formulários Tk simulados, sem acessar o SAJ real."""
import sys,os,time,tkinter as tk,importlib.machinery,importlib.util
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import Mock,patch
import win32gui as w,win32api,pyautogui as pg
b=Path(__file__).resolve().parents[1];sys.path.insert(0,str(b))
loader=importlib.machinery.SourceFileLoader('integrado_atalhos_windows',str(b/'robosisbajud_integrado_5func_v1.PY'));spec=importlib.util.spec_from_loader(loader.name,loader);m=importlib.util.module_from_spec(spec);loader.exec_module(m)
win32api.SetCursorPos((800,600))
root=tk.Tk();root.title('Sistema de Automação da Justiça — TESTE');root.geometry('900x650+20+20');root.update()
pid=os.getpid();contador={'salvar':0,'fechar':0};aux=None

def esperar(segundos):
 limite=time.monotonic()+segundos
 while time.monotonic()<limite:root.update();time.sleep(.01)

def formulario(titulo):
 global aux
 contador.update(salvar=0,fechar=0,limpar=0)
 aux=tk.Toplevel(root);aux.title(titulo);aux.geometry('520x300+220+180');aux.transient(root)
 tk.Label(aux,text='Formulário simulado: botões propositalmente ausentes').pack(pady=50)
 def salvar(e):contador['salvar']+=1;return 'break'
 def fechar(e):contador['fechar']+=1;aux.destroy();return 'break'
 def limpar(e):contador['limpar']+=1;return 'break'
 aux.bind('<Alt-l>',limpar);aux.bind('<Alt-s>',salvar);aux.bind('<Alt-f>',fechar);aux.update();aux.focus_force();esperar(.15)
 h=w.GetAncestor(aux.winfo_id(),2);rect=w.GetWindowRect(h)
 assert w.GetForegroundWindow()==h
 box=NS(left=rect[0]+80,top=rect[1]+6,width=160,height=18)
 return h,box

def basico(classe):
 x=object.__new__(classe);x.pg=pg;x.verificar=root.update;x.aguardar=esperar;x.log=Mock();x.etapa=Mock();return x

try:
 # Salvar de Digitalização: Alt+S e confirmação de desabilitação do Salvar.
 h,titulo=formulario('Digitalização de Peças Processuais');x=basico(m.MotorIntegrado);x.localizar=Mock(return_value=None);x.saj_disponivel=Mock(return_value=True)
 def rodape(*a):return (h,None,False) if contador['salvar'] else None
 with patch.object(m.navegacao,'localizar_pagina',return_value=h),patch.object(m,'comando_rodape_nativo',side_effect=rodape):
  assert x.clicar('salvar',pausa=.2)=='atalho'
 assert contador['salvar']==1;aux.destroy();esperar(.1)
 # Limpar da Digitalização: ausência do botão usa Alt+L na página confirmada.
 from contextlib import nullcontext
 h,titulo=formulario('Digitalização de Peças Processuais');x=basico(m.MotorIntegrado);x.tela_atual='digitalizacao';x.supervisor=NS(prazo=lambda *a:nullcontext(),leitor=NS(ler=lambda:None));x.localizar=Mock(return_value=None);x.saj_disponivel=Mock(return_value=True)
 with patch.object(m.navegacao,'localizar_pagina',return_value=h),patch.object(m,'comando_rodape_nativo',return_value=None):
  x.localizar_rotulo_processo=Mock(return_value=titulo);x.verificar_campo_limpo_visual=Mock(side_effect=[False,True])
  x.limpar_para_proximo()
  assert x.verificar_campo_limpo_visual.call_count==2
 assert contador['limpar']==1 and contador['salvar']==0
 # Página não reconhecida nunca recebe o atalho.
 with patch.object(m.navegacao,'localizar_pagina',return_value=None):
  try:x.clicar_quando_disponivel('limpar',pausa=.1)
  except RuntimeError:pass
  else:raise AssertionError('Digitalização ausente deveria impedir Alt+L')
 assert contador['limpar']==1;aux.destroy();esperar(.1)
 # Observação: os dois atalhos no editor e pelo wrapper efetivo do integrado.
 h,titulo=formulario('Observação');x=basico(m.ObservadorIntegrado);x.pid_saj=pid;x.integrador=NS();x.janela_consulta=NS(handle=w.GetAncestor(root.winfo_id(),2));x.localizar=Mock(side_effect=lambda chave,**kw:titulo if chave=='obs_titulo' else None)
 assert x.clicar('obs_salvar',pausa=.2)=='atalho';assert contador['salvar']==1
 assert x.clicar('obs_fechar',pausa=.2)=='atalho';assert contador['fechar']==1
 assert x.integrador._acao_gravacao_incerta=='observacao'
 # Cadastro de petições mantém conferência de protocolo e desmarcação.
 h,titulo=formulario('Cadastro de Petições Intermediárias e Incidentes Processuais');x=basico(m.PeticoesIntegradas);x.contexto=Mock();x.pid=pid;x.integrador=NS();x.localizar_cadastro_nativo=Mock(return_value=h);x.salvar_nativo=Mock(return_value=None);x.localizar=Mock(return_value=None);x.processo_confirmado=True;x._alvo_salvar_peticao=('PROTOCOLO','LINHA');x.linha=Mock(return_value='LINHA');x.protocolo=Mock(return_value='PROTOCOLO');x.estado_sigilo=Mock(return_value=(False,None,None))
 assert x.clicar('salvar',pausa=.2)=='atalho';assert contador['salvar']==1 and x._salvou_por_alt_s
 assert x.clicar('fechar',pausa=.2)=='atalho';assert contador['fechar']==1
 # Fechar de Pendências e Prazos, sem Confirmar ou marcar caixinhas.
 h,titulo=formulario('Pendências e Prazos do Processo');x=basico(m.MotorIntegrado);x.saj_disponivel=Mock(return_value=True)
 assert x.clicar_fechar_dialogo_pendencias(h,h,pid);assert contador['fechar']==1 and contador['salvar']==0
 # Autos: fechamento direto para Observação, sem Limpar nem fechar a moldura principal.
 h,titulo=formulario('Visualização de Autos');x=basico(m.MotorIntegrado);x.autos_hwnd=h;x.autos_iniciados=True;x.tela_atual='autos';x.saj_disponivel=Mock(return_value=True);x.limpar_para_proximo=Mock()
 x.fechar_autos_para_observacao();assert contador['fechar']==1 and not x.autos_iniciados and x.autos_hwnd is None
 x.limpar_para_proximo.assert_not_called();assert root.winfo_exists()
 print('PASSOU: Alt+S/Alt+F reais em Digitalização, Observação, Petições e Pendências simuladas; nenhum SAJ real acessado.')
finally:
 try:root.destroy()
 except tk.TclError:pass
