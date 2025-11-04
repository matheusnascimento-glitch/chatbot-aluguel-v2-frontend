import streamlit as st
import requests
import json
import time
import html
import re
from datetime import datetime

# Configuração da página
st.set_page_config(
    page_title="Chatbot V2 - API Real",
    page_icon="🚗",
    layout="wide"
)

# CSS customizado
st.markdown("""
<style>
.main-header {
    background: linear-gradient(90deg, #27ae60, #229954);
    padding: 1rem;
    border-radius: 10px;
    color: white;
    text-align: center;
    margin-bottom: 2rem;
}

.chat-message {
    padding: 1rem;
    border-radius: 10px;
    margin: 0.5rem 0;
}

.user-message {
    background-color: #3498db;
    color: white;
    margin-left: 20%;
}

.bot-message {
    background-color: #f8f9fa;
    border: 1px solid #dee2e6;
    margin-right: 20%;
}

.api-config {
    background-color: #ecf0f1;
    padding: 1rem;
    border-radius: 5px;
    margin-bottom: 1rem;
}
</style>
""", unsafe_allow_html=True)

# Inicialização do estado
if 'messages' not in st.session_state:
    st.session_state.messages = []
if 'session_id' not in st.session_state:
    st.session_state.session_id = f"real_session_{int(time.time())}"
if 'api_url' not in st.session_state:
    st.session_state.api_url = ""
if 'api_key' not in st.session_state:
    st.session_state.api_key = ""

def clean_bot_response(response_text):
    """
    Limpa a resposta do bot removendo JSON malformado e HTML entities
    """
    if not response_text:
        return response_text
    
    # Primeiro, verifica se contém HTML entities
    if '&quot;' in response_text or '&amp;' in response_text:
        # Decodifica HTML entities múltiplas vezes se necessário
        cleaned = response_text
        for _ in range(3):
            old_cleaned = cleaned
            cleaned = html.unescape(cleaned)
            if old_cleaned == cleaned:
                break
    else:
        cleaned = response_text
    
    # Verifica se é um JSON malformado
    if (cleaned.strip().startswith('{') and '"type"' in cleaned and '"question"' in cleaned):
        try:
            # Padrões para extrair a question
            patterns = [
                r'"question"\s*:\s*"(.*?)"\s*(?:,|\})',
                r'"question"\s*:\s*"(.*?)"\s*,\s*"',
                r'"question"\s*:\s*"(.*?)"$',
                r'"question"\s*:\s*"(.*?)"\s*\}',
            ]
            
            for pattern in patterns:
                match = re.search(pattern, cleaned, re.DOTALL)
                if match:
                    question_content = match.group(1)
                    # Limpa escapes
                    question_content = question_content.replace('\\n', '\n')
                    question_content = question_content.replace('\\"', '"')
                    return question_content.strip()
            
            # Fallback: tenta parsear como JSON
            try:
                json_start = cleaned.find('{')
                json_end = cleaned.rfind('}') + 1
                if json_start >= 0 and json_end > json_start:
                    json_str = cleaned[json_start:json_end]
                    parsed = json.loads(json_str)
                    if 'question' in parsed:
                        return parsed['question']
            except json.JSONDecodeError:
                pass
                
        except Exception:
            pass
    
    return cleaned

def send_message_to_api(api_url, api_key, session_id, message):
    """Envia mensagem para a API real"""
    try:
        # Endpoint baseado na estrutura do seu backend
        endpoint = f"{api_url.rstrip('/')}/chat"
        
        payload = {
            "CustomerId": session_id,
            "Question": message
        }
        
        headers = {
            "Content-Type": "application/json",
            "x-api-key": api_key
        }
        
        response = requests.post(endpoint, json=payload, headers=headers, timeout=60)
        
        if response.status_code == 200:
            return response.json(), None
        else:
            return None, f"Erro HTTP {response.status_code}: {response.text}"
            
    except requests.exceptions.Timeout:
        return None, "Timeout: API não respondeu em 60 segundos"
    except requests.exceptions.ConnectionError:
        return None, "Erro de conexão: Verifique se a API está rodando"
    except Exception as e:
        return None, f"Erro: {str(e)}"

# Header
st.markdown("""
<div class="main-header">
    <h1>🚗 Chatbot V2 - API Real</h1>
    <p>Conecte com sua API Gateway real</p>
</div>
""", unsafe_allow_html=True)

# Configuração da API
st.markdown("""
<div class="api-config">
    <h3>🔧 Configuração da API</h3>
</div>
""", unsafe_allow_html=True)

