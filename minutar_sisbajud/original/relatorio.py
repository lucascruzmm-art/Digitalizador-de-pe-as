"""Relatório local, independente da planilha de entrada."""
from datetime import datetime
from pathlib import Path
import os
from uuid import uuid4
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from planilha import digits

class Relatorio:
    def __init__(self, pasta=None):
        folder=Path(pasta) if pasta is not None else Path(__file__).resolve().parent/"Relatórios"
        folder.mkdir(parents=True,exist_ok=True)
        self.path=folder/("Relatorio_"+datetime.now().strftime("%Y-%m-%d_%H-%M-%S")+"_"+uuid4().hex[:8]+".xlsx")
        self.wb=Workbook()
        self.ws=self.wb.active
        self.ws.title="Resultados"
        self.ws.append(("Número do Processo","Resultado"))
        for cell in self.ws[1]:
            cell.font=Font(bold=True,color="FFFFFF")
            cell.fill=PatternFill("solid",fgColor="26354A")
        self.ws.column_dimensions["A"].width=33
        self.ws.column_dimensions["B"].width=30
        self.ws.freeze_panes="A2"
        self._save()

    def _save(self):
        self.ws.auto_filter.ref=self.ws.dimensions
        tmp=self.path.with_suffix(".tmp")
        try:
            self.wb.save(tmp)
            os.replace(tmp,self.path)
        finally:
            tmp.unlink(missing_ok=True)

    def registrar(self,processo,outcome,data=None):
        d=digits(processo)
        if len(d)!=20:
            raise ValueError("Relatório: número CNJ inválido.")
        cnj=f"{d[:7]}-{d[7:9]}.{d[9:13]}.{d[13]}.{d[14:16]}.{d[16:]}"
        if outcome=="nome_divergente":
            status="NOME DIVERGENTE"
        elif outcome=="certidao":
            status="SEM RELACIONAMENTO"
        elif outcome=="confirmacao_enviada":
            status="MINUTADO "+(data or datetime.now()).strftime("%d/%m")
        else:
            raise ValueError("Relatório: resultado desconhecido.")
        self.ws.append((cnj,status))
        self.ws.cell(self.ws.max_row,1).number_format="@"
        self._save()
        return status
