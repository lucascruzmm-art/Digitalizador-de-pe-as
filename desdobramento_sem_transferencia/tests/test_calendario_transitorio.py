"""Reproduz controles atrasados, animados e recriados sem usar o Sisbajud real."""
import sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
sys.path.insert(0,str(Path(__file__).resolve().parent))
from playwright.sync_api import sync_playwright
from test_fluxo_playwright import HTML,P1,ordem,registro
from motor import executar_com_pagina,selecionar_filtros,aplicar_periodo,recuperar
from navegador import URL_ORDENS
import json

class CalendarioTransitorio(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.p=sync_playwright().start();cls.browser=cls.p.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox','--disable-dev-shm-usage'])
 @classmethod
 def tearDownClass(cls):cls.browser.close();cls.p.stop()
 def setUp(self):self.ctx=self.browser.new_context();self.page=self.ctx.new_page()
 def tearDown(self):self.ctx.close()
 def site(self,extra=''):
  html=HTML.replace('CONFIG',json.dumps([ordem(20260080150776)]))
  html=html.replace('render();</script>',extra+'\n</script>')
  self.ctx.route('**/*',lambda route:route.fulfill(status=200,content_type='text/html',body=html));self.page.goto(URL_ORDENS)
 def test_filtros_e_recuperacao_aguardam_app(self):
  self.site("setTimeout(render,700);")
  selecionar_filtros(self.page,lambda:False)
  self.assertTrue(self.page.get_by_placeholder('Número do Processo:').is_visible())
  recuperar(self.page,lambda:False,lambda t:None)
  self.assertEqual(self.page.get_by_placeholder('Número do Processo:').input_value(),'')
 def test_cabecalho_atrasado_e_calendario_recriado(self):
  self.site(r'''
  const original=desenharCal;
  desenharCal=()=>{
   original();
   let header=document.querySelector('.mat-calendar-period-button');
   if(header){header.remove();setTimeout(()=>{const c=document.querySelector('mat-calendar');if(c)c.insertAdjacentHTML('afterbegin',header.outerHTML)},180)}
   if(modo==='dias')setTimeout(()=>{const c=document.querySelector('mat-calendar');if(c){let n=c.cloneNode(true);c.replaceWith(n)}},270);
  };
  render();''')
  selecionar_filtros(self.page,lambda:False)
  aplicar_periodo(self.page,('01/10/2026','10/12/2026'),lambda:False)
  self.assertEqual(self.page.get_by_placeholder('Data inicial',exact=True).input_value(),'01/10/2026')
  self.assertEqual(self.page.get_by_placeholder('Data final',exact=True).input_value(),'10/12/2026')
 def test_animacao_termina_antes_de_clicar(self):
  self.site(r'''
  document.head.insertAdjacentHTML('beforeend','<style>@keyframes mover{from{transform:translateX(0)}to{transform:translateX(25px)}}.mat-calendar-period-button{animation:mover .7s alternate 2}</style>');
  render();''')
  selecionar_filtros(self.page,lambda:False)
  aplicar_periodo(self.page,('01/10/2026','10/12/2026'),lambda:False)
  self.assertEqual(self.page.get_by_placeholder('Data inicial',exact=True).input_value(),'01/10/2026')
  self.assertEqual(self.page.get_by_placeholder('Data final',exact=True).input_value(),'10/12/2026')

if __name__=='__main__':unittest.main(verbosity=2)
