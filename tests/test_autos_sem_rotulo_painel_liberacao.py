"""Layout sem painel de liberação e OCR do pequeno rótulo Processo falhando."""
import sys
from pathlib import Path
from types import SimpleNamespace as NS
from collections import namedtuple
from unittest.mock import Mock,patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
import test_saj_continuidade as a
m=a.m;n='1500001-00.2026.8.26.0090';Box=namedtuple('Box','left top width height')
def linha(t,x,y,w=90,h=10):return dict(text=t,left=x,top=y,width=w,height=h)
base=[linha('Visualização de Autos',10,19,155),linha('Pr0cesso',3,64,40),linha('1500001-002026',3,80),linha('8.26.0090',99,80,56),linha('00000',160,80,40),linha('Documentos Pesquisar Anotações Visualização do Processo',10,160,550)]
with patch.dict(sys.modules,pyscreeze=NS(Box=Box)):
 r=m.reconhecer_autos_visiveis(base,n);assert r and r.left==3 and r.top==142,r
 assert m.reconhecer_autos_visiveis(base,'1500002-00.2026.8.26.0090') is None
 # Número na peça ou na árvore não substitui o CNJ do cabeçalho.
 errado=base[:2]+[linha('1500002-002026',3,80),*base[3:],linha(n,40,240,170)]
 assert m.reconhecer_autos_visiveis(errado,n) is None
 assert m.reconhecer_autos_visiveis([dict(l,text='Digitalização de Peças') if i==0 else l for i,l in enumerate(base) if i!=5],n) is None
# Caminho combinado depois da abertura confirmada: rolar antes de concluir ausência.
t=a.Acoes();t.setUp()
try:
 x=t.preparar_pipeline();x.ha_pecas_sigilosas=lambda:m.MotorIntegrado.ha_pecas_sigilosas(x)
 x.arrastar_documentos_ate_fim=Mock(return_value=(0,240,250,680))
 x.localizar_grupo_sigilo=Mock(return_value=Box(10,600,150,15));x.saj_disponivel=Mock(return_value=True)
 x.preparar_foco_arvore=Mock();x.selecionar_todas=Mock(return_value=None)
 x.liberar_pecas=lambda:m.MotorIntegrado.liberar_pecas(x)
 x.retirar_sigilo_peticoes=Mock(return_value='1 retiradas salvas');x.tratar_sigilo=Mock(return_value=True)
 with patch.object(m.principal,'gravar_historico'):resultado=x.processo_integrado({'processo':n,'erro':''},('peticoes','sigilo','liberacao'))
 assert not x.falhas_acoes and 'Concluído' in resultado
 x.arrastar_documentos_ate_fim.assert_called_once();x.retirar_sigilo_peticoes.assert_called_once();x.tratar_sigilo.assert_called_once();x.selecionar_todas.assert_called_once()
 assert x.resumos_acoes['liberacao']=={'realizada':False}
 assert m.texto_resumo_acao('liberacao',x.resumos_acoes['liberacao'])=='sem peças aguardando liberação'
finally:t.doCleanups()
print('PASSOU: OCR do cabeçalho sem rótulo Processo; não usa número apenas no PDF/árvore; sigilo encontrado após rolar e tratado mesmo sem peças para liberar, com ausência normal na liberação.')
