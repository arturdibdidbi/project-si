from django.shortcuts import render, redirect
from django.contrib import messages
from django.utils import timezone
from django.views.decorators.http import require_POST
from django.contrib.auth.hashers import check_password
from django.contrib import messages
from datetime import date, datetime, timedelta
from objetivos.mongo import objetivos, marcos, tarefas, agendamentos
from cadastro.mongo import usuarios
from .forms import ExcluirContaForm
from django.utils.dateparse import parse_date, parse_time
from bson import ObjectId
from bson.errors import InvalidId
import re




from bson import ObjectId
from bson.errors import InvalidId

from .forms import (
    ObjetivoForm,
    MarcoForm,
    TarefaForm,
    EditarPerfilForm,
)

from .mongo import (
    objetivos,
    marcos,
    tarefas
)

tarefas_principais = []

def usuario_logado(request):

    return request.session.get("usuario_id")


def converter_id(valor):

    try:
        return ObjectId(valor)

    except (InvalidId, TypeError):

        return None

def converter_data(valor):
    if not valor:
        return None

    try:
        return date.fromisoformat(valor)
    except (ValueError, TypeError):
        return None





def inicio(request):

    usuario_id = usuario_logado(request)

    if not usuario_id:
        return redirect("login")


    lista_objetivos = list(
        objetivos.find({
            "usuario_id": usuario_id
        }).sort("criado_em", -1)
    )

    for objetivo in lista_objetivos:
        objetivo["id"] = str(objetivo["_id"])


    prioridade_filtro = request.GET.get("prioridade", "")

    prioridades_validas = ["baixa", "media", "alta", "urgente"]

    filtro_tarefas = {
    "usuario_id": usuario_id,
    "tarefa_pai_id": {"$exists": False}
}

    if prioridade_filtro in prioridades_validas:
     if prioridade_filtro == "media":
        filtro_tarefas["$or"] = [
            {"prioridade": "media"},
            {"prioridade": {"$exists": False}},
            {"prioridade": None},
            {"prioridade": ""}
        ]
    else:
        filtro_tarefas["prioridade"] = prioridade_filtro

    lista_tarefas = list(
    tarefas.find(filtro_tarefas).sort("criado_em", -1)
)


    notificacoes = gerar_notificacoes(usuario_id)

    for tarefa in lista_tarefas:

        tarefa["id"] = str(tarefa["_id"])

        objetivo_relacionado = objetivos.find_one({
            "_id": converter_id(tarefa["objetivo_id"]),
            "usuario_id": usuario_id
        })

        tarefa["objetivo_titulo"] = (
            objetivo_relacionado["titulo"]
            if objetivo_relacionado else "Objetivo não encontrado"
        )

    return render(
        request,
        "inicio.html",
        {
            "objetivos": lista_objetivos,
            "tarefas": lista_tarefas,
            "notificacoes": notificacoes,
            "prioridade_filtro": prioridade_filtro,
        }
    )





def criar_objetivo(request):

    usuario_id = usuario_logado(request)

    if not usuario_id:
        return redirect("login")

    if request.method == "POST":

        form = ObjetivoForm(request.POST)

        if form.is_valid():

            resultado = objetivos.insert_one({

                "usuario_id": usuario_id,

                "area": form.cleaned_data["area"],

                "titulo": form.cleaned_data["titulo"],

                "descricao": form.cleaned_data["descricao"],

                "criado_em": timezone.now(),

                "concluido": False,

            })

            messages.success(
                request,
                "Objetivo criado com sucesso!"
            )

            return redirect(
                "objetivo",
                objetivo_id=str(
                    resultado.inserted_id
                )
            )

    else:

        form = ObjetivoForm()

    return render(
        request,
        "criar_objetivo.html",
        {
            "form": form
        }
    )





