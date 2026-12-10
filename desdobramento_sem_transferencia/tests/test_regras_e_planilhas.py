import sys,tempfile,unittest
from pathlib import Path
from decimal import Decimal
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from regras import dinheiro,classificar,periodo_valido,processo_cnj
from planilhas import ler_planilha,exportar_excel,modelo_excel
from openpyxl import Workbook,load_workbook

class Regras(unittest.TestCase):
 def test_limites(self):
  for valor,esperado in [('0,00','NEGATIVO'),('0,01','IRRISÓRIO'),('149,99','IRRISÓRIO'),('150,00','PARCIAL'),('999,99','PARCIAL'),('1.000,00','INTEGRAL'),('1.000,01','INTEGRAL')]:self.assertEqual(classificar(valor,'1.000,00'),esperado)
 def test_dinheiro_exato(self):
  self.assertEqual(dinheiro('R$ 207.354,40'),Decimal('207354.40'))
  for valor in ('1,234','1.23','-1,00','NaN',''): 
   with self.assertRaises(ValueError):dinheiro(valor)
 def test_periodo(self):
  self.assertEqual(periodo_valido('01/08/2026','30/09/2026')[0].month,8)
  for datas in [('',''),('31/02/2026','01/03/2026'),('02/01/2026','01/01/2026')]:
   with self.assertRaises(ValueError):periodo_valido(*datas)
 def test_divida_ausente_nao_e_zero(self):
  with self.assertRaises(ValueError):classificar('150,00')
  self.assertEqual(classificar('0,00'),'NEGATIVO')
 def test_modelo_entrada_saida(self):
  with tempfile.TemporaryDirectory() as t:
   p=Path(t)/'entrada.xlsx';modelo_excel(p);wb=load_workbook(p);wb.active.cell(2,1,'00000010020268260090');wb.save(p);wb.close();antes=p.read_bytes()
   registros=ler_planilha(p);self.assertEqual(registros[0]['processo'],'0000001-00.2026.8.26.0090')
   registros[0].update(observacao='NEGATIVO/PARCIAL',resultado='=NAO_EXECUTAR')
   saida=Path(t)/'resultado.xlsx';exportar_excel(saida,registros);wb=load_workbook(saida)
   self.assertEqual(wb.active.cell(2,2).value,'NEGATIVO/PARCIAL');self.assertEqual(wb.active.cell(2,3).data_type,'s');wb.close();self.assertEqual(p.read_bytes(),antes)
 def test_rejeita_celula_numerica(self):
  with tempfile.TemporaryDirectory() as t:
   p=Path(t)/'entrada.xlsx';wb=Workbook();wb.active.append(['Processo']);wb.active.append([12345678901234567890]);wb.save(p);wb.close()
   with self.assertRaises(ValueError):ler_planilha(p)
 def test_cnj_nao_executa_formula(self):
  with self.assertRaises(ValueError):processo_cnj('=1+1')

if __name__=='__main__':unittest.main(verbosity=2)
