"""Confirmação, reinício da mesma lista e indicadores na interface real do Windows."""
import sys,importlib.util,importlib.machinery,tkinter as tk,tempfile
from pathlib import Path
from unittest.mock import patch
from openpyxl import Workbook
b=Path(__file__).resolve().parents[1];sys.path.insert(0,str(b))
l=importlib.machinery.SourceFileLoader('gui144',str(b/'robosisbajud_integrado_5func_v1.PY'));s=importlib.util.spec_from_loader(l.name,l);m=importlib.util.module_from_spec(s);l.exec_module(m)
r=tk.Tk();erros=[];r.report_callback_exception=lambda *e:erros.append(e)
with patch('atualizacoes.iniciar'):a=m.AplicativoVisual(r)
try:
 r.geometry('1366x850');r.update();assert a.btn_apagar_historico.winfo_ismapped()
 import historico_controle as h
 from relacionamento_bancario.planilhas import preparar_registro
 from minutar_sisbajud.servico import ler_planilha
 with tempfile.TemporaryDirectory() as t:
  base=Path(t);p=base/'entrada.xlsx';w=Workbook();w.active.append(['num_proc']);w.active.append(['00123456720268260090']);w.save(p);w.close()
  linhas=m.principal.ler_planilha(p,acoes=('liberacao',));assert m.principal.digitos(linhas[0]['processo'])=='00123456720268260090',linhas
  a.registros={'teste':linhas[0]};a.tabela.insert('','end',iid='teste',values=(linhas[0]['processo'],'','','Concluído'))
  a.registros['teste']['resultado']='Concluído';a.registros['teste']['tentado']=True
  limpar_original=h.limpar_arquivos
  with patch.object(h,'limpar_arquivos',side_effect=lambda modo,pasta:limpar_original(modo,pasta,raiz_saj=base)):
   (base/'historico_saj_beta.csv').write_text('historico')
   chamadas=[]
   with patch.object(a,'mostrar_aviso',side_effect=lambda *v:chamadas.append(v)):
    a.btn_apagar_historico.invoke();assert (base/'historico_saj_beta.csv').exists();chamadas[-1][2][0][1]()
   assert not (base/'historico_saj_beta.csv').exists();assert not a.registros['teste']['tentado']
  for modo,chave,prefixo,nome in [('minutar','minutar','min','HISTORICO_MINUTAR.jsonl'),('relacionamento','relacionamento','rel','REGISTRO_RELACIONAMENTO.jsonl'),('desdobramento','desdobrar','des','HISTORICO_DESDOBRAMENTO.json')]:
   for v in a.sisbajud_vars.values():v.set(False)
   a.atualizar_opcoes();a.sisbajud_vars[chave].set(True);a.atualizar_opcoes();r.update()
   pasta=base/modo;pasta.mkdir();a.pasta.set(str(pasta));setattr(a,prefixo+'_config_dir',base/(prefixo+'_cfg'))
   (pasta/nome).write_text('histórico');(pasta/'existente.pdf').write_bytes(b'preservar')
   if modo=='minutar':
    row=dict(linha=2,values=['Juiz','0012345-67.2026.8.26.0090','Município','José','52998224725','10,00'],processo='0012345-67.2026.8.26.0090',resultado='MINUTADO',erro='',pdf='existente.pdf')
   elif modo=='relacionamento':
    row=preparar_registro('0012345-67.2026.8.26.0090','52998224725',2);row.update(resultado='COM RELACIONAMENTO',nome_esperado='José',resultado_nome='NOME DIVERGENTE',consulta_nome=True,consulta_relacionamento=True)
   else:row=dict(linha=2,processo='0012345-67.2026.8.26.0090',estado='CONCLUIDO',resultado='Concluído',observacao='',ordens=[],pdf='existente.pdf')
   setattr(a,prefixo+'_dados',[row]);getattr(a,prefixo+'_renderizar')();r.update()
   if modo=='relacionamento':
    a.rel_tabela.xview_moveto(.25);r.update();a.rel_atualizar_visual()
    assert 'divergente' not in a.rel_tabela.item('2','tags') and 'erro' not in a.rel_tabela.item('2','tags')
    assert 'NOME DIVERGENTE' not in a.rel_tabela.set('2','resultado')
    a._exibicao.aplicar();r.update()
    for fracao in (0,.1,.2,.3,.4,.5,.6,.7,.8,.9):
     a.rel_tabela.xview_moveto(fracao);r.update();a.rel_atualizar_visual()
     if ('2','nome') in a.rel_badges and a.rel_badges[('2','nome')].winfo_manager():break
    assert ('2','nome') in a.rel_badges,(a.rel_tabela.bbox('2','nome'),a.rel_tabela.winfo_width(),a.rel_tabela.winfo_height(),a.rel_tabela.item('2','values'),a.rel_tabela.winfo_ismapped())
    badge=a.rel_badges[('2','nome')];itens=badge.find_all();assert badge.itemcget(itens[-1],'fill')=='#a65008'
    row['resultado_nome']='NOME VALIDADO';a.rel_renderizar();r.update();a.rel_atualizar_visual()
    badge=a.rel_badges[('2','nome')];assert badge.itemcget(badge.find_all()[-1],'fill')=='#215aa7'
    row['resultado_nome']='CONFERÊNCIA NÃO REALIZADA';a.rel_renderizar();r.update();assert 'erro' in a.rel_tabela.item('2','tags')
   h.efetivar(a,modo);r.update()
   assert not (pasta/nome).exists(),modo
   assert (pasta/'existente.pdf').read_bytes()==b'preservar',modo
   assert Path(a.pasta.get()).resolve().parent==pasta.resolve() and Path(a.pasta.get()).name.startswith('Nova_execucao_'),(modo,a.pasta.get(),str(pasta))
   assert row['resultado'] in ('PENDENTE','Pronto para consultar'),(modo,row)
   assert getattr(a,prefixo+'_plano')==[]
  for dim in ('1366x850','1000x680'):
   r.geometry(dim);r.update();a._exibicao.aplicar();r.update();assert a.btn_apagar_historico.winfo_ismapped()
 assert not erros,erros
 print('PASSOU: botão comum, confirmação, histórico limpo nos quatro modos, PDFs preservados, lista liberada e divergência sem colorir a linha nem repetir nos detalhes.')
finally:
 a._controle_sair.set();a.fechar_aviso_controle()
 for timer in r.tk.call('after','info'):r.after_cancel(timer)
 r.destroy()
