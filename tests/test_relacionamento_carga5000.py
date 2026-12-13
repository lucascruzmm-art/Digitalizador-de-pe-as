"""Carga do motor/serviço real com consultas substituídas e PDFs fictícios."""
def main():
    import copy,json,os,sys,tempfile,time
    from collections import Counter
    from pathlib import Path
    from unittest.mock import MagicMock,Mock,patch
    base=Path(__file__).resolve().parents[1]
    sys.path.insert(0,str(base/'relacionamento_bancario'))
    sys.path.insert(0,str(base/'relacionamento_bancario/tests'))
    import sisbajud_core as core
    import persistencia
    from test_persistencia import dados,pagina
    from test_fluxo_playwright import pdf_bytes
    import servico
    from openpyxl import load_workbook
    def run(out):
        rows=dados(5000);antes=copy.deepcopy(rows);page=pagina()
        contexto=MagicMock();contexto.__enter__.return_value.value=Mock()
        page.context.expect_page.return_value=contexto
        row=Mock();row.locator.return_value.count.return_value=1
        chamada={'n':0};eventos=Counter()
        def consultar(*args):
            i=chamada['n'];chamada['n']+=1;tipo=i%20
            if tipo==18:raise core.DocumentoInvalido('CPF inválido de teste')
            if tipo==19:raise core.DocumentoInexistente('CPF inexistente de teste')
            return (0 if tipo>=14 else 3),row
        def evento(tipo,valor):
            eventos[tipo]+=1
            if tipo=='linhas_alteradas':
                assert len(valor)==1
                if eventos[tipo]%500==0:print(str(eventos[tipo])+' resultados persistidos',flush=True)
        inicio=time.perf_counter()
        with patch.object(core,'_abrir_nova_minuta',return_value='https://sisbajud.cnj.jus.br/minuta'), \
             patch.object(core,'consultar',side_effect=consultar),patch.object(core,'excluir'), \
             patch.object(core,'_reiniciar_pesquisa'),patch.object(core,'obter_pdf_blob',return_value=pdf_bytes('012.345.678-90')):
            result=servico.executar_com_pagina(page,rows,out,evento=evento)
        elapsed=time.perf_counter()-inicio
        assert rows==antes,'A entrada original foi alterada'
        assert result['pesquisados']==4500 and result['com_relacionamento']==3500 and result['sem_relacionamento']==1000,result
        assert result['gravacoes_excel']==252,result['gravacoes_excel']
        assert not result['relatorio_pendente']
        header,log=persistencia.ler_registro(result['registro_individual'])
        assert len(log)==5000 and eventos['linhas_alteradas']==5000 and eventos['linhas']==2
        expected=Counter({'COM RELACIONAMENTO':3500,'SEM RELACIONAMENTO':1000,'CPF/CNPJ INVÁLIDO':250,'CPF/CNPJ INEXISTENTE':250})
        assert Counter(v['valores'][0] for v in log.values())==expected
        w=load_workbook(result['resultado_excel'],read_only=True,data_only=True)
        try:
            excel=list(w.active.values)[1:]
            assert len(excel)==5000 and Counter(r[2] for r in excel)==expected
            for original,exportada in zip(rows,excel):
                assert exportada==(original['processo'],original['documento_original'],log[original['processo']]['valores'][0])
        finally:w.close()
        assert len(list(result['pasta'].glob('*.pdf')))==1000
        recovered=dados(5000);info=persistencia.recuperar_execucao(out,recovered)
        assert info and info['resultados']==5000
        assert Counter(r['resultado'] for r in recovered)==expected
        report=dict(versao='1.3.67',processos=5000,consultas_substituidas=chamada['n'],segundos=elapsed,
                    distribuicao=dict(expected),gravacoes_excel=result['gravacoes_excel'],eventos=dict(eventos),
                    pdfs_ficticios_validados=1000,excel_log_e_recuperacao_identicos=True,
                    entrada_preservada=True,consultas_reais=False)
        (Path(out)/'VALIDACAO_CARGA5000.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
        print(json.dumps(report,ensure_ascii=False,indent=2),flush=True)
    if os.environ.get('ROBO_TEST_SAIDA'):
        out=Path(os.environ['ROBO_TEST_SAIDA']);out.mkdir(parents=True,exist_ok=True);run(out)
    else:
        with tempfile.TemporaryDirectory() as tmp:run(Path(tmp))

if __name__=='__main__':main()
