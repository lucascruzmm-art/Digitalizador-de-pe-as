"""Rascunho conhecido não bloqueia as demais ordens e não é reenviado."""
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

class RascunhoContinuar(unittest.TestCase):
 setUpClass=q.AprovacaoPendente.__dict__['setUpClass'];tearDownClass=q.AprovacaoPendente.__dict__['tearDownClass']
 setUp=q.AprovacaoPendente.setUp;tearDown=q.AprovacaoPendente.tearDown
 site=q.AprovacaoPendente.site;contador=q.AprovacaoPendente.contador
 def semear(self,ordem):
  plano=dict(processo=ordem['processo'],protocolo=ordem['protocolo'],juiz=NOMES_TESTE[0],bloqueado='1.30',contas=[],url=self.page.url);plano['assinatura']=d.assinatura(plano)
  pasta=self.base/'diario';pasta.mkdir(exist_ok=True);d.Diario(pasta/'ordens.json').gravar(plano,'RASCUNHO_SALVO',encaminhar_aprovacao=True)
  self.chave=ordem['processo']+'|'+ordem['protocolo'];self.anterior=json.loads((pasta/'ordens.json').read_text())[self.chave]
 def executar(self,processos):
  self.eventos=[];o._CACHE.clear()
  with patch('desdobrar_ordens.ocr_windows.ler_arvore_com_ocr_windows',return_value=[dict(text='Juiz Solicitante: '+NOMES_TESTE[0])]):
   return d.executar_com_pagina(self.page,[f.registro(p,i+2) for i,p in enumerate(processos)],self.base/'saidas',periodo=f.PERIODO,estado_base=self.base/'diario',encaminhar_aprovacao=True,evento=lambda t,v:self.eventos.append((t,copy.deepcopy(v))))
 def verificar_preservado(self):
  atual=json.loads((self.base/'diario'/'ordens.json').read_text())[self.chave];self.assertEqual(atual,self.anterior)
 def test_rascunho_nao_enviado_segue_para_proximo_processo(self):
  primeira=f.item(situacao='Não enviada');segunda=f.item(20260084667785,processo=P2,aprovacao_pendente=True,autocomplete=True)
  self.site([primeira,segunda]);self.semear(primeira);ret=self.executar([f.P1,P2])
  self.assertEqual(ret['motivo'],'FINALIZADO COM PENDENCIAS');self.assertEqual(ret['pesquisados'],2)
  self.assertEqual(self.contador('salvar'),1);self.assertEqual(self.contador('confirmar'),1);self.assertEqual(self.contador('aprovar_final'),0)
  self.assertFalse((ret['pasta']/(f.P1+'.pdf')).exists());self.assertTrue((ret['pasta']/(P2+'.pdf')).exists());self.verificar_preservado()
  linhas=[v for t,v in self.eventos if t=='linhas'][-1];self.assertEqual(linhas[0]['estado'],'AGUARDANDO');self.assertIn('Rascunho salvo preservado',linhas[0]['resultado'])
 def test_rascunho_segue_para_segunda_ordem_do_mesmo_processo(self):
  primeira=f.item();segunda=f.item(20260084667785,aprovacao_pendente=True,autocomplete=True)
  self.site([primeira,segunda]);self.semear(primeira);ret=self.executar([f.P1])
  self.assertEqual(ret['motivo'],'FINALIZADO COM PENDENCIAS');self.assertEqual(self.contador('confirmar'),1)
  self.assertFalse((ret['pasta']/(f.P1+'.pdf')).exists());self.assertTrue((ret['pasta']/(f.P1+' (1).pdf')).exists());self.verificar_preservado()
 def test_apenas_rascunho_finaliza_pendente_sem_salvar_ou_confirmar(self):
  primeira=f.item();self.site([primeira]);self.semear(primeira)
  with patch.object(d,'juiz_da_ordem') as juiz:ret=self.executar([f.P1])
  juiz.assert_not_called();self.assertEqual(ret['motivo'],'FINALIZADO COM PENDENCIAS');self.assertEqual(ret['resumo']['erros'],0)
  self.assertEqual(self.contador('salvar'),0);self.assertEqual(self.contador('confirmar'),0);self.verificar_preservado()

if __name__=='__main__':unittest.main(verbosity=2)
