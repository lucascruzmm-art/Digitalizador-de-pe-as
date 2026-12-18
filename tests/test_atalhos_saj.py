"""Fallback antes do envio, janela certa e não repetição após clique incerto."""
import sys,unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import Mock,patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import atalhos_saj as a
class Windows:
 def __init__(self):self.ativo=10;self.habilitado=True;self.botao=False;self.nome='Salvar'
 def modulos(self):
  w=NS(GetForegroundWindow=lambda:self.ativo,IsWindow=lambda h:h in (1,10,11,20),IsWindowVisible=lambda h:True,IsWindowEnabled=lambda h:self.habilitado if h==11 else True,
   GetAncestor=lambda h,n:10 if h in (10,11) else h,GetWindowText=lambda h:self.nome if h==11 else 'Observação' if h==10 else 'Sistema de Automação da Justiça',GetParent=lambda h:1 if h==10 else 10 if h==11 else 0,
   GetClassName=lambda h:'TButton' if h==11 else 'TForm',GetWindowRect=lambda h:(10,20,100,50),WindowFromPoint=lambda p:10,SendMessage=Mock())
  w.EnumChildWindows=lambda h,f,x:f(11,x) if self.botao else None
  return {'win32gui':w,'win32process':NS(GetWindowThreadProcessId=lambda h:(1,42 if h in (1,10,11) else 99))}
class Alternativas(unittest.TestCase):
 def setUp(self):
  self.w=Windows();self.m=NS(pg=NS(click=Mock(return_value=None),hotkey=Mock(),FailSafeException=type('FailSafeException',(Exception,),{})),verificar=Mock(),aguardar=Mock(),log=Mock())
  self.ctx=patch.dict(sys.modules,self.w.modulos());self.ctx.start();self.addCleanup(self.ctx.stop)
  self.box=NS(left=10,top=20,width=60,height=20)
 def test_salvar_ausente_usa_alt_s_uma_vez(self):
  self.assertEqual(a.acionar(self.m,'Salvar',10,lambda:None),'atalho');self.m.pg.hotkey.assert_called_once_with('alt','s');self.m.pg.click.assert_not_called()
 def test_limpar_ausente_usa_alt_l(self):
  a.acionar(self.m,'Limpar',10,lambda:None);self.m.pg.hotkey.assert_called_once_with('alt','l')
 def test_fechar_ausente_usa_alt_f(self):
  a.acionar(self.m,'Fechar',10,lambda:None);self.m.pg.hotkey.assert_called_once_with('alt','f')
 def test_botao_encoberto_no_mesmo_formulario_usa_atalho(self):
  a.acionar(self.m,'Salvar',10,lambda:self.box,validar_clique=lambda b:False);self.m.pg.click.assert_not_called();self.m.pg.hotkey.assert_called_once()
 def test_falha_de_localizacao_usa_atalho(self):
  def localizar():raise RuntimeError('Imagem não encontrada')
  a.acionar(self.m,'Salvar',10,localizar);self.m.pg.hotkey.assert_called_once()
 def test_clique_explicitamente_nao_enviado_usa_atalho(self):
  self.m.pg.click.side_effect=a.CliqueNaoEnviado('Nenhum evento enviado')
  a.acionar(self.m,'Salvar',10,lambda:self.box);self.m.pg.hotkey.assert_called_once_with('alt','s')
 def test_clique_retorna_false_usa_atalho(self):
  self.m.pg.click.return_value=False;a.acionar(self.m,'Fechar',10,lambda:self.box);self.m.pg.hotkey.assert_called_once_with('alt','f')
 def test_clique_normal_nao_envia_atalho(self):
  self.assertEqual(a.acionar(self.m,'Salvar',10,lambda:self.box),'clique');self.m.pg.click.assert_called_once();self.m.pg.hotkey.assert_not_called()
 def test_falha_depois_do_clique_nao_repete(self):
  self.m.aguardar.side_effect=RuntimeError('Confirmação não chegou')
  with self.assertRaises(RuntimeError):a.acionar(self.m,'Salvar',10,lambda:self.box)
  self.m.pg.hotkey.assert_not_called()
 def test_erro_de_envio_desconhecido_fica_incerto(self):
  self.m.pg.click.side_effect=OSError('Resultado da chamada desconhecido')
  with self.assertRaises(a.EnvioIncerto):a.acionar(self.m,'Salvar',10,lambda:self.box)
  self.m.pg.hotkey.assert_not_called()
 def test_botao_nativo_desabilitado_nao_e_contornado(self):
  self.w.botao=True;self.w.habilitado=False
  with self.assertRaises(a.BotaoDesabilitado):a.acionar(self.m,'Salvar',10,lambda:None)
  self.m.pg.hotkey.assert_not_called()
 def test_outro_programa_nao_recebe_atalho(self):
  self.w.ativo=20
  with self.assertRaises(RuntimeError):a.acionar(self.m,'Fechar',10,lambda:None)
  self.m.pg.hotkey.assert_not_called()
 def test_troca_de_janela_antes_do_atalho_impede_envio(self):
  def localizar():self.w.ativo=20;return None
  with self.assertRaises(RuntimeError):a.acionar(self.m,'Salvar',10,localizar)
  self.m.pg.hotkey.assert_not_called()
 def test_pausa_nao_vira_fallback(self):
  class ParadaSolicitada(Exception):pass
  def localizar():raise ParadaSolicitada()
  with self.assertRaises(ParadaSolicitada):a.acionar(self.m,'Salvar',10,localizar)
  self.m.pg.hotkey.assert_not_called()
 def test_failsafe_nao_vira_fallback(self):
  self.m.pg.click.side_effect=self.m.pg.FailSafeException()
  with self.assertRaises(self.m.pg.FailSafeException):a.acionar(self.m,'Fechar',10,lambda:self.box)
  self.m.pg.hotkey.assert_not_called()
 def test_moldura_principal_nao_e_fechada(self):
  self.w.ativo=1
  with self.assertRaises(RuntimeError):a.acionar(self.m,'Fechar',1,lambda:None)
  self.m.pg.hotkey.assert_not_called()
if __name__=='__main__':unittest.main()
