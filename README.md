# Painel Pedagógico | Desafio de Analytics Engineer da Klubi

Uma análise dos hábitos de estudo, do contexto dos estudantes e das notas na prova. O projeto reúne a análise em Python (`main.py`) e um painel em Streamlit que ajuda uma coordenação pedagógica a decidir quais grupos de estudantes priorizar. [Enunciado original do desafio](https://github.com/somosbro/data-analysis-challenge-klubi)

## Estrutura

| Caminho | Conteúdo |
| --- | --- |
| `main.py` | Exploração, diagnóstico de qualidade, variáveis derivadas, estatísticas e gráficos estáticos |
| `frontend/dados.py` | Leitura do CSV, faixas, filtros e resumos usados pelo `main.py` e pelo painel |
| `frontend/graficos.py` | Gráficos interativos do painel (Plotly) |
| `frontend/painel.py` | Painel em Streamlit |
| `resultados/` | Gráficos gerados pelo `main.py` |
| `habitos_e_desempenho_estudantil.csv` | Base do desafio |

## Como executar

Use Python 3.11 ou posterior e execute os comandos na raiz do repositório. O projeto foi testado com Python 3.14. Em Linux ou macOS, crie o ambiente e instale as dependências.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r frontend/requirements.txt
```

No PowerShell do Windows, use `.\.venv\Scripts\Activate.ps1` para ativar o ambiente.

Rode a análise da raiz do repositório.

```bash
python main.py
```

O script imprime o diagnóstico da base, a nota mediana por categoria, as correlações, os resumos por faixa de estudo, trabalho, gênero e saúde mental, um teste de permutação para o trabalho de meio período e o cruzamento entre faixa de estudo e saúde mental. Os três gráficos ficam em `resultados/`.

- [Matriz de correlação](resultados/correlacoes.png)
- [Dispersão de horas de estudo e nota](resultados/estudo_e_nota.png)
- [Boxplot por faixa de estudo](resultados/notas_por_faixa.png)

Para abrir o painel, execute o comando abaixo e acesse o endereço local exibido no terminal.

```bash
streamlit run frontend/painel.py
```

O painel abre com um resumo dos principais achados, que pode ser minimizado. O filtro de saúde mental atualiza os indicadores, o boxplot e a tabela do recorte. A seção de evidências mostra os resultados da base completa em abas: horas de estudo, hábitos, trabalho, saúde mental e gênero, e informações sobre os dados.

## Base e decisões de análise

- A base tem 1.000 estudantes, 16 colunas, 1.000 IDs distintos, zero linhas duplicadas e zero células vazias. [CSV do desafio](habitos_e_desempenho_estudantil.csv)
- Na escolaridade dos pais, 91 registros (9,1%) trazem o valor literal `None`. A leitura com `keep_default_na=False` preserva esse rótulo como aparece no CSV, porque ele pode significar "sem escolaridade" ou "não informado" e a fonte não esclarece. Essa variável não sustenta nenhuma conclusão do projeto.
- A variável `faixa_estudo` é derivada de `study_hours_per_day`. As faixas são menos de 2 h, de 2 h a menos de 4 h e 4 h ou mais. Os valores exatamente iguais a 2 h e a 4 h entram nas faixas que começam nesses limites.
- Para o filtro do painel, a autoavaliação de saúde mental (1 a 10) foi agrupada em baixa (1 a 3), média (4 a 7) e alta (8 a 10). Esse agrupamento é uma escolha da análise. A base não documenta o sentido da escala; adotamos 10 = melhor, coerente com a relação positiva com a nota.
- As notas observadas vão de 18,4 a 100. Há 48 estudantes (4,8%) no máximo registrado, o que limita a diferenciação das notas no topo da escala. Esses valores entram nos cálculos.
- As variáveis numéricas são comparadas com a nota pela correlação de Pearson. As categóricas são comparadas pela nota mediana de cada categoria.

## Principais resultados

**Mais horas de estudo acompanham notas mais altas.** O tempo de estudo teve a maior correlação de Pearson com a nota entre as variáveis analisadas (`r = 0,825`, relação forte).

| Estudo por dia | Estudantes | Nota mediana |
| --- | ---: | ---: |
| Menos de 2 h | 133 | 46,3 |
| De 2 h a menos de 4 h | 482 | 65,6 |
| 4 h ou mais | 385 | 83,5 |

- **Saúde mental.** Teve a segunda maior associação positiva (`r = 0,322`, moderada). A mediana subiu de 62,75 na classificação 1 (102 estudantes) para 79,90 na classificação 10 (99), com aumento ao longo dos dez níveis.
- **Saúde mental e tempo de estudo juntos.** Dentro de cada faixa de estudo, quem tem saúde mental alta (8 a 10) tem nota mediana de 9,6 a 14,4 pontos acima de quem tem saúde mental baixa (1 a 3). O grupo com menos de 2 h/dia e saúde mental baixa reúne 33 estudantes e tem a menor mediana (43,7).
- **Hábitos com associação fraca.** Netflix (`r = −0,172`) e redes sociais (`r = −0,167`) têm associação negativa fraca. Exercício (`0,160`), sono (`0,122`) e presença (`0,090`) têm associação positiva fraca ou muito fraca.
- **Trabalho de meio período.** A mediana geral foi de 69,2 para quem trabalha (215 estudantes) e 70,6 para quem não trabalha (785). Dentro de uma mesma faixa de estudo, a maior diferença é de 1,95 ponto e a direção varia. Um teste de permutação da diferença de medianas não indicou diferença além do acaso, nem na base toda (p = 0,31) nem em cada faixa (p entre 0,23 e 0,83). Ou seja, não encontramos associação entre trabalho e nota nesta base. A faixa abaixo de 2 h inclui apenas 36 estudantes com trabalho, o que limita a precisão nesse grupo.
- **Gênero.** As medianas diferiram em até 1,7 ponto: `Female` 70,7 (481 estudantes), `Male` 70,2 (477) e `Other` 69,0 (42).
- **Outras variáveis de contexto.** Atividade extracurricular (diferença de 0,3 ponto entre as medianas), qualidade da internet (2,1) e qualidade da dieta (3,6; menor mediana em `Poor`) variam pouco. Na escolaridade dos pais, a diferença chega a 4,9 pontos, mas sem ordem coerente: `Master` tem a menor mediana (66,8) e `Bachelor` a maior (71,7).

## Por que o filtro do painel é a saúde mental

O filtro precisava mudar o resultado quando se compara a mesma faixa de estudo, apontar uma ação possível e ter grupos de tamanho razoável. A saúde mental cumpre os três critérios: diferença de 9,6 a 14,4 pontos dentro das faixas, possibilidade de oferecer apoio emocional e cerca de 300 estudantes por nível. O trabalho de meio período e o gênero mudam a mediana em menos de 2 pontos, e os demais hábitos têm associação fraca. O estudo continua sendo o eixo principal: os gráficos e as tabelas do painel são organizados por faixa de estudo.

## Recomendações e uso pedagógico

O painel é voltado a uma coordenação pedagógica que precisa decidir por onde começar ações de apoio.

1. **Priorizar a rotina de estudo de quem estuda menos de 2 h/dia.** São 133 estudantes (13,3%, cerca de 1 em cada 8), com mediana de 46,3.
2. **Combinar apoio à rotina com apoio emocional no grupo mais crítico.** Os 33 estudantes que estudam menos de 2 h/dia e têm saúde mental baixa têm a menor mediana (43,7).
3. **Não tratar trabalho de meio período, gênero ou atividade extracurricular como fatores de risco.** Nesta base, eles não aparecem ligados a notas diferentes.

O painel trabalha com grupos agregados e não identifica estudantes.

## Limites

As relações são observacionais e descrevem os registros do desafio. Elas não mostram causa e efeito: notas baixas, por exemplo, também podem piorar a autoavaliação de saúde mental. A representatividade para outras turmas depende da origem e do método de coleta da base, que o enunciado não detalha. Para estimar o efeito de uma intervenção sobre as notas, seria preciso um desenho de avaliação específico.
