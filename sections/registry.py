"""Catálogo das seções (RF03.1), fonte única de rótulo, ícone, rota e disponibilidade.

A ordem das entradas é a da sidebar (RF03.6) e a das telas de escolha. Para
acrescentar uma seção, siga o README ("Como adicionar uma seção nova").
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Section:
    """Uma seção do catálogo.

    ``icon`` é o nome no registro de ícones SVG do frontend e ``path`` a rota da SPA.
    Com ``available=False`` a seção não é oferecida e a API recusa ativá-la (RF03.8).
    """

    key: str
    label: str
    description: str
    icon: str
    path: str
    available: bool = True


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
    Section("reminders", "Lembretes", "O que se repete de tempos em tempos.", "bell", "/lembretes"),
)


def find_section(key: str) -> Section | None:
    """Entrada do catálogo, ou ``None``."""
    return next((section for section in SECTIONS if section.key == key), None)


def is_available(key: str) -> bool:
    """Se a seção existe no catálogo e pode ser ativada."""
    section = find_section(key)
    return section is not None and section.available
