import importlib
import tempfile
import unittest
from pathlib import Path
from decimal import Decimal
m=importlib.import_module('07_gerador_certificado')
from nucleo_av03 import Tecnico, Equipamento, Medicao, BancoDados

class Integracao(unittest.TestCase):
    def test_heranca_e_limites_assinados(self):
        x=m.Medicao('Teste',10,'0.2','0.1','10.05','10.05')
        self.assertIsInstance(x,Medicao)
        self.assertEqual(x.status,'REPROVADO')
        self.assertEqual(x.limite_minimo,Decimal('10.1'))
        self.assertTrue(issubclass(m.BancoDados,BancoDados))

    def test_persistencia_join_e_rollback(self):
        p=next((Path(__file__).parent/'planilhas').glob('Planilha do Software*'))
        meta,rows,warnings=m.extrair(p)
        with tempfile.TemporaryDirectory() as d:
            db=m.BancoDados(Path(d)/'teste.db')
            cid=db.importar(p,meta,rows,warnings)
            # Consulta herdada da AV03 vê as medições importadas pela AV04.
            self.assertEqual(len(db.listar_medicoes()),14)
            cab,stored=m.BancoDados(Path(d)/'teste.db').consultar(cid)
            self.assertEqual(len(stored),14)
            self.assertEqual(sum(r['status']=='REPROVADO' for r in stored),6)
            self.assertEqual(stored[0]['primeira'],str(rows[0].primeira))
            with db.transacao() as c:
                self.assertEqual(c.execute('PRAGMA foreign_key_check').fetchall(),[])
                self.assertEqual(c.execute('SELECT email FROM tecnico').fetchone()[0],None)
            # Arquivo diferente + técnico novo + equipamento conflitante:
            # o técnico inserido deve ser desfeito junto com a transação.
            other=Path(d)/'outro.bin';other.write_bytes(b'origem para teste de rollback')
            bad=dict(meta,matricula='NOVA',tecnico='Teste',descricao='Conflito')
            with self.assertRaises(ValueError):db.importar(other,bad,rows,warnings)
            with db.transacao() as c:
                self.assertEqual(c.execute('SELECT COUNT(*) FROM tecnico').fetchone()[0],1)
                self.assertEqual(c.execute('SELECT COUNT(*) FROM calibracao').fetchone()[0],1)
            with self.assertRaises(ValueError):db.importar(p,meta,rows,warnings)

if __name__=='__main__':unittest.main(verbosity=2)
