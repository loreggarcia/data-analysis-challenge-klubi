# Painel Pedagógico | Desafio de Analytics Engineer da Klubi

Uma análise dos hábitos de estudo, do contexto dos estudantes e das notas na prova. O projeto reúne a exploração em Python e um painel em Streamlit para comparar faixas de estudo e recortes por trabalho de meio período. [Enunciado original do desafio](https://github.com/somosbro/data-analysis-challenge-klubi)

## Como executar

Use Python 3.11 ou posterior e execute os comandos na raiz do repositório. O projeto foi testado com Python 3.14. Em Linux ou macOS, crie o ambiente e instale as dependências.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r frontend/requirements.txt matplotlib
```

No PowerShell do Windows, use `.\.venv\Scripts\Activate.ps1` para ativar o ambiente.

Rode a análise exploratória da raiz do repositório.

```bash
python eda.py
```

O script imprime o diagnóstico e os resumos por faixa, trabalho, gênero e classificação de saúde mental. Os três gráficos gerados ficam em `resultados/`.

- [Matriz de correlação](resultados/correlacoes.png)
- [Dispersão de horas de estudo e nota](resultados/estudo_e_nota.png)
- [Boxplot por faixa de estudo](resultados/notas_por_faixa.png)

Para abrir o painel, execute o comando abaixo e acesse o endereço local exibido no terminal.

```bash
streamlit run frontend/painel.py
```

O filtro de trabalho de meio período atualiza os indicadores, o boxplot e a tabela do recorte. A seção de evidências apresenta os resultados da base completa.

## Base e decisões de análise

- A base tem 1.000 estudantes, 16 colunas, 1.000 IDs distintos, zero linhas duplicadas e zero células vazias. [CSV do desafio](habitos_e_desempenho_estudantil.csv)
- Na escolaridade dos pais, 91 registros (9,1%) trazem o valor literal `None`. A leitura com `keep_default_na=False` preserva esse rótulo como aparece no CSV. Seu significado depende da documentação da fonte.
- A variável `faixa_estudo` é derivada de `study_hours_per_day`. As faixas são menos de 2 h, de 2 h a menos de 4 h e 4 h ou mais. Os valores exatamente iguais a 2 h e a 4 h entram nas faixas que começam nesses limites.
- As notas observadas vão de 18,4 a 100. Há 48 estudantes (4,8%) no máximo registrado, o que limita a diferenciação das notas no topo da escala. Esses valores entram nos cálculos.

## Principais resultados

**Mais horas de estudo acompanham notas mais altas.** O tempo de estudo teve a maior correlação de Pearson com a nota entre as variáveis analisadas (`r = 0,825`).

| Estudo por dia | Estudantes | Nota mediana |
| --- | ---: | ---: |
| Menos de 2 h | 133 | 46,3 |
| De 2 h a menos de 4 h | 482 | 65,6 |
| 4 h ou mais | 385 | 83,5 |

- **Trabalho de meio período.** A mediana geral foi de 69,2 para quem trabalha (215 estudantes) e 70,6 para quem não trabalha (785). As medianas sobem com a faixa de estudo nos dois grupos. Dentro de uma mesma faixa, a maior diferença é de 1,95 ponto e a direção varia. A faixa abaixo de 2 h inclui 36 estudantes com trabalho.
- **Gênero.** As medianas diferiram em até 1,7 ponto. A categoria `Female` teve mediana de 70,7 (481 estudantes), `Male` de 70,2 (477) e `Other` de 69,0 (42).
- **Saúde mental.** A mediana subiu de 62,75 na classificação registrada 1 (102 estudantes) para 79,90 na classificação 10 (99), com aumento ao longo dos dez níveis. A correlação com a nota foi de 0,322, a segunda maior associação positiva entre as variáveis avaliadas.
- **Outros hábitos.** Tempo de Netflix (`r = −0,172`) e de redes sociais (`r = −0,167`) apresentaram associações lineares negativas fracas com a nota.

## Uso pedagógico e limites

Uma equipe de coordenação pedagógica pode usar o painel para decidir onde iniciar conversas sobre rotina de estudo e oferecer apoio. Um ponto de partida é a faixa abaixo de 2 h/dia, que reúne 13,3% da base e tem mediana de 46,3. O recorte por trabalho de meio período ajuda a contextualizar a rotina e a planejar horários de apoio compatíveis com as responsabilidades dos estudantes.

As relações são observacionais e descrevem os registros do desafio. A representatividade para outras turmas depende da origem e do método de coleta da base, que o enunciado não detalha. Para estimar o efeito de uma intervenção sobre as notas, seria preciso um desenho de avaliação específico.
