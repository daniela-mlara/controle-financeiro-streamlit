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

    
    # Filtros financeiros
    df = df.copy()

    df["data_movimentacao"] = pd.to_datetime(
        df["data_movimentacao"]
    ).dt.date

    data_minima = df["data_movimentacao"].min()
    data_maxima = df["data_movimentacao"].max()

    usuario_id = st.session_state.usuario_id

    with st.expander("Filtros financeiros", expanded=True):

        col_inicio, col_fim = st.columns(2)

        with col_inicio:
            data_inicio = st.date_input(
                "Data inicial",
                value=data_minima,
                key=f"filtro_inicio_{usuario_id}"
            )

        with col_fim:
            data_fim = st.date_input(
                "Data final",
                value=data_maxima,
                key=f"filtro_fim_{usuario_id}"
            )

        col_tipo, col_categoria = st.columns(2)

        with col_tipo:
            tipo_filtro = st.selectbox(
                "Tipo de movimentação",
                ["Todos", "Entradas", "Saídas"],
                key=f"filtro_tipo_{usuario_id}"
            )

        with col_categoria:
            categorias_disponiveis = sorted(
                df["categoria"].unique().tolist()
            )

            categorias_filtro = st.multiselect(
                "Categorias",
                options=categorias_disponiveis,
                key=f"filtro_categorias_{usuario_id}",
                placeholder="Todas as categorias"
            )

    if data_inicio > data_fim:
        st.warning(
            "A data inicial não pode ser posterior "
            "à data final."
        )
        return

    df = df[
        (df["data_movimentacao"] >= data_inicio)
        & (df["data_movimentacao"] <= data_fim)
    ]

    if tipo_filtro == "Entradas":
        df = df[df["tipo"] == "entrada"]

    elif tipo_filtro == "Saídas":
        df = df[df["tipo"] == "saida"]

    if categorias_filtro:
        df = df[
            df["categoria"].isin(categorias_filtro)
        ]

    if df.empty:
        st.info(
            "Nenhuma movimentação encontrada "
            "para os filtros selecionados."
        )
        return

    st.caption(
        f"{len(df)} movimentação(ões) encontrada(s). "
        "Os indicadores e gráficos consideram "
        "os filtros selecionados."
    )
    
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



def atualizar_movimentacao(
    movimentacao_id, usuario_id, tipo, categoria,
    descricao, valor, data_movimentacao
):
    try:
        with closing(conectar()) as conn:
            with conn:
                with conn.cursor() as cursor:
                    cursor.execute(
                        """
                        UPDATE movimentacoes
                        SET tipo = %s,
                            categoria = %s,
                            descricao = %s,
                            valor = %s,
                            data_movimentacao = %s
                        WHERE id = %s
                          AND usuario_id = %s
                        """,
                        (
                            tipo,
                            categoria,
                            descricao,
                            valor,
                            data_movimentacao,
                            movimentacao_id,
                            usuario_id
                        )
                    )

                    registros = cursor.rowcount

        if registros == 1:
            st.success("Movimentação atualizada com sucesso!")
            return True

        st.warning("Movimentação não encontrada.")
        return False

    except psycopg2.IntegrityError as e:
        logger.warning(
            "Erro de integridade na atualização: %s",
            type(e).__name__
        )
        st.error("Verifique os dados informados.")
        return False

    except psycopg2.Error as e:
        logger.error(
            "Falha ao atualizar movimentação: %s",
            type(e).__name__
        )
        st.error("Não foi possível atualizar a movimentação.")
        return False


def tela_editar_movimentacao():
    st.subheader("Editar movimentação")

    usuario_id = st.session_state.usuario_id

    if usuario_id is None:
        st.error("Sessão inválida.")
        return

    try:
        df = buscar_movimentacoes(usuario_id)

    except (psycopg2.Error, pd.errors.DatabaseError) as e:
        logger.error(
            "Falha ao consultar movimentações: %s",
            type(e).__name__
        )
        st.error("Não foi possível carregar as movimentações.")
        return

    if df.empty:
        st.info("Nenhuma movimentação disponível para edição.")
        return

    opcoes = {
        int(linha["id"]): (
            f'#{linha["id"]} - {linha["categoria"]} - '
            f'R$ {linha["valor"]:.2f} - '
            f'{linha["data_movimentacao"]}'
        )
        for _, linha in df.iterrows()
    }

    movimentacao_id = st.selectbox(
        "Selecione a movimentação",
        options=list(opcoes.keys()),
        format_func=lambda item: opcoes[item],
        key="selecionar_edicao"
    )

    registro = df.loc[
        df["id"] == movimentacao_id
    ].iloc[0]

    tipos = ["entrada", "saida"]

    categorias = [
        "Salário",
        "Alimentação",
        "Transporte",
        "Moradia",
        "Lazer",
        "Saúde",
        "Educação",
        "Outros"
    ]

    if registro["categoria"] not in categorias:
        categorias.append(registro["categoria"])

    with st.form(
        key=f"editar_{usuario_id}_{movimentacao_id}"
    ):
        tipo = st.selectbox(
            "Tipo",
            tipos,
            index=tipos.index(registro["tipo"])
        )

        categoria = st.selectbox(
            "Categoria",
            categorias,
            index=categorias.index(registro["categoria"])
        )

        descricao = st.text_input(
            "Descrição",
            value=(
                ""
                if pd.isna(registro["descricao"])
                else str(registro["descricao"])
            )
        )

        valor = st.number_input(
            "Valor",
            min_value=0.01,
            max_value=99999999.99,
            value=float(registro["valor"]),
            step=0.01,
            format="%.2f"
        )

        data_movimentacao = st.date_input(
            "Data",
            value=pd.to_datetime(
                registro["data_movimentacao"]
            ).date()
        )

        salvar = st.form_submit_button(
            "Salvar alterações"
        )

        if salvar:
            atualizar_movimentacao(
                movimentacao_id,
                usuario_id,
                tipo,
                categoria,
                descricao,
                valor,
                data_movimentacao
            )



