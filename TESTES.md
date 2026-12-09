
# Testes funcionais — Controle Financeiro

## Objetivo

Validar o funcionamento da aplicação, especialmente
os mecanismos de cadastro, autenticação, armazenamento
de senhas e integração com o banco de dados.

## Ambiente de testes

- Data: 08/12/2026
- Responsável: Daniela Lara
- Hospedagem: Streamlit Community Cloud
- Banco de dados: PostgreSQL (Neon)
- Linguagem: Python
- Segurança de senhas: Argon2id
- Modalidade: Testes funcionais manuais
- Dados utilizados: Fictícios

## Casos de teste

| ID | Caso de teste | Resultado esperado | Status |
|---|---|---|---|
| CT-001 | Cadastro com senha inferior a 15 caracteres | Cadastro rejeitado | Aprovado |
| CT-002 | Cadastro com senha válida | Usuário cadastrado | Aprovado |
| CT-003 | Verificação do formato da senha no banco | Registro com prefixo Argon2id | Aprovado |
| CT-004 | Login com senha incorreta | Acesso negado | Aprovado |
| CT-005 | Login com senha correta | Acesso autorizado | Aprovado |
| CT-006 | Registro de receita | Receita registrada | Aprovado |
| CT-007 | Registro de despesa | Despesa registrada | Aprovado |
| CT-008 | Validação dos indicadores financeiros | Valores calculados corretamente | Aprovado |
| CT-009 | Encerramento de sessão | Retorno à tela de login | Aprovado |
| CT-010 | Isolamento de dados entre usuários | Movimentações separadas por usuário | Aprovado |

## Resultados

- Total de testes executados: 10
- Testes aprovados: 10
- Testes reprovados: 0
- Taxa de aprovação: 100%

## Melhorias de segurança implementadas

- Hashing de senhas utilizando Argon2id.
- Validação do comprimento mínimo das senhas.
- Verificação de credenciais por meio de hashes.
- Invalidação das senhas antigas armazenadas sem hashing.
- Utilização de consultas SQL parametrizadas.
- Aprimoramento do tratamento de erros de autenticação.
- Proteção de arquivos de credenciais por meio do .gitignore.

## Conclusão

Os testes funcionais manuais apresentaram os resultados
esperados nos cenários avaliados.

A aplicação permanece como um projeto educacional e
experimental, destinado ao desenvolvimento de conhecimentos
em programação, banco de dados, segurança da informação
e qualidade de software.

Os resultados não substituem uma auditoria completa de
segurança, testes automatizados ou testes de desempenho.

## Melhorias futuras

- Implementação de testes automatizados.
- Redefinição segura de senhas.
- Testes de desempenho.
- Ampliação dos cenários de segurança.
- Testes de edição e exclusão de movimentações.
