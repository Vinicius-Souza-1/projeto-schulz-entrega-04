# Integração AV03-AV04

Tecnico e Equipamento são reutilizados de nucleo_av03.py. Medicao e BancoDados da AV04 herdam o núcleo anterior. A carga utiliza tecnico, equipamento e medicao, além de calibracao e leitura_calibracao para a origem e valores decimais exatos. A consulta usa JOIN. A transação garante commit, rollback e fechamento da conexão.

O banco ativo do EXE é dist/Schulz_Calibracao/schulz_integrado.db. A cópia da raiz pertence à execução do código-fonte e não é sincronizada automaticamente. Os bancos legados são históricos. Não usar operações legadas para alterar isoladamente medições AV04.

Veja 08_mvp_final_manual.md para diagrama, operação, testes e limites. Esta correção documental preserva o executável e os bancos existentes.
