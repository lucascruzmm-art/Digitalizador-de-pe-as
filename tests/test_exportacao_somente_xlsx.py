"""Exportação de todas as rotinas gera XLSX real, mesmo com nome CSV digitado."""
import sys,ast,tempfile
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import Mock,patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
import test_saj_continuidade as a
m=a.m;base=Path(__file__).resolve().parents[1];sys.path.insert(0,str(base))
from openpyxl import load_workbook
from relacionamento_bancario import planilhas as rel
from desdobramento_sem_transferencia import planilhas as des
from desdobrar_ordens import regras
registro=dict(linha=2,processo='1500001-00.2026.8.26.0090',documento='01234567890',documento_original='01234567890',resultado='Concluído',status='NEGATIVO',ordens=[])
with tempfile.TemporaryDirectory() as d:
 for nome,exportador in [('relacionamento',rel.exportar_excel),('desdobramento',des.exportar_excel),('desdobrar',regras.exportar_excel)]:
  destino=Path(d)/(nome+'.csv');exportador(destino,[registro])
  assert not destino.exists() and destino.with_suffix('.xlsx').is_file()
  w=load_workbook(destino.with_suffix('.xlsx'));assert w.active.max_row==2;w.close()
 for nome,modelo in [('modelo_rel',rel.modelo_excel),('modelo_des',des.modelo_excel)]:
  destino=Path(d)/(nome+'.csv');modelo(destino)
  assert not destino.exists();w=load_workbook(destino.with_suffix('.xlsx'));w.close()
 # Não sobrescreve entrada.xlsx ao normalizar o nome entrada.csv.
 entrada=Path(d)/'entrada.xlsx';entrada.write_bytes(b'entrada preservada')
 app=object.__new__(m.AplicativoVersao11);app.executando=False;app.root=None
 app.salvar_edicao_codigo=Mock(return_value=True);app.tabela=NS(get_children=lambda:['1'])
 app.planilha=NS(get=lambda:str(entrada))
 with patch.object(m.principal.filedialog,'asksaveasfilename',return_value=str(entrada.with_suffix('.csv'))) as dialogo,patch.object(m.principal.messagebox,'showerror') as erro:
  app.exportar_relatorio();erro.assert_called_once()
  assert dialogo.call_args.kwargs['filetypes']==[('Excel','*.xlsx')]
 assert entrada.read_bytes()==b'entrada preservada'
 assert not list(Path(d).glob('*.csv'))
# A opção CSV não existe em nenhum diálogo de SALVAR das rotinas distribuídas.
for p in [base/'robosisbajud_integrado_5func_v1.PY',base/'integracao_relacionamento.py',base/'integracao_desdobramento.py',base/'relacionamento_bancario/robo_relacionamento.py',base/'desdobramento_sem_transferencia/robo_desdobramento.py',base/'desdobrar_ordens/robo_desdobrar.py']:
 for node in ast.walk(ast.parse(p.read_text(encoding='utf-8-sig'))):
  if isinstance(node,ast.Call) and isinstance(node.func,ast.Attribute) and node.func.attr=='asksaveasfilename':
   kw={k.arg:k.value for k in node.keywords}
   assert ast.literal_eval(kw['defaultextension'])=='.xlsx'
   assert '.csv' not in ast.unparse(kw.get('filetypes',ast.Constant(''))).lower(),p
print('PASSOU: relatórios e modelos XLSX reais em todas as rotinas, extensão manual corrigida, entrada protegida, nenhum diálogo de salvar oferece CSV; leitura de arquivos antigos permanece disponível.')
