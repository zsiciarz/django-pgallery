from django.contrib.auth import get_user_model
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.test import TransactionTestCase


class ExifJsonbMigrationTestCase(TransactionTestCase):
    """
    Tests for the hstore -> jsonb migration of ``Photo.exif``.
    """

    migrate_from = [("pgallery", "0005_auto_20200412_1111")]
    migrate_to = [("pgallery", "0006_photo_exif_jsonb")]
    exif = {"Make": "Canon", "Model": "Canon EOS 5D", "FNumber": "(28, 10)"}

    def migrate(self, targets):
        executor = MigrationExecutor(connection)
        executor.loader.build_graph()
        executor.migrate(targets)
        return executor.loader.project_state(targets).apps

    def setUp(self):
        old_apps = self.migrate(self.migrate_from)
        Photo = old_apps.get_model("pgallery", "Photo")
        user = get_user_model().objects.create(username="migration-test")
        self.photo_id = Photo.objects.create(
            author_id=user.pk,
            title="Old photo",
            image="photos/old.jpg",
            exif=self.exif,
            tags=["test"],
        ).pk
        # Databases that predate Django migrations may carry a hand-made
        # GiST index, which cannot be rebuilt for jsonb.
        with connection.cursor() as cursor:
            cursor.execute(
                "CREATE INDEX photos_photo_exif_gist "
                "ON pgallery_photo USING gist (exif)"
            )

    def tearDown(self):
        executor = MigrationExecutor(connection)
        self.migrate(executor.loader.graph.leaf_nodes())

    def column_type(self):
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT udt_name FROM information_schema.columns "
                "WHERE table_name = 'pgallery_photo' AND column_name = 'exif'"
            )
            return cursor.fetchone()[0]

    def exif_indexes(self):
        with connection.cursor() as cursor:
            constraints = connection.introspection.get_constraints(
                cursor, "pgallery_photo"
            )
        return {
            name: info["type"]
            for name, info in constraints.items()
            if info["index"] and info["columns"] == ["exif"]
        }

    def test_forward(self):
        new_apps = self.migrate(self.migrate_to)
        self.assertEqual(self.column_type(), "jsonb")
        self.assertEqual(self.exif_indexes(), {"pgallery_photo_exif_gin": "gin"})
        Photo = new_apps.get_model("pgallery", "Photo")
        self.assertEqual(Photo.objects.get(pk=self.photo_id).exif, self.exif)
        self.assertQuerySetEqual(
            Photo.objects.filter(exif__contains={"Make": "Canon"}).values_list(
                "pk", flat=True
            ),
            [self.photo_id],
        )

    def test_backward(self):
        self.migrate(self.migrate_to)
        old_apps = self.migrate(self.migrate_from)
        self.assertEqual(self.column_type(), "hstore")
        self.assertEqual(list(self.exif_indexes().values()), ["idx"])
        Photo = old_apps.get_model("pgallery", "Photo")
        self.assertEqual(Photo.objects.get(pk=self.photo_id).exif, self.exif)

    def test_backward_empty_exif(self):
        new_apps = self.migrate(self.migrate_to)
        Photo = new_apps.get_model("pgallery", "Photo")
        Photo.objects.filter(pk=self.photo_id).update(exif={})
        old_apps = self.migrate(self.migrate_from)
        Photo = old_apps.get_model("pgallery", "Photo")
        self.assertEqual(Photo.objects.get(pk=self.photo_id).exif, {})
