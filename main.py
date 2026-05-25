from fastapi import (
    FastAPI,
    UploadFile,
    File,
    Form,
    Depends
)

from fastapi.middleware.cors import CORSMiddleware

from sqlalchemy.orm import Session
from sqlalchemy import text

import requests
import pandas as pd
import io
import traceback
import re

from database import (
    SessionLocal,
    engine,
    get_db
)

from models import (
    Base,
    Conversation,
    Message
)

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
# DATABASE SCHEMA
# =========================================================

DATABASE_SCHEMA = """
Você possui acesso ao banco de dados DRG.

Estrutura principal:

Tabela: drg

Colunas:
- id
- identificador_do_paciente
- plano
- codigo_da_instituicao
- nome_da_instituicao
- codigo_do_paciente
- data_de_nascimento
- sexo
- fonte_pagadora
- registro_de_paciente_da_mae
- mae_nao_identificada_no_drg_brasil
- uf
- municipio
- situacao_da_internacao
- leito
- carater_de_internacao
- procedencia_do_paciente
- data_da_autorizacao
- data_de_internacao
- data_prevista_da_alta
- data_da_alta
- condicao_da_alta
- hospital_de_internacao
- nome_do_hospital
- permanencia_prevista_internacao
- codigo_do_drg_admissional
- descricao_do_drg_admissional
- permanencia_prevista_na_alta
- percentil
- permanencia_real
- codigo_do_drg_brasil_refinado
- descricao_do_drg_brasil_refinado
- codigo_do_mdc
- descricao_do_mdc
- tipo_de_drg
- acomodacao
- cid_principal
- descricao_do_cid_principal
- internacao_sensivel_ao_cuidado_primario
- ventilacao_mecanica
- total_de_horas_com_ventilacao_mecanica
- codigo
- hospital_anterior
- uultima_internacao_a_30_dias_ou_menos
- internacao_e_uma_complicacao_ou_recaida_da_internacao_anterior
- internacao_e_responsavel_por_readmissao_em_30_dias
- internacao_e_responsavel_pela_complicacao_ou_recaida
- identificador_da_internacao_da_readmissao
- data_do_cadastro
- usuario_de_cadastro
- data_de_cadastro_da_alta
- usuario_de_cadastro_da_alta
- data_da_uultima_alteracao
- usuario_uultima_alteracao
- correcao_registro
- data_da_correcao
- usuario_da_correcao
- cnes_do_hospital_de_internacao
- idade_em_anos
- idade_em_meses
- idade_em_dias
- modalidade_de_cuidado_na_procedencia
- modalidade_de_cuidado_na_alta
- numero_do_registro
- numero_de_atendimento
- numero_da_autorizacao
- modalidade_da_internacao
- peso_do_drg_brasil_refinado
- paciente_internado_outras_vezes
- created_at
- updated_at

Relacionamentos:

Tabela: drg_cids_secundarios
- id
- drg_id
- ordem
- codigo
- nome

Relacionamento:
drg_cids_secundarios.drg_id = drg.id

------------------------------------------------------------

Tabela: drg_medicos
- id
- drg_id
- ordem
- nome
- uf
- tipo_de_atuacao
- responsavel_pelo_paciente
- crm
- especialidade

Relacionamento:
drg_medicos.drg_id = drg.id

------------------------------------------------------------

Tabela: drg_procedimentos
- id
- drg_id
- ordem
- codigo
- nome
- data_de_execucao
- data_final_de_execucao
- data_da_solicitacao
- data_da_autorizacao

Relacionamento:
drg_procedimentos.drg_id = drg.id

------------------------------------------------------------

Tabela: drg_procedimento_medicos
- id
- procedimento_id
- ordem
- nome
- uf
- tipo_de_atuacao
- crm
- especialidade

Relacionamento:
drg_procedimento_medicos.procedimento_id = drg_procedimentos.id

------------------------------------------------------------

Tabela: drg_condicoes_adquiridas
- id
- drg_id
- ordem
- data_de_ocorrencia
- codigo
- descricao
- medico_responsavel
- data_da_manifestacao
- grave

Relacionamento:
drg_condicoes_adquiridas.drg_id = drg.id

------------------------------------------------------------

Tabela: drg_suportes_ventilatorios
- id
- drg_id
- ordem
- tipo
- local
- data_inicial
- data_final
- tipo_invasivo

Relacionamento:
drg_suportes_ventilatorios.drg_id = drg.id

------------------------------------------------------------

Tabela: drg_suporte_condicoes
- id
- suporte_ventilatorio_id
- contexto
- ordem
- data_da_ocorrencia
- codigo_da_ca
- descricao_da_condicao_adquirida

Relacionamento:
drg_suporte_condicoes.suporte_ventilatorio_id = drg_suportes_ventilatorios.id

------------------------------------------------------------

Tabela: drg_sondas_vesicais
- id
- drg_id
- ordem
- local
- data_inicial
- data_final

Relacionamento:
drg_sondas_vesicais.drg_id = drg.id

------------------------------------------------------------

Tabela: drg_sonda_condicoes
- id
- sonda_vesical_id
- contexto
- ordem
- data_da_ocorrencia
- codigo_da_ca
- descricao_da_condicao_adquirida

Relacionamento:
drg_sonda_condicoes.sonda_vesical_id = drg_sondas_vesicais.id

------------------------------------------------------------

Tabela: drg_cateteres_centrais
- id
- drg_id
- ordem
- local
- data_inicial
- data_final

Relacionamento:
drg_cateteres_centrais.drg_id = drg.id

------------------------------------------------------------

Tabela: drg_cateter_condicoes
- id
- cateter_central_id
- contexto
- ordem
- data_da_ocorrencia
- codigo_da_ca
- descricao_da_condicao_adquirida

Relacionamento:
drg_cateter_condicoes.cateter_central_id = drg_cateteres_centrais.id

------------------------------------------------------------

Tabela: drg_dispositivos_terapeuticos
- id
- drg_id
- ordem
- local
- dispositivo
- periodo_inicial
- periodo_final
- periodo_inicial_da_passagem_do_cti_associada
- periodo_final_da_passagem_do_cti_associada

Relacionamento:
drg_dispositivos_terapeuticos.drg_id = drg.id

------------------------------------------------------------

Tabela: drg_analises
- id
- drg_id
- ordem
- data
- descricao

Relacionamento:
drg_analises.drg_id = drg.id

------------------------------------------------------------

Tabela: drg_falhas_estrutura_processo
- id
- drg_id
- ordem
- falha
- data_inicial
- data_final
- origem
- tempo

Relacionamento:
drg_falhas_estrutura_processo.drg_id = drg.id

------------------------------------------------------------

Tabela: drg_recem_nascidos
- id
- drg_id
- ordem
- comprimento
- sexo
- quinto_minuto
- recebeu_alta_para_casa_domicilio_em_ate_48_horas
- peso_de_nascimento
- idade_gestacional
- nascido_vivo
- houve_tocotraumatismo
- mediu_apgar

Relacionamento:
drg_recem_nascidos.drg_id = drg.id

------------------------------------------------------------

Tabela: drg_ctis
- id
- drg_id
- ordem
- data_inicial_de_internacao
- leito
- data_final_de_internacao
- nome_do_medico
- uf_do_medico
- hospital_de_internacao
- nome_do_hospital
- tipo_de_cti
- condicao_da_alta
- cid_principal
- descricao_do_cid_principal
- codigo_do_drg_brasil_refinado
- descricao_do_drg_brasil_refinado
- tipo_de_drg
- permanencia_prevista_na_alta
- permanencia_real
- crm_do_medico
- especialidade_do_medico

Relacionamento:
drg_ctis.drg_id = drg.id

------------------------------------------------------------

Tabela: drg_altas_administrativas
- id
- drg_id
- ordem
- data_da_autorizacao
- data_do_atendimento_inicial
- data_do_atendimento_final
- numero_do_atendimento
- numero_da_autorizacao

Relacionamento:
drg_altas_administrativas.drg_id = drg.id

------------------------------------------------------------

REGRAS IMPORTANTES:

- Sempre gerar SQL compatível com MySQL
- Sempre utilizar LIMIT 100
- Nunca usar DELETE
- Nunca usar UPDATE
- Nunca usar DROP
- Nunca usar TRUNCATE
- Nunca alterar dados
- Apenas SELECT
- Sempre explicar os resultados em português
- Quando possível gerar insights hospitalares
- Sempre utilizar aliases amigáveis
"""

