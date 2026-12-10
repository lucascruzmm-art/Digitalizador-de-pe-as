"""Identificação tardia e em inputs, sem aceitar dados de outra ordem."""
import sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]));sys.path.insert(0,str(Path(__file__).resolve().parent))
from playwright.sync_api import sync_playwright
from test_fluxo_playwright import HTML,P1,P2,ordem,registro,PERIODO
import motor
from navegador import URL_ORDENS
import json
PROTO='20260080150776'

class Identidade(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.p=sync_playwright().start();cls.browser=cls.p.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox','--disable-dev-shm-usage'])
 @classmethod
 def tearDownClass(cls):cls.browser.close();cls.p.stop()
 def setUp(self):self.ctx=self.browser.new_context();self.page=self.ctx.new_page()
 def tearDown(self):self.ctx.close()
 def test_espera_numero_posterior_ao_rotulo(self):
  self.page.set_content(f'<div>Número do Protocolo: {PROTO}</div><div>Número do Processo: <span id="numero"></span></div><script>setTimeout(()=>document.querySelector("#numero").textContent="{P1}",650)</script>')
  self.assertTrue(motor.aguardar_identidade(self.page,P1,PROTO,lambda:False,segundos=3))
 def test_valores_em_inputs_nao_aparecem_no_inner_text(self):
  self.page.set_content(f'<label for="cnj">Número do Processo:</label><input id="cnj" readonly value="{P1}"><label for="prot">Número do Protocolo:</label><input id="prot" readonly value="{PROTO}">')
  self.assertNotIn(P1,self.page.locator('body').inner_text());self.assertTrue(motor.conferir_identidade(self.page,P1,PROTO))
 def test_numero_sem_mascara_e_sem_colon(self):
  self.page.set_content(f'<b>Número do Protocolo</b><div>{PROTO}</div><b>Número do Processo</b><div>{P1.replace("-","").replace(".","")}</div>')
  self.assertTrue(motor.conferir_identidade(self.page,P1,PROTO))
 def test_nao_aceita_numero_apenas_em_texto_nao_associado(self):
  self.page.set_content(f'<div>Outra informação: {P1}</div><div>Número do Protocolo: {PROTO}</div>')
  with self.assertRaises(RuntimeError):motor.conferir_identidade(self.page,P1,PROTO)
 def test_processo_ou_protocolo_errado_continuam_bloqueados(self):
  for processo,protocolo in ((P2,PROTO),(P1,'20260080150777')):
   self.page.set_content(f'<div>Número do Processo: {processo}</div><div>Número do Protocolo: {protocolo}</div>')
   with self.assertRaises(RuntimeError):motor.conferir_identidade(self.page,P1,PROTO)
 def test_manual_stop_durante_espera(self):
  self.page.set_content('<div>Carregando</div>')
  with self.assertRaises(motor.Interrompido):motor.aguardar_identidade(self.page,P1,PROTO,lambda:True,segundos=1)
 def test_erro_de_identidade_nao_exporta_e_finaliza_com_erros(self):
  html=HTML.replace('CONFIG',json.dumps([ordem(int(PROTO))]))
  html=html.replace('<div>Número do Processo: ${o.processo}</div>',f'<div>Número do Processo: {P2}</div>')
  self.ctx.route('**/*',lambda r:r.fulfill(status=200,content_type='text/html',body=html));self.page.goto(URL_ORDENS)
  real=motor.aguardar_identidade
  with tempfile.TemporaryDirectory() as tmp,patch.object(motor,'aguardar_identidade',side_effect=lambda p,c,n,stop:real(p,c,n,stop,segundos=.6)),patch.object(motor,'exportar_pdf') as exportar:
   ret=motor.executar_com_pagina(self.page,[registro(P1)],tmp,periodo=PERIODO)
   exportar.assert_not_called();self.assertEqual(ret['motivo'],'FINALIZADO COM ERROS');self.assertEqual(ret['resumo']['concluidos'],0);self.assertEqual(ret['resumo']['erros'],1)
   self.assertFalse(list(Path(tmp).rglob('*.pdf')))

if __name__=='__main__':unittest.main(verbosity=2)
