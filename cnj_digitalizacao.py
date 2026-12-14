"""Confere CNJ dividido em campos vizinhos, sem aceitar apenas seu prefixo."""
import re


def encontrar_campos(campos, numero):
    esperado = re.sub(r'\D', '', str(numero))
    if len(esperado) != 20:
        return []
    for campo in campos:
        linha = sorted((c for c in campos if abs(c[1]-campo[1]) <= 8), key=lambda c:c[0])
        for inicio in range(len(linha)):
            juntos = ''
            for fim,outro in enumerate(linha[inicio:inicio+4],inicio+1):
                valor = re.sub(r'\D', '', str(outro[2]))
                if not valor:
                    break
                juntos += valor
                if juntos == esperado:
                    return linha[inicio:fim]
                if not esperado.startswith(juntos):
                    break
    return []


def confere_campos(campos, numero):
    return bool(encontrar_campos(campos, numero))
