"""Um vínculo Google por usuário (RF01.5b, decisão da Sprint 3).

A checagem do adapter (`_refuse_second_link`) basta no uso normal, mas dois
`connect` simultâneos na mesma sessão passam os dois antes de qualquer um gravar.
O índice único fecha a corrida no banco: a segunda gravação recebe `IntegrityError`
e o callback devolve `?erro=google_ja_vinculado`, como a checagem faria.

O allauth não declara esta restrição (um mesmo usuário poderia ter várias contas
do mesmo provedor). O índice fica só no banco, por isso `RunSQL` e não
`AddConstraint`: a model `SocialAccount` é de outro app.
"""

from django.db import migrations

CREATE_INDEX = (
    "CREATE UNIQUE INDEX socialaccount_one_google_per_user "
    "ON socialaccount_socialaccount (user_id, provider);"
)
DROP_INDEX = "DROP INDEX socialaccount_one_google_per_user;"


class Migration(migrations.Migration):
    """Garante no banco um vínculo por provedor e usuário."""

    dependencies = [
        ("accounts", "0001_initial"),
        ("socialaccount", "0006_alter_socialaccount_extra_data"),
    ]

    operations = [migrations.RunSQL(CREATE_INDEX, DROP_INDEX)]
