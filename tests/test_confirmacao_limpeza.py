"""Regressão do monitor que interrompia o Sim da própria limpeza de observação."""
import importlib.machinery,importlib.util,sys,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import Mock
BASE=Path(__file__).resolve().parents[1]
loader=importlib.machinery.SourceFileLoader('limpeza1373',str(BASE/'robosisbajud_integrado_5func_v1.PY'))
spec=importlib.util.spec_from_loader(loader.name,loader);m=importlib.util.module_from_spec(spec);loader.exec_module(m)
c=m.continuidade

class Reconhecimento(unittest.TestCase):
 def test_confirmacao_sem_texto_nativo_e_esperada_nas_duas_etapas(self):
  for fase in ('limpar observação anterior','confirmar limpeza'):
   j=c.Janela(9,42,'Confirmação','')
   self.assertTrue(c.esperada(j,fase))
 def test_titulo_repetido_no_rotulo_nao_exige_texto_inacessivel(self):
  self.assertTrue(c.esperada(c.Janela(9,42,'Confirmação','Confirmação'),'confirmar limpeza'))
 def test_pergunta_de_limpeza_legivel_continua_esperada(self):
  for titulo in ('Confirmação','SAJ'):
   j=c.Janela(9,42,titulo,'Confirma a limpeza da observação?')
   self.assertTrue(c.esperada(j,'confirmar limpeza'))
 def test_confirmacao_fora_da_limpeza_nao_e_liberada(self):
  for fase in ('editar observação','salvar observação','excluir documento','consultar o processo'):
   self.assertFalse(c.esperada(c.Janela(9,42,'Confirmação',''),fase),fase)
 def test_aviso_com_erro_ou_sessao_nao_e_ignorado_por_conter_limpeza(self):
  for texto in ('Erro na limpeza','Sessão expirada durante a limpeza','Conexão perdida durante a limpeza'):
   self.assertFalse(c.esperada(c.Janela(9,42,'Confirmação',texto),'confirmar limpeza'),texto)
 def test_pergunta_nativa_diferente_nao_e_tratada_como_limpeza(self):
  self.assertFalse(c.esperada(c.Janela(9,42,'Confirmação','Deseja excluir o documento?'),'confirmar limpeza'))
 def test_recuperacao_nao_reutiliza_essa_confirmacao_para_repetir(self):
  self.assertFalse(c.esperada(c.Janela(9,42,'Confirmação',''),'confirmar limpeza',recuperando=True))

class Monitor(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
  self.eventos=[]
  self.motor=NS(fase='confirmar limpeza',registro_corrente={'processo':'1500001-00.2026.8.26.0090'},acao_atual='observacao',
                log=lambda t:self.eventos.append(t))
  self.leitor=NS(ler=Mock(return_value=c.Janela(9,42,'Confirmação','')),dispensar=Mock(),capturar=Mock())
  self.s=c.Supervisor(self.motor,self.tmp.name,self.leitor)
 def test_monitor_nao_fecha_nem_interrompe_dialogo_esperado_vazio(self):
  self.s.verificar();self.leitor.dispensar.assert_not_called()
  self.assertFalse(self.eventos);self.assertFalse(list(Path(self.tmp.name).glob('*.json')))
 def test_nao_libera_confirmacao_no_processo_seguinte(self):
  self.s.verificar();self.motor.fase='consultar o próximo processo';self.s.ultima_leitura=-1
  with self.assertRaises(c.FalhaEtapa):self.s.verificar()
 def test_dialogo_nao_e_confirmado_pelo_monitor(self):
  self.leitor.ler.return_value.botoes=[c.Botao(10,'Sim'),c.Botao(11,'Não')]
  self.s.verificar();self.leitor.dispensar.assert_not_called()

if __name__=='__main__':unittest.main(verbosity=2)
