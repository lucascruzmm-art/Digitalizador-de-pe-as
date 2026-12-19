"""Juntada e documentos na mesma tela; retomada por checkpoints sem SAJ real."""
import sys,unittest
from pathlib import Path
from unittest.mock import Mock,patch
from types import SimpleNamespace as NS
sys.path.insert(0,str(Path(__file__).resolve().parent))
import test_saj_continuidade as base
m=base.m

class Conjunto(base.Base):
 def pipeline(self):
  x=base.Acoes.preparar_pipeline(self)
  x.preparar_documentos_na_digitalizacao=Mock()
  x.reconstruir_navegacao=Mock(side_effect=lambda:setattr(x,'_usar_autos_recuperacao',True))
  return x
 def rodar(self,x,acoes,registro=None):
  with patch.object(m.principal,'gravar_historico'):
   return x.processo(registro or {'processo':'1500018-07.2019.8.26.0090','_iid_lote':'1'},acoes)
 def test_combinacoes_na_mesma_digitalizacao(self):
  from itertools import combinations
  for n in range(1,4):
   for outros in combinations(('peticoes','sigilo','liberacao'),n):
    with self.subTest(outros=outros):
     x=self.pipeline();self.rodar(x,('juntada',)+outros)
     x.preparar_documentos_na_digitalizacao.assert_called_once()
     x.preparar_autos_do_processo.assert_not_called();x.fechar_digitalizacao.assert_not_called();x.juntar_pdf.assert_called_once();x.limpar_para_proximo.assert_called_once()
 def test_sem_juntada_mantem_autos(self):
  x=self.pipeline();self.rodar(x,('peticoes','sigilo','liberacao'))
  x.preparar_documentos_na_digitalizacao.assert_not_called();x.preparar_autos_do_processo.assert_called_once()
 def test_falha_no_adaptador_nao_repete_pdf_e_retoma_na_digitalizacao(self):
  x=self.pipeline();x.preparar_documentos_na_digitalizacao.side_effect=[RuntimeError('árvore não disponível'),None]
  self.rodar(x,('juntada','peticoes','sigilo','liberacao'))
  x.juntar_pdf.assert_called_once();self.assertEqual(x.preparar_documentos_na_digitalizacao.call_count,2);x.reconstruir_navegacao.assert_called_once();x.preparar_autos_do_processo.assert_not_called();self.assertEqual(set(x.concluidas),{'juntada','peticoes','sigilo','liberacao'})
 def test_etapa_pendente_retenta_mesmo_processo_e_preserva_anteriores(self):
  x=self.pipeline();x.tratar_sigilo.side_effect=[RuntimeError('menu'),True]
  self.rodar(x,('juntada','peticoes','sigilo','liberacao'))
  x.juntar_pdf.assert_called_once();x.retirar_sigilo_peticoes.assert_called_once();self.assertEqual(x.tratar_sigilo.call_count,2);x.liberar_pecas.assert_called_once()
 def test_recuperacao_preserva_processo_carregado_e_chega_a_decisao(self):
  x=self.pipeline()
  x.retirar_sigilo_peticoes.side_effect=[RuntimeError('protocolo pendente'), 'Petição salva']
  def recuperar():
   self.assertEqual(x._acao_retomada,'peticoes')
   x._digitalizacao_recuperada=True
  x.reconstruir_navegacao.side_effect=recuperar
  self.rodar(x,('juntada','peticoes','sigilo','liberacao'))
  x.carregar_processo.assert_called_once()
  x.conferir_processo_recuperado.assert_called_once_with(unittest.mock.ANY,autos=False)
  x.preparar_autos_do_processo.assert_not_called()
  x.fechar_digitalizacao.assert_not_called()
  x.tratar_sigilo.assert_called_once()
  x.liberar_pecas.assert_called_once()
 def test_peticao_pendente_nao_impede_decisao_na_digitalizacao(self):
  x=self.pipeline()
  x.retirar_sigilo_peticoes.side_effect=RuntimeError('protocolo pendente')
  x.reconstruir_navegacao.side_effect=lambda:setattr(x,'_digitalizacao_recuperada',True)
  with self.assertRaisesRegex(RuntimeError,'Processo pendente'):
   self.rodar(x,('juntada','peticoes','sigilo','liberacao','observacao'))
  x.carregar_processo.assert_called_once()
  x.preparar_autos_do_processo.assert_not_called()
  x.tratar_sigilo.assert_called_once()
  x.liberar_pecas.assert_not_called()
  x.mudar_observacao.assert_called_once()
 def test_duas_recuperacoes_compartilhadas_e_pausa_antes_proxima_acao(self):
  x=self.pipeline();x.tratar_sigilo.side_effect=RuntimeError('menu')
  with self.assertRaisesRegex(RuntimeError,'Processo pendente'):self.rodar(x,('juntada','peticoes','sigilo','liberacao'))
  self.assertEqual(x.reconstruir_navegacao.call_count,2);self.assertEqual(x.tratar_sigilo.call_count,3);x.juntar_pdf.assert_called_once();x.liberar_pecas.assert_not_called();self.assertIn('juntada',x.concluidas)
 def test_retoma_checkpoint_sem_repetir_juntada(self):
  x=self.pipeline();reg={'processo':'1','_retomada_concluidas':('juntada','peticoes'),'_retomada_resumos':{'juntada':{'quantidade':1},'peticoes':{'quantidade':2}}}
  self.rodar(x,('juntada','peticoes','sigilo','liberacao'),reg)
  x.juntar_pdf.assert_not_called();x.retirar_sigilo_peticoes.assert_not_called();x.tratar_sigilo.assert_called_once();x.preparar_documentos_na_digitalizacao.assert_called_once();self.assertEqual(x.resumos_acoes['peticoes']['quantidade'],2)
 def test_apos_importacao_parcial_nao_repete_juntada(self):
  x=self.pipeline()
  def falhar():x._juntada_iniciada=True;raise RuntimeError('importação parcial')
  x.juntar_pdf.side_effect=lambda r:falhar()
  with self.assertRaisesRegex(RuntimeError,'Processo pendente'):self.rodar(x,('juntada','sigilo'))
  x.juntar_pdf.assert_called_once();x.tratar_sigilo.assert_called_once();x.reconstruir_navegacao.assert_called_once()
  self.assertIn(('checkpoint_incerto',('1','juntada',True)),self.eventos)
 def test_gravacao_incerta_nao_reconstroi_nem_reenvia(self):
  for acao in ('sigilo','liberacao'):
   x=self.pipeline()
   if acao=='liberacao':x.ha_pecas_sigilosas=Mock(return_value=False)
   def falhar():x._acao_gravacao_incerta=acao;raise RuntimeError('enviado sem confirmação')
   alvo=x.tratar_sigilo if acao=='sigilo' else x.liberar_pecas;alvo.side_effect=falhar
   with self.assertRaisesRegex(RuntimeError,'Processo pendente'):self.rodar(x,(acao,))
   alvo.assert_called_once();x.reconstruir_navegacao.assert_not_called()
 def test_historico_falha_apos_sucesso_nao_repete_documento(self):
  x=self.pipeline();vez=[0]
  def gravar(reg,fase,detalhe,acoes,acao,estado):
   if acao=='juntada' and estado=='concluida' and not vez[0]:vez[0]+=1;raise RuntimeError('histórico temporário')
  with patch.object(m.principal,'gravar_historico',side_effect=gravar):x.processo({'processo':'1'},('juntada','sigilo'))
  x.juntar_pdf.assert_called_once();x.tratar_sigilo.assert_called_once()
 def test_observacao_fecha_digitalizacao_antes_fluxo(self):
  x=self.motor;x._origem_documentos='digitalizacao';x.fechar_digitalizacao=Mock();x.fechar_autos_para_observacao=Mock();x.garantir_fluxo=Mock();x.observador=NS(processar=Mock())
  x.mudar_observacao({'processo':'1','observacao':'VALIDADO'})
  x.fechar_digitalizacao.assert_called_once();x.fechar_autos_para_observacao.assert_not_called();x.observador.processar.assert_called_once()
 def test_checkpoint_incerto_persistido_e_limpo_so_apos_conclusao(self):
  plano=m.LoteRetomavel(('1',),'assinatura',('sigilo',));plano.registrar('checkpoint_incerto',('1','sigilo',True));self.assertEqual(plano.incertas['1'],{'sigilo'})
  plano.registrar('checkpoint_incerto',('1','sigilo',False));self.assertFalse(plano.incertas['1'])

