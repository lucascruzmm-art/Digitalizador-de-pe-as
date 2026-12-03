"""Interface real com motor simulado: retomar, editar quatro colunas e excluir várias."""
import importlib.machinery,importlib.util,tkinter as tk
from pathlib import Path
from unittest.mock import patch,Mock
b=Path(__file__).resolve().parents[1]
loader=importlib.machinery.SourceFileLoader('retomada_ui',str(b/'robosisbajud_integrado_5func_v1.PY'))
spec=importlib.util.spec_from_loader(loader.name,loader);m=importlib.util.module_from_spec(spec);loader.exec_module(m)
r=tk.Tk();a=m.AplicativoVersao11(r);clock=[100.];chamadas=[]
try:
 r.state('normal');r.geometry('1366x768+0+0');r.update()
 for v in a.acoes_vars.values():v.set(False)
 a.subopcoes_vars['sigilo']['decisao'].set(False);a.subopcoes_vars['transicao']['transicao_fila'].set(False)
 a.acoes_vars['liberacao'].set(True)
 a.assinatura_conferencia=Mock(return_value=('sessao',));a.conferencia=('sessao',)
 for n in range(1,4):
  iid=str(n);proc=f'150000{n}-00.2026.8.26.0090'
  a.registros[iid]=dict(linha=n+1,processo=proc,status='PARCIAL',codigo='939',erro='',pdf='',resultado='')
  a.tabela.insert('','end',iid=iid,values=(proc,'PARCIAL','939','Pronto'))
 a.definir_executando(False)
 class ThreadImediata:
  def __init__(self,target,daemon):self.target=target
  def start(self):self.target()
 class MotorTeste:
  def __init__(self,parar,evento):self.evento=evento
  def executar(self,tarefas,acoes,inicio):
   chamadas.append(tarefas)
   for n,(iid,reg) in enumerate(tarefas,1):
    self.evento('linha',(iid,'Em execução'));self.evento('atual',f'{n}/{len(tarefas)} • {reg["processo"]}')
    clock[0]+=10
    if len(chamadas)==1 and iid=='2':
     self.evento('checkpoint_acao',(iid,'liberacao',True))
     self.evento('linha',(iid,'Erro ao limpar após liberar'));return
    self.evento('linha',(iid,'Concluído: OK'));self.evento('progresso',n/len(tarefas)*100)
 with patch.object(m,'MotorIntegrado',MotorTeste),patch.object(m.threading,'Thread',ThreadImediata),patch.object(m.principal,'validar_referencias',return_value=[]),patch.object(m.time,'monotonic',side_effect=lambda:clock[0]):
  a.iniciar(True);a.poll()
  assert not a.executando and a.metricas.valores(999)==(20,1,1,20)
  assert str(a.btn_retomar.cget('state'))=='normal'
  # Editar o texto de Resultado não cria sucesso no controle do lote.
  a.tabela.focus('2');a.editar_coluna('resultado');a.editor_codigo.delete(0,'end');a.editor_codigo.insert(0,'Concluído: anotação manual');assert a.salvar_edicao_codigo()
  assert a.lote_retomavel.pendentes(a.registros)==['2','3']
  clock[0]=300;a.retomar_lote();a.poll()
  assert [iid for iid,_ in chamadas[1]]==['2','3']
  assert chamadas[1][0][1]['_retomada_concluidas']==('liberacao',)
  assert a.metricas.valores(999)==(40,3,0,40/3)
  assert a.atual.get().startswith('3/3')
  assert str(a.btn_retomar.cget('state'))=='disabled'
 # Todas as colunas editáveis inclusive Código sem Juntar PDF.
 for coluna,texto in [('processo','1500999-00.2026.8.26.0090'),('status','Texto livre'),('codigo','938'),('resultado','Observação manual')]:
  a.tabela.focus('3');a.editar_coluna(coluna);assert a.editor_codigo is not None
  a.editor_codigo.delete(0,'end');a.editor_codigo.insert(0,texto);assert a.salvar_edicao_codigo()
  assert a.tabela.set('3',coluna)==texto
 assert a.registros['3']['observacao']=='Texto livre'
 assert a.edicoes_manuais[4]['processo']=='1500999-00.2026.8.26.0090'
 # Erro de entrada conserva editor/registro. Esc cancela sem alterar.
 a.tabela.focus('3');a.editar_coluna('processo');a.editor_codigo.delete(0,'end');a.editor_codigo.insert(0,'123')
 with patch.object(m.principal.messagebox,'showerror') as aviso:
  assert not a.salvar_edicao_codigo();aviso.assert_called_once()
 a.cancelar_edicao_codigo();assert a.registros['3']['processo']=='1500999-00.2026.8.26.0090'
 # Conferir a mesma planilha mantém as quatro edições da sessão.
 from tempfile import TemporaryDirectory
 from openpyxl import Workbook
 with TemporaryDirectory() as pasta:
  arquivo=Path(pasta)/'processos.xlsx';livro=Workbook();folha=livro.active
  folha.append(['Processo','Status'])
  for n in range(1,4):folha.append([f'150000{n}-00.2026.8.26.0090','PARCIAL'])
  livro.save(arquivo);livro.close()
  a.planilha.set(str(arquivo));a.planilha_carregada=str(arquivo.resolve())
  a.assinatura_conferencia.return_value=(str(arquivo.resolve()),)
  a.conferir()
  linhas={reg['linha']:iid for iid,reg in a.registros.items()}
  reg=a.registros[linhas[4]]
  assert reg['processo']=='1500999-00.2026.8.26.0090' and reg['status']=='Texto livre' and reg['codigo']=='938'
  assert a.tabela.set(linhas[4],'resultado')=='Observação manual'
 # Ctrl+A e remoção múltipla reaproveitam a exclusão aprovada.
 assert str(a.tabela.cget('selectmode'))=='extended'
 a.selecionar_todos_processos();assert len(a.tabela.selection())==3
 a.tabela.selection_set((linhas[2],linhas[4]));a.excluir_selecionados()
 assert list(a.tabela.get_children())==[linhas[3]] and list(a.registros)==[linhas[3]]
 assert len(a.excluidas)==2
 r.deiconify();r.update()
 from PIL import ImageGrab
 ImageGrab.grab().save(str(b.parent/'interface_1_3_22.png'))
 print('PASSOU: retomada inclusiva sem linhas concluídas, relógio cumulativo sem pausa, checkpoints, Resultado sem fabricar sucesso, edição de quatro colunas, validação e exclusão múltipla.',flush=True)
finally:r.destroy()
