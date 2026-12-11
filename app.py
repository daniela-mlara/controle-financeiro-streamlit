import streamlit as st
import psycopg2
import pandas as pd
import plotly.express as px
import logging
from datetime import date
from contextlib import closing
from argon2 import PasswordHasher
from argon2.exceptions import (
    HashingError,
    VerificationError,
    InvalidHashError
)

ph = PasswordHasher()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

st.set_page_config(
    page_title="Controle Financeiro",
    page_icon="💰",
    layout="wide"
)

def conectar():
    return psycopg2.connect(
        host=st.secrets["DB_HOST"],
        database=st.secrets["DB_NAME"],
        user=st.secrets["DB_USER"],
        password=st.secrets["DB_PASSWORD"],
        port=st.secrets["DB_PORT"],
        sslmode="require"
    )


def cadastrar_usuario(nome, email, senha):
    nome = nome.strip()
    email = email.strip()

    if not nome or not email:
        st.warning("Preencha todos os campos.")
        return

    if len(senha) < 15:
        st.warning("A senha deve possuir pelo menos 15 caracteres.")
        return

    try:
        senha_hash = ph.hash(senha)

        with closing(conectar()) as conn:
            with conn:
                with conn.cursor() as cursor:
                    cursor.execute(
                        """
                        INSERT INTO usuarios (nome, email, senha)
                        VALUES (%s, %s, %s)
                        """,
                        (nome, email, senha_hash)
                    )

        st.success("Usuário cadastrado com sucesso!")

    except psycopg2.IntegrityError:
        st.error("Não foi possível cadastrar o usuário. Verifique os dados informados.")

    except (psycopg2.Error, HashingError):
        st.error("Não foi possível concluir o cadastro.")


def autenticar(email, senha):
    with closing(conectar()) as conn:
        with conn.cursor() as cursor:
            cursor.execute(
                """
                SELECT id, nome, senha
                FROM usuarios
                WHERE email = %s
                """,
                (email.strip(),)
            )

            usuario = cursor.fetchone()

    if usuario is None:
        return None

    usuario_id, nome, senha_hash = usuario

    if not senha_hash or not senha_hash.startswith("$argon2id$"):
        return None

    try:
        ph.verify(senha_hash, senha)
        return usuario_id, nome

    except (VerificationError, InvalidHashError):
        return None


def registrar_movimentacao(
    usuario_id, tipo, categoria, descricao,
    valor, data_movimentacao
):
    try:
        with closing(conectar()) as conn:
            with conn:
                with conn.cursor() as cursor:
                    cursor.execute(
                        """
                        INSERT INTO movimentacoes (
                            usuario_id,
                            tipo,
                            categoria,
                            descricao,
                            valor,
                            data_movimentacao
                        )
                        VALUES (%s, %s, %s, %s, %s, %s)
                        """,
                        (
                            usuario_id,
                            tipo,
                            categoria,
                            descricao,
                            valor,
                            data_movimentacao
                        )
                    )

        st.success("Movimentação registrada com sucesso!")

    except psycopg2.IntegrityError as e:
        logger.warning(
            "Violação de integridade ao registrar movimentação: %s",
            type(e).__name__
        )
        st.error("Verifique os dados da movimentação.")

    except psycopg2.Error as e:
        logger.error(
            "Falha ao registrar movimentação: %s",
            type(e).__name__
        )
        st.error(
            "Não foi possível registrar a movimentação. "
            "Tente novamente."
        )



def buscar_movimentacoes(usuario_id):
    query = """
        SELECT
            id,
            tipo,
            categoria,
            descricao,
            valor,
            data_movimentacao
        FROM movimentacoes
        WHERE usuario_id = %s
        ORDER BY data_movimentacao DESC
    """

    with closing(conectar()) as conn:
        df = pd.read_sql_query(
            query,
            conn,
            params=(usuario_id,)
        )

    return df


# Inicialização do estado da sessão
if "logado" not in st.session_state:
    st.session_state.logado = False

if "usuario_id" not in st.session_state:
    st.session_state.usuario_id = None

if "usuario_nome" not in st.session_state:
    st.session_state.usuario_nome = None


