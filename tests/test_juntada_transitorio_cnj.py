"""spForm após importar e reconferência do CNJ com layouts diferentes."""
import sys,tempfile
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import Mock,patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
import test_saj_continuidade as a
m=a.m;c=a.c
n='15000010020268260090';f=m.cnj_digitalizacao.confere_campos
for partes in ([n],[n[:13],n[13:]],[n[:9],n[9:13],n[13:]],[n[:7],n[7:9],n[9:13],n[13:]]):
 assert f([(i*110,24-i%2,v) for i,v in enumerate(partes)],n)
assert not f([(0,20,n[:13]),(100,80,n[13:])],n)
assert not f([(0,20,n[:-1]+'1')],n)
assert not f([(0,20,n[:13])],n)
with tempfile.TemporaryDirectory() as d:
 clock=a.Relogio();motor=NS(fase='importar o PDF correspondente',log=Mock(),registro_corrente={'processo':n})
 leitor=NS(ler=Mock(return_value=c.Janela(20,42,'spForm')),dispensar=Mock(),capturar=Mock())
 s=c.Supervisor(motor,d,leitor,clock);s.verificar();leitor.dispensar.assert_not_called()
 clock.avancar(2);s.verificar();leitor.dispensar.assert_not_called()
 clock.avancar(2)
 try:s.verificar()
 except c.FalhaEtapa:pass
 else:raise AssertionError('spForm persistente precisa gerar ocorrência')
 leitor.ler.return_value=c.Janela(20,42,'Aviso');s.ultima_leitura=-1
 try:s.verificar()
 except c.FalhaEtapa:pass
 else:raise AssertionError('Não ignorar Aviso genérico')
for nativo,ocr,ok in [([n[:9],n[9:13],n[13:]],None,True),([],n,True),([],n[:-1]+'1',False)]:
 x=object.__new__(m.MotorIntegrado);x._exigir_reconferencia=True;x.verificar=Mock();x.log=Mock();x.localizar_rotulo_processo=Mock(return_value=NS(left=10,top=10));x.pg=Mock();x.pg.size.return_value=(1366,768)
 controles=[NS(is_visible=lambda:True,class_name=lambda:'TMaskEdit',rectangle=lambda i=i:NS(left=10+i*110,top=25),window_text=lambda v=v:v) for i,v in enumerate(nativo)]
 desktop=NS(window=lambda **kw:NS(descendants=lambda:controles))
 with patch.dict(sys.modules,pywinauto=NS(Desktop=lambda **kw:desktop)),patch.object(m.observacao,'janela_saj_no_ponto',return_value=NS(handle=42)),patch.object(m,'ler_arvore_com_ocr_windows',return_value=[dict(text=ocr or '',left=10,top=25)]):
  try:x.conferir_processo_recuperado({'processo':n},False)
  except RuntimeError:
   assert not ok
  else:assert ok and not x._exigir_reconferencia
print('PASSOU: CNJ inteiro/2/3/4 campos, baseline e CNJ divergente; spForm breve/persistente e Aviso; método integrado reconfirma por campos ou OCR exato, sem liberar número divergente.')
with tempfile.TemporaryDirectory() as d:
 arquivo=Path(d)/'1500001-00.2026.8.26.0090.pdf';arquivo.write_bytes(b'%PDF-1.4\n%%EOF')
 x=object.__new__(m.MotorIntegrado);clock=a.Relogio();estado={'janela':None}
 x.log=Mock();x.fase='preparação';x.supervisor=c.Supervisor(x,d,NS(ler=lambda:estado['janela'],dispensar=Mock(),capturar=Mock()),clock)
 def verificar():x.supervisor.ultima_leitura=-1;x.supervisor.verificar()
 def etapa(f):x.fase=f;verificar()
 x.verificar=verificar;x.etapa=etapa;x.aguardar=lambda t:verificar();x.preencher_codigo_documento=Mock();x.localizar=Mock();x.clicar=Mock()
 def importar(*args):
  estado['janela']=c.Janela(20,42,'spForm');verificar();clock.avancar(1);verificar()
  estado['janela']=None;clock.avancar(1);verificar()
 with patch.object(m.principal,'importar_pdf',side_effect=importar):
  assert 'juntado e salvo' in x.juntar_pdf({'pdf':str(arquivo),'codigo':'938'})
 assert any(call.args==('salvar',) for call in x.clicar.call_args_list)
 print('PASSOU: método real juntar_pdf com monitor ativo tolera spForm breve após importação e alcança Salvar, usando interações externas simuladas.')
