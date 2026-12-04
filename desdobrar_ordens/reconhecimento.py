"""Reconhecimento visual sem tratar fundo claro como botão ou texto."""
import unicodedata


def encontrar_imagem(tela, referencia, origem=(0,0)):
    import cv2
    import numpy as np
    tela=np.asarray(tela.convert('RGB'))
    ref=np.asarray(referencia.convert('RGB'))
    h,w=ref.shape[:2]
    if h>tela.shape[0] or w>tela.shape[1]: return []
    cinza=cv2.cvtColor(ref,cv2.COLOR_RGB2GRAY)
    if float(cinza.std())<2:
        raise ValueError('A referência contém só fundo ou pouco contraste. Recapture incluindo o texto ou ícone.')
    # SQDIFF isolado aceita regiões quase brancas quando o texto é esparso.
    # CCOEFF exige que a estrutura de letras/ícone também corresponda.
    estrutura=cv2.matchTemplate(cv2.cvtColor(tela,cv2.COLOR_RGB2GRAY),cinza,cv2.TM_CCOEFF_NORMED)
    diferenca=cv2.matchTemplate(tela,ref,cv2.TM_SQDIFF_NORMED)
    mapa=np.where(np.isfinite(estrutura)&(estrutura>=.88)&(diferenca<=.06),estrutura,-1).astype('float32')
    pontos=[]
    while True:
        _,melhor,_,p=cv2.minMaxLoc(mapa)
        if melhor<.88: break
        x,y=p
        pontos.append((int(origem[0]+x+w//2),int(origem[1]+y+h//2)))
        if len(pontos)>8: break
        # Suprimir variações do mesmo encaixe; manter dois controles distintos.
        mapa[max(0,y-h//2):min(mapa.shape[0],y+h//2+1),max(0,x-w//2):min(mapa.shape[1],x+w//2+1)]=-1
    return pontos


def normalizar(texto):
    return ''.join(c for c in unicodedata.normalize('NFKD',texto.casefold()) if not unicodedata.combining(c)).strip(' :\t\n')


def encontrar_texto(linhas, frase):
    """Somente frase completa, com caixas do OCR; não clicar por posição presumida."""
    esperado=normalizar(frase).split(); encontrados=[]
    for linha in linhas:
        palavras=linha.get('words') or []
        for inicio in range(len(palavras)-len(esperado)+1):
            grupo=palavras[inicio:inicio+len(esperado)]
            if [normalizar(p['text']) for p in grupo]!=esperado: continue
            x=min(p['left'] for p in grupo); y=min(p['top'] for p in grupo)
            direita=max(p['left']+p['width'] for p in grupo)
            baixo=max(p['top']+p['height'] for p in grupo)
            ponto=(int((x+direita)/2),int((y+baixo)/2))
            if ponto not in encontrados: encontrados.append(ponto)
        if not palavras and normalizar(linha.get('text',''))==normalizar(frase):
            ponto=(int(linha['left']+linha['width']/2),int(linha['top']+linha['height']/2))
            if ponto not in encontrados: encontrados.append(ponto)
    return encontrados
