"""Interface Windows: opções, colunas, edição e seleção sem acessar o SAJ."""
import sys,importlib.machinery,importlib.util,tkinter as tk
from pathlib import Path
from unittest.mock import patch
from types import SimpleNamespace as NS
b=Path(__file__).resolve().parents[1];sys.path.insert(0,str(b))
l=importlib.machinery.SourceFileLoader('teste_tabelas143',str(b/'robosisbajud_integrado_5func_v1.PY'));s=importlib.util.spec_from_loader(l.name,l);m=importlib.util.module_from_spec(s);l.exec_module(m)
r=tk.Tk();erros=[];r.report_callback_exception=lambda *e:erros.append(e)
with patch('atualizacoes.iniciar'):
 a=m.AplicativoVisual(r)
try:
 r.geometry('1250x800');r.update()
 assert len(a._selecoes_integradas)==4
 from tabelas_integradas import selecionar
 a.sisbajud_vars['minutar'].set(True);a.atualizar_opcoes();r.update()
 from minutar_sisbajud.servico import ler_planilha
 a.min_dados=[dict(linha=i+2,values=['JUIZ',f'150000{i+1}-00.2026.8.26.0090','MUNICÍPIO','EXECUTADO','52998224725','10,00'],processo=f'150000{i+1}-00.2026.8.26.0090',resultado='PENDENTE',erro='',pdf='') for i in range(5)]
 a.min_renderizar();r.update();t=a.min_tabela
 assert 'tree' in str(t['show']) and t.item('2','image')
 for estado in (1,4):
  t.selection_remove(t.get_children());selecionar(t,'2',caixa=True);selecionar(t,'6',estado,caixa=True)
  assert set(t.selection())==set(t.get_children())
 t.selection_set('2');t.focus('2')
 for n in range(1,8):
  a.min_editor.coluna='#'+str(n);a.min_editor.abrir();r.update();assert a.min_editor.entrada is not None,n;a.min_editor.cancelar()
 for key,valor in [('magistrado','NOVO JUIZ'),('exequente','NOVO EXEQUENTE'),('executado','NOVO EXECUTADO'),('documento','11144477735'),('valor','20,00'),('resultado','Conferido manualmente')]:a.min_editar('2',key,valor)
 assert a.min_dados[0]['values'][0]=='NOVO JUIZ'
 assert a.min_dados[0]['resultado']=='Conferido manualmente'
 a.sisbajud_vars['minutar'].set(False);a.atualizar_opcoes();a.sisbajud_vars['relacionamento'].set(True);a.atualizar_opcoes();r.update()
 assert a.rel_tabela.heading('relacionamento','text')=='Relacionamento'
 assert a.rel_tabela.heading('nome','text')=='Nome'
 from relacionamento_bancario.planilhas import preparar_registro
 row=preparar_registro('1500001-00.2026.8.26.0090','52998224725',2);row.update(nome_esperado='EXECUTADO',consulta_nome=True,consulta_relacionamento=True)
 a.rel_dados=[row];a.rel_renderizar();r.update()
 for coluna,valor in [('nome_esperado','NOVO NOME'),('nome_encontrado','NOME ENCONTRADO'),('relacionamento','SEM RELACIONAMENTO'),('nome','NOME VALIDADO'),('resultado','Observação manual')]:a.rel_salvar_edicao('2',coluna,valor)
 from tabelas_integradas import editar_badge
 editar_badge(a,a.rel_tabela,'2','relacionamento');r.update();assert a.rel_editor.entrada is not None;a.rel_editor.cancelar()
 assert row['resultado_nome']=='NOME VALIDADO' and row['detalhe']=='Observação manual'
 a.sisbajud_vars['relacionamento'].set(False);a.atualizar_opcoes();a.sisbajud_vars['desdobrar'].set(True);a.atualizar_opcoes();r.update()
 a.des_dados=[dict(linha=2,processo='1500001-00.2026.8.26.0090',observacao='',resultado='Pronto para consultar',estado='PENDENTE',ordens=[],pdf='',data_hora='')];a.des_renderizar();r.update()
 a.des_editor.confirmar('2','observacao','Conferido');a.des_editor.confirmar('2','resultado','Anotação manual');assert a.des_dados[0]['resultado']=='Anotação manual'
 assert not erros,erros
 print('PASSOU: quatro tabelas, caixas, Ctrl/Shift, sete campos do Minutar, colunas Relacionamento/Nome e edição de Consultas/Desdobramento.')
finally:
 a._controle_sair.set();a.fechar_aviso_controle()
 for timer in r.tk.call('after','info'):r.after_cancel(timer)
 r.destroy()
