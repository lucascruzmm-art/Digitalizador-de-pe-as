"""Interface real com serviço substituto, sem acesso ao Sisbajud."""
import sys,tempfile
from pathlib import Path
from unittest.mock import patch,Mock
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from openpyxl import Workbook,load_workbook
import robo_relacionamento as app
P1='1500001-00.2026.8.26.0090';P2='1500002-00.2026.8.26.0090'
def main():
 with tempfile.TemporaryDirectory() as tmp:
  pasta=Path(tmp);app.DIR_CONFIG=pasta/'config'
  r=app.Aplicativo();erros=[];r.report_callback_exception=lambda *e:erros.append(e)
  try:
   r.update();entrada=pasta/'entrada.xlsx';wb=Workbook();ws=wb.active;ws.append(['Processo','Documento']);ws.append([P1,'01234567000189']);ws.append([P2,'01234567890']);wb.save(entrada)
   antes=entrada.read_bytes()
   with patch.object(app.filedialog,'askopenfilename',return_value=str(entrada)):r.carregar()
   r.update();assert len(r.registros)==2 and len(r.tabela.get_children())==2
   r.pasta.set(str(pasta/'saidas'));r.tabela.selection_set('2')
   alvos=[];tarefas=[]
   class ThreadTeste:
    def __init__(self,target,daemon):self.target=target
    def start(self):tarefas.append(self.target)
   def executar(endereco,ident,dados,saida,**kw):
    alvos.append(kw['processos'])
    for d in dados:
     if d['processo'] in kw['processos']:d['resultado']='SEM RELACIONAMENTO' if d['processo']==P1 else 'COM RELACIONAMENTO'
    kw['evento']('linhas',dados);kw['evento']('pasta',str(pasta/'saidas'))
    return {'motivo':'CONCLUIDO','resultado_excel':pasta/'saidas/RESULTADO.xlsx'}
   with patch.object(app.threading,'Thread',ThreadTeste),patch.object(app,'executar_sessao',side_effect=executar):
    r.iniciar('selecionados');assert r.ocupado and r.rodando
    assert all(str(c.cget('state'))=='disabled' for c in r.controles)
    tarefas.pop()();r.eventos();r.update()
    assert alvos==[{P1}] and r.registros[0]['resultado']=='SEM RELACIONAMENTO'
    assert not r.ocupado and not r.rodando
    r.iniciar('pendentes');tarefas.pop()();r.eventos();r.update();assert alvos[-1]=={P2}
   saida=pasta/'exportado.xlsx'
   with patch.object(app.filedialog,'asksaveasfilename',return_value=str(saida)):r.exportar()
   w=load_workbook(saida);assert w.active['C2'].value=='SEM RELACIONAMENTO' and w.active['C3'].value=='COM RELACIONAMENTO';w.close()
   assert entrada.read_bytes()==antes
   with patch.object(app.filedialog,'asksaveasfilename',return_value=str(entrada)),patch.object(app.messagebox,'showerror') as msg:r.exportar();msg.assert_called_once()
   r.fila.put(('abas',[dict(id='aba1',titulo='Sisbajud',url='https://sisbajud.cnj.jus.br/minuta')]))
   r.eventos();r.update();assert r.combo.current()==0
   for largura,altura in ((1366,768),(1220,760),(1000,680)):
    r.geometry(f'{largura}x{altura}');r.update();assert r.tabela.winfo_width()>600
   assert not erros,erros
   print('PASSOU: Tk real, carga Excel, seleção, execução/retomada pendentes com serviço simulado, controles, aba do navegador, exportação e proteção da entrada em três tamanhos.')
  finally:
   for tarefa in r.tk.call('after','info'):r.after_cancel(tarefa)
   r.destroy()
if __name__=='__main__':main()