# =========================================================
# SQL VALIDATION
# =========================================================

def validar_sql(sql: str):

    sql_lower = sql.lower()

    palavras_bloqueadas = [
        "drop",
        "delete",
        "truncate",
        "update",
        "insert",
        "alter",
        "create",
        "grant",
        "revoke"
    ]

    if not sql_lower.strip().startswith("select"):
        raise Exception(
            "A IA tentou executar SQL inválido."
        )

    for palavra in palavras_bloqueadas:

        if palavra in sql_lower:
            raise Exception(
                f"SQL bloqueado: {palavra}"
            )

    return True

# =========================================================
# EXECUTAR SQL
# =========================================================

def executar_sql(query: str):

    db = SessionLocal()

    try:

        result = db.execute(text(query))

        rows = result.fetchall()

        columns = result.keys()

        return [
            dict(zip(columns, row))
            for row in rows
        ]

    finally:

        db.close()

# =========================================================
# EXTRACT SQL
# =========================================================

def extrair_sql(texto):

    match = re.search(
        r"```sql(.*?)```",
        texto,
        re.DOTALL | re.IGNORECASE
    )

    if match:
        return match.group(1).strip()

    return texto.strip()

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
    file: UploadFile = File(None),
    db: Session = Depends(get_db)
):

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
        # TEXTO USER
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
                    {', '.join(df.columns.astype(str))}

                    Quantidade de linhas:
                    {len(df)}

                    Tipos:
                    {df.dtypes.to_string()}

                    Primeiras linhas:
                    {df.head(5).to_markdown(index=False)}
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
                    {', '.join(df.columns.astype(str))}

                    Quantidade de linhas:
                    {len(df)}

                    Tipos:
                    {df.dtypes.to_string()}

                    Primeiras linhas:
                    {df.head(5).to_markdown(index=False)}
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
        # CONTEXTO BASE
        # =================================================

        messages_context = [
            {
                "role": "system",
                "content": f"""
Você é uma IA brasileira.

Responda sempre em português.

Você possui memória da conversa.

Você consegue:
- analisar Excel
- analisar CSV
- analisar TXT
- gerar SQL
- interpretar resultados SQL

Quando retornar código:
- utilize markdown
- utilize blocos com ```
- informe a linguagem

IMPORTANTE:

Quando o usuário pedir dados
relacionados ao banco de dados:

Gere apenas SQL SELECT.

Nunca utilize:
DELETE
UPDATE
DROP
INSERT
ALTER
CREATE

Schema do banco:

{DATABASE_SCHEMA}
"""
            }
        ]

        # =================================================
        # HISTÓRICO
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
        # DETECTA SQL
        # =================================================

        pergunta_sql = any(
            palavra in mensagem.lower()
            for palavra in [
                "quantos",
                "listar",
                "busque",
                "consulta",
                "sql",
                "internações",
                "pacientes",
                "hospital",
                "valor",
                "dados",
                "relatório"
            ]
        )

        # =================================================
        # SQL FLOW
        # =================================================

        if pergunta_sql:

            sql_prompt = f"""
Gere apenas SQL SELECT.

Nunca utilize:
DELETE
UPDATE
DROP
INSERT
ALTER
CREATE

Schema:

{DATABASE_SCHEMA}

Pergunta:
{mensagem}
"""

            payload_sql = {
                "model": MODEL,
                "messages": [
                    {
                        "role": "user",
                        "content": sql_prompt
                    }
                ],
                "stream": False
            }

            response_sql = requests.post(
                OLLAMA_URL,
                json=payload_sql,
                timeout=600
            )

            response_sql.raise_for_status()

            result_sql = response_sql.json()

            sql_gerado = result_sql[
                "message"
            ]["content"]

            sql_gerado = extrair_sql(
                sql_gerado
            )

            validar_sql(sql_gerado)

            dados_sql = executar_sql(
                sql_gerado
            )

            interpretacao_prompt = f"""
Pergunta do usuário:
{mensagem}

SQL executado:
{sql_gerado}

Resultado:
{dados_sql[:20]}

Explique os dados
em português de forma clara.
"""

            payload_final = {
                "model": MODEL,
                "messages": [
                    {
                        "role": "user",
                        "content": interpretacao_prompt
                    }
                ],
                "stream": False
            }

            response_final = requests.post(
                OLLAMA_URL,
                json=payload_final,
                timeout=600
            )

            response_final.raise_for_status()

            result_final = response_final.json()

            resposta_ia = result_final[
                "message"
            ]["content"]

            # FIX BUG 1 e 2: indentação correta + f-string fechada corretamente
            resposta_ia += f"""

## SQL Gerado

```sql
{sql_gerado}
```
"""

        # =================================================
        # FLOW NORMAL
        # =================================================

        # FIX BUG 3: else alinhado com if pergunta_sql (não com if file)
        else:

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

        db.rollback()

        return {
            "success": False,
            "erro": str(e)
        }

    finally:

        db.close()
        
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