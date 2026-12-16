ContaFacil BPO — Robô

## Arquitetura

```text
main.py
  -> config/configuracao.py
  -> modules/lote.py
  -> modules/catalogo.py
  -> modules/faturas.py
  -> modules/erp.py
  -> modules/portal.py
  -> modules/desktop.py
  -> modules/email.py
     estado/estado.json
     saida/ + logs/
```

O fluxo `tudo` executa lote, catálogo, faturas, ERP por API, portal e e-mail nessa
ordem. O módulo desktop é separado e usa PyAutoGUI para operar o ERP; seus
lançamentos concluídos também são persistidos no estado para evitar duplicidade.

## Instalação

Requer Python 3.10 ou superior.

```bash
cd robo
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env
```

## Configuração

Crie `robo/.env`. Todas as credenciais, URLs, limites e e-mail são lidos por
variáveis de ambiente. O `.env` não é versionado. Execute `python main.py config`
para conferir tipos e valores mascarados.

## Comandos

```bash
python main.py
python main.py config
python main.py lote
python main.py desktop
python main.py catalogo
python main.py faturas
python main.py erp
python main.py portal
python main.py email
python main.py tudo
python main.py tudo --limpar-estado
```

Antes da execução final, execute `python sistema/servidor.py --reset` e mantenha
o servidor ativo. O ERP desktop deve estar aberto antes do comando `desktop`.
Os comandos retornam código diferente de zero quando uma etapa falha; `tudo`
registra a falha e segue para as etapas seguintes antes de retornar o resultado.

## Testes

```bash
cd robo
python -m pytest -q
```

Os testes cobrem CNPJ, normalização, datas e decisões dos lotes sem depender dos
sistemas-alvo.

## Decisões e limitações

1. Usei módulos separados por responsabilidade em vez de um único script monolítico.
   O monolito foi descartado por dificultar testes e manter limites, logs e
   integrações isolados.
2. Mantive `estado.json` como progresso local em vez de consultar o ERP antes de
   cada item. Isso permite retomada rápida; a alternativa seria depender sempre da
   rede, tornando uma queda mais lenta e não eliminando totalmente divergências.
3. Usei `queue.Queue` com dois workers no ERP em vez de envios sequenciais.
   Sequencial seria mais simples, mas não demonstraria concorrência segura e
   poderia atrasar lotes maiores.
4. Usei Selenium em modo headless para o portal e PyAutoGUI somente no ERP desktop.
   Chamadas HTTP diretas ao portal foram descartadas para preservar a exigência de
   operação real da interface e o comprovante em nova aba.

Limitações conhecidas:
- O estado local pode divergir do ERP se alguém apagar ou lançar registros fora
  do robô. A correção seria reconciliar por consulta individual e marcar
  divergências para revisão humana.
- A detecção automática do ERP desktop depende do título da janela. Em ambientes
  sem suporte gráfico ela pode falhar; uma solução futura seria uma integração
  desktop assistida com imagem e fallback controlado.