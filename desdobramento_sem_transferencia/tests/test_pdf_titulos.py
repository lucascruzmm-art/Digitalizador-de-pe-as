"""Dois títulos legítimos de exportação; identidade continua obrigatória."""
import base64,io,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
sys.path.insert(0,str(Path(__file__).resolve().parent))
from pypdf import PdfWriter
from pypdf.generic import DictionaryObject,NameObject,DecodedStreamObject
from motor import validar_pdf
from test_fluxo_playwright import P1,P2

TITULO_BLOQUEIO='DETALHAMENTO DA ORDEM JUDICIAL DE BLOQUEIO DE VALORES'
TITULO_DESDOBRAMENTO='DETALHAMENTO DA ORDEM JUDICIAL DE DESDOBRAMENTO DE BLOQUEIO DE VALORES'
PROTO='20260080150777'

def pdf_titulo(proc,protocolo,titulo=TITULO_DESDOBRAMENTO):
 w=PdfWriter();p=w.add_blank_page(width=600,height=800)
 font=DictionaryObject({NameObject('/Type'):NameObject('/Font'),NameObject('/Subtype'):NameObject('/Type1'),NameObject('/BaseFont'):NameObject('/Helvetica')})
 p[NameObject('/Resources')]=DictionaryObject({NameObject('/Font'):DictionaryObject({NameObject('/F1'):w._add_object(font)})})
 linhas=[*titulo.splitlines(),proc,str(protocolo)];conteudo='BT /F1 9 Tf 20 700 Td '
 for i,linha in enumerate(linhas):conteudo+=('0 -12 Td ' if i else '')+'('+linha+') Tj '
 stream=DecodedStreamObject();stream.set_data((conteudo+'ET').encode());p[NameObject('/Contents')]=w._add_object(stream)
 out=io.BytesIO();w.write(out);w.close();return out.getvalue()

class TitulosPdf(unittest.TestCase):
 def test_aceita_ambos_os_titulos(self):
  for titulo in (TITULO_BLOQUEIO,TITULO_DESDOBRAMENTO):
   with self.subTest(titulo=titulo):validar_pdf(pdf_titulo(P1,PROTO,titulo),P1,PROTO)
 def test_titulo_em_duas_linhas(self):
  validar_pdf(pdf_titulo(P1,PROTO,TITULO_DESDOBRAMENTO.replace('DESDOBRAMENTO','DESDOBRAMENTO\n')),P1,PROTO)
 def test_processo_diferente_continua_rejeitado(self):
  for titulo in (TITULO_BLOQUEIO,TITULO_DESDOBRAMENTO):
   with self.subTest(titulo=titulo),self.assertRaisesRegex(RuntimeError,'processo/protocolo'):
    validar_pdf(pdf_titulo(P2,PROTO,titulo),P1,PROTO)
 def test_protocolo_diferente_continua_rejeitado(self):
  for titulo in (TITULO_BLOQUEIO,TITULO_DESDOBRAMENTO):
   with self.subTest(titulo=titulo),self.assertRaisesRegex(RuntimeError,'processo/protocolo'):
    validar_pdf(pdf_titulo(P1,'20260080150776',titulo),P1,PROTO)
 def test_titulo_de_outro_documento_continua_rejeitado(self):
  for titulo in ('RELATORIO DE OUTRA CONSULTA','ORDEM JUDICIAL DE TRANSFERENCIA DE VALORES'):
   with self.subTest(titulo=titulo),self.assertRaisesRegex(RuntimeError,'Título do PDF'):
    validar_pdf(pdf_titulo(P1,PROTO,titulo),P1,PROTO)

if __name__=='__main__':unittest.main(verbosity=2)
