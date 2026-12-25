"""Catálogo das seções (RF03.1), fonte única de rótulo, ícone, rota e disponibilidade.

A ordem das entradas é a da sidebar (RF03.6) e a das telas de escolha. Para
acrescentar uma seção, siga o README ("Como adicionar uma seção nova").

Uma seção ``owner_only`` existe só para o dono dela (RF24, D-40): os demais não a veem
no catálogo, não a ativam e recebem 404 nas rotas. Toda pergunta sobre "esta pessoa
pode usar esta seção?" passa por :func:`is_visible_to`.
"""

from dataclasses import dataclass
from typing import TYPE_CHECKING

from django.conf import settings

if TYPE_CHECKING:
    from django.contrib.auth.models import AnonymousUser

    from accounts.models import User


@dataclass(frozen=True)
class Section:
    """Uma seção do catálogo.

    ``icon`` é o nome no registro de ícones SVG do frontend e ``path`` a rota da SPA.
    Com ``available=False`` a seção não é oferecida e a API recusa ativá-la (RF03.8).
    Com ``owner_only=True`` ela só existe para o dono (:func:`is_section_owner`).
    """

    key: str
    label: str
    description: str
    icon: str
    path: str
    available: bool = True
    owner_only: bool = False


SECTIONS: tuple[Section, ...] = (
    Section("shopping", "Compras", "Lista de itens para comprar.", "cart", "/compras"),
    Section(
        "todos",
        "Lista de tarefas",
        "Tarefas com categoria e prioridade.",
        "list-checks",
        "/tarefas",
    ),
    Section("income", "Renda mensal", "Seu salário mensal.", "wallet", "/renda"),
    Section(
        "health",
        "Exames médicos e controles",
        "Laudos, resultados e evolução no tempo.",
        "stethoscope",
        "/exames",
    ),
    Section("documents", "Documentos", "Seus arquivos importantes.", "folder", "/documentos"),
    Section("bookmarks", "Links úteis", "Endereços para acessar depois.", "link", "/links"),
    Section("studies", "Estudos", "Livros em PDF e modo leitura.", "book-open", "/estudos"),
    Section("ai", "IA", "Conversa com a inteligência artificial.", "sparkles", "/ia"),
    Section("vault", "Senhas", "Cofre de logins e senhas.", "lock", "/senhas"),
    Section("wishlist", "Lista de desejos", "O que você quer ter um dia.", "heart", "/desejos"),
    Section(
        "reminders", "Lembretes", "O que se repete ou acontece uma vez só.", "bell", "/lembretes"
    ),
    Section(
        "finances",
        "Finanças",
        "Contas, cartões e extrato do seu banco.",
        "landmark",
        "/financas",
        owner_only=True,
    ),
)


def find_section(key: str) -> Section | None:
    """Entrada do catálogo, ou ``None``."""
    return next((section for section in SECTIONS if section.key == key), None)


def is_section_owner(user: User | AnonymousUser) -> bool:
    """O dono das seções restritas: superusuário com o código ``FINANCES_OWNER_CODE``.

    Sem diferenciar maiúsculas, como no login. Um usuário comum com o mesmo código, ou
    um superusuário com outro, não é o dono.
    """
    return bool(
        user.is_authenticated
        and user.is_superuser
        and getattr(user, "code", "").casefold() == settings.FINANCES_OWNER_CODE.casefold()
    )


def is_visible_to(section: Section, user: User | AnonymousUser) -> bool:
    """Se a seção existe para esta pessoa."""
    return not section.owner_only or is_section_owner(user)


def is_available(key: str) -> bool:
    """Se a seção existe no catálogo e pode ser ativada."""
    section = find_section(key)
    return section is not None and section.available