def objetivo(request, objetivo_id):

    usuario_id = usuario_logado(request)

    if not usuario_id:
        return redirect("login")

    objetivo_id_obj = converter_id(objetivo_id)

    if not objetivo_id_obj:
        return redirect("inicio")

    objetivo_data = objetivos.find_one({
        "_id": objetivo_id_obj,
        "usuario_id": usuario_id
    })

    if not objetivo_data:
        return redirect("inicio")

    objetivo_data["id"] = str(objetivo_data["_id"])

    lista_marcos = list(marcos.find({
        "objetivo_id": str(objetivo_id_obj),
        "usuario_id": usuario_id
    }))

    lista_tarefas = list(tarefas.find({
        "objetivo_id": str(objetivo_id_obj),
        "usuario_id": usuario_id
    }))

    for marco in lista_marcos:
        marco["id"] = str(marco["_id"])

    for tarefa in lista_tarefas:
        tarefa["id"] = str(tarefa["_id"])

        prazo = converter_data(tarefa.get("prazo"))

        tarefa["atrasada"] = (
            prazo is not None
            and prazo < date.today()
            and not tarefa.get("concluida", False)
        )

 
    tarefas_principais = [
        tarefa for tarefa in lista_tarefas
        if not tarefa.get("tarefa_pai_id")
    ]

   
    for tarefa in tarefas_principais:
        tarefa["subtarefas"] = [
            subtarefa for subtarefa in lista_tarefas
            if subtarefa.get("tarefa_pai_id") == tarefa["id"]
        ]

    return render(
        request,
        "objetivo.html",
        {
            "objetivo": objetivo_data,
            "marcos": lista_marcos,
            "tarefas": tarefas_principais
        }
    )





def editar_objetivo(request, objetivo_id):

    usuario_id = usuario_logado(request)

    if not usuario_id:
        return redirect("login")

    objetivo_id_obj = converter_id(objetivo_id)

    if not objetivo_id_obj:
        return redirect("inicio")

    objetivo_data = objetivos.find_one({
        "_id": objetivo_id_obj,
        "usuario_id": usuario_id
    })

    if not objetivo_data:
        return redirect("inicio")

    if request.method == "POST":

        form = ObjetivoForm(request.POST)

        if form.is_valid():

            dados_atualizacao = {
                "titulo": form.cleaned_data["titulo"],
                "descricao": form.cleaned_data["descricao"],
                "area": form.cleaned_data["area"],
            }

          
            if "prazo" in form.cleaned_data:
                prazo = form.cleaned_data["prazo"]
                dados_atualizacao["prazo"] = (
                    prazo.isoformat() if prazo else None
                )

         
            if "prioridade" in form.cleaned_data:
                dados_atualizacao["prioridade"] = (
                    form.cleaned_data["prioridade"]
                )

            objetivos.update_one(
                {
                    "_id": objetivo_id_obj,
                    "usuario_id": usuario_id
                },
                {
                    "$set": dados_atualizacao
                }
            )

            messages.success(
                request,
                "Objetivo atualizado com sucesso!"
            )

            return redirect(
                "objetivo",
                objetivo_id=objetivo_id
            )

    else:

        form = ObjetivoForm(
            initial={
                "titulo": objetivo_data.get("titulo", ""),
                "descricao": objetivo_data.get("descricao", ""),
                "area": objetivo_data.get("area", ""),
                "prazo": objetivo_data.get("prazo") or "",
                "prioridade": objetivo_data.get("prioridade", "media"),
            }
        )

    objetivo_data["id"] = str(objetivo_data["_id"])

    return render(
        request,
        "editar_objetivo.html",
        {
            "form": form,
            "objetivo": objetivo_data
        }
    )





