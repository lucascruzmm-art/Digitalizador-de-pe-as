"""Preserva o PDF recusado sem transformá-lo em resultado concluído."""
import base64,json,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import MagicMock
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
sys.path.insert(0,str(Path(__file__).resolve().parent))
from motor import exportar_pdf,preservar_pdf_rejeitado
from test_fluxo_playwright import P1,pdf
from test_consulta_independente_por_ordem import outro_pdf

class PdfRejeitado(unittest.TestCase):
 def exportar(self,raw,destino,protocolo='20260080150777'):
  page=MagicMock();aba=MagicMock();page.context.expect_page.return_value.__enter__.return_value.value=aba
  page.get_by_role.return_value.all.return_value=[MagicMock()]
  page.evaluate.return_value=aba.evaluate.return_value=base64.b64encode(raw).decode()
  page.is_closed.return_value=False
  try:return exportar_pdf(page,P1,protocolo,destino,lambda:False)
  finally:aba.close.assert_called_once()
 def test_titulo_rejeitado_preserva_original_e_deduplica(self):
  raw=base64.b64decode(outro_pdf('20260080150777'))
  with tempfile.TemporaryDirectory() as tmp:
   destino=Path(tmp)/(P1+' (1).pdf')
   with self.assertRaisesRegex(RuntimeError,'PDF rejeitado preservado'):self.exportar(raw,destino)
   self.assertFalse(destino.exists());pasta=Path(tmp)/'_diagnostico_pdf'
   arquivos=list(pasta.glob('*.pdf'));self.assertEqual(len(arquivos),1)
   self.assertEqual(arquivos[0].read_bytes(),raw)
   info=json.loads(arquivos[0].with_suffix('.json').read_text())
   self.assertIn('RELATORIO DE OUTRA CONSULTA',info['inicio_texto_extraido'])
   self.assertEqual(info['protocolo_esperado'],'20260080150777')
 def test_identidade_errada_tambem_e_rejeitada(self):
  raw=base64.b64decode(pdf(P1,'20260080150776'))
  with tempfile.TemporaryDirectory() as tmp:
   destino=Path(tmp)/'segundo.pdf'
   with self.assertRaisesRegex(RuntimeError,'processo/protocolo'):self.exportar(raw,destino)
   self.assertFalse(destino.exists());self.assertEqual((Path(tmp)/'_diagnostico_pdf/segundo.pdf').read_bytes(),raw)
 def test_pdf_valido_fica_fora_do_diagnostico(self):
  raw=base64.b64decode(pdf(P1,'20260080150777'))
  with tempfile.TemporaryDirectory() as tmp:
   destino=Path(tmp)/'segundo.pdf';self.exportar(raw,destino)
   self.assertEqual(destino.read_bytes(),raw);self.assertFalse((Path(tmp)/'_diagnostico_pdf').exists())
 def test_nao_pdf_nao_vira_documento(self):
  with tempfile.TemporaryDirectory() as tmp:
   with self.assertRaisesRegex(RuntimeError,'não é PDF'):self.exportar(b'<html>erro</html>',Path(tmp)/'segundo.pdf')
   self.assertEqual(list(Path(tmp).iterdir()),[])
 def test_diagnostico_nao_sobrescreve(self):
  with tempfile.TemporaryDirectory() as tmp:
   destino=Path(tmp)/'segundo.pdf';a=base64.b64decode(outro_pdf('20260080150776'));b=base64.b64decode(outro_pdf('20260080150777'))
   primeiro=preservar_pdf_rejeitado(a,P1,'20260080150776',destino,'título')
   segundo=preservar_pdf_rejeitado(b,P1,'20260080150777',destino,'título')
   self.assertNotEqual(primeiro,segundo);self.assertEqual(Path(primeiro).read_bytes(),a);self.assertEqual(Path(segundo).read_bytes(),b)

if __name__=='__main__':unittest.main(verbosity=2)
