Entrega do Projeto — ContaFacil BPO

Nome: Ryan Tavares de Lima

RA: 6326226

Endereço do fork: https://github.com/RyanDevLima/prova_rpa_2sem_2026-Ryan-6326226.git

Hash do commit final: [Hash do commit final no seu fork]

ContaFacil BPO — Robô

Instruções

Entre na pasta robo/, crie e ative o ambiente virtual .venv, instale as dependências (pip install -r requirements.txt) e crie o .env a partir do .env.example.

Arquitetura

Por enquanto o projeto tem a base inicial em robo/configuracao.py (carrega e converte variáveis de ambiente) e robo/main.py (entrada pela linha de comando). As demais etapas do processo ainda não estão prontas.

Configuração

Os valores vêm do ambiente ou do arquivo .env dentro de robo/ (ex.: BOT_NAME, MAX_RETRIES, TIMEOUT_SEGUNDOS, MODO_PRODUCAO, LIMITE_ALCADA, LIMITE_MARKETING e ERP_TOKEN). Segredos reais não devem ficar no código nem no .env.example.

Comandos

Com o .venv ativo dentro de robo/:

python main.py config


Decisões técnicas

Usei python-dotenv e Path para ler o .env sem depender da pasta atual, converti os tipos das variáveis e mascarei valores sensíveis (como ERP_TOKEN) na exibição.

Limitações

O robô faz apenas a leitura e exibição da configuração; o restante do fluxo financeiro ainda não está implementado.

Checar se ERP_TOKEN não está vazio só mostra que há algo preenchido, não garante que o token seja válido no sistema.

Parte da documentação e outras configurações ainda estão em andamento.