"""Janela de agência reproduzida da referência visual; dados financeiros fictícios."""
import copy,json,sys,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]));sys.path.insert(0,str(Path(__file__).resolve().parents[2]));sys.path.insert(0,str(Path(__file__).resolve().parent))
import test_integrado_1353 as f
import test_desbloqueio as base
import test_aprovacao_pendente as q
import desbloqueio as d
import transferencia as t
from nomes_teste import NOMES_TESTE
from navegador import URL_ORDENS

EXTRA=r'''
const agenciaFormulario=formularioFinanceiro;
formularioFinanceiro=function(fase='inicial'){
 if(fase==='inicial'&&sessionStorage.getItem('deposito_salvo_'+selecionada.protocolo))fase='salvo';
 agenciaFormulario(fase);
 document.querySelector('#judicial')?.closest('label').remove();
 // O resumo após confirmar não repete a agência na página.
 for(const el of document.querySelectorAll('#app > p'))if(el.innerText.startsWith('Conta judicial:'))el.remove();
 if(fase==='inicial')document.querySelector('#app').insertAdjacentHTML('afterbegin','<button onclick="abrirDeposito()">Informar Depósito Judicial</button>');
};
function abrirDeposito(){
 metrica('abrir_deposito');const wrapper=document.createElement('div');wrapper.setAttribute('role','dialog');wrapper.id='deposito';
 wrapper.innerHTML='<mat-dialog-container><h2>Dados para Depósito Judicial (Transferência)</h2><p>Os dados de depósito informados serão aplicados a todas as transferências desta minuta.</p><p>Titular da conta de depósito judicial: TITULAR FICTÍCIO</p><label>Tipo de crédito<select><option>Geral</option></select></label><label>Instituição Financeira para Depósito<input readonly value="00001 - BCO DO BRASIL S.A."></label><label>Agência para depósito *<input id="agencia" placeholder="Agência para depósito *" oninput="validarDeposito()"></label><button onclick="this.closest(\'#deposito\').remove()">Cancelar</button><button id="confirmar-deposito" disabled onclick="confirmarDeposito()">Confirmar</button></mat-dialog-container>';
 document.body.appendChild(wrapper);
}
function validarDeposito(){setTimeout(()=>{const el=document.querySelector('#confirmar-deposito');if(el)el.disabled=selecionada.deposito_desabilitado||document.querySelector('#agencia').value!=='1897'},selecionada.deposito_atraso?300:0)}
function confirmarDeposito(){
 if(document.querySelector('#agencia').value!=='1897')throw Error('Agência diferente de 1897');
 metrica('confirmar_deposito');sessionStorage.setItem('agencia_confirmada','1897');sessionStorage.setItem('deposito_salvo_'+selecionada.protocolo,'sim');if(selecionada.deposito_resposta_incerta){document.querySelector('#confirmar-deposito').disabled=true;return}document.querySelector('#deposito').remove();formularioFinanceiro('salvo');
}
if(location.pathname.endsWith('/desdobrar')){selecionada=ordens.find(o=>location.pathname.includes('/'+o.protocolo+'/'));formularioFinanceiro()}
'''

