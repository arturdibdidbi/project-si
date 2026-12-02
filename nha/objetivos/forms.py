from django import forms


AREAS = [
    ("Finanças", "Finanças"),
    ("Trabalho", "Trabalho"),
    ("Estudo", "Estudo"),
    ("Saúde", "Saúde"),
    ("Lazer", "Lazer"),
]


class ObjetivoForm(forms.Form):

    area = forms.ChoiceField(
        choices=AREAS,
        label="Área"
    )

    titulo = forms.CharField(
        max_length=150,
        label="Objetivo"
    )

    descricao = forms.CharField(
        required=False,
        widget=forms.Textarea,
        label="Descrição"
    )


class MarcoForm(forms.Form):

    titulo = forms.CharField(
        max_length=150,
        label="Marco"
    )

    descricao = forms.CharField(
        required=False,
        widget=forms.Textarea,
        label="Descrição"
    )



class TarefaForm(forms.Form):

    titulo = forms.CharField(
        max_length=150,
        label="Tarefa"
    )

    descricao = forms.CharField(
        required=False,
        widget=forms.Textarea,
        label="Descrição"
    )

    tipo_prazo = forms.ChoiceField(
        choices=[
            ("com_prazo", "Com prazo"),
            ("sem_prazo", "Sem prazo"),
        ],
        initial="sem_prazo",
        widget=forms.RadioSelect,
        label="Prazo da atividade"
    )

    prazo = forms.DateField(
        required=False,
        input_formats=["%Y-%m-%d"],
        widget=forms.DateInput(
            format="%Y-%m-%d",
            attrs={"type": "date"}
        ),
        label="Data limite"
    )

    prioridade = forms.ChoiceField(
        choices=[
            ("baixa", "Baixa"),
            ("media", "Média"),
            ("alta", "Alta"),
            ("urgente", "Urgente"),
        ],
        initial="media",
        label="Prioridade"
    )

    def clean(self):
        cleaned_data = super().clean()

        tipo_prazo = cleaned_data.get("tipo_prazo")
        prazo = cleaned_data.get("prazo")

        if tipo_prazo == "com_prazo" and not prazo:
            self.add_error(
                "prazo",
                "Informe a data limite da tarefa."
            )

        if tipo_prazo == "sem_prazo":
            cleaned_data["prazo"] = None

        return cleaned_data


class ExcluirContaForm(forms.Form):

    senha = forms.CharField(
        label="Senha atual",
        widget=forms.PasswordInput
    )

class EditarPerfilForm(forms.Form):
    nome = forms.CharField(max_length=100, label="Nome")
    email = forms.EmailField(label="E-mail")


