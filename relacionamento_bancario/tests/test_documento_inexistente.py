"""Documento inexistente na Receita: ocorrência local, sem repetir ou gerar certidão."""
import base64,copy,csv,json,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
sys.path.insert(0,str(Path(__file__).resolve().parent))
from playwright.sync_api import sync_playwright
from openpyxl import load_workbook
import sisbajud_core as core
from servico import executar_com_pagina
import test_aviso_situacao_cadastral as fixture

AVISO='CPF/CNPJ 00.000.000/0000-00 é inexistente na base de dados da Receita Federal.'

class Classificacao(unittest.TestCase):
 def test_mensagens_de_inexistencia_sao_definitivas(self):
  for texto in (AVISO,AVISO.upper(),AVISO.replace('CNPJ','CPNJ'),AVISO.replace('base de dados','base\nde dados'),'O CPF informado é inexistente na RFB.','CPF 000.000.000-00 não existe na Receita Federal.'):
   with self.subTest(texto=texto):
    erro=core._erro_aviso(texto);self.assertIsInstance(erro,core.DocumentoInexistente);self.assertIn(texto,str(erro))
 def test_aviso_informativo_e_outros_erros_conservam_distincao(self):
  self.assertIsNone(core._erro_aviso(fixture.AVISO))
  self.assertIsInstance(core._erro_aviso('CPF ou CNPJ inválidos.'),core.DocumentoInvalido)
  self.assertIs(type(core._erro_aviso('Erro de cadastro na base de dados RFB')),core.ErroCadastroRFB)
  self.assertIsInstance(core._erro_aviso('Excesso de requisições'),core.LimiteConsultas)
  for texto in ('Serviço da Receita Federal temporariamente indisponível para consultar CPF/CNPJ.','Página inexistente no sistema da Receita Federal para consultar CPF/CNPJ.'):
   self.assertNotIsInstance(core._erro_aviso(texto),core.DocumentoInexistente)

class Lote(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.p=sync_playwright().start();cls.browser=cls.p.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox'])
 @classmethod
 def tearDownClass(cls):cls.browser.close();cls.p.stop()
 def setUp(self):self.ctx=self.browser.new_context();self.page=self.ctx.new_page()
 def tearDown(self):self.ctx.close()
 def executar(self,*,mensagem=AVISO,nativo=False,cor='red'):
  config=dict(avisos={'01234567':dict(texto=mensagem,cor=cor,nativo=nativo,apos_fechar=False)},quantidades={'01234567':0,fixture.D2:3},pdf=base64.b64encode(fixture.pdf_bytes()).decode())
  html=fixture.HTML.replace('CONFIG',json.dumps(config));i=html.index('function adicionar()');f=html.index('function excluir()',i);html=html[:i]+fixture.JS+html[f:]
  self.ctx.route('**/*',lambda r:r.fulfill(status=200,content_type='text/html',body=html));self.page.goto('https://sisbajud.cnj.jus.br/minuta')
  eventos=[]
  dados=[fixture.registro(fixture.P1,fixture.D1,2),fixture.registro(fixture.P2,fixture.D2,3)]
  with tempfile.TemporaryDirectory() as tmp,patch.object(core,'_esperar_nova_tentativa',side_effect=AssertionError('Documento inexistente não deve ser repetido')):
   ret=executar_com_pagina(self.page,dados,tmp,evento=lambda t,d:eventos.append((t,copy.deepcopy(d))))
   rows=[d for t,d in eventos if t=='linhas'][-1]
   self.assertEqual([r['resultado'] for r in rows],['CPF/CNPJ INEXISTENTE','COM RELACIONAMENTO'])
   self.assertIn(mensagem,rows[0]['detalhe']);self.assertEqual(rows[0]['quantidade'],'')
   self.assertEqual(self.page.evaluate('window.consultas'),['01234567',fixture.D2])
   self.assertEqual(ret['pesquisados'],1);self.assertEqual(ret['sem_relacionamento'],0);self.assertFalse(list(Path(ret['pasta']).glob('*.pdf')))
   w=load_workbook(ret['resultado_excel']);self.assertEqual(w.active['C2'].value,'CPF/CNPJ INEXISTENTE');self.assertEqual(w.active['C3'].value,'COM RELACIONAMENTO');self.assertIn(mensagem,w['Detalhes']['F2'].value);w.close()
   with Path(ret['resultado_geral_csv']).open(encoding='utf-8-sig',newline='') as arq:linhas=list(csv.DictReader(arq,delimiter=';'))
   self.assertEqual(linhas[0]['STATUS'],'CPF/CNPJ INEXISTENTE')
 def test_mensagem_vermelha_pula_apenas_o_primeiro_processo(self):self.executar()
 def test_alerta_nativo_tambem_segue_sem_repetir(self):self.executar(nativo=True)
 def test_inexistente_sem_prefixo_base_de_dados_nao_entra_em_retentativas(self):self.executar(mensagem='O CNPJ informado é inexistente na RFB.')

if __name__=='__main__':unittest.main(verbosity=2)
