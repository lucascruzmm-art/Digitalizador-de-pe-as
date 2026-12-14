"""A janela prevista de liberação não deve ser interrompida pelo monitor."""
import sys,unittest,importlib.machinery,importlib.util,tempfile
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import Mock,patch
b=Path(__file__).resolve().parents[1];sys.path.insert(0,str(b))
l=importlib.machinery.SourceFileLoader('lib1377',str(b/'robosisbajud_integrado_5func_v1.PY'));s=importlib.util.spec_from_loader(l.name,l);m=importlib.util.module_from_spec(s);l.exec_module(m);c=m.continuidade
T='Liberar os Documentos nos Autos Digitais'
class Teste(unittest.TestCase):
 def test_tres_fases_previstas(self):
  for fase in ('clicar no botão de liberação','liberar com Alt + L','aguardar 8 segundos para o SAJ salvar automaticamente'):
   self.assertTrue(c.esperada(c.Janela(20,42,T,'Sigilo externo\nSelecione a movimentação\nAssinatura (Certificado Autoassinado)'),fase))
 def test_fora_da_liberacao_nao_e_ignorada(self):
  self.assertFalse(c.esperada(c.Janela(20,42,T),'juntar PDF'))
 def test_recuperacao_permite_fechamento_especifico(self):
  self.assertTrue(c.esperada(c.Janela(20,42,T),'preparar tela',True))
 def test_erro_conexao_sessao_continuam_monitorados(self):
  for texto in ('Erro de assinatura','Sessão expirada','Conexão perdida'):
   for recuperando in (False,True):self.assertFalse(c.esperada(c.Janela(20,42,T,texto),'liberar com Alt + L',recuperando))
 def test_monitor_permite_formulario_sem_dispensar(self):
  x=NS(fase='clicar no botão de liberação',log=Mock());leitor=NS(ler=Mock(return_value=c.Janela(20,42,T)),dispensar=Mock())
  with tempfile.TemporaryDirectory() as d:c.Supervisor(x,d,leitor).verificar()
  leitor.dispensar.assert_not_called()
 def motor(self,janela):
  x=object.__new__(m.MotorIntegrado);x.supervisor=NS(leitor=NS(ler=Mock(return_value=janela)));x.verificar=Mock();x.aguardar=Mock();x.log=Mock();return x
 def test_x_dirigido_apenas_ao_formulario(self):
  x=self.motor(c.Janela(20,42,T));w=NS(GetForegroundWindow=lambda:20,PostMessage=Mock(),IsWindow=lambda h:False)
  with patch.dict(sys.modules,win32gui=w,win32process=NS(GetWindowThreadProcessId=lambda h:(1,42))):self.assertTrue(x.fechar_liberacao_apos_erro())
  w.PostMessage.assert_called_once_with(20,0x10,0,0)
 def test_mudanca_de_foco_impede_fechar(self):
  x=self.motor(c.Janela(20,42,T));w=NS(GetForegroundWindow=lambda:99,PostMessage=Mock())
  with patch.dict(sys.modules,win32gui=w,win32process=NS(GetWindowThreadProcessId=lambda h:(1,42))):
   with self.assertRaises(RuntimeError):x.fechar_liberacao_apos_erro()
  w.PostMessage.assert_not_called()
 def test_nao_fecha_outro_formulario(self):
  self.assertFalse(self.motor(c.Janela(20,42,'Observação')).fechar_liberacao_apos_erro())
 def test_libera_e_so_retorna_apos_espera(self):
  x=self.motor(None);x.preparar_foco_arvore=Mock();x.selecionar_todas=Mock(return_value=(0,0,100,100));x.etapa=Mock();x.clicar=Mock();x.pg=NS(hotkey=Mock())
  self.assertIn('Peças liberadas',x.liberar_pecas());x.pg.hotkey.assert_called_once_with('alt','l');x.aguardar.assert_called_once_with(m.principal.ESPERA_APOS_ALT_L)
 def test_formulario_persistente_nao_e_sucesso(self):
  x=self.motor(c.Janela(20,42,T));x.preparar_foco_arvore=Mock();x.selecionar_todas=Mock(return_value=(0,0,100,100));x.etapa=Mock();x.clicar=Mock();x.pg=NS(hotkey=Mock())
  with self.assertRaisesRegex(RuntimeError,'não confirmada'):x.liberar_pecas()
if __name__=='__main__':unittest.main(verbosity=2)
