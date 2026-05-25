from fastapi import (
    FastAPI,
    UploadFile,
    File,
    Form
)

from fastapi.middleware.cors import CORSMiddleware

from sqlalchemy.orm import Session

from pydantic import BaseModel

import requests
import pandas as pd
import io
import traceback

from database import SessionLocal, engine
from models import Base, Conversation, Message

# =========================================================
# CREATE TABLES
# =========================================================

Base.metadata.create_all(bind=engine)

# =========================================================
# CONFIG
# =========================================================

OLLAMA_URL = "http://127.0.0.1:11434/api/chat"

MODEL = "deepseek-r1"

# =========================================================
# APP
# =========================================================

app = FastAPI()

# =========================================================
# CORS
# =========================================================

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# =========================================================
# HOME
# =========================================================

@app.get("/")
def home():

    return {
        "status": "online"
    }

# =========================================================
# CHAT
# =========================================================

@app.post("/chat")
async def chat(
    mensagem: str = Form(""),
    conversation_id: int = Form(None),
    file: UploadFile = File(None)
):

    db: Session = SessionLocal()

    try:

        # =================================================
        # NOVA CONVERSA
        # =================================================

        if not conversation_id:

            titulo = mensagem[:60]

            if file:
                titulo = f"📎 {file.filename}"

            conversation = Conversation(
                titulo=titulo
            )

            db.add(conversation)

            db.commit()

            db.refresh(conversation)

        else:

            conversation = db.query(
                Conversation
            ).filter(
                Conversation.id == conversation_id
            ).first()

        # =================================================
        # TEXTO USUÁRIO
        # =================================================

        texto_usuario = mensagem

        # =================================================
        # PROCESSA ARQUIVO
        # =================================================

        contexto_arquivo = ""

        if file:

            filename = file.filename.lower()

            # =============================================
            # EXCEL
            # =============================================

            if filename.endswith(
                (".xlsx", ".xls")
            ):

                contents = await file.read()

                df = pd.read_excel(
                    io.BytesIO(contents)
                )

                contexto_arquivo = f"""
                Nome do arquivo:
                {file.filename}

                Colunas:
                {', '.join(df.columns)}

                Quantidade de linhas:
                {len(df)}

                Primeiras linhas:
                {df.head(20).to_string()}
                """

            # =============================================
            # CSV
            # =============================================

            elif filename.endswith(".csv"):

                contents = await file.read()

                df = pd.read_csv(
                    io.BytesIO(contents)
                )

                contexto_arquivo = f"""
                Nome do arquivo:
                {file.filename}

                Colunas:
                {', '.join(df.columns)}

                Quantidade de linhas:
                {len(df)}

                Primeiras linhas:
                {df.head(20).to_string()}
                """

            # =============================================
            # TXT
            # =============================================

            elif filename.endswith(".txt"):

                contents = await file.read()

                texto = contents.decode(
                    "utf-8",
                    errors="ignore"
                )

                contexto_arquivo = f"""
                Nome do arquivo:
                {file.filename}

                Conteúdo:
                {texto[:10000]}
                """

            else:

                contexto_arquivo = f"""
                Arquivo enviado:
                {file.filename}

                Tipo não suportado
                para leitura automática.
                """

        # =================================================
        # SALVA USER
        # =================================================

        user_message = Message(
            conversation_id=conversation.id,
            role="user",
            content=texto_usuario or (
                f"📎 {file.filename}"
                if file else ""
            )
        )

        db.add(user_message)

        db.commit()

        # =================================================
        # HISTÓRICO
        # =================================================

        historico = db.query(Message).filter(
            Message.conversation_id == conversation.id
        ).order_by(
            Message.created_at.desc()
        ).limit(20).all()

        historico.reverse()

        # =================================================
        # CONTEXTO
        # =================================================

        messages_context = [
            {
                "role": "system",
                "content": """
                Você é uma IA brasileira.

                Responda sempre em português.

                Você possui memória da conversa.

                Você consegue analisar:
                - Excel
                - CSV
                - TXT

                Quando responder:
                - seja técnico
                - gere insights
                - explique os dados

                Quando retornar código:
                - utilize markdown
                - utilize blocos com ```
                - informe a linguagem
                """
            }
        ]

        # =================================================
        # HISTÓRICO MYSQL -> OLLAMA
        # =================================================

        for item in historico:

            messages_context.append({
                "role": item.role,
                "content": item.content
            })

        # =================================================
        # ARQUIVO
        # =================================================

        if contexto_arquivo:

            messages_context.append({
                "role": "user",
                "content": f"""
                O usuário enviou um arquivo.

                {contexto_arquivo}

                Pergunta do usuário:

                {mensagem}
                """
            })

        # =================================================
        # IA
        # =================================================

        payload = {
            "model": MODEL,
            "messages": messages_context,
            "stream": False
        }

        response = requests.post(
            OLLAMA_URL,
            json=payload,
            timeout=600
        )

        response.raise_for_status()

        result = response.json()

        resposta_ia = result["message"]["content"]

        # =================================================
        # SALVA IA
        # =================================================

        ai_message = Message(
            conversation_id=conversation.id,
            role="assistant",
            content=resposta_ia
        )

        db.add(ai_message)

        db.commit()

        return {
            "success": True,
            "conversation_id": conversation.id,
            "resposta": resposta_ia
        }

    except Exception as e:

        traceback.print_exc()

        return {
            "success": False,
            "erro": str(e)
        }

    finally:

        db.close()

# =========================================================
# CONVERSAS
# =========================================================

@app.get("/conversations")
def conversations():

    db = SessionLocal()

    conversations = db.query(
        Conversation
    ).order_by(
        Conversation.created_at.desc()
    ).all()
    
    db.close()

    return conversations
    

# =========================================================
# MENSAGENS
# =========================================================

@app.get("/messages/{conversation_id}")
def messages(conversation_id: int):

    db = SessionLocal()

    messages = db.query(Message).filter(
        Message.conversation_id == conversation_id
    ).order_by(
        Message.created_at.asc()
    ).all()
    
    db.close()

    return messages