@require_POST
def excluir_objetivo(request, objetivo_id):

    usuario_id = usuario_logado(request)

    if not usuario_id:
        return redirect("login")

    objetivo_id_obj = converter_id(
        objetivo_id
    )

    if not objetivo_id_obj:
        return redirect("inicio")

    objetivo_data = objetivos.find_one({
        "_id": objetivo_id_obj,
        "usuario_id": usuario_id
    })

    if not objetivo_data:
        return redirect("inicio")

    tarefas.delete_many({
        "objetivo_id": str(
            objetivo_id_obj
        ),
        "usuario_id": usuario_id
    })

    marcos.delete_many({
        "objetivo_id": str(
            objetivo_id_obj
        ),
        "usuario_id": usuario_id
    })

    objetivos.delete_one({
        "_id": objetivo_id_obj,
        "usuario_id": usuario_id
    })

    messages.success(
        request,
        "Objetivo excluído com sucesso."
    )

    return redirect("inicio")



def criar_marco(request, objetivo_id):

    usuario_id = usuario_logado(request)

    if not usuario_id:
        return redirect("login")

    objetivo_id_obj = converter_id(
        objetivo_id
    )

    if not objetivo_id_obj:
        return redirect("inicio")

    objetivo_data = objetivos.find_one({
        "_id": objetivo_id_obj,
        "usuario_id": usuario_id
    })

    if not objetivo_data:
        return redirect("inicio")

    if request.method == "POST":

        form = MarcoForm(
            request.POST
        )

        if form.is_valid():

            marcos.insert_one({

                "usuario_id": usuario_id,

                "objetivo_id": str(
                    objetivo_id_obj
                ),

                "titulo": form.cleaned_data["titulo"],

                "descricao": form.cleaned_data["descricao"],

                "criado_em": timezone.now()

            })

            messages.success(
                request,
                "Marco criado com sucesso!"
            )

            return redirect(
                "objetivo",
                objetivo_id=objetivo_id
            )

    else:

        form = MarcoForm()

    objetivo_data["id"] = str(
        objetivo_data["_id"]
    )

    return render(
        request,
        "criar_marco.html",
        {
            "form": form,
            "objetivo": objetivo_data
        }
    )



def criar_tarefa(request, objetivo_id):

    usuario_id = usuario_logado(request)

    if not usuario_id:
        return redirect("login")

    objetivo_id_obj = converter_id(
        objetivo_id
    )

    if not objetivo_id_obj:
        return redirect("inicio")

    objetivo_data = objetivos.find_one({
        "_id": objetivo_id_obj,
        "usuario_id": usuario_id
    })

    if not objetivo_data:
        return redirect("inicio")

    lista_marcos = list(
        marcos.find({
            "objetivo_id": str(
                objetivo_id_obj
            ),
            "usuario_id": usuario_id
        })
    )

    for marco in lista_marcos:

        marco["id"] = str(
            marco["_id"]
        )

    if request.method == "POST":

        form = TarefaForm(
            request.POST
        )

        if form.is_valid():

            marco_id = request.POST.get(
                "marco_id"
            )

            if marco_id:

                marco_id_obj = converter_id(
                    marco_id
                )

                marco_existe = marcos.find_one({
                    "_id": marco_id_obj,
                    "objetivo_id": str(
                        objetivo_id_obj
                    ),
                    "usuario_id": usuario_id
                })

                if not marco_existe:

                    form.add_error(
                        None,
                        "Marco inválido."
                    )

                else:

                    tarefas.insert_one({

                        "usuario_id": usuario_id,

                        "objetivo_id": str(
                            objetivo_id_obj
                        ),

                        "marco_id": marco_id,

                        "area": objetivo_data["area"],

                        "titulo": form.cleaned_data["titulo"],

                        "descricao": form.cleaned_data["descricao"],

                        "concluida": False,

                        "criado_em": timezone.now(),

                        "prioridade": form.cleaned_data["prioridade"],
                         "prazo": (
                         form.cleaned_data["prazo"].isoformat()
                          if form.cleaned_data["prazo"] else None)
                            

                            })

                    messages.success(
                        request,
                        "Tarefa criada com sucesso!"
                    )

                    return redirect(
                        "objetivo",
                        objetivo_id=objetivo_id
                    )

            else:

                tarefas.insert_one({

                    "usuario_id": usuario_id,

                    "objetivo_id": str(
                        objetivo_id_obj
                    ),

                    "marco_id": None,

                    "area": objetivo_data["area"],

                    "titulo": form.cleaned_data["titulo"],

                    "descricao": form.cleaned_data["descricao"],

                    "concluida": False,

                    "criado_em": timezone.now(),

                    "prioridade": form.cleaned_data["prioridade"],
                     "prazo": (
                     form.cleaned_data["prazo"].isoformat()
                     if form.cleaned_data["prazo"] else None
),

                })

                messages.success(
                    request,
                    "Tarefa criada com sucesso!"
                )

                return redirect(
                    "objetivo",
                    objetivo_id=objetivo_id
                )

    else:

        form = TarefaForm()

    objetivo_data["id"] = str(
        objetivo_data["_id"]
    )

    return render(
        request,
        "criar_tarefa.html",
        {
            "form": form,
            "objetivo": objetivo_data,
            "marcos": lista_marcos
        }
    )

