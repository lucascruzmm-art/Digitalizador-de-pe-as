"""Persistência integrada com navegador substituído; sem consultas reais."""
import copy
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import unittest
from unittest.mock import Mock, patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import planilhas as plan
import persistencia as p
import servico
import sisbajud_core as core
from indice_interface import IndiceLinhas
from openpyxl import Workbook, load_workbook


def dados(n=45):
    return [plan.preparar_registro(f'{1500000+i}-00.2026.8.26.0090','01234567890',i+2) for i in range(n)]


def pagina():
    page=Mock();page.get_by_placeholder.return_value.input_value.return_value=''
    page.locator.return_value.first.locator.return_value.count.return_value=0
    return page


def executar(registros,pasta,*,consultar=None,evento=lambda *a:None,**kwargs):
    with patch.object(core,'_abrir_nova_minuta',return_value='https://sisbajud.cnj.jus.br/minuta'), \
         patch.object(core,'consultar',side_effect=consultar or (lambda *a:(3,Mock()))), \
         patch.object(core,'excluir'),patch.object(core,'_reiniciar_pesquisa'):
        return servico.executar_com_pagina(pagina(),registros,pasta,evento=evento,**kwargs)


def linhas_excel(path):
    w=load_workbook(path,read_only=True,data_only=True)
    try:return list(w.active.values)[1:]
    finally:w.close()


