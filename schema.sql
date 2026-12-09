-- =====================================================
-- Projeto: Controle Financeiro Pessoal
-- Autora: Daniela Lara
-- Banco de dados: PostgreSQL
-- Hospedagem do banco: Neon
-- Finalidade: Projeto educacional e experimental
-- =====================================================

-- Executar em um banco novo, destinado ao projeto.

BEGIN;

-- =====================================================
-- TABELA: USUARIOS
-- Armazena os dados cadastrais dos usuarios.
-- A coluna senha destina-se ao armazenamento de hashes
-- gerados pela aplicacao utilizando Argon2id.
-- =====================================================

CREATE TABLE public.usuarios (
    id SERIAL PRIMARY KEY,
    nome VARCHAR(100) NOT NULL,
    email VARCHAR(120) UNIQUE NOT NULL,
    senha VARCHAR(255) NOT NULL
);

-- =====================================================
-- TABELA: MOVIMENTACOES
-- Armazena receitas e despesas vinculadas aos usuarios.
-- =====================================================

CREATE TABLE public.movimentacoes (
    id SERIAL PRIMARY KEY,
    usuario_id INTEGER NOT NULL
        REFERENCES public.usuarios(id),
    tipo VARCHAR(10) NOT NULL
        CHECK (tipo IN ('entrada', 'saida')),
    categoria VARCHAR(50) NOT NULL,
    descricao TEXT,
    valor NUMERIC(10,2) NOT NULL
        CHECK (valor > 0),
    data_movimentacao DATE NOT NULL
        DEFAULT CURRENT_DATE
);

COMMIT;

-- =====================================================
-- RELACIONAMENTO
-- usuarios (1) : movimentacoes (N)
--
-- Um usuario pode possuir varias movimentacoes.
-- Cada movimentacao pertence a um unico usuario.
-- =====================================================