def editar_tarefa(request, tarefa_id):

    usuario_id = usuario_logado(request)

    if not usuario_id:
        return redirect("login")

    tarefa_id_obj = converter_id(tarefa_id)

    if not tarefa_id_obj:
        return redirect("inicio")

    tarefa = tarefas.find_one({
        "_id": tarefa_id_obj,
        "usuario_id": usuario_id
    })

    if not tarefa:
        return redirect("inicio")

    if request.method == "POST":

        form = TarefaForm(request.POST)

        if form.is_valid():

            prazo = form.cleaned_data["prazo"]

            tarefas.update_one(
                {
                    "_id": tarefa_id_obj,
                    "usuario_id": usuario_id
                },
                {
                    "$set": {
                        "titulo": form.cleaned_data["titulo"],
                        "descricao": form.cleaned_data["descricao"],
                        "prazo": prazo.isoformat() if prazo else None
                    }
                }
            )

            messages.success(
                request,
                "Tarefa atualizada com sucesso!"
            )

            return redirect(
                "objetivo",
                objetivo_id=tarefa["objetivo_id"]
            )

    else:

        form = TarefaForm(
            initial={
                "titulo": tarefa["titulo"],
                "descricao": tarefa.get("descricao", ""),
                "prazo": tarefa.get("prazo") or ""
            }
        )

    tarefa["id"] = str(tarefa["_id"])

    return render(
        request,
        "editar_tarefa.html",
        {
            "form": form,
            "tarefa": tarefa
        }
    )


@require_POST
def concluir_tarefa(request, tarefa_id):

    usuario_id = usuario_logado(request)

    if not usuario_id:
        return redirect("login")

    tarefa_id_obj = converter_id(
        tarefa_id
    )

    if not tarefa_id_obj:
        return redirect("inicio")

    tarefa = tarefas.find_one({
        "_id": tarefa_id_obj,
        "usuario_id": usuario_id
    })

    if not tarefa:
        return redirect("inicio")

    novo_estado = not tarefa.get(
        "concluida",
        False
    )

    tarefas.update_one(

        {
            "_id": tarefa_id_obj,
            "usuario_id": usuario_id
        },

        {
            "$set": {
                "concluida": novo_estado
            }
        }
    )

    return redirect(
        "objetivo",
        objetivo_id=tarefa["objetivo_id"]
    )


