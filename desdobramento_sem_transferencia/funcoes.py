"""Escopo das três funções do desdobramento, independente do histórico."""
if __package__:from .apresentacao import categoria
else:from apresentacao import categoria


def decidir(valores,*,resultado,desbloquear,transferir):
 c=categoria(valores)
 if c=='INTEGRAL COM EXCESSO':return 'excesso'
 if c=='NEGATIVO':return 'negativo' if resultado else 'ignorar'
 if c=='IRRISÓRIO' and desbloquear:return 'desbloqueio'
 if c in ('PARCIAL','INTEGRAL') and transferir:return 'transferencia'
 return 'resultado' if resultado else 'ignorar'
