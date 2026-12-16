"""Situação cadastral informativa: consulta prossegue sem ocorrência no resultado."""
import copy,json,sys,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
sys.path.insert(0,str(Path(__file__).resolve().parent))
from playwright.sync_api import sync_playwright
from openpyxl import load_workbook
import sisbajud_core as core
from servico import executar_com_pagina
from test_fluxo_playwright import HTML,P1,P2,D1,D2,pdf_bytes,registro

AVISO='CPF/CNPJ informado não está com a situação cadastral regular/ativo na Receita Federal.'
JS=r'''
window.consultas=JSON.parse(sessionStorage.getItem('consultas')||'[]');
function adicionar(){
 const campo=document.querySelector('input'),doc=campo.value;campo.value='';
 window.consultas.push(doc);sessionStorage.setItem('consultas',JSON.stringify(window.consultas));
 const aviso=config.avisos[doc],qtd=config.quantidades[doc]??2;
 function resultado(){document.querySelector('tbody').innerHTML=`<tr class="mat-row"><td class="mat-column-qtdeRelacionamentos"><button>${qtd}</button></td><td class="mat-column-acoes"><button onclick="document.querySelector('#menu').hidden=false">Ações</button></td></tr>`;}
 if(aviso){
  if(aviso.nativo){alert(aviso.texto);if(!config.sem_resposta)resultado();return;}
  const el=document.createElement('div');el.className='swal2-popup';el.setAttribute('role','dialog');
  el.style.cssText='padding:12px;background:'+aviso.cor+';color:white';
  el.appendChild(document.createTextNode(aviso.texto));
  const bt=document.createElement('button');bt.textContent='FECHAR';
  bt.onclick=()=>{el.remove();sessionStorage.setItem('fechados',Number(sessionStorage.getItem('fechados')||0)+1);if(aviso.apos_fechar&&!config.sem_resposta)setTimeout(resultado,50);};
  el.appendChild(bt);document.body.appendChild(el);
  if(!aviso.apos_fechar&&!config.sem_resposta)resultado();return;
 }
 if(!config.sem_resposta)resultado();
}
'''

class Classificacao(unittest.TestCase):
 def test_variantes_da_mensagem_sao_informativas(self):
  textos=[AVISO,AVISO.replace('CNPJ','CPNJ'),AVISO.upper(),AVISO.replace('situação cadastral','situação\ncadastral'),AVISO.replace('regular/ativo','regular / ativa'),'O CPF está com situação cadastral irregular na Receita Federal.','O CNPJ informado possui situação cadastral inativa na RFB.']
  for texto in textos:
   with self.subTest(texto=texto):self.assertIsNone(core._erro_aviso(texto))
 def test_erros_reais_e_limite_continuam_classificados(self):
  self.assertIsInstance(core._erro_aviso('Erro de cadastro na base de dados RFB Receita Federal'),core.ErroCadastroRFB)
  self.assertIsInstance(core._erro_aviso('CPF ou CNPJ inválidos.'),core.DocumentoInvalido)
  self.assertIsInstance(core._erro_aviso('CPF inválido. '+AVISO),core.DocumentoInvalido)
  self.assertIsInstance(core._erro_aviso(AVISO+' Excesso de requisições.'),core.LimiteConsultas)
  self.assertIs(type(core._erro_aviso('Situação cadastral não disponível na Receita Federal.')),core.ErroCadastroRFB)

class Consulta(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.p=sync_playwright().start();cls.browser=cls.p.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox'])
 @classmethod
 def tearDownClass(cls):cls.browser.close();cls.p.stop()
 def setUp(self):self.ctx=self.browser.new_context();self.page=self.ctx.new_page();self.eventos=[]
 def tearDown(self):self.ctx.close()
 def site(self,*,cor='red',nativo=False,apos_fechar=False,quantidade=2,sem_resposta=False):
  import base64
  config=dict(avisos={'01234567':dict(texto=AVISO,cor=cor,nativo=nativo,apos_fechar=apos_fechar)},quantidades={'01234567':quantidade,D2:3},sem_resposta=sem_resposta,pdf=base64.b64encode(pdf_bytes()).decode())
  html=HTML.replace('CONFIG',json.dumps(config));a=html.index('function adicionar()');z=html.index('function excluir()',a);html=html[:a]+JS+html[z:]
  self.ctx.route('**/*',lambda r:r.fulfill(status=200,content_type='text/html',body=html));self.page.goto('https://sisbajud.cnj.jus.br/minuta')
 def executar(self,**opcoes):
  self.site(**opcoes)
  with tempfile.TemporaryDirectory() as tmp,patch.object(core,'_esperar_nova_tentativa',side_effect=AssertionError('Aviso informativo não deve repetir a consulta')):
   ret=executar_com_pagina(self.page,[registro(P1,D1,2),registro(P2,D2,3)],tmp,evento=lambda t,d:self.eventos.append((t,copy.deepcopy(d))))
   rows=[d for t,d in self.eventos if t=='linhas'][-1]
   self.assertEqual(ret['pesquisados'],2);self.assertEqual(self.page.evaluate('window.consultas'),['01234567',D2])
   self.assertEqual(rows[1]['resultado'],'COM RELACIONAMENTO')
   for row in rows:
    self.assertNotIn('cadastral',row['resultado'].lower());self.assertNotIn('cadastral',row['detalhe'].lower())
   w=load_workbook(ret['resultado_excel']);self.assertIn(w.active['C2'].value,('COM RELACIONAMENTO','SEM RELACIONAMENTO'));self.assertEqual(w.active['C3'].value,'COM RELACIONAMENTO');w.close()
   if opcoes.get('quantidade')==0:
    self.assertEqual(rows[0]['resultado'],'SEM RELACIONAMENTO');core.validar_certidao(Path(ret['pasta'])/(P1+'.pdf'),D1)
   else:self.assertEqual(rows[0]['resultado'],'COM RELACIONAMENTO')
   return ret,rows
 def test_aviso_azul_com_relacionamento(self):self.executar(cor='blue')
 def test_aviso_vermelho_com_relacionamento(self):self.executar(cor='red')
 def test_aviso_vermelho_sem_relacionamento_salva_certidao(self):self.executar(cor='red',quantidade=0)
 def test_quantidade_aparece_depois_de_fechar_aviso(self):self.executar(cor='red',apos_fechar=True)
 def test_alerta_nativo_nao_provoca_nova_tentativa(self):self.executar(nativo=True)
 def test_alerta_nativo_sem_relacionamento_salva_certidao(self):self.executar(nativo=True,quantidade=0)
 def test_aviso_sem_quantidade_nao_e_convertido_em_resultado(self):
  self.site(sem_resposta=True);core._abrir_nova_minuta(self.page)
  valores=iter((0,100))
  # O relógio abrevia só a ausência de resposta, fora da espera do campo.
  with patch.object(core,'time',SimpleNamespace(monotonic=lambda:next(valores))),patch.object(core,'aguardar_cancelavel',side_effect=lambda op,cancelar,timeout:op(timeout)):
   with self.assertRaises(core.ConsultaSemResposta):core._consultar_uma_vez(self.page,D1,lambda _:None)

if __name__=='__main__':unittest.main(verbosity=2)
