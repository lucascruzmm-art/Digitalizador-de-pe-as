import sys,unittest,importlib.machinery,importlib.util
from pathlib import Path
from types import SimpleNamespace as NS
from collections import namedtuple
from unittest.mock import Mock,patch
b=Path(__file__).resolve().parents[1];sys.path.insert(0,str(b));loader=importlib.machinery.SourceFileLoader('integrado_1425',str(b/'robosisbajud_integrado_5func_v1.PY'));spec=importlib.util.spec_from_loader(loader.name,loader);m=importlib.util.module_from_spec(spec);loader.exec_module(m)
import peticoes_sigilosas.cadastro_adaptativo as c
class Cadastro(unittest.TestCase):
 def setUp(self):
  self.clock=0.;self.aberto=True;self.desabilitado=set();self.marcado=False
  self.rect={1:(0,0,1200,800),2:(200,-30,1050,1000),3:(650,420,800,440),4:(650,90,850,105),5:(650,110,850,132),6:(230,930,290,950),7:(340,930,400,950),8:(240,100,550,600)}
  nomes={1:'Sistema de Automação da Justiça',2:'Cadastro de Petições Intermediárias e Incidentes Processuais',3:'Sigilo externo',4:'Nº do protocolo',5:'12345',6:'&Salvar',7:'&Fechar',8:''}
  classes={1:'TForm',2:'TForm',3:'BUTTON',4:'STATIC',5:'EDIT',6:'BUTTON',7:'BUTTON',8:'SysTreeView32'}
  def filhos(h,fn,e):
   for i in self.rect:
    if h==1 and i!=1 or h==2 and i not in (1,2):fn(i,e)
  def ponto(pt):
   if pt[1]>740:return 0
   for i in (3,4,5,6,7,8,2,1):
    l,t,r,f=self.rect[i]
    if l<=pt[0]<r and t<=pt[1]<f:return i
   return 0
  w=NS(GetForegroundWindow=lambda:1,IsWindow=lambda h:h in self.rect,IsWindowVisible=lambda h:self.aberto if h!=1 else True,IsWindowEnabled=lambda h:h not in self.desabilitado,GetWindowText=lambda h:nomes[h],GetClassName=lambda h:classes[h],GetWindowRect=lambda h:self.rect[h],GetParent=lambda h:1 if h==2 else 2 if h not in (1,2) else 0,GetAncestor=lambda h,n:1,IsChild=lambda h,i:h==1 and i!=1 or h==2 and i not in (1,2),EnumWindows=lambda fn,e:fn(1,e),EnumChildWindows=filhos,WindowFromPoint=ponto,GetWindowLong=lambda h,n:3 if h==3 else 0)
  mods={'pyscreeze':NS(Box=namedtuple('Box','left top width height')),'win32gui':w,'win32process':NS(GetWindowThreadProcessId=lambda h:(1,42)),'win32api':NS(MonitorFromWindow=lambda *a:1,GetMonitorInfo=lambda h:{'Work':(0,0,1200,740)})}
  self.patches=[patch.dict(sys.modules,mods),patch.object(c,'mensagem',side_effect=lambda *a:int(self.marcado)),patch.object(c,'texto_controle',return_value='12345'),patch.object(c.time,'monotonic',side_effect=lambda:self.clock)]
  for p in self.patches:p.start();self.addCleanup(p.stop)
  x=self.x=object.__new__(m.PeticoesIntegradas);x.pid=42;x.contexto=x.verificar=x.log=Mock();x.integrador=NS(atualizar_processo_apos_peticoes=Mock());x.registro={};x.aguardar=lambda t:setattr(self,'clock',self.clock+t)
  x.pg=NS(click=Mock(),hotkey=Mock(),screenshot=Mock(return_value='captura'));x.processo_confirmado=True;x.linha=Mock(return_value='PET1');x._alvo_salvar_peticao=('nativo:12345','PET1')
 def test_formulario_com_titulo_e_rodape_fora_da_tela(self):
  self.assertEqual(self.x.localizar_cadastro_nativo(),2);self.assertTrue(self.x.cadastro_cortado(2))
 def test_titulo_cortado_pode_ser_reconhecido_sem_imagem(self):
  with patch.object(m.peticoes.Motor,'localizar',return_value=None):
   caixa=self.x.localizar('titulo',tempo=0)
  self.assertEqual((caixa.left,caixa.top),(200,-30))
 def test_seta_unica_na_area_visivel_sem_ancora_calibrada(self):
  from collections import namedtuple
  box=namedtuple('Box','left top width height')(600,100,18,18)
  self.x.ref=Mock(return_value='imagem');self.x.pg.locateAllOnScreen=Mock(return_value=[box])
  with patch.object(m.peticoes.Motor,'localizar',return_value=None):self.assertEqual(self.x.localizar('carregar_processo_atual',tempo=0),box)
  self.assertEqual(self.x.pg.locateAllOnScreen.call_args.kwargs['region'],(200,0,850,220))
 def test_seta_ambigua_nao_e_escolhida(self):
  from collections import namedtuple
  box=namedtuple('Box','left top width height')
  self.x.ref=Mock(return_value='imagem');self.x.pg.locateAllOnScreen=Mock(return_value=[box(600,100,18,18),box(640,100,18,18)])
  with patch.object(m.peticoes.Motor,'localizar',return_value=None):
   with self.assertRaisesRegex(RuntimeError,'Mais de uma seta'):self.x.localizar('carregar_processo_atual',tempo=0)
 def test_estado_nativo_independente_de_calibragem(self):
  self.marcado=True;self.assertIs(self.x.estado_sigilo()[0],True)
  self.marcado=False;self.assertIs(self.x.estado_sigilo()[0],False);self.assertEqual(self.x.protocolo(),'nativo:12345')
 def test_rodape_ativo_fora_da_tela_usa_alt_s(self):
  self.x.clicar('salvar');self.x.pg.hotkey.assert_called_once_with('alt','s');self.x.pg.click.assert_not_called();self.assertTrue(self.x._salvou_por_alt_s)
 def test_salvar_realmente_desabilitado_nao_e_contornado(self):
  self.desabilitado.add(6)
  with self.assertRaises(RuntimeError):self.x.clicar('salvar')
  self.x.pg.hotkey.assert_not_called()
 def test_alt_f_tem_que_fechar_antes_de_f5(self):
  self.x.pg.hotkey.side_effect=lambda *a:setattr(self,'aberto',False)
  self.x.clicar('fechar');self.x.tecla('f5');self.x.pg.hotkey.assert_called_once_with('alt','f');self.x.integrador.atualizar_processo_apos_peticoes.assert_called_once()
 def test_titulo_invisivel_nao_basta_cadastro_continua_aberto(self):
  with self.assertRaisesRegex(RuntimeError,'cadastro continua aberto'):
   self.x.clicar('fechar');self.x.tecla('f5')
  self.x.integrador.atualizar_processo_apos_peticoes.assert_not_called();self.x.pg.hotkey.assert_called_once()
 def test_estado_desabilitado_nao_e_nomeado_sem_sigilo(self):
  self.desabilitado.add(3);self.assertEqual(self.x.esperar_dados(),(None,None,None));self.assertIn('realmente desabilitado',self.x._motivo_leitura);self.assertGreaterEqual(self.clock,3)
if __name__=='__main__':unittest.main()
