"""Subopções reais: seleção do Resultado, futuros indisponíveis e layout da lateral."""
import importlib.machinery,importlib.util,tkinter as tk
from pathlib import Path
from unittest.mock import patch
b=Path(__file__).resolve().parents[1]
loader=importlib.machinery.SourceFileLoader('subopcoes_des139',str(b/'robosisbajud_integrado_5func_v1.PY'))
spec=importlib.util.spec_from_loader(loader.name,loader);m=importlib.util.module_from_spec(spec);loader.exec_module(m)
r=tk.Tk();erros=[];r.report_callback_exception=lambda *e:erros.append(e);a=m.AplicativoVisual(r)
try:
 r.geometry('1366x850');r.update()
 chaves=('resultado','transferencia','desbloqueio')
 filhos=[a.caixas_acoes_interface['desdobrar_'+k] for k in chaves]
 assert [w.cget('text') for w in filhos]==['Resultado','Transferência','Desbloqueio']
 assert all(w.winfo_ismapped() for w in filhos)
 assert filhos[0].winfo_rootx()>a.icones_funcoes['desdobrar'].winfo_rootx()
 assert filhos[0].winfo_rooty()<filhos[1].winfo_rooty()<filhos[2].winfo_rooty()<a.linhas_funcoes['relacionamento'].winfo_rooty()
 assert 'disabled' not in filhos[0].state() and 'disabled' in filhos[1].state() and 'disabled' not in filhos[2].state()
 # Clicar no pai ativa o robô existente e seleciona somente Resultado.
 a.caixas_acoes_interface['desdobrar'].invoke();r.update()
 assert a._des_modo and a.desdobrar_opcoes_vars['resultado'].get()
 assert not any(a.desdobrar_opcoes_vars[k].get() for k in ('transferencia','desbloqueio'))
 assert a.des_frame.winfo_ismapped() and not a.rel_frame.winfo_ismapped();a.validar_acoes_disponiveis()
 # Os controles futuros não mudam a seleção e continuam indisponíveis após liberar o lote.
 for w in filhos[1:2]:w.invoke()
 assert not any(a.desdobrar_opcoes_vars[k].get() for k in ('transferencia','desbloqueio'))
 a.definir_executando(True);assert all('disabled' in w.state() for w in filhos)
 a.definir_executando(False);assert 'disabled' not in filhos[0].state() and 'disabled' in filhos[1].state() and 'disabled' not in filhos[2].state()
 # Mesmo uma seleção programática futura não pode executar o serviço de Resultado.
 for k in ('transferencia',):
  a.desdobrar_opcoes_vars[k].set(True)
  with patch.object(m.principal.messagebox,'showerror') as aviso,patch.object(a,'des_backend') as backend:
   a.iniciar(True);aviso.assert_called_once();backend.assert_not_called()
  a.desdobrar_opcoes_vars[k].set(False)
 # Clicar na filha Resultado desliga e religa o mesmo modo.
 filhos[0].invoke();r.update();assert not a._des_modo and not a.sisbajud_vars['desdobrar'].get() and a.tabela.winfo_ismapped()
 filhos[0].invoke();r.update();assert a._des_modo and a.sisbajud_vars['desdobrar'].get()
 a.sisbajud_vars['relacionamento'].set(True);a.atualizar_opcoes();r.update()
 assert a._rel_modo and not a._des_modo and not a.desdobrar_opcoes_vars['resultado'].get()
 a.caixas_acoes_interface['desdobrar'].invoke();r.update();assert a._des_modo and not a._rel_modo
 canvas=a.caixa_ignorar_erros.master.master
 for largura,altura in ((1366,850),(1280,800),(1000,680)):
  r.geometry(f'{largura}x{altura}');canvas.yview_moveto(0);r.update()
  assert all(w.winfo_rooty()+w.winfo_height()<=canvas.winfo_rooty()+canvas.winfo_height()+2 for w in filhos)
  canvas.yview_moveto(1);r.update()
  botoes=[w for w in m.visitar_widgets(a.caixa_ignorar_erros.master) if isinstance(w,m.principal.ttk.Button) and str(w.cget('text')) in ('Conferir planilha','Conexão')]
  assert len(botoes)==2 and all(w.winfo_rooty()+w.winfo_height()<=canvas.winfo_rooty()+canvas.winfo_height()+2 for w in botoes)
  assert 'disabled' in filhos[1].state() and 'disabled' not in filhos[2].state()
 r.geometry('1366x850');canvas.yview_moveto(0);r.update()
 from PIL import ImageGrab
 config=a.caixa_ignorar_erros.master
 ImageGrab.grab((config.winfo_rootx(),config.winfo_rooty(),config.winfo_rootx()+config.winfo_width(),config.winfo_rooty()+config.winfo_height())).save(str(b.parent/'integrado1339_lateral.png'))
 assert not erros,erros
 print('PASSOU: três subopções, Resultado no pai/filha, Transferência bloqueada, estados após execução, troca de modos e rolagem em três tamanhos.')
finally:
 for tarefa in r.tk.call('after','info'):r.after_cancel(tarefa)
 r.destroy()
