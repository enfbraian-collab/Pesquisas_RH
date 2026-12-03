
from dataclasses import dataclass
from datetime import datetime
from typing import Optional

from flask_login import UserMixin


@dataclass
class Usuario(UserMixin):

    id_usuario: int
    id_perfil: int
    nome: str
    username: str
    email: str
    perfil: str
    ativo: bool
    alterar_senha: bool
    versao_sessao: int
    ultimo_acesso: Optional[datetime] = None


    def get_id(self):

        return str(self.id_usuario)


    @property
    def is_active(self):

        return self.ativo


    @property
    def is_root(self):

        return self.perfil == "ROOT"


    @property
    def is_gestor_rh(self):

        return self.perfil == "GESTOR_RH"


    @property
    def is_analista(self):

        return self.perfil == "ANALISTA"


    def possui_perfil(self, *perfis):

        return self.is_active and self.perfil in perfis
