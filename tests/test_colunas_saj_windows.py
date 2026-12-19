"""Colunas dinâmicas, cores por célula e XLSX; não acessa SAJ real."""
import sys,tkinter as tk,importlib.machinery,importlib.util
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from types import SimpleNamespace as NS
from openpyxl import load_workbook
b=Path(__file__).resolve().parents[1];sys.path.insert(0,str(b));loader=importlib.machinery.SourceFileLoader('colunas_saj_ui',str(b/'robosisbajud_integrado_5func_v1.PY'));spec=importlib.util.spec_from_loader(loader.name,loader);m=importlib.util.module_from_spec(spec);loader.exec_module(m)
root=tk.Tk();app=m.AplicativoVisual(root);root.geometry('1700x900+0+0');root.update()
try:
 for acao,v in app.acoes_vars.items():v.set(acao in ('juntada','sigilo','liberacao','observacao'))
 app.atualizar_opcoes();root.update()
 cols=tuple(app.tabela['displaycolumns']);assert 'func_sigilo' in cols and 'func_peticoes' not in cols and cols[-1]=='resultado'
 app.registros['1']={'linha':2,'processo':'1500018-07.2019.8.26.0090','status':'PARCIAL','codigo':'939','erro':'','resultado':''}
 app.tabela.insert('','end',iid='1',values=(app.registros['1']['processo'],'PARCIAL','939','Pronto'))
 app.lote_retomavel=m.LoteRetomavel(('1',),'teste',('juntada','sigilo','liberacao','observacao'))
 estados={'juntada':'Concluído','sigilo':'Não concluído','liberacao':'Não concluído','observacao':'Concluído'}
 for acao,estado in estados.items():app.evento('checkpoint_resultado',('1',acao,{'estado':estado,'detalhe':'Teste '+acao}))
 app.evento('linha',('1','Erro SAJ | Processo pendente'));app.poll();root.update();app.desenhar_resultados_saj()
 for acao,estado in estados.items():assert app.tabela.set('1','func_'+acao)==estado
 assert 'erro' not in app.tabela.item('1','tags') and 'feito' not in app.tabela.item('1','tags')
 assert app.lote_retomavel.resultados_funcoes['1']['juntada']['estado']=='Concluído'
 # Column identification follows display columns, including the relocated Details.
 app.tabela.xview_moveto(1);root.update();caixa=app.tabela.bbox('1','resultado')
 assert caixa
 x,y,w,h=caixa;app.guardar_coluna(NS(x=x+min(20,w//2),y=y+h//2));assert app.ultima_coluna=='resultado'
 app.editar_celula(NS(x=x+min(20,w//2),y=y+h//2));assert app.coluna_editor=='resultado';app.cancelar_edicao_codigo()
 app.tabela.xview_moveto(0);root.update();app.desenhar_resultados_saj()
 def mostrar(coluna):
  for n in range(31):
   app.tabela.xview_moveto(n/30);root.update();app.desenhar_resultados_saj()
   box=app.tabela.bbox('1',coluna)
   if box and box[0]>=0 and box[0]+box[2]<=app.tabela.winfo_width()-2:return
  raise AssertionError(('Coluna não ficou visível',coluna,app.tabela.winfo_width()))
 mostrar('func_sigilo');badge=app._saj_badges[('1','sigilo')];assert badge._aparencia[1]=='#b3261e'
 mostrar('func_juntada');badge=app._saj_badges[('1','juntada')];assert badge._aparencia[1]=='#176332'
 with TemporaryDirectory() as pasta:
  arquivo=Path(pasta)/'resultados.xlsx'
  with patch.object(m.principal.filedialog,'asksaveasfilename',return_value=str(arquivo)),patch.object(m.principal.messagebox,'showinfo'):
   app.exportar_relatorio()
  wb=load_workbook(arquivo);ws=wb['Resultados'];headers=[c.value for c in ws[1]]
  for acao,estado in estados.items():
   from resultados_saj import TITULOS
   col=headers.index(TITULOS[acao])+1;c=ws.cell(2,col);assert c.value==estado
   assert c.font.color.rgb[-6:]==('176332' if estado=='Concluído' else 'b3261e').upper(),(acao,c.font.color.rgb)
  assert 'Detalhes por função' in headers and 'Resumo da execução' in wb.sheetnames;wb.close()
 if sys.platform=='win32':
  from PIL import ImageGrab
  saida=b/'dist'/'validacao';saida.mkdir(parents=True,exist_ok=True);ImageGrab.grab().save(saida/'colunas_saj_1.4.29.png')
 # Selecting another subfunction adds its column without losing earlier outcomes.
 app.acoes_vars['peticoes'].set(True);app.atualizar_opcoes();root.update();assert 'func_peticoes' in app.tabela['displaycolumns'];assert app.registros['1']['_resultados_funcoes']['juntada']['estado']=='Concluído'
 app.tabela.delete('1');root.update();app.desenhar_resultados_saj();assert not app._saj_badges
 print('PASSOU: colunas selecionadas, resultados mistos, células verdes/vermelhas, rolagem horizontal, edição de Detalhes, checkpoints e XLSX com cores e resumo temporal.')
finally:root.destroy()
