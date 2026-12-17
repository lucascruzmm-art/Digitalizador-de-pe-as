"""Índices e contadores para atualizar apenas as linhas recebidas."""
from collections import Counter, defaultdict
try:from .planilhas import concluido
except ImportError:from planilhas import concluido

SUCESSOS = {'COM RELACIONAMENTO', 'SEM RELACIONAMENTO', 'NOME VALIDADO', 'NOME DIVERGENTE'}


class IndiceLinhas:
    def __init__(self, dados):
        self.dados = dados
        self.posicoes = {str(r['linha']):i for i,r in enumerate(dados)}
        self.por_processo = defaultdict(list)
        for i,r in enumerate(dados):self.por_processo[r['processo']].append(i)
        self.processos = {p:dados[indices[-1]] for p,indices in self.por_processo.items()}
        self.contagens = Counter(r['resultado'] for r in self.processos.values())
        self.validos = {r['processo'] for r in dados if r.get('apto_consulta',True)}
        self.sucessos = {p for p,r in self.processos.items() if concluido(r)}

    def aplicar(self, mudancas):
        afetados = {r['processo'] for r in mudancas}
        anteriores = {p:self.processos[p]['resultado'] for p in afetados}
        for r in mudancas:
            self.dados[self.posicoes[str(r['linha'])]] = r
        transicoes = []
        for p in afetados:
            row = self.dados[self.por_processo[p][-1]]
            antes = anteriores[p]; depois = row['resultado']
            self.processos[p] = row
            self.contagens[antes] -= 1; self.contagens[depois] += 1
            if concluido(row):self.sucessos.add(p)
            else:self.sucessos.discard(p)
            transicoes.append((p,antes,depois))
        return transicoes