def tela_login():
    st.title("💰 Controle Financeiro Pessoal")
    st.subheader("Login")

    email = st.text_input("E-mail")
    senha = st.text_input("Senha", type="password")

    if st.button("Entrar"):

        if not email.strip() or not senha:
            st.warning("Informe o e-mail e a senha.")
            return

        try:
            usuario = autenticar(email, senha)

            if usuario:
                st.session_state.logado = True
                st.session_state.usuario_id = usuario[0]
                st.session_state.usuario_nome = usuario[1]

                st.rerun()

            else:
                st.error("E-mail ou senha inválidos.")

        except psycopg2.Error:
            st.error("Não foi possível realizar o login. Tente novamente.")


def tela_cadastro():
    st.subheader("Criar conta")

    nome = st.text_input("Nome completo")
    email = st.text_input("E-mail de cadastro")
    senha = st.text_input("Senha de cadastro", type="password")

    if st.button("Cadastrar"):
        if nome and email and senha:
            cadastrar_usuario(nome, email, senha)
        else:
            st.warning("Preencha todos os campos.")


def tela_nova_movimentacao():
    st.subheader("Nova movimentação")

    tipo = st.selectbox("Tipo", ["entrada", "saida"])

    categoria = st.selectbox(
        "Categoria",
        [
            "Salário",
            "Alimentação",
            "Transporte",
            "Moradia",
            "Lazer",
            "Saúde",
            "Educação",
            "Outros"
        ]
    )

    descricao = st.text_input("Descrição")
    valor = st.number_input("Valor", min_value=0.01, step=10.0)
    data_movimentacao = st.date_input("Data", value=date.today())

    if st.button("Salvar movimentação"):
        registrar_movimentacao(
            st.session_state.usuario_id,
            tipo,
            categoria,
            descricao,
            valor,
            data_movimentacao
        )


def tela_dashboard():
    st.subheader("Dashboard financeiro")

    try:
        df = buscar_movimentacoes(
            st.session_state.usuario_id
        )

    except (psycopg2.Error, pd.errors.DatabaseError) as e:
        logger.error(
            "Falha ao consultar movimentações: %s",
            type(e).__name__
        )
        st.error(
            "Não foi possível carregar os dados financeiros. "
            "Tente novamente."
        )
        return


    if df.empty:
        st.info("Nenhuma movimentação cadastrada.")
        return

    total_entradas = df[df["tipo"] == "entrada"]["valor"].sum()
    total_saidas = df[df["tipo"] == "saida"]["valor"].sum()
    saldo = total_entradas - total_saidas

    col1, col2, col3 = st.columns(3)

    col1.metric("Entradas", f"R$ {total_entradas:,.2f}")
    col2.metric("Saídas", f"R$ {total_saidas:,.2f}")
    col3.metric("Saldo", f"R$ {saldo:,.2f}")

    st.markdown("### Movimentações")
    st.dataframe(df, use_container_width=True)

    resumo_categoria = (
        df.groupby(["categoria", "tipo"])["valor"]
        .sum()
        .reset_index()
    )

    grafico_barra = px.bar(
        resumo_categoria,
        x="categoria",
        y="valor",
        color="tipo",
        barmode="group",
        title="Movimentações por categoria"
    )

    st.plotly_chart(grafico_barra, use_container_width=True)

    resumo_tipo = (
        df.groupby("tipo")["valor"]
        .sum()
        .reset_index()
    )

    grafico_pizza = px.pie(
        resumo_tipo,
        names="tipo",
        values="valor",
        title="Entradas x Saídas"
    )

    st.plotly_chart(grafico_pizza, use_container_width=True)


def app_principal():
    st.sidebar.title("Menu")
    st.sidebar.write(f"Usuário: {st.session_state.usuario_nome}")

    menu = st.sidebar.radio(
        "Navegação",
        ["Dashboard", "Nova movimentação"]
    )

    if st.sidebar.button("Sair"):
        st.session_state.logado = False
        st.session_state.usuario_id = None
        st.session_state.usuario_nome = None
        st.rerun()

    if menu == "Dashboard":
        tela_dashboard()

    elif menu == "Nova movimentação":
        tela_nova_movimentacao()


if not st.session_state.logado:
    aba1, aba2 = st.tabs(["Login", "Criar conta"])

    with aba1:
        tela_login()

    with aba2:
        tela_cadastro()

else:
    app_principal()
