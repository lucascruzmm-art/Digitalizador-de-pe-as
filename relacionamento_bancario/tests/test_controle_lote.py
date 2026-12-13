"""Pausa, emergência e repetição explícita no serviço real, com navegador simulado."""
import copy
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import Mock
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
sys.path.insert(0,str(Path(__file__).resolve().parent))
from controle_execucao import SinalExecucao
from test_persistencia import dados,executar
import persistencia as p


class ControleLote(unittest.TestCase):
    def test_repeticao_interrompida_antes_da_consulta_fica_pendente_no_registro(self):
        with tempfile.TemporaryDirectory() as tmp:
            registros=dados(3);r=executar(registros,tmp)
            for row in registros:row.update(resultado='COM RELACIONAMENTO',quantidade=3)
            r2=executar(registros,tmp,historicos=[r['registro_individual']],cancelar=lambda:True,
                        ignorar_historico_processos=[registros[0]['processo']])
            self.assertNotIn(registros[0]['processo'],p.ler_registro(r2['registro_individual'])[1])
            recuperados=dados(3);p.recuperar_execucao(tmp,recuperados)
            self.assertEqual(recuperados[0]['resultado'],'PENDENTE')
            chamadas=[]
            r3=executar(recuperados,tmp,historicos=[r2['registro_individual']],consultar=lambda *a:(chamadas.append(1) or (3,Mock())))
            self.assertEqual(len(chamadas),1);self.assertEqual(r3['pesquisados'],3)

    def test_interrupcao_durante_historico_preserva_resultados_anteriores(self):
        with tempfile.TemporaryDirectory() as tmp:
            registros=dados(20);confirmados={'n':0}
            def evento_primeiro(k,v):
                if k=='linhas_alteradas':confirmados['n']+=1
            r=executar(registros,tmp,cancelar=lambda:confirmados['n']>=10,evento=evento_primeiro)
            self.assertEqual(r['pesquisados'],10)
            p.recuperar_execucao(tmp,registros)
            sinal=SinalExecucao();sinal.iniciar([(r['processo'],r['processo']) for r in registros[10:]])
            def evento_retoma(k,v):
                if k=='linhas_alteradas':sinal.interromper('EMERGENCIA')
            r2=executar(registros,tmp,historicos=[r['registro_individual']],cancelar=sinal.is_set,
                        evento=evento_retoma,consultar=lambda *a:self.fail('Não consultar depois da emergência'))
            self.assertEqual(len(p.ler_registro(r2['registro_individual'])[1]),10)
            recuperados=dados(20);p.recuperar_execucao(tmp,recuperados)
            self.assertEqual(sum(r['resultado']=='COM RELACIONAMENTO' for r in recuperados),10)
            chamadas=[]
            r3=executar(recuperados,tmp,historicos=[r2['registro_individual']],consultar=lambda *a:(chamadas.append(1) or (3,Mock())))
            self.assertEqual(len(chamadas),10);self.assertEqual(r3['pesquisados'],20)

    def test_pausa_finaliza_primeiro_registro_e_continua_no_segundo(self):
        with tempfile.TemporaryDirectory() as tmp:
            registros=dados(3);s=SinalExecucao();s.iniciar([(r['processo'],r['processo']) for r in registros])
            def consultar(*args):s.pedir_pausa();return 3,Mock()
            r=executar(registros,tmp,consultar=consultar,cancelar=s.is_set)
            self.assertEqual(r['pesquisados'],1);self.assertEqual(s.finalizar(False),'PAUSADO')
            self.assertEqual([i for i,_ in s.pendentes()], [x['processo'] for x in registros[1:]])
            p.recuperar_execucao(tmp,registros)
            s.iniciar([(x['processo'],x['processo']) for x in registros[1:]])
            chamadas=[]
            r2=executar(registros,tmp,processos={x['processo'] for x in registros},historicos=[r['registro_individual']],
                consultar=lambda *a:(chamadas.append(1) or (3,Mock())),cancelar=s.is_set)
            self.assertEqual(len(chamadas),2);self.assertEqual(r2['pesquisados'],3)

    def test_emergencia_apos_registro_pode_repetir_apenas_ultimo(self):
        with tempfile.TemporaryDirectory() as tmp:
            registros=dados(3);s=SinalExecucao();s.iniciar([(r['processo'],r['processo']) for r in registros])
            def evento(tipo,valor):
                if tipo=='linhas_alteradas':s.interromper('EMERGENCIA')
            r=executar(registros,tmp,cancelar=s.is_set,evento=evento);s.finalizar(False)
            self.assertEqual(r['pesquisados'],1)
            p.recuperar_execucao(tmp,registros)
            chamadas=[]
            r2=executar(registros,tmp,historicos=[r['registro_individual']],
                ignorar_historico_processos=[registros[0]['processo']],
                consultar=lambda *a:(chamadas.append(1) or (3,Mock())))
            self.assertEqual(len(chamadas),3);self.assertEqual(r2['pesquisados'],3)

    def test_emergencia_apos_registro_pode_seguir_sem_repetir(self):
        with tempfile.TemporaryDirectory() as tmp:
            registros=dados(3);s=SinalExecucao();s.iniciar([(r['processo'],r['processo']) for r in registros])
            def evento(tipo,valor):
                if tipo=='linhas_alteradas':s.interromper('EMERGENCIA')
            r=executar(registros,tmp,cancelar=s.is_set,evento=evento);s.finalizar(False)
            self.assertEqual([i for i,_ in s.pendentes('proximo')],[r['processo'] for r in registros[1:]])
            p.recuperar_execucao(tmp,registros);chamadas=[]
            r2=executar(registros,tmp,historicos=[r['registro_individual']],
                consultar=lambda *a:(chamadas.append(1) or (3,Mock())))
            self.assertEqual(len(chamadas),2);self.assertEqual(r2['pesquisados'],3)

    def test_emergencia_durante_consulta_nao_contabiliza_sucesso(self):
        with tempfile.TemporaryDirectory() as tmp:
            registros=dados(3);s=SinalExecucao();s.iniciar([(r['processo'],r['processo']) for r in registros]);chamadas=[]
            def consultar(*args):chamadas.append(1);s.interromper('EMERGENCIA');return 3,Mock()
            r=executar(registros,tmp,cancelar=s.is_set,consultar=consultar)
            self.assertEqual(len(chamadas),1);self.assertEqual(r['pesquisados'],0)
            self.assertEqual(p.ler_registro(r['registro_individual'])[1][registros[0]['processo']]['valores'][0],'INTERROMPIDO')


if __name__=='__main__':unittest.main(verbosity=2)