def excluir_movimentacao(movimentacao_id, usuario_id):
    try:
        with closing(conectar()) as conn:
            with conn:
                with conn.cursor() as cursor:
                    cursor.execute(
                        """
                        DELETE FROM movimentacoes
                        WHERE id = %s
                          AND usuario_id = %s
                        """,
                        (movimentacao_id, usuario_id)
                    )

                    registros = cursor.rowcount

        if registros == 1:
            return True

        st.warning("Movimentação não encontrada.")
        return False

    except psycopg2.Error as e:
        logger.error(
            "Falha ao excluir movimentação: %s",
            type(e).__name__
        )

        st.error("Não foi possível excluir a movimentação.")
        return False


def tela_excluir_movimentacao():
    st.subheader("Excluir movimentação")

    usuario_id = st.session_state.usuario_id

    if usuario_id is None:
        st.error("Sessão inválida.")
        return

    chave_mensagem = f"exclusao_sucesso_{usuario_id}"

    if st.session_state.pop(chave_mensagem, False):
        st.success("Movimentação excluída com sucesso!")

    try:
        df = buscar_movimentacoes(usuario_id)

    except (psycopg2.Error, pd.errors.DatabaseError) as e:
        logger.error(
            "Falha ao consultar movimentações: %s",
            type(e).__name__
        )

        st.error("Não foi possível carregar as movimentações.")
        return

    if df.empty:
        st.info("Nenhuma movimentação disponível para exclusão.")
        return

    opcoes = {
        int(linha["id"]): (
            f'#{linha["id"]} - {linha["categoria"]} - '
            f'R$ {linha["valor"]:.2f} - '
            f'{linha["data_movimentacao"]}'
        )
        for _, linha in df.iterrows()
    }

    movimentacao_id = st.selectbox(
        "Selecione a movimentação",
        options=list(opcoes.keys()),
        format_func=lambda item: opcoes[item],
        key=f"selecionar_exclusao_{usuario_id}"
    )

    registro = df.loc[
        df["id"] == movimentacao_id
    ].iloc[0]

    st.markdown("### Dados da movimentação")

    st.write("Tipo:", registro["tipo"])
    st.write("Categoria:", registro["categoria"])
    st.write(
        "Descrição:",
        "" if pd.isna(registro["descricao"])
        else registro["descricao"]
    )
    st.write("Valor:", f'R$ {registro["valor"]:.2f}')
    st.write("Data:", registro["data_movimentacao"])

    st.warning(
        "A exclusão é definitiva e não poderá ser desfeita."
    )

    with st.form(
        key=f"excluir_{usuario_id}_{movimentacao_id}"
    ):
        confirmar = st.checkbox(
            "Confirmo que desejo excluir esta movimentação."
        )

        excluir = st.form_submit_button(
            "Excluir movimentação",
            type="primary"
        )

        if excluir:
            if not confirmar:
                st.warning("Confirme a exclusão para continuar.")

            elif excluir_movimentacao(
                movimentacao_id,
                usuario_id
            ):
                st.session_state[chave_mensagem] = True
                st.rerun()



def app_principal():
    st.sidebar.title("Menu")

    st.sidebar.write(
        f"Usuário: {st.session_state.usuario_nome}"
    )

    menu = st.sidebar.radio(
        "Navegação",
        [
            "Dashboard",
            "Nova movimentação",
            "Editar movimentação",
            "Excluir movimentação"
        ]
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

    elif menu == "Editar movimentação":
        tela_editar_movimentacao()

    elif menu == "Excluir movimentação":
        tela_excluir_movimentacao()


if not st.session_state.logado:
    aba1, aba2 = st.tabs(["Login", "Criar conta"])

    with aba1:
        tela_login()

    with aba2:
        tela_cadastro()

else:
    app_principal()
