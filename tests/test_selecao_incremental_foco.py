"""Regressão: foco MDI/Fluxo e um Espaço antes de considerar o segundo."""
import importlib.machinery,importlib.util,sys,unittest
from pathlib import Path
from types import SimpleNamespace as NS
from collections import namedtuple
from unittest.mock import Mock,patch
BASE=Path(__file__).resolve().parents[1]
loader=importlib.machinery.SourceFileLoader('selecao1371',str(BASE/'robosisbajud_integrado_5func_v1.PY'))
spec=importlib.util.spec_from_loader(loader.name,loader);m=importlib.util.module_from_spec(spec);loader.exec_module(m)
c=m.consulta_fluxo;Box=namedtuple('Box','left top width height')
CAIXA=Box(340,250,14,14)

class Selecao(unittest.TestCase):
 def motor(self,fundo='branco'):
  x=object.__new__(m.ObservadorIntegrado)
  x.verificar_foco_consulta=x.conferir_caixa_da_linha=x.log=x.aguardar=Mock()
  x.caixa_resultado_visivel=Mock(return_value=(CAIXA,False,fundo))
  x.localizar=Mock(return_value=Box(600,680,100,14))
  x.aguardar_caixa_marcada=Mock(return_value=True);x.pg=NS(press=Mock(),click=Mock())
  return x
 def test_primeiro_espaco_suficiente_em_branco_ou_azul(self):
  for fundo in ('branco','azul'):
   x=self.motor(fundo);x.selecionar_processo({})
   x.pg.press.assert_called_once_with('space');x.pg.click.assert_not_called()
 def test_segundo_so_depois_de_reconferir_desmarcada(self):
  for fundo in ('branco','azul'):
   x=self.motor(fundo);x.aguardar_caixa_marcada.side_effect=[False,True]
   x.selecionar_processo({})
   self.assertEqual(x.pg.press.call_count,2);self.assertEqual(x.caixa_resultado_visivel.call_count,2)
   x.pg.click.assert_not_called()
 def test_ja_marcada_nao_envia_espaco(self):
  x=self.motor();x.caixa_resultado_visivel.return_value=(CAIXA,True,'branco');x.selecionar_processo({})
  x.pg.press.assert_not_called();x.pg.click.assert_not_called()
 def test_marcou_entre_fim_da_espera_e_reconferencia_nao_desmarca(self):
  x=self.motor();x.aguardar_caixa_marcada.return_value=False
  x.caixa_resultado_visivel.side_effect=[(CAIXA,False,'branco'),(CAIXA,True,'azul')]
  x.selecionar_processo({});x.pg.press.assert_called_once_with('space');x.pg.click.assert_not_called()
 def test_caixa_sumiu_ou_mudou_nao_envia_segundo(self):
  for atual in ((None,None,None),(Box(340,290,14,14),False,'branco'),(CAIXA,None,'branco')):
   x=self.motor();x.aguardar_caixa_marcada.return_value=False
   x.caixa_resultado_visivel.side_effect=[(CAIXA,False,'branco'),atual]
   with self.assertRaises(RuntimeError):x.selecionar_processo({})
   x.pg.press.assert_called_once_with('space');x.pg.click.assert_not_called()
 def test_estado_inicial_ou_contagem_desconhecidos_nao_envia_teclas(self):
  for caso in ('estado','rodape','linha'):
   x=self.motor()
   if caso=='estado':x.caixa_resultado_visivel.return_value=(CAIXA,None,'branco')
   if caso=='linha':x.caixa_resultado_visivel.return_value=(None,None,None)
   if caso=='rodape':x.localizar.return_value=None
   with self.assertRaises(RuntimeError):x.selecionar_processo({})
   x.pg.press.assert_not_called();x.pg.click.assert_not_called()
 def test_recurso_mouse_so_depois_de_dois_espacos_sem_marcacao(self):
  x=self.motor();x.aguardar_caixa_marcada.side_effect=[False,False,True]
  x.selecionar_processo({});self.assertEqual(x.pg.press.call_count,2)
  x.pg.click.assert_called_once_with(347,257)
 def test_sem_marcacao_nao_declara_sucesso(self):
  x=self.motor();x.aguardar_caixa_marcada.return_value=False
  with self.assertRaisesRegex(RuntimeError,'Limpar/Editar não acionados'):x.selecionar_processo({})
  self.assertEqual(x.pg.press.call_count,2);x.pg.click.assert_called_once()
 def test_parada_antes_segundo_espaco_respeitada(self):
  x=self.motor();x.aguardar_caixa_marcada.side_effect=m.principal.ParadaSolicitada('parar')
  with self.assertRaises(m.principal.ParadaSolicitada):x.selecionar_processo({})
  x.pg.press.assert_called_once_with('space')