class Navegacao(base.Base):
 def test_reconstrucao_fecha_cadastro_pagina_e_fluxo_nessa_ordem(self):
  x=self.motor;passos=[];x._liberacao_concluida_aguarda_limpeza=True;x.tela_atual='cadastro_peticoes';x.autos_hwnd=7;x.peticoes_correntes=NS(localizar_cadastro_nativo=lambda:8,clicar=Mock(side_effect=lambda *a,**kw:passos.append('cadastro')))
  x.observador=NS(fechar_editor_apos_erro=lambda:passos.append('editor'));x.fechar_digitalizacao=Mock(side_effect=lambda:passos.append('digital'));x.garantir_fluxo=Mock(side_effect=lambda:passos.append('reabrir_fluxo'))
  x._acao_gravacao_incerta=None
  pagina=lambda motor,titulo:7 if titulo.startswith('Digital') else 9 if titulo=='Fluxo de Trabalho' else None
  with patch.dict(sys.modules,win32gui=NS(IsWindow=lambda h:True,IsWindowVisible=lambda h:True)),patch.object(m.navegacao,'reativar_saj'),patch.object(m.navegacao,'retornar_autos_apos_liberacao',side_effect=lambda motor:passos.append('retorno_assinatura')),patch.object(m.navegacao,'localizar_pagina',side_effect=pagina),patch.object(m.navegacao,'fechar_pagina',side_effect=lambda motor,h:passos.append('fechar_fluxo' if h==9 else 'autos')):
   x.reconstruir_navegacao()
  self.assertEqual(passos,['retorno_assinatura','cadastro','editor','digital','fechar_fluxo','reabrir_fluxo']);self.assertTrue(x._usar_autos_recuperacao);self.assertIsNone(x.autos_hwnd)
 def test_gravacao_incerta_proibe_fechar_qualquer_pagina(self):
  x=self.motor;x._acao_gravacao_incerta='liberacao'
  with patch.dict(sys.modules,win32gui=NS()),patch.object(m.navegacao,'reativar_saj') as foco:
   with self.assertRaisesRegex(RuntimeError,'Gravação sem confirmação'):x.reconstruir_navegacao()
  foco.assert_not_called()
 def test_digitalizacao_nao_reconhecida_nao_autoriza_documentos(self):
  x=self.motor
  with patch.object(m.navegacao,'localizar_pagina',return_value=None):
   with self.assertRaisesRegex(RuntimeError,'Digitalização não reconhecida'):x.preparar_documentos_na_digitalizacao({'processo':'1'})
  self.assertIsNone(getattr(x,'autos_hwnd',None))

if __name__=='__main__':unittest.main()
