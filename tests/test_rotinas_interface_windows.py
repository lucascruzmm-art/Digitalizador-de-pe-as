"""Rotinas separadas: controles reais, disponibilidade, pais/filhos e rolagem."""
import importlib.machinery,importlib.util,tkinter as tk
from pathlib import Path
from unittest.mock import patch,Mock
b=Path(__file__).resolve().parents[1]
loader=importlib.machinery.SourceFileLoader('rotinas1333',str(b/'robosisbajud_integrado_5func_v1.PY'))
spec=importlib.util.spec_from_loader(loader.name,loader);m=importlib.util.module_from_spec(spec);loader.exec_module(m)
r=tk.Tk();erros=[];r.report_callback_exception=lambda *e:erros.append(e)
a=m.AplicativoVisual(r)
try:
 r.state('normal');r.geometry('1366x768+0+0');r.update()
 assert not a.numeros_etapas
 assert set(a.cabecalhos_rotinas)=={'saj','sisbajud'}
 assert [a.cabecalhos_rotinas[g].itemcget(a.cabecalhos_rotinas[g].find_withtag('titulo')[0],'text') for g in ('saj','sisbajud')]==['ROTINA SAJ','ROTINA SISBAJUD']
 ordem=('minutar','desdobrar','relacionamento','transicao','juntada','sigilo','liberacao','observacao')
 assert len(a.icones_funcoes)==8
 assert list(a.linhas_funcoes)==list(ordem)
 for chave in ordem:
  titulo=a.titulos_grupos[chave];check=a.caixas_acoes_interface[chave]
  assert titulo.winfo_rootx()<check.winfo_rootx()
  assert check.cget('text')==''
  assert a.icones_funcoes[chave].cget('image')
 assert not a.caixas_acoes_interface['todas'].winfo_ismapped()
 assert not any(isinstance(w,m.principal.ttk.Label) and str(w.cget('text'))=='EM BREVE' and w.winfo_ismapped() for w in m.visitar_widgets(a.caixa_ignorar_erros.master))
 for v in a.acoes_vars.values():v.set(False)
 for grupo in a.subopcoes_vars:
  for v in a.subopcoes_vars[grupo].values():v.set(False)
  a.sincronizar_grupo(grupo)
 a.caixas_acoes_interface['sigilo'].invoke()
 assert a.acoes_vars['peticoes'].get() and a.acoes_vars['sigilo'].get()
 a.caixas_acoes_interface['decisao'].invoke()
 assert a.acoes_vars['peticoes'].get() and not a.acoes_vars['sigilo'].get() and a.grupos_vars['sigilo'].get()
 a.caixas_acoes_interface['sigilo'].invoke()
 assert not a.acoes_vars['peticoes'].get() and not a.acoes_vars['sigilo'].get()
 a.caixas_acoes_interface['transicao'].invoke()
 assert a.subopcoes_vars['transicao']['transicao_fila'].get() and a.acoes_vars['transicao'].get()
 a.caixas_acoes_interface['transicao_fila'].invoke()
 assert not a.acoes_vars['transicao'].get() and not a.grupos_vars['transicao'].get()
 a.titulos_grupos['juntada'].event_generate('<Button-1>');r.update()
 assert a.acoes_vars['juntada'].get()
 for chave in ('minutar','desdobrar'):
  a.caixas_acoes_interface[chave].invoke()
  with patch.object(m.principal.messagebox,'showinfo') as aviso,patch.object(m,'MotorIntegrado') as motor:
   a.iniciar(True);aviso.assert_called_once();motor.assert_not_called()
  a.caixas_acoes_interface[chave].invoke()
 a.validar_acoes_disponiveis()
 a.definir_executando(True)
 antes={k:v.get() for k,v in a.acoes_vars.items()}
 a.titulos_grupos['juntada'].event_generate('<Button-1>');r.update()
 assert antes=={k:v.get() for k,v in a.acoes_vars.items()}
 assert all('disabled' in c.state() for c in a.caixas_acoes_interface.values())
 a.definir_executando(False)
 canvas=a.caixa_ignorar_erros.master.master
 for largura,altura in ((1366,768),(1280,720),(1000,680)):
  r.geometry(f'{largura}x{altura}+0+0');canvas.yview_moveto(0);r.update()
  assert a.cabecalhos_rotinas['sisbajud'].winfo_rooty()<a.cabecalhos_rotinas['saj'].winfo_rooty()
  assert a.linhas_funcoes['relacionamento'].winfo_rooty()+a.linhas_funcoes['relacionamento'].winfo_height()<=canvas.winfo_rooty()+canvas.winfo_height()
  canvas.yview_moveto(1);r.update()
  botoes=[w for w in m.visitar_widgets(a.caixa_ignorar_erros.master) if isinstance(w,m.principal.ttk.Button) and str(w.cget('text')) in ('Conferir planilha e ações','Calibrar imagens')]
  assert len(botoes)==2
  assert all(w.winfo_rooty()+w.winfo_height()<=canvas.winfo_rooty()+canvas.winfo_height()+2 for w in botoes)
 assert not erros,erros
 print('PASSOU: dois grupos sem números, oito funções/ícones, caixas à direita, pais/filhos independentes, Sisbajud sem motor bloqueado, cliques nos títulos, bloqueio em execução e rolagem em três tamanhos.')
finally:
 for tarefa in r.tk.call('after','info'):r.after_cancel(tarefa)
 r.destroy()