def criar_subtarefa(request, tarefa_id):

    usuario_id = usuario_logado(request)

    if not usuario_id:
        return redirect("login")

    tarefa_id_obj = converter_id(tarefa_id)

    if not tarefa_id_obj:
        return redirect("inicio")

    tarefa_pai = tarefas.find_one({
        "_id": tarefa_id_obj,
        "usuario_id": usuario_id
    })

    if not tarefa_pai:
        return redirect("inicio")

    if request.method == "POST":
        form = TarefaForm(request.POST)

        if form.is_valid():

            dados = form.cleaned_data
            prazo = dados["prazo"]

            tarefas.insert_one({
                "usuario_id": usuario_id,
                "objetivo_id": tarefa_pai["objetivo_id"],
                "tarefa_pai_id": str(tarefa_id_obj),
                "marco_id": tarefa_pai.get("marco_id"),
                "area": tarefa_pai["area"],
                "titulo": dados["titulo"],
                "descricao": dados["descricao"],
                "prazo": prazo.isoformat() if prazo else None,
                "concluida": False,
                "criado_em": timezone.now(),
                "prioridade": dados["prioridade"],
            })

            messages.success(
                request,
                "Subtarefa criada com sucesso!"
            )

            return redirect(
                "objetivo",
                objetivo_id=tarefa_pai["objetivo_id"]
            )

    else:
        form = TarefaForm()

    return render(
        request,
        "criar_subtarefa.html",
        {
            "form": form,
            "tarefa_pai": tarefa_pai
        }
    )

@require_POST
def excluir_tarefa(request, tarefa_id):

    usuario_id = usuario_logado(request)

    if not usuario_id:
        return redirect("login")

    tarefa_id_obj = converter_id(
        tarefa_id
    )

    if not tarefa_id_obj:
        return redirect("inicio")

    tarefa = tarefas.find_one({
        "_id": tarefa_id_obj,
        "usuario_id": usuario_id
    })

    if not tarefa:
        return redirect("inicio")

    tarefas.delete_one({
        "_id": tarefa_id_obj,
        "usuario_id": usuario_id
    })

    return redirect(
        "objetivo",
        objetivo_id=tarefa["objetivo_id"]
    )



def graficos(request):
    usuario_id = usuario_logado(request)

    if not usuario_id:
        return redirect("login")

    areas = [
        "Finanças",
        "Trabalho",
        "Estudo",
        "Saúde",
        "Lazer"
    ]

    
    lista_tarefas = list(
        tarefas.find({
            "usuario_id": usuario_id
        })
    )

    total_tarefas = len(lista_tarefas)

    total_concluidas = sum(
        1 for tarefa in lista_tarefas
        if tarefa.get("concluida") is True
    )

    total_pendentes = total_tarefas - total_concluidas

    taxa_conclusao = (
        round((total_concluidas / total_tarefas) * 100)
        if total_tarefas > 0 else 0
    )


    dados_areas = []

    for area in areas:
        tarefas_area = [
            tarefa for tarefa in lista_tarefas
            if tarefa.get("area") == area
        ]

        concluidas = sum(
            1 for tarefa in tarefas_area
            if tarefa.get("concluida") is True
        )

        pendentes = len(tarefas_area) - concluidas

        dados_areas.append({
            "nome": area,
            "concluidas": concluidas,
            "pendentes": pendentes,
            "total": len(tarefas_area)
        })

    melhor_area = max(
        dados_areas,
        key=lambda area: area["concluidas"],
        default=None
    )

    if melhor_area and melhor_area["concluidas"] > 0:
        melhor_area_nome = melhor_area["nome"]
    else:
        melhor_area_nome = "Nenhuma ainda"


    dados_variaveis = []

    lista_agendamentos = agendamentos.find({
    "usuario_id": usuario_id
    })

    for atividade in lista_agendamentos:

     for variavel in atividade.get("variaveis", []):

        historico_formatado = []

        for registro in variavel.get("historico", []):

            data_registro = registro.get("data")

            if isinstance(data_registro, datetime):
                data_formatada = data_registro.strftime("%d/%m/%Y %H:%M")
            else:
                data_formatada = str(data_registro)

            historico_formatado.append({
                "data": data_formatada,
                "valor": registro["valor"]
            })

        dados_variaveis.append({
            "atividade": atividade.get("titulo", "Atividade"),
            "nome": variavel.get("rotulo", variavel["nome"]),
            "historico": historico_formatado
        })

    return render(
        request,
        "graficos.html",
        {
            "total_tarefas": total_tarefas,
            "total_concluidas": total_concluidas,
            "total_pendentes": total_pendentes,
            "taxa_conclusao": taxa_conclusao,
            "dados_areas": dados_areas,
            "melhor_area": melhor_area_nome,
            "dados_variaveis": dados_variaveis,
        }
    )

