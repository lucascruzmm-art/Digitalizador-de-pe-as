"""Tk/Windows real: cabeçalho Observação, texto livre, exportação e diálogo tardio."""
import importlib.machinery,importlib.util,tkinter as tk,tempfile,threading,time
from pathlib import Path
from unittest.mock import Mock,patch
from openpyxl import Workbook,load_workbook
base=Path(__file__).resolve().parents[1]
loader=importlib.machinery.SourceFileLoader('integrado1330_ui',str(base/'robosisbajud_integrado_5func_v1.PY'))
spec=importlib.util.spec_from_loader(loader.name,loader);m=importlib.util.module_from_spec(spec);loader.exec_module(m)
r=tk.Tk();erros=[];r.report_callback_exception=lambda *e:erros.append(e)
a=m.AplicativoVisual(r)
m.principal.messagebox.showinfo=Mock()
m.principal.messagebox.showerror=Mock(side_effect=lambda titulo,texto,**kw:(_ for _ in ()).throw(AssertionError(texto)))
try:
 r.state('normal');r.geometry('1366x768+0+0');r.update()
 with tempfile.TemporaryDirectory() as tmp:
  p=Path(tmp); f=p/'obs.xlsx';wb=Workbook();ws=wb.active;ws.append(['Número do Processo','Observação']);ws.append(['1506296-66.2022.8.26.0090',' Texto livre com ação.\nOutra linha. ']);wb.save(f)
  for v in a.acoes_vars.values():v.set(False)
  a.subopcoes_vars['sigilo']['decisao'].set(False);a.subopcoes_vars['transicao']['transicao_fila'].set(False)
  a.acoes_vars['observacao'].set(True);a.atualizar_opcoes()
  assert a.tabela.heading('status','text')=='Observação'
  a.planilha.set(str(f));a.conferir();r.update()
  assert len(a.registros)==1
  iid=next(iter(a.registros));a.tabela.focus(iid);a.tabela.selection_set(iid)
  a.editar_status();a.editor_codigo.delete(0,'end');a.editor_codigo.insert(0,'Observação editada com atenção');assert a.salvar_edicao_codigo()
  assert a.registros[iid]['observacao']=='Observação editada com atenção'
  saida=p/'relatorio.xlsx'
  with patch.object(m.principal.filedialog,'asksaveasfilename',return_value=str(saida)):a.exportar_relatorio()
  resultado=load_workbook(saida);assert resultado.active['C1'].value=='Observação';assert resultado.active['C2'].value=='Observação editada com atenção';resultado.close()
  f2=p/'combinada.xlsx';wb=Workbook();ws=wb.active;ws.append(['Processo','Status','Observação']);ws.append(['1506296-66.2022.8.26.0090','SEM RELACIONAMENTO','Texto próprio da observação']);wb.save(f2)
  (p/'1506296-66.2022.8.26.0090.pdf').write_bytes(b'%PDF-1.4\n')
  a.acoes_vars['juntada'].set(True);a.atualizar_opcoes();a.planilha.set(str(f2));a.pasta.set(str(p));a.conferir();r.update()
  assert a.tabela.heading('status','text')=='Status'
  reg=next(iter(a.registros.values()));assert not reg['erro'] and reg['codigo']=='938' and reg['observacao']=='Texto próprio da observação'
  # Editar o Status de PARCIAL para NEGATIVO deve trocar 939 por 938.
  iid=next(iter(a.registros));a.tabela.focus(iid);a.tabela.selection_set(iid)
  for status,codigo in [('PARCIAL','939'),('NEGATIVO','938')]:
   a.editar_status();a.editor_codigo.delete(0,'end');a.editor_codigo.insert(0,status);assert a.salvar_edicao_codigo()
   reg=a.registros[iid];assert not reg['erro'] and reg['codigo']==codigo and reg['observacao']=='Texto próprio da observação'
  with patch.object(m.principal.filedialog,'asksaveasfilename',return_value=str(saida)):a.exportar_relatorio()
  resultado=load_workbook(saida);assert resultado.active['F1'].value=='Observação';assert resultado.active['F2'].value=='Texto próprio da observação';resultado.close()
 assert not erros,erros
finally:
 for tarefa in r.tk.call('after','info'):r.after_cancel(tarefa)
 r.destroy()
# Diálogo nativo real, reconhecido pelo título e pelo proprietário SAJ.
r=tk.Tk();r.title('Sistema de Automação da Justiça - Primeiro Grau');r.geometry('800x600+0+0');r.update()
d=tk.Toplevel(r);d.title('Pendências e Prazos do Processo');d.geometry('500x250+100+100');d.transient(r);d.attributes('-topmost',True)
fechamentos=[]
def fechar(e=None):fechamentos.append('enter');d.destroy()
# Barra interna clicável como a captura do SAJ; a decoração NC do Tk/Wine
# não representa a barra interna mostrada pelo usuário.
legenda=tk.Label(d,text='Pendências e Prazos do Processo',bg='#333333',fg='white',anchor='w',padx=5,pady=8)
legenda.pack(fill='x');legenda.bind('<Button-1>',lambda e:d.focus_force())
d.bind('<Return>',fechar);d.focus_force();r.update()
x=m.principal.Motor(threading.Event(),lambda *args:None);x._dispensar_pendencias=True
x.aguardar=lambda segundos:(r.update(),time.sleep(min(segundos,.05)))
x.localizar_titulo_pendencias_para_ativar=lambda:(legenda.winfo_rootx()+legenda.winfo_width()//2,legenda.winfo_rooty()+legenda.winfo_height()//2) if d.winfo_exists() else None
try:
 x.verificar();r.update();assert fechamentos==['enter'],fechamentos
finally:
 for tarefa in r.tk.call('after','info'):r.after_cancel(tarefa)
 r.destroy()
print('PASSOU: interface Observação, edição/exportação, planilha combinada SEM RELACIONAMENTO 938 sem misturar texto; Enter em diálogo nativo real do SAJ simulado.')
