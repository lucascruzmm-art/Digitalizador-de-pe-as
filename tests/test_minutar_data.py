import sys,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]));sys.path.insert(0,str(Path(__file__).parent))
from minutar_sisbajud.situacao import resultado_exibicao
from minutar_sisbajud.controle import Diario,executar_contexto,marcar
from minutar_sisbajud.servico import exportar,RelatorioAdaptado
from test_minutar_lote import row
from openpyxl import load_workbook
class DataMinuta(unittest.TestCase):
 def test_dia_mes_e_aviso_sem_mudar_estado(self):
  r=dict(resultado='MINUTADO',data_hora='2026-12-17T17:48:04',avisos='RECUPERAÇÃO JUDICIAL')
  self.assertEqual(resultado_exibicao(r),'MINUTADO 17/12 | RECUPERAÇÃO JUDICIAL');self.assertEqual(r['resultado'],'MINUTADO')
 def test_sem_data_ou_data_invalida_nao_inventa(self):
  for data in ('','invalida',None):self.assertEqual(resultado_exibicao(dict(resultado='MINUTADO',data_hora=data)),'MINUTADO')
  self.assertEqual(resultado_exibicao(dict(resultado='NOME DIVERGENTE',data_hora='2026-12-17T12:00:00')),'NOME DIVERGENTE')
 def test_prioriza_protocolo_nao_data_da_regeracao_pdf(self):
  self.assertEqual(resultado_exibicao(dict(resultado='MINUTADO',data_protocolo='2026-12-17T23:59:59',data_hora='2026-12-18T08:00:00')),'MINUTADO 17/12')
 def test_historico_e_xlsx_preservam_data_do_protocolo(self):
  with tempfile.TemporaryDirectory() as t:
   r=row();d=Diario(t);d.gravar(r,'PROTOCOLO_CONFIRMADO',data_protocolo='2026-12-17T23:59:59');c=NS(registro=r,diario=d,pasta=Path(t),cancelar=lambda:False)
   with executar_contexto(c):
    marcar('PROTOCOLO_CONFIRMADO',NS(url='https://sisbajud.cnj.jus.br/ordem-judicial/123/detalhar'))
    RelatorioAdaptado(c,lambda r:None).registrar(r['values'][1],'confirmacao_enviada')
   self.assertEqual(r['data_hora'],'2026-12-17T23:59:59');self.assertEqual(Diario(t).obter(r)['resultado'],'MINUTADO')
   exportar(Path(t)/'resultado.xlsx',[r]);w=load_workbook(Path(t)/'resultado.xlsx');self.assertEqual(w.active['G2'].value,'MINUTADO 17/12');w.close()
if __name__=='__main__':unittest.main()
