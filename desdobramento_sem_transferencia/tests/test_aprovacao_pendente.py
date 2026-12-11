"""Encaminhar para aprovação humana separada; nunca acionar Aprovar Protocolo."""
import json,sys,unittest
from pathlib import Path
from unittest.mock import patch,Mock
sys.path.insert(0,str(Path(__file__).resolve().parents[1]));sys.path.insert(0,str(Path(__file__).resolve().parents[2]));sys.path.insert(0,str(Path(__file__).resolve().parent))
import desbloqueio as d
import ocr_juiz as o
from nomes_teste import NOMES_TESTE
import test_desbloqueio as f
from navegador import URL_ORDENS

class AprovacaoPendente(unittest.TestCase):
 setUpClass=f.Desbloqueio.__dict__['setUpClass'];tearDownClass=f.Desbloqueio.__dict__['tearDownClass']
 setUp=f.Desbloqueio.setUp;tearDown=f.Desbloqueio.tearDown
 contador=f.Desbloqueio.contador
 def site(self,ordens):
  js=f.JS.replace('MARIA HELENA EXEMPLO',NOMES_TESTE[0])
  js=js.replace("\n}\nfunction detalhar()", "\n if(fase==='enviado'&&o.aprovacao_pendente)document.querySelector('#app').insertAdjacentHTML('afterbegin',`<button onclick=\"metrica('aprovar_final')\">Aprovar Protocolo</button><div>Ordem judicial ainda não disponibilizada para as instituições financeiras</div>`);\n}\nfunction detalhar()",1)
  alteracao=patch.object(f,'JS',js);alteracao.start();self.addCleanup(alteracao.stop)
  f.Desbloqueio.site(self,ordens)
 def executar(self,**kw):
  self.eventos=[];o._CACHE.clear()
  with patch('desdobrar_ordens.ocr_windows.ler_arvore_com_ocr_windows',return_value=[dict(text='Juiz Solicitante: '+NOMES_TESTE[0])]):
   return d.executar_com_pagina(self.page,[f.registro(f.P1)],self.base/'saidas',periodo=f.PERIODO,estado_base=self.base/'diario',encaminhar_aprovacao=True,evento=lambda t,v:self.eventos.append((t,v)),**kw)
 def test_duas_ordens_sem_modal_e_sem_aprovacao_final(self):
  self.site([f.item(aprovacao_pendente=True,autocomplete=True,material=True),f.item(20260084667785,aprovacao_pendente=True),f.item(20260084667786,bloqueado='150,00')]);revisar=Mock(side_effect=AssertionError('Não abrir revisão intermediária'))
  ret=self.executar(revisar=revisar);revisar.assert_not_called()
  self.assertEqual(ret['motivo'],'FINALIZADO COM PENDENCIAS');self.assertEqual(self.contador('confirmar'),2);self.assertEqual(self.contador('aprovar_final'),0)
  self.assertTrue((ret['pasta']/(f.P1+'.pdf')).exists());self.assertTrue((ret['pasta']/(f.P1+' (1).pdf')).exists())
  diario=json.loads((self.base/'diario'/'ordens.json').read_text());self.assertTrue(all(v['estado']=='RECIBO_SALVO_PENDENTE_APROVACAO' for v in diario.values()))
  self.assertTrue(all(v['aprovacao_final_pendente'] for v in diario.values()));self.assertEqual(len(diario),2)
  self.assertFalse(any(t=='revisao_desbloqueio' for t,_ in self.eventos))
  self.assertTrue(any('aguardando aprovação final humana' in str(v).lower() for t,v in self.eventos if t=='linhas'))
 def test_sem_botao_salva_recibo_e_continua_proxima(self):
  self.site([f.item(),f.item(20260084667785,aprovacao_pendente=True)]);ret=self.executar()
  self.assertEqual(ret['motivo'],'FINALIZADO COM PENDENCIAS');self.assertEqual(self.contador('confirmar'),2);self.assertEqual(self.contador('aprovar_final'),0)
  self.assertTrue((ret['pasta']/(f.P1+'.pdf')).exists());self.assertTrue((ret['pasta']/(f.P1+' (1).pdf')).exists())
  diario=json.loads((self.base/'diario'/'ordens.json').read_text());self.assertEqual(next(iter(diario.values()))['estado'],'RECIBO_SALVO_APROVACAO_NAO_IDENTIFICADA')
 def test_recibo_rejeitado_retoma_sem_novo_protocolo(self):
  ordem=f.item(aprovacao_pendente=True);ordem['recibo']=f.recibo(f.P1,ordem['protocolo'],titulo='OUTRO DOCUMENTO');self.site([ordem]);ret=self.executar()
  self.assertIn('ERRO',ret['motivo']);self.assertEqual(self.contador('confirmar'),1)
  ordem['recibo']=f.recibo(f.P1,ordem['protocolo']);self.page.goto(URL_ORDENS);ret=self.executar()
  self.assertEqual(ret['motivo'],'FINALIZADO COM PENDENCIAS');self.assertEqual(self.contador('confirmar'),1);self.assertEqual(self.contador('aprovar_final'),0)
  self.assertTrue((ret['pasta']/(f.P1+'.pdf')).exists())
 def test_padrao_continua_exigindo_revisao_se_nao_for_encaminhamento(self):
  with self.assertRaisesRegex(ValueError,'revisão humana'):d.executar_com_pagina(self.page,[f.registro(f.P1)],self.base,periodo=f.PERIODO)
 def test_estado_incerto_nao_e_reenviado(self):
  ordem=f.item(aprovacao_pendente=True);self.site([ordem]);plano=dict(processo=f.P1,protocolo=ordem['protocolo'],juiz=NOMES_TESTE[0],bloqueado='1.30',contas=[],url=self.page.url);plano['assinatura']=d.assinatura(plano)
  (self.base/'diario').mkdir();d.Diario(self.base/'diario'/'ordens.json').gravar(plano,'PREPARACAO_VALIDADA',encaminhar_aprovacao=True)
  ret=self.executar();self.assertEqual(ret['motivo'],'FINALIZADO COM ERROS');self.assertEqual(self.contador('confirmar'),0);self.assertEqual(self.contador('salvar'),0)
 def test_revisao_legacy_ainda_pode_parar_antes_de_preparar(self):
  self.site([f.item()]);o._CACHE.clear();revisar=Mock(return_value='parar')
  with patch('desdobrar_ordens.ocr_windows.ler_arvore_com_ocr_windows',return_value=[dict(text='Juiz Solicitante: '+NOMES_TESTE[0])]):
   ret=d.executar_com_pagina(self.page,[f.registro(f.P1)],self.base/'saidas',periodo=f.PERIODO,estado_base=self.base/'diario',revisar=revisar)
  revisar.assert_called_once();self.assertIn('INTERROMPIDO',ret['motivo']);self.assertEqual(self.contador('confirmar'),0)

if __name__=='__main__':unittest.main(verbosity=2)
