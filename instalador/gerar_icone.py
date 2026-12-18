"""Converte o PNG original, sem sobrescrevê-lo nem redesenhar a imagem."""
from pathlib import Path
from PIL import Image
import struct
TAMANHOS=(16,24,32,48,64,128,256)
def gerar(raiz=None,nome="robo_sisbajud"):
    raiz=Path(raiz or Path(__file__).resolve().parents[1]);p=raiz/'recursos'/(nome+'.png')
    if nome=='robo_sisbajud_barras':
        blobs=[]
        for n in TAMANHOS:
            arquivo=raiz/'recursos'/'icones_barras'/f'carinha_{n}.png'
            with Image.open(arquivo) as im:
                assert im.size==(n,n) and im.convert('RGBA').getchannel('A').getextrema()==(0,255)
            blobs.append(arquivo.read_bytes())
        offset=6+16*len(TAMANHOS);entradas=[]
        for n,blob in zip(TAMANHOS,blobs):
            entradas.append(struct.pack('<BBBBHHII',n if n<256 else 0,n if n<256 else 0,0,0,1,32,len(blob),offset));offset+=len(blob)
        raw=struct.pack('<HHH',0,1,len(TAMANHOS))+b''.join(entradas)+b''.join(blobs)
        destino=p.with_suffix('.ico');destino.write_bytes(raw)
        p.with_name('robo_sisbajud_barras_vetorial.ico').write_bytes(raw)
        return destino
    with Image.open(p) as im:
        if im.width!=im.height:raise ValueError('O ícone deve preservar a proporção quadrada do PNG original.')
        rgba=im.convert('RGBA')
        if rgba.getchannel('A').getextrema()[0]!=0:raise ValueError('PNG sem fundo transparente.')
        destino=p.with_suffix('.ico');rgba.save(destino,format='ICO',sizes=[(n,n) for n in TAMANHOS])
    with Image.open(destino) as ico:assert ico.ico.sizes()=={(n,n) for n in TAMANHOS}
    return destino
if __name__=='__main__':
    print(gerar());print(gerar(nome='robo_sisbajud_barras'))
