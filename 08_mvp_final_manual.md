# AV04 - Documentação técnica e manual do usuário

Projeto Aplicado I - SENAI | Schulz S.A. | Revisão: 29/11/2026

Autores: Victor Gabriel Jaeger; Vinicius de Assis Mendes; Vinícius Itamar de Souza.

## 1. Abrir o programa

Extraia todo o ZIP e abra ABRIR_SCHULZ.bat. Alternativamente, execute dist/Schulz_Calibracao/Schulz_Calibracao.exe. Mantenha _internal junto ao EXE. O banco já está colocado ao lado do executável. Não é necessário preparar ambiente, instalar Python ou recompilar para usar esta distribuição.

## 2. Consultar e gerar PDF

Digite 1 no campo ID e clique Consultar. O ensaio contém 14 características: 8 aprovadas e 6 reprovadas; resultado global REPROVADO pela regra simplificada. Clique Gerar PDF e escolha um destino gravável. Feche e reabra o programa para consultar novamente o ID 1.

## 3. Importar outras fontes

Clique Selecionar planilha e confira campos e avisos. A planilha preenchida está em planilhas/Planilha do Software com a Calibração do Dispositivo (1)(1).xlsx. Ela já foi importada no banco incluído. A mensagem de arquivo já importado é uma proteção contra duplicidade; consulte o ID indicado. Modelos vazios são rejeitados. Nunca invente informações para preencher campos ausentes.

## 4. Arquitetura e persistência

![Arquitetura integrada](documentacao/fluxo_mvp.png)

A importação rejeitada não grava um ensaio parcial. A consulta e a emissão utilizam os registros persistidos no SQLite.

07_gerador_certificado.py utiliza Tecnico e Equipamento do nucleo_av03.py; Medicao e BancoDados da AV04 herdam o núcleo AV03. As tabelas tecnico, equipamento e medicao são complementadas por calibracao e leitura_calibracao. A origem é guardada como BLOB com hash SHA-256. SQL parametrizado, chaves estrangeiras, commit, rollback e fechamento de conexão protegem a carga.

O banco ativo é schulz_integrado.db ao lado do EXE. A cópia da raiz serve ao código-fonte e é independente. Os bancos anteriores foram preservados como histórico; não existe migração automática. Valores exatos e tolerâncias assinadas são preservados em JSON; as colunas REAL legadas servem a consultas. Email, setor, fabricante e modelo podem ser NULL quando ausentes. Não editar isoladamente tabelas nem aplicar o CRUD legado a ensaios AV04.

## 5. Leitura, saneamento e cálculo

Na aba Importação, B:G desde a linha 7 representam característica, nominal, tolerância superior, inferior, leitura 1 e leitura 2. Complemento fornece técnico B76, matrícula B77, código B40, descrição B41, unidade B56, solicitante B24 e data B72. No formato Registro MMC, a aba Report é lida desde a linha 14, colunas A:E, agrupando exatamente duas leituras compatíveis por característica.

Textos são normalizados e espaços excedentes removidos. Marcadores de ausência viram nulos; números inválidos são rejeitados, nunca substituídos por zero. Macros e fórmulas não são executadas. Datas são validadas. Divergências cadastrais e arquivos duplicados bloqueiam a gravação.

Média = (leitura 1 + leitura 2)/2. Erro = média - nominal. APROVADO quando tolerância inferior <= erro <= tolerância superior, inclusive limites. Se uma característica reprovar, o conjunto reprova. Decimal é usado no cálculo; seis casas decimais são mostradas no PDF. As fontes DejaVu Sans são incorporadas ao documento e distribuídas com sua licença.

## 6. Build e manutenção - somente para desenvolvimento

A distribuição inclui executável Windows, dependências em _internal, fontes incorporadas e banco de demonstração. O log evidencias/build_fontes_windows.log registra o build com sucesso.

