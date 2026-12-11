"""Confirmar conforme habilitação nativa, sem consultar ou preencher senha."""
import json,sys,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]));sys.path.insert(0,str(Path(__file__).resolve().parents[2]));sys.path.insert(0,str(Path(__file__).resolve().parent))
import test_aprovacao_pendente as q
import test_desbloqueio as f
from navegador import URL_ORDENS

class ConfirmarSemSenha(unittest.TestCase):
 setUpClass=q.AprovacaoPendente.__dict__['setUpClass'];tearDownClass=q.AprovacaoPendente.__dict__['tearDownClass']
 setUp=q.AprovacaoPendente.setUp;tearDown=q.AprovacaoPendente.tearDown
 contador=q.AprovacaoPendente.contador;executar=q.AprovacaoPendente.executar
 def site(self,extra='',**opcoes):
  js=f.JS+"\nconst abrirProtocoloOriginal=protocolarFinanceiro;protocolarFinanceiro=()=>{abrirProtocoloOriginal();"+extra+"};"
  p=patch.object(f,'JS',js);p.start();self.addCleanup(p.stop)
  q.AprovacaoPendente.site(self,[f.item(aprovacao_pendente=True,**opcoes)])
 def concluir(self):
  ret=self.executar();self.assertEqual(ret['motivo'],'FINALIZADO COM PENDENCIAS');self.assertEqual(self.contador('confirmar'),1);self.assertEqual(self.contador('aprovar_final'),0)
  self.assertTrue((ret['pasta']/(f.P1+'.pdf')).exists());self.assertTrue(any('sem acessar a senha' in str(v) for t,v in self.eventos if t=='log'))
  return ret
 def test_senha_vazia_com_confirmar_habilitado(self):
  self.site(sem_senha=True);self.concluir()
 def test_nao_le_valor_da_senha(self):
  self.site("Object.defineProperty(document.querySelector('[role=dialog] input[type=password]'),'value',{get(){throw Error('O campo de senha não deve ser lido')}});")
  self.concluir()
 def test_modal_sem_campo_de_senha(self):
  self.site("document.querySelector('[role=dialog] input[type=password]').remove();");self.concluir()
 def test_aguarda_habilitacao_pelo_site(self):
  self.site("const b=document.querySelector('[role=dialog] button');b.disabled=true;setTimeout(()=>b.disabled=false,200);");self.concluir()
 def test_desabilitado_nao_confirma_e_nao_reenvia_rascunho(self):
  self.site(confirmar_desabilitado=True);ret=self.executar()
  self.assertIn('Confirmar permanece desabilitado',ret['motivo']);self.assertEqual(self.contador('confirmar'),0);self.assertEqual(self.contador('salvar'),1)
  diario=json.loads((self.base/'diario'/'ordens.json').read_text());self.assertEqual(next(iter(diario.values()))['estado'],'RASCUNHO_SALVO')
  self.page.goto(URL_ORDENS);ret=self.executar();self.assertEqual(ret['motivo'],'FINALIZADO COM PENDENCIAS');self.assertEqual(self.contador('confirmar'),0);self.assertEqual(self.contador('salvar'),1)

if __name__=='__main__':unittest.main(verbosity=2)
