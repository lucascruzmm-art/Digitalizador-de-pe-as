"""Retentativas no mesmo documento com avisos de tipos diferentes e espera fixa cooperativa."""
import base64,copy,json,sys,tempfile,time,unittest
from pathlib import Path
from unittest.mock import patch,Mock
from types import SimpleNamespace
sys.path.insert(0,str(Path(__file__).resolve().parents[1]));sys.path.insert(0,str(Path(__file__).resolve().parent))
from playwright.sync_api import sync_playwright
from openpyxl import load_workbook
import sisbajud_core as core
from servico import executar_com_pagina
from test_fluxo_playwright import HTML,P1,P2,D1,D2,pdf_bytes,registro

JS=r'''
window.consultas=JSON.parse(sessionStorage.getItem('consultas')||'[]');
function adicionar(){
 const campo=document.querySelector('input'),doc=campo.value;campo.value='';
 window.consultas.push(doc);sessionStorage.setItem('consultas',JSON.stringify(window.consultas));
 const key='tentativas_'+doc,n=Number(sessionStorage.getItem(key)||0);sessionStorage.setItem(key,n+1);
 const seq=config.sequencias[doc]||[],passo=seq[Math.min(n,seq.length-1)]||{};
 if(passo.nativo){alert(passo.texto);return;}
 if(passo.texto){
  const el=document.createElement(passo.snack?'mat-snack-bar-container':'div');
  if(!passo.snack){el.className='swal2-popup';el.setAttribute('role','dialog');}
  el.style.cssText='padding:12px;background:'+(passo.cor||'red')+';color:white';
  el.appendChild(document.createTextNode(passo.texto));
  const bt=document.createElement('button');bt.textContent=passo.sem_fechar?'Sim':'FECHAR';
  bt.onclick=()=>{if(passo.sem_fechar)sessionStorage.setItem('acao_indevida','sim');else{sessionStorage.setItem('fechados',Number(sessionStorage.getItem('fechados')||0)+1);el.remove()}};
  el.appendChild(bt);document.body.appendChild(el);return;
 }
 const qtd=passo.qtd!==undefined?passo.qtd:3;
 document.querySelector('tbody').innerHTML=`<tr class="mat-row"><td class="mat-column-qtdeRelacionamentos"><button>${qtd}</button></td><td class="mat-column-acoes"><button onclick="document.querySelector('#menu').hidden=false">Ações</button></td></tr>`;
}
'''
class Retentativas(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.p=sync_playwright().start();cls.browser=cls.p.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox','--disable-dev-shm-usage'])
 @classmethod
 def tearDownClass(cls):cls.browser.close();cls.p.stop()
 def setUp(self):self.ctx=self.browser.new_context();self.page=self.ctx.new_page();self.esperas=[]
 def tearDown(self):self.ctx.close()
 def site(self,sequencias):
  config=dict(sequencias=sequencias,pdf=base64.b64encode(pdf_bytes()).decode())
  html=HTML.replace('CONFIG',json.dumps(config));a=html.index('function adicionar()');z=html.index('function excluir()',a);html=html[:a]+JS+html[z:]
  self.ctx.route('**/*',lambda route:route.fulfill(status=200,content_type='text/html',body=html));self.page.goto('https://sisbajud.cnj.jus.br/minuta')
 def pausa(self,page,segundos,cancelar,log):
  self.esperas.append(segundos)
  core._esperar_original(page,.001,cancelar,log)
 def executar(self,dados,cancelar=lambda:False):
  self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.eventos=[]
  with patch.object(core,'_esperar_original',core._esperar_nova_tentativa,create=True),patch.object(core,'_esperar_nova_tentativa',side_effect=self.pausa):
   ret=executar_com_pagina(self.page,dados,self.tmp.name,cancelar=cancelar,evento=lambda t,d:self.eventos.append((t,copy.deepcopy(d))))
  return ret,[d for t,d in self.eventos if t=='linhas'][-1]
 def test_excesso_repetido_depois_resultado_e_proximo_processo(self):
  msg=dict(texto='Acesso interrompido por excesso de requisições, tente novamente em alguns instantes.',snack=True)
  self.site({'01234567':[msg,msg,msg,dict(qtd=2)],D2:[dict(qtd=3)]})
  ret,rows=self.executar([registro(P1,D1,2),registro(P2,D2,3)])
  self.assertEqual(ret['pesquisados'],2);self.assertEqual([r['resultado'] for r in rows],['COM RELACIONAMENTO']*2)
  self.assertEqual(self.page.evaluate('window.consultas'),['01234567']*4+[D2])
  self.assertEqual(self.esperas,[3,3,3]);self.assertEqual(self.page.evaluate("sessionStorage.getItem('fechados')"),'3')
  self.assertTrue(any(t=='fase' and P1 in d for t,d in self.eventos))
  for t,d in self.eventos:
   if t=='linhas':self.assertTrue(all(r['resultado']!='SEM RELACIONAMENTO' for r in d))
 def test_mensagens_variadas_e_alerta_nativo_antes_da_certidao(self):
  self.site({'01234567':[dict(texto='Erro temporário de processamento'),dict(texto='Serviço temporariamente indisponível'),dict(texto='Aguarde a resposta',cor='blue'),dict(nativo=True,texto='Erro temporário. Tente novamente.'),dict(qtd=0)]})
  ret,rows=self.executar([registro(P1,D1,2)])
  self.assertEqual(ret['sem_relacionamento'],1);self.assertEqual(rows[0]['resultado'],'SEM RELACIONAMENTO')
  self.assertEqual(self.page.evaluate('window.consultas'),['01234567']*5)
  self.assertEqual(self.esperas,[3,3,3,3]);self.assertEqual(self.page.evaluate("sessionStorage.getItem('fechados')"),'3')
  self.assertEqual(len(list(Path(ret['pasta']).glob('*.pdf'))),1);core.validar_certidao(Path(ret['pasta'])/(P1+'.pdf'),D1)
  self.assertEqual(len(self.ctx.pages),1);self.assertEqual(self.page.listener_count('dialog') if hasattr(self.page,'listener_count') else 0,0)
 def test_excesso_azul_tambem_usa_espera_fixa(self):
  self.site({D2:[dict(texto='Excesso de requisições. Aguarde 2 minutos.',cor='blue'),dict(qtd=1)]})
  ret,rows=self.executar([registro(P1,D2,2)]);self.assertEqual(self.esperas,[3]);self.assertEqual(rows[0]['resultado'],'COM RELACIONAMENTO')
 def test_limite_persistente_so_para_quando_operador_pede(self):
  self.site({'01234567':[dict(texto='Excesso de requisições',snack=True)]})
  cancelar=lambda:len(self.page.evaluate('window.consultas'))>=3
  ret,rows=self.executar([registro(P1,D1,2),registro(P2,D2,3)],cancelar)
  self.assertEqual(ret['pesquisados'],0);self.assertEqual([r['resultado'] for r in rows],['INTERROMPIDO','PENDENTE'])
  self.assertEqual(self.page.evaluate('window.consultas'),['01234567']*3);self.assertFalse(list(Path(ret['pasta']).glob('*.pdf')))
 def test_espera_longa_interrompe_sem_aguardar_prazo(self):
  self.site({});inicio=time.monotonic()
  with self.assertRaisesRegex(RuntimeError,'operador'):
   core._esperar_nova_tentativa(self.page,180,lambda:time.monotonic()-inicio>.12,lambda t:None)
  self.assertLess(time.monotonic()-inicio,1)
 def test_nao_aceita_sim_em_pergunta_desconhecida(self):
  self.site({D2:[dict(texto='Confirmação do sistema',sem_fechar=True),dict(qtd=1)]})
  ret,rows=self.executar([registro(P1,D2,2)]);self.assertEqual(rows[0]['resultado'],'COM RELACIONAMENTO')
  self.assertIsNone(self.page.evaluate("sessionStorage.getItem('acao_indevida')"))
 def test_resposta_nao_numerica_e_consultada_novamente(self):
  self.site({D2:[dict(qtd='indisponível'),dict(qtd=4)]})
  ret,rows=self.executar([registro(P1,D2,2)]);self.assertEqual(rows[0]['quantidade'],4);self.assertEqual(len(self.page.evaluate('window.consultas')),2)
 def test_reconstrucao_temporariamente_indisponivel_tambem_repete(self):
  self.site({D2:[dict(texto='Tente novamente'),dict(qtd=2)]})
  real=core._reiniciar_pesquisa;tentativas=[]
  def reconstruir(*args,**kw):
   tentativas.append(1)
   if len(tentativas)<3:raise RuntimeError('Minutas temporariamente indisponíveis')
   return real(*args,**kw)
  with patch.object(core,'_reiniciar_pesquisa',side_effect=reconstruir):ret,rows=self.executar([registro(P1,D2,2)])
  self.assertEqual(len(tentativas),3);self.assertEqual(self.esperas,[3,3,3]);self.assertEqual(rows[0]['resultado'],'COM RELACIONAMENTO')
 def test_fora_da_rotina_interrompe_sem_reconsultar(self):
  self.site({});self.page.goto('https://sisbajud.cnj.jus.br/login')
  with self.assertRaises(core.RecuperacaoInsegura):core.consultar(self.page,D2,lambda t:None)
  self.assertEqual(self.page.evaluate('window.consultas'),[])
 def test_erro_rfb_registra_sem_repetir_e_continua_proximo(self):
  mensagem='Erro de cadastro na base de dados RFB Receita Federal'
  self.site({'01234567':[dict(texto=mensagem),dict(qtd=0)],D2:[dict(qtd=2)]})
  ret,rows=self.executar([registro(P1,D1,2),registro(P2,D2,3)])
  self.assertEqual(self.page.evaluate('window.consultas'),['01234567',D2]);self.assertEqual(self.esperas,[])
  self.assertEqual([r['resultado'] for r in rows],['ERRO_CADASTRO_RFB','COM RELACIONAMENTO'])
  self.assertIn(mensagem,rows[0]['detalhe']);self.assertEqual(ret['sem_relacionamento'],0)
  self.assertFalse(list(Path(ret['pasta']).glob('*.pdf')))
  w=load_workbook(ret['resultado_excel']);self.assertEqual(w.active['C2'].value,'ERRO_CADASTRO_RFB');self.assertEqual(w.active['C3'].value,'COM RELACIONAMENTO');w.close()
 def test_documento_invalido_vermelho_ou_nativo_registra_e_continua(self):
  for nativo in (False,True):
   with self.subTest(nativo=nativo):
    self.esperas.clear()
    mensagem='CPF ou CNPJ inválidos.'
    self.site({'01234567':[dict(texto=mensagem,nativo=nativo)],D2:[dict(qtd=1)]})
    self.page.evaluate('sessionStorage.clear(); window.consultas=[]')
    ret,rows=self.executar([registro(P1,D1,2),registro(P2,D2,3)])
    self.assertEqual(self.page.evaluate('window.consultas'),['01234567',D2]);self.assertEqual(self.esperas,[])
    self.assertEqual([r['resultado'] for r in rows],['CPF/CNPJ INVÁLIDO','COM RELACIONAMENTO'])
    self.assertIn(mensagem,rows[0]['detalhe']);self.assertEqual(ret['sem_relacionamento'],0)
 def test_100_falhas_exatas_99_pausas_e_proximo_processo(self):
  from playwright.sync_api import Locator
  self.site({'01234567':[dict(texto='Excesso de requisições',snack=True)],D2:[dict(qtd=1)]})
  # Acelera só digitação/esperas da página fictícia; o laço de produção conserva 100 e 3 s.
  with patch.object(Locator,'press_sequentially',lambda alvo,texto,**kw:alvo.fill(texto)),patch.object(self.page,'wait_for_timeout',return_value=None):
   ret,rows=self.executar([registro(P1,D1,2),registro(P2,D2,3)])
  self.assertEqual(self.page.evaluate('window.consultas'),['01234567']*100+[D2])
  self.assertEqual(self.esperas,[3]*99)
  self.assertEqual([r['resultado'] for r in rows],['LIMITE DE TENTATIVAS','COM RELACIONAMENTO'])
  self.assertIn('100 tentativas',rows[0]['detalhe']);self.assertIn('Excesso de requisições',rows[0]['detalhe'])
  self.assertEqual(ret['sem_relacionamento'],0);self.assertFalse(list(Path(ret['pasta']).glob('*.pdf')))
  w=load_workbook(ret['resultado_excel']);self.assertEqual(w.active['C2'].value,'LIMITE DE TENTATIVAS');self.assertEqual(w.active['C3'].value,'COM RELACIONAMENTO');w.close()

class RegrasDeTentativas(unittest.TestCase):
 def pagina(self):return SimpleNamespace(url='https://sisbajud.cnj.jus.br/minuta/cadastrar',on=Mock(),remove_listener=Mock())
 def test_textos_de_documento_e_cadastro_classificados_sem_confundir_indisponibilidade(self):
  for texto in ('CPF ou CNPJ inválidos.','CPF ou CPNJ inválidos.','CPF/CNPJ inválido','CPF inválido.','CNPJ INVALIDO','CPF ou\nCNPJ inválidos.'):
   with self.subTest(texto=texto):self.assertIsInstance(core._erro_aviso(texto),core.DocumentoInvalido)
  for texto in ('Erro de cadastro na base de dados RFB','Erro cadastral na Receita Federal'):
   self.assertIsInstance(core._erro_aviso(texto),core.ErroCadastroRFB)
  self.assertIs(type(core._erro_aviso('Serviço temporariamente indisponível')),core.AvisoConsulta)
  self.assertIsInstance(core._erro_aviso('Excesso de requisições'),core.LimiteConsultas)
 def test_sucesso_na_centesima_tentativa_e_contagem_reiniciada_no_proximo(self):
  page=self.pagina();falha=core.ConsultaSemResposta('Sem tabela')
  with patch.object(core,'_consultar_uma_vez',side_effect=[falha]*99+[(2,'linha'),(3,'outra')]) as consulta,patch.object(core,'_reiniciar_pesquisa'),patch.object(core,'_fechar_avisos_consulta'),patch.object(core,'_esperar_nova_tentativa') as espera:
   self.assertEqual(core.consultar(page,D2,lambda t:None),(2,'linha'))
   self.assertEqual(core.consultar(page,D2,lambda t:None),(3,'outra'))
  self.assertEqual(consulta.call_count,101);self.assertEqual(espera.call_count,99)
  self.assertTrue(all(c.args[1]==3 for c in espera.call_args_list));self.assertEqual(page.remove_listener.call_count,2)
 def test_falha_temporaria_de_reconstrucao_tambem_respeita_100(self):
  page=self.pagina()
  with patch.object(core,'_consultar_uma_vez',side_effect=core.ConsultaSemResposta('Sem tabela')) as consulta,patch.object(core,'_reiniciar_pesquisa',side_effect=RuntimeError('Minutas indisponíveis')) as reiniciar,patch.object(core,'_fechar_avisos_consulta'),patch.object(core,'_esperar_nova_tentativa') as espera:
   with self.assertRaisesRegex(core.ConsultaEsgotada,'100 tentativas'):core.consultar(page,D2,lambda t:None)
  self.assertEqual(consulta.call_count,1);self.assertEqual(reiniciar.call_count,99);self.assertEqual(espera.call_count,99)
  page.remove_listener.assert_called_once()
if __name__=='__main__':unittest.main(verbosity=2)
