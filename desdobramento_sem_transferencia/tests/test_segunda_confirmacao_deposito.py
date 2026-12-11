"""Salvar reabre depósito já preenchido; não redigitar nem duplicar protocolo."""
import copy,sys,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]));sys.path.insert(0,str(Path(__file__).resolve().parents[2]));sys.path.insert(0,str(Path(__file__).resolve().parent))
import test_nao_respostas as n
import test_deposito_agencia as ag
import test_integrado_1353 as f
import test_desbloqueio as base
import test_aprovacao_pendente as q
import desbloqueio as d
from nomes_teste import NOMES_TESTE
from navegador import URL_ORDENS

EXTRA=r'''
const abrirDepositoBase=abrirDeposito;
abrirDeposito=function(){abrirDepositoBase();document.querySelector('#agencia').addEventListener('keydown',e=>{if(/^[0-9]$/.test(e.key))metrica('digitos_agencia')})};
confirmarDeposito=function(){
 if(document.querySelector('#agencia').value!=='1897')throw Error('Agência incorreta');
 metrica('confirmar_deposito');sessionStorage.setItem('agencia_confirmada','1897');document.querySelector('#deposito').remove();
 if(window.depositoReaberto){sessionStorage.setItem('deposito_salvo_'+selecionada.protocolo,'sim');formularioFinanceiro('salvo')}
};
salvarFinanceiro=function(){
 if(!cancelamentosProntos())throw Error('Não-respostas não canceladas');
 metrica('salvar');const cliques=Number(sessionStorage.getItem('salvar'));
 if(selecionada.salvar_sempre||selecionada.segundo_salvar&&cliques===1)return;
 if(selecionada.protocolo_atras_modal)document.querySelector('#app').insertAdjacentHTML('afterbegin','<button onclick="protocolarFinanceiro()">Protocolar</button>');
 window.depositoReaberto=true;abrirDeposito();const campo=document.querySelector('#agencia');campo.value=selecionada.agencia_divergente?'0000':'1897';
 document.querySelector('#confirmar-deposito').disabled=!!selecionada.segundo_confirmar_desabilitado;
};
'''

class SegundaConfirmacao(unittest.TestCase):
 setUpClass=q.AprovacaoPendente.__dict__['setUpClass'];tearDownClass=q.AprovacaoPendente.__dict__['tearDownClass']
 tearDown=q.AprovacaoPendente.tearDown;contador=q.AprovacaoPendente.contador
 def setUp(self):q.AprovacaoPendente.setUp(self);self.ctx.route('**/*',lambda r:r.abort())
 def site(self,**kw):
  js=base.JS+f.EXTRA+ag.EXTRA+n.EXTRA+EXTRA
  p=patch.object(base,'JS',js);p.start();self.addCleanup(p.stop);o=f.item(transferencia=True,bloqueado='300,00',divida='1.000,00',bancos=[dict(nome='VERDE',valor='300,00'),dict(nome='NAO RESPONDEU',verde=False,nao=True,fechado=True)],**kw);q.AprovacaoPendente.site(self,[o])
 def executar(self):
  self.eventos=[]
  with patch('desdobrar_ordens.ocr_windows.ler_arvore_com_ocr_windows',return_value=[dict(text='Juiz Solicitante: '+NOMES_TESTE[0])]):
   ret=d.executar_com_pagina(self.page,[base.registro(base.P1)],self.base/'saidas',periodo=base.PERIODO,estado_base=self.base/'diario',transferir=True,juizes=NOMES_TESTE,encaminhar_aprovacao=True,evento=lambda k,v:self.eventos.append((k,copy.deepcopy(v))))
  self.linha=[v for k,v in self.eventos if k=='linhas'][-1][0];return ret
 def test_salvar_reabre_1897_confirma_sem_digitar_outra_vez(self):
  self.site();ret=self.executar();self.assertEqual(self.contador('confirmar'),1,str(self.eventos));self.assertEqual(self.contador('salvar'),1);self.assertEqual(self.contador('confirmar_deposito'),2);self.assertEqual(self.contador('digitos_agencia'),4);self.assertEqual(self.contador('cancelar_nao'),1);self.assertEqual(self.contador('aprovar_final'),0)
  self.assertTrue((ret['pasta']/(base.P1+'.pdf')).exists());self.assertEqual(self.linha['resultado'],'Valor transferido | Recibo Salvo | Pendente de conferência')
 def test_segundo_salvar_quando_primeiro_nao_libera_protocolar(self):
  self.site(segundo_salvar=True);self.executar();self.assertEqual(self.contador('confirmar'),1,str(self.eventos));self.assertEqual(self.contador('salvar'),2);self.assertEqual(self.contador('confirmar_deposito'),2);self.assertEqual(self.contador('digitos_agencia'),4)
 def test_agencia_divergente_na_reabertura_nao_confirma(self):
  self.site(agencia_divergente=True);self.executar();self.assertEqual(self.contador('confirmar'),0);self.assertEqual(self.contador('confirmar_deposito'),1);self.assertEqual(self.contador('salvar'),1);self.assertNotIn('Recibo Salvo',self.linha['resultado'])
 def test_confirmar_reaberto_desabilitado_nao_e_forcado(self):
  self.site(segundo_confirmar_desabilitado=True);self.executar();self.assertEqual(self.contador('confirmar'),0);self.assertEqual(self.contador('confirmar_deposito'),1);self.assertEqual(self.contador('salvar'),1)
 def test_sem_protocolar_nao_repete_salvar_indefinidamente(self):
  self.site(salvar_sempre=True);self.executar();self.assertEqual(self.contador('salvar'),2);self.assertEqual(self.contador('confirmar'),0);self.page.goto(URL_ORDENS);self.executar();self.assertEqual(self.contador('salvar'),2);self.assertEqual(self.contador('confirmar'),0)
 def test_modal_tem_prioridade_sobre_protocolar_atras(self):
  self.site(protocolo_atras_modal=True);self.executar();self.assertEqual(self.contador('confirmar_deposito'),2,str(self.eventos));self.assertEqual(self.contador('confirmar'),1);self.assertEqual(self.contador('salvar'),1)

if __name__=='__main__':unittest.main(verbosity=2)
