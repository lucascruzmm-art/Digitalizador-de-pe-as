"""Ocorrências locais, retomada por comandos nativos e observação após PDF validado."""
import copy,json,sys,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]));sys.path.insert(0,str(Path(__file__).resolve().parents[2]));sys.path.insert(0,str(Path(__file__).resolve().parent))
import test_aprovacao_pendente as q
import test_desbloqueio as f
import desbloqueio as d
import ocr_juiz as o
from nomes_teste import NOMES_TESTE
from test_fluxo_playwright import P2
from navegador import URL_ORDENS

EXTRA=r'''
const formularioAnterior=formularioFinanceiro;
formularioFinanceiro=function(fase='inicial'){
 if(fase==='inicial'&&selecionada.protocolo_servidor){fase='enviado';history.replaceState({},'','/ordem-judicial/'+selecionada.protocolo+'/detalhar')}
 else if(fase==='inicial'&&selecionada.rascunho_servidor)fase='salvo';
 formularioAnterior(fase);
 if(fase==='salvo')document.querySelector('#app').insertAdjacentHTML('beforeend','<div>Operações preparadas: Desbloqueio de Valores</div>');
 if(selecionada.sem_acao)document.querySelectorAll('select,mat-select').forEach(e=>e.remove());
 if(fase==='salvo'&&selecionada.rascunho_transferencia)document.querySelector('select').value='T';
};
if(location.pathname.endsWith('/desdobrar')){selecionada=ordens.find(o=>location.pathname.includes('/'+o.protocolo+'/'));formularioFinanceiro()}
'''

