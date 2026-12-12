"""Geometria inicial respeita a área útil, com margem para bordas e barra de tarefas."""
import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from exibicao_adaptavel import tamanho_inicial,compacto

class ExibicaoAdaptavel(unittest.TestCase):
 def test_notebook_sem_ultrapassar_area_util(self):
  self.assertEqual(tamanho_inicial((0,0,1366,728)),(1334,664,16,16))
 def test_monitor_maior_aproveita_espaco(self):
  self.assertEqual(tamanho_inicial((0,0,1920,1040)),(1600,976,160,16))
 def test_area_menor_e_monitor_a_esquerda(self):
  self.assertEqual(tamanho_inicial((0,0,1024,560)),(992,496,16,16))
  self.assertEqual(tamanho_inicial((-1920,0,1920,1040)),(1600,976,-1760,16))
 def test_compacto_considera_altura_largura_e_escala(self):
  for w,h,s in [(1366,560,96/72),(1000,850,96/72),(1366,850,144/72)]:
   with self.subTest(w=w,h=h,s=s):self.assertTrue(compacto(w,h,s))
  self.assertFalse(compacto(1366,850,96/72));self.assertFalse(compacto(1600,976,120/72))

if __name__=='__main__':unittest.main()
