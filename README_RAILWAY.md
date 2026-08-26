# GB V1.1 — Railway

## Deploy pelo GitHub (recomendado no celular)

1. Crie um repositório no GitHub.
2. Envie todo o conteúdo desta pasta para o repositório.
3. No Railway: New Project -> Deploy from GitHub Repo.
4. Selecione o repositório.
5. Railway detectará o Dockerfile na raiz e o usará para o build.
6. Após o deploy, abra Settings -> Networking -> Generate Domain.

O Dockerfile usa a variável `PORT` fornecida pelo Railway.

## Deploy por CLI

Em um computador com Railway CLI:
`railway up`

## Importante

- O feed desta versão é SIMULADO.
- Não existe execução de ordens.
- Não coloque credenciais de corretora.
- O armazenamento local é efêmero; para persistir histórico/banca entre deploys,
  use Railway Volume ou, preferencialmente, PostgreSQL na próxima versão.
