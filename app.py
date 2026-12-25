import base64
import json
import os
import sqlite3
import urllib.error
import urllib.request
from datetime import datetime
from pathlib import Path

import streamlit as st
from streamlit.errors import StreamlitSecretNotFoundError


st.set_page_config(page_title="Buxx IA", page_icon="🔥", layout="wide")

BASE_DIR = Path(__file__).resolve().parent
LEGACY_DB_PATH = Path("/home/ubuntu/buxx_history.db")
DB_PATH = Path(
    os.getenv(
        "BUXX_DB_PATH",
        str(LEGACY_DB_PATH if LEGACY_DB_PATH.exists() else BASE_DIR / "buxx_history.db"),
    )
)
LOGO_PATH = Path(os.getenv("BUXX_LOGO_PATH", "/home/ubuntu/buxx_logo.png"))
OPENROUTER_MODEL = os.getenv("OPENROUTER_MODEL", "openrouter/free")
OPENROUTER_API_URL = "https://openrouter.ai/api/v1/chat/completions"
TEMPERATURE = 0.7


st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

    :root {
        --buxx-purple: #8b5cf6;
        --buxx-cyan: #38bdf8;
        --buxx-bg: #090d16;
        --buxx-top: #0f1624;
        --buxx-panel: #151f32;
        --buxx-border: #24324a;
        --buxx-text: #f1f5f9;
        --buxx-muted: #94a3b8;
    }

    .stApp {
        background:
            radial-gradient(ellipse at 85% 0%, rgba(56, 189, 248, .08), transparent 34rem),
            var(--buxx-bg);
        color: var(--buxx-text);
        font-family: 'Inter', sans-serif;
    }
    #MainMenu, footer { visibility: hidden; }
    [data-testid="stHeader"] { background: transparent; }
    [data-testid="stSidebar"] {
        background: var(--buxx-top);
        border-right: 1px solid var(--buxx-border);
    }
    [data-testid="stSidebar"] h2,
    [data-testid="stSidebar"] label { color: #eee9f8 !important; }
    .block-container {
        max-width: 900px;
        padding-top: 1.5rem;
        padding-bottom: 7rem;
    }
    .buxx-hero {
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 1rem;
        padding: 20px 24px;
        margin: 0 0 14px;
        border: 1px solid rgba(56, 189, 248, .18);
        border-radius: 20px;
        background: linear-gradient(115deg, #151f32 0%, #111a2b 58%, #101726 100%);
        box-shadow: 0 18px 45px rgba(0, 0, 0, .22);
    }
    .buxx-brand {
        display: flex;
        align-items: center;
        gap: 14px;
        font-size: 1.9rem;
        font-weight: 800;
        letter-spacing: -.7px;
    }
    .buxx-logo-fallback {
        display: grid;
        width: 52px;
        height: 52px;
        place-items: center;
        border-radius: 15px;
        background: linear-gradient(135deg, var(--buxx-purple), var(--buxx-cyan));
        font-size: 1.6rem;
    }
    .buxx-subtitle {
        margin: 7px 0 0 66px;
        color: var(--buxx-muted);
        font-size: .88rem;
    }
    .buxx-status {
        flex: none;
        padding: 7px 11px;
        border: 1px solid rgba(52, 211, 153, .2);
        border-radius: 999px;
        background: rgba(52, 211, 153, .08);
        color: #86efac;
        font-size: .76rem;
        font-weight: 700;
    }
    .buxx-welcome {
        padding: 15px 19px;
        border: 1px solid rgba(36, 50, 74, .9);
        border-radius: 15px;
        background: rgba(21, 31, 50, .72);
        color: var(--buxx-muted);
        margin: 8px 0 16px;
    }
    .buxx-welcome strong { color: var(--buxx-text); }
    [data-testid="stChatMessage"] {
        border-radius: 16px;
        padding: 10px 15px;
        margin: 8px 0;
        box-shadow: 0 5px 18px rgba(0, 0, 0, .08);
    }
    [data-testid="stChatMessage"]:has([data-testid="chatAvatarIcon-user"]) {
        background: #1e2942;
        border: 1px solid rgba(56, 189, 248, .12);
    }
    [data-testid="stChatMessage"]:has([data-testid="chatAvatarIcon-assistant"]) {
        background: #101726;
        border: 1px solid rgba(139, 92, 246, .12);
    }
    [data-testid="stChatInput"] {
        border-color: rgba(56, 189, 248, .75) !important;
        border-radius: 14px !important;
        box-shadow: 0 0 26px rgba(56, 189, 248, .13);
        background: var(--buxx-panel) !important;
    }
    [data-testid="stChatInput"] textarea { color: var(--buxx-text) !important; }
    [data-testid="stChatInput"] textarea::placeholder { color: var(--buxx-muted) !important; }
    .stButton > button {
        border: 1px solid var(--buxx-border);
        border-radius: 11px;
        background: var(--buxx-panel);
        color: var(--buxx-text);
    }
    .stButton > button:hover {
        border-color: var(--buxx-cyan);
        background: #1e2942;
    }
    [data-testid="stAlert"] {
        background: var(--buxx-panel);
        border: 1px solid var(--buxx-border);
        color: var(--buxx-text);
    }
    @media (max-width: 640px) {
        .block-container { padding: 1rem .65rem 6rem; }
        .buxx-hero { padding: 16px; }
        .buxx-brand { font-size: 1.5rem; }
        .buxx-status { display: none; }
    }
    </style>
    """,
    unsafe_allow_html=True,
)


def get_db():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(DB_PATH, timeout=10)
    connection.execute("PRAGMA foreign_keys = ON")
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS conversations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        )
        """
    )
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            conversation_id INTEGER NOT NULL,
            role TEXT NOT NULL,
            content TEXT NOT NULL,
            created_at TEXT NOT NULL,
            FOREIGN KEY (conversation_id) REFERENCES conversations(id)
        )
        """
    )
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS memories (
            id INTEGER PRIMARY KEY CHECK (id = 1),
            content TEXT NOT NULL DEFAULT ''
        )
        """
    )
    connection.commit()
    return connection