api_url = st.text_input(
    "URL da API Gateway:",
    value=st.session_state.api_url,
    placeholder="https://your-api-id.execute-api.region.amazonaws.com/stage",
    help="Cole aqui a URL do seu API Gateway (output do CDK deploy)"
)

api_key = st.text_input(
    "API Key:",
    value=st.session_state.api_key,
    type="password",
    placeholder="Sua API Key aqui",
    help="API Key necessária para autenticação"
)

if api_url != st.session_state.api_url:
    st.session_state.api_url = api_url
if api_key != st.session_state.api_key:
    st.session_state.api_key = api_key

# Teste de conectividade
col1, col2, col3 = st.columns(3)

with col1:
    if st.button("🔍 Testar Conexão"):
        if api_url and api_key:
            with st.spinner("Testando conexão..."):
                try:
                    # Testa com uma mensagem simples
                    test_response, error = send_message_to_api(api_url, api_key, "test_session", "oi")
                    if error:
                        st.error(f"❌ {error}")
                    else:
                        st.success("✅ API funcionando!")
                except Exception as e:
                    st.error(f"❌ Erro de conexão: {str(e)}")
        else:
            st.warning("⚠️ Digite a URL da API e API Key primeiro")

with col2:
    if st.button("🗑️ Limpar Chat"):
        st.session_state.messages = []
        st.rerun()

with col3:
    st.info(f"Session: {st.session_state.session_id}")

st.markdown("---")

# Layout do chat
col_chat, col_info = st.columns([3, 1])

with col_chat:
    st.subheader("💬 Chat")
    
    # Exibir mensagens
    for message in st.session_state.messages:
        if message["role"] == "user":
            st.markdown(f"""
            <div class="chat-message user-message">
                <strong>Você:</strong> {message["content"]}
            </div>
            """, unsafe_allow_html=True)
        
        elif message["role"] == "assistant":
            st.markdown(f"""
            <div class="chat-message bot-message">
                <strong>Bot:</strong> {message["content"]}
            </div>
            """, unsafe_allow_html=True)
        
        elif message["role"] == "error":
            st.error(f"Erro: {message['content']}")

    if not (api_url and api_key):
        st.info("👆 Configure a URL da API e API Key acima para começar")

with col_info:
    st.subheader("📋 Informações")
    
    st.markdown("**Status da API:**")
    if api_url and api_key:
        st.success("🟢 Configurada")
    elif api_url:
        st.warning("🟡 Falta API Key")
    else:
        st.error("🔴 Não configurada")



# Input de mensagem (fora das colunas)
if api_url and api_key:
    user_input = st.chat_input("Digite sua mensagem...")
    
    if user_input:
        # Adiciona mensagem do usuário
        st.session_state.messages.append({
            "role": "user", 
            "content": user_input
        })
        
        # Envia para API
        with st.spinner("Enviando mensagem..."):
            response_data, error = send_message_to_api(
                st.session_state.api_url,
                st.session_state.api_key,
                st.session_state.session_id, 
                user_input
            )
            
            if error:
                st.session_state.messages.append({
                    "role": "error",
                    "content": error
                })
            else:
                # Processa resposta da API
                if response_data and "output" in response_data:
                    output = response_data["output"]
                    question = output.get("question", "Sem resposta")
                    # Limpa a resposta antes de exibir
                    cleaned_question = clean_bot_response(question)
                    st.session_state.messages.append({
                        "role": "assistant",
                        "content": cleaned_question
                    })
                else:
                    st.session_state.messages.append({
                        "role": "assistant",
                        "content": f"Resposta da API: {json.dumps(response_data, indent=2)}"
                    })
        
        st.rerun() # Envia para API
        with st.spinner("Enviando mensagem..."):
            response_data, error = send_message_to_api(
                st.session_state.api_url,
                st.session_state.api_key,
                st.session_state.session_id, 
                user_input
            )
            
            if error:
                st.session_state.messages.append({
                    "role": "error",
                    "content": error
                })
            else:
                # Processa resposta da API
                if response_data and "output" in response_data:
                    output = response_data["output"]
                    question = output.get("question", "Sem resposta")
                    # Limpa a resposta antes de exibir
                    cleaned_question = clean_bot_response(question)
                    st.session_state.messages.append({
                        "role": "assistant",
                        "content": cleaned_question
                    })
                else:
                    st.session_state.messages.append({
                        "role": "assistant",
                        "content": f"Resposta da API: {json.dumps(response_data, indent=2)}"
                    })
        
        st.rerun()