"""Consulta sem datas inclusive após uma consulta com período."""
import json,sys,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]));sys.path.insert(0,str(Path(__file__).resolve().parent))
import test_fluxo_playwright as f
import test_desbloqueio as base
from test_funcoes_1359 import Cenario
import motor
from regras import validar_filtro_periodo

class FiltroPeriodo(unittest.TestCase):
 def test_opcao_sem_periodo_e_datas_obrigatorias_quando_parciais(self):
  self.assertIsNone(validar_filtro_periodo(('','')));self.assertEqual(validar_filtro_periodo(f.PERIODO)[0].year,2026)
  for valor in [('01/09/2026',''),('',None),None,('31/02/2026','10/12/2026')]:
   with self.subTest(valor=valor),self.assertRaises(ValueError):validar_filtro_periodo(valor)
 def test_sem_periodo_nao_rejeita_ordem_antiga_ou_data_ausente(self):
  motor.conferir_periodo_ordens([dict(protocolo='123',data_protocolo='01/01/2000'),dict(protocolo='456')],('',''))
  with self.assertRaises(RuntimeError):motor.conferir_periodo_ordens([dict(protocolo='123',data_protocolo='01/01/2000')],f.PERIODO)

class ConsultaSemPeriodo(Cenario):
 def site_sem_periodo(self,**kw):
  real=f.HTML.replace("if(!ini||!fim)throw Error('Período ausente');", "if(ini||fim)throw Error('Filtro residual');")
  p=patch.object(base,'HTML',real);p.start();self.addCleanup(p.stop);self.site(**kw)
 def test_consulta_sem_data_exporta_e_registra_parametros(self):
  self.site_sem_periodo(bloqueado='300,00',divida='1.000,00');ret=self.executar((True,False,False),periodo=('',''))
  self.assertEqual(self.contador('exportar'),1,str(self.eventos));self.assertEqual(self.page.evaluate('consultas[0].ini'),'');self.assertEqual(self.page.evaluate('consultas[0].fim'),'')
  p=json.loads((ret['pasta']/'PARAMETROS.json').read_text());self.assertTrue(p['sem_restricao_periodo']);self.assertEqual(p['data_inicial'],'')
 def test_limpa_datas_anteriores_sem_abrir_calendario(self):
  self.site_sem_periodo();motor.selecionar_filtros(self.page,lambda:False);self.page.evaluate("ini='01/01/2000';fim='01/02/2000';render()")
  with patch.object(motor,'selecionar_data',side_effect=AssertionError('Não abrir calendário')):motor.consultar(self.page,base.P1,lambda:False,('',''))
  self.assertEqual(self.page.evaluate('consultas.at(-1).ini'),'');self.assertTrue(motor.consulta_restaurada(self.page,base.P1,('','')))
  self.page.evaluate("ini='01/01/2000';render()");self.assertFalse(motor.consulta_restaurada(self.page,base.P1,('','')))
 def test_data_residual_readonly_nao_pesquisa_com_filtro(self):
  self.site_sem_periodo();motor.selecionar_filtros(self.page,lambda:False);self.page.evaluate("ini='01/01/2000';render()")
  with self.assertRaisesRegex(RuntimeError,'Limpar manteve filtro'):motor.aplicar_periodo(self.page,('',''),lambda:False)
  self.assertEqual(self.page.evaluate('consultas.length'),0)

if __name__=='__main__':unittest.main(verbosity=2)
