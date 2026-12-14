"""Confere CNJ dividido em campos vizinhos, sem aceitar apenas seu prefixo."""
import re


def confere_campos(campos, numero):
    esperado = re.sub(r'\D', '', str(numero))
    if len(esperado) != 20:
        return False
    for campo in campos:
        linha = sorted((c for c in campos if abs(c[1]-campo[1]) <= 8), key=lambda c:c[0])
        for inicio in range(len(linha)):
            juntos = ''
            for outro in linha[inicio:inicio+4]:
                valor = re.sub(r'\D', '', str(outro[2]))
                if not valor:
                    break
                juntos += valor
                if juntos == esperado:
                    return True
                if not esperado.startswith(juntos):
                    break
    return False