def excluir_conta(request):

    usuario_id = request.session.get("usuario_id")

    if not usuario_id:
        return redirect("login")

    try:
        usuario_id_obj = ObjectId(usuario_id)
    except (InvalidId, TypeError):
        return redirect("login")

    usuario = usuarios.find_one({
        "_id": usuario_id_obj
    })

    if not usuario:
        request.session.flush()
        return redirect("login")

    if request.method == "POST":

        form = ExcluirContaForm(request.POST)

        if form.is_valid():

            senha = form.cleaned_data["senha"]

            if check_password(
                senha,
                usuario["senha"]
            ):

                objetivos.delete_many({
                    "usuario_id": usuario_id
                })

                marcos.delete_many({
                    "usuario_id": usuario_id
                })

                tarefas.delete_many({
                    "usuario_id": usuario_id
                })

                usuarios.delete_one({
                    "_id": usuario_id_obj
                })

                request.session.flush()

                return redirect("login")

            else:

                form.add_error(
                    "senha",
                    "Senha incorreta."
                )

    else:

        form = ExcluirContaForm()

    return render(
        request,
        "cadastro/excluir_conta.html",
        {
            "form": form
        }
    )

def editar_perfil(request):
    usuario_id = request.session.get("usuario_id")

    if not usuario_id:
        return redirect("login")

    try:
        usuario_id_obj = ObjectId(usuario_id)
    except (InvalidId, TypeError):
        return redirect("login")

    usuario = usuarios.find_one({"_id": usuario_id_obj})

    if not usuario:
        request.session.flush()
        return redirect("login")

    if request.method == "POST":
        form = EditarPerfilForm(request.POST)

        if form.is_valid():
            nome = form.cleaned_data["nome"]
            email = form.cleaned_data["email"]

            email_existente = usuarios.find_one({
                "email": email,
                "_id": {"$ne": usuario_id_obj}
            })

            if email_existente:
                form.add_error("email", "Este e-mail já está cadastrado.")
            else:
                usuarios.update_one(
                    {"_id": usuario_id_obj},
                    {"$set": {
                        "nome": nome,
                        "email": email
                    }}
                )

                messages.success(request, "Perfil atualizado!")
                return redirect("editar_perfil")

    else:
        form = EditarPerfilForm(initial={
            "nome": usuario.get("nome", ""),
            "email": usuario.get("email", "")
        })

    return render(request, "editar_perfil.html", {
        "form": form
    })