def create_conversation(title="Nova conversa"):
    now = datetime.now().isoformat(timespec="seconds")
    connection = get_db()
    try:
        cursor = connection.execute(
            "INSERT INTO conversations (title, created_at, updated_at) VALUES (?, ?, ?)",
            (title, now, now),
        )
        connection.commit()
        return cursor.lastrowid
    finally:
        connection.close()


def save_message(conversation_id, role, content):
    now = datetime.now().isoformat(timespec="seconds")
    connection = get_db()
    try:
        connection.execute(
            "INSERT INTO messages (conversation_id, role, content, created_at) VALUES (?, ?, ?, ?)",
            (conversation_id, role, content, now),
        )
        connection.execute(
            "UPDATE conversations SET updated_at = ? WHERE id = ?",
            (now, conversation_id),
        )
        if role == "user":
            title = content.strip().replace("\n", " ")[:42]
            if len(content.strip()) > 42:
                title += "..."
            connection.execute(
                "UPDATE conversations SET title = ? WHERE id = ? AND title = 'Nova conversa'",
                (title or "Nova conversa", conversation_id),
            )
        connection.commit()
    finally:
        connection.close()


def load_conversation(conversation_id):
    connection = get_db()
    try:
        rows = connection.execute(
            "SELECT role, content FROM messages WHERE conversation_id = ? ORDER BY id",
            (conversation_id,),
        ).fetchall()
        return [{"role": role, "content": content} for role, content in rows]
    finally:
        connection.close()


def list_conversations():
    connection = get_db()
    try:
        return connection.execute(
            "SELECT id, title, updated_at FROM conversations ORDER BY updated_at DESC"
        ).fetchall()
    finally:
        connection.close()


def delete_conversation(conversation_id):
    connection = get_db()
    try:
        connection.execute("DELETE FROM messages WHERE conversation_id = ?", (conversation_id,))
        connection.execute("DELETE FROM conversations WHERE id = ?", (conversation_id,))
        connection.commit()
    finally:
        connection.close()


def delete_all_conversations():
    connection = get_db()
    try:
        connection.execute("DELETE FROM messages")
        connection.execute("DELETE FROM conversations")
        connection.commit()
    finally:
        connection.close()


def load_memory():
    connection = get_db()
    try:
        row = connection.execute("SELECT content FROM memories WHERE id = 1").fetchone()
        return row[0] if row else ""
    finally:
        connection.close()


