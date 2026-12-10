"""Visual, tamanho, seleção e troca real para SAJ durante o desdobramento."""
import copy,importlib.machinery,importlib.util,tkinter as tk
from pathlib import Path
from types import SimpleNamespace
b=Path(__file__).resolve().parents[1]
loader=importlib.machinery.SourceFileLoader('visual_desdobramento36',str(b/'robosisbajud_integrado_5func_v1.PY'))
spec=importlib.util.spec_from_loader(loader.name,loader);m=importlib.util.module_from_spec(spec);loader.exec_module(m)
r=tk.Tk();erros=[];r.report_callback_exception=lambda *e:erros.append(e);a=m.AplicativoVisual(r)
try:
 r.geometry('1366x850');r.update();a.sisbajud_vars['desdobrar'].set(True);a.atualizar_opcoes();r.update()
 a.des_data_inicial.set('01/09/2026');a.des_data_final.set('10/12/2026')
 a.des_dados=[dict(linha=i+1,processo=f'15000{i:02}-00.2026.8.26.0090',observacao=('NEGATIVO/PARCIAL' if i%2 else 'IRRISÓRIO'),resultado='Concluído: 2/2 ordens',estado='CONCLUIDO',pdfs=[f'C:/resultados/{i}.pdf',f'C:/resultados/{i} (1).pdf']) for i in range(1,41)]
 a.des_renderizar();r.update();a.des_atualizar_visual()
 assert [w.cget('text') for w in a.des_cards]==['40 processos','40 concluídos','0 com pendência','80 PDFs salvos']
 assert all(w.cget('image') for w in (a.des_abrir,a.des_verificar,a.des_excluir,a.des_modelo_botao,a.des_resultados_botao))
 for largura,altura in ((1366,850),(1280,800),(1000,680)):
  r.geometry(f'{largura}x{altura}');r.update();a.des_atualizar_visual()
  assert a.des_summary.winfo_rootx()+a.des_summary.winfo_width()<=r.winfo_rootx()+r.winfo_width()
  assert a.des_entrada_final.winfo_rootx()+a.des_entrada_final.winfo_width()<=r.winfo_rootx()+r.winfo_width()
  assert a.des_tabela.winfo_height()>90
  assert a.des_entrada_inicial.winfo_ismapped() and a.des_entrada_final.winfo_ismapped()
 r.geometry('1366x850');r.update();tree=a.des_tabela;ids=tree.get_children();first=ids[0];a.des_atualizar_visual()
 assert first in a.des_badges
 a.des_selecionar_badge(SimpleNamespace(state=0),first);assert tree.selection()==(first,)
 a.des_selecionar_badge(SimpleNamespace(state=4),ids[1]);assert len(tree.selection())==2
 a.des_marcar_todos();assert len(tree.selection())==40
 a.des_marcar_todos();assert not tree.selection()
 tree.yview_moveto(1);r.update();a.des_atualizar_visual();assert ids[-1] in a.des_badges and first not in a.des_badges
 a.des_dados[-1].update(observacao='',estado='AGUARDANDO',resultado='Consolidando respostas');a.des_renderizar();r.update();a.des_atualizar_visual();assert ids[-1] not in a.des_badges
 assert a.des_cards[2].cget('text')=='1 com pendência'
 # Ações SAJ voltam ao seu painel sem perder os resultados do desdobramento.
 dados=copy.deepcopy(a.des_dados);a.acoes_vars['juntada'].set(True);a.atualizar_opcoes();r.update()
 assert not a._des_modo and a.tabela.winfo_ismapped() and a.des_dados==dados
 assert not a.rel_frame.winfo_ismapped() and not a.des_frame.winfo_ismapped()
 a.sisbajud_vars['desdobrar'].set(True);a.atualizar_opcoes();r.update();assert a.des_dados==dados
 assert not erros,erros
 # Captura apenas para conferência local do layout, fora do pacote publicado.
 from PIL import ImageGrab
 ImageGrab.grab((r.winfo_rootx(),r.winfo_rooty(),r.winfo_rootx()+r.winfo_width(),r.winfo_rooty()+r.winfo_height())).save(str(b.parent/'integrado1336_desdobramento.png'))
 print('PASSOU: visual padronizado, quatro cartões, datas, três tamanhos, badges, seleção múltipla, rolagem e ações SAJ.')
finally:
 for tarefa in r.tk.call('after','info'):r.after_cancel(tarefa)
 r.destroy()
