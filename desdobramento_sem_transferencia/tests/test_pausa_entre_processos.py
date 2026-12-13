"""Pausa no motor de desdobramento sem alterar o resultado anterior."""
import copy
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import Mock,patch
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from controle_execucao import SinalExecucao
import desbloqueio as d
import motor as m
P1='1500000-00.2026.8.26.0090';P2='1500001-00.2026.8.26.0090'


def registro(p,n):
    return dict(linha=n,processo=p,observacao='',resultado='Pronto para consultar',estado='PENDENTE',ordens=[],pdf='',pdfs=[],data_hora='')


class PausaDesdobramento(unittest.TestCase):
    def verificar(self,aguardando=False,financeiro=True):
        sinal=SinalExecucao();sinal.iniciar([(P1,P1),(P2,P2)])
        registros=[registro(P1,2),registro(P2,3)];eventos=[];page=Mock()
        def consultar(*args):sinal.pedir_pausa();return []
        ordens=[dict(protocolo='20260000000001',situacao='Aguardando resposta')] if aguardando else []
        patches=[patch.object(m,'preparar_pagina'),patch.object(m,'consultar',side_effect=consultar),
                 patch.object(m,'coletar_ordens',return_value=ordens),patch.object(m,'conferir_periodo_ordens'),
                 patch.object(m,'recuperar'),patch.object(m,'limpar')]
        for p in patches:p.start()
        try:
            with tempfile.TemporaryDirectory() as tmp:
                kwargs=dict(periodo=('',''),cancelar=sinal.is_set,evento=lambda t,v:eventos.append((t,copy.deepcopy(v))))
                if financeiro:
                    retorno=d.executar_com_pagina(page,registros,tmp,estado_base=Path(tmp)/'diario',desbloquear=False,exportar_resultado=True,encaminhar_aprovacao=True,**kwargs)
                else:retorno=m.executar_com_pagina(page,registros,tmp,**kwargs)
                linhas=[v for k,v in eventos if k=='linhas'][-1]
                self.assertEqual(retorno['pesquisados'],1)
                self.assertEqual(linhas[0]['estado'],'AGUARDANDO' if aguardando else 'SEM ORDENS')
                self.assertEqual(linhas[1]['estado'],'PENDENTE')
                self.assertEqual(sinal.finalizar(False),'PAUSADO')
        finally:
            for p in reversed(patches):p.stop()

    def test_integrado_preserva_sem_ordens(self):self.verificar()
    def test_integrado_preserva_pendencia_do_anterior(self):self.verificar(aguardando=True)
    def test_resultado_avulso_preserva_sem_ordens(self):self.verificar(financeiro=False)
    def test_resultado_avulso_preserva_pendencia_do_anterior(self):self.verificar(aguardando=True,financeiro=False)


if __name__=='__main__':unittest.main(verbosity=2)
