"""Recuperação no modo conjunto conserva Digitalização e checkpoints."""
import sys,unittest
from pathlib import Path
from unittest.mock import Mock,patch
from types import SimpleNamespace as NS
sys.path.insert(0,str(Path(__file__).resolve().parent))
import test_saj_continuidade as base
m=base.m
class Rota(base.Base):
 def preparar(self,digital=True,observacao=False):
  x=self.motor;x._rota_documental_digital=True;x._acao_retomada='observacao' if observacao else 'peticoes'
  x._acao_gravacao_incerta=None;x.tela_atual='cadastro_peticoes';x.autos_hwnd=7
  x.concluidas=['juntada'];x.resumos_acoes={'juntada':{'quantidade':1}}
  x.peticoes_correntes=NS(localizar_cadastro_nativo=lambda:8,clicar=Mock())
  x.observador=NS(fechar_editor_apos_erro=Mock());x.fechar_digitalizacao=Mock();x.garantir_fluxo=Mock()
  x._liberacao_concluida_aguarda_limpeza=False
  def pagina(motor,titulo):
   if titulo.startswith('Digital'):return 7 if digital else None
   if titulo=='Fluxo de Trabalho':return 9
   return None
  self.patches=[patch.dict(sys.modules,win32gui=NS(IsWindow=lambda h:True,IsWindowVisible=lambda h:True)),patch.object(m.navegacao,'reativar_saj'),patch.object(m.navegacao,'localizar_pagina',side_effect=pagina),patch.object(m.navegacao,'conferir_pagina'),patch.object(m.navegacao,'fechar_pagina')]
  for p in self.patches:p.start();self.addCleanup(p.stop)
  return x
 def test_modo_conjunto_fecha_so_cadastro_mantem_digital_e_nao_abre_fluxo(self):
  x=self.preparar();motor=x.peticoes_correntes
  x.reconstruir_navegacao()
  motor.clicar.assert_called_once_with('fechar',pausa=.1)
  x.fechar_digitalizacao.assert_not_called();x.garantir_fluxo.assert_not_called();m.navegacao.fechar_pagina.assert_not_called()
  self.assertEqual(x.tela_atual,'digitalizacao');self.assertTrue(x._digitalizacao_recuperada);self.assertFalse(x._usar_autos_recuperacao)
  self.assertEqual(x.concluidas,['juntada']);self.assertEqual(x.resumos_acoes['juntada']['quantidade'],1)
 def test_pagina_ja_fechada_prepara_reabertura_digital_sem_fluxo(self):
  x=self.preparar(digital=False);x.reconstruir_navegacao()
  self.assertFalse(x._digitalizacao_recuperada);self.assertEqual(x.tela_atual,'principal');x.garantir_fluxo.assert_not_called();x.fechar_digitalizacao.assert_not_called()
 def test_observacao_ainda_pode_reabrir_fluxo(self):
  x=self.preparar(observacao=True);x.reconstruir_navegacao()
  x.fechar_digitalizacao.assert_called_once();x.garantir_fluxo.assert_called_once()
 def test_gravacao_incerta_nao_fecha_cadastro_nem_digitalizacao(self):
  x=self.preparar();motor=x.peticoes_correntes;x._acao_gravacao_incerta='peticoes'
  with self.assertRaisesRegex(RuntimeError,'Gravação sem confirmação'):x.reconstruir_navegacao()
  motor.clicar.assert_not_called();x.fechar_digitalizacao.assert_not_called();x.garantir_fluxo.assert_not_called()
if __name__=='__main__':unittest.main()
