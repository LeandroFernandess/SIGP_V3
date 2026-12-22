"""BaseModel, OwnedModel, OwnedQuerySet e OwnedViewSet com uma model só de teste."""

from datetime import timedelta
from typing import Any
from unittest import mock

from django.apps import apps
from django.contrib.auth.models import AnonymousUser
from django.db import connection, models
from django.test import TransactionTestCase, override_settings
from django.urls import include, path
from django.utils import timezone
from rest_framework import serializers
from rest_framework.routers import SimpleRouter
from rest_framework.test import APIClient

from base.api import OwnedViewSet
from base.models import OwnedModel
from base.tests.utils import make_user

urlpatterns: list[Any] = []


@override_settings(ROOT_URLCONF=__name__)
class OwnedInfrastructureTests(TransactionTestCase):
    note_model: Any

    @classmethod
    def setUpClass(cls) -> None:
        class Note(OwnedModel):
            title = models.CharField(max_length=50)

            class Meta(OwnedModel.Meta):
                app_label = "base"

        class NoteSerializer(serializers.ModelSerializer):
            class Meta:
                model = Note
                fields = ["id", "owner", "title"]
                read_only_fields = ["owner"]

        class NoteViewSet(OwnedViewSet):
            queryset = Note.objects.all()
            serializer_class = NoteSerializer
            section_key = "notes"

        cls.note_model = Note
        with connection.schema_editor() as editor:
            editor.create_model(Note)
        router = SimpleRouter()
        router.register("api/v1/notes", NoteViewSet, basename="note")
        urlpatterns[:] = [path("", include(router.urls))]
        super().setUpClass()

    @classmethod
    def tearDownClass(cls) -> None:
        super().tearDownClass()
        with connection.schema_editor() as editor:
            editor.delete_model(cls.note_model)
        del apps.all_models["base"]["note"]
        apps.clear_cache()
        urlpatterns.clear()

    def setUp(self) -> None:
        self.alice = make_user("alice@example.com", onboarding_completed_at=timezone.now())
        self.bob = make_user("bob@example.com", onboarding_completed_at=timezone.now())
        self.alice_note = self.note_model.objects.create(owner=self.alice, title="de Alice")
        self.api = APIClient()

    def enable_section(self) -> Any:
        return mock.patch("base.api.section_is_enabled", return_value=True)

    # BaseModel

    def test_base_model_sets_and_updates_timestamps(self) -> None:
        note = self.alice_note
        self.assertIsNotNone(note.created_at)
        self.assertLess(note.updated_at - note.created_at, timedelta(seconds=1))
        created_at, updated_at = note.created_at, note.updated_at

        note.title = "editada"
        note.save()
        note.refresh_from_db()

        self.assertEqual(note.created_at, created_at)
        self.assertGreater(note.updated_at, updated_at)

    def test_owned_model_orders_newest_first(self) -> None:
        newest = self.note_model.objects.create(owner=self.alice, title="nova")
        self.assertEqual(self.note_model.objects.first(), newest)

    # OwnedQuerySet

    def test_for_user_returns_only_owned_rows(self) -> None:
        bob_note = self.note_model.objects.create(owner=self.bob, title="de Bob")
        self.assertEqual(list(self.note_model.objects.for_user(self.alice)), [self.alice_note])
        self.assertEqual(list(self.note_model.objects.for_user(self.bob)), [bob_note])

    def test_for_user_returns_nothing_for_anonymous(self) -> None:
        self.assertEqual(list(self.note_model.objects.for_user(AnonymousUser())), [])

    # OwnedViewSet

    def test_anonymous_request_gets_401(self) -> None:
        response = self.api.get("/api/v1/notes/")
        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.json()["code"], "not_authenticated")

    def test_pending_onboarding_gets_403(self) -> None:
        self.alice.onboarding_completed_at = None
        self.alice.save()
        self.api.force_authenticate(self.alice)
        with self.enable_section():
            response = self.api.get("/api/v1/notes/")
        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.json()["code"], "onboarding_required")

    def test_section_is_inactive_by_default(self) -> None:
        self.api.force_authenticate(self.alice)
        response = self.api.get("/api/v1/notes/")
        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.json()["code"], "section_inactive")

    def test_list_is_filtered_by_owner_and_paginated(self) -> None:
        for index in range(21):
            self.note_model.objects.create(owner=self.bob, title=f"bob {index}")
        self.api.force_authenticate(self.alice)
        with self.enable_section():
            alice_page = self.api.get("/api/v1/notes/").json()
        self.api.force_authenticate(self.bob)
        with self.enable_section():
            bob_page = self.api.get("/api/v1/notes/").json()

        self.assertEqual([row["id"] for row in alice_page["results"]], [self.alice_note.pk])
        self.assertEqual(bob_page["count"], 21)
        self.assertEqual(len(bob_page["results"]), 20)

    def test_create_sets_owner_from_session_and_ignores_client_owner(self) -> None:
        self.api.force_authenticate(self.alice)
        with self.enable_section():
            response = self.api.post("/api/v1/notes/", {"title": "x", "owner": self.bob.pk})
        self.assertEqual(response.status_code, 201)
        created = self.note_model.objects.get(pk=response.json()["id"])
        self.assertEqual(created.owner, self.alice)

    def test_other_users_object_is_404_for_every_method(self) -> None:
        self.api.force_authenticate(self.bob)
        url = f"/api/v1/notes/{self.alice_note.pk}/"
        with self.enable_section():
            responses = [
                self.api.get(url),
                self.api.put(url, {"title": "invasão"}),
                self.api.patch(url, {"title": "invasão"}),
                self.api.delete(url),
            ]
        self.assertEqual([r.status_code for r in responses], [404, 404, 404, 404])
        self.alice_note.refresh_from_db()
        self.assertEqual(self.alice_note.title, "de Alice")