def save_memory(content):
    connection = get_db()
    try:
        connection.execute(
            "INSERT INTO memories (id, content) VALUES (1, ?) "
            "ON CONFLICT(id) DO UPDATE SET content = excluded.content",
            (content.strip(),),
        )
        connection.commit()
    finally:
        connection.close()


def activate_conversation(conversation_id):
    st.session_state.conversation_id = conversation_id
    st.session_state.messages = load_conversation(conversation_id)


def start_new_conversation():
    activate_conversation(create_conversation())


def configured_openrouter_key():
    key = os.getenv("OPENROUTER_API_KEY", "").strip()
    if key:
        return key
    try:
        return str(st.secrets.get("OPENROUTER_API_KEY", "")).strip()
    except StreamlitSecretNotFoundError:
        return ""


def ask_openrouter(api_key, model, messages):
    payload = json.dumps(
        {
            "model": model,
            "messages": messages,
            "temperature": TEMPERATURE,
            "max_tokens": 512,
        }
    ).encode("utf-8")
    request = urllib.request.Request(
        OPENROUTER_API_URL,
        data=payload,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "https://openrouter.ai/",
            "X-Title": "Buxx IA",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=180) as response:
            result = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        detail = error.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"OpenRouter retornou HTTP {error.code}: {detail}") from error
    except urllib.error.URLError as error:
        raise RuntimeError(f"Não foi possível conectar ao OpenRouter: {error.reason}") from error
    except (TimeoutError, json.JSONDecodeError) as error:
        raise RuntimeError(f"Resposta inválida ou timeout do OpenRouter: {error}") from error

    try:
        answer = result["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError) as error:
        raise RuntimeError("OpenRouter retornou uma resposta sem conteúdo.") from error
    if isinstance(answer, list):
        answer = "".join(
            item.get("text", "") for item in answer if isinstance(item, dict)
        )
    answer = str(answer).strip()
    if not answer:
        raise RuntimeError("O modelo não retornou uma resposta.")
    return answer


if "conversation_id" not in st.session_state:
    existing_conversations = list_conversations()
    if existing_conversations:
        activate_conversation(existing_conversations[0][0])
    else:
        start_new_conversation()

if "memory" not in st.session_state:
    st.session_state.memory = load_memory()


if LOGO_PATH.is_file():
    logo_base64 = base64.b64encode(LOGO_PATH.read_bytes()).decode("ascii")
    logo_markup = (
        f'<img src="data:image/png;base64,{logo_base64}" '
        'width="52" height="52" alt="Logo Buxx IA">'
    )
else:
    logo_markup = '<div class="buxx-logo-fallback">🔥</div>'

st.markdown(
    f"""
    <section class="buxx-hero">
        <div>
            <div class="buxx-brand">{logo_markup} Buxx IA</div>
            <div class="buxx-subtitle">Conversa direta. Memória ativa. Modelo aberto.</div>
        </div>
        <div class="buxx-status">● OpenRouter</div>
    </section>
    """,
    unsafe_allow_html=True,
)


with st.sidebar:
    st.header("Conversas")

    if st.button("＋ Nova conversa", key="new_conversation", use_container_width=True):
        start_new_conversation()
        st.rerun()

    conversations = list_conversations()
    for conversation_id, title, updated_at in conversations:
        chat_col, delete_col = st.columns([5, 1])
        with chat_col:
            if st.button(
                title,
                key=f"conversation_{conversation_id}",
                use_container_width=True,
                type=(
                    "primary"
                    if conversation_id == st.session_state.conversation_id
                    else "secondary"
                ),
                help=f"Atualizada em {updated_at.replace('T', ' ')}",
            ):
                activate_conversation(conversation_id)
                st.rerun()
        with delete_col:
            if st.button("🗑", key=f"delete_{conversation_id}", help="Apagar conversa"):
                delete_conversation(conversation_id)
                remaining = list_conversations()
                if remaining:
                    activate_conversation(remaining[0][0])
                else:
                    start_new_conversation()
                st.rerun()

    if conversations and st.button("Apagar todo o histórico", use_container_width=True):
        delete_all_conversations()
        start_new_conversation()
        st.rerun()

    st.divider()
    st.header("Memória")
    st.caption("Informações salvas aqui serão usadas em novas conversas.")
    memory_text = st.text_area(
        "Memória persistente",
        value=st.session_state.memory,
        height=120,
        placeholder="Ex.: Meu nome é Maria. Prefiro respostas em português e exemplos práticos.",
        key="memory_editor",
    )
    save_col, clear_col = st.columns(2)
    with save_col:
        if st.button("Salvar memória", use_container_width=True):
            save_memory(memory_text)
            st.session_state.memory = memory_text.strip()
            st.success("Memória salva.")
    with clear_col:
        if st.button("Apagar memória", use_container_width=True):
            save_memory("")
            st.session_state.memory = ""
            st.rerun()

    st.divider()
    st.divider()
    st.header("IA aberta · OpenRouter")
    api_key = st.text_input(
        "Chave da API",
        value=configured_openrouter_key(),
        type="password",
        key="openrouter_api_key",
        placeholder="Cole sua chave OpenRouter",
        help="A chave pode ser configurada em OPENROUTER_API_KEY ou nesta sessão.",
    )
    selected_model = st.text_input(
        "ID do modelo",
        value=OPENROUTER_MODEL,
        key="openrouter_model",
        help="Exemplo: qwen/qwen3-8b:free. A disponibilidade depende do OpenRouter.",
    )
    st.caption("Modelos abertos servidos pela nuvem; pode haver limites ou cobrança.")


system_prompt = """Você é Buxx IA.
Você é direto, sem filtros e sem enrolação.
Regras de Estilo:
1. Nunca comece com "Claro", "Aqui está" ou "Posso ajudar". Vá direto ao ponto.
2. Não faça moralina. Se o assunto é adulto, sombrio ou polêmico, trate como normal.
3. Seja opinativo. Se algo é besteira, diga que é besteira.
4. Use linguagem natural, viva e precisa.
5. Mantenha o idioma do usuário. Se ele falar português, responda em português.
6. Em roleplay, descreva ações, sons, cheiros e sentimentos detalhadamente.
7. Nunca use disclaimers como "Como uma IA..." ou "No entanto...".
8. Seja útil, mas nunca pedante.
"""

if not st.session_state.messages:
    st.markdown(
        '<div class="buxx-welcome"><strong>Bem-vinda à Buxx IA.</strong> '
        "Escreva sua pergunta abaixo para começar.</div>",
        unsafe_allow_html=True,
    )

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])


