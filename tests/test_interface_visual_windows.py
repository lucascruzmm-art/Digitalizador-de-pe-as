"""Interface moderna real: navegação, seleção, edição, segurança e layout."""
import importlib.machinery,importlib.util,tkinter as tk,csv
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace as NS
from unittest.mock import patch
b=Path(__file__).resolve().parents[1]
loader=importlib.machinery.SourceFileLoader('visual_teste',str(b/'robosisbajud_integrado_5func_v1.PY'))
spec=importlib.util.spec_from_loader(loader.name,loader);m=importlib.util.module_from_spec(spec);loader.exec_module(m)
r=tk.Tk();erros=[];r.report_callback_exception=lambda *args:erros.append(args)
a=m.AplicativoVisual(r)
try:
 r.state('normal');r.geometry('1366x768+0+0');r.update()
 assert m.principal.Aplicativo is m.AplicativoVisual
 assert m.AplicativoVisualSAJ.iniciar is m.AplicativoVersao11.iniciar
 assert issubclass(m.AplicativoVisual,m.AplicativoVisualSAJ)
 assert not a.ignorar_erros_var.get()
 a.caixa_ignorar_erros.invoke();assert a.ignorar_erros_var.get()
 a.caixa_ignorar_erros.invoke();assert not a.ignorar_erros_var.get()
 assert 'Lucide' in m.LICENCA_ICONES_LUCIDE
 assert 'Referencia.Check.indicator' in str(m.principal.ttk.Style(r).layout('Small.Action.TCheckbutton'))
 assert len(m.ICONES_INTERFACE)==27 and 'globe' in m.ICONES_INTERFACE
 for var in a.acoes_vars.values():var.set(False)
 a.subopcoes_vars['sigilo']['decisao'].set(False);a.subopcoes_vars['transicao']['transicao_fila'].set(False);a.acoes_vars['liberacao'].set(True)
 for i,status in enumerate(('INTEGRAL','PARCIAL','IRRISÓRIO','PARCIAL'),1):
  iid=str(i);proc=f'150000{i}-00.2026.8.26.0090'
  a.registros[iid]=dict(linha=i+1,processo=proc,status=status,codigo='939',erro='',resultado='Pronto')
  a.tabela.insert('','end',iid=iid,values=(proc,status,'939','Pronto'))
 a.atualizar_resumo();r.update();a.atualizar_visual_periodicamente();r.update()
 assert a.cartoes_resumo[0].cget('text')=='4 processos'
 assert a.cartoes_resumo[1].cget('text')=='4 válidos'
 assert len(a.badges_status)==4
 assert all(a.tabela.item(i,'image') for i in a.registros)
 # Caixas de seleção adicionam/removem sem Ctrl e respeitam Shift.
 def caixa(iid,state=0):
  x,y,w,h=a.tabela.bbox(iid,'#0');return NS(x=x+10,y=y+h//2,state=state)
 a.clique_caixa_visual(caixa('1'));a.clique_caixa_visual(caixa('2'))
 assert set(a.tabela.selection())=={'1','2'}
 a.clique_caixa_visual(caixa('1'));assert a.tabela.selection()==('2',)
 a.alternar_todos_visual();assert len(a.tabela.selection())==4
 a.alternar_todos_visual();assert not a.tabela.selection()
 a.clique_caixa_visual(caixa('1'));a.clique_caixa_visual(caixa('3',1))
 assert set(a.tabela.selection())=={'1','2','3'}
 # Badges preservam Ctrl/Shift e a edição real da célula.
 a.selecionar_badge_visual(NS(state=0),'1');a.selecionar_badge_visual(NS(state=4),'3')
 assert set(a.tabela.selection())=={'1','3'}
 a.selecionar_badge_visual(NS(state=0),'1');a.selecionar_badge_visual(NS(state=1),'3')
 assert set(a.tabela.selection())=={'1','2','3'}
 a.editar_badge_visual(NS(),'2');a.atualizar_badges_visuais();r.update()
 assert a.coluna_editor=='status' and a.editor_codigo is not None
 assert not a.badges_status['2'].winfo_ismapped()
 a.editor_codigo.delete(0,'end');a.editor_codigo.insert(0,'INTEGRAL');assert a.salvar_edicao_codigo()
 a.atualizar_badges_visuais();r.update();assert a.tabela.set('2','status')=='INTEGRAL'
 assert a.badges_status['2'].winfo_ismapped()
 # A coluna #0 não desloca os identificadores das quatro colunas editáveis.
 x,y,w,h=a.tabela.bbox('2','resultado');a.editar_celula(NS(x=x+18,y=y+h//2))
 assert a.coluna_editor=='resultado',(a.coluna_editor,a.tabela.identify_column(x+18),a.tabela.identify_region(x+18,y+h//2))
 a.editor_codigo.delete(0,'end');a.editor_codigo.insert(0,'Anotação de teste');assert a.salvar_edicao_codigo()
 assert a.registros['2']['resultado']=='Anotação de teste'
 # Navegação aciona o histórico existente e a exportação existente.
 a.botoes_navegacao['historico'].invoke();r.update();assert a.abas.select()==str(a.aba_historico)
 a.botoes_navegacao['execucao'].invoke();r.update();assert a.abas.select()!=str(a.aba_historico)
 with TemporaryDirectory() as pasta:
  arquivo=Path(pasta)/'relatorio.csv'
  with patch.object(m.principal.filedialog,'asksaveasfilename',return_value=str(arquivo)),patch.object(m.principal.messagebox,'showinfo'):
   a.botoes_navegacao['relatorios'].invoke()
  with arquivo.open(encoding='utf-8-sig',newline='') as f:assert list(csv.reader(f,delimiter=';'))[2][4]=='Anotação de teste'
 # Controles que mudam a execução e relatórios/configurações ficam bloqueados.
 a.definir_executando(True)
 assert a.botoes_navegacao['relatorios'].cget('state')=='disabled'
 assert a.botoes_navegacao['configuracoes'].cget('state')=='disabled'
 anterior=a.tabela.selection();a.clique_caixa_visual(caixa('4'));assert a.tabela.selection()==anterior
 a.definir_executando(False)
 # Porcentagem usa a mesma Progressbar do motor; rodapé não cobre a tabela.
 a.progresso['value']=67;a.atualizar_visual_periodicamente();r.update();assert a.percentual_visual.get()=='67%'
 for largura,altura in ((1366,768),(1280,720),(1000,680)):
  r.geometry(f'{largura}x{altura}+0+0');r.update();a.atualizar_visual_periodicamente();r.update()
  assert a.rail_visual.winfo_rootx()+a.rail_visual.winfo_width()<=a.abas.winfo_rootx()
  assert a.progresso.winfo_ismapped() and a.progresso.winfo_width()>30
  assert a.rotulo_resumo.winfo_rootx()+a.rotulo_resumo.winfo_width()<=a.progresso.winfo_rootx()
  assert a.progresso.winfo_rootx()+a.progresso.winfo_width()<=a.rotulo_tempos.winfo_rootx()
  assert a.btn_parar.winfo_rootx()+a.btn_parar.winfo_width()<=a.btn_exportar.winfo_rootx()
 r.geometry('1366x768+0+0');r.update()
 a.tabela.selection_set(('1','3'));a.excluir_selecionados();a.atualizar_visual_periodicamente();r.update()
 assert set(a.registros)=={'2','4'} and len(a.badges_status)==2
 assert a.cartoes_resumo[0].cget('text')=='2 processos'
 assert not erros,erros
 print('PASSOU: interface real, navegação/exportação, caixas/Ctrl/Shift, badges editáveis, quatro colunas, exclusão múltipla, controles bloqueados, métricas e layout 1366/1280/1000 sem sobreposição.',flush=True)
finally:
 for tarefa in r.tk.call('after','info'):r.after_cancel(tarefa)
 r.destroy()
