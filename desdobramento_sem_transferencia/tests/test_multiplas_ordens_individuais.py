"""PDFs independentes e leitura de dívida em respostas inicialmente recolhidas."""
import sys,tempfile,unittest,json,copy,base64
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]));sys.path.insert(0,str(Path(__file__).resolve().parent))
from playwright.sync_api import sync_playwright
from test_fluxo_playwright import HTML,P1,PERIODO,ordem,registro
from pypdf import PdfReader
import motor
from navegador import URL_ORDENS

class Individuais(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.p=sync_playwright().start();cls.browser=cls.p.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox','--disable-dev-shm-usage'])
 @classmethod
 def tearDownClass(cls):cls.browser.close();cls.p.stop()
 def setUp(self):self.ctx=self.browser.new_context();self.page=self.ctx.new_page();self.eventos=[]
 def tearDown(self):self.ctx.close()
 def site(self,ordens,sem_total=False):
  extra=r'''
  const originalDetalhar=detalhar;
  detalhar=()=>{
    originalDetalhar();
    if(selecionada.recolhida){
      const table=document.querySelector('table');const html=table.outerHTML;table.remove();
      const panel=document.createElement('mat-expansion-panel');
      panel.innerHTML='<mat-expansion-panel-header id="banco-'+selecionada.protocolo+'" aria-expanded="false" style="display:block;padding:10px">BANCO — Respostas</mat-expansion-panel-header>';
      const header=panel.firstElementChild;
      header.onclick=()=>{header.setAttribute('aria-expanded','true');header.insertAdjacentHTML('afterend',html)};
      document.querySelector('#app').appendChild(panel);
    }
    if(SEM_TOTAL)for(const el of document.querySelectorAll('#app div'))if(el.innerText.startsWith('Valor bloqueado'))el.remove();
  };
  render();'''.replace('SEM_TOTAL','true' if sem_total else 'false')
  html=HTML.replace('CONFIG',json.dumps(ordens)).replace('render();</script>',extra+'</script>')
  self.ctx.route('**/*',lambda r:r.fulfill(status=200,content_type='text/html',body=html));self.page.goto(URL_ORDENS)
 def executar(self,pasta):
  ret=motor.executar_com_pagina(self.page,[registro(P1)],pasta,periodo=PERIODO,evento=lambda t,d:self.eventos.append((t,copy.deepcopy(d))))
  self.dados=[d for t,d in self.eventos if t=='linhas'][-1];return ret
 def test_tres_ordens_arquivos_originais_e_classificacoes_separadas(self):
  ordens=[ordem(20260080150776,bloqueado='149,99'),ordem(20260080150777,bloqueado='200,00',divida='1.000,00',recolhida=True),ordem(20260080150778,bloqueado='0,00')]
  self.site(ordens)
  with tempfile.TemporaryDirectory() as pasta:
   ret=self.executar(pasta);r=self.dados[0]
   self.assertEqual(ret['motivo'],'CONCLUIDO');self.assertEqual(r['observacao'],'IRRISÓRIO/PARCIAL/NEGATIVO')
   self.assertEqual([Path(p).name for p in r['pdfs']],[P1+'.pdf',P1+' (1).pdf',P1+' (2).pdf'])
   for caminho,o in zip(r['pdfs'],ordens):
    self.assertEqual(Path(caminho).read_bytes(),base64.b64decode(o['pdf']))
    with open(caminho,'rb') as f:self.assertEqual(len(PdfReader(f).pages),1)
   self.assertTrue(any('abrir painel' in d for t,d in self.eventos if t=='log'))
   self.assertEqual(len(self.ctx.pages),1)
 def test_pdf_permanece_salvo_se_total_nao_for_identificado(self):
  self.site([ordem(20260080150776)],sem_total=True);real=motor.aguardar_valores
  with tempfile.TemporaryDirectory() as pasta,patch.object(motor,'aguardar_valores',side_effect=lambda p,c,dividas_adicionais=(),segundos=30:real(p,c,dividas_adicionais,segundos=.9)):
   ret=self.executar(pasta);r=self.dados[0]
   self.assertEqual(ret['motivo'],'FINALIZADO COM ERROS');self.assertEqual(r['observacao'],'')
   self.assertTrue(Path(r['pdfs'][0]).exists());self.assertIn('não será presumido como zero',r['resultado'])
 def test_aguardando_nao_gera_pdf_e_preserva_posicao_da_segunda(self):
  self.site([ordem(20260080150776,situacao='Consolidando respostas'),ordem(20260080150777,bloqueado='0,00')])
  with tempfile.TemporaryDirectory() as pasta:
   ret=self.executar(pasta);r=self.dados[0]
   self.assertEqual(ret['motivo'],'FINALIZADO COM PENDENCIAS');self.assertEqual([Path(p).name for p in r['pdfs']],[P1+' (1).pdf']);self.assertEqual(r['observacao'],'NEGATIVO')
 def test_pdf_existente_nao_e_sobrescrito(self):
  self.site([ordem(20260080150776,bloqueado='0,00')]);eventos=[]
  with tempfile.TemporaryDirectory() as pasta:
   alvo=[]
   def evento(tipo,dados):
    eventos.append((tipo,copy.deepcopy(dados)))
    if tipo=='pasta':
     caminho=Path(dados)/(P1+'.pdf');caminho.write_bytes(b'ARQUIVO EXISTENTE');alvo.append(caminho)
   ret=motor.executar_com_pagina(self.page,[registro(P1)],pasta,periodo=PERIODO,evento=evento)
   self.assertEqual(alvo[0].read_bytes(),b'ARQUIVO EXISTENTE');self.assertEqual(ret['resumo']['erros'],1)

if __name__=='__main__':unittest.main(verbosity=2)