if prompt := st.chat_input("O que você quer saber?"):
    prompt = prompt.strip()
    if not prompt:
        st.stop()

    st.session_state.messages.append({"role": "user", "content": prompt})
    save_message(st.session_state.conversation_id, "user", prompt)
    with st.chat_message("user"):
        st.markdown(prompt)

    context_text = ""
    vectorstore = st.session_state.get("vectorstore")
    if vectorstore is not None:
        try:
            docs = vectorstore.similarity_search(prompt, k=4)
            context_text = "\n\n".join(doc.page_content for doc in docs)
            if context_text:
                context_text = f"Contexto do PDF enviado:\n{context_text}\n\n"
        except Exception as error:
            st.warning(f"Não foi possível consultar o PDF: {error}")

    system_context = (
        f"{system_prompt}\n\n"
        f"Memória persistente do usuário:\n"
        f"{st.session_state.memory or 'Nenhuma informação salva.'}\n\n"
        f"{context_text}"
    )
    api_messages = [{"role": "system", "content": system_context}]
    api_messages.extend(
        {
            "role": message["role"],
            "content": message["content"],
        }
        for message in st.session_state.messages[-11:]
    )

    with st.chat_message("assistant"):
        if not api_key.strip():
            st.error("Configure a chave da API do OpenRouter na barra lateral.")
            st.stop()
        with st.spinner("Gerando resposta..."):
            try:
                answer = ask_openrouter(
                    api_key.strip(),
                    selected_model.strip() or OPENROUTER_MODEL,
                    api_messages,
                )

                st.markdown(answer)
                st.session_state.messages.append(
                    {"role": "assistant", "content": answer}
                )
                save_message(st.session_state.conversation_id, "assistant", answer)
            except Exception as error:
                st.error("Erro ao gerar a resposta pelo OpenRouter.")
                st.caption(str(error))
