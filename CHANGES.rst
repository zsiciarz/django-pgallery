=========
Changelog
=========

0.13.0
======

* Drop support for Python 3.10 and Django < 5.2
* Add support for Django 6.0 and 6.1, Python 3.14 and 3.15
  (Python 3.15 with Django 6.1 only)
* **Backwards incompatible:** ``Photo.exif`` is now a ``JSONField`` (jsonb)
  instead of an ``HStoreField``. Migration ``0006`` converts existing data.
  Code that relies on hstore-specific lookups (``exif__keys``,
  ``exif__values``) or on hstore operators in raw SQL needs updating.
* The migration drops all existing indexes on ``pgallery_photo.exif``,
  including hand-made ones (a GiST index on hstore would otherwise make the
  type change fail), and adds a GIN index that serves EXIF lookups.
  Reversing it does not restore custom indexes.
* The ``hstore`` extension is still required to run migrations from scratch,
  since ``0001_initial`` creates an hstore column.
* Include the license text and SPDX license metadata in the package
* Fix ``pgallery.__version__``, which always reported ``0.0.0`` since 0.12

0.12.0
======

* Drop support for Django 3.2, Python 3.8 and 3.9
* Add support for Django 5.0 through 5.2
* Switch database driver from psycopg2 to psycopg >= 3

0.11.0
======

* Support Django 3.2 through 4.2 (a transitional release for users who
  upgrade their project from 3 to 4)
* Add support for Python 3.10, 3.11 and 3.12 (with Django >= 4.2)

0.10.0
======

* Drop support for Django 2.0-2.1
* Add support for Django 3.1-3.2 and Python 3.8-3.9

0.9.1
=====

* Add missing migration file

0.9.0
=====

* Drop support for Django < 1.11 and Python 3.4 and 3.5
* Add support for Django 2.0-2.2 and Python 3.7
* Fix example project URLconf
* Fix having a shared default dict for exif field

0.8.1
=====

* fix initial migration not having on_delete on FKs

0.8.0
=====

* Drop support for Django 1.8 and Python 3.3
* Add support for Django 1.11 and Python 3.6

below 0.8.0
===========

* no official changelog has been written; see commit history
