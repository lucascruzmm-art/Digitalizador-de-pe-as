"""Integração real Tk: modos, período, thread, retomada e relatório."""
import copy,importlib.machinery,importlib.util,tempfile,threading,time,tkinter as tk
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from openpyxl import Workbook,load_workbook
b=Path(__file__).resolve().parents[1]
loader=importlib.machinery.SourceFileLoader('des_integrado_test',str(b/'robosisbajud_integrado_5func_v1.PY'))
spec=importlib.util.spec_from_loader(loader.name,loader);m=importlib.util.module_from_spec(spec);loader.exec_module(m)
r=tk.Tk();erros=[];r.report_callback_exception=lambda *e:erros.append(e)
a=m.AplicativoVisual(r)
def esperar():
 prazo=time.monotonic()+8
 while (a.executando or a.des_operando) and time.monotonic()<prazo:r.update();time.sleep(.02)
 r.update();assert not a.executando and not a.des_operando
try:
 r.geometry('1366x850');r.update();saj_metricas=a.metricas
 a.planilha.set('C:/entrada_saj.xlsx');a.pasta.set('C:/pdfs_saj');a.conferencia=('saj aprovado',)
 a.sisbajud_vars['desdobrar'].set(True);a.atualizar_opcoes();r.update()
 assert a._des_modo and not a._rel_modo and not any(v.get() for v in a.acoes_vars.values())
 assert a.des_frame.winfo_ismapped() and not a.rel_frame.winfo_ismapped() and not a.tabela.winfo_ismapped()
 assert a.des_tabela['columns']==('processo','observacao','resultado');a.validar_acoes_disponiveis()
 _,planilhas,_=a.des_backend()
 # O pacote do relacionamento permanece separado dos imports do avulso.
 from relacionamento_bancario import planilhas as rel_planilhas
 assert rel_planilhas is not planilhas
 with tempfile.TemporaryDirectory() as temp:
  a.des_config_dir=Path(temp)/'config'
  entrada=Path(temp)/'entrada.xlsx';w=Workbook();w.active.append(['Processo'])
  for i in (1,2,3):w.active.append([f'150000{i}0020268260090'])
  w.save(entrada);w.close();original=entrada.read_bytes()
  a.planilha.set(str(entrada));a.pasta.set(temp);a.conferir();assert len(a.des_dados)==3
  a.des_data_inicial.set('01/09/2026');a.des_data_final.set('10/12/2026')
  a.planilha.set(str(entrada.with_name('outra.xlsx')))
  with patch.object(m.principal.messagebox,'showerror') as aviso:a.iniciar(True);aviso.assert_called_once()
  a.planilha.set(str(entrada));a.conferir();assert len(a.des_dados)==3
  a.des_data_inicial.set('');a.des_data_final.set('')
  with patch.object(m.principal.messagebox,'showerror') as aviso:a.iniciar(True);aviso.assert_called_once()
  assert not a.executando
  a.des_data_inicial.set('01/09/2026');a.des_data_final.set('10/12/2026')
  conexoes=[]
  def abrir(endpoint,perfil):conexoes.append((endpoint,perfil));return 'Navegador de teste'
  nav=SimpleNamespace(abrir_navegador=abrir,listar_abas=lambda e:[dict(id='ordens',titulo='Sisbajud',url='https://sisbajud.cnj.jus.br/ordem-judicial')])
  with patch.object(a,'des_backend',return_value=(nav,planilhas,None)):
   a.des_navegador(True);esperar();a.des_navegador();esperar()
  assert conexoes[0][1]==a.rel_config_dir/'perfil_navegador'
  assert a.des_combo.current()==0
  chamadas=[];thread_ui=threading.get_ident()
  def executar(endpoint,aba,dados,pasta,**kw):
   assert threading.get_ident()!=thread_ui and aba=='ordens'
   chamadas.append(dict(processos=set(kw['processos']),periodo=kw['periodo'],dados=copy.deepcopy(dados)))
   n=len(chamadas);destino=Path(pasta)/f'Execucao_{n:03}';destino.mkdir();kw['evento']('pasta',str(destino));kw['evento']('fase','Etapa simulada')
   if n==4:assert all(not v['observacao'] and not v['ordens'] for v in dados)
   for i,row in enumerate(dados):
    if row['processo'] not in kw['processos']:continue
    estado=('CONCLUIDO' if i==0 else 'ERRO' if i==1 else 'AGUARDANDO') if n==1 else 'CONCLUIDO'
    obs=('NEGATIVO/PARCIAL' if i==0 else 'IRRISÓRIO' if i==1 else '') if n==1 else 'PARCIAL'
    row.update(estado=estado,observacao=obs,resultado='Concluído: 2/2 ordens' if estado=='CONCLUIDO' else 'Erro no PDF' if estado=='ERRO' else 'Consolidando respostas',ordens=[])
    if estado=='CONCLUIDO':
     row['pdfs']=[str(destino/(row['processo']+s+'.pdf')) for s in ('',' (1)')]
     for p in row['pdfs']:Path(p).write_bytes(b'%PDF-1.4 simulado na fronteira UI/servico')
     row['pdf']='; '.join(row['pdfs'])
   kw['evento']('linhas',copy.deepcopy(dados));return dict(motivo='CONCLUIDO',resultado_excel=destino/'RESULTADO.xlsx')
  with patch.object(a,'des_backend',return_value=(None,planilhas,SimpleNamespace(executar_sessao=executar))):
   a.iniciar(True)
   assert str(a.des_entrada_inicial.cget('state'))=='disabled' and str(a.des_entrada_final.cget('state'))=='disabled'
   assert all('disabled' in v.state() for v in a.caixas_acoes_interface.values())
   esperar();assert chamadas[0]['periodo']==('01/09/2026','10/12/2026')
   assert a.des_dados[0]['observacao']=='NEGATIVO/PARCIAL'
   falha=a.des_dados[1]['processo'];pendente=a.des_dados[2]['processo']
   assert a.metricas.valores(time.monotonic())[1:3]==(1,1) and a.des_falhas=={falha}
   tempo=a.metricas.valores(time.monotonic())[0];time.sleep(.05);assert a.metricas.valores(time.monotonic())[0]==tempo
   a.retomar_erros();esperar();assert chamadas[1]['processos']=={falha}
   assert a.des_dados[0]['observacao']=='NEGATIVO/PARCIAL' and not a.des_falhas
   a.retomar_lote();esperar();assert chamadas[2]['processos']=={pendente}
   assert a.metricas.valores(time.monotonic())[1:3]==(3,0)
   saida=Path(temp)/'resultado.xlsx'
   with patch.object(m.principal.filedialog,'asksaveasfilename',return_value=str(saida)):a.exportar_relatorio()
   w=load_workbook(saida);assert w.active.max_column==3 and w.active.cell(2,2).value=='NEGATIVO/PARCIAL';assert 'Ordens' in w.sheetnames;w.close()
   assert entrada.read_bytes()==original
   a.des_data_inicial.set('01/10/2026')
   with patch.object(m.principal.messagebox,'showerror') as aviso:a.retomar_lote();aviso.assert_called_once()
   assert len(chamadas)==3
   a.iniciar(True);esperar();assert chamadas[3]['periodo']==('01/10/2026','10/12/2026')
  des_metricas=a.metricas;des_dados=copy.deepcopy(a.des_dados)
  a.sisbajud_vars['relacionamento'].set(True);a.atualizar_opcoes();r.update()
  assert a._rel_modo and not a._des_modo and a.rel_frame.winfo_ismapped() and not a.des_frame.winfo_ismapped()
  a.planilha.set('C:/entrada_rel.xlsx');a.pasta.set('C:/certidoes')
  a.rel_dados=[dict(linha=2,processo='1500001-00.2026.8.26.0090',documento='12345678901',resultado='COM RELACIONAMENTO',quantidade='1',detalhe='')];a.rel_renderizar()
  a.sisbajud_vars['desdobrar'].set(True);a.atualizar_opcoes();r.update()
  assert a._des_modo and not a._rel_modo and a.des_dados==des_dados and a.metricas is des_metricas
  assert a.planilha.get()==str(entrada) and a.des_data_inicial.get()=='01/10/2026'
  a.sisbajud_vars['desdobrar'].set(False);a.atualizar_opcoes();r.update()
  assert a.tabela.winfo_ismapped() and not a.rel_frame.winfo_ismapped() and not a.des_frame.winfo_ismapped()
  assert a.planilha.get()=='C:/entrada_saj.xlsx' and a.conferencia==('saj aprovado',) and a.metricas is saj_metricas
  a.sisbajud_vars['relacionamento'].set(True);a.atualizar_opcoes();r.update()
  assert len(a.rel_dados)==1 and a.planilha.get()=='C:/entrada_rel.xlsx'
 assert not erros,erros
 print('PASSOU: desdobramento integrado, datas, perfil compartilhado, thread, retomadas isoladas, timer, relatório, troca direta entre três modos e entrada preservada.')
finally:
 for tarefa in r.tk.call('after','info'):r.after_cancel(tarefa)
 r.destroy()
