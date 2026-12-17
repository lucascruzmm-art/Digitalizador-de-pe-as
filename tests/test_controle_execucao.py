"""Controle de lote e preparação SAJ, sem acessar sistemas reais."""
import ast
from pathlib import Path
import re
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import Mock
BASE=Path(__file__).resolve().parents[1];sys.path.insert(0,str(BASE))
from controle_execucao import SinalExecucao,canto_emergencia

ALVOS=[('2','1500000-00.2026.8.26.0090'),('3','1500001-00.2026.8.26.0090'),('4','1500002-00.2026.8.26.0090')]


class Sinal(unittest.TestCase):
    def test_pausa_aguarda_limite_do_proximo_processo(self):
        s=SinalExecucao();s.iniciar(ALVOS);s.antes_processo(ALVOS[0][1])
        self.assertTrue(s.pedir_pausa());self.assertFalse(s.is_set())
        s.antes_processo(ALVOS[1][1]);self.assertTrue(s.is_set())
        self.assertEqual(s.processo_atual(),ALVOS[0])
        self.assertEqual(s.finalizar(False),'PAUSADO');self.assertEqual(s.pendentes(),tuple(ALVOS[1:]))

    def test_pausa_antes_do_primeiro_preserva_toda_lista(self):
        s=SinalExecucao();s.iniciar(ALVOS);s.pedir_pausa();s.antes_processo(ALVOS[0][1]);s.finalizar(False)
        self.assertEqual(s.pendentes(),tuple(ALVOS));self.assertIsNone(s.processo_atual())

    def test_emergencia_imediata_pausa_e_preserva_processo_atual(self):
        s=SinalExecucao();s.iniciar(ALVOS);s.antes_processo(ALVOS[1][1]);s.interromper('EMERGENCIA')
        self.assertTrue(s.is_set());self.assertEqual(s.finalizar(False),'PAUSADO')
        self.assertEqual(s.pendentes('repetir'),tuple(ALVOS[1:]));self.assertEqual(s.pendentes('proximo'),tuple(ALVOS[1:]))

    def test_emergencia_apos_confirmar_ultima_linha_nao_cria_pendencia(self):
        s=SinalExecucao();s.iniciar(ALVOS);s.antes_processo(ALVOS[-1][1]);s.interromper('EMERGENCIA')
        self.assertEqual(s.finalizar(True),'CONCLUIDO')

    def test_repeticao_de_emergencia_nao_gera_novos_eventos(self):
        s=SinalExecucao();s.iniciar(ALVOS)
        self.assertTrue(s.interromper('EMERGENCIA'));self.assertFalse(s.interromper('EMERGENCIA'))

    def test_pausa_solicitada_no_ultimo_processo_termina_lista(self):
        s=SinalExecucao();s.iniciar(ALVOS);s.antes_processo(ALVOS[-1][1]);s.pedir_pausa()
        self.assertEqual(s.finalizar(True),'CONCLUIDO')

    def test_erro_e_parada_nao_sao_conclusao(self):
        for motivo in ['MANUAL','EMERGENCIA','']:
            s=SinalExecucao();s.iniciar(ALVOS)
            if motivo:s.interromper(motivo)
            self.assertEqual(s.finalizar(False),'PAUSADO' if motivo=='EMERGENCIA' else 'INTERROMPIDO')

    def test_continuar_sem_processo_iniciado_nao_pula_primeiro(self):
        s=SinalExecucao();s.iniciar(ALVOS);s.interromper('EMERGENCIA');s.finalizar(False)
        self.assertEqual(s.pendentes('proximo'),tuple(ALVOS))

    def test_ultima_linha_proximo_nao_repete(self):
        s=SinalExecucao();s.iniciar(ALVOS);s.antes_processo(ALVOS[-1][1]);s.interromper();s.finalizar(False)
        self.assertEqual(s.pendentes('proximo'),())

    def test_canto_exato_e_area_pequena_sem_disparar_em_monitor_a_esquerda(self):
        for ponto in [(0,0),(1,1),(2,2)]:self.assertTrue(canto_emergencia(ponto))
        for ponto in [None,(-1,0),(0,-1),(3,0),(0,3),(500,0),(0,500)]:self.assertFalse(canto_emergencia(ponto))


