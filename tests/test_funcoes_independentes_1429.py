"""Funções SAJ independentes e trava de liberação, com resultados individuais."""
import sys,unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import Mock,patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
import test_saj_continuidade as base
m=base.m
class Funcoes(base.Base):
 def pipeline(self):
  x=base.Acoes.preparar_pipeline(self);x.preparar_documentos_na_digitalizacao=Mock();x.reconstruir_navegacao=Mock(side_effect=lambda:setattr(x,'_usar_autos_recuperacao',True));return x
 def executar(self,x,acoes,reg=None):
  reg=reg or {'processo':'1500018-07.2019.8.26.0090','_iid_lote':'1'}
  with patch.object(m.principal,'gravar_historico'):
   try:x.processo(reg,acoes)
   except m.RecuperacaoBloqueada:raise
   except RuntimeError:pass
  return reg['_resultados_funcoes']
 def test_exemplo_juntada_ok_sigilo_falha_lib_bloqueada_observacao_ok(self):
  x=self.pipeline();x.tratar_sigilo.side_effect=RuntimeError('cadeado indisponível')
  r=self.executar(x,('juntada','sigilo','liberacao','observacao'))
  self.assertEqual([r[a]['estado'] for a in ('juntada','sigilo','liberacao','observacao')],['Concluído','Não concluído','Não concluído','Concluído'])
  x.juntar_pdf.assert_called_once();self.assertEqual(x.tratar_sigilo.call_count,3);x.liberar_pecas.assert_not_called();x.mudar_observacao.assert_called_once();self.assertIn('bloqueada',r['liberacao']['detalhe'])
 def test_cada_funcao_tem_suas_duas_recuperacoes(self):
  x=self.pipeline();x.retirar_sigilo_peticoes.side_effect=[RuntimeError('primeira'),RuntimeError('segunda'),'Petição salva'];x.tratar_sigilo.side_effect=[RuntimeError('terceira'),RuntimeError('quarta'),True]
  r=self.executar(x,('peticoes','sigilo','liberacao','observacao'))
  self.assertTrue(all(p['estado']=='Concluído' for p in r.values()));self.assertEqual(x.reconstruir_navegacao.call_count,4);x.liberar_pecas.assert_called_once()
 def test_falha_peticao_nao_impede_decisao_mas_bloqueia_liberacao(self):
  x=self.pipeline();x.retirar_sigilo_peticoes.side_effect=RuntimeError('petição indisponível')
  r=self.executar(x,('peticoes','sigilo','liberacao','observacao'))
  self.assertEqual(r['peticoes']['estado'],'Não concluído');self.assertEqual(r['sigilo']['estado'],'Concluído');x.tratar_sigilo.assert_called_once();x.liberar_pecas.assert_not_called();x.mudar_observacao.assert_called_once()
 def test_sem_sigilo_confirmado_libera_mesmo_sem_funcao_sigilo(self):
  x=self.pipeline();x.ha_pecas_sigilosas.return_value=False;x.ha_pecas_sigilosas.side_effect=None
  r=self.executar(x,('liberacao',));self.assertEqual(r['liberacao']['estado'],'Concluído');x.liberar_pecas.assert_called_once()
 def test_sigilo_presente_sem_retirada_selecionada_nao_libera(self):
  x=self.pipeline();x.ha_pecas_sigilosas=Mock(return_value=True)
  r=self.executar(x,('liberacao','observacao'));x.liberar_pecas.assert_not_called();self.assertEqual(r['liberacao']['estado'],'Não concluído');x.mudar_observacao.assert_called_once()
 def test_sigilo_residual_apos_acao_concluida_nao_libera(self):
  x=self.pipeline();x.ha_pecas_sigilosas=Mock(return_value=True)
  r=self.executar(x,('sigilo','liberacao','observacao'));self.assertEqual(r['sigilo']['estado'],'Concluído');x.liberar_pecas.assert_not_called();x.mudar_observacao.assert_called_once()
 def test_sigilo_inconclusivo_nao_e_ausencia(self):
  x=self.pipeline();x.ha_pecas_sigilosas=Mock(return_value=None)
  r=self.executar(x,('sigilo','liberacao','observacao'));x.tratar_sigilo.assert_not_called();x.liberar_pecas.assert_not_called();x.mudar_observacao.assert_called_once();self.assertEqual(r['sigilo']['estado'],'Não concluído')
 def test_incerto_nao_reenvia_mas_permite_outra_funcao(self):
  x=self.pipeline()
  def falhar():x._acao_gravacao_incerta='sigilo';raise RuntimeError('salvamento sem resposta')
  x.tratar_sigilo.side_effect=falhar;r=self.executar(x,('sigilo','liberacao','observacao'))
  x.tratar_sigilo.assert_called_once();x.liberar_pecas.assert_not_called();x.mudar_observacao.assert_called_once();self.assertIn(('checkpoint_incerto',('1','sigilo',True)),self.eventos);self.assertEqual(r['observacao']['estado'],'Concluído')
 def test_duas_recuperacoes_de_navegacao_frustradas_pausam(self):
  x=self.pipeline();x.tratar_sigilo.side_effect=RuntimeError('cadeado');x.reconstruir_navegacao.side_effect=RuntimeError('outra janela bloqueia')
  with self.assertRaises(m.RecuperacaoBloqueada):self.executar(x,('sigilo','observacao'))
  self.assertEqual(x.reconstruir_navegacao.call_count,2);x.mudar_observacao.assert_not_called()
 def test_retomada_preserva_concluidas_reexecuta_so_falhas(self):
  x=self.pipeline();reg={'processo':'1','_retomada_concluidas':('juntada','observacao'),'_retomada_resumos':{'juntada':{'quantidade':1},'observacao':{'texto':'Observação atualizada'}}}
  r=self.executar(x,('juntada','sigilo','liberacao','observacao'),reg);x.juntar_pdf.assert_not_called();x.mudar_observacao.assert_not_called();x.tratar_sigilo.assert_called_once();self.assertTrue(all(v['estado']=='Concluído' for v in r.values()))
 def test_transicao_frustrada_nao_impede_juntada_e_demais_funcoes(self):
  x=self.pipeline();x.acoes_integradas=('transicao','juntada','sigilo','liberacao','observacao')
  def carregar(reg):
   if 'transicao' not in x.concluidas and 'transicao' not in x._falhas_funcoes:
    def falhar():raise RuntimeError('pendência indisponível')
    x.executar_acao(reg,x.acoes_integradas,'transicao',falhar)
  x.carregar_processo.side_effect=carregar
  r=self.executar(x,x.acoes_integradas);self.assertEqual(r['transicao']['estado'],'Não concluído')
  for a in ('juntada','sigilo','liberacao','observacao'):self.assertEqual(r[a]['estado'],'Concluído')
  x.juntar_pdf.assert_called_once();x.liberar_pecas.assert_called_once();x.mudar_observacao.assert_called_once()
 def test_duas_linhas_primeira_parcial_nao_impede_segunda(self):
  x=self.pipeline();x.aguardar=Mock();x.tratar_sigilo.side_effect=[RuntimeError('falha')]*3+[True]
  tarefas=[(str(i),{'processo':str(i),'erro':'','_iid_lote':str(i)}) for i in (1,2)]
  with patch.object(m.principal,'gravar_historico'),patch.object(m,'validar_calibracao_peticoes'):
   x.executar(tarefas,('juntada','sigilo','liberacao','observacao'),False)
  self.assertEqual(x.juntar_pdf.call_count,2);self.assertEqual(x.mudar_observacao.call_count,2);x.liberar_pecas.assert_called_once()
  self.assertTrue(any(t=='linha' and d[0]=='2' and d[1].startswith('Concluído') for t,d in self.eventos))
 def test_peticoes_sem_estado_identificado_bloqueiam_liberacao(self):
  x=self.pipeline()
  def parcial(reg):
   x.peticoes_correntes=NS(registro=reg,salvas=1,nao_identificadas=1)
   return 'Petições: 1 retiradas salvas; 1 sem estado identificado'
  x.retirar_sigilo_peticoes.side_effect=parcial
  r=self.executar(x,('peticoes','liberacao','observacao'));self.assertEqual(r['peticoes']['estado'],'Não concluído');x.liberar_pecas.assert_not_called();x.mudar_observacao.assert_called_once()
 def test_checkpoints_separados_nao_inferem_estado_da_linha(self):
  plano=m.LoteRetomavel(('1',),'x',('juntada','sigilo'));plano.registrar('checkpoint_resultado',('1','juntada',{'estado':'Concluído','detalhe':'salvo'}));plano.registrar('checkpoint_resultado',('1','sigilo',{'estado':'Não concluído','detalhe':'erro'}));plano.registrar('linha',('1','Erro SAJ'))
  self.assertEqual(plano.resultados_funcoes['1']['juntada']['estado'],'Concluído');self.assertFalse(plano.concluidas)
if __name__=='__main__':unittest.main()