class FocoNativo(unittest.TestCase):
 def setUp(self):
  self.estado=dict(ativo=1,pid=42,habilitado=True,classe='SAJ',nome='Sistema de Automação da Justiça',dono=0)
  self.motor=NS(pid_saj=42)
  e=self.estado
  self.gui=NS(IsWindow=lambda h:bool(h),IsWindowVisible=lambda h:True,
   IsWindowEnabled=lambda h:e['habilitado'],GetForegroundWindow=lambda:e['ativo'],
   GetAncestor=lambda h,n:1 if h in (1,2,3) else h,
   GetClassName=lambda h:e['classe'] if h==e['ativo'] else 'TPanel',
   GetWindowText=lambda h:e['nome'] if h==e['ativo'] else 'Sistema de Automação da Justiça',
   GetWindow=lambda h,n:e['dono'] if h==9 else 0,GetParent=lambda h:1 if h in (2,3) else 0)
  self.pids=NS(GetWindowThreadProcessId=lambda h:(1,e['pid'] if h==e['ativo'] else 42))
  self.patch=patch.dict(sys.modules,{'win32gui':self.gui,'win32process':self.pids});self.patch.start();self.addCleanup(self.patch.stop)
  self.leitor=c.LeitorConsultaWindows(self.motor)
 def test_painel_mdi_diferente_da_janela_principal_e_aceito(self):
  self.assertEqual(self.leitor.conferir(NS(handle=3)),(1,42))
 def test_janela_principal_e_painel_compartilham_raiz(self):
  self.estado['ativo']=3;self.assertEqual(self.leitor.conferir(NS(handle=1)),(1,42))
 def test_outro_pid_nao_e_aceito(self):
  self.estado.update(ativo=9,pid=99,nome='Outro programa')
  with self.assertRaises(c.ConsultaIndisponivel):self.leitor.conferir(NS(handle=3))
 def test_outro_formulario_mesmo_pid_nao_e_aceito_sem_vinculo(self):
  self.estado.update(ativo=9,nome='Fluxo de Trabalho',dono=0)
  with self.assertRaises(c.ConsultaIndisponivel):self.leitor.conferir(NS(handle=3))
 def test_fluxo_independente_vinculado_ao_saj_e_aceito(self):
  self.estado.update(ativo=9,nome='Fluxo de Trabalho',dono=1)
  self.assertEqual(self.leitor.conferir(NS(handle=3)),(9,42))
 def test_dialogo_vinculado_nao_e_tratado_como_fluxo(self):
  self.estado.update(ativo=9,nome='Fluxo de Trabalho',dono=1,classe='#32770')
  with self.assertRaises(c.ConsultaIndisponivel):self.leitor.conferir(NS(handle=3))
 def test_carregamento_desabilitado_aguarda(self):
  self.estado['habilitado']=False
  with self.assertRaises(c.ConsultaIndisponivel):self.leitor.conferir(NS(handle=3))
 def test_contexto_pid_mudou_nao_troca_para_outro_saj(self):
  self.motor.pid_saj=99
  with self.assertRaisesRegex(RuntimeError,'contexto não confirmado'):self.leitor.conferir(NS(handle=3))
 def test_contexto_mdi_normaliza_janela_usada_pelo_motor(self):
  x=object.__new__(m.ObservadorIntegrado);x.pid_saj=42;x.janela_consulta=NS(handle=3)
  raiz=NS(handle=1);x._leitor_consulta=c.LeitorConsultaWindows(x)
  with patch.dict(sys.modules,{'pywinauto':NS(Desktop=lambda **kw:NS(window=lambda **opts:NS(wrapper_object=lambda:raiz)))}):
   self.assertIs(x.janela_pesquisa_conferida(),raiz);self.assertIs(x.janela_consulta,raiz)

class EsperaFoco(unittest.TestCase):
 def motor(self):
  x=object.__new__(m.ObservadorIntegrado);clock=[0.]
  x.verificar=x.log=Mock();x.aguardar=lambda n:clock.__setitem__(0,clock[0]+n)
  return x,clock
 def test_transicao_retornou_continua_mesma_consulta(self):
  x,clock=self.motor();janela=NS(handle=1)
  x.janela_pesquisa_conferida=Mock(side_effect=[c.ConsultaIndisponivel('carregando'),janela])
  with patch.object(c.time,'monotonic',side_effect=lambda:clock[0]):
   self.assertIs(x.verificar_foco_consulta(),janela)
  self.assertAlmostEqual(clock[0],.2)
 def test_foco_nao_volta_falha_com_prazo_sem_ativar_outro_programa(self):
  x,clock=self.motor();x.janela_pesquisa_conferida=Mock(side_effect=c.ConsultaIndisponivel('Outro programa'))
  with patch.object(c.time,'monotonic',side_effect=lambda:clock[0]):
   with self.assertRaisesRegex(RuntimeError,'5 segundos'):x.verificar_foco_consulta()
  self.assertGreaterEqual(clock[0],5)
 def test_parada_durante_espera_tem_prioridade(self):
  x,clock=self.motor();x.verificar.side_effect=m.principal.ParadaSolicitada('mouse')
  x.janela_pesquisa_conferida=Mock()
  with self.assertRaises(m.principal.ParadaSolicitada):x.verificar_foco_consulta()
  x.janela_pesquisa_conferida.assert_not_called()

class Processamento(unittest.TestCase):
 def test_aguarde_sem_botoes_na_etapa_da_consulta_e_esperado(self):
  j=m.continuidade.Janela(9,42,'Aguarde','Consultando o processo')
  self.assertTrue(m.continuidade.esperada(j,'aguardar a linha do resultado e o rodapé da consulta'))
 def test_erro_ou_pergunta_nao_e_ignorado_como_processamento(self):
  for texto,botoes in (('Erro ao consultar',[]),('Deseja continuar?',[m.continuidade.Botao(10,'OK')])):
   j=m.continuidade.Janela(9,42,'Aguarde',texto,botoes)
   self.assertFalse(m.continuidade.esperada(j,'aguardar a linha do resultado e o rodapé da consulta'))
 def test_aguarde_fora_da_consulta_nao_e_dispensado(self):
  j=m.continuidade.Janela(9,42,'Aguarde','Processando')
  self.assertFalse(m.continuidade.esperada(j,'salvar documento'))

if __name__=='__main__':unittest.main(verbosity=2)
