# Projeto Schulz - AV04

Autores: Victor Gabriel Jaeger; Vinicius de Assis Mendes; Vinícius Itamar de Souza.

MVP Python com interface gráfica, ingestão de planilhas, saneamento, SQLite relacional e certificado PDF. Reutiliza o núcleo orientado a objetos da AV03.

## Uso
Extraia o pacote completo. Abra ABRIR_SCHULZ.bat ou dist/Schulz_Calibracao/Schulz_Calibracao.exe. Mantenha _internal junto ao EXE. Para a distribuição pronta não é necessário instalar Python. Consulte ID 1 para o ensaio com 14 características, 8 aprovadas e 6 reprovadas. Gerar PDF sugere dist/Schulz_Calibracao/certificados.

## Estrutura
07_gerador_certificado.py: interface, ETL e PDF. nucleo_av03.py: classes e persistência base. dist: distribuição Windows. planilhas: entradas. evidencias: capturas, logs e resultados. documentacao: diagrama e imagem do certificado. Relatorio_Entrega_04.pdf e 08_mvp_final_manual.md: documentação consolidada.

## Desenvolvimento e testes
No Windows, preparar_ambiente.bat instala requirements.txt no ambiente venv. testar.bat executa seis testes gerais e dois de integração. build_script.bat gera uma distribuição em LOCALAPPDATA/SchulzBuild. Esses passos são somente para desenvolvimento. Um novo build não copia automaticamente o banco de demonstração e as planilhas; preserve os dados existentes e distribua os recursos necessários.

## Limites e repositório
Os certificados usam a regra documentada de média e tolerâncias, com limitações de incerteza, datas e signatário. Consulte o manual e PENDENCIAS_ENTREGA.txt. O uso foi demonstrado no Windows do autor; não houve teste isolado sem Python.

## Repositórios das entregas

As entregas AV01, AV02 e AV03 estão publicadas em seus respectivos repositórios. Os arquivos da AV04 estão publicados no repositório específico projeto-schulz-entrega-04.

- AV01 — Engenharia de Requisitos: https://github.com/Vinicius-Souza-1/Engenharia-Requisitos-Schulz
- AV02 — Banco de Dados: https://github.com/Vinicius-Souza-1/projeto-schulz-entrega-02
- AV03 — MVP com Python e SQLite: https://github.com/Vinicius-Souza-1/projeto-schulz-entrega-03
- AV04 — MVP final: https://github.com/Vinicius-Souza-1/projeto-schulz-entrega-04
