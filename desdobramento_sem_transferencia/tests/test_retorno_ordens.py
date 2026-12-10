"""Retorno por ícone/texto sem role e reconstrução segura da consulta."""
import sys,tempfile,unittest,json,copy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]));sys.path.insert(0,str(Path(__file__).resolve().parent))
from playwright.sync_api import sync_playwright
from pypdf import PdfReader
from test_fluxo_playwright import HTML,P1,P2,ordem,registro,PERIODO
from motor import voltar,executar_com_pagina,RecuperacaoInsegura
from navegador import URL_ORDENS

class Retorno(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.p=sync_playwright().start();cls.browser=cls.p.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox','--disable-dev-shm-usage'])
 @classmethod
 def tearDownClass(cls):cls.browser.close();cls.p.stop()
 def setUp(self):self.ctx=self.browser.new_context();self.page=self.ctx.new_page();self.logs=[]
 def tearDown(self):self.ctx.close()
 def site(self,tipo='texto',reset=False,ordens=None):
  source=HTML.replace('CONFIG',json.dumps(ordens or [ordem(20260080150776)]))
  if tipo=='icone':controle='<mat-icon onclick="voltar()">keyboard_arrow_left</mat-icon>'
  elif tipo=='fa':controle='<i class="fa fa-angle-left" style="display:inline-block;width:20px;height:20px" onclick="voltar()"></i>'
  elif tipo=='estatico':controle='<span>Ordens Judiciais</span>'
  elif tipo=='texto':controle='<span onclick="voltar()">Ordens Judiciais</span>'
  else:controle='<span>Desdobrar</span>'
  source=source.replace('<button aria-label="Voltar" onclick="voltar()">Voltar</button><a href="/ordem-judicial">Ordens Judiciais</a>',controle)
  source=source.replace('function voltar(){',"function voltar(){window.cliquesRetorno=(window.cliquesRetorno||0)+1;sessionStorage.setItem('retornos',String(Number(sessionStorage.getItem('retornos')||0)+1));"+('processo="";ini="";fim="";filtrado=false;tab=false;' if reset else ''))
  self.ctx.route('**/*',lambda r:r.fulfill(status=200,content_type='text/html',body=source));self.page.goto(URL_ORDENS)
 def detalhe(self):
  self.page.evaluate('(d)=>{processo=d.processo;ini=d.inicio;fim=d.fim;tab=true;filtrado=true;selecionada=ordens[0];render();detalhar()}',dict(processo=P1,inicio=PERIODO[0],fim=PERIODO[1]))
 def conferir(self):
  self.assertEqual(self.page.url,URL_ORDENS)
  self.assertEqual(self.page.get_by_placeholder('Número do Processo:').input_value(),P1)
  self.assertEqual(self.page.get_by_placeholder('Data inicial',exact=True).input_value(),PERIODO[0]);self.assertEqual(self.page.get_by_placeholder('Data final',exact=True).input_value(),PERIODO[1])
 def test_icone_mat_fora_de_botao(self):
  self.site('icone');self.detalhe();voltar(self.page,P1,lambda:False,PERIODO,self.logs.append);self.conferir();self.assertEqual(self.page.evaluate('window.cliquesRetorno'),1)
 def test_icone_fonte_sem_texto(self):
  self.site('fa');self.detalhe();voltar(self.page,P1,lambda:False,PERIODO,self.logs.append);self.conferir();self.assertEqual(self.page.evaluate('window.cliquesRetorno'),1)
 def test_breadcrumb_span_sem_href(self):
  self.site('texto');self.detalhe();voltar(self.page,P1,lambda:False,PERIODO,self.logs.append);self.conferir();self.assertEqual(self.page.evaluate('window.cliquesRetorno'),1)
 def test_controle_ausente_reabre_consulta_mesmo_periodo(self):
  self.site('nenhum');self.detalhe();voltar(self.page,P1,lambda:False,PERIODO,self.logs.append);self.conferir();self.assertTrue(any('reconstruir' in t for t in self.logs))
 def test_rotulo_estatico_recupera_apos_clique_sem_navegacao(self):
  self.site('estatico');self.detalhe();voltar(self.page,P1,lambda:False,PERIODO,self.logs.append);self.conferir()
  self.assertTrue(any('não confirmado' in t for t in self.logs));self.assertTrue(any('reconstruir' in t for t in self.logs))
 def test_retorno_que_limpa_filtros_reconstroi_periodo(self):
  self.site('texto',reset=True);self.detalhe();voltar(self.page,P1,lambda:False,PERIODO,self.logs.append);self.conferir();self.assertTrue(any('reconstruir' in t for t in self.logs))
 def test_nao_navega_de_site_externo(self):
  self.page.route('**/*',lambda r:r.fulfill(status=200,content_type='text/html',body='<p>Login externo de teste</p>'));self.page.goto('https://example.invalid/login')
  with self.assertRaises(RecuperacaoInsegura):voltar(self.page,P1,lambda:False,PERIODO,self.logs.append)
  self.assertEqual(self.page.url,'https://example.invalid/login')
 def test_ciclo_completo_multiplas_ordens_pdf_e_proximo(self):
  self.site('texto',ordens=[ordem(20260080150776,bloqueado='0,00'),ordem(20260080150777),ordem(20260080150778,processo=P2,bloqueado='149,99')]);eventos=[]
  with tempfile.TemporaryDirectory() as tmp:
   ret=executar_com_pagina(self.page,[registro(P1),registro(P2,3)],tmp,periodo=PERIODO,evento=lambda t,d:eventos.append((t,copy.deepcopy(d))))
   dados=[d for t,d in eventos if t=='linhas'][-1]
   self.assertEqual(ret['motivo'],'CONCLUIDO');self.assertEqual(ret['resumo']['erros'],0);self.assertEqual(ret['resumo']['concluidos'],2)
   self.assertEqual(dados[0]['observacao'],'NEGATIVO/PARCIAL');self.assertEqual(dados[1]['observacao'],'IRRISÓRIO')
   for r in dados:
    for caminho in r['pdfs']:self.assertTrue(Path(caminho).is_file())
   self.assertEqual([Path(p).name for p in dados[0]['pdfs']],[P1+'.pdf',P1+' (1).pdf'])
   for caminho in dados[0]['pdfs']:
    with Path(caminho).open('rb') as f:self.assertEqual(len(PdfReader(f).pages),1)
   # Cada PDF original já está registrado antes de voltar para buscar outra ordem.
   checkpoints=[d for t,d in eventos if t=='linhas' and d[0].get('pdf') and d[1]['estado']=='PENDENTE']
   self.assertTrue(checkpoints);self.assertEqual(len(self.ctx.pages),1);self.assertEqual(self.page.evaluate("Number(sessionStorage.getItem('retornos'))"),3)

if __name__=='__main__':unittest.main(verbosity=2)
