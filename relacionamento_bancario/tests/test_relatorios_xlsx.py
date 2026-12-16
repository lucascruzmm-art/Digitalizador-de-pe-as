"""Relatórios XLSX, zeros, texto seguro e importação de históricos novos/antigos."""
import sys,tempfile
from pathlib import Path
from unittest.mock import Mock
sys.path.insert(0,str(Path(__file__).resolve().parent))
import test_persistencia as t
from openpyxl import load_workbook
with tempfile.TemporaryDirectory() as tmp:
 r=t.executar(t.dados(3),tmp);pasta=Path(r['pasta'])
 esperados={'RESULTADO_TOTAL.xlsx','RESULTADO_COM RELACIONAMENTO.xlsx','RESULTADO_SEM RELACIONAMENTO.xlsx'}
 assert esperados=={p.name for p in pasta.glob('*.xlsx')}
 assert not list(pasta.glob('*.csv'))
 geral=pasta/'RESULTADO_TOTAL.xlsx';campos,linhas=t.core.ler_relatorio(geral)
 assert len(linhas)==3 and linhas[0]['DOCUMENTO']=='01234567890'
 consultas=[]
 isolado=Path(tmp)/'historico.xlsx';isolado.write_bytes(geral.read_bytes())
 novo=t.executar(t.dados(3),tmp,historicos=[isolado],consultar=lambda *a:(consultas.append(1) or (3,Mock())))
 assert not consultas and novo['pesquisados']==3
 antigo=Path(tmp)/'historico.csv';t.core._csv_atomico(antigo,campos,([r[c] for c in campos] for r in linhas))
 novo=t.executar(t.dados(3),tmp,historicos=[antigo],consultar=lambda *a:(consultas.append(1) or (3,Mock())))
 assert not consultas and novo['pesquisados']==3
 seguro=Path(tmp)/'texto.xlsx';t.core._xlsx_atomico(seguro,['DOCUMENTO','DETALHE'],[['0000123','=1+1']])
 wb=load_workbook(seguro,data_only=False);assert wb.active['A2'].value=='0000123';assert wb.active['B2'].value=='=1+1' and wb.active['B2'].data_type=='s';wb.close()
print('PASSOU: três relatórios XLSX sem CSV na execução, zeros preservados, conteúdo não vira fórmula, retomada por XLSX e CSV antigo sem repetir consultas.')
