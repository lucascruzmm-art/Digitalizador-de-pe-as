"""Cabeçalho com borda fundida: raiz exata ampliada, contêiner e ausência em duas linhas."""
import sys,copy
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import Mock,patch
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parent))
import test_cnj_borda_ocr as f
m=f.m;n=f.numero;x=f.x
# Reprodução: o OCR juntou a borda ao foro, formando 1826.0090.
linhas=copy.deepcopy(f.base);linhas[2]['words']=[f.p('1500001-002026',3,80,88),f.p('1826.0090',98,80,53),f.p('100000',157,80,40)]
linhas[2]['text']='1500001-002026 1826.0090 100000'
assert m.reconhecer_autos_visiveis(linhas,n) is None,'Não apagar o dígito incerto do cabeçalho'
estado=dict(ativo=1,numero=n,classe='TVirtualStringTree',movida=False,encoberta=False)
ret=(10,280,230,800);f.pais[9]=3
oldpoint=f.w.WindowFromPoint
w=NS(**vars(f.w));w.IsChild=lambda p,h:f.filho(p,h) if h in f.pais else False;w.IsWindow=lambda h:True;w.IsWindowVisible=lambda h:True;w.IsWindowEnabled=lambda h:True
w.GetClassName=lambda h:estado['classe'] if h==9 else 'MDIClient' if h==2 else 'TPanel'
w.GetForegroundWindow=lambda:estado['ativo']
w.GetWindowRect=lambda h:(10,281,230,800) if h==9 and estado['movida'] else ret if h==9 else (0,90,1366,900)
w.WindowFromPoint=lambda p:99 if estado['encoberta'] else 9 if p[1]>=280 else oldpoint(p)
x.observador.pid_saj=42;x._arvore_abertura_hwnd=9;x._arvore_abertura_ret=ret
x.pg.screenshot=Mock(side_effect=lambda **kw:Image.new('RGB',(kw['region'][2],kw['region'][3]),'white'))
def ocr(imagem,*args,**kw):
 if imagem.size==(654,96):return [f.p(estado['numero'],12,15,560,30)]
 return linhas
modules={'win32gui':w,'win32process':NS(GetWindowThreadProcessId=lambda h:(1,43 if h==99 else 42)),'pyscreeze':NS(Box=f.Box)}
with patch.dict(sys.modules,modules),patch.object(m,'ler_arvore_com_ocr_windows',side_effect=ocr):
 assert x.reler_cnj_raiz_arvore(linhas,{'processo':n},(0,80))==f.Box(3,144,40,10)
 for chave,valor in [('numero','1500002-00.2026.8.26.0090'),('numero','1'+n),('ativo',99),('classe','TPanel'),('movida',True),('encoberta',True)]:
  antigo=estado[chave];estado[chave]=valor
  assert x.reler_cnj_raiz_arvore(linhas,{'processo':n},(0,80)) is None,(chave,valor)
  estado[chave]=antigo
 assert x.reler_cnj_raiz_arvore(linhas[1:],{'processo':n},(0,80)) is None
 assert x.reconhecer_autos_na_tela({'processo':n})[0]==3
 # F12 real confirma a raiz e o contêiner sem gastar o prazo de 20 segundos.
 x.autos_iniciados=False;x.autos_hwnd=None;x.tela_atual='fluxo';f.clock[0]=0;x.tecla.reset_mock()
 def focar():x._arvore_abertura_hwnd=9;x._arvore_abertura_ret=ret;return True
 x.focar_arvore_antes_de_confirmar_autos=Mock(side_effect=focar)
 with patch.object(m.time,'monotonic',side_effect=lambda:f.clock[0]):x.consultar_fluxo_e_abrir_autos({'processo':n})
 assert x.autos_iniciados and x.autos_hwnd==3 and f.clock[0]<3
 x.tecla.assert_called_once_with('f12',pausa=0)
# O teste existente exercita ações reais de ausência, limpeza e segunda linha em
# cinco combinações, sem recuperação, erro ou espera longa.
import test_ausencias_autos_e_salvar_peticao
print('PASSOU: cabeçalho ambíguo não corrigido; raiz ampliada exata confirma F12; número divergente/extra, árvore movida, encoberta e outro programa rejeitados; ausência segue em cinco combinações.')
import test_saj_continuidade as a
t=a.Base();t.setUp()
try:
 x=t.motor;x.tela_atual='abrindo_autos'
 x.preparar_proximo_apos_erro=Mock(side_effect=lambda:(t.clock.avancar(5),x.verificar()))
 x.recuperar_apos_erro();x.preparar_proximo_apos_erro.assert_called_once()
 assert x._exigir_reconferencia and t.clock.t==5
finally:t.doCleanups()
print('PASSOU: recuperação após reconhecimento inconclusivo de F12 suporta cinco segundos sem corte prematuro de três segundos.')
