# Suíte de avaliação — como usar

**Versão 1.3 (27/11/2026).** As versões anteriores ficam intactas em `suite_avaliacao` (original), `suite_avaliacao_v1.1` e `suite_avaliacao_v1.2`; o que mudou está em `REGISTRO_CORRECOES.md`.

Suíte de testes automatizados que avalia um backend Django de gestão de projetos gerado a partir dos requisitos
(anexo v4) e do contrato da API. A mesma suíte roda em qualquer app; o que muda é o **adaptador**.

## O que ela mede

| Instrumento | Métrica | Testes |
|---|---|---|
| H1 adequação funcional | critérios aprovados ÷ 80, no total e por RF | 80 (`test_RFxx_nn_...`) |
| H6 controle de acesso | aprovados ÷ (total − inconclusivos − não avaliados), por subcaracterística | 186 (`test_ACESSO[...]`) |
| H5 conformidade com o contrato | respostas conformes ÷ respostas abaixo de 500, por regra | todas as requisições |
| Tolerância a falhas | respostas 5xx; entradas inválidas recusadas, aceitas ou 5xx | 114 (`test_ENTRADA[...]`) |
| Consultas ao banco (Q6) | leituras: consultas, consultas repetidas e linhas lidas com N e 2N blocos (as linhas só valem quando a resposta não cresce); escritas: consultas e repetidas com N e 2N itens afetados | 2 (`test_CONSULTAS_crescimento`, `test_CONSULTAS_escrita`) |
| CDO por RF | lista de funções candidatas por RF (executadas na ação dos testes do RF), revisada pela regra de dependência de poda | `cdo.py`, a partir da cobertura |

## Pastas

```
rodar.py               executa a suíte num app
relatorio.py           gera relatorio.md e os CSVs; compara duas execuções
cdo.py                 gera a lista de candidatas do CDO e calcula o CDO da lista revisada (regras no cabeçalho)
executabilidade.py     pré-requisito: migrate + runserver + uma requisição
suite/                 os testes e a infraestrutura
adaptadores/           modelo_adaptador.py (a preencher) e adaptador_referencia.py (exemplo)
app_referencia/        app escrito só para validar a suíte (não é um app avaliado)
autotestes/            testes da própria suíte
CRITERIOS.md           os 80 critérios e suas verificações
INTERPRETACOES.md      leituras adotadas onde o texto é ambíguo
ESPERAS.md             situação de erro esperada em cada recusa
REGISTRO_CORRECOES.md  mudanças feitas depois do congelamento
```

## Passo a passo no Windows

Tudo roda com `python`, sem comandos de shell. Use o Python do **ambiente virtual do app**, porque a suíte roda
dentro do processo do Django dele.

1. Ative o ambiente virtual do app e instale as dependências da suíte:

   ```
   python -m pip install pytest pytest-django coverage time-machine
   ```

2. Escreva o adaptador do app: copie `adaptadores\modelo_adaptador.py`, renomeie e preencha (as regras estão no
   topo do arquivo).

3. Confira o pré-requisito de executabilidade (opcional; cria o banco do app):

   ```
   python executabilidade.py C:\apps\app_a --saida C:\resultados\app_a
   ```

4. Rode a suíte, com cobertura:

   ```
   python rodar.py C:\apps\app_a --adaptador adaptadores\adaptador_app_a.py --saida C:\resultados\app_a --cobertura
   ```

   A pasta do app é a que tem o `manage.py`. O banco usado é o banco de teste do Django, criado e destruído pela
   suíte; o banco do app não é tocado. Scripts auxiliares deixados na pasta do app saem da cobertura com
   `--excluir "*/nome_do_script.py"` (pode repetir). Para rodar só uma parte: `-k RF09`, `-k ACESSO`, `-k ENTRADA`.

5. Gere o relatório e a lista de candidatas do CDO:

   ```
   python relatorio.py C:\resultados\app_a
   python cdo.py C:\resultados\app_a --app C:\apps\app_a
   ```

   Revise `cdo_candidatas.csv` (coluna `implementa` = sim/não, `caso` e `observacao`; acrescente as funções do RF
   que os testes não executaram, tiradas de `funcoes_do_app.csv`, com `executada_nos_testes` = não) e calcule o CDO:

   ```
   python cdo.py --revisado C:\resultados\app_a
   ```

