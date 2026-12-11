"""Campo Material controlado por teclado e histórico removível; todos os dados são fictícios."""
import copy,json,sys,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]));sys.path.insert(0,str(Path(__file__).resolve().parents[2]));sys.path.insert(0,str(Path(__file__).resolve().parent))
import test_deposito_agencia as f
import test_integrado_1353 as anterior
import test_desbloqueio as base
import test_aprovacao_pendente as q
import transferencia as t
import desbloqueio as d
from nomes_teste import NOMES_TESTE
from navegador import URL_ORDENS

KEYBOARD='''<form class="ng-pristine ng-invalid"><mat-form-field class="mat-form-field ng-pristine ng-invalid"><div class="mat-form-field-infix"><input id="agencia" maxlength="4" aria-labelledby="agencia-label" onkeydown="this.dataset.tecla='sim'" oninput="if(this.dataset.tecla!=='sim'){this.value='';return}this.dataset.tecla='';" onkeyup="if(this.value==='1897'){this.closest('form').className='ng-dirty ng-valid'}"><span><label id="agencia-label" for="agencia"><mat-label>Agência para depósito</mat-label> *</label></span></div></mat-form-field></form>'''

class CampoTeclado(unittest.TestCase):
 setUpClass=q.AprovacaoPendente.__dict__['setUpClass'];tearDownClass=q.AprovacaoPendente.__dict__['tearDownClass']
 tearDown=q.AprovacaoPendente.tearDown
 def setUp(self):q.AprovacaoPendente.setUp(self);self.ctx.route('**/*',lambda r:r.abort())
 def preencher(self):t.preencher(t.campos_rotulados(self.page,t.ROTULO_AGENCIA),lambda:False,d.consulta)
 def test_preenchimento_direto_rejeitado_teclado_aceito(self):
  self.page.set_content(KEYBOARD);self.page.locator('#agencia').fill('1897');self.assertEqual(self.page.locator('#agencia').input_value(),'')
  self.preencher();self.assertEqual(self.page.locator('#agencia').input_value(),'1897');self.assertIn('ng-valid',self.page.locator('form').get_attribute('class'))
 def test_ids_inconsistentes_nao_escrevem_no_banco(self):
  html='<input id="banco" readonly value="BANCO FICTICIO">'+KEYBOARD.replace('for="agencia"','for="banco"').replace('aria-labelledby="agencia-label"','')
  self.page.set_content(html);self.preencher();self.assertEqual(self.page.locator('#banco').input_value(),'BANCO FICTICIO');self.assertEqual(self.page.locator('#agencia').input_value(),'1897')
 def test_campo_material_localizado_dentro_do_modal(self):
  html='<input id="banco" readonly value="BANCO FICTICIO"><div role="dialog">'+KEYBOARD.replace('for="agencia"','for="banco"').replace('aria-labelledby="agencia-label"','')+'</div>'
  self.page.set_content(html);campos=t.campos_rotulados(self.page.get_by_role('dialog'),t.ROTULO_AGENCIA)
  self.assertEqual(len(campos),1);self.assertEqual(campos[0].get_attribute('id'),'agencia');t.preencher(campos,lambda:False,d.consulta);self.assertEqual(self.page.locator('#agencia').input_value(),'1897')
 def test_valor_ja_visivel_ainda_atualiza_modelo_pelo_teclado(self):
  self.page.set_content(KEYBOARD);self.page.locator('#agencia').evaluate("e=>e.value='1897'");self.preencher();self.assertIn('ng-valid',self.page.locator('form').get_attribute('class'))
 def test_perda_no_primeiro_blur_repetida_uma_vez(self):
  html=KEYBOARD.replace('id="agencia"','id="agencia" onblur="if(!this.dataset.perdeu){this.dataset.perdeu=1;this.value=\'\'}"')
  self.page.set_content(html);self.preencher();self.assertEqual(self.page.locator('#agencia').input_value(),'1897')
 def test_falha_guarda_estado_do_campo_sem_confirmar(self):
  self.page.set_content(KEYBOARD.replace('maxlength="4"','maxlength="3"'))
  with self.assertRaises(d.ConferenciaNecessaria) as erro:self.preencher()
  dados=erro.exception.detalhes_deposito;self.assertEqual(dados['etapa'],'preencher_agencia');self.assertEqual(dados['passos'][0]['campo']['id'],'agencia');self.assertEqual(dados['passos'][0]['campo']['maximo'],3)

