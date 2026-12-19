import sys,unittest,tempfile,importlib.machinery,importlib.util
from pathlib import Path
from unittest.mock import Mock,patch,call
from types import SimpleNamespace as NS
b=Path(__file__).resolve().parents[1];sys.path.insert(0,str(b));loader=importlib.machinery.SourceFileLoader('integrado_1423',str(b/'robosisbajud_integrado_5func_v1.PY'));spec=importlib.util.spec_from_loader(loader.name,loader);m=importlib.util.module_from_spec(spec);loader.exec_module(m)
class Tempos(unittest.TestCase):
 def setUp(self):
  self.clock=0.;self.p=patch.object(m.time,'monotonic',side_effect=lambda:self.clock);self.p.start();self.addCleanup(self.p.stop)
  self.x=x=object.__new__(m.MotorIntegrado);x.verificar=x.log=x.etapa=Mock();x.aguardar=lambda t:setattr(self,'clock',self.clock+t)
  x.supervisor=NS(leitor=NS(ler=Mock(return_value=None)));x.autos_disponiveis_apos_liberacao=Mock(return_value=True);x.assinar_e_liberar=Mock();x._acao_gravacao_incerta='liberacao'
 def test_encerra_quando_pronto_sem_esperar_8(self):
  self.x.aguardar_gravacao_liberacao();self.assertLess(self.clock,1)
 def test_15_segundos_sem_confirmacao_preserva_pendente(self):
  self.x.autos_disponiveis_apos_liberacao.return_value=False
  with self.assertRaisesRegex(RuntimeError,'15 segundos'):self.x.aguardar_gravacao_liberacao()
  self.assertAlmostEqual(self.clock,15);self.assertEqual(self.x._acao_gravacao_incerta,'liberacao')
 def test_assinatura_tardia_uma_vez_no_mesmo_prazo(self):
  x=self.x;j=m.continuidade.Janela(20,42,'Assinar e Liberar os Documentos nos Autos Digitais')
  x.supervisor.leitor.ler.side_effect=lambda:j if self.clock>=.4 and not x.assinar_e_liberar.called else None
  x.autos_disponiveis_apos_liberacao.side_effect=lambda:self.clock>=1
  x.aguardar_gravacao_liberacao();x.assinar_e_liberar.assert_called_once_with(j);self.assertLess(self.clock,2)
 def test_assinatura_persistente_nao_e_repetida(self):
  x=self.x;x.supervisor.leitor.ler.return_value=m.continuidade.Janela(20,42,'Assinar e Liberar os Documentos nos Autos Digitais')
  with self.assertRaises(RuntimeError):x.aguardar_gravacao_liberacao()
  x.assinar_e_liberar.assert_called_once();self.assertAlmostEqual(self.clock,15)
 def test_pausa_interrompe_espera_sem_novo_comando(self):
  self.x.verificar.side_effect=m.principal.ParadaSolicitada('pausa')
  with self.assertRaises(m.principal.ParadaSolicitada):self.x.aguardar_gravacao_liberacao()
  self.assertEqual(self.clock,0);self.x.assinar_e_liberar.assert_not_called()
 def test_inicio_tres_segundos(self):
  x=NS(log=Mock(),aguardar=Mock(),evento=Mock());m.MotorPrincipalAprovado.executar(x,[],('sigilo',),False);x.aguardar.assert_called_once_with(3)
 def test_digitacao_preserva_intervalo_e_reduz_esperas(self):
  x=self.x;x.acoes_integradas=('sigilo',);x.clicar_campo_processo=x.tecla=Mock();x.pg=NS(write=Mock());x.localizar=Mock(return_value=None);x.aguardar=Mock()
  x.carregar_processo({'processo':'1500018-07.2019.8.26.0090'})
  x.pg.write.assert_called_once_with('15000180720198260090',interval=.1)
  x.tecla.assert_any_call('home',pausa=.5);x.tecla.assert_any_call('tab',pausa=.5);x.aguardar.assert_called_once_with(.5)
 def test_limpeza_frustrada_impede_digitacao_e_tab(self):
  x=self.x;x.tela_atual='digitalizacao'
  x.limpar_para_proximo=Mock(side_effect=RuntimeError('Campo ocupado'))
  x.clicar_campo_processo=x.tecla=Mock();x.pg=NS(write=Mock())
  with self.assertRaisesRegex(RuntimeError,'Campo ocupado'):
   x.carregar_processo({'processo':'1500018-07.2019.8.26.0090'})
  x.pg.write.assert_not_called();x.tecla.assert_not_called()
 def test_tres_pausas_juntada_meio_segundo(self):
  x=self.x;x.preencher_codigo_documento=x.clicar=x.localizar=Mock();x.aguardar=Mock()
  with tempfile.NamedTemporaryFile(suffix='.pdf') as f,patch.object(m.principal,'importar_pdf'):
   x.juntar_pdf({'codigo':'938','pdf':f.name})
  x.clicar.assert_any_call('importar',pausa=.5);x.clicar.assert_any_call('salvar',pausa=.5);x.aguardar.assert_called_once_with(.5)
if __name__=='__main__':unittest.main()
