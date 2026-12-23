# ADR 0073 — Bandeiras da Aneel, receita do RTN e capital do Ipea

- **Status:** Aceita (implementada na 1.31.0)
- **Data da decisão:** 2026-12-23
- **Origem:** fontes liberadas depois da 1.30.0
- **Substitui em parte:** [ADR 0068](0068-bandeiras-e-preco-de-produtor.md) (bandeiras digitadas), [ADR 0069](0069-funcao-de-producao-no-hiato.md) (capital) e [ADR 0071](0071-arrecadacao-e-precos-ao-produtor.md) (receita)

## Contexto

Três escolhas dos ADRs 0068, 0069 e 0071 eram contornos para fontes sem acesso no ambiente de trabalho. O acesso foi liberado em 23/12/2026.

## Decisão

- **Bandeiras:** acionamento mensal dos dados abertos da Aneel. As digitadas ficam para quando não houver acesso ou para um mês que a Aneel ainda não tenha posto no arquivo. O bônus de Itaipu continua digitado.
- **Receita líquida do governo central:** tabela 1.1 do Resultado do Tesouro Nacional, com a mesma conta da arrecadação: elasticidade ao PIB nominal e, no ano em curso, o acumulado do ano. A arrecadação da Receita continua ao lado, por sair um mês antes.
- **Capital da função de produção:** estoque líquido do Ipea, mensal. O inventário perpétuo da FBCF só prolonga os trimestres que o Ipea ainda não publicou.

## Resultados

- **Energia elétrica:** RMSE de 2,95 p.p., contra 3,13 com as bandeiras digitadas e 3,94 da média do mês (p = 0,02). As duas tabelas só diferem em abril de 2022, em que a Aneel registra metade do adicional porque a escassez hídrica acabou no dia 16, e em fevereiro de 2016.
- **Receita líquida:** elasticidade de 1,12, com erro-padrão de 0,10. Erro de 5,9 p.p. em 1 ano (2010–25), maior que os 3,7 da arrecadação, por causa de dividendos, concessões e outras receitas atípicas.
- **Hiato:** a função de produção passa de 0,4% para 0,2% no 2026T3. Erro e revisão quase não mudam.

## Alternativas consideradas

- **Só a receita líquida, sem a arrecadação:** a arrecadação sai um mês antes e erra menos.
- **Estoque do Ipea sem prolongamento:** a função de produção pararia dois trimestres antes do último PIB.

## Consequências

- A bandeira deixa de depender de digitação mensal.
- A receita líquida não tem efeito no primário do modelo.
