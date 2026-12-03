"""Cadastro sempre quando Petição marcada; F5 antes da decisão, sem veto OCR."""
import importlib.machinery,importlib.util
from pathlib import Path
from unittest.mock import Mock,patch
b=Path(__file__).resolve().parents[1]
loader=importlib.machinery.SourceFileLoader('teste_sequencia_cadastro',str(b/'robosisbajud_integrado_5func_v1.PY'))
spec=importlib.util.spec_from_loader(loader.name,loader);m=importlib.util.module_from_spec(spec);loader.exec_module(m)
m.MotorIntegrado.ha_pecas_sigilosas=Mock(return_value=True) # Pré-condição presente; filtro exercitado em teste próprio.

registro={'processo':'0000001-00.0000.8.26.0000'}
for acoes in (('peticoes','sigilo'),('peticoes',),('sigilo',)):
    for grupo in ([],['Decbão'],['Carta'],['Decisão']):
        passos=[]
        x=object.__new__(m.MotorIntegrado)
        x.fase='teste';x.tela_atual='autos';x.monitorar_pendencias=False
        x.verificar=x.log=x.etapa=x.preparar_tela=x.preparar_autos_do_processo=Mock()
        x.limpar_para_proximo=Mock(side_effect=lambda:passos.append('limpar'))
        x.localizar_rotulo_processo=Mock(side_effect=lambda **kw:passos.append('autos'))
        x.ler_grupo_sigiloso_nativo=Mock(side_effect=AssertionError('OCR da árvore não deve governar a sequência'))
        x.atualizar_processo_apos_peticoes=Mock(side_effect=lambda r:passos.append('f5'))
        x.tratar_sigilo=Mock(side_effect=lambda:passos.append('cadeado_decisao') or True)
        class Cadastro:
            def __init__(self,integrador,r):assert r is registro;self.ativar_saj=Mock()
            def executar_no_processo_atual(self):
                passos.extend(('cadastro','conferir_peticoes','salvar_se_necessario','fechar_cadastro'))
                # O motor aprovado chama o F5 do adaptador depois de fechar.
                x.atualizar_processo_apos_peticoes(registro)
                x.grupo_apos_peticoes=grupo  # Qualquer cache antigo/OCR errado não pode vetar decisão.
            def resumo(self):return 'Petições conferidas'
        with patch.object(m,'PeticoesIntegradas',Cadastro),patch.object(m.principal,'gravar_historico'):
            resultado=x.processo_integrado(registro,acoes)
        esperado=[]
        if 'peticoes' in acoes:esperado+=['cadastro','conferir_peticoes','salvar_se_necessario','fechar_cadastro','f5','autos']
        if 'sigilo' in acoes:esperado+=['cadeado_decisao']
        esperado+=['limpar']
        assert passos==esperado,(acoes,grupo,passos)
        assert 'Concluído' in resultado
        x.ler_grupo_sigiloso_nativo.assert_not_called()
print('PASSOU: Cadastro sempre com Petição marcada, fechar/F5/autos antes da decisão, Decbão/cache vazio não vetam cadeado, escolhas independentes preservadas.')
