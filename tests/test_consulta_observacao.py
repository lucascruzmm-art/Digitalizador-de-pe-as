import ast,time,sys
from pathlib import Path
from unittest.mock import Mock,patch
from types import SimpleNamespace as NS
from collections import namedtuple
from PIL import Image,ImageEnhance,ImageDraw
p=Path(__file__).resolve().parents[1] / 'robo_observacao_v12.py'
s=p.read_text();tree=ast.parse(s);classe=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='Motor')
classe.bases=[];classe.body=[n for n in classe.body if isinstance(n,ast.FunctionDef) and n.name in {'preparar_regiao_resultado','aguardar_consulta','selecionar_processo'}]
fn=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='conferir_rodape')
ns={'time':time,'TEMPO_CONSULTA':15,'INTERVALO_VERIFICACAO':.5,'normalizar_regiao':lambda r,t:r,'janela_saj_no_ponto':lambda r:NS(handle=10)}
exec(compile(ast.fix_missing_locations(ast.Module(body=[fn,classe],type_ignores=[])),'<teste>','exec'),ns)
Box=namedtuple('Box','left top width height');sys.modules['pyscreeze']=NS(Box=Box)
ref=Image.open(p.parent / 'imagens_saj' / 'obs_rodape.png').convert('RGB')
assert ns['conferir_rodape'](ref,ref)
assert ns['conferir_rodape'](ref,ImageEnhance.Brightness(ref).enhance(.88))
assert not ns['conferir_rodape'](ref,Image.new('RGB',ref.size,'white'))
changed=ref.copy();ImageDraw.Draw(changed).rectangle((82,0,89,13),fill='white')
assert not ns['conferir_rodape'](ref,changed), 'Não aceitar rodapé sem o último dígito'
x=ns['Motor']();x.aba_pesquisa=Box(20,180,59,26);x.janela_consulta=NS(handle=10);x.regiao_janela=Mock(return_value=(0,0,1920,1080));x.pg=Mock();x.pg.size.return_value=(1920,1080);x.preparar_regiao_resultado();assert x.area_linha_resultado[1]<400<x.area_linha_resultado[1]+x.area_linha_resultado[3]
x.verificar=Mock();x.log=Mock();x.etapa=Mock();x.verificar_foco_consulta=Mock();x.regiao_rodape=Mock(return_value=(0,700,1920,380));x.linha_resultado_visivel=Mock(side_effect=[None,Box(400,400,21,21),Box(400,400,21,21)]);x.localizar=Mock(return_value=Box(500,1000,90,14));clock=[0.]
x.aguardar=Mock(side_effect=lambda n:clock.__setitem__(0,clock[0]+n))
with patch.object(time,'monotonic',side_effect=lambda:clock[0]):assert x.aguardar_consulta()
x.linha_resultado_visivel=Mock(return_value=Box(400,400,21,21));x.selecionar_processo({});x.pg.click.assert_not_called();assert [c.args for c in x.pg.press.call_args_list]==[('space',)];x.aguardar.assert_called_with(.5)
# Rodapé antigo sem linha nova nunca dispara seleção.
x.linha_resultado_visivel=Mock(return_value=None)
with patch.object(time,'monotonic',side_effect=lambda:clock[0]):assert not x.aguardar_consulta()
# Ausência do resultado na hora do clique impede comandos.
x.pg.reset_mock()
try:x.selecionar_processo({})
except RuntimeError:pass
else:raise AssertionError('Deve recusar')
x.pg.click.assert_not_called();x.pg.press.assert_not_called()
for f in p.parent.glob('*'):
 if f.suffix.lower()=='.py':compile(f.read_text(encoding='utf-8-sig'),str(f),'exec')
print('PASSOU: contraste diferente, rodapé incompleto rejeitado, linha fora da faixa antiga, espera estável, um Espaço sem clique adicional e pausa de 0,5 s, rodapé antigo sem linha bloqueado, sintaxe dos 4 códigos.')