Para futuras mudanças de código, no Windows: preparar_ambiente.bat, testar.bat e build_script.bat. O build usa PyInstaller onedir/windowed e inclui fontes por add-data. A saída é uma pasta exclusiva em LOCALAPPDATA/SchulzBuild, evitando reutilizar diretórios bloqueados no OneDrive. Distribua a pasta completa, nunca somente o EXE. Esses passos não são necessários para usar o pacote atual.

## 7. Testes e evidências

Os seis testes gerais e os dois de integração passaram após a correção das fontes. Cobrem higiene, números inválidos, limites, importação, MMC, modelo vazio, herança, tolerâncias assinadas, persistência, JOIN, chaves estrangeiras, duplicidade e rollback. Rejeições esperadas significam sucesso do teste. Os bancos foram verificados por integrity_check e foreign_key_check.

As capturas de importação, consulta e persistência documentam a evolução do MVP. A captura 08 registra os dois grupos de testes no Windows; o log build_fontes_windows.log identifica a compilação com fontes incorporadas. O arquivo evidencias/AV04_001_demonstrativo.pdf é o resultado atualizado enviado após o teste do usuário no Windows, também presente na pasta certificados da distribuição. Capturas anteriores são identificadas como registros funcionais de versões anteriores, sem atribuí-las ao novo binário.

## 8. Limitações e conclusão

O pacote integra interface, ETL, SQLite e emissão demonstrativa. O usuário executou o aplicativo no próprio Windows, consultou o ensaio e gerou o PDF atualizado. Os testes automatizados também foram reproduzidos em Linux. Não foi realizado teste isolado em Windows sem Python; isso delimita a evidência, sem constituir exigência de um segundo computador no roteiro.

O critério industrial Soma algébrica ainda precisa ser validado; incerteza expandida e fator k não são calculados. As datas de Importação!C3 e Complemento!B72 divergem e não há signatário. Não se declara conformidade metrológica industrial. As entregas AV01, AV02 e AV03 estão publicadas em seus respectivos repositórios. Os arquivos da AV04 estão publicados no repositório específico projeto-schulz-entrega-04.

## 9. Plano de testes executados

Cada caso abaixo foi aprovado na execução automatizada da auditoria de 28/11/2026. Aprovação do teste significa comportamento esperado, inclusive quando uma medição é REPROVADA ou uma entrada é rejeitada.

| Caso | Entrada/ação | Resultado esperado e obtido |
| --- | --- | --- |
| T01 Higiene | Espaços, tabulação, Não consta e 0,10 | Texto normalizado, nulo e Decimal 0.10 |
| T02 Inválidos | Vazio, NaN, infinito e #REF! | Rejeição por ValueError |
| T03 Limites | Nominal 10, tolerâncias -0.1/+0.1; valores 9.9, 10.1 e 10.11 | APROVADO, APROVADO, REPROVADO |
| T04 Importação | Planilha preenchida, repetição e emissão PDF | 14 medições, 6 reprovadas, duplicidade bloqueada e PDF criado |
| T05 MMC | Registro MMC | 14 características extraídas |
| T06 Modelo vazio | Dispositivo sem resultados | Rejeição por ausência de medições |
| T07 Herança | Limites assinados +0.1/+0.2; resultado 10.05 | Instância AV03; limite 10.1; REPROVADO |
| T08 Integração | Importar, reabrir banco, JOIN e conflito cadastral | Persistência de 14 registros; relações válidas; rollback sem inserção parcial |

Evidências: testes_av04.py, testes_integracao.py, evidencias/08_testes_integracao_windows.png e evidencias/auditoria_testes_28_11_2026.txt. A verificação automatizada do PDF confirma sua criação; a inspeção visual do PDF atualizado confirmou legibilidade, data 26/08/2026 e resumo 14/8/6.

## 10. Manual ilustrado

### 10.1 Iniciar

Extraia o ZIP antes de abrir ABRIR_SCHULZ.bat. A janela inicial permite selecionar uma planilha ou consultar um ID já existente.