class LoteContinuo(unittest.TestCase):
 setUpClass=q.AprovacaoPendente.__dict__['setUpClass'];tearDownClass=q.AprovacaoPendente.__dict__['tearDownClass']
 setUp=q.AprovacaoPendente.setUp;tearDown=q.AprovacaoPendente.tearDown;contador=q.AprovacaoPendente.contador
 def site(self,ordens):
  p=patch.object(f,'JS',f.JS+EXTRA);p.start();self.addCleanup(p.stop);q.AprovacaoPendente.site(self,ordens)
 def executar(self,processos=None,**kwargs):
  self.eventos=[];o._CACHE.clear()
  with patch('desdobrar_ordens.ocr_windows.ler_arvore_com_ocr_windows',return_value=[dict(text='Juiz Solicitante: '+NOMES_TESTE[0])]):
   return d.executar_com_pagina(self.page,[f.registro(p,i+2) for i,p in enumerate(processos or [f.P1])],self.base/'saidas',periodo=f.PERIODO,estado_base=self.base/'diario',encaminhar_aprovacao=True,evento=lambda t,v:self.eventos.append((t,copy.deepcopy(v))),**kwargs)
 def semear(self,ordem,estado='RASCUNHO_SALVO'):
  self.page.goto(URL_ORDENS+'/'+ordem['protocolo']+'/desdobrar');d.abrir_respostas(self.page,lambda:False)
  plano=dict(processo=ordem['processo'],protocolo=ordem['protocolo'],juiz=NOMES_TESTE[0],bloqueado='1.30',contas=d.contas_da_ordem(self.page),url=self.page.url);plano['assinatura']=d.assinatura(plano)
  (self.base/'diario').mkdir(exist_ok=True);d.Diario(self.base/'diario'/'ordens.json').gravar(plano,estado,encaminhar_aprovacao=True,url_rascunho=self.page.url)
  self.page.goto(URL_ORDENS);return plano
 def ultima_linha(self,processo=f.P1):return next(r for r in [v for t,v in self.eventos if t=='linhas'][-1] if r['processo']==processo)
 def test_sem_botao_aprovacao_salva_e_continua_duas_ordens(self):
  self.site([f.item(autocomplete=True),f.item(20260084667785,autocomplete=True)])
  ret=self.executar();self.assertEqual(ret['motivo'],'FINALIZADO COM PENDENCIAS');self.assertEqual(self.contador('confirmar'),2);self.assertEqual(self.contador('aprovar_final'),0)
  self.assertTrue((ret['pasta']/(f.P1+'.pdf')).exists());self.assertTrue((ret['pasta']/(f.P1+' (1).pdf')).exists())
  self.assertEqual(self.ultima_linha()['observacao'],d.OBS_ENCAMINHADO+'/'+d.OBS_ENCAMINHADO)
  from openpyxl import load_workbook
  wb=load_workbook(ret['resultado_excel']);self.assertEqual(wb['Resultado']['B2'].value,self.ultima_linha()['observacao']);wb.close()
 def test_erro_campo_registrado_e_proximo_processo_encaminhado(self):
  self.site([f.item(sem_acao=True),f.item(20260084667785,processo=P2,aprovacao_pendente=True,autocomplete=True)])
  ret=self.executar([f.P1,P2]);self.assertEqual(ret['motivo'],'FINALIZADO COM ERROS');self.assertEqual(ret['pesquisados'],2);self.assertEqual(self.contador('confirmar'),1)
  self.assertEqual(self.ultima_linha()['estado'],'ERRO');self.assertNotIn('Recibo Salvo',self.ultima_linha()['observacao']);self.assertEqual(self.ultima_linha(P2)['observacao'],d.OBS_ENCAMINHADO)
  self.assertTrue((ret['pasta']/'ocorrencias'/'20260084667784'/'_diagnostico_juiz'/'diagnostico.json').exists())
 def test_rascunho_editavel_revalidado_segue_comandos_ativos(self):
  ordem=f.item(autocomplete=True,aprovacao_pendente=True);self.site([ordem]);self.semear(ordem)
  ret=self.executar();self.assertEqual(ret['motivo'],'FINALIZADO COM PENDENCIAS');self.assertEqual(self.contador('salvar'),1);self.assertEqual(self.contador('confirmar'),1)
  self.assertEqual(self.ultima_linha()['observacao'],d.OBS_ENCAMINHADO)
 def test_rascunho_protocolar_ativo_nao_salva_outra_vez(self):
  ordem=f.item(autocomplete=True,aprovacao_pendente=True);self.site([ordem]);self.semear(ordem);ordem['rascunho_servidor']=True
  ret=self.executar();self.assertEqual(ret['motivo'],'FINALIZADO COM PENDENCIAS');self.assertEqual(self.contador('salvar'),0);self.assertEqual(self.contador('confirmar'),1)
  self.assertEqual(self.ultima_linha()['observacao'],d.OBS_ENCAMINHADO)
 def test_rascunho_ja_protocolado_so_recibo(self):
  ordem=f.item(aprovacao_pendente=True);self.site([ordem]);self.semear(ordem);ordem['protocolo_servidor']=True
  ret=self.executar();self.assertEqual(ret['motivo'],'FINALIZADO COM PENDENCIAS');self.assertEqual(self.contador('salvar'),0);self.assertEqual(self.contador('confirmar'),0)
  self.assertTrue((ret['pasta']/(f.P1+'.pdf')).exists());self.assertEqual(self.ultima_linha()['observacao'],d.OBS_ENCAMINHADO)
 def test_nao_enviada_sem_diario_pode_ter_recibo_existente(self):
  self.site([f.item(situacao='Não enviada',protocolo_servidor=True,aprovacao_pendente=True)])
  ret=self.executar();self.assertEqual(ret['motivo'],'FINALIZADO COM PENDENCIAS');self.assertEqual(self.contador('confirmar'),0)
  self.assertTrue((ret['pasta']/(f.P1+'.pdf')).exists());self.assertEqual(self.ultima_linha()['observacao'],d.OBS_ENCAMINHADO)
 def test_tentativa_incerta_nao_e_repetida_e_lote_continua(self):
  primeira=f.item();self.site([primeira,f.item(20260084667785,processo=P2,aprovacao_pendente=True,autocomplete=True)]);self.semear(primeira,'PROTOCOLO_SOLICITADO')
  ret=self.executar([f.P1,P2]);self.assertEqual(ret['pesquisados'],2);self.assertEqual(self.contador('confirmar'),1)
  self.assertIn('nenhum reenvio',self.ultima_linha()['resultado']);self.assertEqual(self.ultima_linha(P2)['observacao'],d.OBS_ENCAMINHADO)
 def test_recibo_invalido_nao_ganha_observacao_sucesso_e_lote_segue(self):
  primeira=f.item(autocomplete=True);primeira['recibo']=f.recibo(f.P1,primeira['protocolo'],titulo='DOCUMENTO INCORRETO')
  self.site([primeira,f.item(20260084667785,processo=P2,aprovacao_pendente=True,autocomplete=True)])
  ret=self.executar([f.P1,P2]);self.assertEqual(ret['pesquisados'],2);self.assertEqual(self.contador('confirmar'),2)
  self.assertEqual(self.ultima_linha()['estado'],'ERRO');self.assertNotIn('Recibo Salvo',self.ultima_linha()['observacao']);self.assertEqual(self.ultima_linha(P2)['observacao'],d.OBS_ENCAMINHADO)
 def test_sem_recuperacao_da_sessao_para_globalmente(self):
  self.site([f.item(sem_acao=True),f.item(20260084667785,processo=P2)])
  with patch.object(d.consulta,'recuperar',side_effect=RuntimeError('Sessão indisponível')):ret=self.executar([f.P1,P2])
  self.assertIn('ERRO GLOBAL',ret['motivo']);self.assertEqual(self.contador('confirmar'),0);self.assertEqual(self.ultima_linha(P2)['estado'],'PENDENTE')
 def test_diario_inconsistente_e_impossibilidade_global(self):
  self.site([f.item()]);p=self.base/'diario';p.mkdir();(p/'ordens.json').write_text('{inválido')
  with self.assertRaises(d.DiarioInconsistente):self.executar()
  self.assertEqual(self.contador('confirmar'),0)

 def test_confirmar_desabilitado_registra_e_continua(self):
  self.site([f.item(confirmar_desabilitado=True),f.item(20260084667785,processo=P2,autocomplete=True,aprovacao_pendente=True)])
  ret=self.executar([f.P1,P2]);self.assertEqual(ret['pesquisados'],2);self.assertEqual(ret['motivo'],'FINALIZADO COM ERROS')
  self.assertEqual(self.contador('salvar'),2);self.assertEqual(self.contador('confirmar'),1)
  self.assertIn('Confirmar permanece desabilitado',self.ultima_linha()['resultado']);self.assertEqual(self.ultima_linha(P2)['observacao'],d.OBS_ENCAMINHADO)
 def test_parada_do_operador_continua_prioritaria(self):
  self.site([f.item(),f.item(20260084667785,processo=P2)])
  ret=self.executar([f.P1,P2],cancelar=lambda:bool(self.page.get_by_role('button',name='Salvar',exact=True).count()))
  self.assertIn('INTERROMPIDO',ret['motivo']);self.assertEqual(self.contador('confirmar'),0);self.assertEqual(self.ultima_linha(P2)['estado'],'PENDENTE')

 def test_recibo_existente_copiado_para_execucao_atual_sem_reenvio(self):
  self.site([f.item(autocomplete=True)]);primeiro=self.executar();self.assertEqual(self.contador('confirmar'),1)
  anterior=primeiro['pasta']/(f.P1+'.pdf');self.page.goto(URL_ORDENS);segundo=self.executar()
  atual=segundo['pasta']/(f.P1+'.pdf');self.assertNotEqual(anterior,atual);self.assertEqual(anterior.read_bytes(),atual.read_bytes())
  self.assertEqual(self.contador('confirmar'),1);self.assertEqual(self.contador('aprovar_final'),0);self.assertEqual(self.ultima_linha()['observacao'],d.OBS_ENCAMINHADO)

 def test_rascunho_alterado_para_transferencia_nao_e_protocolado(self):
  ordem=f.item(autocomplete=True,aprovacao_pendente=True);self.site([ordem]);self.semear(ordem);ordem.update(rascunho_servidor=True,rascunho_transferencia=True)
  ret=self.executar();self.assertEqual(ret['motivo'],'FINALIZADO COM ERROS');self.assertEqual(self.contador('confirmar'),0);self.assertEqual(self.contador('salvar'),0)
  self.assertIn('transferência',self.ultima_linha()['resultado'])

 def test_preparacao_sem_salvamento_revalida_campos_ativos(self):
  ordem=f.item(autocomplete=True,aprovacao_pendente=True);self.site([ordem]);self.semear(ordem,'PREPARACAO_VALIDADA')
  ret=self.executar();self.assertEqual(ret['motivo'],'FINALIZADO COM PENDENCIAS');self.assertEqual(self.contador('salvar'),1);self.assertEqual(self.contador('confirmar'),1)
  self.assertEqual(self.ultima_linha()['observacao'],d.OBS_ENCAMINHADO)

if __name__=='__main__':unittest.main(verbosity=2)
