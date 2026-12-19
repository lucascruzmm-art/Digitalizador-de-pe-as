import sys,unittest,importlib.machinery,importlib.util
from pathlib import Path
from unittest.mock import Mock,patch
from types import SimpleNamespace as NS
from collections import namedtuple
from contextlib import nullcontext
b=Path(__file__).resolve().parents[1];sys.path.insert(0,str(b));loader=importlib.machinery.SourceFileLoader('integrado_1422',str(b/'robosisbajud_integrado_5func_v1.PY'));spec=importlib.util.spec_from_loader(loader.name,loader);m=importlib.util.module_from_spec(spec);loader.exec_module(m)
Box=namedtuple('Box','left top width height')
class Proximo(unittest.TestCase):
 def motor(self):
  guard=patch.object(m.navegacao,'conferir_limpeza');guard.start();self.addCleanup(guard.stop)
  x=object.__new__(m.MotorIntegrado);x.verificar=x.log=x.etapa=Mock();x.tela_atual='autos';x.autos_hwnd=3;x.supervisor=NS(prazo=lambda *a:nullcontext());x.pg=NS(click=Mock());x.saj_disponivel=Mock(return_value=True);x.localizar_rotulo_processo=Mock(return_value=Box(4,144,40,12));return x
 def test_ancora_larga_fica_na_primeira_caixa(self):
  x=self.motor()
  with patch.dict(sys.modules,win32gui=NS(GetWindowRect=lambda h:(0,90,1366,720))):x.memorizar_autos(3,Box(4,144,250,12))
  self.assertEqual(x.autos_rotulo_relativo[2],40)
 def test_campo_correto_exclui_foro(self):
  x=self.motor();rect={5:(4,160,100,180),6:(103,160,160,180)}
  w=NS(GetForegroundWindow=lambda:1,IsWindow=lambda h:True,GetAncestor=lambda h,n:1,IsWindowEnabled=lambda h:True,IsWindowVisible=lambda h:True,GetClassName=lambda h:'TMaskEdit',EnumChildWindows=lambda h,f,e:[f(i,e) for i in (5,6)],GetWindowRect=lambda h:rect[h],WindowFromPoint=lambda pt:5 if pt[0]<100 else 6,IsChild=lambda h,s:False)
  with patch.dict(sys.modules,win32gui=w,win32process=NS(GetWindowThreadProcessId=lambda h:(1,42)),pyscreeze=NS(Box=Box)):
   self.assertEqual(x.localizar_campo_processo_autos(Box(4,144,40,12)),Box(4,160,96,20))
 def test_clique_preenchimento_usa_caixa_conferida(self):
  x=self.motor();x.localizar_campo_processo_autos=Mock(return_value=Box(4,160,96,20));x.aguardar=Mock();x.clicar_campo_processo();x.pg.click.assert_called_once_with(24,170)
 def test_clique_sem_limpeza_tenta_alt_l_uma_vez(self):
  x=self.motor();clock=[0.];alt=[False];x.aguardar=lambda t:clock.__setitem__(0,clock[0]+t);x.verificar_campo_limpo_visual=Mock(side_effect=lambda r:alt[0]);x.localizar_limpar_autos_visual=Mock(side_effect=AssertionError('OCR do rodapé não deve atrasar'))
  def limpar(motor):alt[0]=True
  with patch.object(m.time,'monotonic',side_effect=lambda:clock[0]),patch.object(m,'comando_rodape_nativo',return_value=(5,Box(50,700,40,20),True)),patch.object(m.navegacao,'limpar_autos',side_effect=limpar) as atalho:
   x.limpar_para_proximo();atalho.assert_called_once_with(x)
  self.assertLess(clock[0],3);x.pg.click.assert_called_once();x.localizar_limpar_autos_visual.assert_not_called()
 def test_campo_nao_limpo_nao_libera_proximo(self):
  x=self.motor();clock=[0.];x.aguardar=lambda t:clock.__setitem__(0,clock[0]+t);x.verificar_campo_limpo_visual=Mock(return_value=False)
  with patch.object(m.time,'monotonic',side_effect=lambda:clock[0]),patch.object(m,'comando_rodape_nativo',return_value=(5,Box(50,700,40,20),True)),patch.object(m.navegacao,'limpar_autos') as atalho:
   with self.assertRaisesRegex(RuntimeError,'próximo número ainda não preenchido'):x.limpar_para_proximo()
   atalho.assert_called_once()
if __name__=='__main__':unittest.main()
