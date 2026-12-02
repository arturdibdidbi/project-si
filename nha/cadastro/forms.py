from django import forms
from django.core.validators import RegexValidator


class CadastroForm(forms.Form):

    nome = forms.CharField(
        max_length=50,
        label="nome",
        widget=forms.TextInput(
        attrs={"placeholder": "Digite o seu nome",
               "style": """background-image: url('/static/user-svgrepo-com.png');
                  background-repeat: no-repeat;
                background-position: 5px center;
                
                background-size: 14px;
                visibility: visible;
               """ }
        
    )
    )

    email = forms.EmailField(
        label="email",
         widget=forms.TextInput(
                attrs={"placeholder": "Digite o seu email",
                       "style": """background-image: url('/static/gmail-svgrepo-com.png');
                                         background-repeat: no-repeat;
                                       background-position: 5px center;                                      
                                       background-size: 12px;
                                       visibility: visible;
                                      """ })
    )

    senha = forms.CharField(
        label="senha",
        min_length=8,
        widget=forms.PasswordInput(attrs={"placeholder": "Digite a sua senha",
                                        "style":  """background-image: url('/static/locker-closed-svgrepo-com.png');
                                         background-repeat: no-repeat;
                                       background-position: 4.5px center;
                                       background-size: 12px;
                                       visibility: visible;
                                      """}),
        validators=[
            RegexValidator(
                regex=r'^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)(?=.*[^A-Za-z\d]).+$',
                message=(
                    'A senha deve conter no mínimo uma letra minúscula, '
                    'uma letra maiúscula, um número e um símbolo especial.'
                ),
            ),
        ],
    )

class ExcluirContaForm(forms.Form):

    senha = forms.CharField(
        label="Senha",
        widget=forms.PasswordInput
    )

