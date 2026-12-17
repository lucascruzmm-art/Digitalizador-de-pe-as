import tempfile,unittest
from pathlib import Path
from openpyxl import Workbook
from minutar_sisbajud.planilha import normalize_document,read_sheet,HEADERS
from relacionamento_bancario.planilhas import preparar_registro
CASOS=[('1737481000347','01737481000347'),('1234567890','01234567890'),('123456797','00123456797'),('123456000149','00123456000149')]
class Documentos146(unittest.TestCase):
 def test_um_e_dois_zeros_texto_e_numero(self):
  for curto,esperado in CASOS:
   for valor in (curto,int(curto),float(int(curto))):
    with self.subTest(valor=valor):self.assertEqual(normalize_document(valor),esperado)
 def test_ambas_consultas_reconhecem_documento_corrigido(self):
  for curto,esperado in CASOS:
   r=preparar_registro('1500001-00.2026.8.26.0090',curto,2)
   self.assertTrue(r['apto_consulta']);self.assertEqual(r['documento'],esperado)
 def test_numero_processo_nao_recebe_zeros(self):
  from relacionamento_bancario.planilhas import preparar_registro
  from desdobramento_sem_transferencia.regras import processo_cnj
  curto='123456720268260090'
  self.assertFalse(preparar_registro(curto,'52998224725',2)['apto_consulta'])
  with self.assertRaises(ValueError):processo_cnj(curto)
 def test_nao_aceita_dv_invalido_sinal_ou_caracteres(self):
  for valor in ('1737481000348','123456798','123456000148','-1737481000347','+1737481000347','1737481000347A','0000000000000'):
   with self.subTest(valor=valor),self.assertRaises(ValueError):normalize_document(valor)
 def test_planilha_corrige_visivel_sem_mudar_excel(self):
  with tempfile.TemporaryDirectory() as t:
   p=Path(t)/'planilha.xlsx';w=Workbook();s=w.active;s.append(HEADERS)
   for i,(curto,esperado) in enumerate(CASOS):s.append(['Juiz',f'{1500001+i}-00.2026.8.26.0090','Município','Executado',int(curto),'10,00'])
   w.save(p);w.close();antes=p.read_bytes();linhas=read_sheet(p)
   for linha,(_,esperado) in zip(linhas,CASOS):self.assertEqual(linha[1][4],esperado);self.assertEqual(linha[2],[])
   self.assertEqual(p.read_bytes(),antes)
if __name__=='__main__':unittest.main()
