"""Converte o PNG original, sem sobrescrevê-lo nem redesenhar a imagem."""
from pathlib import Path
from PIL import Image
TAMANHOS=(16,24,32,48,64,128,256)
def gerar(raiz=None,nome="robo_sisbajud"):
    raiz=Path(raiz or Path(__file__).resolve().parents[1]);p=raiz/'recursos'/(nome+'.png')
    with Image.open(p) as im:
        if im.width!=im.height:raise ValueError('O ícone deve preservar a proporção quadrada do PNG original.')
        rgba=im.convert('RGBA')
        if rgba.getchannel('A').getextrema()[0]!=0:raise ValueError('PNG sem fundo transparente.')
        destino=p.with_suffix('.ico');rgba.save(destino,format='ICO',sizes=[(n,n) for n in TAMANHOS])
    with Image.open(destino) as ico:assert ico.ico.sizes()=={(n,n) for n in TAMANHOS}
    return destino
if __name__=='__main__':
    print(gerar());print(gerar(nome='robo_sisbajud_barras'))