class Persistencia(unittest.TestCase):
    def test_resultados_recebidos_durante_snapshot_nao_sao_perdidos(self):
        with tempfile.TemporaryDirectory() as tmp:
            registros=dados(3);iniciou=threading.Event();liberar=threading.Event()
            store=p.Armazenamento(registros,registros,{},lambda *a:None,lambda *a:None,
                                 intervalo_processos=20,intervalo_segundos=.06)
            original=p.exportar_excel
            def exportar(path,rows):
                if threading.current_thread().name=='relatorios-relacionamento':
                    iniciou.set();liberar.wait(3)
                return original(path,rows)
            with patch.object(p,'exportar_excel',side_effect=exportar):
                store.iniciar(Path(tmp),{r['processo']:['PENDENTE','','',''] for r in registros},{r['processo']:r['documento'] for r in registros})
                store.registrar(registros[0]['processo'],['COM RELACIONAMENTO',3,'','agora'])
                try:
                    self.assertTrue(iniciou.wait(3))
                    for r in registros[1:]:store.registrar(r['processo'],['COM RELACIONAMENTO',3,'','agora'])
                finally:
                    liberar.set();store.finalizar('CONCLUIDO')
            self.assertEqual(len(p.ler_registro(store.caminho)[1]),3)
            self.assertTrue(all(r[2]=='COM RELACIONAMENTO' for r in linhas_excel(Path(tmp)/'RESULTADO_TOTAL.xlsx')))

    def test_45_resultados_usam_quatro_checkpoints_e_eventos_incrementais(self):
        with tempfile.TemporaryDirectory() as tmp:
            eventos=[];r=executar(dados(),tmp,evento=lambda k,v:eventos.append((k,copy.deepcopy(v))))
            self.assertEqual(r['pesquisados'],45);self.assertEqual(r['gravacoes_excel'],4)
            self.assertEqual(sum(k=='linhas' for k,v in eventos),2)
            self.assertEqual(sum(k=='linhas_alteradas' for k,v in eventos),45)
            self.assertTrue(all(len(v)==1 for k,v in eventos if k=='linhas_alteradas'))
            cabecalho,salvos=p.ler_registro(r['registro_individual'])
            self.assertEqual(len(salvos),45);self.assertEqual(len(linhas_excel(r['resultado_excel'])),45)
            self.assertFalse(r['relatorio_pendente']);self.assertEqual(cabecalho['assinatura'],p.assinatura(dados()))

    def test_temporizador_atualiza_excel_sem_nova_consulta(self):
        with tempfile.TemporaryDirectory() as tmp:
            registros=dados(2);folder=Path(tmp);timer=threading.Event()
            store=p.Armazenamento(registros,registros,{},lambda *a:None,lambda *a:None,
                                 intervalo_processos=20,intervalo_segundos=.06)
            original=p.exportar_excel
            def exportar(path,rows):
                original(path,rows)
                if threading.current_thread().name=='relatorios-relacionamento':timer.set()
            with patch.object(p,'exportar_excel',side_effect=exportar):
                store.iniciar(folder,{r['processo']:['PENDENTE','','',''] for r in registros},{r['processo']:r['documento'] for r in registros})
                store.registrar(registros[0]['processo'],['COM RELACIONAMENTO',3,'','agora'])
                try:self.assertTrue(timer.wait(3),'Timer não gravou o resultado durante a espera')
                finally:store.finalizar('INTERROMPIDO')
            self.assertEqual(linhas_excel(folder/'RESULTADO_TOTAL.xlsx')[0][2],'COM RELACIONAMENTO')

    def test_excel_ocupado_registra_25_e_mantem_continuidade(self):
        with tempfile.TemporaryDirectory() as tmp:
            exportar=p.exportar_excel
            def ocupado(path,rows):
                if Path(path).name=='RESULTADO_TOTAL.xlsx':raise PermissionError('Excel aberto no teste')
                return exportar(path,rows)
            with patch.object(p,'exportar_excel',side_effect=ocupado):r=executar(dados(25),tmp)
            self.assertEqual(r['pesquisados'],25);self.assertTrue(r['relatorio_pendente'])
            self.assertEqual(len(p.ler_registro(r['registro_individual'])[1]),25)
            recuperados=dados(25);info=p.recuperar_execucao(tmp,recuperados)
            self.assertIsNotNone(info);self.assertTrue(all(x['resultado']=='COM RELACIONAMENTO' for x in recuperados))
            retoma=executar(recuperados,tmp,historicos=[r['registro_individual']],consultar=lambda *a:self.fail('Não consultar sucesso recuperado'))
            self.assertEqual(retoma['pesquisados'],25);self.assertFalse(retoma['relatorio_pendente'])
            self.assertEqual(len(linhas_excel(retoma['resultado_excel'])),25)

    def test_erro_de_serializacao_excel_preserva_registro_e_continua(self):
        from openpyxl.utils.exceptions import IllegalCharacterError
        with tempfile.TemporaryDirectory() as tmp:
            exportar=p.exportar_excel
            def falhar(path,rows):
                if Path(path).name=='RESULTADO_TOTAL.xlsx':raise IllegalCharacterError('Caractere inválido fictício')
                return exportar(path,rows)
            with patch.object(p,'exportar_excel',side_effect=falhar):r=executar(dados(3),tmp)
            self.assertEqual(r['pesquisados'],3);self.assertTrue(r['relatorio_pendente'])
            self.assertEqual(len(p.ler_registro(r['registro_individual'])[1]),3)

    def test_controle_corrompido_alheio_nao_impede_recuperacao(self):
        with tempfile.TemporaryDirectory() as tmp:
            r=executar(dados(3),tmp,cancelar=lambda:True)
            alheio=Path(tmp)/'Execucao_999';alheio.mkdir();(alheio/p.METADADOS).write_text('{incompleto')
            self.assertIsNotNone(p.recuperar_execucao(tmp,dados(3)))

    def test_excel_desocupado_no_final_e_atualizado(self):
        with tempfile.TemporaryDirectory() as tmp:
            exportar=p.exportar_excel;tentativas=[]
            def ocupado_uma_vez(path,rows):
                if Path(path).name=='RESULTADO_TOTAL.xlsx':
                    tentativas.append(1)
                    if len(tentativas)<3:raise PermissionError('Teste de bloqueio transitório')
                return exportar(path,rows)
            with patch.object(p,'exportar_excel',side_effect=ocupado_uma_vez):r=executar(dados(25),tmp)
            self.assertFalse(r['relatorio_pendente'])
            self.assertTrue(all(x[2]=='COM RELACIONAMENTO' for x in linhas_excel(r['resultado_excel'])))

    def test_particao_sem_temporariamente_ocupada_e_tentada_novamente(self):
        with tempfile.TemporaryDirectory() as tmp:
            exportar=p.exportar_excel;tentativas=[]
            def ocupado(path,rows):
                if Path(path).name=='RESULTADO_SEM RELACIONAMENTO.xlsx':
                    tentativas.append(1)
                    if len(tentativas)<3:raise PermissionError('Entrada consultada ocupada no teste')
                return exportar(path,rows)
            with patch.object(p,'exportar_excel',side_effect=ocupado):r=executar(dados(25),tmp)
            self.assertEqual(r['pesquisados'],25);self.assertFalse(r['relatorio_pendente'])
            self.assertTrue((r['pasta']/'RESULTADO_SEM RELACIONAMENTO.xlsx').exists())

    def test_parada_com_7_resultados_fecha_relatorio_e_retomada_pula_sucessos(self):
        with tempfile.TemporaryDirectory() as tmp:
            eventos=[];numero={'n':0,'registrados':0}
            def consultar(*a):numero['n']+=1;return 3,Mock()
            def evento(k,v):
                eventos.append((k,copy.deepcopy(v)))
                if k=='linhas_alteradas':numero['registrados']+=1
            r=executar(dados(30),tmp,consultar=consultar,cancelar=lambda:numero['registrados']>=7,evento=evento)
            self.assertEqual(r['pesquisados'],7);self.assertEqual(r['motivo'],'INTERROMPIDO')
            self.assertEqual(sum(row[2]=='COM RELACIONAMENTO' for row in linhas_excel(r['resultado_excel'])),7)
            info=p.recuperar_execucao(tmp,dados(30));self.assertIsNotNone(info)
            consultas=[]
            r2=executar(dados(30),tmp,historicos=[r['resultado_geral_csv']],consultar=lambda *a:(consultas.append(1) or (3,Mock())))
            self.assertEqual(len(consultas),23);self.assertEqual(r2['pesquisados'],30)
            self.assertIsNone(p.recuperar_execucao(tmp,dados(30)))

    def test_ocorrencia_e_retomada_apenas_do_erro(self):
        with tempfile.TemporaryDirectory() as tmp:
            contador={'n':0};eventos=[]
            def consultar(*args):
                contador['n']+=1
                if contador['n']==3:raise core.DocumentoInvalido('CPF inválido fictício')
                return 3,Mock()
            r=executar(dados(5),tmp,consultar=consultar,evento=lambda k,v:eventos.append((k,copy.deepcopy(v))))
            self.assertEqual(r['pesquisados'],4)
            recuperados=dados(5);info=p.recuperar_execucao(tmp,recuperados)
            self.assertEqual(recuperados[2]['resultado'],'CPF/CNPJ INVÁLIDO');self.assertIsNotNone(info)
            consultas=[]
            r2=executar(recuperados,tmp,historicos=[r['registro_individual']],consultar=lambda *a:(consultas.append(1) or (3,Mock())))
            self.assertEqual(len(consultas),1);self.assertEqual(r2['pesquisados'],5)

    def test_historico_csv_sem_registro_continua_compativel(self):
        with tempfile.TemporaryDirectory() as tmp:
            registros=dados(2);arquivo=Path(tmp)/'antigo.csv'
            (Path(tmp)/p.REGISTRO).write_text('Registro alheio não deve substituir CSV escolhido explicitamente')
            core._csv_atomico(arquivo,['PROCESSO','STATUS','RELACIONAMENTOS','DETALHE','DATA_HORA','DOCUMENTO'],
                [[registros[0]['processo'],'COM RELACIONAMENTO',3,'','agora',registros[0]['documento']]])
            consultas=[]
            r=executar(registros,tmp,historicos=[arquivo],consultar=lambda *a:(consultas.append(1) or (3,Mock())))
            self.assertEqual(len(consultas),1);self.assertEqual(r['pesquisados'],2)

    def test_registro_recupera_a_ultima_linha_incompleta_mas_rejeita_corrupcao_no_meio(self):
        with tempfile.TemporaryDirectory() as tmp:
            r=executar(dados(3),tmp);arquivo=r['registro_individual'];original=arquivo.read_bytes()
            with arquivo.open('ab') as f:f.write(b'{"seq":4')
            self.assertEqual(len(p.ler_registro(arquivo)[1]),3)
            arquivo.write_bytes(original.replace(b'"seq": 2',b'"seq": 9'))
            with self.assertRaises(ValueError):p.ler_registro(arquivo)

    def test_entrada_modificada_nao_reaproveita_controle(self):
        with tempfile.TemporaryDirectory() as tmp:
            r=executar(dados(3),tmp,cancelar=lambda:True)
            alterados=dados(3);alterados[0]['documento']='98765432100'
            self.assertIsNone(p.recuperar_execucao(tmp,alterados))

    def test_nova_execucao_sem_historico_consulta_novamente(self):
        with tempfile.TemporaryDirectory() as tmp:
            r=executar(dados(3),tmp);consultas=[]
            r2=executar(dados(3),tmp,consultar=lambda *a:(consultas.append(1) or (3,Mock())))
            self.assertEqual(len(consultas),3);self.assertNotEqual(r['pasta'],r2['pasta'])

    def test_falha_do_registro_individual_interrompe_sem_continuar_sem_rastro(self):
        with tempfile.TemporaryDirectory() as tmp:
            with patch.object(p.Armazenamento,'registrar',side_effect=core.FalhaRegistro('Disco indisponível fictício')):
                r=executar(dados(3),tmp)
            self.assertIn('INTERROMPIDO',r['motivo']);self.assertEqual(r['pesquisados'],0)

    def test_queda_de_processo_recupera_7_resultados_fora_do_excel(self):
        with tempfile.TemporaryDirectory() as tmp:
            comando=[sys.executable,str(Path(__file__).resolve()),'--queda',tmp]
            ret=subprocess.run(comando,capture_output=True,text=True)
            self.assertEqual(ret.returncode,86,ret.stderr)
            pasta=Path(tmp)/'Execucao_001';rows=linhas_excel(pasta/'RESULTADO_TOTAL.xlsx')
            self.assertEqual(sum(r[2]=='COM RELACIONAMENTO' for r in rows),20)
            registros=dados(60);info=p.recuperar_execucao(tmp,registros)
            self.assertEqual(info['resultados'],27)
            self.assertEqual(sum(r['resultado']=='COM RELACIONAMENTO' for r in registros),27)
            consultas=[]
            r=executar(registros,tmp,historicos=[pasta/'RESULTADO_TOTAL.xlsx'],consultar=lambda *a:(consultas.append(1) or (3,Mock())))
            self.assertEqual(len(consultas),33);self.assertEqual(r['pesquisados'],60)
            self.assertEqual(len(p.ler_registro(r['registro_individual'])[1]),60)


class Indices(unittest.TestCase):
    def test_indices_contagens_duplicados_e_ocorrencias(self):
        rows=dados(5000);indice=IndiceLinhas(rows)
        for i,r in enumerate(list(rows)):
            novo=copy.deepcopy(r);novo['resultado']='COM RELACIONAMENTO' if i%2 else 'CPF/CNPJ INVÁLIDO'
            indice.aplicar([novo])
        self.assertEqual(indice.contagens['COM RELACIONAMENTO'],2500)
        self.assertEqual(indice.contagens['CPF/CNPJ INVÁLIDO'],2500)
        self.assertEqual(len(indice.sucessos),2500);self.assertEqual(len(indice.processos),5000)


if __name__=='__main__':
    if len(sys.argv)>1 and sys.argv[1]=='--queda':
        contador={'n':0}
        def evento(tipo,valor):
            if tipo=='linhas_alteradas':
                contador['n']+=1
                if contador['n']==27:os._exit(86)
        executar(dados(60),sys.argv[2],evento=evento)
        raise SystemExit('Não ocorreu a queda esperada')
    unittest.main(verbosity=2)
