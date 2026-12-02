
from django.urls import path
from . import views

urlpatterns = [

  
    path(
        "gerenciador/",
        views.gerenciador_atividade,
        name="gerenciador_atividade"
    ),

    path(
        "gerenciador/excluir/<str:agendamento_id>/",
        views.excluir_agendamento,
        name="excluir_agendamento"
    ),

    path("", views.inicio, name="inicio"),

    path("criar/", views.criar_objetivo, name="criar_objetivo"),

    path("graficos/", views.graficos, name="graficos"),
    
    path("editar_perfil/", views.editar_perfil, name="editar_perfil"),

    path(
        "objetivo/<str:objetivo_id>/concluir/",
        views.concluir_objetivo,
        name="concluir_objetivo"
    ),

    path(
        "<str:objetivo_id>/editar/",
        views.editar_objetivo,
        name="editar_objetivo"
    ),

    path(
        "<str:objetivo_id>/marco/",
        views.criar_marco,
        name="criar_marco"
    ),

    path(
        "<str:objetivo_id>/tarefa/",
        views.criar_tarefa,
        name="criar_tarefa"
    ),

    path(
        "<str:objetivo_id>/excluir/",
        views.excluir_objetivo,
        name="excluir_objetivo"
    ),

    path(
        "tarefa/<str:tarefa_id>/concluir/",
        views.concluir_tarefa,
        name="concluir_tarefa"
    ),

    path(
        "tarefa/<str:tarefa_id>/excluir/",
        views.excluir_tarefa,
        name="excluir_tarefa"
    ),

    path(
        "tarefa/<str:tarefa_id>/editar/",
        views.editar_tarefa,
        name="editar_tarefa"
    ),

    path(
        "tarefa/<str:tarefa_id>/subtarefa/criar/",
        views.criar_subtarefa,
        name="criar_subtarefa"
    ),

    path(
        "<str:objetivo_id>/",
        views.objetivo,
        name="objetivo"
    ),

    path(
    "variavel/<str:agendamento_id>/<str:nome_variavel>/atualizar/",
    views.atualizar_variavel,
    name="atualizar_variavel"
),

]