def gerenciador_atividade(request):

    usuario_id = usuario_logado(request)

    if not usuario_id:
        return redirect("login")

    if request.method == "POST":

        titulo = request.POST.get("titulo", "").strip()
        descricao = request.POST.get("descricao", "").strip()

        data_inicio = parse_date(
            request.POST.get("data_inicio", "")
        )

        data_fim = parse_date(
            request.POST.get("data_fim", "")
        )

        hora_inicio = parse_time(
            request.POST.get("hora_inicio", "")
        )

        hora_fim = parse_time(
            request.POST.get("hora_fim", "")
        )

        recorrencia = request.POST.get("recorrencia")

        dias_semana = request.POST.getlist("dias_semana")

        recorrencias_validas = [
            "unica", "diaria", "semanal", "mensal", "anual"
        ]

        dias_validos = [
            "segunda", "terca", "quarta", "quinta",
            "sexta", "sabado", "domingo"
        ]

        if not titulo:
            messages.error(request, "Informe o título da atividade.")

        elif not data_inicio or not data_fim:
            messages.error(request, "Informe as datas da atividade.")

        elif data_fim < data_inicio:
            messages.error(request, "A data final não pode ser anterior à inicial.")

        elif not hora_inicio or not hora_fim:
            messages.error(request, "Informe os horários.")

        elif hora_fim <= hora_inicio:
            messages.error(request, "O horário final deve ser posterior ao inicial.")

        elif recorrencia not in recorrencias_validas:
            messages.error(request, "Recorrência inválida.")

        elif recorrencia == "semanal" and not dias_semana:
            messages.error(request, "Selecione os dias da semana.")

        elif any(dia not in dias_validos for dia in dias_semana):
            messages.error(request, "Um ou mais dias são inválidos.")

        else:

           variaveis = extrair_variaveis(descricao)

           agendamentos.insert_one({
              "usuario_id": usuario_id,
              "titulo": titulo,
              "descricao": descricao,

              "data_inicio": data_inicio.isoformat(),
              "data_fim": data_fim.isoformat(),

              "hora_inicio": hora_inicio.isoformat(),
              "hora_fim": hora_fim.isoformat(),

              "recorrencia": recorrencia,

              "dias_semana": (
               dias_semana if recorrencia == "semanal" else []
                   ),

              "variaveis": variaveis,

              "criado_em": timezone.now()
              })

           messages.success(
                request,
                "Atividade agendada com sucesso!"
            )

        return redirect("gerenciador_atividade")

    lista_agendamentos = list(
        agendamentos.find({
            "usuario_id": usuario_id
        }).sort("data_inicio", 1)
    )

    for atividade in lista_agendamentos:
     atividade["id"] = str(atividade["_id"])
     atividade.pop("_id", None)

    return render(
        request,
        "gerenciador_atividade.html",
        {
            "agendamentos": lista_agendamentos
        }
    )


@require_POST
def excluir_agendamento(request, agendamento_id):

    usuario_id = usuario_logado(request)

    if not usuario_id:
        return redirect("login")

    agendamento_id_obj = converter_id(agendamento_id)

    if not agendamento_id_obj:
        return redirect("gerenciador_atividade")

    agendamentos.delete_one({
        "_id": agendamento_id_obj,
        "usuario_id": usuario_id
    })

    messages.success(request, "Agendamento excluído.")

    return redirect("gerenciador_atividade")


def concluir_objetivo(request, objetivo_id):

    usuario_id = usuario_logado(request)

    if not usuario_id:
        return redirect("login")

    if request.method != "POST":
        return redirect("inicio")

    objetivo_id_obj = converter_id(objetivo_id)

    if not objetivo_id_obj:
        return redirect("inicio")

    resultado = objetivos.update_one(
        {
            "_id": objetivo_id_obj,
            "usuario_id": usuario_id
        },
        {
            "$set": {
                "concluido": True
            }
        }
    )

    if resultado.modified_count:
        messages.success(
            request,
            "Objetivo concluído com sucesso!"
        )

    return redirect(
        "objetivo",
        objetivo_id=objetivo_id
    )

def registrar_atividade(request, tipo, descricao, objetivo_id=None):

    usuario_id = usuario_logado(request)

    if not usuario_id:
        return

    tarefas.insert_one({
        "usuario_id": usuario_id,
        "tipo": tipo,
        "descricao": descricao,
        "objetivo_id": objetivo_id,
        "criado_em": timezone.now()
    })

