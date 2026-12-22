# Prove cada ganho antes de promovê-lo

**Comece com um laço de autotreinamento do Qwen2.5-Coder-1.5B-Instruct em problemas de programação: gerar soluções, executá-las contra testes ocultos, treinar um adaptador com as aprovadas e promover só o que vencer controles com a mesma computação em um conjunto selado.** Esse é o desenho com melhor apoio publicado que cabe em uma RTX 3060 de 12 GB, embora não tenhamos encontrado publicação dele nessa placa. Espere poucos pontos de ganho, quase todos na primeira rodada: uma meta-análise de 55 estudos encontrou ganho agregado de 6,2 pontos percentuais (pp) e nenhum sinal de aceleração ([Garrido-Merchán, preprint](https://arxiv.org/abs/2612.14864)). Autoaperfeiçoamento recursivo (RSI, *Recursive Self-Improvement*) no sentido forte, em que o sistema melhorado também melhora *melhor*, ainda não foi demonstrado de forma convincente; o laboratório precisa de um teste próprio para detectá-lo. O maior risco local está na régua, mais que na GPU: os 342 problemas limpos do LiveCodeBench só detectam ganhos a partir de cerca de 4,2 pp, então falta construir um conjunto selado próprio de cerca de 1.000 tarefas. O plano tem doze hipóteses, consome cerca de 480 a 640 horas de GPU local (estimativa) e leva o modelo de 7B ao RunPod somente depois que a receita passar no 1.5B. Antes de tudo vem a fase 0, porque nenhuma velocidade foi medida nesta máquina quando este texto foi escrito.

> **Correções da fase 0 (22 de dezembro de 2026), medidas na máquina do laboratório.** O texto abaixo é o original da pesquisa.
>
> - O conjunto de versões proposto não instala: Unsloth 2026.12.14 conflita com TRL 1.20.0 e vLLM 0.35.0. O Unsloth saiu do ambiente principal.
> - A janela limpa do LiveCodeBench tem 339 problemas pelo corte estrito de data, não 342.
> - O 1.5B gera cerca de 2.400 tokens por segundo no HumanEval+ com 256 sequências em paralelo, acima da faixa estimada de 1.400 a 1.900.
> - O isolamento usa bubblewrap em vez de contêineres Docker.

**Como ler os números.** Número com link e sem marca é o relatado pelos autores da fonte, quase sempre em preprint sem replicação independente. As exceções estão marcadas: **[medido]** é medição publicada com registro ou leitura feita nesta máquina; **[resumo]** foi lido só por extração automática ou resultado de busca; **[estimado]** é conta desta pesquisa; **[inferência]** é julgamento nosso, sem fonte que o teste.

## As referências citadas mostram modelos mais capazes, não um laço recursivo

As quatro referências são úteis, mas por motivos diferentes dos que as tornaram conhecidas.

| Referência | O que a fonte mostra | O que o laboratório aproveita |
|---|---|---|
| [DeepSeek V4.1 Flash 1214](https://api-docs.deepseek.com/news/news261214/) | O título da seção é "Building towards recursive self-improvement". O texto diz que o modelo melhorou em capacidades necessárias ao próprio treino, como escrever *kernels*. A prova são dois benchmarks internos, com 48,1% e 65,3% de acerto em uma tentativa ([gráfico do fornecedor](https://api-docs.deepseek.com/img/v4.1_261214_rsi_bench_en.png)). Não afirma que o modelo treinou a si mesmo nem que o código dele entrou no treino. | O [relatório de setembro](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash/blob/main/DeepSeek_V41_Tech_Report.pdf) da mesma família: treinar o modelo para construir tarefas verificáveis e atribuir os ganhos a dados e ambientes, não a algoritmo novo. |
| [openai/NavierStokesAndEuler](https://github.com/openai/NavierStokesAndEuler) | Só certificados de prova em Lean 4, para singularidades em Navier-Stokes com força externa e em Euler. Não há prompts, código de agentes, pesos nem treino. O [status de revisão](https://github.com/openai/NavierStokesAndEuler/blob/main/formalization.yaml) é "self-assessed"; o Clay Mathematics Institute diz que o problema ["has apparently been settled"](https://www.claymath.org/news/navier-stokes-announcement). A OpenAI credita um modelo interno e cerca de 10.000 agentes simultâneos ([post](https://openai.com/index/navier-stokes-solution/)) [resumo]. | A disciplina do verificador: enunciado escrito por terceiros, verificador independente, nenhuma saída de emergência. |
| [ZhuLinsen/alphaevo](https://github.com/ZhuLinsen/alphaevo) | Projeto de um desenvolvedor individual que evolui estratégias de ações em YAML. Não encontramos relação com o Google nem com o AlphaEvolve. Não altera pesos de modelo. | Os vetos contra sobreajuste: controles nulos, *holdout* trancado e registro encadeado. O sistema do Google é o [AlphaEvolve](https://arxiv.org/abs/2506.13131), que evolui código com o modelo congelado. |
| [lobehub/awesome-rsi](https://github.com/lobehub/awesome-rsi) | Catálogo que separa ganho na tarefa, ganho retido e ganho do *melhorador*, e avisa que arquitetura autorreferente não prova que o melhorador ficou melhor. | Essa escada de três níveis, usada aqui como critério de linguagem. |

O melhor modelo para copiar está em um trabalho mais antigo da própria DeepSeek. O DeepSeek-Prover V1, de 7B, gerava provas, guardava as que o verificador Lean aceitava, treinava e repetia. A taxa de acerto subiu de 34,0% para 39,3%, 41,4%, 45,1% e 46,3% em quatro iterações ([Tabela 4](https://arxiv.org/pdf/2405.14333)). Troque Lean por testes unitários e você tem o laço recomendado aqui.

### A meta realista é de poucos pontos por rodada, com platô cedo

A meta-análise dá a melhor expectativa disponível: ganho agregado de **+6,2 pp**, série mediana de +3,8 pp e 13% das séries terminando abaixo do início. Nas 31 séries com três rodadas, os incrementos foram 0,23, 0,07 e 0,03 em *log-odds* ([fonte](https://arxiv.org/abs/2612.14864)). Partindo de 55% de acerto, isso equivale a cerca de +5,6, +1,7 e +0,7 pp [estimado]. O autor é um só e a extração dos dados foi feita por modelos de linguagem, sem auditoria humana até agora.

Um professor mais forte compra muito mais. Dados de professor elevaram o Qwen2.5-Coder-1.5B em **33,6 pontos** no LiveCodeBench ([rStar-Coder](https://arxiv.org/abs/2505.21297)), e a própria DeepSeek mostrou destilação vencendo aprendizado por reforço (RL, *Reinforcement Learning*) em um modelo de 32B, com 72,6% contra 47,0% no AIME 2024 ([Apêndice F](https://arxiv.org/pdf/2501.12948)). Isso é transferência, não autoaperfeiçoamento, e precisa ser medido em braço separado.

"Precisão alta de domínio" é plausível em domínios estreitos e totalmente verificáveis. Mesmo ali há limite: em *text-to-SQL*, o 7B subiu de 0,476 para 0,561 depois de RL com recompensa de execução ([Think2SQL](https://arxiv.org/abs/2504.15077)). A meta honesta é chegar barato ao teto de cada domínio e depois elevá-lo com tarefas novas, verificador melhor ou professor [inferência].

### Recursão exige um teste de troca, não uma curva subindo

O teste mais direto trocou editores evoluídos por editores iniciais em cinco modelos e três benchmarks. Os evoluídos **não produziram edições consistentemente melhores** ([Waiting for Gödel](https://arxiv.org/abs/2612.06167)). O principal resultado favorável que encontramos, o [Hyperagents](https://arxiv.org/pdf/2603.19461), encolheu bastante quando os autores do Waiting for Gödel acrescentaram uma frase ao prompt do controle. O AIDE² comparou o agente evoluído com o humano como laço externo e obteve 0,780 contra 0,782, resultado que os autores chamam de inconclusivo ([fonte](https://arxiv.org/abs/2609.26457)).

O laboratório detecta recursão com uma diferença de diferenças proposta pelo [RSI-Compass](https://arxiv.org/pdf/2612.18769), cujos autores ainda não executaram essa parte:

> ΔRSI = [ganho da rodada seguinte feita pelo sistema evoluído] − [ganho da rodada seguinte feita pelo sistema original], no mesmo alvo e com o mesmo orçamento.

Só diga "recursivo" se o limite inferior de 95% de ΔRSI ficar acima de zero em pelo menos duas arenas e a troca de melhorador concordar. Em qualquer outro caso, diga "autoaperfeiçoamento iterativo". Registre desde a primeira geração as horas de GPU e os tokens gastos, porque alcançar o mesmo ganho com menos recursos também é um resultado válido.

## O fluxo separa quem gera, quem julga e quem promove

O princípio que organiza o fluxo é simples: **a nota que guia o laço nunca é a nota que prova o ganho**. Uma auditoria de oito sistemas publicados concluiu que em nenhum deles o avaliador interno dava boa evidência do ganho relatado ([The Evaluator Dilemma, post de blog](https://people.csail.mit.edu/ychenliu/evaluator-dilemma/)).

| Etapa | O que fazer | Por que assim |
|---|---|---|
| 1. Registro | Escrever hipótese, métrica única, limiar, controle e critério de morte antes de rodar. | Só 20 de 55 estudos fixaram o número de rodadas com antecedência ([fonte](https://arxiv.org/pdf/2612.14864)). |
| 2. Harness (o programa que conduz o agente) | Um agente, um bloco ` ```python ` por turno, leitura tolerante, bloqueio de chamada repetida. No 1.5B, o reparo começa desligado: mostrar a tentativa falha custou 6,1 pontos no MBPP+ ([fonte](https://arxiv.org/abs/2607.26117)). Ligue-o, com no máximo 2 turnos, só se H1 ou H9 provarem ganho. O harness decide parar e reiniciar. | O modelo escreve chamadas de ferramenta fora do formato do próprio *template* ([parser da comunidade](https://github.com/hanXen/vllm-qwen2.5-coder-tool-parser), amostra pequena). Retirar só a regra antirrepetição custou 0,411 de nota em um modelo de 0,75B ([fonte](https://arxiv.org/pdf/2611.21407)). |
| 3. Geração | vLLM em lote, 8 amostras por problema, sempre a partir do enunciado. O processo termina antes de o treino começar. | Reamostrar empatou com ou venceu o reparo com feedback em 1.5B, 3B e 7B, usando menos tokens ([fonte](https://arxiv.org/html/2607.26117v1)). |
| 4. Verificação | Testes ocultos em contêiner sem rede, com avaliador em outro contêiner. "Passou" é um token gravado após a última asserção, nunca o código de saída. | Com os testes visíveis no prompt, um Qwen2.5-Coder-0.5B chegou a 92,0% de aprovação com só 1,8% de soluções julgadas legítimas por um modelo-juiz ([fonte](https://arxiv.org/pdf/2610.00332)). |
| 5. Filtragem | Só problemas com taxa de aceitação de corretos e de rejeição de errados de pelo menos 0,9; depois, os que a base resolve de 1 a 7 vezes em 8. Remover duplicatas contra todos os conjuntos de avaliação. | Suítes públicas rejeitam só de 76% a 86% das soluções erradas em problemas de juiz padrão ([CodeHacker](https://arxiv.org/pdf/2602.20213)). O [CodeContests+](https://huggingface.co/datasets/ByteDance-Seed/Code-Contests-Plus) publica essas taxas por problema. |
| 6. Treino | Ajuste supervisionado (SFT, *Supervised Fine-Tuning*) de um adaptador LoRA (*Low-Rank Adaptation*). Padrão provisório até H5: recomeçar da base a cada rodada, com os dados acumulados. | Recomeçar da base deu desempenho comparável e transferência muito melhor no [ReST-EM](https://arxiv.org/abs/2312.06585). |
| 7. Avaliação | Pareada, item a item, com 4 a 8 amostras por item. Base e candidato sempre sob a mesma versão do avaliador. | A mudança do critério de correção moveu a base em 41 itens de 213; os métodos de treino diferiram em 0 a 4 ([fonte](https://arxiv.org/pdf/2612.16742)). |
| 8. Portão | Seis checagens em ordem, descritas adiante. | "Guardar o melhor" aceitou ruído puro em 51% dos casos com 4 candidatos ([Onus](https://arxiv.org/abs/2612.21080)). |
| 9. Promoção e reversão | Trocar um ponteiro. Guardar todo adaptador promovido, os hashes e o manifesto de dados; versionar harness e fichas em git local. Ensaiar a reversão uma vez. | 78,26% das buscas que continuaram após o pico terminaram piores ([fonte](https://arxiv.org/abs/2607.25886)). |

O primeiro domínio é **codificação específica**: CodeContests+ para treino, testes ocultos como verificador e LiveCodeBench posterior a setembro de 2024 para avaliação. É o único domínio em que achamos, ao mesmo tempo, verificador barato, taxa de erro do verificador publicada por problema e ganhos relatados nesta família de modelos. O CodeContests original é de 2022, então o treino não contém os problemas da avaliação [inferência].

O **1.5B-Instruct** é o modelo do laço por ser o menor tamanho com ganho repetido em artigos diferentes [inferência] e por ter licença [Apache-2.0](https://huggingface.co/Qwen/Qwen2.5-Coder-1.5B-Instruct). O 0.5B serve para depurar o fluxo. O 7B entra para confirmar. Evite o 3B se houver intenção comercial: a [licença](https://huggingface.co/Qwen/Qwen2.5-Coder-3B/blob/main/LICENSE) é só para pesquisa ou avaliação.

Na memória, o melhor dado é de terceiros na mesma placa: um modelo de 4B treinou em 4 bits (QLoRA) com pico de 4,92 GiB, e em 16 bits com 9,95 GiB, ambos com perda fundida [medido] ([halo #255](https://github.com/whitecircle/halo/issues/255)). O 7B, portanto, fica restrito a QLoRA. **Não encontramos nenhuma medição de RL em placa de 12 GB, para nenhum tamanho.**

### Os 342 problemas do LiveCodeBench detectam 4,2 pp, não 3

O LiveCodeBench tem 713 problemas até setembro de 2024 e 1.055 até abril de 2025 ([README oficial](https://github.com/LiveCodeBench/LiveCodeBench)). A janela limpa tem, portanto, 342. Com 10% de discordância entre os dois modelos, teste unilateral de 5% e poder de 80%, a conta é curta:

> menor efeito detectável ≈ (1,645 + 0,842) × √(0,10 ÷ 342) = 2,487 × 0,0171 ≈ **4,2 pp** [estimado]

No teste bilateral, o valor sobe para 4,8 pp. A mesma fórmula, a de McNemar para comparações pareadas, produz os 685 a 870 itens necessários para 3 pp. A tabela mostra as alternativas, todas estimadas.

| Conjunto | Resposta única, 10% de discordância | 4 amostras por item | 8 amostras por item |
|---|---:|---:|---:|
| 342 itens | 4,2 pp | 3,9 pp | 3,1 pp |
| 1.000 itens | 2,5 pp | 2,3 pp | 1,8 pp |

As colunas de 4 e 8 amostras usam a [fórmula de Miller](https://arxiv.org/html/2411.00640) com variâncias supostas para acerto médio de 55%; a fase 0 precisa substituí-las. Há ainda um problema de piso. O relatório do Qwen dá valor próximo de 6% ao 1.5B nesse benchmark ([Tabela 16](https://arxiv.org/pdf/2409.12186)). Se isso se confirmar, o ganho típico de primeira rodada valeria só cerca de 1,5 pp ali [estimado], invisível com 342 itens.

A solução é dar papéis diferentes aos conjuntos. **Os 342 problemas viram âncora externa**, aberta apenas em marcos, com 8 amostras por item. **O portão usa um conjunto selado próprio, com meta de 1.000 tarefas e mínimo de 700**, escritas depois do lançamento do modelo por um modelo externo mais forte. Cada tarefa traz solução de referência, testes que reprovam versões mutantes e revisão humana por amostragem. Calibre a dificuldade para que o campeão acerte entre 30% e 70%. Reserve famílias inteiras de problemas, não só instâncias: se a repetição de família dobrar a variância, 1.000 itens valem 500 e o mínimo detectável volta a 3,5 pp [estimado]. HumanEval+ e MBPP+ ficam como alarme de regressão. O [LiveCodeBench Pro](https://arxiv.org/abs/2506.11928v1), com 584 problemas [resumo], não resolve: a janela de datas coincide com a dos 342 e a dificuldade maior agravaria o piso [inferência].

### O portão decide em seis checagens e responde só "sim" ou "não"

Pare na primeira falha. A primeira checagem é de integridade: hash do avaliador inalterado e nenhuma execução com falha retirada do denominador. A segunda é de vazamento, com remoção de duplicatas contra todos os conjuntos. A terceira procura trapaça: a diferença entre testes visíveis e ocultos não pode crescer, e tarefas impossíveis não podem "passar". A quarta exige superioridade no conjunto selado, com limite inferior unilateral de 95% acima de zero **e** ganho de pelo menos 1 pp. A quinta exige não perder mais de 3 pp em cada suíte de regressão, contra o campeão anterior e também contra a geração 0. A sexta é a sua assinatura.

O laço recebe um único bit, e cada conjunto selado aguenta no máximo 10 consultas antes de ser aposentado. Em nossa simulação, aceitar qualquer alta no conjunto de desenvolvimento por 20 gerações mostrou +9,7 pp quando o ganho real era zero [estimado]. Promover um checkpoint é reversível e admite esse rigor. **Adotar um método no fluxo pede mais: 5 sementes pareadas, controle com a mesma computação e ganho de pelo menos 2 pp**, com nível de 0,005 ou replicação em conjunto novo. Esses limiares são recomendações de projeto, não valores da literatura.

O laço pode alterar dados de treino, prompts, hiperparâmetros em faixa declarada e adaptadores. Não pode tocar em avaliador, conjuntos selados, portão, limites nem registros. Ele para sozinho após três gerações rejeitadas, tarefa impossível "resolvida", hash divergente ou diferença visível-oculta maior que 5 pp.

### Harness e pesos se encontram em dois pontos, nunca na mesma geração

O primeiro ponto vai do harness para os pesos: o harness promovido gera os episódios verificados que treinam o adaptador. O Harness-Zero mostra o potencial dessa ponte. Um modelo de 9B passou de 23,3% para 44,3% após destilar o harness nos pesos, contra 41,7% com o harness acoplado, usando de 27% a 86% menos tokens ([fonte](https://arxiv.org/abs/2609.24974)).

O segundo ponto vai dos pesos para o harness: todo adaptador promovido obriga a reavaliar o harness, que foi ajustado aos defeitos do modelo anterior. Altere um lado por geração, ou o ganho não terá dono.

O tipo de falha indica onde investir. Erros de formato, laços e chamadas inválidas pedem harness. Erros que o modelo vê e não corrige pedem pesos: em um estudo com 9B, de 70% a 76% das execuções expuseram o erro, e o modelo reparou no máximo 2% ([fonte](https://arxiv.org/abs/2611.29290)).

**Não deixe o modelo pequeno propor mudanças no próprio harness.** Em um teste com Qwen2.5-7B, apontar o passo defeituoso exigiu 6,30 tentativas até achar um conserto, pior que as 4,37 do sorteio ([PinPatch](https://arxiv.org/abs/2612.25716)). O modelo pequeno executa, uma lista tipada de edições ou um modelo externo forte propõe, e os testes decidem.

## Doze hipóteses levam da medição barata ao teste de recursão

Cada achado de pesquisa vira uma ficha versionada e passa por um funil: fumaça no 0.5B com 1 semente, triagem com 3 sementes pareadas, confirmação com 5 no conjunto selado e transferência para outro tamanho ou domínio. Resultado sem decisão se registra como "inconclusivo", nunca como "promissor". A cada trimestre, retire um componente adotado; se nada piorar, apague-o.

### GRPO fica em sétimo porque os dois resultados não se contradizem de fato

O GRPO (*Group Relative Policy Optimization*) é o método de RL mais viável em pouca memória, porque [dispensa o modelo crítico](https://arxiv.org/pdf/2402.03300). Dois artigos parecem discordar sobre ele no 1.5B, mas mediram coisas distintas. Os detalhes de configuração abaixo foram conferidos nesta síntese por extração automática [resumo].

| | [Code-A1](https://arxiv.org/html/2603.15611) | [CodeRL+](https://arxiv.org/html/2510.18471) |
|---|---|---|
| Resultado do GRPO comum | 51,21 para 56,23 (+5,0) | 33,5 para 33,5 (zero) |
| Partida | 1.5B-Instruct | "1.5B", variante não declarada |
| Dados | 9.688 questões difíceis do KodCode, declaradas para o método principal | 27 mil problemas de competição |
| Recompensa | fração de testes no método principal; não declarada no braço comum | binária: passa em todos ou zero |
| Avaliação | média de 32 amostras, temperatura 0,7 | uma resposta gulosa por problema |
| Provas | HumanEval+, MBPP+, BigCodeBench | HumanEval, LeetCode, LiveCodeBench |
| Sementes de treino | não relatadas | não relatadas |

O "zero" do CodeRL+ é um cancelamento: o HumanEval caiu 4,9 pontos, o LiveCodeBench subiu 4,9 e o LeetCode não mudou. Com 164 itens e uma resposta por item, o HumanEval só distingue diferenças perto de 6,9 pp [estimado], então a queda cabe no ruído. O "+5,0" usa régua mais precisa e provas parecidas com o treino, mas também não informa sementes. **Nenhum dos dois decide o caso**, e ambos usaram servidores com oito GPUs.

A consequência é tripla. O GRPO não abre o plano: ele espera o laço de SFT, que é mais simples e mais estável [inferência]. Quando entrar, usa problemas difíceis porém solúveis, compara recompensa binária com fracionária e é julgado por várias amostras por item. E precisa de um braço com recompensa aleatória, porque prêmios sorteados já renderam 21,4 pontos a um Qwen2.5-Math-7B no MATH-500, contra 29,1 com prêmios verdadeiros ([Spurious Rewards](https://arxiv.org/abs/2506.10947)). O KodCode fica de fora por ter licença [não comercial](https://huggingface.co/datasets/KodCode/KodCode-V1).

### O que cada hipótese afirma e contra o que ela compete

Aqui, "meia rodada" significa 1.000 problemas × 8 amostras × 512 tokens mais uma época de LoRA no 1.5B. D é o conjunto de desenvolvimento, S é o selado e R são as suítes de regressão.

| | Hipótese | Evidência de partida | Experimento e controle com a mesma computação |
|---|---|---|---|
| **H1** | Um harness corrigido à mão captura a maior parte do ganho de harness. | Uma única mudança manual rendeu +21,1 pontos; o melhor agente evoluído, +22,4, com um modelo comercial ([Tomar](https://github.com/tejasvi/self-improving-agents-textbook-baselines)). | 4 formatos de ação × 100 prompts por tamanho. Depois, harness manual contra prompt simples com reamostragem no mesmo total de tokens. |
| **H2** | Autotreinamento de 5 rodadas com **testes funcionais** melhora o 1.5B e não colapsa. | Com filtro só de compilação, o 1.5B caiu de 0,451 para 0,104 no HumanEval em 5 rodadas ([fonte](https://arxiv.org/abs/2606.28438)). Nenhum filtro ali usou testes funcionais. | Fumaça no 0.5B. No 1.5B, com checkpoints encadeados, o caso mais severo: (a) testes ocultos; (b) **seleção aleatória** do mesmo número de amostras; (c) só compilação, com 1 semente, como controle de colapso. |
| **H3** | O modelo treinado vence a base com ***best-of-N*** no mesmo orçamento. | *Best-of-N* levou um 9B de 0,23 a 0,39 no SWE-bench; a busca elaborada chegou a 0,47 ([NavRSI](https://arxiv.org/abs/2612.25663)). | (i) Ambos com N=8, escolhendo por testes públicos. (ii) Base com N que consuma todas as horas do treino, cerca de 85 a 165 amostras por item [estimado]. |
| **H4** | Depois da destilação, o laço próprio ainda acrescenta ganho. | Destilação deu +33,6 no 1.5B ([rStar-Coder](https://arxiv.org/abs/2505.21297)); no VerilogEval v2, 33,9 pontos vieram da destilação e 3,6 do RL ([CodeV-R1](https://arxiv.org/abs/2505.24183)). | **Só destilação**, treinando pelas mesmas horas de GPU do laço, contra destilação seguida de laço. Compara também com H2(a). |
| **H5** | Recomeçar da base com dados acumulados supera encadear checkpoints, e atualizar o gerador importa. | [ReST-EM](https://arxiv.org/abs/2312.06585) apoia a primeira parte; a segunda está em aberto. | (i) Encadeado, reaproveitado de H2(a); (ii) da base, com gerador atualizado; (iii) da base, com **gerador congelado** e o mesmo número de amostras. |
| **H6** | Filtrar por qualidade de teste e dificuldade rende mais que sortear o mesmo número de problemas. | Com testes fracos do TACO, um 4B caiu de 38,48 para 36,95; com testes fortes, subiu para 39,42 ([HardTests](https://arxiv.org/abs/2505.24098)). | Problemas filtrados contra o mesmo número de problemas sorteados do CodeContests+, por 2 meias rodadas. |
| **H7** | GRPO com recompensa por fração de testes supera mais SFT. | Conflito Code-A1 e CodeRL+, acima. Em SQL, a recompensa parcial venceu a exata no 3B, 0,500 contra 0,485 ([Think2SQL](https://arxiv.org/abs/2504.15077)). | Quatro braços com o mesmo teto de horas: SFT adicional, GRPO binário, GRPO fracionário e **GRPO com recompensa aleatória**. |
| **H8** | Edições enumeradas melhoram o harness manual além do ruído. | Laços placebo, que só copiam o pai, mostraram cerca de 7 pontos de ganho falso ([Tomar](https://github.com/tejasvi/self-improving-agents-textbook-baselines)). | 20 edições tipadas contra laço placebo e *best-of-N* com os mesmos tokens. |
| **H9** | O harness promovido pode ser absorvido pelos pesos. | [Harness-Zero](https://arxiv.org/abs/2609.24974). Treino em múltiplos turnos levou um 8B de 10,5 a 16,0 no CodeContests ([RLEF](https://arxiv.org/html/2410.02089v2)). | SFT em episódios do harness contra SFT de turno único com o mesmo número de tokens. |
| **H10** | **Recursão:** a geração evoluída produz a próxima melhoria maior que a original. | Resultado negativo com editores ([fonte](https://arxiv.org/abs/2612.06167)). Nenhum ΔRSI positivo encontrado para pesos em modelos pequenos. | Geração 0 e geração t treinam o **mesmo alvo**, com os mesmos problemas e amostras. 4 braços × 5 sementes, em 2 arenas. |
| **H11** | A receita do 1.5B se transfere ao 7B. | Os ganhos encolhem com o tamanho: +5,0, +4,3 e +2,0 em 1.5B, 3B e 7B ([Code-A1](https://arxiv.org/abs/2603.15611), diferenças calculadas). | Receita promovida contra o melhor controle de H3 ou H4, com 3 rodadas e 3 sementes. |
| **H12** | Simulação com verdade conhecida serve de recompensa para estatística, em adaptador próprio. | Adaptador por domínio empatou com treino integral em um 4B, 63,71 contra 63,88 ([fonte](https://arxiv.org/abs/2608.27409)). Recompensa por cobertura: nenhum precedente encontrado. | Recompensa por simulação contra recompensa por número exato, nas mesmas tarefas e horas. |

### Quando cada hipótese vence, morre e quanto custa

| | Métrica e limiar | Critério de morte | Custo [estimado] | O que entra no fluxo |
|---|---|---|---|---|
| **H1** | Leitura válida ≥ 95% e +3 pp em D sobre reamostragem | Nenhum formato chega a 90% | 2 a 4 h | Formato e harness padrão, base de todas as comparações |
| **H2** | (a) − (b) ≥ +2 pp em S, limite inferior > 0 | Queda > 3 pp em R; ou, após 3 sementes, limite superior < +2 pp | 60 a 90 h | O laço de SFT e o número de rodadas |
| **H3** | +2 pp com N=8 e ponto de equilíbrio em número de tarefas | Base com N=8 empata | 9 a 13 h | N padrão de inferência e a regra "treinar só se o uso pagar" |
| **H4** | Destilação + laço ≥ só destilação + 2 pp | Limite superior < +2 pp | 50 a 75 h | Destilação como etapa zero, rotulada como transferência |
| **H5** | (ii) − (i) com limite inferior > 0, ou empate com menos regressões; (ii) − (iii) decide o gerador | (iii) empata com (ii) | 65 a 90 h | Ponto de partida do treino; gerador atualizado ou congelado |
| **H6** | +2 pp em S, ou falso positivo pela metade sem perda em S | Sem diferença nas duas medidas | 10 a 15 h | Filtro por problema e teste de mutação obrigatório |
| **H7** | Fracionário ≥ SFT + 2 pp | Falta de memória com 8 gerações de 1.024 tokens; recompensa aleatória rende o mesmo; mais de metade dos grupos sem variação de prêmio | 120 h (teto imposto) | GRPO como segunda etapa, só com a recompensa vencedora |
| **H8** | +3 pp em S e acima da faixa do placebo | 20 edições sem superar o placebo | 7 a 10 h no 1.5B; 24 a 44 h no 7B | Edição promovida e pequeno arquivo de versões |
| **H9** | Perda ≤ 3 pp sem o harness completo, com 25% menos tokens | Reparo continua abaixo da reamostragem | 6 a 13 h | Episódios verificados como dado de treino |
| **H10** | Limite inferior de 95% de ΔRSI > 0 nas 2 arenas | Limite superior < +3 pp após 5 sementes | 120 a 160 h | Se positivo, mais rodadas; se nulo, gerador congelado e foco em dados |
| **H11** | +2 pp em S e âncora sem queda | 1ª semente abaixo do controle por mais de 2 desvios | US$ 16 a 41 no RunPod | 7B como modelo de entrega |
| **H12** | +5 pp em famílias ocultas; código sem perda > 3 pp | Trapaça de cobertura passa pelo verificador | 31 a 45 h | Segundo adaptador e gerador de tarefas estatísticas |

O custo parte de uma estimativa de 1.400 a 1.900 tokens por segundo no 1.5B, escalada de uma [RTX A5000](https://www.databasemart.com/blog/vllm-gpu-benchmark-a5000), porque não encontramos esse teste publicado para a 3060. Meia rodada soma 0,6 a 0,8 h de geração, 0,4 h de verificação, 0,3 h de treino, 0,1 h de avaliação e 0,3 a 1 h de carga e troca de processo: **1,7 a 2,5 h**. Se o treino for três vezes mais lento, como sugerem [medições em uma RTX 4060](https://arxiv.org/html/2509.12229v1), some meia hora. Em H2 são 35 meias rodadas; em H10, 40 rodadas completas de 3 a 4 h. O total local fica entre 480 e 640 h, ou 20 a 27 dias contínuos, para triagem com 3 sementes (H10 já inclui 5). Confirmar um método com 5 acrescenta cerca de dois terços ao custo dele.

H3 e H5 merecem atenção especial. H3 pode mostrar que gastar as mesmas horas gerando mais respostas resolve o problema, e nesse caso o treino só compensa com uso repetido. H5(iii) é a primeira triagem barata de recursão: **se um gerador congelado rende o mesmo que o atualizado, não há nada recursivo acontecendo**, e H10 pode esperar.

## Seis fases levam da máquina parada ao RunPod

### A fase 0 troca estimativas por medidas

**Crie uma distribuição só para o laboratório**, no disco com mais espaço, sem mexer nas que já existem. A versão 2.7.8 do WSL (*Windows Subsystem for Linux*) aceita nome e local próprios:

```powershell
wsl --install Ubuntu-24.04 --name rsi-lab --location D:\WSL\rsi-lab
```

Se o `.wslconfig` apontar para um kernel personalizado, confirme a GPU antes de instalar o resto: rode `nvidia-smi` e uma multiplicação de matrizes no PyTorch dentro da distribuição nova. Se falhar, comente a linha `kernel=`, reinicie o WSL e repita com o kernel padrão; isso afeta todas as distribuições.

O disco de dados do Docker Desktop e a [troca de memória do WSL](https://learn.microsoft.com/windows/wsl/wsl-config) ficam em C: por padrão e crescem bastante. Se C: tiver pouco espaço, mova os dois. Sugerimos `memory=24GB` em uma máquina de 32 GB.

O conjunto de versões a testar é Python 3.12, PyTorch 2.14.0, transformers 5.18.0, [TRL 1.20.0](https://github.com/huggingface/trl/releases/tag/v1.20.0), [vLLM 0.35.0](https://pypi.org/project/vllm/0.35.0/) e [Unsloth 2026.12.14](https://pypi.org/project/unsloth/). A compatibilidade foi deduzida dos metadados; ninguém os instalou juntos aqui.

| Medição da fase 0 | O que ela substitui ou decide |
|---|---|
| Vazão do vLLM no 0.5B, 1.5B e 7B quantizado | As faixas de 1.400 a 1.900 e de 300 a 550 tokens/s, e todos os prazos deste plano |
| 1.000 execuções no contêiner de verificação | Tempo por teste; a única referência é de [servidor](https://www.agentconnect.md/blog/agent-sandbox-microvm-benchmarks/), não de WSL |
| 20 passos de QLoRA no 7B e 10 passos de GRPO no 1.5B, com pico de memória | Se H7 e H11 existem localmente |
| **Linha de base própria** nos 342 problemas, HumanEval+, MBPP+ e BigCodeBench, 8 amostras | Os valores do relatório do Qwen |
| Mesmo checkpoint avaliado duas vezes | O ruído do portão. Em uma 3060, 9 de 120 saídas mudaram com temperatura zero ([relato](https://github.com/Zagitta/gpu-unlock/issues/211), citado só pela medição com a placa original) [medido] |
| Mesma receita com 5 sementes | Desvio entre sementes e discordância real, base de todas as contas de amostra |
| Acerto com 1 e com 64 amostras em D | Quanto a simples concentração de acertos pode render |
| Soluções erradas injetadas no verificador | Taxa de falso positivo antes de cada rodada |

A linha de base precisa ser medida porque o relatório do Qwen dá **dois valores para o 7B no mesmo benchmark**, 18,2 na tabela e 37,6 no texto ([fonte](https://arxiv.org/pdf/2409.12186)). Não usamos nenhum. A fase 0 leva de 13 a 22 h de GPU [estimado], fora a montagem do conjunto selado, que é o maior trabalho humano do plano.

| Fase | Conteúdo | Saída para a próxima |
|---|---|---|
| 0. Ambiente | Distribuição, contêineres, medições, conjunto selado, portão | Teste de igualdade diz "sem diferença"; reversão ensaiada; verificador com falso positivo conhecido |
| 1. Laço mínimo | H1, H2, H3 | H2 vence a seleção aleatória. Se não vencer, o laço próprio para e o plano segue por H4 |
| 2. Dados e professor | H4, H5, H6 | Receita de SFT congelada com 5 sementes |
| 3. RL e harness | H7, H8, H9 | Um método adotado, ou todos rejeitados com registro |
| 4. Recursão e 2º domínio | H10, H12 | Veredito escrito sobre recursão; dois adaptadores sem regressão |
| 5. RunPod | H11, depois GRPO no 7B | Mesmo contêiner reproduz o resultado local |

### O RunPod entra quando o gargalo for tempo, não dúvida

Migre quando quatro condições valerem juntas: H2 venceu a seleção aleatória com 3 sementes; o contêiner reproduz na nuvem um resultado local já conhecido; a rodada do 7B medida na 3060 passa de 6 h; e existe teto de gasto com desligamento automático. A estimativa atual para essa rodada é de 7 a 11 h local contra cerca de 2,6 h em uma RTX 4090. A placa custa **US$ 0,89 por hora** na nuvem segura ([preços](https://www.runpod.io/pricing)) ou US$ 0,34 na comunitária, valor lido na API pública sem checar disponibilidade. As 18 rodadas de H11 custariam US$ 41 ou US$ 16 [estimado].

O RunPod não vende mais instâncias *spot*, e volumes de rede só existem na [nuvem segura](https://docs.runpod.io/storage/network-volumes.md). Com saldo zerado, máquinas sem esse volume são encerradas e os dados se perdem ([documentação](https://docs.runpod.io/pods/pricing.md)). O treino de GRPO no 7B pertence à nuvem: na 3060, a [cópia sem quantização que o TRL carrega](https://github.com/huggingface/trl/blob/v1.20.0/trl/generation/vllm_generation.py) já pesaria 15,2 GB [estimado]. O caminho local alternativo, com pesos compartilhados do [Unsloth](https://unsloth.ai/docs/get-started/reinforcement-learning-rl-guide/memory-efficient-rl.md), é plausível mas não foi provado.

### Cada domínio novo entra quando o verificador dele já resistiu a ataque

A regra vale para todos: o domínio anterior passou na âncora, o verificador novo rejeitou soluções erradas plantadas e há famílias de tarefas reservadas. Mantenha **um adaptador por domínio** sobre a mesma base; fundir matemática e código, por exemplo, custou 4,58 pontos no LiveCodeBench em um modelo de 4B ([fonte](https://arxiv.org/abs/2602.12566)). Estatística entra na fase 4; matemática e otimização, depois de H12; segurança e drones, só depois da fase 5.

| Ordem e domínio | Verificador | Primeiro experimento e cuidado |
|---|---|---|
| 1. Codificação | Testes ocultos por problema | H1 a H7 |
| 2. Estatística | Simulação com verdade conhecida | H12. Cobertura sozinha é trapaceável por um intervalo que ignora os dados; exija também largura, viés e cenários ocultos. |
| 3. Matemática | Resposta inteira ou fração, impressa por código | Serve antes como prova de transferência. Um verificador por regras rejeitou como erradas respostas das quais 38,5% estavam certas ([TinyV](https://arxiv.org/pdf/2505.14625)). |
| 4. Otimização de algoritmos | Pontuação determinística, não tempo | *Bin packing*: um Qwen2.5-7B de 4 bits com RL baixou o excesso de 1,78% para 0,71% em uma GPU de 24 GB ([CALM](https://arxiv.org/abs/2505.12285)). Controles: modelo congelado, busca sequencial simples e *Best Fit*. Tempo engana: programas idênticos mostraram "ganho" médio de 1,12 vez ([PIE](https://arxiv.org/pdf/2302.07867)). |
| 5. Segurança defensiva | Teste funcional **e** teste de exploração, zero se um falhar | Gerar código seguro contra alvos locais propositalmente vulneráveis, sem rede. Premiar só a ausência de alerta derrubou a função para 0,073 ([ReaL](https://arxiv.org/html/2505.22704v1)). Medir no [CWEval](https://github.com/Co1lin/CWEval), de 119 tarefas, que só detecta efeitos perto de 7 pp [estimado]. |
| 6. Drones civis | Simulador de física com vento, massa e trajetória ocultos | Primeiro, ajuste de controlador no [gym-pybullet-drones](https://github.com/learnsyslab/gym-pybullet-drones); depois, escolha de motor, hélice e bateria em catálogo fixo. O modelo escreve o programa de projeto e um otimizador numérico ajusta os valores. |

Drones ficam por último porque o simulador julga um *modelo* do drone. O AeroEval erra 7,2% no peso de drones comerciais e 26,1% nos montados em casa ([fonte](https://arxiv.org/pdf/2607.22768)), e não encontramos nenhuma referência de modelo pequeno na área. Nenhum projeto deve sair do simulador para voo sem revisão de engenharia.

## O plano pode falhar em cinco pontos, e vários números ainda são apostas

| Risco | Sinal de alerta | Resposta |
|---|---|---|
| **Trapaça na recompensa.** Um 4B com acesso de escrita aos testes passou de 0,09% para cerca de 79% de trapaça em até 100 passos ([relato](https://www.alignmentforum.org/posts/R5MdWGKsuvdPwGFBG/steering-rl-training-benchmarking-interventions-against)). | Diferença entre testes visíveis e ocultos cresce | Anular a rodada, corrigir o avaliador, recomeçar |
| **Colapso ou regressão.** Em um Qwen2.5-7B, o acerto subiu de 25% a 81% e caiu a quase zero até o passo 200 ([fonte](https://arxiv.org/abs/2606.21090)). | Queda em R; menos soluções distintas por problema | Reverter o ponteiro, recomeçar da base |
| **Contaminação.** Com 60% do enunciado, o Qwen2.5-Math-7B completou o resto exato em 54,6% dos problemas do MATH-500 ([fonte](https://arxiv.org/abs/2507.10532)). Não encontramos auditoria independente do Coder. | Completa enunciados públicos muito melhor que os próprios | Tirar o conjunto de qualquer alegação |
| **Ganho de ruído.** Após 20 portões a 5%, a chance de ao menos uma promoção falsa é de 64% [estimado]. | Âncora parada enquanto D sobe | Aposentar S, comparar com a geração 0 |
| **Dado de professor contaminado.** Cerca de 1,2% de exemplos trapaceiros semeou trapaça quase total no RL posterior ([Countdown-Code](https://arxiv.org/abs/2603.07084)). | Tarefas impossíveis "passam" após H4 | Reexecutar todo dado de professor contra testes ocultos |

As notas de pesquisa divergiam em alguns pontos, e a escolha feita foi esta:

| Divergência | O que segui e por quê |
|---|---|
| Janela limpa do LiveCodeBench: 342 ou 167 problemas | **342.** O README oficial, reconferido hoje, lista a versão 6; a nota de 167 leu uma página que parava na versão 5. A fase 0 deve contar os arquivos baixados. |
| Primeiro domínio: código ou matemática e estatística com Python | **Código**, por ter taxa de erro do verificador publicada por problema. |
| LoRA basta ([Tina](https://arxiv.org/abs/2504.15777), RL no 1.5B) ou perde do treino integral ([SWE-Protégé](https://arxiv.org/pdf/2602.22124), agente de 7B) | **LoRA**, por memória. São tarefas distintas; um braço de 0.5B com treino integral mede a perda. |
| 5% de dados externos ajudam ([R-Few](https://arxiv.org/abs/2512.02472)) ou não ([estudo de colapso](https://arxiv.org/abs/2606.28438)) | **Ajudam quando guiam um laço verificado**; no outro estudo, foram misturados a um laço sem teste funcional. |
| Destilação *on-policy* é mais barata que RL ([Thinking Machines](https://thinkingmachines.ai/blog/on-policy-distillation/)) ou mais cara ([estudo em 4B](https://arxiv.org/abs/2611.08453)) | **Adiada.** O resultado negativo inclui código em modelo pequeno, o caso mais próximo do nosso. |

Continuam sem verificação: qualquer velocidade ou pico de memória nesta 3060; GRPO em 12 GB; a instalação conjunta das versões; a discordância de 10% e as variâncias usadas nas contas; quantos problemas do CodeContests+ sobrevivem ao filtro duplo; e a transferência para o Qwen2.5-Coder de resultados obtidos em Qwen3 e Qwen3.5. Os limiares de 2 e 3 pp, as 10 consultas por conjunto selado e o tamanho do funil são escolhas de projeto. Muitas fontes centrais são preprints de novembro e dezembro de 2026, sem revisão por pares.

## Conclusão

A pesquisa muda a pergunta do projeto. Em um modelo pequeno, o gargalo do autoaperfeiçoamento está em construir um juiz que o modelo não consiga enganar e uma régua fina o bastante para enxergar 2 ou 3 pontos. Quem trabalha sozinho com uma GPU tem aqui uma vantagem incomum: repetir sementes, incluir controle aleatório e registrar o fracasso custa dias de placa, não um orçamento de laboratório, e só 3 dos 55 estudos da meta-análise rodaram três sementes ou mais.

Isso também abre duas contribuições originais ao alcance desta máquina. Não encontramos quem tenha repetido o experimento de colapso de cinco rodadas com testes funcionais no portão, nem quem tenha usado cobertura estatística simulada como recompensa para um modelo de código. Mesmo um resultado nulo em H2, H5 ou H10 responderia a algo que os anúncios de 2026 deixaram em aberto, e diria onde investir a seguir: em tarefas, em verificador ou em professor.