![Tela inicial](evidencias/01_tela_inicial.png)

### 10.2 Selecionar e importar

Clique Selecionar planilha, abra a planilha preenchida na pasta planilhas, confira os dados e clique Importar. Anote o ID retornado. A imagem abaixo é registro funcional anterior à revisão visual. O arquivo de demonstração já está cadastrado; não precisa ser importado novamente.

![Importação](evidencias/02_importacao_executavel.png)

### 10.3 Consultar e verificar persistência

Digite 1 e clique Consultar. Confira as 14 características, 8 aprovadas e 6 reprovadas. Fechar e reabrir o programa não apaga o banco. A captura abaixo documenta a versão integrada anterior à correção das fontes do PDF.

![Consulta persistida](evidencias/12_persistencia_executavel_integrado.png)

### 10.4 Emitir e localizar o PDF

Com o ID preenchido, clique Gerar PDF e confirme o destino. A pasta inicial é dist/Schulz_Calibracao/certificados. O resultado atualizado da execução Windows está ilustrado abaixo. REPROVADO descreve o ensaio, não uma falha do programa.

![Certificado atualizado](documentacao/certificado_atual.png)

### 10.5 Mensagens comuns

Arquivo já importado: consulte o ID informado. ID inválido: informe um número positivo existente. Campo ausente: complete apenas com informação verificada. Modelo vazio: escolha a planilha preenchida. Erro de gravação: extraia o pacote em uma pasta com permissão de escrita. Preserve _internal junto ao executável.

## 11. Rastreabilidade metrológica e limites de aceitação

O modelo de certificado fornecido descreve média de duas medições. O algoritmo calcula média, erro (média menos nominal) e compara o erro às tolerâncias inferior e superior assinadas. A comparação usa Decimal sem arredondamento prévio; a apresentação utiliza seis casas. O resultado global reprova se qualquer característica reprovar.

A correspondência dos valores do ensaio com o modelo não demonstra, por si só, validação industrial da regra de decisão. O campo Soma algébrica precisa de interpretação confirmada. O modelo informa padrão MMC 500.011, procedimento ITL-0026 revisão 2, referência a 20 °C, incerteza 0,002 mm e k 2,23. Esses valores pertencem ao documento de referência e não foram aplicados automaticamente a outros ensaios. O modelo também possui campos genéricos XX/YY nas notas, que exigem conferência.

O PDF atual não calcula incerteza expandida nem emite aprovação de signatário. A divergência de datas entre Importação!C3 e Complemento!B72 permanece registrada. A data exibida corresponde à informação adotada no cadastro; não representa conciliação automática das duas fontes. Não se deve remover esses avisos para simular conformidade.

## 12. Conclusão e atendimento ao roteiro

O MVP implementa o ciclo interface, leitura e saneamento, objetos da AV03, persistência transacional, consulta JOIN e emissão PDF, com executável e evidências. Esta revisão completa diagrama, manual ilustrado e plano de testes. Permanece pendente a validação da fidelidade metrológica industrial. A solução deve ser apresentada como MVP acadêmico demonstrativo, sem afirmar atendimento integral antes dessa etapa.

## 13. Endereço da entrega

As entregas AV01, AV02 e AV03 estão publicadas em seus respectivos repositórios. Os arquivos da AV04 estão publicados no repositório específico projeto-schulz-entrega-04.

- AV01 — Engenharia de Requisitos: https://github.com/Vinicius-Souza-1/Engenharia-Requisitos-Schulz
- AV02 — Banco de Dados: https://github.com/Vinicius-Souza-1/projeto-schulz-entrega-02
- AV03 — MVP com Python e SQLite: https://github.com/Vinicius-Souza-1/projeto-schulz-entrega-03
- AV04 — MVP final: https://github.com/Vinicius-Souza-1/projeto-schulz-entrega-04