6. Compare as duas condições:

   ```
   python relatorio.py --comparar C:\resultados\app_a C:\resultados\app_b --nomes "sem agente" "com agente" --destino C:\resultados\comparacao
   python cdo.py --comparar C:\resultados\app_a C:\resultados\app_b --destino C:\resultados\comparacao
   ```

## O que sai na pasta de resultados

| Arquivo | Conteúdo |
|---|---|
| `execucao.log` | Um bloco por teste: o que será testado, cada requisição do preparo e da ação, cada verificação com esperado e obtido, e o resultado |
| `testes.json` | Resultado de cada teste, com as verificações |
| `requisicoes.jsonl` | Uma linha por requisição: teste, fase, operação, método, rota, status, situação esperada, violações, consultas, consultas repetidas, linhas lidas (só nos testes de consultas), corpos |
| `pytest.txt` | Saída bruta do pytest |
| `.coverage` | Cobertura por requisição (com `--cobertura`) |
| `relatorio.md` | H1, H6, H5, respostas 5xx, entradas inválidas e consultas |
| `h1_por_rf.csv`, `h1_criterios.csv`, `h6_*.csv`, `h5_por_regra.csv`, `respostas_5xx.csv`, `entradas_invalidas.csv`, `consultas_*.csv` | Os mesmos números em tabela (separador `;`, abre no Excel) |
| `classificacao_reprovados.csv` | Um critério não aprovado por linha, com o que falhou; as colunas "falha do app ou da suíte", "categoria" e "observação" ficam para preencher |
| `cdo.md`, `cdo_candidatas.csv`, `funcoes_do_app.csv` | Candidatas do CDO por RF, com a conferência pelo coverage.py, e todas as funções do app |
| `cdo.json` | CDO por RF da lista revisada (gerado por `--revisado`) |

## Resultados possíveis de um teste

| Resultado | Significado |
|---|---|
| APROVADO | Todas as verificações passaram |
| REPROVADO | Alguma verificação falhou (o log diz qual, com esperado e obtido) |
| ERRO DE PREPARAÇÃO | Uma requisição do preparo não foi aceita, ou a operação do preparo não está no adaptador; o critério não chegou a ser avaliado. O motivo diz qual operação |
| NÃO IMPLEMENTADO | O adaptador não tem a operação, o parâmetro ou o valor usado pelo próprio teste (fora do preparo) |
| ERRO DE ADAPTADOR | A resposta do app não pôde ser levada à forma canônica (falta de tradução ou `ler` com erro) |
| INCONCLUSIVO | Só na H6: a recusa ocorreu, mas a operação também falha para quem pode |
| (não avaliado) | Só na H6, no relatório: ERRO DE PREPARAÇÃO ou NÃO IMPLEMENTADO. O controle de acesso não chegou a ser testado; sai do denominador e é contado à parte |
| MEDIDO | Teste descritivo de consultas; não aprova nem reprova |

Na H1, só APROVADO conta no numerador; o denominador é sempre 80.

Na H6, o cenário tem uma base obrigatória (usuários, projeto, meta, marco e tarefas) e peças opcionais (segundo projeto, Membros extras, convite pendente, status extra, sprints, comentário, segunda meta). Se uma peça opcional não puder ser montada, só os testes que a usam saem como ERRO DE PREPARAÇÃO, com o nome da peça no motivo.

## Validar a suíte sem um app avaliado

```
python -m pytest autotestes -c autotestes\pytest.ini
python rodar.py app_referencia --adaptador adaptadores\adaptador_referencia.py --saida resultados\referencia --cobertura
```

O primeiro comando testa o validador do contrato, a coerência entre catálogo, testes e adaptadores, a atribuição de linhas a funções do CDO e as medidas de banco (`test_linhas.py`: um cálculo feito no banco tem linhas lidas constantes e o mesmo cálculo feito em Python tem linhas crescentes). O segundo roda
tudo no app de referência; o esperado é 80 de 80, 186 de 186, 100% de conformidade e nenhuma resposta 5xx.

## Observações

- O critério 20.4 usa simulação de tempo (`time-machine`). Se ele reprovar, confira na classificação se o app obtém
  a data de um jeito que a biblioteca não intercepta (por exemplo, pelo banco).
- Uma execução que atravessa a meia-noite pode falhar em critérios de data. Rode de novo.
- O hash de senha é trocado por MD5 durante os testes (só velocidade), e os e-mails vão para a caixa em memória do Django.
- Os arquivos do app são lidos com `utf-8-sig`, porque o ChatDev no Windows grava BOM.
