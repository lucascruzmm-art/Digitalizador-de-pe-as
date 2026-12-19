import sys,unittest,importlib.machinery,importlib.util
from pathlib import Path
from unittest.mock import Mock,patch
from types import SimpleNamespace as NS
from collections import namedtuple
b=Path(__file__).resolve().parents[1];sys.path.insert(0,str(b));sys.path.insert(0,str(b/'tests'))
import test_saj_continuidade as legado
m=legado.m;Box=namedtuple('Box','left top width height')
class Troca(unittest.TestCase):
 def motor(self,fecha=True):
  x=object.__new__(m.MotorIntegrado);clock=[0.];aberta=[True]
  x.verificar=x.log=x.etapa=Mock();x.aguardar=lambda t:clock.__setitem__(0,clock[0]+t)
  x.autos_hwnd=3;x.autos_iniciados=True;x.tela_atual='autos';x._acao_gravacao_incerta=None;x.limpar_para_proximo=Mock();x.saj_disponivel=Mock(return_value=True)
  def fechar(*a):
   if fecha:aberta[0]=False
  x.pg=NS(hotkey=Mock(side_effect=fechar),click=Mock(side_effect=fechar));x.monitorar_pendencias=False
  w=NS(GetForegroundWindow=lambda:1,GetAncestor=lambda h,n:1,IsWindow=lambda h:aberta[0] if h==3 else True,IsWindowVisible=lambda h:aberta[0] if h==3 else True,IsWindowEnabled=lambda h:True,GetWindowText=lambda h:'Visualização de Autos' if h==3 else 'Sistema de Automação da Justiça',GetWindowRect=lambda h:(0,90,1000,720),EnumChildWindows=lambda *a:None,GetParent=lambda h:2 if h==3 else 0,GetClassName=lambda h:'MDIClient' if h==2 else 'TForm',SendMessage=lambda *a:3,WindowFromPoint=lambda pt:3)
  return x,clock,{'win32gui':w,'win32process':NS(GetWindowThreadProcessId=lambda h:(1,42)),'pyscreeze':NS(Box=Box)}
 def test_fecha_autos_alt_f_sem_limpar(self):
  x,c,mods=self.motor()
  with patch.dict(sys.modules,mods),patch.object(m,'comando_rodape_nativo',return_value=None):x.fechar_autos_para_observacao()
  x.pg.hotkey.assert_called_once_with('alt','f');x.limpar_para_proximo.assert_not_called();self.assertFalse(x.autos_iniciados);self.assertIsNone(x.autos_hwnd);self.assertLess(c[0],1)
 def test_botao_fechar_presente_nao_precisa_atalho(self):
  x,c,mods=self.motor()
  with patch.dict(sys.modules,mods),patch.object(m,'comando_rodape_nativo',return_value=(8,Box(50,700,40,18),True)):x.fechar_autos_para_observacao()
  x.pg.click.assert_called_once();x.pg.hotkey.assert_not_called()
 def test_pagina_desenhada_na_moldura_fecha_so_os_autos(self):
  x,c,mods=self.motor();x.autos_hwnd=1;visivel=[True];w=mods['win32gui']
  w.GetWindowText=lambda h:'Sistema de Automação da Justiça' if h==1 else 'Visualização de Autos'
  w.EnumChildWindows=lambda h,f,e:f(4,e);w.GetWindowRect=lambda h:(10,95,180,113)
  w.IsWindow=lambda h:True;w.IsWindowVisible=lambda h:visivel[0] if h==4 else True
  w.WindowFromPoint=lambda pt:4;x.pg.click=Mock();x.pg.hotkey=Mock(side_effect=lambda *a:visivel.__setitem__(0,False))
  with patch.dict(sys.modules,mods),patch.object(m,'comando_rodape_nativo',return_value=None):x.fechar_autos_para_observacao()
  x.pg.hotkey.assert_called_once_with('alt','f');self.assertTrue(w.IsWindow(1));self.assertFalse(visivel[0])
 def test_gravacao_incerta_nao_fecha(self):
  x,c,mods=self.motor();x._acao_gravacao_incerta='liberacao'
  with patch.dict(sys.modules,mods):
   with self.assertRaisesRegex(RuntimeError,'gravação pendente'):x.fechar_autos_para_observacao()
  x.pg.hotkey.assert_not_called();x.pg.click.assert_not_called()
 def test_sem_fechamento_nao_descarta_referencia(self):
  x,c,mods=self.motor(False)
  with patch.dict(sys.modules,mods),patch.object(m.time,'monotonic',side_effect=lambda:c[0]),patch.object(m,'comando_rodape_nativo',return_value=None):
   with self.assertRaisesRegex(RuntimeError,'não fecharam'):x.fechar_autos_para_observacao()
  self.assertTrue(x.autos_iniciados);self.assertEqual(x.autos_hwnd,3);x.pg.hotkey.assert_called_once()
 def test_observacao_so_consulta_depois_de_fechar_autos(self):
  x,c,mods=self.motor();passos=[]
  x.fechar_autos_para_observacao=Mock(side_effect=lambda:passos.append('fechar'))
  x.garantir_fluxo=Mock(side_effect=lambda:passos.append('fluxo'));x.observador=NS(processar=Mock(side_effect=lambda r:passos.append('observacao')))
  x.mudar_observacao({'processo':'1500018-07.2019.8.26.0090','observacao':'PARCIAL'})
  self.assertEqual(passos,['fechar','fluxo','observacao']);x.limpar_para_proximo.assert_not_called()
 def test_pipeline_combinado_sem_limpar_e_isolado_com_limpar(self):
  for acoes in [('juntada','peticoes','sigilo','liberacao','observacao'),('sigilo',)]:
   t=legado.Acoes();t.setUp()
   try:
    x=t.preparar_pipeline()
    with patch.object(m.principal,'gravar_historico'):x.processo_integrado({'processo':'1500018-07.2019.8.26.0090','erro':''},acoes)
    if 'observacao' in acoes:
     x.limpar_para_proximo.assert_not_called();x.preparar_documentos_na_digitalizacao.assert_called_once();x.preparar_autos_do_processo.assert_not_called();x.mudar_observacao.assert_called_once()
    else:x.limpar_para_proximo.assert_called_once()
   finally:t.doCleanups()
if __name__=='__main__':unittest.main()
