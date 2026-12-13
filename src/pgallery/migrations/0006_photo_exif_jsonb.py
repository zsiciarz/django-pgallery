"""
Convert ``Photo.exif`` from hstore to jsonb.

Existing indexes on the column are dropped first: a hand-made GiST index
(common in databases that predate Django migrations) cannot be rebuilt for
jsonb and would make the type change fail. A GIN index, which serves the
``@>`` containment lookups used by ``PhotoManager.for_exif``, is added at
the end.

Reversing restores the hstore column and the btree index created by
``db_index=True``, but not any custom indexes that were dropped.
"""

import django.contrib.postgres.fields.hstore
import django.contrib.postgres.indexes
from django.db import migrations, models


def drop_exif_indexes(apps, schema_editor):
    Photo = apps.get_model("pgallery", "Photo")
    table = Photo._meta.db_table
    column = Photo._meta.get_field("exif").column
    connection = schema_editor.connection
    with connection.cursor() as cursor:
        constraints = connection.introspection.get_constraints(cursor, table)
    for name, info in constraints.items():
        if (
            info["index"]
            and not info["primary_key"]
            and not info["unique"]
            and column in info["columns"]
        ):
            schema_editor.execute(f"DROP INDEX {schema_editor.quote_name(name)}")


TO_JSONB_SQL = (
    'ALTER TABLE "pgallery_photo" ALTER COLUMN "exif" TYPE jsonb USING "exif"::jsonb'
)

# There is no built-in jsonb -> hstore cast, and USING doesn't allow
# subqueries, so go through a temporary helper function.
TO_HSTORE_SQL = [
    """
    CREATE FUNCTION pg_temp.pgallery_jsonb_to_hstore(value jsonb) RETURNS hstore
    LANGUAGE sql IMMUTABLE AS $$
        SELECT coalesce(hstore(array_agg(key), array_agg(text_value)), ''::hstore)
        FROM jsonb_each_text(value) AS t(key, text_value)
    $$
    """,
    'ALTER TABLE "pgallery_photo" ALTER COLUMN "exif" TYPE hstore '
    'USING pg_temp.pgallery_jsonb_to_hstore("exif")',
    "DROP FUNCTION pg_temp.pgallery_jsonb_to_hstore(jsonb)",
]


class Migration(migrations.Migration):
    dependencies = [
        ("pgallery", "0005_auto_20200412_1111"),
    ]

    operations = [
        migrations.RunPython(drop_exif_indexes, migrations.RunPython.noop),
        migrations.AlterField(
            model_name="photo",
            name="exif",
            field=django.contrib.postgres.fields.hstore.HStoreField(
                default=dict, editable=False
            ),
        ),
        migrations.SeparateDatabaseAndState(
            database_operations=[
                migrations.RunSQL(TO_JSONB_SQL, reverse_sql=TO_HSTORE_SQL),
            ],
            state_operations=[
                migrations.AlterField(
                    model_name="photo",
                    name="exif",
                    field=models.JSONField(default=dict, editable=False),
                ),
            ],
        ),
        migrations.AddIndex(
            model_name="photo",
            index=django.contrib.postgres.indexes.GinIndex(
                fields=["exif"], name="pgallery_photo_exif_gin"
            ),
        ),
    ]
