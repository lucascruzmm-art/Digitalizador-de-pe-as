"""Métricas da execução SAJ, pausas e resumo comum aos relatórios."""
from datetime import datetime, timedelta
from pathlib import Path
import time


def duracao(segundos):
    if segundos is None:return '—'
    horas,resto=divmod(int(max(0,segundos)),3600)
    minutos,segundos=divmod(resto,60)
    return f'{horas:02d}:{minutos:02d}:{segundos:02d}'


class MetricasExecucao:
    def __init__(self):
        self.inicio=self.fim=self.primeiro_inicio=self.horario_inicio=self.termino_lote=None
        self.resultados={};self.acumulado=0.;self.estado='Não iniciada';self.final_normal=False

    def iniciar(self,agora,horario=None):
        self.inicio=self.primeiro_inicio=agora;self.fim=self.termino_lote=None
        self.horario_inicio=time.time() if horario is None else horario
        self.resultados.clear();self.acumulado=0.;self.estado='Em andamento';self.final_normal=False

    def retomar(self,agora):
        if self.inicio is None:self.iniciar(agora)
        elif self.fim is not None:
            self.acumulado+=max(0,self.fim-self.inicio)
            self.inicio=agora;self.fim=self.termino_lote=None
            self.estado='Em andamento';self.final_normal=False

    def registrar(self,tipo,dados,agora):
        if self.inicio is None:return
        if tipo=='linha' and self.fim is None:
            iid,texto=dados
            if texto.startswith('Concluído'):self.resultados[iid]='sucesso'
            elif texto.startswith('Erro'):self.resultados[iid]='erro'
            else:self.resultados.pop(iid,None)
        elif tipo=='fase' and str(dados).startswith('Execução encerrada:'):
            self.final_normal=True
        elif tipo=='pausa_saj':
            self.encerrar(agora,estado='Pausada — SAJ')
        elif tipo=='fim':
            motivo=(dados or {}).get('motivo','') if isinstance(dados,dict) else ''
            normal=self.final_normal and not motivo
            estado='Concluída' if normal else 'Pausada' if motivo=='PAUSA' else 'Interrompida — emergência' if motivo=='EMERGENCIA' else 'Pausada — SAJ' if motivo=='SAJ' or self.estado=='Pausada — SAJ' else 'Interrompida'
            self.encerrar(agora,estado=estado,concluido=normal)

    def encerrar(self,agora,estado=None,concluido=False):
        if self.inicio is not None and self.fim is None:self.fim=agora
        if estado is not None:self.estado=estado
        elif self.estado=='Em andamento':self.estado='Interrompida'
        if concluido:self.termino_lote=agora

    def valores(self,agora):
        segundos=0 if self.inicio is None else self.acumulado+max(0,(self.fim if self.fim is not None else agora)-self.inicio)
        sucessos=sum(v=='sucesso' for v in self.resultados.values())
        erros=sum(v=='erro' for v in self.resultados.values());finalizados=sucessos+erros
        return segundos,sucessos,erros,segundos/finalizados if finalizados else None

    def resumo(self,agora):
        liquido,sucessos,erros,media_liquida=self.valores(agora);n=sucessos+erros
        referencia=self.termino_lote if self.termino_lote is not None else agora
        total=0 if self.primeiro_inicio is None else max(0,referencia-self.primeiro_inicio)
        def horario(instante):
            return None if self.horario_inicio is None or instante is None else datetime.fromtimestamp(self.horario_inicio+instante-self.primeiro_inicio)
        return dict(inicio=horario(self.primeiro_inicio),fim=horario(self.termino_lote),referencia=horario(agora),
                    estado=self.estado,total=total,liquido=liquido,media_total=total/n if n else None,
                    media_liquida=media_liquida,finalizados=n,sucessos=sucessos,erros=erros)


def campos_resumo(resumo,acoes=()):
    return [('Situação da execução',resumo['estado']),('Data e hora de início',resumo['inicio']),
            ('Data e hora de término',resumo['fim']),('Data e hora de referência do relatório',resumo['referencia']),
            ('Tempo total decorrido',timedelta(seconds=resumo['total'])),
            ('Tempo médio total por processo',None if resumo['media_total'] is None else timedelta(seconds=resumo['media_total'])),
            ('Tempo líquido de execução',timedelta(seconds=resumo['liquido'])),
            ('Tempo médio líquido por processo',None if resumo['media_liquida'] is None else timedelta(seconds=resumo['media_liquida'])),
            ('Processos finalizados',resumo['finalizados']),('Finalizados com sucesso',resumo['sucessos']),
            ('Finalizados com erro',resumo['erros']),('Funções SAJ',' → '.join(acoes)),
            ('Base das médias','Linhas finalizadas nesta execução, incluindo erros e ausência de peças; exclui linhas interrompidas.'),
            ('Critério do tempo líquido','Exclui pausas e paradas. Inclui esperas normais do SAJ e recuperação automática.'),
            ('Término em relatório parcial','Em aberto enquanto a execução estiver pausada ou interrompida; o total usa a referência do relatório.')]


def exportar(caminho,cabecalhos,linhas,resumo,acoes=()):
    campos=campos_resumo(resumo,acoes)
    def texto(valor):
        if valor is None:return '—'
        if isinstance(valor,datetime):return valor.strftime('%d/%m/%Y %H:%M:%S')
        if isinstance(valor,timedelta):return duracao(valor.total_seconds())
        return str(valor)
    if Path(caminho).suffix.lower()=='.csv':
        import csv
        def seguro(valor):
            s=texto(valor)
            return "'"+s if s.lstrip().startswith(('=','+','-','@')) else s
        with open(caminho,'w',encoding='utf-8-sig',newline='') as arq:
            w=csv.writer(arq,delimiter=';');w.writerow(list(cabecalhos)+[nome for nome,_ in campos])
            for linha in linhas:w.writerow([seguro(v) for v in list(linha)+[valor for _,valor in campos]])
        return
    from openpyxl import Workbook
    from openpyxl.styles import Font,PatternFill,Alignment
    livro=Workbook();folha=livro.active;folha.title='Resultados'
    for numero,linha in enumerate([cabecalhos]+linhas,1):
        for coluna,valor in enumerate(linha,1):
            c=folha.cell(numero,coluna,str(valor));c.data_type='s';c.alignment=Alignment(vertical='top',wrap_text=True)
    for c in folha[1]:c.font=Font(bold=True,color='FFFFFF');c.fill=PatternFill('solid',fgColor='005A9E')
    for coluna,largura in {'A':18,'B':30,'C':38,'D':12,'E':100}.items():folha.column_dimensions[coluna].width=largura
    folha.freeze_panes='A2';folha.auto_filter.ref=folha.dimensions
    resumo_folha=livro.create_sheet('Resumo da execução');resumo_folha.append(['Informação','Valor'])
    for nome,valor in campos:
        resumo_folha.append([nome,valor if valor is not None else '—'])
        c=resumo_folha.cell(resumo_folha.max_row,2)
        if isinstance(valor,datetime):c.number_format='dd/mm/yyyy hh:mm:ss'
        elif isinstance(valor,timedelta):c.number_format='[h]:mm:ss'
        elif isinstance(valor,str) or valor is None:c.data_type='s'
        c.alignment=Alignment(vertical='top',wrap_text=True)
    for c in resumo_folha[1]:c.font=Font(bold=True,color='FFFFFF');c.fill=PatternFill('solid',fgColor='005A9E')
    resumo_folha.column_dimensions['A'].width=43;resumo_folha.column_dimensions['B'].width=105
    resumo_folha.freeze_panes='A2';livro.save(caminho);livro.close()
