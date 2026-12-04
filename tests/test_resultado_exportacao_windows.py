"""Resultado na tabela, snapshots da fila e exportação CSV/XLSX preservam os textos."""
import importlib.machinery,importlib.util,tkinter as tk,csv
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from openpyxl import load_workbook
b=Path(__file__).resolve().parents[1]
loader=importlib.machinery.SourceFileLoader('resultado_ui',str(b/'robosisbajud_integrado_5func_v1.PY'))
spec=importlib.util.spec_from_loader(loader.name,loader);m=importlib.util.module_from_spec(spec);loader.exec_module(m)
r=tk.Tk();a=m.AplicativoVersao11(r)
try:
 acoes=('juntada','transicao','peticoes','sigilo','liberacao')
 resumos={'juntada':{'quantidade':1},'transicao':{'quantidade':1},'peticoes':{'quantidade':2,'nao_identificadas':0},'sigilo':{'quantidade':1},'liberacao':{'realizada':True}}
 texto=m.resultado_concluido(acoes,resumos)
 assert texto=='Concluído: 1 documento juntado | 1 Pendência de Transição de Fila fechada | 2 petições com sigilo removido | 1 decisão com sigilo removido | Todas as peças liberadas'
 a.registros['1']=dict(linha=2,processo='1500001-00.2026.8.26.0090',status='PARCIAL',codigo='939',erro='',resultado='')
 a.tabela.insert('','end',iid='1',values=(a.registros['1']['processo'],'PARCIAL','939','Pronto'))
 a.lote_retomavel=m.LoteRetomavel(['1'],('sessao',),acoes)
 a.definir_executando(True)
 for acao,resumo in resumos.items():a.evento('checkpoint_resumo',('1',acao,resumo))
 a.evento('linha',('1',texto));a.evento('fim',None);a.poll()
 assert a.tabela.set('1','resultado')==texto
 assert a.metricas.valores(m.time.monotonic())[1:3]==(1,0)
 assert a.lote_retomavel.resumos['1']['peticoes']['quantidade']==2
 with TemporaryDirectory() as pasta:
  for extensao in ('csv','xlsx'):
   arquivo=Path(pasta)/('relatorio.'+extensao)
   with patch.object(m.principal.filedialog,'asksaveasfilename',return_value=str(arquivo)),patch.object(m.principal.messagebox,'showinfo'):
    a.exportar_relatorio()
   if extensao=='csv':
    with arquivo.open(encoding='utf-8-sig',newline='') as f:assert list(csv.reader(f,delimiter=';'))[1][4]==texto
   else:
    livro=load_workbook(arquivo);assert livro.active.cell(2,5).value==texto;livro.close()
 # Erro resumido mantém contador/fila e o mesmo texto nas exportações.
 erro=m.resultado_erro(('peticoes','sigilo','liberacao'),['peticoes'])
 a.definir_executando(True)
 a.evento('linha',('1',erro));a.evento('fim',None);a.poll()
 assert a.tabela.set('1','resultado')==erro
 assert a.metricas.valores(m.time.monotonic())[1:3]==(0,1)
 assert a.lote_retomavel.somente_erros(a.registros)==['1']
 with TemporaryDirectory() as pasta:
  for extensao in ('csv','xlsx'):
   arquivo=Path(pasta)/('erro.'+extensao)
   with patch.object(m.principal.filedialog,'asksaveasfilename',return_value=str(arquivo)),patch.object(m.principal.messagebox,'showinfo'):
    a.exportar_relatorio()
   if extensao=='csv':
    with arquivo.open(encoding='utf-8-sig',newline='') as f:assert list(csv.reader(f,delimiter=';'))[1][4]==erro
   else:
    livro=load_workbook(arquivo);assert livro.active.cell(2,5).value==erro;livro.close()
 # Ausência também permanece um sucesso na tabela/contadores.
 vazio=m.resultado_concluido(('peticoes','sigilo'),{'peticoes':{'quantidade':0},'sigilo':{'quantidade':0}})
 assert vazio=='Concluído: sem petições sigilosas | sem decisão sigilosa'
 a.evento('linha',('1',vazio));a.poll()
 assert a.tabela.set('1','resultado')==vazio
 print('PASSOU: Resultado combinado na tabela e relatórios CSV/XLSX; checkpoint de quantidades e sucesso sem trabalho preservados.',flush=True)
finally:r.destroy()
