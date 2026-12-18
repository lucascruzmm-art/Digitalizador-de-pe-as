"""F12 sem selecionar caixa; não envia F12 em consulta falha ou outro programa."""
import sys,unittest,os,importlib.machinery,importlib.util
from pathlib import Path
from unittest.mock import Mock,patch
from types import SimpleNamespace as NS
from collections import namedtuple
b=Path(__file__).resolve().parents[1];sys.path.insert(0,str(b))
loader=importlib.machinery.SourceFileLoader('integrado_1420',str(b/'robosisbajud_integrado_5func_v1.PY'));spec=importlib.util.spec_from_loader(loader.name,loader);m=importlib.util.module_from_spec(spec);loader.exec_module(m)
Box=namedtuple('Box','left top width height')
class F12Enviado(Exception):pass
class Abertura(unittest.TestCase):
 def motor(self):
  x=object.__new__(m.MotorIntegrado);x.garantir_fluxo=x.etapa=Mock();x.observador=NS(consultar_processo=Mock(),verificar_foco_consulta=Mock(),selecionar_processo=Mock());x.tecla=Mock(side_effect=F12Enviado);return x
 def test_f12_sem_selecao_e_flag_restaurada(self):
  x=self.motor()
  def consultar(r):self.assertTrue(x.observador._consulta_abertura_autos)
  x.observador.consultar_processo.side_effect=consultar
  with self.assertRaises(F12Enviado):x.consultar_fluxo_e_abrir_autos({'processo':'1500018-07.2019.8.26.0090'})
  x.tecla.assert_called_once_with('f12',pausa=0);x.observador.selecionar_processo.assert_not_called();self.assertFalse(x.observador._consulta_abertura_autos)
 def test_consulta_falha_nao_envia_f12(self):
  x=self.motor();x.observador.consultar_processo.side_effect=RuntimeError('Sem resultado único')
  with self.assertRaises(RuntimeError):x.consultar_fluxo_e_abrir_autos({})
  x.tecla.assert_not_called();self.assertFalse(x.observador._consulta_abertura_autos)
 def observador(self):
  x=object.__new__(m.ObservadorIntegrado);x._consulta_abertura_autos=True;x.integrador=NS();x.verificar=x.verificar_foco_consulta=x.etapa=x.log=Mock();x.linha_resultado_visivel=Mock(side_effect=AssertionError('Caixa não pode ser pré-condição'));return x
 def test_rodape_unico_basta_sem_checkbox(self):
  x=self.observador();x.localizar=Mock(return_value=Box(10,20,120,18));x.aguardar=Mock()
  self.assertTrue(x.aguardar_consulta());x.aguardar_grade_limpa();x.linha_resultado_visivel.assert_not_called()
 def test_observacao_preserva_conferencia_da_caixa(self):
  x=self.observador();x._consulta_abertura_autos=False
  with patch.object(m.observacao.Motor,'aguardar_consulta',return_value=True) as original:
   self.assertTrue(x.aguardar_consulta());original.assert_called_once_with()
 def test_rodape_ausente_nao_conclui(self):
  x=self.observador();x.localizar=Mock(return_value=None);clock=[0.];x.aguardar=lambda t:clock.__setitem__(0,clock[0]+t)
  with patch.object(m.time,'monotonic',side_effect=lambda:clock[0]):self.assertFalse(x.aguardar_consulta())
 def test_foco_retorna_so_do_proprio_robo(self):
  x=self.observador();x.janela_consulta=NS(handle=10);x.pid_saj=42
  w=NS(GetForegroundWindow=lambda:20,IsWindow=lambda h:True,GetAncestor=lambda h,n:10,IsWindowEnabled=lambda h:True,IsWindowVisible=lambda h:True,SetForegroundWindow=Mock())
  p=NS(GetWindowThreadProcessId=lambda h:(1,os.getpid() if h==20 else 42))
  with patch.dict(sys.modules,{'win32gui':w,'win32process':p}):self.assertTrue(x.retornar_foco_do_robo())
  w.SetForegroundWindow.assert_called_once_with(10);w.SetForegroundWindow.reset_mock()
  p.GetWindowThreadProcessId=lambda h:(1,99 if h==20 else 42)
  with patch.dict(sys.modules,{'win32gui':w,'win32process':p}):self.assertFalse(x.retornar_foco_do_robo())
  w.SetForegroundWindow.assert_not_called()
if __name__=='__main__':unittest.main()
