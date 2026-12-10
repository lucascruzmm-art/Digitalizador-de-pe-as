"""Tela real, datas obrigatórias e worker simulado; nenhum site de tribunal."""
import sys,tempfile,time,threading,copy
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from openpyxl import Workbook,load_workbook
import robo_desdobramento as app


def main():
 with tempfile.TemporaryDirectory() as temp:
  app.DIR_CONFIG=Path(temp)/'config';r=app.Aplicativo();r.state('normal');r.deiconify();
  for _ in range(40):
   r.update();time.sleep(.05)
   if r.winfo_ismapped():break
  assert r.winfo_ismapped(),'Janela de teste não foi mapeada pelo Windows emulado'
  erros=[];r.report_callback_exception=lambda *e:erros.append(e)
  try:
   entrada=Path(temp)/'entrada.xlsx';wb=Workbook();wb.active.append(['Processo']);wb.active.append(['1500001-00.2026.8.26.0090']);wb.active.append(['1500002-00.2026.8.26.0090']);wb.save(entrada);wb.close();original=entrada.read_bytes()
   with patch.object(app.filedialog,'askopenfilename',return_value=str(entrada)):r.carregar()
   assert len(r.registros)==2 and tuple(r.tabela['columns'])==('processo','observacao','resultado')
   r.pasta.set(temp);r.abas=[dict(id='aba-selecionada',titulo='Ordens Judiciais',url='https://sisbajud.cnj.jus.br/ordem-judicial')];r.combo['values']=['Ordens Judiciais'];r.combo.current(0)
   with patch.object(app.messagebox,'showerror') as erro,patch.object(app,'executar_sessao') as motor:
    r.iniciar('todos');erro.assert_called_once();motor.assert_not_called()
   r.data_inicial.set('01/08/2026');r.data_final.set('30/09/2026')
   chamadas=[];ui_thread=threading.get_ident()
   def executar(endpoint,aba,dados,pasta,**kw):
    assert threading.get_ident()!=ui_thread and kw['periodo']==('01/08/2026','30/09/2026') and aba=='aba-selecionada'
    chamadas.append(kw);pasta=Path(pasta)/f'Execucao_{len(chamadas):03}';pasta.mkdir();kw['evento']('pasta',str(pasta))
    for i,row in enumerate(dados):
     if row['processo'] not in kw['processos']:continue
     row.update(observacao='NEGATIVO/PARCIAL' if i==0 else 'INTEGRAL',estado='CONCLUIDO' if i==0 or len(chamadas)>1 else 'ERRO',resultado='Concluído' if i==0 or len(chamadas)>1 else 'Erro! Teste')
    kw['evento']('linhas',copy.deepcopy(dados));kw['evento']('progresso',dict(pesquisados=len(kw['processos']),total=len(kw['processos'])))
    return dict(motivo='FINALIZADO COM ERROS' if len(chamadas)==1 else 'CONCLUIDO',resumo=dict(concluidos=1 if len(chamadas)==1 else 1,erros=1 if len(chamadas)==1 else 0,aguardando=0),resultado_excel=pasta/'RESULTADO.xlsx')
   def esperar():
    prazo=time.monotonic()+5
    while r.ocupado and time.monotonic()<prazo:r.update();time.sleep(.02)
    r.update();assert not r.ocupado
   with patch.object(app,'executar_sessao',side_effect=executar):
    r.iniciar('todos');esperar();assert r.registros[0]['observacao']=='NEGATIVO/PARCIAL';assert 'Erros: 1' in r.estado.get()
    primeiro=r.registros[0]['processo'];segundo=r.registros[1]['processo']
    r.iniciar('erros');esperar();assert chamadas[1]['processos']=={segundo} and primeiro not in chamadas[1]['processos']
    assert all(reg['estado']=='CONCLUIDO' for reg in r.registros)
   saida=Path(temp)/'resultado.xlsx'
   with patch.object(app.filedialog,'asksaveasfilename',return_value=str(saida)):r.exportar()
   wb=load_workbook(saida);assert wb.active.cell(1,2).value=='Observação' and wb.active.cell(2,2).value=='NEGATIVO/PARCIAL';wb.close();assert entrada.read_bytes()==original
   with patch.object(app.filedialog,'asksaveasfilename',return_value=str(entrada)),patch.object(app.messagebox,'showerror') as aviso:r.exportar();aviso.assert_called_once()
   for largura,altura in ((1366,850),(1220,820),(1000,720)):
    r.geometry(f'{largura}x{altura}');r.update();assert r.tabela.winfo_height()>80 and r.progresso.winfo_ismapped()
   assert not erros,erros
   print('PASSOU: tela real, entrada uma coluna, datas obrigatórias, worker, erros, tabela, exportação, entrada preservada e três tamanhos.')
  finally:
   for task in r.tk.call('after','info'):r.after_cancel(task)
   r.destroy()

if __name__=='__main__':main()