class TransferenciaTeclado(unittest.TestCase):
 setUpClass=q.AprovacaoPendente.__dict__['setUpClass'];tearDownClass=q.AprovacaoPendente.__dict__['tearDownClass']
 tearDown=q.AprovacaoPendente.tearDown;contador=q.AprovacaoPendente.contador
 def setUp(self):q.AprovacaoPendente.setUp(self);self.ctx.route('**/*',lambda r:r.abort())
 def test_fluxo_completo_quando_fill_nao_alimenta_modelo(self):
  js=base.JS+anterior.EXTRA+f.EXTRA
  js=js.replace('oninput="validarDeposito()"','onkeydown="this.dataset.tecla=1" oninput="if(this.dataset.tecla!=1){this.value=String();return}this.dataset.tecla=0;validarDeposito()"')
  p=patch.object(base,'JS',js);p.start();self.addCleanup(p.stop);q.AprovacaoPendente.site(self,[anterior.item(transferencia=True,bloqueado='300,00',divida='1.000,00')])
  self.eventos=[]
  with patch('desdobrar_ordens.ocr_windows.ler_arvore_com_ocr_windows',return_value=[dict(text='Juiz Solicitante: '+NOMES_TESTE[0])]):
   ret=d.executar_com_pagina(self.page,[base.registro(base.P1)],self.base/'saidas',periodo=base.PERIODO,estado_base=self.base/'diario',transferir=True,juizes=NOMES_TESTE,encaminhar_aprovacao=True,evento=lambda k,v:self.eventos.append((k,copy.deepcopy(v))))
  self.assertEqual(self.contador('confirmar_deposito'),1,str(self.eventos));self.assertEqual(self.contador('confirmar'),1);self.assertEqual(self.contador('salvar'),0);self.assertEqual(self.contador('aprovar_final'),0);self.assertTrue((ret['pasta']/(base.P1+'.pdf')).exists())

class HistoricoRemovivel(unittest.TestCase):
 setUpClass=q.AprovacaoPendente.__dict__['setUpClass'];tearDownClass=q.AprovacaoPendente.__dict__['tearDownClass']
 tearDown=q.AprovacaoPendente.tearDown;contador=q.AprovacaoPendente.contador
 def setUp(self):q.AprovacaoPendente.setUp(self);self.ctx.route('**/*',lambda r:r.abort())
 def executar(self):
  self.eventos=[]
  with patch.object(d,'diretorio_estado',return_value=self.base/'perfil'),patch('desdobrar_ordens.ocr_windows.ler_arvore_com_ocr_windows',return_value=[dict(text='Juiz Solicitante: '+NOMES_TESTE[0])]):
   return d.executar_com_pagina(self.page,[base.registro(base.P1)],self.base/'saidas',periodo=base.PERIODO,juizes=NOMES_TESTE,encaminhar_aprovacao=True,evento=lambda k,v:self.eventos.append((k,copy.deepcopy(v))))
 def test_apagar_historico_reconsulta_e_refaz_mesmo_processo(self):
  q.AprovacaoPendente.site(self,[base.item(autocomplete=True)]);primeiro=self.executar();self.assertEqual(self.contador('confirmar'),1,str(self.eventos))
  historico=self.base/'saidas'/d.HISTORICO_CONTROLE;self.assertTrue(historico.exists());self.assertNotEqual(historico.parent,primeiro['pasta'])
  self.page.goto(URL_ORDENS);self.executar();self.assertEqual(self.contador('confirmar'),1)
  # Representa a próxima rodada autorizada após o operador cancelar no site.
  historico.unlink();self.page.goto(URL_ORDENS);terceiro=self.executar();self.assertEqual(self.contador('confirmar'),2,str(self.eventos));self.assertTrue((primeiro['pasta']/(base.P1+'.pdf')).exists());self.assertTrue((terceiro['pasta']/(base.P1+'.pdf')).exists())
 def test_historico_global_antigo_nao_pula_nova_rodada(self):
  perfil=self.base/'perfil';perfil.mkdir();(perfil/'ordens.json').write_text('{arquivo legado não utilizado nesta rodada}')
  q.AprovacaoPendente.site(self,[base.item(autocomplete=True)]);self.executar();self.assertEqual(self.contador('confirmar'),1,str(self.eventos));self.assertTrue((self.base/'saidas'/d.HISTORICO_CONTROLE).exists())
 def test_arquivo_novo_corrompido_nao_e_ignorado(self):
  pasta=self.base/'saidas';pasta.mkdir();hist=pasta/d.HISTORICO_CONTROLE;hist.write_text('corrompido')
  with patch.object(d,'diretorio_estado',return_value=self.base/'perfil'),self.assertRaises(d.DiarioInconsistente):
   with d.historico_execucao(pasta):pass
  self.assertEqual(hist.read_text(),'corrompido')

if __name__=='__main__':unittest.main(verbosity=2)
