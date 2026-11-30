from pathlib import Path
from importlib import import_module
from tempfile import TemporaryDirectory
import unittest
m=import_module('07_gerador_certificado')
class Testes(unittest.TestCase):
    def test_higiene(self):
        self.assertEqual(m.limpar('  Diâmetro\t  µm '),'Diâmetro µm')
        self.assertIsNone(m.limpar('Não consta'))
        self.assertEqual(m.numero('0,10'),m.Decimal('0.10'))
    def test_invalidos(self):
        for v in [None,'','NaN','Infinity','#REF!']:
            with self.assertRaises(ValueError):m.numero(v)
    def test_limites(self):
        for valor,status in [('9.9','APROVADO'),('10.1','APROVADO'),('10.11','REPROVADO')]:
            self.assertEqual(m.Medicao('Teste',10,'.1','-.1',valor,valor).status,status)
    def test_importacao(self):
        f=next((Path(__file__).parent/'planilhas').glob('Planilha do Software*'))
        meta,rows,avisos=m.extrair(f)
        self.assertEqual(len(rows),14)
        self.assertEqual(sum(x.status=='REPROVADO' for x in rows),6)
        with TemporaryDirectory() as d:
            b=m.BancoDados(Path(d)/'teste.db');ident=b.importar(f,meta,rows,avisos)
            self.assertEqual(len(b.consultar(ident)[1]),14)
            with self.assertRaises(ValueError):b.importar(f,meta,rows,avisos)
            pdf=Path(d)/'teste.pdf';m.gerar_pdf(b,ident,pdf)
            self.assertTrue(pdf.read_bytes().startswith(b'%PDF'))
    def test_mmc(self):
        f=next((Path(__file__).parent/'planilhas').glob('Registro MMC*'))
        self.assertEqual(len(m.extrair(f)[1]),14)
    def test_modelo_vazio(self):
        f=next((Path(__file__).parent/'planilhas').glob('Dispositivo*'))
        with self.assertRaises(ValueError):m.extrair(f)
if __name__=='__main__':unittest.main(verbosity=2)
