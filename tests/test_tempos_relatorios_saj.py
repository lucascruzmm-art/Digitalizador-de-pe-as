"""Tempo total/líquido, pausas, continuação e leitura real dos relatórios XLSX/CSV."""
import sys,csv,tempfile
from pathlib import Path
from datetime import datetime,timedelta
from unittest.mock import Mock,patch
from types import SimpleNamespace as NS
sys.path.insert(0,str(Path(__file__).resolve().parent))
import test_saj_continuidade as a
m=a.m;r=m.relatorio_tempos
x=r.MetricasExecucao();epoch=1735689600
x.iniciar(100,epoch)
x.registrar('linha',('1','Concluído: sem peças'),130)
x.registrar('linha',('2','Erro SAJ'),150)
x.registrar('linha',('3','Interrompido'),155)
x.registrar('fim',{'motivo':'PAUSA'},160)
s=x.resumo(200)
assert (s['total'],s['liquido'],s['finalizados'],s['media_total'],s['media_liquida'])==(100,60,2,50,30)
assert s['fim'] is None and s['estado']=='Pausada'
x.retomar(260)
x.registrar('linha',('3','Concluído'),280)
x.registrar('linha',('3','Concluído'),281)
x.registrar('fase','Execução encerrada: 1 concluídos; 0 com erro',300)
x.registrar('fim',{'motivo':''},300)
s=x.resumo(9999)
assert (s['total'],s['liquido'],s['finalizados'])==(200,100,3)
assert s['media_total']==200/3 and s['media_liquida']==100/3
assert s['fim']-s['inicio']==timedelta(seconds=200) and s['estado']=='Concluída'
x.encerrar(9999);assert x.resumo(9999)['liquido']==100
# Parada técnica e emergência: intervalo parado fora do líquido; recuperações
# automáticas sem evento de pausa permanecem dentro do período de execução.
y=r.MetricasExecucao();y.iniciar(1000,epoch)
y.registrar('linha',('1','Erro SAJ'),1020);y.registrar('pausa_saj','indisponível',1030)
y.registrar('fim',{'motivo':'SAJ'},1050)
assert y.resumo(1090)['liquido']==30 and y.resumo(1090)['total']==90
y.retomar(1100);y.registrar('linha',('2','Concluído'),1120);y.registrar('fim',{'motivo':'EMERGENCIA'},1140)
assert y.resumo(1200)['liquido']==70 and y.resumo(1200)['total']==200
assert y.resumo(1200)['media_liquida']==35
# Iniciar lote zera somente a execução nova; relatório sem resultados não divide por zero.
y.iniciar(1500,epoch+500);assert y.resumo(1500)['finalizados']==0 and y.resumo(1500)['media_total'] is None
z=r.MetricasExecucao();assert z.resumo(100)['inicio'] is None
cab=['Linha na planilha','Processo','STATUS','Código','Resultado'];linhas=[['2','1500001-00.2026.8.26.0090','=1+1','938','Concluído']]
with tempfile.TemporaryDirectory() as d:
 from openpyxl import load_workbook
 for acao in m.ACOES:
  caminho=Path(d)/(acao+'.xlsx');r.exportar(caminho,cab,linhas,s,[m.principal.NOMES_ACOES[acao]])
  wb=load_workbook(caminho);assert wb.sheetnames==['Resultados','Resumo da execução']
  assert wb['Resultados']['C2'].data_type=='s' and wb['Resultados']['C2'].value=='=1+1'
  info=dict(wb['Resumo da execução'].values)
  assert info['Tempo total decorrido']==timedelta(seconds=200)
  assert info['Tempo líquido de execução']==timedelta(seconds=100)
  assert info['Processos finalizados']==3
  assert info['Data e hora de término']-info['Data e hora de início']==timedelta(seconds=200)
  assert info['Funções SAJ']==m.principal.NOMES_ACOES[acao]
  wb.close()
 caminho=Path(d)/'resultado.csv';r.exportar(caminho,cab,linhas,s,['Liberar peças'])
 with caminho.open(encoding='utf-8-sig',newline='') as arq:linhas_csv=list(csv.DictReader(arq,delimiter=';'))
 assert linhas_csv[0]['Tempo total decorrido']=='00:03:20'
 assert linhas_csv[0]['Tempo líquido de execução']=='00:01:40'
 assert linhas_csv[0]['STATUS']=="'=1+1" and linhas_csv[0]['Processo']==linhas[0][1]
 # Mais de 24 horas: formato de duração não reinicia no dia seguinte.
 grande=dict(s,total=360001,liquido=360000,media_total=None,media_liquida=None)
 caminho=Path(d)/'longo.xlsx';r.exportar(caminho,cab,linhas,grande)
 wb=load_workbook(caminho);assert dict(wb['Resumo da execução'].values)['Tempo líquido de execução']==timedelta(hours=100);wb.close()
 # Caminho real do botão Exportar: consome a fila e acrescenta resumo comum.
 app=object.__new__(m.AplicativoVersao11);app.executando=False;app.salvar_edicao_codigo=Mock(return_value=True)
 app.tabela=NS(get_children=lambda:['1'],set=lambda *args:'Concluído')
 app.registros={'1':dict(linha=2,processo=linhas[0][1],status='NEGATIVO',codigo='938')}
 app.acoes_vars={a:NS(get=lambda:False) for a in m.ACOES};app.acoes_vars['liberacao']=NS(get=lambda:True)
 app.lote_retomavel=NS(acoes=('liberacao',));app.metricas=x;app.root=None;app.consumir_metricas=Mock();app.estado=NS(set=Mock());app.evento=Mock()
 caminho=Path(d)/'interface.xlsx'
 with patch.object(m.principal.filedialog,'asksaveasfilename',return_value=str(caminho)),patch.object(m.principal.messagebox,'showinfo'),patch.object(m.principal.messagebox,'showerror') as erro,patch.object(m.time,'monotonic',return_value=9999):
  app.exportar_relatorio();erro.assert_not_called()
 app.consumir_metricas.assert_called_once();wb=load_workbook(caminho);assert 'Resumo da execução' in wb.sheetnames;wb.close()
print('PASSOU: total inclui pausas, líquido exclui pausa/SAJ/emergência, Continuar acumula, início novo zera, término congela, médias incluem erros, XLSX/CSV reais e exportador de todas as ações SAJ.')
