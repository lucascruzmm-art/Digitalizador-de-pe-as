"""Abertura sem CNJ/OCR; contexto dos autos continua obrigatório."""
import sys,unittest,importlib.machinery,importlib.util
from pathlib import Path
from unittest.mock import Mock,patch
from types import SimpleNamespace as NS
from collections import namedtuple
b=Path(__file__).resolve().parents[1];sys.path.insert(0,str(b))
loader=importlib.machinery.SourceFileLoader('integrado_1421',str(b/'robosisbajud_integrado_5func_v1.PY'));spec=importlib.util.spec_from_loader(loader.name,loader);m=importlib.util.module_from_spec(spec);loader.exec_module(m)
Box=namedtuple('Box','left top width height')
class Pagina(unittest.TestCase):
 def preparar(self,modo='normal'):
  x=object.__new__(m.MotorIntegrado);x.observador=NS(pid_saj=42,janela_consulta=NS(handle=1));x.verificar=x.log=x.etapa=Mock()
  x._pagina_autos_abertura=3;x._arvore_abertura_hwnd=4;x._arvore_abertura_ret=(20,290,230,680)
  pais={7:3,8:3,6:3,4:3,3:2,2:1,1:0}
  def filho(p,h):
   while h:
    h=pais.get(h,0)
    if h==p:return True
   return False
  ret={1:(0,0,1366,768),3:(0,90,1366,720),6:(10,95,160,120),4:(20,290,230,680),7:(3,144,50,156),8:(10,95,160,120)}
  def texto(h):
   if h==6:return 'Outra tela' if modo=='sem_titulo' else 'Visualização de Autos'
   if h==8 and modo=='ambiguo':return 'Visualização de Autos'
   if h==7 and modo!='sem_rotulo':return 'Processo'
   return '' # Nenhum controle contém número de processo.
  def ponto(pt):return 99 if modo=='encoberto' else 7 if pt[1]<200 else 4
  w=NS(GetForegroundWindow=lambda:1,IsWindow=lambda h:True,IsWindowVisible=lambda h:True,IsWindowEnabled=lambda h:modo!='bloqueado',GetAncestor=lambda h,n:1,GetWindowText=texto,GetWindowRect=lambda h:ret[h],WindowFromPoint=ponto,IsChild=filho,EnumChildWindows=lambda h,fn,e:[fn(i,e) for i in (6,4,7,8)])
  p=NS(GetWindowThreadProcessId=lambda h:(1,99 if modo=='outro_programa' else 42))
  return x,{'win32gui':w,'win32process':p,'pyscreeze':NS(Box=Box)}
 def test_abertura_sem_qualquer_numero(self):
  for modo in ('normal','sem_rotulo'):
   x,mods=self.preparar(modo)
   with patch.dict(sys.modules,mods),patch.object(m,'ler_arvore_com_ocr_windows',side_effect=AssertionError('OCR não deve ser chamado')):
    r=x.reconhecer_pagina_autos_aberta();self.assertIsNotNone(r);self.assertEqual(r[0],3)
    x.memorizar_autos(*r);self.assertEqual(x.tela_atual,'autos');self.assertTrue(x.autos_iniciados)
    if modo=='sem_rotulo':self.assertIsNone(x.autos_rotulo_relativo)
 def test_bloqueio_titulo_ou_contexto_incorretos_nao_autorizam(self):
  for modo in ('bloqueado','outro_programa','encoberto','sem_titulo','ambiguo'):
   x,mods=self.preparar(modo)
   with patch.dict(sys.modules,mods):self.assertIsNone(x.reconhecer_pagina_autos_aberta(),modo)
 def test_f12_prossegue_para_ausencia_sem_ocr_numerico(self):
  x,mods=self.preparar('sem_rotulo');clock=[0.];x.aguardar=lambda t:clock.__setitem__(0,clock[0]+t)
  x._exigir_reconferencia=True;x.acoes_integradas=('peticoes','sigilo','liberacao');x.concluidas=[];x.pendencias_vistas=0;x.tecla=x.garantir_fluxo=Mock();x.localizar=Mock(return_value=None)
  x.observador.consultar_processo=x.observador.verificar_foco_consulta=Mock();x.observador.selecionar_processo=Mock()
  def foco():x._pagina_autos_abertura=3;x._arvore_abertura_hwnd=4;x._arvore_abertura_ret=(20,290,230,680);return True
  x.focar_arvore_antes_de_confirmar_autos=Mock(side_effect=foco)
  x.reconhecer_autos_pelo_cabecalho=x.reconhecer_autos_na_tela=Mock(side_effect=AssertionError('Leitura numérica não deve bloquear abertura'))
  with patch.dict(sys.modules,mods),patch.object(m.time,'monotonic',side_effect=lambda:clock[0]),patch.object(m,'ler_arvore_com_ocr_windows',side_effect=AssertionError('OCR não deve bloquear abertura')):
   x.consultar_fluxo_e_abrir_autos({'processo':'1500018-07.2019.8.26.0090'})
  self.assertTrue(x.autos_iniciados);self.assertFalse(x._exigir_reconferencia);self.assertLess(clock[0],3);x.observador.selecionar_processo.assert_not_called();x.reconhecer_autos_pelo_cabecalho.assert_not_called()
  x.arrastar_documentos_ate_fim=Mock(return_value=(20,290,230,680));x.localizar_grupo_sigilo=Mock(return_value=None)
  self.assertFalse(x.ha_pecas_sigilosas());self.assertTrue(x.sem_pecas_sigilosas);x.arrastar_documentos_ate_fim.assert_called_once()
if __name__=='__main__':unittest.main()