class Preparacao(unittest.TestCase):
    def setUp(self):
        tree=ast.parse((BASE/'robosisbajud_integrado_5func_v1.PY').read_text())
        method=next(n for c in tree.body if isinstance(c,ast.ClassDef) for n in c.body if isinstance(n,ast.FunctionDef) and n.name=='preparar_tarefas_interface')
        self.principal=Mock();self.principal.digitos.side_effect=lambda v:re.sub(r'\D','',v)
        self.principal.ler_historico.return_value=set()
        ns={'principal':self.principal};exec(compile(ast.Module(body=[method],type_ignores=[]),'<preparacao>','exec'),ns)
        self.metodo=ns[method.name]
        self.app=SimpleNamespace(assinatura_conferencia=lambda a:'ok',conferencia='ok',lote_retomavel=None,
            tabela=Mock(),registros={'2':dict(processo=ALVOS[0][1],erro='',codigo='938'),
                                    '3':dict(processo=ALVOS[1][1],erro='',codigo='938')})

    def test_executar_selecao_aceita_mais_de_um_processo(self):
        self.app.tabela.selection.return_value=['2','3']
        tasks,_=self.metodo(self.app,False,False,('observacao',))
        self.assertEqual([i for i,r in tasks],['2','3'])

    def test_repeticao_explicita_limpa_checkpoints_so_do_processo_escolhido(self):
        self.app.lote_retomavel=SimpleNamespace(assinatura='ok',acoes=('juntada',),
            pendentes=lambda r:['3'],concluidas={'2':{'juntada'}},tentadas={'2':{'juntada'}},
            resumos={'2':{'juntada':{'feito':True}}})
        self.app._repetir_explicitos={'2'};self.app.ajustar_ids_continuacao=lambda ids,retomar:['2','3']
        self.principal.ler_historico.return_value={re.sub(r'\D','',ALVOS[0][1])}
        self.principal.messagebox.askyesno.side_effect=AssertionError('A escolha explícita já autoriza repetir')
        tasks,_=self.metodo(self.app,True,True,('juntada',))
        self.assertEqual(tasks[0][1]['_retomada_concluidas'],());self.assertEqual(tasks[0][1]['_retomada_resumos'],{})
        self.assertEqual(self.app.lote_retomavel.concluidas,{'2':{'juntada'}})

    def test_pausa_antes_de_repeticao_preserva_escolha_e_depois_dela_limpa(self):
        tree=ast.parse((BASE/'controle_execucao.py').read_text())
        metodo=next(n for n in ast.walk(tree) if isinstance(n,ast.FunctionDef) and n.name=='continuar_controle')
        ns={};exec(compile(ast.Module(body=[metodo],type_ignores=[]),'<continuar>','exec'),ns)
        for antes in [True,False]:
            with self.subTest(antes=antes):
                s=SinalExecucao();s.iniciar(ALVOS)
                if not antes:s.antes_processo(ALVOS[0][1])
                s.pedir_pausa();s.antes_processo(ALVOS[0 if antes else 1][1]);s.finalizar(False)
                app=SimpleNamespace(executando=False,parar=s,_repetir_explicitos={'2'},fechar_aviso_controle=Mock())
                app.iniciar=lambda *a,**kw:setattr(app,'executando',True)
                ns['continuar_controle'](app,'pausa')
                self.assertEqual(app._repetir_explicitos,{'2'} if antes else set())


class MotorSAJ(unittest.TestCase):
    def test_pausa_so_interrompe_antes_do_proximo_processo(self):
        tree=ast.parse((BASE/'robo_sisbajud_v9.py').read_text())
        metodo=next(n for c in tree.body if isinstance(c,ast.ClassDef) and c.name=='Motor' for n in c.body if isinstance(n,ast.FunctionDef) and n.name=='executar')
        class Parada(Exception):pass
        ns=dict(normalizar_acoes=lambda x:x,descrever_acoes=lambda x:'teste',ParadaSolicitada=Parada,gravar_historico=Mock(),NOMES_ACOES={})
        exec(compile(ast.Module(body=[metodo],type_ignores=[]),'<motor-saj>','exec'),ns)
        sinal=SinalExecucao();sinal.iniciar(ALVOS);eventos=[];consultas=[]
        def verificar():
            if sinal.is_set():raise Parada()
        def processo(r,a):consultas.append(r['processo']);sinal.pedir_pausa();return 'Concluído'
        fake=SimpleNamespace(parar=sinal,verificar=verificar,processo=processo,evento=lambda k,v:eventos.append((k,v)),log=Mock(),aguardar=Mock())
        ns['executar'](fake,[(i,dict(processo=p)) for i,p in ALVOS],(),False)
        self.assertEqual(consultas,[ALVOS[0][1]])
        self.assertEqual([v[0] for k,v in eventos if k=='linha' and v[1]=='Em execução'],['2'])
        self.assertEqual(sinal.finalizar(False),'PAUSADO')


if __name__=='__main__':unittest.main(verbosity=2)