class DepositoAgencia(unittest.TestCase):
 setUpClass=q.AprovacaoPendente.__dict__['setUpClass'];tearDownClass=q.AprovacaoPendente.__dict__['tearDownClass']
 tearDown=q.AprovacaoPendente.tearDown;contador=q.AprovacaoPendente.contador
 def setUp(self):
  q.AprovacaoPendente.setUp(self);self.ctx.route('**/*',lambda r:r.fulfill(status=200,content_type='text/html',body='<p>Página fictícia</p>'))
 def site(self,**kw):
  js=base.JS+f.EXTRA+EXTRA
  p=patch.object(base,'JS',js);p.start();self.addCleanup(p.stop);self.ordem=f.item(transferencia=True,bloqueado='300,00',divida='1.000,00',**kw);q.AprovacaoPendente.site(self,[self.ordem])
 def executar(self):
  self.eventos=[]
  with patch('desdobrar_ordens.ocr_windows.ler_arvore_com_ocr_windows',return_value=[dict(text='Juiz Solicitante: '+NOMES_TESTE[0])]):
   ret=d.executar_com_pagina(self.page,[base.registro(base.P1)],self.base/'saidas',periodo=base.PERIODO,estado_base=self.base/'diario',transferir=True,juizes=NOMES_TESTE,encaminhar_aprovacao=True,evento=lambda a,b:self.eventos.append((a,copy.deepcopy(b))))
  self.linha=[v for k,v in self.eventos if k=='linhas'][-1][0];return ret
 def test_agencia_1897_confirma_protocola_recibo_sem_novo_salvar(self):
  self.site();ret=self.executar();self.assertEqual(self.contador('confirmar'),1,str(self.eventos));self.assertEqual(self.contador('confirmar_deposito'),1);self.assertEqual(self.contador('salvar'),0);self.assertEqual(self.contador('aprovar_final'),0)
  self.assertEqual(self.page.evaluate("sessionStorage.getItem('agencia_confirmada')"),'1897');self.assertEqual(self.contador('transferir'),2);self.assertEqual(self.contador('desbloquear'),0)
  self.assertEqual(self.linha['resultado'],'Valor transferido | Recibo Salvo | Pendente de conferência');self.assertTrue((ret['pasta']/(base.P1+'.pdf')).exists())
  registro=next(iter(json.loads((self.base/'diario'/'ordens.json').read_text()).values()));self.assertEqual(registro['plano']['confirmacao_deposito']['agencia'],'1897')
 def test_confirmar_agencia_aguarda_habilitacao(self):
  self.site(deposito_atraso=True);self.executar();self.assertEqual(self.contador('confirmar_deposito'),1,str(self.eventos));self.assertEqual(self.contador('confirmar'),1)
 def test_confirmar_deposito_desabilitado_nao_protocola(self):
  self.site(deposito_desabilitado=True);self.executar();self.assertEqual(self.contador('confirmar_deposito'),0);self.assertEqual(self.contador('confirmar'),0);self.assertNotIn('Recibo Salvo',self.linha['resultado'])
 def test_diario_gravado_antes_de_confirmar_deposito(self):
  self.site();real=d.Diario.gravar;estados=[]
  def gravar(diario,plano,estado,**kw):
   if estado=='SALVAMENTO_SOLICITADO':self.assertEqual(self.contador('confirmar_deposito'),0)
   estados.append(estado);return real(diario,plano,estado,**kw)
  with patch.object(d.Diario,'gravar',gravar):self.executar()
  self.assertLess(estados.index('SALVAMENTO_SOLICITADO'),estados.index('RASCUNHO_SALVO'));self.assertEqual(self.contador('confirmar'),1,str(self.eventos))
 def test_retomada_apos_deposito_confirmado_nao_repete_deposito(self):
  self.site(bancos=[dict(nome='BANCO A',valor='200,00',fechado=True),dict(nome='BANCO B',valor='100,00',fechado=True)])
  with patch.object(d,'protocolar_salvo',side_effect=d.ConferenciaNecessaria('Teste: parada após depósito salvo')):self.executar()
  self.assertEqual(self.contador('confirmar_deposito'),1,str(self.eventos));self.assertEqual(self.contador('confirmar'),0)
  self.page.goto(URL_ORDENS);self.executar();self.assertEqual(self.contador('confirmar'),1,str(self.eventos));self.assertEqual(self.contador('confirmar_deposito'),1);self.assertEqual(self.contador('salvar'),0)
 def test_recibo_recuperado_nao_repete_deposito_ou_protocolo(self):
  self.site();self.executar();self.assertEqual(self.contador('confirmar'),1,str(self.eventos));self.page.goto(URL_ORDENS);self.executar()
  self.assertEqual(self.contador('confirmar'),1);self.assertEqual(self.contador('confirmar_deposito'),1);self.assertEqual(self.linha['resultado'],'Recibo Salvo | Pendente de conferência')
 def test_resposta_incerta_do_deposito_nao_repete_confirmacao(self):
  self.site(deposito_resposta_incerta=True);self.executar();self.assertEqual(self.contador('confirmar_deposito'),1);self.assertEqual(self.contador('confirmar'),0)
  self.page.goto(URL_ORDENS);self.executar();self.assertEqual(self.contador('confirmar_deposito'),1);self.assertEqual(self.contador('confirmar'),0);self.assertNotIn('Recibo Salvo',self.linha['resultado'])
 def test_confirmacao_persistida_nao_serve_para_outra_ordem(self):
  self.page.goto(URL_ORDENS+'/1/desdobrar');plano=dict(conta_judicial='1897',processo=base.P1,protocolo='1',assinatura='assinatura-ficticia');plano['confirmacao_deposito']=dict(agencia='1897',processo=base.P1,protocolo='1',assinatura=plano['assinatura'],url=self.page.url,modal_confirmado=True)
  self.assertTrue(t.prova_valida(self.page,plano));self.page.goto(URL_ORDENS+'/2/desdobrar');self.assertFalse(t.prova_valida(self.page,plano))
 def test_pendencia_deposito_tem_texto_curto(self):
  from apresentacao import pendencia_curta
  self.assertEqual(pendencia_curta(dict(estado='ERRO',detalhe='Confirmar dados para depósito permanece desabilitado pelo Sisbajud.')),'Pendente | Depósito não confirmado')
 def test_resumo_divergente_supera_confirmacao_anterior(self):
  self.page.goto(URL_ORDENS+'/1/desdobrar');self.page.set_content('<p>Agência para depósito: 0000</p>')
  plano=dict(conta_judicial='1897',processo=base.P1,protocolo='1',assinatura='x');plano['confirmacao_deposito']=dict(agencia='1897',processo=base.P1,protocolo='1',assinatura='x',url=self.page.url,modal_confirmado=True)
  with self.assertRaises(d.ConferenciaNecessaria):t.conferir_conta_salva(self.page,plano)

if __name__=='__main__':unittest.main(verbosity=2)
