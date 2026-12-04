"""Regressão do falso alvo em fundos claros e da alternativa textual da aba."""
import sys
import unittest
from pathlib import Path
from unittest.mock import Mock
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from PIL import Image,ImageDraw
from reconhecimento import encontrar_imagem,encontrar_texto
from motor import Motor

class Reconhecimento(unittest.TestCase):
    def referencia(self):
        ref=Image.new('RGB',(310,44),'white')
        ImageDraw.Draw(ref).text((20,16),'Busca por filtros de pesquisa',fill=(100,140,200))
        return ref
    def test_reproduz_fundo_branco_falsamente_aceito(self):
        import cv2
        import numpy as np
        ref=self.referencia(); branco=Image.new('RGB',(900,350),'white')
        antigo=cv2.matchTemplate(np.array(branco),np.array(ref),cv2.TM_SQDIFF_NORMED)
        self.assertLess(float(antigo.min()),.06,'A métrica antiga deve reproduzir a falha')
        self.assertEqual(encontrar_imagem(branco,ref),[])
    def test_aba_unica_no_fundo_claro(self):
        ref=self.referencia(); tela=Image.new('RGB',(1100,500),'white'); tela.paste(ref,(300,170))
        self.assertEqual(encontrar_imagem(tela,ref),[(455,192)])
    def test_duas_abas_reais_nao_escolhe_a_primeira(self):
        ref=self.referencia(); tela=Image.new('RGB',(1100,500),'white')
        tela.paste(ref,(20,30));tela.paste(ref,(600,250))
        self.assertEqual(set(encontrar_imagem(tela,ref)),{(175,52),(755,272)})
    def test_coordenadas_de_regiao(self):
        ref=self.referencia();tela=Image.new('RGB',(500,120),'white');tela.paste(ref,(50,30))
        self.assertEqual(encontrar_imagem(tela,ref,(200,100)),[(405,152)])
    def test_recorte_so_fundo_recusado(self):
        with self.assertRaises(ValueError): encontrar_imagem(Image.new('RGB',(900,400),'white'),Image.new('RGB',(100,20),'white'))
    def linhas(self):
        palavras=[]
        for i,texto in enumerate(('Busca','por','filtros','de','pesquisa')):
            palavras.append(dict(text=texto,left=100+i*50,top=160,width=45,height=15))
        return [dict(text='Busca por filtros de pesquisa',left=100,top=160,width=245,height=15,words=palavras)]
    def test_texto_exato_e_coordenadas(self):
        self.assertEqual(encontrar_texto(self.linhas(),'Busca por filtros de pesquisa'),[(222,167)])
        self.assertEqual(encontrar_texto(self.linhas(),'Consulta pelo número de protocolo'),[])
    def test_texto_duplicado_permanece_ambiguo(self):
        linhas=self.linhas();outra=dict(linhas[0]);outra['words']=[dict(p,left=p['left']+500) for p in linhas[0]['words']]
        self.assertEqual(len(encontrar_texto(linhas+[outra],'Busca por filtros de pesquisa')),2)
    def test_motor_resolve_ambiguidade_pelo_texto(self):
        m=Motor.__new__(Motor);m.alvos=Mock(return_value=[(100,100),(700,100)]);m.alvos_texto=Mock(return_value=[(222,167)]);m.log=Mock();m.esperar=Mock()
        self.assertEqual(m.localizar('filtros'),(222,167));m.alvos_texto.assert_called_once_with('filtros')
    def test_motor_nao_clica_texto_ambiguo(self):
        m=Motor.__new__(Motor);m.alvos=Mock(return_value=[(100,100),(700,100)]);m.alvos_texto=Mock(return_value=[(222,167),(722,167)]);m.log=Mock();m.esperar=Mock()
        with self.assertRaisesRegex(RuntimeError,'nenhum clique'):m.localizar('filtros')
    def test_outros_alvos_ambiguos_continuam_bloqueados(self):
        m=Motor.__new__(Motor);m.alvos=Mock(return_value=[(100,100),(700,100)]);m.alvos_texto=Mock();m.log=Mock();m.esperar=Mock()
        with self.assertRaisesRegex(RuntimeError,'Mais de um alvo'):m.localizar('exportar')
        m.alvos_texto.assert_not_called()

if __name__=='__main__':unittest.main(verbosity=2)
