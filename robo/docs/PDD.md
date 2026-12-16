AS-IS
No dia a dia do processo, a pessoa começa pegando os materiais que chegam para o trabalho: planilhas de lote de pagamento, uma tabela de cadastro de fornecedores e documentos de fatura, além de consultar o catálogo de preços e as cotações de moeda do dia.

Em geral, ela trabalha primeiro organizando o que chegou e conferindo os lotes de pagamento linha por linha para ver o que trava o processo, o que precisa ir para revisão e o que já está liberado. Depois, segue para a conferência das faturas — cruzando informações com o cadastro e com as cotações — e parte para os registros nos sistemas e o envio do e-mail.

Nos pagamentos e faturas, ela olha se os valores fazem sentido e não estão zerados ou negativos, se os documentos das empresas (como CNPJ ou identificação estrangeira) estão certos e batem com o cadastro, e se as datas estão corretas. Tudo o que foge da regra, estoura limites, parece estranho ou está incompleto é separado para alguém analisar com mais calma.

Para registrar e aprovar, ela entra no sistema mais antigo da empresa — tanto na tela do computador quanto no registro direto do sistema — e também no portal online de fornecedores, onde aprova o que está dentro do limite permitido e anota o número do comprovante.

Por fim, ela avisa o resultado montando um resumo do que aconteceu (o que foi aprovado, registrado, ficou pendente, teve algum problema ou foi encontrado no catálogo) e envia tudo por e-mail junto com a planilha fechada em anexo.

TO-BE
Com a entrada do robô, a ideia é que ele faça justamente esse trabalho repetitivo do começo ao fim: ler os lotes, cruzar com o cadastro de fornecedores, registrar os pagamentos aprovados nos sistemas, entrar no portal para aprovar o que estiver dentro das regras, consultar catálogo e cotações, puxar os dados das faturas, juntar tudo e mandar o e-mail final. O que exige julgamento humano fica com a equipe: casos fora da regra, valores acima do permitido, divergências, itens suspeitos ou informações faltando.

Ao longo do fluxo, o robô entrega a planilha consolidada, um histórico do que fez, um controle do que já foi processado e o e-mail avisando a equipe.

Regras e exceções
Na prática, o robô aprova sozinho apenas o que está certinho, dentro dos limites definidos e com os dados batendo. Quando surgem dados inválidos, ausentes ou fornecedores não cadastrados, o fluxo deve registrar a ocorrência com clareza, impedir aprovação ou lançamento indevido e isolar o item — ou travar o lote específico quando a regra pedir parada imediata — para não espalhar dado ruim no restante.

Vai para revisão humana qualquer situação que fuja da regra fechada, ultrapasse o limite permitido, apresente divergência entre informações, tenha dado faltando ou exija avaliação de quem decide:

Auditoria: quando o caso passa dos limites definidos (como alçada ou categoria específica) ou levanta suspeita/anomalia que precisa de conferência de controle antes de seguir.

Espera humana: quando o robô encontra um ponto travado ou um estado incerto que exige confirmação da pessoa antes de continuar ou refazer aquela parte.

Pendência de fatura: quando a fatura vem incompleta, com dado ilegível/divergente ou sem condição de fechar a conferência sozinha, ficando aguardando acerto ou validação da equipe.

Sistemas e dados
Os sistemas usados ao longo do fluxo incluem as pastas de entrada e saída no disco, a planilha de cadastro de fornecedores, o ERP acessado pela tela desktop, o ERP acessado por API, o portal web de fornecedores, o catálogo de preços, o serviço de cotação e o serviço de e-mail.

Separar o ERP desktop do ERP via API ajuda a enxergar bem cada frente: o ERP desktop é o ambiente visual operado por tela e navegação de campos/abas, mais sujeito a comportamento de janela; já o ERP via API é a integração estruturada usada para troca de dados e lançamentos mais diretos.

Para acessar esses recursos, o fluxo precisa de permissão nas pastas, login/senha para o portal, chave/token para a API, acesso ao ambiente do ERP desktop e configurações de envio de e-mail, tudo tratado por variáveis de ambiente e sem credenciais reais no texto.

Entradas: arquivos CSV de lote, planilha de fornecedores, PDFs de fatura, dados do catálogo e cotações.

Saídas: lançamentos e aprovações nos sistemas, comprovantes/protocolos, planilha consolidada, registro de estado, logs e e-mail de resumo.

Controles e riscos
Os limites de valor são definidos pela gestão ou pela regra do processo e apenas configurados para o robô seguir — ele nunca deve criar ou alterar limites por conta própria.

Como recomendação de controle, vale separar quem lança de quem aprova (ou manter travas de limite e registro claro do que cada etapa fez), porque quando a mesma pessoa ou o mesmo robô lança e aprova sem barreira aumenta o risco de erro passar batido ou de acontecer aprovação indevida. Para evitar duplicidade, o fluxo deve conferir o registro de estado do que já foi concluído antes de lançar ou aprovar de novo.

Se o robô parar no meio do caminho ou se o estado salvo não corresponder ao que está no sistema, ele não deve sair repetindo tudo às cegas. O ideal é checar o que já consta no sistema, comparar com o que ficou salvo, marcar a divergência para conferência, deixar o caso duvidoso em espera humana e retomar apenas o que puder seguir com segurança.

## Matriz de viabilidade

| Etapa | Dados/regras claras | Volume | Repetição | Estabilidade | Decisão |
|---|---|---|---|---|---|
| Normalizar lotes | Alta; formatos conhecidos e CNPJ calculável | Pequeno | Alta | Arquivos locais | Automatizar |
| ERP desktop | Campos e janela definidos | Médio | Alta | Simulada, sujeito à interface | Automatizar com supervisão |
| Portal | Paginação e formulários definidos | Pequeno/médio | Alta | Alta no ambiente de teste | Automatizar aprovações dentro da alçada |
| Catálogo | HTML estruturado | Pequeno | Alta | Alta | Automatizar |
| PDFs | Três leiautes, regex e cadastro | Pequeno/médio | Alta | Legibilidade pode falhar | Automatizar com pendências humanas |
| ERP API | Contratos HTTP e códigos claros | Médio | Alta | Instável por 503 | Automatizar com fila e retry |
| E-mail | Modelo SMTP conhecido | Baixo | Média | Alta no ambiente de teste | Automatizar |

## Estado e retomada

`robo/estado/estado.json` registra ERP e portal item a item. `tudo --limpar-estado`
remove esse arquivo. Uma nova execução não reenvia itens concluídos pelo estado.
No ERP, estado existente gera `JA_LANCADO` sem novo POST. No portal, mantém o
resultado, centro de custo e protocolo já gravados na saída.

Se o estado informar concluído, mas o sistema não tiver o registro, ocorre uma
divergência. O robô não confirma o sistema nem altera o estado automaticamente:
registra a situação no log e recomenda reconciliar o ERP ou o portal antes de
continuar. Se o sistema tiver o registro, mas o estado não tiver, o ERP API pode
responder `409` e a aprovação usa o estado já registrado pela própria execução.

