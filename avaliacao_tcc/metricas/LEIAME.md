# Métricas de código (H2a e H2b)

Scripts da seção 6 da metodologia. Rodam no Windows e no Linux com Python 3.11 ou mais novo. A instabilidade não tem dependências externas; a complexidade usa o complexipy, num commit fixo (ver abaixo).

## Arquivos

| Arquivo | O que faz |
|---|---|
| `escopo.py` | Define quais arquivos entram nas métricas. Ficam de fora migrations, settings, `manage.py`, testes, pastas de ambiente e os padrões extras de um arquivo `excluir`. Lê em `utf-8-sig`. |
| `instabilidade.py` | Calcula a proporção de dependências instáveis (H2a). |
| `complexidade.py` | Calcula a complexidade cognitiva por função (H2b). |
| `verificar.py` | Confere os scripts contra os projetos sintéticos. |
| `sinteticos/A_espelho_baseline/` | Mesmas pastas e mesmas linhas de import da baseline v1.1, com corpos vazios. |
| `sinteticos/B_casos_dificeis/` | Casos que a baseline não tem: namespace package, `TYPE_CHECKING`, import dentro de função e dentro de `try`, `from pacote import módulo`, `import *`, import relativo inválido, arquivo com BOM e CRLF, e arquivos fora do escopo. |
| `sinteticos/*/gabarito.json` | Resultado esperado, calculado à mão a partir dos imports antes de rodar o script. |
| `excluir_baseline_v1.1.txt` | Scripts auxiliares que os agentes deixaram na baseline. |
| `resultados/` | Saídas dos scripts. |

## Uso

```
python verificar.py
python instabilidade.py <raiz_do_app> --excluir excluir_baseline_v1.1.txt --saida resultados/instabilidade.json
```

A `<raiz_do_app>` é a pasta que contém o `manage.py`, por exemplo `WareHouse/session_.../code_workspace`.

## Origem do código e correções

O grafo de imports é uma cópia do `import_resolver.py` da etapa 2 do agente de retrieval, com três mudanças. As duas primeiras foram reveladas pelo sintético B.

1. **Arquivos com BOM.** O resolvedor original lia em `utf-8`. Com isso, o `ast` recusava os arquivos com BOM, e eles eram descartados em silêncio. O ChatDev no Windows grava BOM em todo arquivo que edita.
   - Na baseline, isso tirava do grafo `projects/models.py`, `services.py` e `views.py`.
   - O resultado caía de 31 para 20 dependências.
2. **Import relativo além do pacote de topo.** O original aceitava, por exemplo, `from ..ns import x` em `app/tasks.py` e criava uma aresta falsa. No Python esse import dá `ImportError`.
3. **Erros de sintaxe.** Um arquivo com erro de sintaxe passa a ser listado na saída, em vez de sumir.

## Adaptações em relação às definições originais (declarar na metodologia)

- **Por arquivo, não por pacote.** Martin (2003) e o Arcan definem a instabilidade sobre componentes ou pacotes. Na baseline seriam só 4 pacotes (`accounts`, `core`, `projects`, `config`), o que não daria uma medida útil.
- **Razão do sistema, sem limiar.** O Arcan considera o smell presente acima de 30% por componente; aqui se calcula uma única razão para o sistema inteiro.
- **Imports dentro de funções contam.** Na baseline, `projects/models.py` importa `projects/services.py` dentro de funções. Isso cria um ciclo `models` ↔ `services`, que é justamente a única dependência instável.
- **Referências por string não contam**, por exemplo `include('accounts.urls')` ou `INSTALLED_APPS`.

## Complexidade cognitiva (H2b): `complexidade.py`

- **Definição:** Campbell (2018), *Cognitive Complexity*, SonarSource.
- **Ferramenta:** complexipy compilado do commit `503a99fc0c7e63a72de0b9238fd9d454a7758c0f` (09/11/2026) do repositório `rohaquinlop/complexipy`.
  - Nesse commit passam os 116 casos de conformidade com o artigo (`TestPaperConformance`) e os 156 testes de `tests/main.py`.
  - A versão 8.3.0 do PyPI falha em 83 dos 116. Os desvios aparecem em ternárias dentro de argumentos, funções aninhadas, comprehensions com `if`, `else` de laços e de `try`, e operadores booleanos misturados.
  - **Não use a versão do PyPI.**
- **Instalação no Windows:**
  1. Instale o Rust em https://rustup.rs.
  2. Num ambiente virtual, rode:

     ```
     pip install "complexipy @ git+https://github.com/rohaquinlop/complexipy@503a99fc0c7e63a72de0b9238fd9d454a7758c0f"
     ```

     O pacote se identifica como 8.3.0 mesmo vindo do commit, então o número de versão não diferencia as duas.
- **Verificação da ferramenta:**
  1. Clone o repositório e faça checkout no mesmo commit.
  2. Copie a pasta `tests` para fora do repositório. Dentro dele, a pasta `complexipy/` do código-fonte esconde o pacote instalado.
  3. Rode `python -m pytest main.py -k TestPaperConformance`. Esperado: 116 aprovados.

## Resultados da baseline v1.1 (`resultados/`)

| Métrica | Valor |
|---|---|
| Arquivos no escopo | 24 |
| Dependências | 31 |
| Dependências instáveis | 1 (3,2%): `projects.models` (I = 0,25) → `projects.services` (I = 0,6) |
| Funções | 175 |
| Complexidade cognitiva: média, mediana e máximo | 2,9; 1; 51 (`core/exceptions.py: custom_exception_handler`) |

## CDO

O CDO (Q2, modularidade) não fica nesta pasta, porque depende da cobertura gravada pela suíte. Ele é feito pelo
`cdo.py` da suíte de avaliação (v1.3): o script gera a lista de funções candidatas por RF e calcula o CDO depois da
revisão da lista pela regra de dependência de poda (ver o LEIAME da suíte).
