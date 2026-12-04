"""Verificação gráfica com Tk real em display de teste (sem acessar o Sisbajud)."""
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import robo_desdobrar as app
from openpyxl import Workbook,load_workbook

def main():
    with tempfile.TemporaryDirectory() as tmp:
        rootdir=Path(tmp); app.PASTA=rootdir
        erros=[]; janela=app.Aplicativo(); janela.report_callback_exception=lambda *e:erros.append(e)
        try:
            entrada=rootdir/'entrada.xlsx'; wb=Workbook(); ws=wb.active
            ws.append(['Processo']); ws.append(['1506296-66.2022.8.26.0090']); ws.append(['1506296-67.2022.8.26.0090']); wb.save(entrada)
            with patch.object(app.filedialog,'askopenfilename',return_value=str(entrada)): janela.carregar()
            janela.update(); assert len(janela.tabela.get_children())==2
            janela.tabela.selection_set(('0','1')); assert len(janela.tabela.selection())==2
            janela.fila.put(('atual','0'))
            janela.fila.put(('classificado',dict(processo='1506296-66.2022.8.26.0090',status='PARCIAL',codigo='',resultado='')))
            janela.fila.put(('erro',('0','Teste: PDF não confirmado'))); janela.eventos(); janela.update()
            assert janela.dados['0']['status']=='PARCIAL'
            assert janela.dados['0']['resultado'].startswith('Erro!')
            assert (rootdir/'resultados/ultimo_lote.xlsx').exists()
            saida=rootdir/'exportado.xlsx'
            with patch.object(app.filedialog,'asksaveasfilename',return_value=str(saida)): janela.exportar()
            out=load_workbook(saida); assert out.active['B2'].value=='PARCIAL'; assert out.active['C2'].value is None; out.close()
            janela.calibrar(); janela.update()
            janelas=[c for c in janela.winfo_children() if isinstance(c,app.tk.Toplevel)]
            assert len(janelas)==1; janelas[0].destroy()
            janela.rodando=True
            for b in janela.botoes:b.state(['disabled'])
            janela.fila.put(('fim',1)); janela.eventos(); janela.update()
            assert not janela.rodando and all(not b.instate(['disabled']) for b in janela.botoes)
            for largura,altura in ((1366,768),(1280,720),(1000,680)):
                janela.geometry(f'{largura}x{altura}'); janela.update()
                assert janela.tabela.winfo_width()>500
            assert not erros,erros
            print('OK: Tk real, carga Excel, seleção múltipla, eventos, erro, classificação parcial preservada, exportação, calibração e três tamanhos.')
        finally: janela.destroy()

if __name__=='__main__':main()
