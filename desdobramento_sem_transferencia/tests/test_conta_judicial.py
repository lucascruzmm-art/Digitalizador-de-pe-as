import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]));sys.path.insert(0,str(Path(__file__).resolve().parent))
from playwright.sync_api import sync_playwright
from transferencia import preparar_conta_judicial,conferir_conta_salva
from desbloqueio import ConferenciaNecessaria

class ContaJudicial(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.p=sync_playwright().start();cls.b=cls.p.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox','--disable-dev-shm-usage'])
 @classmethod
 def tearDownClass(cls):cls.b.close();cls.p.stop()
 def setUp(self):self.page=self.b.new_page();self.plano=dict(conta_judicial='1897')
 def tearDown(self):self.page.context.close()
 def test_modal_informar_deposito_e_resumo(self):
  self.page.set_content('''<button onclick="document.querySelector('#modal').hidden=false">Informar Depósito Judicial</button><div id="modal" role="dialog" hidden><label>Número da conta judicial<input></label><button onclick="document.querySelector('#resumo').innerText='Conta judicial: '+document.querySelector('input').value;document.querySelector('#modal').hidden=true">Confirmar</button></div><p id="resumo"></p>''')
  preparar_conta_judicial(self.page,self.plano,lambda:False,lambda t:None);self.assertEqual(self.page.locator('#resumo').inner_text(),'Conta judicial: 1897');conferir_conta_salva(self.page,self.plano)
 def test_multiplos_campos_conta_preenchidos(self):
  self.page.set_content('<label>Conta judicial<input></label><label>Conta judicial<input></label>');preparar_conta_judicial(self.page,self.plano,lambda:False,lambda t:None)
  self.assertEqual(self.page.locator('input').evaluate_all('es=>es.map(e=>e.value)'),['1897','1897'])
 def test_conta_somente_leitura_correta(self):
  self.page.set_content('<label>Conta judicial<input readonly value="1897"></label>');preparar_conta_judicial(self.page,self.plano,lambda:False,lambda t:None)
 def test_conta_divergente_e_resumo_ausente_rejeitados(self):
  for html in ['<label>Conta judicial<input readonly value="0000"></label>','<p>Conta judicial: 0000</p>','<p>1897</p>']:
   self.page.set_content(html)
   with self.assertRaises(ConferenciaNecessaria):conferir_conta_salva(self.page,self.plano)
 def test_valor_configurado_nao_pode_mudar(self):
  self.page.set_content('<label>Conta judicial<input></label>')
  with self.assertRaises(ConferenciaNecessaria):preparar_conta_judicial(self.page,dict(conta_judicial='0000'),lambda:False,lambda t:None)

if __name__=='__main__':unittest.main(verbosity=2)
