"""Pausa durante a consulta, retomada durável e três relatórios por execução."""
import sys,tempfile,unittest,copy
from pathlib import Path
from unittest.mock import Mock
sys.path.insert(0,str(Path(__file__).resolve().parent))
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from test_persistencia import dados,executar,linhas_excel
from controle_execucao import SinalExecucao
import persistencia as p
NOMES={'RESULTADO_COM RELACIONAMENTO.xlsx','RESULTADO_SEM RELACIONAMENTO.xlsx','RESULTADO_TOTAL.xlsx'}
class Pausa(unittest.TestCase):
 def sinal(self,rows):
  s=SinalExecucao();s.pausa_imediata=True;s.iniciar([(r['processo'],r['processo']) for r in rows]);return s
 def test_pausa_durante_consulta_retoma_atual_mesma_pasta_sem_repetir_concluido(self):
  with tempfile.TemporaryDirectory() as tmp:
   rows=dados(3);s=self.sinal(rows);consultas=[]
   def consultar(*args):
    consultas.append(1)
    if len(consultas)==2:s.pedir_pausa()
    return 3,Mock()
   r=executar(rows,tmp,consultar=consultar,cancelar=s.is_set)
   self.assertEqual(r['motivo'],'PAUSADO');self.assertEqual(r['pesquisados'],1);self.assertEqual(s.finalizar(False),'PAUSADO')
   self.assertEqual([i for i,_ in s.pendentes()],[v['processo'] for v in rows[1:]])
   self.assertEqual({q.name for q in r['pasta'].glob('*.xlsx')},NOMES)
   self.assertEqual(p.ler_registro(r['registro_individual'])[1][rows[1]['processo']]['valores'][0],'PAUSADO')
   antes=Path(r['registro_individual']).read_bytes();pdf=r['pasta']/'anterior.pdf';pdf.write_bytes(b'preservar')
   p.recuperar_execucao(tmp,rows);s.iniciar([(v['processo'],v['processo']) for v in rows[1:]])
   novas=[]
   r2=executar(rows,tmp,consultar=lambda *a:(novas.append(1) or (3,Mock())),cancelar=s.is_set,retomar_pasta=r['pasta'])
   self.assertEqual(len(novas),2);self.assertEqual(r2['pasta'],r['pasta']);self.assertEqual(r2['pesquisados'],3)
   self.assertTrue(Path(r2['registro_individual']).read_bytes().startswith(antes));self.assertEqual(pdf.read_bytes(),b'preservar')
   self.assertEqual(len(list(Path(tmp).glob('Execucao_*'))),1)
   self.assertEqual({q.name for q in r['pasta'].glob('*.xlsx')},NOMES)
   self.assertEqual(len(linhas_excel(r['pasta']/'RESULTADO_COM RELACIONAMENTO.xlsx')),3)
   self.assertEqual(len(linhas_excel(r['pasta']/'RESULTADO_SEM RELACIONAMENTO.xlsx')),0)
   self.assertEqual(len(p.ler_registro(r2['registro_individual'])[1]),3)
 def test_emergencia_e_pausa_imediata_podem_retomar_primeira_consulta(self):
  for emergencia in (True,False):
   with tempfile.TemporaryDirectory() as tmp:
    rows=dados(2);s=self.sinal(rows)
    def consultar(*a):s.interromper('EMERGENCIA') if emergencia else s.pedir_pausa();return 2,Mock()
    r=executar(rows,tmp,cancelar=s.is_set,consultar=consultar)
    self.assertEqual(r['motivo'],'PAUSADO');self.assertEqual(r['pesquisados'],0);self.assertEqual(s.finalizar(False),'PAUSADO')
    self.assertEqual(len(s.pendentes()),2)
    p.recuperar_execucao(tmp,rows)
    r2=executar(rows,tmp,retomar_pasta=r['pasta']);self.assertEqual(r2['pesquisados'],2)
 def test_parada_e_novo_inicio_criam_outra_pasta(self):
  with tempfile.TemporaryDirectory() as tmp:
   r=executar(dados(2),tmp,cancelar=lambda:True);r2=executar(dados(2),tmp)
   self.assertNotEqual(r['pasta'],r2['pasta'])
 def test_planilha_divergente_nao_reutiliza_registro(self):
  with tempfile.TemporaryDirectory() as tmp:
   r=executar(dados(2),tmp);rows=dados(2);rows[0]['documento_original']='12345678901'
   original=Path(r['registro_individual']).read_bytes()
   with self.assertRaisesRegex(ValueError,'planilha mudou'):executar(rows,tmp,retomar_pasta=r['pasta'])
   self.assertEqual(Path(r['registro_individual']).read_bytes(),original)
 def test_pausa_interrompe_espera_sem_aguardar_timeout(self):
  import sisbajud_core as core
  from playwright.sync_api import TimeoutError
  s=self.sinal(dados(1));chamadas=[]
  def esperar(timeout):
   chamadas.append(timeout);s.pedir_pausa();raise TimeoutError('Ainda indisponível')
  with self.assertRaisesRegex(RuntimeError,'operador'):core.aguardar_cancelavel(esperar,s.is_set,30000)
  self.assertEqual(len(chamadas),1);self.assertLessEqual(chamadas[0],200)
 def test_pausa_na_abertura_pdf_remove_listener_sem_esperar_vinte_segundos(self):
  import sisbajud_core as core
  from types import SimpleNamespace as NS
  s=self.sinal(dados(1));contexto=NS(on=Mock(),remove_listener=Mock())
  page=NS(context=contexto,wait_for_timeout=Mock(side_effect=lambda t:s.pedir_pausa()))
  with self.assertRaisesRegex(RuntimeError,'operador'):core.abrir_certidao_cancelavel(page,Mock(),s.is_set)
  page.wait_for_timeout.assert_called_once_with(100);contexto.remove_listener.assert_called_once()
if __name__=='__main__':unittest.main(verbosity=2)
