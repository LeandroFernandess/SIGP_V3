"""Catálogo de modelos, limites e registro de uso (PRD §10.2)."""

from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction

from ai.models import AILimit, AIModelOption, AIUsage
from ai.tests.support import AITestCase, make_model


class ModelOptionTests(AITestCase):
    def test_the_alias_falls_back_to_the_key(self) -> None:
        self.assertEqual(make_model("a").alias, "a")
        self.assertEqual(make_model("b", hermes_alias="sigp-zen-b").alias, "sigp-zen-b")

    def test_only_one_active_default(self) -> None:
        make_model("a", is_default=True)
        with self.assertRaises(IntegrityError), transaction.atomic():
            make_model("b", is_default=True)
        # Um antigo padrão desativado não ocupa a vaga.
        AIModelOption.objects.update(active=False)
        make_model("c", is_default=True)

    def test_the_key_cannot_carry_spaces_or_quotes(self) -> None:
        for key in ("", "com espaço", 'com"aspas', "../fora"):
            with self.subTest(key=key), self.assertRaises(ValidationError):
                AIModelOption(key=key, label="x").full_clean()

    def test_two_models_cannot_share_an_alias(self) -> None:
        make_model("a", hermes_alias="mesmo")
        with self.assertRaises(IntegrityError), transaction.atomic():
            make_model("b", hermes_alias="mesmo")

    def test_only_one_active_model_is_released_to_all(self) -> None:
        make_model("a", plan="go", available_to_users=True)
        with self.assertRaises(IntegrityError), transaction.atomic():
            make_model("b", plan="go", available_to_users=True)
        # Um antigo liberado desativado não ocupa a vaga.
        AIModelOption.objects.filter(key="a").update(active=False)
        make_model("c", plan="go", available_to_users=True)

    def test_only_a_go_model_can_be_released_to_all(self) -> None:
        with self.assertRaises(IntegrityError), transaction.atomic():
            make_model("zen", plan="zen", available_to_users=True)


class LimitTests(AITestCase):
    def test_one_general_limit_and_one_per_user(self) -> None:
        AILimit.objects.create(daily_messages=10)
        AILimit.objects.create(user=self.user, daily_messages=5)
        for user in (None, self.user):
            with self.subTest(user=user), self.assertRaises(IntegrityError), transaction.atomic():
                AILimit.objects.create(user=user, daily_messages=1)

    def test_the_limit_is_at_least_one(self) -> None:
        with self.assertRaises(IntegrityError), transaction.atomic():
            AILimit.objects.create(daily_messages=0)


class UsageTests(AITestCase):
    def test_it_keeps_no_content(self) -> None:
        names = {field.name for field in AIUsage._meta.get_fields()}
        self.assertEqual(
            names,
            {
                "id",
                "owner",
                "created_at",
                "updated_at",
                "feature",
                "model",
                "tokens_in",
                "tokens_out",
            },
        )
