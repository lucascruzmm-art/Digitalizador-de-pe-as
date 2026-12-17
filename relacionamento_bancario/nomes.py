"""Conferência sem minuta/protoclo; reaproveita a grade do Minutar."""
from minutar_sisbajud.grade import classify,read_tables,nome_normalizado

def conferir(page,documento,esperado):
    if not nome_normalizado(esperado):raise ValueError('Nome do executado ausente na planilha.')
    resultado,motivo=classify(read_tables(page),documento,esperado)
    if resultado is None:raise ValueError('Nome não identificado com segurança: '+motivo)
    observado=resultado['observado']
    status='NOME VALIDADO' if nome_normalizado(esperado)==nome_normalizado(observado) else 'NOME DIVERGENTE'
    return observado,status
