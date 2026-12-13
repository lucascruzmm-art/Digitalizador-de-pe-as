"""Planilhas reais: texto da observação separado da classificação da juntada."""
import importlib.machinery
import importlib.util
import tempfile
from pathlib import Path
from unittest.mock import Mock
from openpyxl import Workbook
base=Path(__file__).resolve().parents[1]
loader=importlib.machinery.SourceFileLoader('integrado1330_planilhas',str(base/'robosisbajud_integrado_5func_v1.PY'))
spec=importlib.util.spec_from_loader(loader.name,loader);m=importlib.util.module_from_spec(spec);loader.exec_module(m)
processo='1506296-66.2022.8.26.0090'
texto='  Observação com ação e acentos.\nSegunda linha: PARCIAL.  '
with tempfile.TemporaryDirectory() as pasta:
    p=Path(pasta); excel=p/'planilha.xlsx'; (p/(processo+'.pdf')).write_bytes(b'%PDF-1.4\n')
    def salvar(cabecalhos,valores):
        wb=Workbook();ws=wb.active;ws.append(cabecalhos);ws.append(valores);wb.save(excel)
    for cabecalho in ('Processo','número do processo'):
        salvar([cabecalho,'observação'],[processo,texto])
        r=m.ler_planilha(excel,acoes=('observacao',))[0]
        assert not r['erro'] and r['observacao']==texto and r['status']==texto
        avulso=m.observacao.ler_planilha(excel)[0]
        assert not avulso['erro'] and avulso['status']==texto
    salvar(['Processo','Status'],[processo,texto])
    assert m.ler_planilha(excel,acoes=('observacao',))[0]['observacao']==texto
    assert m.observacao.ler_planilha(excel)[0]['status']==texto
    salvar(['Processo','Status','Observação'],[processo,'SEM RELACIONAMENTO',texto])
    r=m.ler_planilha(excel,pasta,('juntada','observacao'))[0]
    assert not r['erro'] and r['codigo']=='938' and r['status']=='SEM RELACIONAMENTO' and r['observacao']==texto
    novo=m.aplicar_status(r,'PARCIAL',('juntada','observacao'))
    assert novo['status']=='PARCIAL' and novo['codigo']=='939' and novo['observacao']==texto
    app=object.__new__(m.AplicativoVersao11);app.pasta=Mock();app.pasta.get.return_value=pasta;app.registros={'x':r}
    editado=app.validar_registro_editado(dict(r,status='SEM RELACIONAMENTO'),('juntada','observacao'))
    assert not editado['erro'] and editado['observacao']==texto
    salvar(['Processo','Status','Observação'],[processo,'PARCIAL','   '])
    r=m.ler_planilha(excel,pasta,('juntada','observacao'))[0]
    assert r['erro']=='Observação vazia para mudar observação'
    assert m.aplicar_status(r,'INTEGRAL',('juntada','observacao'))['erro']=='Observação vazia para mudar observação'
    for cabecalho in ('Status','Observação'):
        for status,codigo in [('NEGATIVO','938'),(' negativo ','938'),('sem relacionamento','938'),('SEM RELACIONAMENTO','938'),('IRRISÓRIO','938'),('PARCIAL','939'),('INTEGRAL','939')]:
            salvar(['Processo',cabecalho],[processo,status])
            r=m.ler_planilha(excel,pasta,('juntada',))[0]
            assert not r['erro'] and r['codigo']==codigo,(cabecalho,status,r)
            alterado=m.aplicar_status(dict(r,status='PARCIAL',codigo='939'),status,('juntada',))
            assert not alterado['erro'] and alterado['codigo']==codigo
            revalidado=app.validar_registro_editado(alterado,('juntada',))
            assert not revalidado['erro'] and revalidado['codigo']==codigo
    salvar(['Processo','Status','Observação'],[processo,'NEGATIVO',texto])
    r=m.ler_planilha(excel,pasta,('juntada','observacao'))[0]
    assert not r['erro'] and r['codigo']=='938' and r['observacao']==texto
    assert m.aplicar_status(r,'NEGATIVO',('juntada','observacao'),codigo_manual='123')['codigo']=='123'
    salvar(['Processo','Status'],[processo,'CLASSIFICAÇÃO INVÁLIDA'])
    assert m.ler_planilha(excel,pasta,('juntada',))[0]['erro']=='Status inválido para Juntar PDF'
    salvar(['Processo','Observação'],[processo,'SEM RELACIONAMENTO'])
    assert m.ler_planilha(excel,pasta,('juntada','observacao'))[0]['codigo']=='938'
    salvar(['Processo','Observação'],[processo,''])
    assert m.observacao.ler_planilha(excel)[0]['erro']=='Observação vazia'
print('PASSOU: Status/Observação, NEGATIVO e SEM RELACIONAMENTO 938, demais códigos, edição/revalidação, código manual e texto próprio preservados.')