def gerar_notificacoes(usuario_id):
    hoje = date.today()
    notificacoes = []

    tarefas_usuario = tarefas.find({
        "usuario_id": usuario_id,
        "concluida": {"$ne": True},
        "prazo": {"$exists": True, "$nin": [None, ""]}
    })

    for tarefa in tarefas_usuario:
        prazo_str = tarefa.get("prazo")

        try:
            prazo = date.fromisoformat(str(prazo_str)[:10])
        except (ValueError, TypeError):
            continue

        dias_restantes = (prazo - hoje).days

        if dias_restantes < 0:
            notificacoes.append({
                "tipo": "atrasada",
                "titulo": tarefa.get("titulo", "Atividade sem título"),
                "prazo": prazo.strftime("%d/%m/%Y"),
                "mensagem": f"Esta atividade está atrasada há {abs(dias_restantes)} dia(s).",
                "dias": dias_restantes
            })

        elif dias_restantes == 0:
            notificacoes.append({
                "tipo": "hoje",
                "titulo": tarefa.get("titulo", "Atividade sem título"),
                "prazo": prazo.strftime("%d/%m/%Y"),
                "mensagem": "Esta atividade vence hoje!",
                "dias": dias_restantes
            })

        elif dias_restantes <= 3:
            notificacoes.append({
                "tipo": "proxima",
                "titulo": tarefa.get("titulo", "Atividade sem título"),
                "prazo": prazo.strftime("%d/%m/%Y"),
                "mensagem": f"Faltam {dias_restantes} dia(s) para o prazo.",
                "dias": dias_restantes
            })

    notificacoes.sort(key=lambda n: n["dias"])

    return notificacoes


def converter_valor_variavel(valor):

    valor = str(valor).strip().replace(",", ".")

    numero = float(valor)

    if not numero.is_integer():
        return numero

    return int(numero)


def extrair_variaveis(descricao, existentes=None):

    existentes = existentes or {}

    variaveis = []

    padrao = r"@var\s+([a-zA-Z_][a-zA-Z0-9_]*)\s*=\s*(-?\d+(?:[.,]\d+)?)"

    encontrados = re.findall(padrao, descricao or "")

    nomes_processados = set()

    for nome, valor_texto in encontrados:

        if nome in nomes_processados:
            continue

        nomes_processados.add(nome)

        if nome in existentes:

            variavel = existentes[nome]

        else:

            valor = converter_valor_variavel(valor_texto)

            variavel = {
                "nome": nome,
                "rotulo": nome.replace("_", " ").title(),
                "valor_atual": valor,
                "historico": [
                    {
                        "valor": valor,
                        "data": timezone.now()
                    }
                ]
            }

        variaveis.append(variavel)

    return variaveis

@require_POST
def atualizar_variavel(request, agendamento_id, nome_variavel):

    usuario_id = usuario_logado(request)

    if not usuario_id:
        return redirect("login")

    agendamento_id_obj = converter_id(agendamento_id)

    if not agendamento_id_obj:
        return redirect("gerenciador_atividade")

    atividade = agendamentos.find_one({
        "_id": agendamento_id_obj,
        "usuario_id": usuario_id
    })

    if not atividade:
        return redirect("gerenciador_atividade")

    try:
        novo_valor = converter_valor_variavel(
            request.POST.get("valor", "")
        )

    except (ValueError, TypeError):
        messages.error(request, "Informe um valor numérico válido.")
        return redirect("gerenciador_atividade")

    variaveis = atividade.get("variaveis", [])

    encontrada = False

    for variavel in variaveis:

        if variavel.get("nome") == nome_variavel:

            valor_anterior = variavel.get("valor_atual")

            if valor_anterior != novo_valor:

                variavel["valor_atual"] = novo_valor

                variavel.setdefault("historico", []).append({
                    "valor": novo_valor,
                    "data": timezone.now()
                })

            encontrada = True
            break

    if not encontrada:
        messages.error(request, "Variável não encontrada.")
        return redirect("gerenciador_atividade")

    agendamentos.update_one(
        {
            "_id": agendamento_id_obj,
            "usuario_id": usuario_id
        },
        {
            "$set": {
                "variaveis": variaveis
            }
        }
    )

    messages.success(request, "Variável atualizada com sucesso!")

    return redirect("gerenciador_atividade")