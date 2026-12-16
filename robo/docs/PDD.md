AS-IS
1. Recebe os CSVs de pagamentos, o cadastro de fornecedores e as faturas em PDF.
2. Confere valores, CNPJs, vencimentos e categorias; separa valores inválidos ou acima da alçada para revisão.
3. Digita os pagamentos liberados no ERP desktop.
4. Consulta as faturas pendentes no portal, aprova as que estão dentro da alçada e guarda os protocolos.
5. Consulta o catálogo e as cotações, transcreve os dados dos PDFs e lança as faturas no ERP.
6. Consolida resultados e pendências em planilha e avisa o gestor por e-mail.

TO-BE
1. `lote` normaliza os CSVs, valida CNPJ, valor e vencimento, cruza categoria e grava `lote_resultado.csv`; valores críticos interrompem apenas o lote correspondente.
2. `catalogo` consulta primeiro `robots.txt`, percorre as páginas permitidas e grava os produtos ordenados.
3. `faturas` extrai PDFs com regex, cruza o cadastro, busca USD/EUR em paralelo e gera as quatro abas do relatório Excel.
4. `erp` envia cada fatura por dois workers, aplica retry somente em instabilidade/conexão e persiste o resultado para retomada.
5. `portal` extrai as pendências, aprova somente valores dentro da alçada e grava centro de custo e protocolo; exceções ficam para revisão humana.
6. `email` envia o resumo e anexa o relatório. O comando `desktop`, executado separadamente com o ERP aberto, registra pagamentos aprovados por PyAutoGUI.

Valores acima dos limites, documentos inválidos, PDFs ilegíveis/incompletos e falhas operacionais são registrados para revisão; o robô não decide exceções discricionárias.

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

| Etapa | Sistema e credencial | Entrada | Saída |
|---|---|---|---|
| Lotes | CSV local e cadastro XLSX; sem credencial | `dados/lotes/`, `dados/fornecedores.xlsx` | `lote_resultado.csv` |
| ERP desktop | Janela local; sem credencial | Pagamentos aprovados | Registros via interface e capturas de evidência |
| Catálogo | HTTP local; User-Agent e regras de `robots.txt` | Páginas do catálogo | `catalogo.csv` |
| Cotações/faturas | HTTP para cotações; sem credencial | PDFs e cadastro XLSX | `relatorio_faturas.xlsx`, incluindo pendências e anomalias |
| ERP API | Bearer token em `ERP_TOKEN` | Aba `faturas` do relatório | `lancamentos_erp.csv` e IDs do ERP |
| Portal | `PORTAL_USUARIO` e `PORTAL_SENHA` | Faturas pendentes e limite | CSVs de pendências/aprovações e protocolos |
| E-mail | `SMTP_HOST`, porta, TLS e credenciais opcionais | Resumos e relatório Excel | Mensagem SMTP com anexo |

Controles e riscos
Os limites de valor são definidos pela gestão ou pela regra do processo e apenas configurados para o robô seguir — ele nunca deve criar ou alterar limites por conta própria.

Como recomendação de controle, vale separar quem lança de quem aprova (ou manter travas de limite e registro claro do que cada etapa fez), porque quando a mesma pessoa ou o mesmo robô lança e aprova sem barreira aumenta o risco de erro passar batido ou de acontecer aprovação indevida. Para evitar duplicidade, o fluxo deve conferir o registro de estado do que já foi concluído antes de lançar ou aprovar de novo.

Se o robô parar no meio do caminho ou se o estado salvo não corresponder ao que está no sistema, ele não deve sair repetindo tudo às cegas. O ideal é checar o que já consta no sistema, comparar com o que ficou salvo, marcar a divergência para conferência, deixar o caso duvidoso em espera humana e retomar apenas o que puder seguir com segurança.

## Matriz de viabilidade

| Etapa | Dados/regras claras | Volume | Repetição | Estabilidade | Decisão e justificativa |
|---|---|---|---|---|---|
| Normalizar lotes | Alta; formatos conhecidos e CNPJ calculável | Pequeno | Alta | Arquivos locais | Automatizar: regras determinísticas e entradas estruturadas permitem validar cada linha sem julgamento humano. |
| ERP desktop | Campos e janela definidos | Médio | Alta | Simulada, sujeito à interface | Automatizar com supervisão: a digitação é repetitiva, mas foco e diálogos da janela exigem evidência e monitoramento. |
| Portal | Paginação e formulários definidos | Pequeno/médio | Alta | Alta no ambiente de teste | Automatizar dentro da alçada: interface previsível; valores acima do limite permanecem com o gestor. |
| Catálogo | HTML estruturado | Pequeno | Alta | Alta | Automatizar: cards e paginação têm estrutura estável, respeitando o robots.txt e o Crawl-delay. |
| PDFs | Três leiautes, regex e cadastro | Pequeno/médio | Alta | Legibilidade pode falhar | Automatizar com pendências humanas: leiautes conhecidos são parseáveis; PDF corrompido, campos ausentes e divergências exigem revisão. |
| ERP API | Contratos HTTP e códigos claros | Médio | Alta | Instável por 503 | Automatizar com fila e retry: respostas são estruturadas e a instabilidade é tratável sem repetir erros definitivos. |
| E-mail | Modelo SMTP conhecido | Baixo | Média | Alta no ambiente de teste | Automatizar: resumo e anexo são montados a partir de saídas estruturadas; falha SMTP é retornada como erro. |

## Estado e retomada

`robo/estado/estado.json` registra ERP, portal e ERP desktop item a item. `tudo --limpar-estado`
remove esse arquivo. Uma nova execução não reenvia itens concluídos pelo estado.
No ERP, estado existente gera `JA_LANCADO` sem novo POST. No portal, mantém o
resultado, centro de custo e protocolo já gravados na saída.

Se o estado informar concluído, mas o sistema não tiver o registro, ocorre uma
divergência. O robô não confirma o sistema nem altera o estado automaticamente;
o responsável deve reconciliar manualmente e, se necessário, limpar o estado
antes de retomar. Se o ERP já tiver o registro, mas o estado não, a API responde
`409` e o lançamento é tratado como `JA_LANCADO`.

