"""Número corrigido visível e editável no Minutar, com dígitos verificadores válidos."""
import sys,tempfile,importlib.machinery,importlib.util,tkinter as tk
from pathlib import Path
from unittest.mock import patch
from openpyxl import Workbook
b=Path(__file__).resolve().parents[1];sys.path.insert(0,str(b))
from minutar_sisbajud.planilha import HEADERS
l=importlib.machinery.SourceFileLoader('gui_doc146',str(b/'robosisbajud_integrado_5func_v1.PY'));s=importlib.util.spec_from_loader(l.name,l);m=importlib.util.module_from_spec(s);l.exec_module(m)
r=tk.Tk();erros=[];r.report_callback_exception=lambda *e:erros.append(e)
with patch('atualizacoes.iniciar'):a=m.AplicativoVisual(r)
try:
 r.geometry('1250x800');r.update();a.sisbajud_vars['minutar'].set(True);a.atualizar_opcoes();r.update()
 with tempfile.TemporaryDirectory() as t:
  p=Path(t)/'planilha.xlsx';w=Workbook();s=w.active;s.append(HEADERS);s.append(['Juiz','1500001-00.2026.8.26.0090','Município','Executado',1737481000347,'10,00']);w.save(p);w.close()
  a.planilha.set(str(p));a.conferir();r.update();assert a.min_dados[0]['values'][4]=='01737481000347';assert not a.min_dados[0]['erro'];assert a.min_tabela.set('2','documento')=='01737481000347'
  a.min_editar('2','documento','123456000149');r.update();assert a.min_tabela.set('2','documento')=='00123456000149';assert not a.min_dados[0]['erro']
 for dim in ('1250x800','1000x680','900x540'):
  r.geometry(dim);r.update();a._exibicao.aplicar();r.update()
  barra=a.min_scroll_horizontal;limite=a.min_frame.master.winfo_rooty()+a.min_frame.master.winfo_height()
  assert barra.winfo_ismapped() and barra.winfo_rooty()+barra.winfo_height()<=limite,(dim,barra.winfo_rooty(),limite)
  a.min_tabela.xview_moveto(1);r.update();assert a.min_tabela.xview()[1]>=.99
  caixa=a.min_tabela.bbox('2','resultado');assert caixa and caixa[0]<a.min_tabela.winfo_width()
 assert not erros,erros
 print('PASSOU: caso do print corrigido na importação e dois zeros visíveis após editar o documento.')
finally:
 a._controle_sair.set();a.fechar_aviso_controle()
 for timer in r.tk.call('after','info'):r.after_cancel(timer)
 r.destroy()
